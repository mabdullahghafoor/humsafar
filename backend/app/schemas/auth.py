"""
Request/response schemas for the Auth endpoints (SDS 11.1 / 11.2).

Server-side validation mirrors what Talha's Flutter screens already check
client-side (Pakistani phone format, baseline password rule), so a valid form
is never rejected here and an invalid one gets a precise field-level error.
"""

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

# 03XXXXXXXXX, +923XXXXXXXXX, 923XXXXXXXXX, 00923XXXXXXXXX  (all the same number)
_PK_MOBILE = re.compile(r"^(?:\+92|0092|92|0)?(3\d{9})$")
_E164 = re.compile(r"^\+[1-9]\d{7,14}$")

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_BYTES = 72  # bcrypt only uses the first 72 bytes

# SEC-13: passwords that are on every attacker's first list. Compared in lower case. (Shorter ones are already refused by the length rule.)
COMMON_PASSWORDS = frozenset(
    """
    12345678 123456789 1234567890 12345678910 87654321 11111111 00000000 88888888 12341234 123123123 112233445566
    password password1 password12 password123 password1234 passw0rd p@ssw0rd p@ssword pass1234 password!
    qwertyui qwerty123 qwertyuiop qwerty1234 qwer1234 asdfghjk asdfghjkl zxcvbnm1 1q2w3e4r 1qaz2wsx qazwsx123 1q2w3e4r5t
    abc12345 abcd1234 abcdefgh abcdefg1 a1234567 aa123456 aaaaaaaa
    iloveyou iloveyou1 iloveyou123 letmein1 letmein123 welcome1 welcome123 admin123 admin1234 administrator
    monkey123 dragon123 football1 baseball1 superman1 trustno1 sunshine1 princess1 master123 shadow123
    changeme changeme1 changeme123 test1234 testing123 default123 guest1234 login123 user1234 hello123 hello1234
    pakistan pakistan1 pakistan123 karachi123 lahore123 allah123 muhammad1 muhammad123 bismillah
    humsafar humsafar1 humsafar123 humsafar1234
    """.split()
)


def normalize_phone(raw: str) -> str:
    """
    Store every phone in one canonical form (E.164). Without this, 03001234567
    and +923001234567 would be two 'different' phones and the UNIQUE constraint
    on users.phone would let the same person register twice.
    """
    cleaned = re.sub(r"[\s\-()]", "", raw)
    match = _PK_MOBILE.match(cleaned)
    if match:
        return "+92" + match.group(1)
    if _E164.match(cleaned):
        return cleaned
    raise ValueError("Enter a valid phone number, e.g. 03001234567 or +923001234567.")


def check_password_rules(v: str) -> str:
    """The password rule, in ONE place: used by registration and by change-password, so they can never differ."""
    if len(v) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters.")
    if len(v.encode("utf-8")) > PASSWORD_MAX_BYTES:
        raise ValueError("Password is too long (maximum 72 bytes).")
    if v.lower() in COMMON_PASSWORDS:
        raise ValueError("This password is too common. Choose a different one.")
    return v


class RegisterRequest(BaseModel):
    email: EmailStr
    phone: str
    password: str
    full_name: str = Field(min_length=2, max_length=100)
    role: Literal["guardian", "dependent"]
    # Task 1.5: a Secondary Guardian registers by accepting an invitation (FR-A1/FR-B1).
    invite_token: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _invite_only_for_guardians(self) -> "RegisterRequest":
        if self.invite_token and self.role != "guardian":
            raise ValueError("Invitations are for Guardian accounts only.")
        return self

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("full_name")
    @classmethod
    def _clean_name(cls, v: str) -> str:
        v = " ".join(v.split())  # trim and collapse spaces
        if len(v) < 2:
            raise ValueError("Enter your full name (at least 2 characters).")
        return v

    @field_validator("phone")
    @classmethod
    def _valid_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("password")
    @classmethod
    def _valid_password(cls, v: str) -> str:
        return check_password_rules(v)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.strip().lower()


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class UserOut(BaseModel):
    user_id: UUID
    email: str
    phone: str
    full_name: str
    role: Literal["guardian", "dependent"]
    # Only set for guardians: 'primary' | 'secondary' (FR-A1, fixed at account level).
    guardian_role: str | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Access-token lifetime in seconds.")
    user: UserOut


class ChangePasswordRequest(BaseModel):
    """SEC-07: a signed-in person sets a new password."""
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _valid_new_password(cls, v: str) -> str:
        return check_password_rules(v)


class ChangePasswordOut(BaseModel):
    changed: bool = True
    # SEC-06: the phone that changes the password gets a fresh pair (its old tokens stop working).
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in: int | None = None


class LogoutOut(BaseModel):
    logged_out: bool = True
