from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from typing import Any, Sequence

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.games.bug_hunter_data import (
    BH_CATEGORIES,
    BH_LANGUAGES,
    BOSS_HUNT_CATALOGUE,
    BUG_HUNTER_CATALOGUE,
)
from app.models.bug_hunter import (
    BugHunterAttempt,
    BugHunterChallenge,
    BugHunterDuelMatch,
    BugHunterSubmission,
    BugHunterUserStats,
)
from app.models.user import User
from app.services.code_executor import execute_submission
from app.services.random_picker import pick_varied


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_runtime_languages() -> list[dict[str, Any]]:
    availability = {
        "python": bool(sys.executable),
        "javascript": bool(shutil.which("node")),
        "java": bool(shutil.which("javac") and shutil.which("java")),
        "cpp": bool(shutil.which("g++")),
    }
    return [
        {
            "id": lang["id"],
            "label": lang["label"],
            "available": availability.get(lang["id"], False),
        }
        for lang in BH_LANGUAGES
    ]


def ensure_bug_hunter_catalogue(db: DBSession) -> None:
    existing = {c.slug: c for c in db.query(BugHunterChallenge).all()}
    changed = False
    supported_langs_json = json.dumps([l["id"] for l in BH_LANGUAGES])

    for item in [*BUG_HUNTER_CATALOGUE, *BOSS_HUNT_CATALOGUE]:
        if item["slug"] in existing:
            continue
        ch = BugHunterChallenge(
            slug=item["slug"],
            title=item["title"],
            description=item["description"],
            difficulty=item["difficulty"],
            category=item["category"],
            expected_behavior=item["expected_behavior"],
            function_name=item["function_name"],
            param_types_json=json.dumps(item["param_types"]),
            return_type=item["return_type"],
            broken_code_json=json.dumps(item["broken_code"]),
            reference_solution_json=json.dumps(item["reference_solution"]),
            bug_explanation=item["bug_explanation"],
            fix_explanation=item["fix_explanation"],
            hints_json=json.dumps(item["hints"]),
            test_cases_json=json.dumps(item["test_cases"]),
            supported_languages_json=supported_langs_json,
            time_limit_ms=item.get("time_limit_ms", 2500),
            memory_limit_mb=item.get("memory_limit_mb", 128),
        )
        db.add(ch)
        changed = True

    if changed:
        db.commit()


def _pick_challenge(
    db: DBSession,
    difficulty: str = "Any",
    category: str = "Any",
    challenge_id: str | None = None,
    user_ids: Sequence[str] | None = None,
) -> BugHunterChallenge:
    ensure_bug_hunter_catalogue(db)
    if challenge_id:
        specific = db.query(BugHunterChallenge).filter(BugHunterChallenge.id == challenge_id).first()
        if specific:
            return specific

    # Exclude dedicated Boss Hunt challenges from regular Solo/Duel pools
    q = db.query(BugHunterChallenge).filter(~BugHunterChallenge.slug.startswith("boss-"))
    if difficulty and difficulty != "Any":
        q = q.filter(BugHunterChallenge.difficulty == difficulty)
    if category and category != "Any":
        q = q.filter(BugHunterChallenge.category == category)
    candidates = q.all()

    if not candidates and category != "Any":
        q2 = db.query(BugHunterChallenge).filter(~BugHunterChallenge.slug.startswith("boss-"))
        if difficulty and difficulty != "Any":
            q2 = q2.filter(BugHunterChallenge.difficulty == difficulty)
        candidates = q2.all()

    if not candidates:
        candidates = (
            db.query(BugHunterChallenge)
            .filter(~BugHunterChallenge.slug.startswith("boss-"))
            .all()
        )

    if not candidates:
        candidates = db.query(BugHunterChallenge).all()

    if not candidates:
        raise HTTPException(status_code=500, detail="Bug Hunter challenge catalogue is empty.")

    recent_ids: list[str] = []
    if user_ids:
        attempt_rows = (
            db.query(BugHunterAttempt.challenge_id)
            .filter(BugHunterAttempt.user_id.in_(user_ids))
            .order_by(BugHunterAttempt.started_at.desc())
            .limit(12)
            .all()
        )
        duel_rows = (
            db.query(BugHunterDuelMatch.challenge_id)
            .filter(
                or_(
                    BugHunterDuelMatch.player_1_id.in_(user_ids),
                    BugHunterDuelMatch.player_2_id.in_(user_ids),
                )
            )
            .order_by(BugHunterDuelMatch.created_at.desc())
            .limit(12)
            .all()
        )
        # Keep most recent first across attempts and duels without duplicates
        seen: set[str] = set()
        for cid in [r[0] for r in attempt_rows] + [r[0] for r in duel_rows]:
            if cid not in seen:
                seen.add(cid)
                recent_ids.append(cid)

    return pick_varied(candidates, recent_ids)


