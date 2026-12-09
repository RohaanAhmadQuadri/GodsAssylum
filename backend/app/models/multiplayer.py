from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class MultiplayerRoom(Base):
    __tablename__ = "multiplayer_rooms"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    room_code: Mapped[str] = mapped_column(String(12), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(80), nullable=False)
    game_type: Mapped[str] = mapped_column(String(64), nullable=False, default="trivia")

    host_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    max_players: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    total_rounds: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    round_duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=20)

    status: Mapped[str] = mapped_column(
        Enum("waiting", "active", "completed", "cancelled", name="mp_room_status"),
        nullable=False,
        default="waiting",
        index=True,
    )
    current_round: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    winner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    state_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    host: Mapped["User"] = relationship("User", foreign_keys=[host_id])  # noqa: F821
    winner: Mapped["User | None"] = relationship("User", foreign_keys=[winner_id])  # noqa: F821
    players: Mapped[list["MultiplayerPlayer"]] = relationship(
        "MultiplayerPlayer",
        back_populates="room",
        cascade="all, delete-orphan",
        order_by="MultiplayerPlayer.score.desc(), MultiplayerPlayer.joined_at.asc()",
    )

    def __repr__(self) -> str:
        return f"<MultiplayerRoom id={self.id!r} code={self.room_code!r} status={self.status!r}>"


class MultiplayerPlayer(Base):
    __tablename__ = "multiplayer_players"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    room_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("multiplayer_rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_ready: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)

    # Relationships
    room: Mapped["MultiplayerRoom"] = relationship("MultiplayerRoom", back_populates="players")
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])  # noqa: F821

    __table_args__ = (
        UniqueConstraint("room_id", "user_id", name="uq_mp_room_user"),
    )
