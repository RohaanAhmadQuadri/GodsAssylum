from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.models.bug_hunter import (
    BugHunterDuelMatch,
    BugHunterDuelQueue,
    BugHunterDuelSubmission,
    BugHunterUserStats,
)
from app.models.user import User
from app.services.bug_hunter_service import (
    _get_or_create_stats,
    _pick_challenge,
    _serialize_challenge,
)
from app.services.code_executor import execute_submission
from app.websocket.chat_manager import chat_ws_manager


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _user_brief(user: User | None) -> dict[str, Any] | None:
    if not user:
        return None
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "avatar_url": f"/api/uploads/avatars/{user.avatar_filename}" if user.avatar_filename else None,
    }


def _serialize_duel_sub(sub: BugHunterDuelSubmission, reveal_code: bool) -> dict[str, Any]:
    return {
        "id": sub.id,
        "match_id": sub.match_id,
        "user_id": sub.user_id,
        "language": sub.language,
        "code": sub.code if reveal_code else None,
        "is_submit": sub.is_submit,
        "verdict": sub.verdict if reveal_code else "Submitted",
        "passed_count": sub.passed_count if reveal_code else None,
        "total_count": sub.total_count if reveal_code else None,
        "runtime_ms": sub.runtime_ms if reveal_code else None,
        "memory_kb": sub.memory_kb if reveal_code else None,
        "error_output": sub.error_output if reveal_code else None,
        "created_at": sub.created_at.isoformat() if sub.created_at else None,
    }


def serialize_duel_match(
    db: DBSession,
    match: BugHunterDuelMatch,
    viewer_id: str,
) -> dict[str, Any]:
    now = _now()
    expires_at = _ensure_utc(match.expires_at)
    remaining_seconds = 0
    if match.status == "active" and expires_at is not None:
        remaining_seconds = max(0, int((expires_at - now).total_seconds()))

    subs = (
        db.query(BugHunterDuelSubmission)
        .filter(
            BugHunterDuelSubmission.match_id == match.id,
            BugHunterDuelSubmission.is_submit.is_(True),
        )
        .order_by(BugHunterDuelSubmission.created_at.asc())
        .all()
    )

    is_completed = match.status == "completed"
    viewer_hints = (
        match.player_1_hints if viewer_id == match.player_1_id else match.player_2_hints
    )

    p1_subs = [s for s in subs if s.user_id == match.player_1_id]
    p2_subs = [s for s in subs if s.user_id == match.player_2_id]
    p1_solved = any(s.verdict == "Accepted" for s in p1_subs)
    p2_solved = any(s.verdict == "Accepted" for s in p2_subs)

    return {
        "id": match.id,
        "difficulty": match.difficulty,
        "category": match.category,
        "language": match.language,
        "status": match.status,
        "duration_seconds": match.duration_seconds,
        "remaining_seconds": remaining_seconds,
        "player_1_hints": match.player_1_hints,
        "player_2_hints": match.player_2_hints,
        "player_1_score": match.player_1_score,
        "player_2_score": match.player_2_score,
        "winner_id": match.winner_id,
        "is_draw": match.is_draw,
        "win_reason": match.win_reason,
        "created_at": match.created_at.isoformat() if match.created_at else None,
        "started_at": match.started_at.isoformat() if match.started_at else None,
        "expires_at": match.expires_at.isoformat() if match.expires_at else None,
        "ended_at": match.ended_at.isoformat() if match.ended_at else None,
        "player_1": _user_brief(match.player_1),
        "player_2": _user_brief(match.player_2),
        "player_1_submitted": len(p1_subs) > 0,
        "player_2_submitted": len(p2_subs) > 0,
        "player_1_solved": p1_solved,
        "player_2_solved": p2_solved,
        "challenge": _serialize_challenge(
            match.challenge,
            hints_used=viewer_hints,
            reveal_solution=is_completed,
        ),
        "submissions": [
            _serialize_duel_sub(s, reveal_code=(is_completed or s.user_id == viewer_id))
            for s in subs
        ],
    }