def _get_or_create_stats(db: DBSession, user_id: str) -> BugHunterUserStats:
    stats = db.query(BugHunterUserStats).filter(BugHunterUserStats.user_id == user_id).first()
    if not stats:
        stats = BugHunterUserStats(user_id=user_id)
        db.add(stats)
        db.commit()
        db.refresh(stats)
    return stats


def _serialize_challenge(
    challenge: BugHunterChallenge,
    hints_used: int = 0,
    reveal_solution: bool = False,
) -> dict[str, Any]:
    all_cases = json.loads(challenge.test_cases_json)
    sample_cases = [
        {"input": c["input"], "expected": c["expected"]}
        for c in all_cases
        if not c.get("hidden", False)
    ]
    all_hints = json.loads(challenge.hints_json)
    unlocked_hints = all_hints[: max(0, hints_used)]

    data: dict[str, Any] = {
        "id": challenge.id,
        "slug": challenge.slug,
        "title": challenge.title,
        "description": challenge.description,
        "difficulty": challenge.difficulty,
        "category": challenge.category,
        "expected_behavior": challenge.expected_behavior,
        "function_name": challenge.function_name,
        "param_types": json.loads(challenge.param_types_json),
        "return_type": challenge.return_type,
        "broken_code": json.loads(challenge.broken_code_json),
        "sample_test_cases": sample_cases,
        "total_test_cases": len(all_cases),
        "total_hints": len(all_hints),
        "unlocked_hints": unlocked_hints,
        "supported_languages": json.loads(challenge.supported_languages_json),
        "time_limit_ms": challenge.time_limit_ms,
        "memory_limit_mb": challenge.memory_limit_mb,
    }
    if reveal_solution:
        data["reference_solution"] = json.loads(challenge.reference_solution_json)
        data["bug_explanation"] = challenge.bug_explanation
        data["fix_explanation"] = challenge.fix_explanation
    return data


