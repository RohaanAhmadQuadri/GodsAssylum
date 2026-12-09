from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class BugHunterChallenge(Base):
    """Curated debugging challenge with verified broken code and reference solution."""

    __tablename__ = "bug_hunter_challenges"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(
        Enum("Easy", "Medium", "Hard", name="bug_hunter_difficulty"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    expected_behavior: Mapped[str] = mapped_column(Text, nullable=False)
    function_name: Mapped[str] = mapped_column(String(64), nullable=False)
    param_types_json: Mapped[str] = mapped_column(Text, nullable=False)
    return_type: Mapped[str] = mapped_column(String(32), nullable=False)
    broken_code_json: Mapped[str] = mapped_column(Text, nullable=False)
    reference_solution_json: Mapped[str] = mapped_column(Text, nullable=False)
    bug_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    fix_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    hints_json: Mapped[str] = mapped_column(Text, nullable=False)
    test_cases_json: Mapped[str] = mapped_column(Text, nullable=False)
    supported_languages_json: Mapped[str] = mapped_column(Text, nullable=False)
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=2500)
    memory_limit_mb: Mapped[int] = mapped_column(Integer, nullable=False, default=128)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class BugHunterAttempt(Base):
    """Individual user attempt on a Bug Hunter challenge (Solo Hunt in Phase 1)."""

    __tablename__ = "bug_hunter_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bug_hunter_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(String(24), nullable=False, default="solo", index=True)
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="python")
    status: Mapped[str] = mapped_column(
        Enum("active", "completed", name="bug_hunter_attempt_status"),
        nullable=False,
        default="active",
        index=True,
    )
    attempts_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hints_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_solved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    challenge: Mapped["BugHunterChallenge"] = relationship("BugHunterChallenge", lazy="joined")
    submissions: Mapped[list["BugHunterSubmission"]] = relationship(
        "BugHunterSubmission", back_populates="attempt", cascade="all, delete-orphan"
    )


class BugHunterSubmission(Base):
    """Individual Run Code or Submit Fix execution record."""

    __tablename__ = "bug_hunter_submissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    attempt_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bug_hunter_attempts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(24), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    is_submit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    verdict: Mapped[str] = mapped_column(String(40), nullable=False)
    passed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    runtime_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    memory_kb: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)

    attempt: Mapped["BugHunterAttempt"] = relationship("BugHunterAttempt", back_populates="submissions")


class BugHunterUserStats(Base):
    """Aggregated Bug Hunter statistics per user (kept separate from other games)."""

    __tablename__ = "bug_hunter_user_stats"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    total_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    solo_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_submissions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accepted_submissions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    highest_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_completion_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    favourite_language: Mapped[str | None] = mapped_column(String(24), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
