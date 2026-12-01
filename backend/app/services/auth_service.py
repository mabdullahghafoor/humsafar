"""
Auth service: the business logic behind the SDS 'AuthController' component
(registration, login, token issuance). Routers stay thin and call into here.

Account-activation rules implemented (SRS/SDS):
- Guardian (FR-A1): can log in right after registering. Registering independently
  makes the account 'primary'; 'secondary' is only ever set by accepting an
  invitation (Task 1.5). Guardian identity verification (FR-A3) is enforced by
  a separate gate on intervention features (Task 1.4), not at login.
- Dependent (FR-A2, SDS 11.3): no token is issued until KYC has succeeded
  (liveness_status == 'verified') AND the Dependent is linked to exactly one
  active Primary Guardian. Until then login returns ACCOUNT_NOT_ACTIVATED.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import ratelimit, security
from app.core.config import get_settings
from app.core.errors import AppError
from app.models import DependentProfile, GuardianDependentLink, GuardianProfile, User
from app.schemas.auth import RegisterRequest, UserOut
from app.services import linkage_service

# What KYC (Task 1.4) must set on dependent_profiles.liveness_status on success.
KYC_VERIFIED = "verified"


def user_to_out(db: Session, user: User) -> UserOut:
    guardian_role = None
    if user.role == "guardian":
        profile = db.get(GuardianProfile, user.user_id)
        guardian_role = profile.guardian_role if profile else None
    return UserOut(
        user_id=user.user_id,
        email=user.email,
        phone=user.phone,
        full_name=user.full_name,
        role=user.role,
        guardian_role=guardian_role,
        created_at=user.created_at,
    )


def register_user(db: Session, data: RegisterRequest) -> User:
    if db.scalar(select(User.user_id).where(User.email == data.email)):
        raise AppError(409, "EMAIL_ALREADY_REGISTERED", "An account with this email already exists.")
    if db.scalar(select(User.user_id).where(User.phone == data.phone)):
        raise AppError(409, "PHONE_ALREADY_REGISTERED", "An account with this phone number already exists.")

    invite = None
    if data.invite_token:
        # Task 1.5: accepting an invitation is the only way to become a Secondary (FR-A1).
        invite = linkage_service.read_invite(db, data.invite_token)
        if invite["phone"] != data.phone:
            raise AppError(403, "INVITE_NOT_FOR_YOU", "This invitation was sent to a different phone number.")

    user = User(
        email=data.email,
        phone=data.phone,
        full_name=data.full_name,
        password_hash=security.hash_password(data.password),
        role=data.role,
    )
    try:
        db.add(user)
        db.flush()  # assigns user.user_id so the profile row can reference it
        if data.role == "guardian":
            db.add(GuardianProfile(user_id=user.user_id, guardian_role="secondary" if invite else "primary"))
            db.flush()
            if invite:
                # Account and link are created together: if the cap is full, neither is.
                linkage_service.attach_secondary(db, user.user_id, invite["dependent_id"])
        else:
            db.add(DependentProfile(user_id=user.user_id))
        db.commit()
    except IntegrityError:
        # Two registrations racing past the pre-checks above.
        db.rollback()
        raise AppError(409, "ALREADY_REGISTERED", "An account with these details already exists.")
    except AppError:
        db.rollback()
        raise

    db.refresh(user)
    return user


def is_account_active(db: Session, user: User) -> bool:
    if user.role == "guardian":
        return True
    profile = db.get(DependentProfile, user.user_id)
    if profile is None or profile.liveness_status != KYC_VERIFIED:
        return False
    primary_link = db.scalar(
        select(GuardianDependentLink.link_id).where(
            GuardianDependentLink.dependent_id == user.user_id,
            GuardianDependentLink.role == "primary",
            GuardianDependentLink.status == "active",
        )
    )
    return primary_link is not None


def _require_open(user: User) -> None:
    """Task 6.7: a closed account cannot sign in. Only said to someone who proved they know the password."""
    if user.closed_at is not None:
        who = "Use 'reopen account' to get it back." if user.role == "guardian" else "Ask the Primary Guardian to reopen it."
        raise AppError(
            403, "ACCOUNT_CLOSED", f"This account has been closed. {who}",
            details={"delete_after": user.delete_after.isoformat() if user.delete_after else None, "role": user.role},
        )


def _require_active(db: Session, user: User) -> None:
    if not is_account_active(db, user):
        raise AppError(
            403,
            "ACCOUNT_NOT_ACTIVATED",
            "This account is not active yet. It needs identity verification and a linked Primary Guardian.",
        )


def authenticate(db: Session, email: str, password: str) -> User:
    s = get_settings()
    key = email.strip().lower()
    ratelimit.blocked("login_fail", key, s.LOGIN_FAIL_LIMIT, s.LOGIN_FAIL_WINDOW_S)  # too many wrong passwords for this email (SDS 17)
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        security.burn_password_check(password)  # same timing as a real check
        ratelimit.fail("login_fail", key)  # unknown emails count too, so the limit does not reveal which emails exist
        raise AppError(401, "INVALID_CREDENTIALS", "Incorrect email or password.")
    if not security.verify_password(password, user.password_hash):
        ratelimit.fail("login_fail", key)
        raise AppError(401, "INVALID_CREDENTIALS", "Incorrect email or password.")
    ratelimit.clear("login_fail", key)
    _require_open(user)
    # Only reveal activation state to someone who proved they know the password.
    _require_active(db, user)
    return user


def issue_token_pair(db: Session, user: User) -> dict:
    return {
        "access_token": security.create_access_token(user.user_id, user.role, user.token_version or 0),
        "refresh_token": security.create_refresh_token(user.user_id, user.role, user.token_version or 0),
        "token_type": "bearer",
        "expires_in": get_settings().JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": user_to_out(db, user),
    }


def refresh_tokens(db: Session, refresh_token: str) -> dict:
    payload = security.decode_token(refresh_token, security.REFRESH)
    try:
        user = db.get(User, uuid.UUID(payload["sub"]))
    except ValueError:
        user = None
    if user is None:
        raise AppError(401, "TOKEN_INVALID", "Invalid authentication token.", headers={"WWW-Authenticate": "Bearer"})
    _require_open(user)
    _require_active(db, user)
    security.require_current_version(payload, user)  # SEC-06: a refresh token from before a logout is refused
    return issue_token_pair(db, user)  # rotation: a fresh pair every refresh


def change_password(db: Session, user: User, current_password: str, new_password: str) -> dict:
    """SEC-07: a signed-in person sets a new password.

    A wrong current password is 403 WRONG_PASSWORD (not 401: the app must not read it as "the session ended").
    Wrong tries share a lock like login (LOGIN_FAIL_LIMIT in LOGIN_FAIL_WINDOW_S).
    SEC-06: the change raises token_version, so every other phone is signed out; the caller gets a fresh token pair.
    """
    s = get_settings()
    key = str(user.user_id)
    ratelimit.blocked("change_pw_fail", key, s.LOGIN_FAIL_LIMIT, s.LOGIN_FAIL_WINDOW_S)
    row = db.scalar(select(User).where(User.user_id == user.user_id).with_for_update())
    if row is None or not security.verify_password(current_password, row.password_hash):
        ratelimit.fail("change_pw_fail", key)
        raise AppError(403, "WRONG_PASSWORD", "The current password is not correct.")
    ratelimit.clear("change_pw_fail", key)
    if security.verify_password(new_password, row.password_hash):
        raise AppError(422, "PASSWORD_UNCHANGED", "The new password must be different from the current one.")
    row.password_hash = security.hash_password(new_password)
    row.token_version = (row.token_version or 0) + 1
    db.commit()
    db.refresh(row)
    return issue_token_pair(db, row)


def logout(db: Session, user: User) -> None:
    """SEC-06: sign the person out on every phone. Raises token_version, so all older tokens stop working."""
    row = db.scalar(select(User).where(User.user_id == user.user_id).with_for_update())
    if row is not None:
        row.token_version = (row.token_version or 0) + 1
        db.commit()
