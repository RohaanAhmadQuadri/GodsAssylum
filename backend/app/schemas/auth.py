from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator


def _validate_strong_password(v: str) -> str:
    if not any(c.isupper() for c in v):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not any(c.islower() for c in v):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not any(c.isdigit() for c in v):
        raise ValueError("Password must contain at least one digit.")
    if not any(c in "!@#$%^&*()_+-=[]{}|;':\",./<>?" for c in v):
        raise ValueError("Password must contain at least one special character.")
    return v


class LoginRequest(BaseModel):
    username: str
    password: str
    totp_code: Optional[str] = None


class TokenResponse(BaseModel):
    """Returned on successful login (the actual session token lives in a cookie)."""
    message: str = "Login successful"
    totp_required: bool = False


class MFASetup(BaseModel):
    """Returned when initiating MFA setup."""
    secret: str
    uri: str
    qr_base64: str


class MFAVerify(BaseModel):
    code: str


class MFADisable(BaseModel):
    password: str
    code: Optional[str] = None  # current TOTP code required


class CSRFToken(BaseModel):
    csrf_token: str


class AdminRecoveryRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    recovery_code: str = Field(..., min_length=16, max_length=32)
    new_password: str = Field(..., min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, v: str) -> str:
        return _validate_strong_password(v)


class UserPasswordResetRequest(BaseModel):
    token: str = Field(..., min_length=20, max_length=128)
    new_password: str = Field(..., min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, v: str) -> str:
        return _validate_strong_password(v)


class RecoveryRegenerateRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