def get_authorized_duel(db: DBSession, match_id: str, user: User) -> BugHunterDuelMatch:
    match = db.query(BugHunterDuelMatch).filter(BugHunterDuelMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Bug Duel match not found.")
    if not match.has_player(user.id) and user.role != "admin":
        raise HTTPException(status_code=403, detail="You are not a participant in this Bug Duel.")
    return match


async def _broadcast_duel(match: BugHunterDuelMatch, db: DBSession, event_type: str) -> None:
    await chat_ws_manager.broadcast_to_user(
        match.player_1_id,
        {"type": event_type, "match": serialize_duel_match(db, match, match.player_1_id)},
    )
    await chat_ws_manager.broadcast_to_user(
        match.player_2_id,
        {"type": event_type, "match": serialize_duel_match(db, match, match.player_2_id)},
    )


def _compute_duel_scores_and_winner(
    db: DBSession,
    match: BugHunterDuelMatch,
) -> tuple[int, int, str | None, bool, str]:
    subs = (
        db.query(BugHunterDuelSubmission)
        .filter(
            BugHunterDuelSubmission.match_id == match.id,
            BugHunterDuelSubmission.is_submit.is_(True),
        )
        .order_by(BugHunterDuelSubmission.created_at.asc())
        .all()
    )

    accepted_subs = [s for s in subs if s.verdict == "Accepted"]
    first_accepted_user = accepted_subs[0].user_id if accepted_subs else None

    def score_for(uid: str, hints_used: int) -> tuple[int, BugHunterDuelSubmission | None]:
        user_subs = [s for s in subs if s.user_id == uid]
        acc = next((s for s in user_subs if s.verdict == "Accepted"), None)
        if not acc:
            return 0, None
        wrong_count = sum(1 for s in user_subs if s.verdict != "Accepted")
        all_passed = acc.passed_count == acc.total_count
        pts = (
            100
            + (50 if all_passed else 0)
            + (30 if first_accepted_user == uid else 0)
            - (20 * wrong_count)
            - (10 * hints_used)
        )
        return max(10, pts), acc

    p1_score, p1_acc = score_for(match.player_1_id, match.player_1_hints)
    p2_score, p2_acc = score_for(match.player_2_id, match.player_2_hints)

    if p1_acc is None and p2_acc is None:
        return p1_score, p2_score, None, True, "Neither player fixed the bug in time."
    if p1_acc is not None and p2_acc is None:
        return p1_score, p2_score, match.player_1_id, False, f"@{match.player_1.username} solved the bug ({p1_score} pts)."
    if p2_acc is not None and p1_acc is None:
        return p1_score, p2_score, match.player_2_id, False, f"@{match.player_2.username} solved the bug ({p2_score} pts)."

    # Both solved: compare scores, then earliest accepted submission
    if p1_score > p2_score:
        return p1_score, p2_score, match.player_1_id, False, f"Higher score: {p1_score} vs {p2_score} pts."
    if p2_score > p1_score:
        return p1_score, p2_score, match.player_2_id, False, f"Higher score: {p2_score} vs {p1_score} pts."

    t1 = _ensure_utc(p1_acc.created_at) or _now()
    t2 = _ensure_utc(p2_acc.created_at) or _now()
    if t1 <= t2:
        return p1_score, p2_score, match.player_1_id, False, f"Tied at {p1_score} pts — won by earlier fix."
    return p1_score, p2_score, match.player_2_id, False, f"Tied at {p2_score} pts — won by earlier fix."


def _record_duel_stats(db: DBSession, match: BugHunterDuelMatch) -> None:
    for uid, pts in (
        (match.player_1_id, match.player_1_score),
        (match.player_2_id, match.player_2_score),
    ):
        stats: BugHunterUserStats = _get_or_create_stats(db, uid)
        stats.duel_matches += 1
        if match.is_draw:
            stats.duel_draws += 1
        elif match.winner_id == uid:
            stats.duel_wins += 1
        else:
            stats.duel_losses += 1
        stats.total_score += pts
        if pts > stats.highest_score:
            stats.highest_score = pts
        stats.updated_at = _now()


async def finalize_duel(
    db: DBSession,
    match: BugHunterDuelMatch,
    reason_override: str | None = None,
) -> BugHunterDuelMatch:
    if match.status != "active":
        return match

    p1_score, p2_score, winner_id, is_draw, reason = _compute_duel_scores_and_winner(db, match)
    match.player_1_score = p1_score
    match.player_2_score = p2_score
    match.winner_id = winner_id
    match.is_draw = is_draw
    match.win_reason = reason_override or reason
    match.status = "completed"
    match.ended_at = _now()

    _record_duel_stats(db, match)
    db.commit()
    db.refresh(match)

    from app.services.bug_hunter_phase4_service import evaluate_and_unlock_achievements
    if match.winner_id:
        evaluate_and_unlock_achievements(db, match.winner_id)

    await _broadcast_duel(match, db, "bug_hunter_duel_finished")
    return match


async def check_and_finalize_duel_timeout(db: DBSession, match: BugHunterDuelMatch) -> BugHunterDuelMatch:
    if match.status != "active":
        return match
    expires_at = _ensure_utc(match.expires_at)
    if expires_at is not None and _now() >= expires_at:
        return await finalize_duel(db, match)
    return match


async def create_duel_challenge(
    db: DBSession,
    challenger: User,
    opponent_id: str,
    difficulty: str = "Easy",
    category: str = "Any",
    language: str = "python",
    duration_seconds: int = 300,
) -> dict[str, Any]:
    if opponent_id == challenger.id:
        raise HTTPException(status_code=400, detail="You cannot challenge yourself.")

    opponent = db.query(User).filter(User.id == opponent_id).first()
    if not opponent or opponent.status != "active":
        raise HTTPException(status_code=404, detail="Opponent not found or inactive.")

    challenge = _pick_challenge(
        db, difficulty=difficulty, category=category, user_ids=[challenger.id, opponent.id]
    )
    match = BugHunterDuelMatch(
        challenge_id=challenge.id,
        player_1_id=challenger.id,
        player_2_id=opponent.id,
        difficulty=challenge.difficulty,
        category=challenge.category,
        language=language,
        status="pending",
        duration_seconds=duration_seconds,
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    await chat_ws_manager.broadcast_to_user(
        opponent.id,
        {"type": "bug_hunter_duel_challenge", "match": serialize_duel_match(db, match, opponent.id)},
    )
    return serialize_duel_match(db, match, challenger.id)


async def accept_duel_challenge(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_duel(db, match_id, user)
    if match.player_2_id != user.id:
        raise HTTPException(status_code=403, detail="Only the challenged player can accept.")
    if match.status != "pending":
        raise HTTPException(status_code=400, detail=f"Challenge is already {match.status}.")

    now = _now()
    match.status = "active"
    match.started_at = now
    match.expires_at = now + timedelta(seconds=match.duration_seconds)
    db.commit()
    db.refresh(match)

    await _broadcast_duel(match, db, "bug_hunter_duel_started")
    return serialize_duel_match(db, match, user.id)


async def decline_duel_challenge(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_duel(db, match_id, user)
    if match.status != "pending":
        raise HTTPException(status_code=400, detail=f"Challenge is already {match.status}.")

    match.status = "declined" if match.player_2_id == user.id else "cancelled"
    match.ended_at = _now()
    db.commit()
    db.refresh(match)

    await _broadcast_duel(match, db, "bug_hunter_duel_declined")
    return serialize_duel_match(db, match, user.id)


async def join_duel_queue(
    db: DBSession,
    user: User,
    difficulty: str = "Any",
    category: str = "Any",
    language: str = "python",
) -> dict[str, Any]:
    # Prevent duplicate active/queued match creation
    existing_q = db.query(BugHunterDuelQueue).filter(BugHunterDuelQueue.user_id == user.id).first()
    if existing_q:
        return {"queued": True, "match": None}

    # Find compatible queued opponent (same language)
    opp_q = (
        db.query(BugHunterDuelQueue)
        .filter(
            BugHunterDuelQueue.user_id != user.id,
            BugHunterDuelQueue.language == language,
        )
        .order_by(BugHunterDuelQueue.created_at.asc())
        .first()
    )

    if opp_q:
        opp_id = opp_q.user_id
        chosen_diff = difficulty if difficulty != "Any" else opp_q.difficulty
        chosen_cat = category if category != "Any" else opp_q.category
        db.delete(opp_q)

        challenge = _pick_challenge(
            db, difficulty=chosen_diff, category=chosen_cat, user_ids=[opp_id, user.id]
        )
        now = _now()
        match = BugHunterDuelMatch(
            challenge_id=challenge.id,
            player_1_id=opp_id,
            player_2_id=user.id,
            difficulty=challenge.difficulty,
            category=challenge.category,
            language=language,
            status="active",
            duration_seconds=300,
            started_at=now,
            expires_at=now + timedelta(seconds=300),
        )
        db.add(match)
        db.commit()
        db.refresh(match)

        await _broadcast_duel(match, db, "bug_hunter_duel_started")
        return {"queued": False, "match": serialize_duel_match(db, match, user.id)}

    entry = BugHunterDuelQueue(
        user_id=user.id,
        difficulty=difficulty,
        category=category,
        language=language,
    )
    db.add(entry)
    db.commit()
    return {"queued": True, "match": None}


def leave_duel_queue(db: DBSession, user: User) -> dict[str, bool]:
    entry = db.query(BugHunterDuelQueue).filter(BugHunterDuelQueue.user_id == user.id).first()
    if entry:
        db.delete(entry)
        db.commit()
    return {"queued": False}


def run_duel_samples(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    match = get_authorized_duel(db, match_id, user)
    challenge = match.challenge
    all_cases = json.loads(challenge.test_cases_json)
    sample_cases = [c for c in all_cases if not c.get("hidden", False)] or all_cases[:1]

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

    sub = BugHunterDuelSubmission(
        match_id=match.id,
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


def request_duel_hint(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_duel(db, match_id, user)
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Bug Duel is not active.")
    all_hints = json.loads(match.challenge.hints_json)
    if user.id == match.player_1_id and match.player_1_hints < len(all_hints):
        match.player_1_hints += 1
        db.commit()
        db.refresh(match)
    elif user.id == match.player_2_id and match.player_2_hints < len(all_hints):
        match.player_2_hints += 1
        db.commit()
        db.refresh(match)
    return serialize_duel_match(db, match, user.id)


async def submit_duel_fix(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    match = get_authorized_duel(db, match_id, user)
    match = await check_and_finalize_duel_timeout(db, match)
    if match.status != "active":
        raise HTTPException(status_code=400, detail=f"Match is {match.status}.")

    already_solved = (
        db.query(BugHunterDuelSubmission)
        .filter(
            BugHunterDuelSubmission.match_id == match.id,
            BugHunterDuelSubmission.user_id == user.id,
            BugHunterDuelSubmission.is_submit.is_(True),
            BugHunterDuelSubmission.verdict == "Accepted",
        )
        .first()
    )
    if already_solved:
        raise HTTPException(status_code=409, detail="You have already solved this Bug Duel.")

    challenge = match.challenge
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

    sub = BugHunterDuelSubmission(
        match_id=match.id,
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
    if exec_res.verdict == "Accepted":
        stats.accepted_submissions += 1
    stats.updated_at = _now()
    db.commit()
    db.refresh(sub)

    # Notify both players of submission status (without leaking code)
    await _broadcast_duel(match, db, "bug_hunter_duel_submitted")

    # If both players have now solved the bug, finalize immediately
    solved_users = {
        row[0]
        for row in db.query(BugHunterDuelSubmission.user_id)
        .filter(
            BugHunterDuelSubmission.match_id == match.id,
            BugHunterDuelSubmission.is_submit.is_(True),
            BugHunterDuelSubmission.verdict == "Accepted",
        )
        .all()
    }
    if match.player_1_id in solved_users and match.player_2_id in solved_users:
        match = await finalize_duel(db, match)

    return {
        "submission": _serialize_duel_sub(sub, reveal_code=True),
        "match": serialize_duel_match(db, match, user.id),
    }


async def forfeit_duel(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_duel(db, match_id, user)
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Match is not active.")

    opp_id = match.player_2_id if match.player_1_id == user.id else match.player_1_id
    match.winner_id = opp_id
    match.is_draw = False
    match.win_reason = f"@{user.username} forfeited the Bug Duel."
    match.status = "completed"
    match.ended_at = _now()
    if opp_id == match.player_1_id:
        match.player_1_score = 100
    else:
        match.player_2_score = 100

    _record_duel_stats(db, match)
    db.commit()
    db.refresh(match)

    from app.services.bug_hunter_phase4_service import evaluate_and_unlock_achievements
    if match.winner_id:
        evaluate_and_unlock_achievements(db, match.winner_id)

    await _broadcast_duel(match, db, "bug_hunter_duel_finished")
    return serialize_duel_match(db, match, user.id)


def list_user_duels(db: DBSession, user: User) -> list[dict[str, Any]]:
    matches = (
        db.query(BugHunterDuelMatch)
        .filter(
            or_(
                BugHunterDuelMatch.player_1_id == user.id,
                BugHunterDuelMatch.player_2_id == user.id,
            )
        )
        .order_by(BugHunterDuelMatch.created_at.desc())
        .limit(30)
        .all()
    )
    return [serialize_duel_match(db, m, user.id) for m in matches]
