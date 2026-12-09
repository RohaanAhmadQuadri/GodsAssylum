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


class CodeGolfProblem(Base):
    """Curated programming problem for Code Golf (multiplayer & solo practice)."""

    __tablename__ = "code_golf_problems"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(
        Enum("Easy", "Medium", "Hard", name="code_golf_difficulty"),
        nullable=False,
        index=True,
    )
    topic: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    input_format: Mapped[str] = mapped_column(Text, nullable=False)
    output_format: Mapped[str] = mapped_column(Text, nullable=False)
    constraints_json: Mapped[str] = mapped_column(Text, nullable=False)
    examples_json: Mapped[str] = mapped_column(Text, nullable=False)
    function_name: Mapped[str] = mapped_column(String(64), nullable=False, default="solve")
    param_types_json: Mapped[str] = mapped_column(Text, nullable=False)
    return_type: Mapped[str] = mapped_column(String(32), nullable=False, default="int")
    starter_code_json: Mapped[str] = mapped_column(Text, nullable=False)
    test_cases_json: Mapped[str] = mapped_column(Text, nullable=False)
    supported_languages_json: Mapped[str] = mapped_column(Text, nullable=False)
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=2500)
    memory_limit_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=128)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class CodeGolfMatch(Base):
    """Code Golf match (1v1 multiplayer or solo practice)."""

    __tablename__ = "code_golf_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    problem_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("code_golf_problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(
        Enum("multiplayer", "solo", name="code_golf_mode"),
        nullable=False,
        default="multiplayer",
        index=True,
    )
    player_1_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_2_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    difficulty: Mapped[str] = mapped_column(String(24), nullable=False, default="Easy")
    topic: Mapped[str] = mapped_column(String(64), nullable=False, default="Any")
    status: Mapped[str] = mapped_column(
        Enum("pending", "active", "completed", "declined", "cancelled", name="code_golf_status"),
        nullable=False,
        default="pending",
        index=True,
    )
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    winner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_draw: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    win_reason: Mapped[str | None] = mapped_column(String(160), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    problem: Mapped["CodeGolfProblem"] = relationship("CodeGolfProblem", lazy="joined")
    player_1: Mapped["User"] = relationship("User", foreign_keys=[player_1_id], lazy="joined")  # noqa: F821
    player_2: Mapped["User | None"] = relationship("User", foreign_keys=[player_2_id], lazy="joined")  # noqa: F821
    submissions: Mapped[list["CodeGolfSubmission"]] = relationship(
        "CodeGolfSubmission", back_populates="match", cascade="all, delete-orphan"
    )

    def has_player(self, user_id: str) -> bool:
        return user_id == self.player_1_id or (self.player_2_id is not None and user_id == self.player_2_id)


class CodeGolfSubmission(Base):
    """Submitted source code and server-validated character count for Code Golf."""

    __tablename__ = "code_golf_submissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    match_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("code_golf_matches.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(24), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False)
    verdict: Mapped[str] = mapped_column(String(40), nullable=False)
    passed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    runtime_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    memory_kb: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)

    match: Mapped["CodeGolfMatch"] = relationship("CodeGolfMatch", back_populates="submissions")
