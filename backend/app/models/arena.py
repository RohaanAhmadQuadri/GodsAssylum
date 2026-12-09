from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class ArenaMatch(Base):
    __tablename__ = "arena_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    game_type: Mapped[str] = mapped_column(String(64), nullable=False, default="tic_tac_toe")

    challenger_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    opponent_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_x_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    player_o_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    # 9-character string using '.', 'X', 'O'
    board_state: Mapped[str] = mapped_column(String(16), nullable=False, default=".........")
    current_turn: Mapped[str] = mapped_column(String(1), nullable=False, default="X")

    status: Mapped[str] = mapped_column(
        Enum("pending", "active", "completed", "declined", "cancelled", name="arena_match_status"),
        nullable=False,
        default="pending",
        index=True,
    )

    winner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_draw: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    winning_line: Mapped[str | None] = mapped_column(String(16), nullable=True)
    moves_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    state_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    challenger: Mapped["User"] = relationship("User", foreign_keys=[challenger_id])  # noqa: F821
    opponent: Mapped["User"] = relationship("User", foreign_keys=[opponent_id])  # noqa: F821
    player_x: Mapped["User"] = relationship("User", foreign_keys=[player_x_id])  # noqa: F821
    player_o: Mapped["User"] = relationship("User", foreign_keys=[player_o_id])  # noqa: F821

    def has_player(self, user_id: str) -> bool:
        return user_id == self.player_x_id or user_id == self.player_o_id

    def __repr__(self) -> str:
        return f"<ArenaMatch id={self.id!r} game={self.game_type!r} status={self.status!r}>"