def serialize_attempt(db: DBSession, attempt: BugHunterAttempt) -> dict[str, Any]:
    subs = (
        db.query(BugHunterSubmission)
        .filter(BugHunterSubmission.attempt_id == attempt.id)
        .order_by(BugHunterSubmission.created_at.desc())
        .limit(10)
        .all()
    )
    reveal = attempt.status == "completed" and attempt.is_solved
    return {
        "id": attempt.id,
        "user_id": attempt.user_id,
        "mode": attempt.mode,
        "language": attempt.language,
        "status": attempt.status,
        "attempts_count": attempt.attempts_count,
        "hints_used": attempt.hints_used,
        "is_solved": attempt.is_solved,
        "score": attempt.score,
        "completion_seconds": attempt.completion_seconds,
        "started_at": attempt.started_at.isoformat() if attempt.started_at else None,
        "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
        "challenge": _serialize_challenge(
            attempt.challenge,
            hints_used=attempt.hints_used,
            reveal_solution=reveal,
        ),
        "recent_submissions": [
            {
                "id": s.id,
                "language": s.language,
                "is_submit": s.is_submit,
                "verdict": s.verdict,
                "passed_count": s.passed_count,
                "total_count": s.total_count,
                "runtime_ms": s.runtime_ms,
                "memory_kb": s.memory_kb,
                "error_output": s.error_output,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in subs
        ],
    }


def _get_authorized_attempt(db: DBSession, attempt_id: str, user: User) -> BugHunterAttempt:
    attempt = db.query(BugHunterAttempt).filter(BugHunterAttempt.id == attempt_id).first()
    if not attempt:
        raise HTTPException(status_code=404, detail="Bug Hunter attempt not found.")
    if attempt.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to access this attempt.")
    return attempt


def start_solo_hunt(
    db: DBSession,
    user: User,
    difficulty: str = "Any",
    category: str = "Any",
    language: str = "python",
    challenge_id: str | None = None,
) -> dict[str, Any]:
    challenge = _pick_challenge(
        db, difficulty=difficulty, category=category, challenge_id=challenge_id, user_ids=[user.id]
    )
    attempt = BugHunterAttempt(
        user_id=user.id,
        challenge_id=challenge.id,
        mode="solo",
        language=language,
        status="active",
    )
    db.add(attempt)
    stats = _get_or_create_stats(db, user.id)
    stats.total_attempts += 1
    stats.updated_at = _now()
    db.commit()
    db.refresh(attempt)
    return serialize_attempt(db, attempt)


def run_sample_tests(
    db: DBSession,
    attempt_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    attempt = _get_authorized_attempt(db, attempt_id, user)
    challenge = attempt.challenge
    all_cases = json.loads(challenge.test_cases_json)
    sample_cases = [c for c in all_cases if not c.get("hidden", False)]
    if not sample_cases:
        sample_cases = all_cases[:1]

    exec_res = execute_submission(
        language=language,
        code=code,
        function_name=challenge.function_name,
        param_types=json.loads(challenge.param_types_json),
        return_type=challenge.return_type,
        test_cases=sample_cases,
        time_limit_ms=challenge.time_limit_ms,
        memory_limit_mb=challenge.memory_limit_mb,
        hide_hidden_details=False,
    )

    sub = BugHunterSubmission(
        attempt_id=attempt.id,
        user_id=user.id,
        language=language,
        code=code,
        is_submit=False,
        verdict=exec_res.verdict,
        passed_count=exec_res.passed_count,
        total_count=exec_res.total_count,
        runtime_ms=exec_res.runtime_ms,
        memory_kb=exec_res.memory_kb,
        error_output=exec_res.error_output,
    )
    db.add(sub)
    db.commit()

    return {
        "verdict": exec_res.verdict,
        "passed_count": exec_res.passed_count,
        "total_count": exec_res.total_count,
        "runtime_ms": exec_res.runtime_ms,
        "memory_kb": exec_res.memory_kb,
        "error_output": exec_res.error_output,
        "case_results": exec_res.case_results,
    }


def request_hint(db: DBSession, attempt_id: str, user: User) -> dict[str, Any]:
    attempt = _get_authorized_attempt(db, attempt_id, user)
    if attempt.status != "active":
        raise HTTPException(status_code=400, detail="Attempt is already completed.")
    all_hints = json.loads(attempt.challenge.hints_json)
    if attempt.hints_used < len(all_hints):
        attempt.hints_used += 1
        db.commit()
        db.refresh(attempt)
    return serialize_attempt(db, attempt)


def _compute_solo_score(
    *,
    is_accepted: bool,
    all_hidden_passed: bool,
    is_first_attempt: bool,
    hints_used: int,
    completion_seconds: int,
) -> tuple[int, dict[str, int]]:
    if not is_accepted:
        return 0, {
            "base": 0,
            "hidden_bonus": 0,
            "first_attempt_bonus": 0,
            "time_bonus": 0,
            "hint_penalty": 0,
            "total": 0,
        }

    base = 100
    hidden_bonus = 50 if all_hidden_passed else 0
    first_attempt_bonus = 25 if is_first_attempt else 0
    time_bonus = max(0, min(25, 25 - (completion_seconds // 15)))
    hint_penalty = -10 * hints_used
    total = max(10, base + hidden_bonus + first_attempt_bonus + time_bonus + hint_penalty)

    return total, {
        "base": base,
        "hidden_bonus": hidden_bonus,
        "first_attempt_bonus": first_attempt_bonus,
        "time_bonus": time_bonus,
        "hint_penalty": hint_penalty,
        "total": total,
    }


def submit_fix(
    db: DBSession,
    attempt_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    attempt = _get_authorized_attempt(db, attempt_id, user)
    if attempt.status != "active":
        raise HTTPException(status_code=400, detail="This attempt is already completed.")

    challenge = attempt.challenge
    all_cases = json.loads(challenge.test_cases_json)

    exec_res = execute_submission(
        language=language,
        code=code,
        function_name=challenge.function_name,
        param_types=json.loads(challenge.param_types_json),
        return_type=challenge.return_type,
        test_cases=all_cases,
        time_limit_ms=challenge.time_limit_ms,
        memory_limit_mb=challenge.memory_limit_mb,
        hide_hidden_details=True,
    )

    attempt.attempts_count += 1
    attempt.language = language

    sub = BugHunterSubmission(
        attempt_id=attempt.id,
        user_id=user.id,
        language=language,
        code=code,
        is_submit=True,
        verdict=exec_res.verdict,
        passed_count=exec_res.passed_count,
        total_count=exec_res.total_count,
        runtime_ms=exec_res.runtime_ms,
        memory_kb=exec_res.memory_kb,
        error_output=exec_res.error_output,
    )
    db.add(sub)

    stats = _get_or_create_stats(db, user.id)
    stats.total_submissions += 1

    is_accepted = exec_res.verdict == "Accepted"
    now = _now()
    started = _ensure_utc(attempt.started_at) or now
    elapsed = max(1, int((now - started).total_seconds()))

    score, breakdown = _compute_solo_score(
        is_accepted=is_accepted,
        all_hidden_passed=(exec_res.passed_count == exec_res.total_count),
        is_first_attempt=(attempt.attempts_count == 1),
        hints_used=attempt.hints_used,
        completion_seconds=elapsed,
    )

    if is_accepted:
        attempt.status = "completed"
        attempt.is_solved = True
        attempt.score = score
        attempt.completion_seconds = elapsed
        attempt.completed_at = now

        stats.solo_completed += 1
        stats.accepted_submissions += 1
        stats.total_score += score
        if score > stats.highest_score:
            stats.highest_score = score

        solved_times = [
            a.completion_seconds
            for a in db.query(BugHunterAttempt)
            .filter(
                BugHunterAttempt.user_id == user.id,
                BugHunterAttempt.is_solved.is_(True),
                BugHunterAttempt.completion_seconds.isnot(None),
            )
            .all()
        ]
        solved_times.append(elapsed)
        stats.avg_completion_seconds = round(sum(solved_times) / len(solved_times), 1)

        # Update favourite language
        all_user_subs = (
            db.query(BugHunterSubmission.language)
            .filter(BugHunterSubmission.user_id == user.id)
            .all()
        )
        lang_counts: dict[str, int] = {language: 1}
        for (lang_val,) in all_user_subs:
            lang_counts[lang_val] = lang_counts.get(lang_val, 0) + 1
        stats.favourite_language = max(lang_counts, key=lambda k: lang_counts[k])

    stats.updated_at = now
    db.commit()
    db.refresh(attempt)

    if is_accepted:
        from app.services.bug_hunter_phase4_service import evaluate_and_unlock_achievements
        evaluate_and_unlock_achievements(db, user.id, last_solve_seconds=elapsed)

    return {
        "verdict": exec_res.verdict,
        "passed_count": exec_res.passed_count,
        "total_count": exec_res.total_count,
        "runtime_ms": exec_res.runtime_ms,
        "memory_kb": exec_res.memory_kb,
        "error_output": exec_res.error_output,
        "score_breakdown": breakdown,
        "attempt": serialize_attempt(db, attempt),
    }


def get_user_stats_and_history(db: DBSession, user: User) -> dict[str, Any]:
    stats = _get_or_create_stats(db, user.id)
    accuracy = (
        round((stats.accepted_submissions / stats.total_submissions) * 100, 1)
        if stats.total_submissions > 0
        else 0.0
    )
    recent_attempts = (
        db.query(BugHunterAttempt)
        .filter(BugHunterAttempt.user_id == user.id)
        .order_by(BugHunterAttempt.started_at.desc())
        .limit(20)
        .all()
    )
    return {
        "stats": {
            "total_attempts": stats.total_attempts,
            "solo_completed": stats.solo_completed,
            "duel_matches": stats.duel_matches,
            "duel_wins": stats.duel_wins,
            "duel_losses": stats.duel_losses,
            "duel_draws": stats.duel_draws,
            "blitz_best_score": stats.blitz_best_score,
            "boss_completions": stats.boss_completions,
            "boss_achievements": json.loads(stats.boss_achievements_json or "[]"),
            "total_submissions": stats.total_submissions,
            "accepted_submissions": stats.accepted_submissions,
            "accuracy": accuracy,
            "total_score": stats.total_score,
            "highest_score": stats.highest_score,
            "avg_completion_seconds": stats.avg_completion_seconds,
            "favourite_language": stats.favourite_language,
        },
        "recent_attempts": [serialize_attempt(db, a) for a in recent_attempts],
    }
