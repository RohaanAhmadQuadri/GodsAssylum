from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.models.bug_hunter import (
    BugHunterAttempt,
    BugHunterBossMatch,
    BugHunterChallenge,
    BugHunterDailyEntry,
    BugHunterDuelMatch,
    BugHunterUserStats,
)
from app.models.user import User
from app.services.bug_hunter_service import (
    _get_or_create_stats,
    _serialize_challenge,
    ensure_bug_hunter_catalogue,
)
from app.services.code_executor import execute_submission

ACHIEVEMENT_DEFS: list[dict[str, str]] = [
    {"id": "First Fix", "desc": "Solve your first bug."},
    {"id": "Debugger", "desc": "Solve 25 Bug Hunter challenges."},
    {"id": "Bug Slayer", "desc": "Win 10 1v1 Bug Duels."},
    {"id": "Speed Demon", "desc": "Solve a challenge in 45 seconds or less."},
    {"id": "Perfect Debugger", "desc": "Solve 10 challenges on the first attempt."},
    {"id": "Boss Killer", "desc": "Complete a Boss Hunt."},
    {"id": "Master Debugger", "desc": "Reach 1,000 total Bug Hunter points."},
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def evaluate_and_unlock_achievements(
    db: DBSession,
    user_id: str,
    last_solve_seconds: int | None = None,
) -> list[str]:
    stats = _get_or_create_stats(db, user_id)
    existing: list[str] = json.loads(stats.boss_achievements_json or "[]")
    newly_unlocked: list[str] = []

    total_solved = (
        stats.solo_completed
        + stats.duel_wins
        + stats.boss_completions
    )
    first_attempt_solves = (
        db.query(BugHunterAttempt)
        .filter(
            BugHunterAttempt.user_id == user_id,
            BugHunterAttempt.is_solved.is_(True),
            BugHunterAttempt.attempts_count == 1,
        )
        .count()
    )

    checks = {
        "First Fix": total_solved >= 1 or stats.accepted_submissions >= 1,
        "Debugger": total_solved >= 25,
        "Bug Slayer": stats.duel_wins >= 10,
        "Speed Demon": last_solve_seconds is not None and last_solve_seconds <= 45,
        "Perfect Debugger": first_attempt_solves >= 10,
        "Boss Killer": stats.boss_completions >= 1,
        "Master Debugger": stats.total_score >= 1000,
    }

    for ach_id, earned in checks.items():
        if earned and ach_id not in existing:
            existing.append(ach_id)
            newly_unlocked.append(ach_id)

    if newly_unlocked:
        stats.boss_achievements_json = json.dumps(existing)
        stats.updated_at = _now()
        db.commit()

    return newly_unlocked


def get_bug_hunter_profile_stats(db: DBSession, user_id: str) -> dict[str, Any]:
    stats = _get_or_create_stats(db, user_id)
    accuracy = (
        round((stats.accepted_submissions / stats.total_submissions) * 100, 1)
        if stats.total_submissions > 0
        else 0.0
    )

    # Best category from solved solo attempts & won duels
    cat_counts: dict[str, int] = {}
    solved_attempts = (
        db.query(BugHunterAttempt)
        .filter(BugHunterAttempt.user_id == user_id, BugHunterAttempt.is_solved.is_(True))
        .all()
    )
    for a in solved_attempts:
        if a.challenge:
            cat = a.challenge.category
            cat_counts[cat] = cat_counts.get(cat, 0) + 1

    best_category = max(cat_counts, key=lambda k: cat_counts[k]) if cat_counts else None
    total_games = stats.solo_completed + stats.duel_matches + stats.boss_completions

    return {
        "user_id": user_id,
        "total_games": total_games,
        "total_wins": stats.duel_wins,
        "total_losses": stats.duel_losses,
        "draws": stats.duel_draws,
        "solo_completed": stats.solo_completed,
        "blitz_best_score": stats.blitz_best_score,
        "boss_completions": stats.boss_completions,
        "accuracy": accuracy,
        "avg_completion_seconds": stats.avg_completion_seconds,
        "highest_score": stats.highest_score,
        "total_score": stats.total_score,
        "favourite_language": stats.favourite_language,
        "best_category": best_category,
        "daily_streak": stats.daily_streak,
        "achievements": json.loads(stats.boss_achievements_json or "[]"),
    }


def _period_cutoff(period: str) -> datetime | None:
    now = _now()
    if period == "daily":
        return now - timedelta(days=1)
    if period == "weekly":
        return now - timedelta(days=7)
    if period == "monthly":
        return now - timedelta(days=30)
    return None


def get_bug_hunter_leaderboard(db: DBSession, period: str = "all") -> list[dict[str, Any]]:
    cutoff = _period_cutoff(period)
    users = db.query(User).filter(User.status == "active").all()
    rows: list[dict[str, Any]] = []

    for u in users:
        stats = db.query(BugHunterUserStats).filter(BugHunterUserStats.user_id == u.id).first()
        if not stats:
            continue

        if cutoff is None:
            pts = stats.total_score
            solved = stats.solo_completed + stats.boss_completions
            mp_wins = stats.duel_wins
            avg_t = stats.avg_completion_seconds
            acc = (
                round((stats.accepted_submissions / stats.total_submissions) * 100, 1)
                if stats.total_submissions > 0
                else 0.0
            )
        else:
            # Period-filtered calculation
            solo_q = db.query(BugHunterAttempt).filter(
                BugHunterAttempt.user_id == u.id,
                BugHunterAttempt.is_solved.is_(True),
                BugHunterAttempt.completed_at >= cutoff,
            ).all()
            duel_q = db.query(BugHunterDuelMatch).filter(
                BugHunterDuelMatch.status == "completed",
                BugHunterDuelMatch.ended_at >= cutoff,
                or_(
                    BugHunterDuelMatch.player_1_id == u.id,
                    BugHunterDuelMatch.player_2_id == u.id,
                ),
            ).all()
            boss_q = db.query(BugHunterBossMatch).filter(
                BugHunterBossMatch.status == "completed",
                BugHunterBossMatch.winner_id == u.id,
                BugHunterBossMatch.ended_at >= cutoff,
            ).all()
            daily_q = db.query(BugHunterDailyEntry).filter(
                BugHunterDailyEntry.user_id == u.id,
                BugHunterDailyEntry.created_at >= cutoff,
            ).all()

            pts = (
                sum(a.score for a in solo_q)
                + sum(m.player_1_score if m.player_1_id == u.id else m.player_2_score for m in duel_q)
                + sum(b.p1_score if b.player_1_id == u.id else b.p2_score for b in boss_q)
                + sum(d.score for d in daily_q)
            )
            solved = len(solo_q) + len(boss_q) + len(daily_q)
            mp_wins = sum(1 for m in duel_q if m.winner_id == u.id and not m.is_draw)
            times = [a.completion_seconds for a in solo_q if a.completion_seconds]
            avg_t = round(sum(times) / len(times), 1) if times else None
            acc = (
                round((stats.accepted_submissions / stats.total_submissions) * 100, 1)
                if stats.total_submissions > 0
                else 0.0
            )

        if pts == 0 and solved == 0 and mp_wins == 0 and stats.blitz_best_score == 0:
            continue

        rows.append(
            {
                "user_id": u.id,
                "username": u.username,
                "display_name": u.display_name,
                "avatar_url": f"/api/uploads/avatars/{u.avatar_filename}" if u.avatar_filename else None,
                "total_points": pts,
                "challenges_solved": solved,
                "multiplayer_wins": mp_wins,
                "blitz_best_score": stats.blitz_best_score,
                "boss_completions": stats.boss_completions,
                "avg_completion_seconds": avg_t,
                "accuracy": acc,
                "achievements": json.loads(stats.boss_achievements_json or "[]"),
            }
        )

    rows.sort(
        key=lambda r: (
            -r["total_points"],
            -r["challenges_solved"],
            -r["multiplayer_wins"],
            -r["accuracy"],
        )
    )
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return rows


# ---------------------------------------------------------------------------
# Daily Bug Challenge
# ---------------------------------------------------------------------------
def _today_str() -> str:
    return _now().strftime("%Y-%m-%d")


def _yesterday_str() -> str:
    return (_now() - timedelta(days=1)).strftime("%Y-%m-%d")


def _pick_daily_challenge(db: DBSession, date_str: str) -> BugHunterChallenge:
    ensure_bug_hunter_catalogue(db)
    pool = (
        db.query(BugHunterChallenge)
        .filter(~BugHunterChallenge.slug.startswith("boss-"))
        .order_by(BugHunterChallenge.slug.asc())
        .all()
    )
    if not pool:
        raise HTTPException(status_code=500, detail="No challenges available for Daily Challenge.")
    digest = int(hashlib.sha256(date_str.encode("utf-8")).hexdigest(), 16)
    return pool[digest % len(pool)]


def get_daily_challenge_state(db: DBSession, user: User) -> dict[str, Any]:
    today = _today_str()
    ch = _pick_daily_challenge(db, today)
    my_entry = (
        db.query(BugHunterDailyEntry)
        .filter(
            BugHunterDailyEntry.user_id == user.id,
            BugHunterDailyEntry.challenge_date == today,
        )
        .first()
    )
    stats = _get_or_create_stats(db, user.id)
    entries = (
        db.query(BugHunterDailyEntry)
        .filter(BugHunterDailyEntry.challenge_date == today)
        .order_by(BugHunterDailyEntry.score.desc(), BugHunterDailyEntry.completion_seconds.asc())
        .all()
    )

    return {
        "date": today,
        "daily_streak": stats.daily_streak,
        "completed_today": my_entry is not None,
        "my_entry": (
            {
                "score": my_entry.score,
                "language": my_entry.language,
                "completion_seconds": my_entry.completion_seconds,
                "created_at": my_entry.created_at.isoformat(),
            }
            if my_entry
            else None
        ),
        "challenge": _serialize_challenge(ch, hints_used=0, reveal_solution=(my_entry is not None)),
        "daily_leaderboard": [
            {
                "rank": idx + 1,
                "user_id": e.user_id,
                "username": e.user.username if e.user else "member",
                "display_name": e.user.display_name if e.user else "Member",
                "score": e.score,
                "language": e.language,
                "completion_seconds": e.completion_seconds,
            }
            for idx, e in enumerate(entries)
        ],
    }


def submit_daily_challenge(
    db: DBSession,
    user: User,
    language: str,
    code: str,
    elapsed_seconds: int = 30,
) -> dict[str, Any]:
    today = _today_str()
    existing = (
        db.query(BugHunterDailyEntry)
        .filter(
            BugHunterDailyEntry.user_id == user.id,
            BugHunterDailyEntry.challenge_date == today,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="You have already completed today's Daily Challenge.")

    ch = _pick_daily_challenge(db, today)
    res = execute_submission(
        language=language,
        code=code,
        function_name=ch.function_name,
        param_types=json.loads(ch.param_types_json),
        return_type=ch.return_type,
        test_cases=json.loads(ch.test_cases_json),
        time_limit_ms=ch.time_limit_ms,
        memory_limit_mb=ch.memory_limit_mb,
        hide_hidden_details=True,
    )

    stats = _get_or_create_stats(db, user.id)
    stats.total_submissions += 1

    if res.verdict != "Accepted":
        stats.updated_at = _now()
        db.commit()
        return {
            "verdict": res.verdict,
            "passed_count": res.passed_count,
            "total_count": res.total_count,
            "error_output": res.error_output,
            "score": 0,
            "unlocked_achievements": [],
            "daily": get_daily_challenge_state(db, user),
        }

    stats.accepted_submissions += 1
    safe_elapsed = max(1, min(3600, int(elapsed_seconds)))
    score = 150 + max(0, min(50, 50 - (safe_elapsed // 10)))

    if stats.last_daily_date == _yesterday_str():
        stats.daily_streak += 1
    elif stats.last_daily_date != today:
        stats.daily_streak = 1
    stats.last_daily_date = today
    stats.total_score += score
    if score > stats.highest_score:
        stats.highest_score = score
    stats.updated_at = _now()

    entry = BugHunterDailyEntry(
        user_id=user.id,
        challenge_date=today,
        challenge_id=ch.id,
        language=language,
        score=score,
        completion_seconds=safe_elapsed,
    )
    db.add(entry)
    db.commit()

    unlocked = evaluate_and_unlock_achievements(db, user.id, last_solve_seconds=safe_elapsed)
    return {
        "verdict": res.verdict,
        "passed_count": res.passed_count,
        "total_count": res.total_count,
        "score": score,
        "unlocked_achievements": unlocked,
        "daily": get_daily_challenge_state(db, user),
    }
