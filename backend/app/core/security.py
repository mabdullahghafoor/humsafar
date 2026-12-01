"""
Password hashing and JWT helpers (SDS 11.3, 17).

- Passwords: bcrypt, salted, never stored or logged in plain text.
- Tokens: stateless JWT (HS256). Access token ~15 min, refresh token ~7 days.
  Every token carries a `type` claim so a refresh token can never be used as an
  access token (or the reverse).
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import get_settings
from app.core.errors import AppError

ACCESS = "access"
REFRESH = "refresh"
INVITE = "invite"
MED_CONFIRM = "med_confirm"
INVITE_VALID_DAYS = 7

BCRYPT_ROUNDS = 12

# ----------------------------------------------------------------------------
# Passwords
# ----------------------------------------------------------------------------


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


_dummy_hash: str | None = None


def burn_password_check(plain: str) -> None:
    """
    Spend the same time as a real password check. Used when the email is unknown
    so an attacker cannot tell 'no such account' from 'wrong password' by timing.
    """
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("humsafar-timing-equaliser")
    verify_password(plain, _dummy_hash)


# ----------------------------------------------------------------------------
# Tokens
# ----------------------------------------------------------------------------


def _create_token(user_id: uuid.UUID, role: str, token_type: str, lifetime: timedelta, token_version: int = 0) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": token_type,
        "tv": token_version,  # SEC-06
        "iat": now,
        "exp": now + lifetime,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: uuid.UUID, role: str, token_version: int = 0) -> str:
    minutes = get_settings().JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    return _create_token(user_id, role, ACCESS, timedelta(minutes=minutes), token_version)


def create_refresh_token(user_id: uuid.UUID, role: str, token_version: int = 0) -> str:
    days = get_settings().JWT_REFRESH_TOKEN_EXPIRE_DAYS
    return _create_token(user_id, role, REFRESH, timedelta(days=days), token_version)


def create_invite_token(dependent_id: uuid.UUID, inviter_id: uuid.UUID, invitee_phone: str) -> tuple[str, datetime]:
    """
    Signed, expiring invitation for a Secondary Guardian (FR-B1). The SDS has no
    invitations table, so the invitation itself is the proof: stateless, bound to the
    Dependent, the inviting Primary, and the invitee's phone number.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=INVITE_VALID_DAYS)
    payload: dict[str, Any] = {
        "sub": str(dependent_id),
        "inviter": str(inviter_id),
        "phone": invitee_phone,
        "type": INVITE,
        "iat": now,
        "exp": expires,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM), expires


def create_confirm_token(user_id: uuid.UUID, confirmation_id: uuid.UUID, lifetime_s: int) -> str:
    """Step 1 of the two-step dose confirmation (FR-F1): a short-lived proof tied to ONE dose and ONE person."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "dose": str(confirmation_id),
        "type": MED_CONFIRM,
        "iat": now,
        "exp": now + timedelta(seconds=lifetime_s),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    """
    Verify signature, expiry and token type. Raises AppError(401) on any problem,
    with TOKEN_EXPIRED kept distinct so the app knows to try its refresh token.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],  # pinned: rejects alg=none / algorithm swaps
            options={"require": ["exp", "iat", "sub", "type"]},
        )
    except jwt.ExpiredSignatureError:
        raise AppError(401, "TOKEN_EXPIRED", "Your session has expired.", headers={"WWW-Authenticate": "Bearer"})
    except jwt.PyJWTError:
        raise AppError(401, "TOKEN_INVALID", "Invalid authentication token.", headers={"WWW-Authenticate": "Bearer"})

    if payload.get("type") != expected_type:
        raise AppError(
            401,
            "TOKEN_WRONG_TYPE",
            f"This endpoint needs {'an' if expected_type == 'access' else 'a'} {expected_type} token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def require_current_version(payload: dict[str, Any], user: Any) -> None:
    """SEC-06: a token is valid only while its `tv` number equals the user's token_version.

    Logout and change-password raise the user's number, so every older token stops working at once.
    Tokens made before this feature have no `tv` and count as 0, which is every user's starting number.
    """
    if int(payload.get("tv", 0)) != int(getattr(user, "token_version", 0) or 0):
        raise AppError(401, "TOKEN_REVOKED", "You were signed out. Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
