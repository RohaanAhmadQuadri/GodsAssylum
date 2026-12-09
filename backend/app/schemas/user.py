from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,32}$")


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=32)
    display_name: str = Field(..., min_length=1, max_length=64)
    email: EmailStr
    password: str = Field(..., min_length=10, max_length=128)
    invitation_token: str = Field(..., min_length=10)

    @field_validator("username")
    @classmethod
    def username_valid(cls, v: str) -> str:
        if not USERNAME_RE.match(v):
            raise ValueError("Username must be 3–32 chars: letters, digits or underscores only.")
        return v.lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter.")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit.")
        if not any(c in "!@#$%^&*()_+-=[]{}|;':\",./<>?" for c in v):
            raise ValueError("Password must contain at least one special character.")
        return v


class UserLogin(BaseModel):
    username: str
    password: str
    totp_code: Optional[str] = Field(None, min_length=6, max_length=8)


class UserOut(BaseModel):
    id: str
    username: str
    display_name: str
    email: str
    role: str
    status: str
    bio: Optional[str]
    avatar_filename: Optional[str]
    totp_enabled: bool
    created_at: datetime
    last_active_at: Optional[datetime]
    total_points: int
    games_played: int
    games_won: int
    games_lost: int
    platform_time_seconds: int
    invited_by_id: Optional[str]

    model_config = {"from_attributes": True}


class UserPublicOut(BaseModel):
    """Public profile — omits email and sensitive fields."""
    id: str
    username: str
    display_name: str
    role: str = "member"
    bio: Optional[str]
    avatar_filename: Optional[str]
    total_points: int
    games_played: int
    games_won: int
    games_lost: int
    platform_time_seconds: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=64)
    bio: Optional[str] = Field(None, max_length=1000)
    email: Optional[EmailStr] = None


class ProfileUpdate(BaseModel):
    display_name: Optional[str] = Field(None, min_length=1, max_length=64)
    bio: Optional[str] = Field(None, max_length=1000)
