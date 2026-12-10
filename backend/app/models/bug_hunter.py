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
    duel_matches: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duel_wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duel_losses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duel_draws: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blitz_best_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    boss_completions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    boss_achievements_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    daily_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_daily_date: Mapped[str | None] = mapped_column(String(16), nullable=True)
    total_submissions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accepted_submissions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    highest_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_completion_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    favourite_language: Mapped[str | None] = mapped_column(String(24), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class BugHunterDuelQueue(Base):
    """Matchmaking queue entry for 1v1 Bug Duel."""

    __tablename__ = "bug_hunter_duel_queue"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    difficulty: Mapped[str] = mapped_column(String(24), nullable=False, default="Any")
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="Any")
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="python")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)


class BugHunterDuelMatch(Base):
    """Real-time 1v1 Bug Duel match between two approved members."""

    __tablename__ = "bug_hunter_duel_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bug_hunter_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_1_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_2_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    difficulty: Mapped[str] = mapped_column(String(24), nullable=False, default="Easy")
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="Any")
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="python")
    status: Mapped[str] = mapped_column(
        Enum("pending", "active", "completed", "declined", "cancelled", name="bug_hunter_duel_status"),
        nullable=False,
        default="pending",
        index=True,
    )
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    player_1_hints: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    player_2_hints: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    player_1_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    player_2_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    winner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_draw: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    win_reason: Mapped[str | None] = mapped_column(String(160), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    challenge: Mapped["BugHunterChallenge"] = relationship("BugHunterChallenge", lazy="joined")
    player_1: Mapped["User"] = relationship("User", foreign_keys=[player_1_id], lazy="joined")  # noqa: F821
    player_2: Mapped["User"] = relationship("User", foreign_keys=[player_2_id], lazy="joined")  # noqa: F821
    submissions: Mapped[list["BugHunterDuelSubmission"]] = relationship(
        "BugHunterDuelSubmission", back_populates="match", cascade="all, delete-orphan"
    )

    def has_player(self, user_id: str) -> bool:
        return user_id == self.player_1_id or user_id == self.player_2_id


class BugHunterDuelSubmission(Base):
    """Run Code or Submit Fix record within a 1v1 Bug Duel match."""

    __tablename__ = "bug_hunter_duel_submissions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    match_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bug_hunter_duel_matches.id", ondelete="CASCADE"), nullable=False, index=True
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

    match: Mapped["BugHunterDuelMatch"] = relationship("BugHunterDuelMatch", back_populates="submissions")


class BugHunterBlitzSession(Base):
    """Timed multi-round Bug Blitz session (Solo or 1v1 Multiplayer)."""

    __tablename__ = "bug_hunter_blitz_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    mode: Mapped[str] = mapped_column(String(24), nullable=False, default="solo", index=True)
    player_1_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_2_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="python")
    status: Mapped[str] = mapped_column(
        Enum("pending", "active", "completed", "declined", name="bug_hunter_blitz_status"),
        nullable=False,
        default="active",
        index=True,
    )
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=240)
    challenge_ids_json: Mapped[str] = mapped_column(Text, nullable=False)
    p1_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p2_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p1_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p2_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p1_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p2_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p1_solved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p2_solved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    winner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_draw: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)

    player_1: Mapped["User"] = relationship("User", foreign_keys=[player_1_id], lazy="joined")  # noqa: F821
    player_2: Mapped["User | None"] = relationship("User", foreign_keys=[player_2_id], lazy="joined")  # noqa: F821


class BugHunterBossMatch(Base):
    """Multi-bug Boss Hunt challenge session (Solo or 1v1 Multiplayer)."""

    __tablename__ = "bug_hunter_boss_matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bug_hunter_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    mode: Mapped[str] = mapped_column(String(24), nullable=False, default="solo", index=True)
    player_1_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    player_2_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="python")
    status: Mapped[str] = mapped_column(
        Enum("pending", "active", "completed", "declined", name="bug_hunter_boss_status"),
        nullable=False,
        default="active",
        index=True,
    )
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=600)
    p1_hints: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p2_hints: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p1_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p2_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    p1_solved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    p2_solved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    winner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_draw: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    win_reason: Mapped[str | None] = mapped_column(String(160), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)

    challenge: Mapped["BugHunterChallenge"] = relationship("BugHunterChallenge", lazy="joined")
    player_1: Mapped["User"] = relationship("User", foreign_keys=[player_1_id], lazy="joined")  # noqa: F821
    player_2: Mapped["User | None"] = relationship("User", foreign_keys=[player_2_id], lazy="joined")  # noqa: F821


class BugHunterDailyEntry(Base):
    """One shared Daily Bug Challenge completion record per user per UTC day."""

    __tablename__ = "bug_hunter_daily_entries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    challenge_date: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    challenge_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bug_hunter_challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(24), nullable=False, default="python")
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], lazy="joined")  # noqa: F821
    challenge: Mapped["BugHunterChallenge"] = relationship("BugHunterChallenge", lazy="joined")
