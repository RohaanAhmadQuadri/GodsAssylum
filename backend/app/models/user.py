from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    username: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)

    # Enums stored as strings
    role: Mapped[str] = mapped_column(
        Enum("admin", "member", name="user_role"),
        nullable=False,
        default="member",
    )
    status: Mapped[str] = mapped_column(
        Enum("pending", "active", "suspended", "blocked", name="user_status"),
        nullable=False,
        default="pending",
    )

    bio: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    avatar_filename: Mapped[str | None] = mapped_column(String(256), nullable=True)

    # MFA
    totp_secret: Mapped[str | None] = mapped_column(String(64), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Invitation linkage
    invited_by_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    invitation_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("invitations.id", ondelete="SET NULL"), nullable=True
    )

    # Gamification / Stats
    total_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    games_played: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    games_won: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    games_lost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    platform_time_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Code Battle & Public LeetCode Profile
    leetcode_username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    coding_rating: Mapped[int] = mapped_column(Integer, nullable=False, default=1200)
    preferred_language: Mapped[str | None] = mapped_column(String(24), nullable=True)

    # Relationships
    sessions: Mapped[list["Session"]] = relationship(  # noqa: F821
        "Session", back_populates="user", cascade="all, delete-orphan"
    )
    security_logs: Mapped[list["SecurityLog"]] = relationship(  # noqa: F821
        "SecurityLog", back_populates="user", foreign_keys="SecurityLog.user_id"
    )
    invitations_created: Mapped[list["Invitation"]] = relationship(  # noqa: F821
        "Invitation", back_populates="created_by", foreign_keys="Invitation.created_by_id"
    )
    recovery_codes: Mapped[list["RecoveryCode"]] = relationship(  # noqa: F821
        "RecoveryCode", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id!r} username={self.username!r} role={self.role!r}>"
