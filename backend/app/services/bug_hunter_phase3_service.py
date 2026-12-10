from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.models.bug_hunter import (
    BugHunterBlitzSession,
    BugHunterBossMatch,
    BugHunterChallenge,
)
from app.models.user import User
from app.services.bug_hunter_service import (
    _get_or_create_stats,
    _serialize_challenge,
    ensure_bug_hunter_catalogue,
)
from app.services.code_executor import execute_submission
from app.services.random_picker import pick_varied, shuffled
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


# ===========================================================================
# A. BUG BLITZ SERVICE
# ===========================================================================
DIFF_ORDER = {"Easy": 0, "Medium": 1, "Hard": 2}
BLITZ_BASE_POINTS = {"Easy": 100, "Medium": 150, "Hard": 200}


def _blitz_multiplier(streak: int) -> float:
    return 1.0 + 0.25 * min(max(0, streak - 1), 4)


def serialize_blitz_session(
    db: DBSession,
    sess: BugHunterBlitzSession,
    viewer_id: str,
) -> dict[str, Any]:
    now = _now()
    expires_at = _ensure_utc(sess.expires_at)
    rem = 0
    if sess.status == "active" and expires_at is not None:
        rem = max(0, int((expires_at - now).total_seconds()))

    challenge_ids: list[str] = json.loads(sess.challenge_ids_json)
    is_p1 = viewer_id == sess.player_1_id
    my_idx = sess.p1_index if is_p1 else sess.p2_index
    my_streak = sess.p1_streak if is_p1 else sess.p2_streak

    current_challenge = None
    if sess.status == "active" and my_idx < len(challenge_ids):
        ch = db.query(BugHunterChallenge).filter(BugHunterChallenge.id == challenge_ids[my_idx]).first()
        if ch:
            current_challenge = _serialize_challenge(ch, hints_used=0, reveal_solution=False)

    return {
        "id": sess.id,
        "mode": sess.mode,
        "language": sess.language,
        "status": sess.status,
        "duration_seconds": sess.duration_seconds,
        "remaining_seconds": rem,
        "total_rounds": len(challenge_ids),
        "player_1": _user_brief(sess.player_1),
        "player_2": _user_brief(sess.player_2),
        "p1_index": sess.p1_index,
        "p2_index": sess.p2_index,
        "p1_score": sess.p1_score,
        "p2_score": sess.p2_score,
        "p1_streak": sess.p1_streak,
        "p2_streak": sess.p2_streak,
        "p1_solved": sess.p1_solved,
        "p2_solved": sess.p2_solved,
        "my_multiplier": _blitz_multiplier(my_streak + 1) if my_streak > 0 else 1.0,
        "winner_id": sess.winner_id,
        "is_draw": sess.is_draw,
        "current_challenge": current_challenge,
        "started_at": sess.started_at.isoformat() if sess.started_at else None,
        "expires_at": sess.expires_at.isoformat() if sess.expires_at else None,
        "ended_at": sess.ended_at.isoformat() if sess.ended_at else None,
    }


def _get_authorized_blitz(db: DBSession, session_id: str, user: User) -> BugHunterBlitzSession:
    sess = db.query(BugHunterBlitzSession).filter(BugHunterBlitzSession.id == session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Bug Blitz session not found.")
    if sess.player_1_id != user.id and sess.player_2_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not a participant in this Bug Blitz session.")
    return sess


async def _broadcast_blitz(sess: BugHunterBlitzSession, db: DBSession, event_type: str) -> None:
    await chat_ws_manager.broadcast_to_user(
        sess.player_1_id,
        {"type": event_type, "session": serialize_blitz_session(db, sess, sess.player_1_id)},
    )
    if sess.player_2_id:
        await chat_ws_manager.broadcast_to_user(
            sess.player_2_id,
            {"type": event_type, "session": serialize_blitz_session(db, sess, sess.player_2_id)},
        )


async def finalize_blitz(db: DBSession, sess: BugHunterBlitzSession) -> BugHunterBlitzSession:
    if sess.status != "active":
        return sess
    sess.status = "completed"
    sess.ended_at = _now()
    if sess.mode == "multiplayer" and sess.player_2_id:
        if sess.p1_score > sess.p2_score:
            sess.winner_id = sess.player_1_id
            sess.is_draw = False
        elif sess.p2_score > sess.p1_score:
            sess.winner_id = sess.player_2_id
            sess.is_draw = False
        else:
            sess.winner_id = None
            sess.is_draw = True
    else:
        sess.winner_id = sess.player_1_id if sess.p1_solved > 0 else None
        sess.is_draw = False

    # Update blitz best score
    for uid, sc in ((sess.player_1_id, sess.p1_score), (sess.player_2_id, sess.p2_score)):
        if not uid:
            continue
        stats = _get_or_create_stats(db, uid)
        if sc > stats.blitz_best_score:
            stats.blitz_best_score = sc
        stats.total_score += sc
        if sc > stats.highest_score:
            stats.highest_score = sc
        stats.updated_at = _now()

    db.commit()
    db.refresh(sess)
    await _broadcast_blitz(sess, db, "bug_hunter_blitz_finished")
    return sess


async def check_blitz_timeout(db: DBSession, sess: BugHunterBlitzSession) -> BugHunterBlitzSession:
    if sess.status != "active":
        return sess
    exp = _ensure_utc(sess.expires_at)
    if exp is not None and _now() >= exp:
        return await finalize_blitz(db, sess)
    return sess


async def start_blitz_session(
    db: DBSession,
    user: User,
    language: str = "python",
    opponent_id: str | None = None,
    duration_seconds: int = 240,
) -> dict[str, Any]:
    ensure_bug_hunter_catalogue(db)
    pool = (
        db.query(BugHunterChallenge)
        .filter(~BugHunterChallenge.slug.startswith("boss-"))
        .all()
    )
    if not pool:
        raise HTTPException(status_code=500, detail="No challenges available for Bug Blitz.")

    # Deprioritize the opening challenges from the user's most recent Blitz session
    last_blitz = (
        db.query(BugHunterBlitzSession)
        .filter(
            or_(
                BugHunterBlitzSession.player_1_id == user.id,
                BugHunterBlitzSession.player_2_id == user.id,
            )
        )
        .order_by(BugHunterBlitzSession.created_at.desc())
        .first()
    )
    last_openers = set(json.loads(last_blitz.challenge_ids_json)[:3]) if last_blitz else set()

    # Shuffle with SystemRandom, then order Easy -> Medium -> Hard (fresh openers first)
    pool = shuffled(pool)
    ordered = sorted(
        pool,
        key=lambda c: (DIFF_ORDER.get(c.difficulty, 1), 1 if c.id in last_openers else 0),
    )
    challenge_ids = [c.id for c in ordered]

    is_mp = bool(opponent_id)
    if is_mp:
        if opponent_id == user.id:
            raise HTTPException(status_code=400, detail="Cannot challenge yourself.")
        opp = db.query(User).filter(User.id == opponent_id).first()
        if not opp or opp.status != "active":
            raise HTTPException(status_code=404, detail="Opponent not found or inactive.")

    now = _now()
    sess = BugHunterBlitzSession(
        mode="multiplayer" if is_mp else "solo",
        player_1_id=user.id,
        player_2_id=opponent_id if is_mp else None,
        language=language,
        status="pending" if is_mp else "active",
        duration_seconds=duration_seconds,
        challenge_ids_json=json.dumps(challenge_ids),
        started_at=None if is_mp else now,
        expires_at=None if is_mp else now + timedelta(seconds=duration_seconds),
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)

    if is_mp and opponent_id:
        await chat_ws_manager.broadcast_to_user(
            opponent_id,
            {"type": "bug_hunter_blitz_challenge", "session": serialize_blitz_session(db, sess, opponent_id)},
        )

    return serialize_blitz_session(db, sess, user.id)


async def accept_blitz_session(db: DBSession, session_id: str, user: User) -> dict[str, Any]:
    sess = _get_authorized_blitz(db, session_id, user)
    if sess.player_2_id != user.id:
        raise HTTPException(status_code=403, detail="Only the challenged player can accept.")
    if sess.status != "pending":
        raise HTTPException(status_code=400, detail=f"Session is already {sess.status}.")

    now = _now()
    sess.status = "active"
    sess.started_at = now
    sess.expires_at = now + timedelta(seconds=sess.duration_seconds)
    db.commit()
    db.refresh(sess)

    await _broadcast_blitz(sess, db, "bug_hunter_blitz_started")
    return serialize_blitz_session(db, sess, user.id)


async def submit_blitz_round(
    db: DBSession,
    session_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    sess = _get_authorized_blitz(db, session_id, user)
    sess = await check_blitz_timeout(db, sess)
    if sess.status != "active":
        raise HTTPException(status_code=400, detail=f"Bug Blitz session is {sess.status}.")

    challenge_ids: list[str] = json.loads(sess.challenge_ids_json)
    is_p1 = user.id == sess.player_1_id
    idx = sess.p1_index if is_p1 else sess.p2_index
    if idx >= len(challenge_ids):
        raise HTTPException(status_code=400, detail="You have completed all rounds.")

    ch = db.query(BugHunterChallenge).filter(BugHunterChallenge.id == challenge_ids[idx]).first()
    if not ch:
        raise HTTPException(status_code=500, detail="Challenge missing.")

    exec_res = execute_submission(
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
    awarded = 0

    if exec_res.verdict == "Accepted":
        stats.accepted_submissions += 1
        if is_p1:
            sess.p1_streak += 1
            mult = _blitz_multiplier(sess.p1_streak)
            awarded = int(round(BLITZ_BASE_POINTS.get(ch.difficulty, 100) * mult))
            sess.p1_score += awarded
            sess.p1_solved += 1
            sess.p1_index += 1
        else:
            sess.p2_streak += 1
            mult = _blitz_multiplier(sess.p2_streak)
            awarded = int(round(BLITZ_BASE_POINTS.get(ch.difficulty, 100) * mult))
            sess.p2_score += awarded
            sess.p2_solved += 1
            sess.p2_index += 1
    else:
        if is_p1:
            sess.p1_streak = 0
        else:
            sess.p2_streak = 0

    stats.updated_at = _now()
    db.commit()
    db.refresh(sess)

    # Auto-finish if solo completed all rounds, or both multiplayer players finished all rounds
    if sess.mode == "solo" and sess.p1_index >= len(challenge_ids):
        sess = await finalize_blitz(db, sess)
    elif sess.mode == "multiplayer":
        if sess.p1_index >= len(challenge_ids) and sess.p2_index >= len(challenge_ids):
            sess = await finalize_blitz(db, sess)
        else:
            await _broadcast_blitz(sess, db, "bug_hunter_blitz_progress")

    return {
        "verdict": exec_res.verdict,
        "passed_count": exec_res.passed_count,
        "total_count": exec_res.total_count,
        "awarded_points": awarded,
        "error_output": exec_res.error_output,
        "session": serialize_blitz_session(db, sess, user.id),
    }


def list_user_blitz_sessions(db: DBSession, user: User) -> list[dict[str, Any]]:
    rows = (
        db.query(BugHunterBlitzSession)
        .filter(
            or_(
                BugHunterBlitzSession.player_1_id == user.id,
                BugHunterBlitzSession.player_2_id == user.id,
            )
        )
        .order_by(BugHunterBlitzSession.created_at.desc())
        .limit(20)
        .all()
    )
    return [serialize_blitz_session(db, s, user.id) for s in rows]


# ===========================================================================
# B. BOSS HUNT SERVICE
# ===========================================================================
def serialize_boss_match(
    db: DBSession,
    match: BugHunterBossMatch,
    viewer_id: str,
) -> dict[str, Any]:
    now = _now()
    expires_at = _ensure_utc(match.expires_at)
    rem = 0
    if match.status == "active" and expires_at is not None:
        rem = max(0, int((expires_at - now).total_seconds()))

    is_p1 = viewer_id == match.player_1_id
    viewer_hints = match.p1_hints if is_p1 else match.p2_hints
    reveal = match.status == "completed"

    return {
        "id": match.id,
        "mode": match.mode,
        "language": match.language,
        "status": match.status,
        "duration_seconds": match.duration_seconds,
        "remaining_seconds": rem,
        "player_1": _user_brief(match.player_1),
        "player_2": _user_brief(match.player_2),
        "p1_hints": match.p1_hints,
        "p2_hints": match.p2_hints,
        "p1_score": match.p1_score,
        "p2_score": match.p2_score,
        "p1_solved": match.p1_solved,
        "p2_solved": match.p2_solved,
        "winner_id": match.winner_id,
        "is_draw": match.is_draw,
        "win_reason": match.win_reason,
        "challenge": _serialize_challenge(
            match.challenge,
            hints_used=viewer_hints,
            reveal_solution=reveal,
        ),
        "started_at": match.started_at.isoformat() if match.started_at else None,
        "expires_at": match.expires_at.isoformat() if match.expires_at else None,
        "ended_at": match.ended_at.isoformat() if match.ended_at else None,
    }


def _get_authorized_boss(db: DBSession, match_id: str, user: User) -> BugHunterBossMatch:
    match = db.query(BugHunterBossMatch).filter(BugHunterBossMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Boss Hunt match not found.")
    if match.player_1_id != user.id and match.player_2_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not a participant in this Boss Hunt.")
    return match


async def _broadcast_boss(match: BugHunterBossMatch, db: DBSession, event_type: str) -> None:
    await chat_ws_manager.broadcast_to_user(
        match.player_1_id,
        {"type": event_type, "match": serialize_boss_match(db, match, match.player_1_id)},
    )
    if match.player_2_id:
        await chat_ws_manager.broadcast_to_user(
            match.player_2_id,
            {"type": event_type, "match": serialize_boss_match(db, match, match.player_2_id)},
        )


def _award_boss_achievements(
    db: DBSession,
    user_id: str,
    difficulty: str,
    hints_used: int,
    score: int,
) -> list[str]:
    stats = _get_or_create_stats(db, user_id)
    stats.boss_completions += 1
    stats.total_score += score
    if score > stats.highest_score:
        stats.highest_score = score

    existing: list[str] = json.loads(stats.boss_achievements_json or "[]")
    unlocked: list[str] = []
    candidates = ["Boss Slayer"]
    if hints_used == 0:
        candidates.append("Zero-Hint Boss Clear")
    if difficulty == "Hard":
        candidates.append("Hard Boss Conqueror")

    for ach in candidates:
        if ach not in existing:
            existing.append(ach)
            unlocked.append(ach)
    stats.boss_achievements_json = json.dumps(existing)
    stats.updated_at = _now()
    db.commit()

    from app.services.bug_hunter_phase4_service import evaluate_and_unlock_achievements
    unlocked_global = evaluate_and_unlock_achievements(db, user_id)
    for ach in unlocked_global:
        if ach not in unlocked:
            unlocked.append(ach)
    return unlocked


async def finalize_boss_timeout(db: DBSession, match: BugHunterBossMatch) -> BugHunterBossMatch:
    if match.status != "active":
        return match
    exp = _ensure_utc(match.expires_at)
    if exp is None or _now() < exp:
        return match

    match.status = "completed"
    match.ended_at = _now()
    if match.p1_solved and not match.p2_solved:
        match.winner_id = match.player_1_id
        match.win_reason = "Completed Boss Hunt before timeout."
    elif match.p2_solved and not match.p1_solved:
        match.winner_id = match.player_2_id
        match.win_reason = "Completed Boss Hunt before timeout."
    else:
        match.is_draw = True
        match.win_reason = "Boss Hunt timed out."
    db.commit()
    db.refresh(match)
    await _broadcast_boss(match, db, "bug_hunter_boss_finished")
    return match


async def start_boss_hunt(
    db: DBSession,
    user: User,
    language: str = "python",
    difficulty: str = "Any",
    opponent_id: str | None = None,
    duration_seconds: int = 600,
) -> dict[str, Any]:
    ensure_bug_hunter_catalogue(db)
    q = db.query(BugHunterChallenge).filter(BugHunterChallenge.slug.startswith("boss-"))
    if difficulty and difficulty != "Any":
        q = q.filter(BugHunterChallenge.difficulty == difficulty)
    candidates = q.all()
    if not candidates:
        candidates = db.query(BugHunterChallenge).filter(BugHunterChallenge.slug.startswith("boss-")).all()
    if not candidates:
        raise HTTPException(status_code=500, detail="No Boss Hunt challenges available.")

    user_ids = [user.id, opponent_id] if opponent_id else [user.id]
    recent_boss_rows = (
        db.query(BugHunterBossMatch.challenge_id)
        .filter(
            or_(
                BugHunterBossMatch.player_1_id.in_(user_ids),
                BugHunterBossMatch.player_2_id.in_(user_ids),
            )
        )
        .order_by(BugHunterBossMatch.created_at.desc())
        .limit(8)
        .all()
    )
    boss_ch = pick_varied(candidates, [r[0] for r in recent_boss_rows])
    is_mp = bool(opponent_id)
    if is_mp:
        if opponent_id == user.id:
            raise HTTPException(status_code=400, detail="Cannot challenge yourself.")
        opp = db.query(User).filter(User.id == opponent_id).first()
        if not opp or opp.status != "active":
            raise HTTPException(status_code=404, detail="Opponent not found or inactive.")

    now = _now()
    match = BugHunterBossMatch(
        challenge_id=boss_ch.id,
        mode="multiplayer" if is_mp else "solo",
        player_1_id=user.id,
        player_2_id=opponent_id if is_mp else None,
        language=language,
        status="pending" if is_mp else "active",
        duration_seconds=duration_seconds,
        started_at=None if is_mp else now,
        expires_at=None if is_mp else now + timedelta(seconds=duration_seconds),
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    if is_mp and opponent_id:
        await chat_ws_manager.broadcast_to_user(
            opponent_id,
            {"type": "bug_hunter_boss_challenge", "match": serialize_boss_match(db, match, opponent_id)},
        )
    return serialize_boss_match(db, match, user.id)


async def accept_boss_hunt(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = _get_authorized_boss(db, match_id, user)
    if match.player_2_id != user.id:
        raise HTTPException(status_code=403, detail="Only the challenged player can accept.")
    if match.status != "pending":
        raise HTTPException(status_code=400, detail=f"Match is already {match.status}.")

    now = _now()
    match.status = "active"
    match.started_at = now
    match.expires_at = now + timedelta(seconds=match.duration_seconds)
    db.commit()
    db.refresh(match)
    await _broadcast_boss(match, db, "bug_hunter_boss_started")
    return serialize_boss_match(db, match, user.id)


def run_boss_samples(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    match = _get_authorized_boss(db, match_id, user)
    ch = match.challenge
    all_cases = json.loads(ch.test_cases_json)
    sample_cases = [c for c in all_cases if not c.get("hidden", False)] or all_cases[:1]
    res = execute_submission(
        language=language,
        code=code,
        function_name=ch.function_name,
        param_types=json.loads(ch.param_types_json),
        return_type=ch.return_type,
        test_cases=sample_cases,
        time_limit_ms=ch.time_limit_ms,
        memory_limit_mb=ch.memory_limit_mb,
        hide_hidden_details=False,
    )
    return {
        "verdict": res.verdict,
        "passed_count": res.passed_count,
        "total_count": res.total_count,
        "error_output": res.error_output,
    }


def request_boss_hint(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = _get_authorized_boss(db, match_id, user)
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Boss Hunt is not active.")
    all_hints = json.loads(match.challenge.hints_json)
    if user.id == match.player_1_id and match.p1_hints < len(all_hints):
        match.p1_hints += 1
    elif user.id == match.player_2_id and match.p2_hints < len(all_hints):
        match.p2_hints += 1
    db.commit()
    db.refresh(match)
    return serialize_boss_match(db, match, user.id)


async def submit_boss_fix(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    match = _get_authorized_boss(db, match_id, user)
    match = await finalize_boss_timeout(db, match)
    if match.status != "active":
        raise HTTPException(status_code=400, detail=f"Boss Hunt is {match.status}.")

    ch = match.challenge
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
    unlocked_achievements: list[str] = []

    if res.verdict == "Accepted":
        stats.accepted_submissions += 1
        is_p1 = user.id == match.player_1_id
        hints_used = match.p1_hints if is_p1 else match.p2_hints
        base = 400 if ch.difficulty == "Hard" else 300
        score = max(50, base - (10 * hints_used))

        if is_p1:
            match.p1_solved = True
            match.p1_score = score
        else:
            match.p2_solved = True
            match.p2_score = score

        unlocked_achievements = _award_boss_achievements(
            db, user.id, ch.difficulty, hints_used, score
        )

        # In solo OR first to defeat Boss in multiplayer, complete the Boss Hunt
        match.status = "completed"
        match.winner_id = user.id
        match.is_draw = False
        match.win_reason = f"@{user.username} defeated {ch.title} ({score} pts)!"
        match.ended_at = _now()

    stats.updated_at = _now()
    db.commit()
    db.refresh(match)

    if match.mode == "multiplayer" and match.status == "completed":
        await _broadcast_boss(match, db, "bug_hunter_boss_finished")

    return {
        "verdict": res.verdict,
        "passed_count": res.passed_count,
        "total_count": res.total_count,
        "error_output": res.error_output,
        "unlocked_achievements": unlocked_achievements,
        "match": serialize_boss_match(db, match, user.id),
    }


def list_user_boss_matches(db: DBSession, user: User) -> list[dict[str, Any]]:
    rows = (
        db.query(BugHunterBossMatch)
        .filter(
            or_(
                BugHunterBossMatch.player_1_id == user.id,
                BugHunterBossMatch.player_2_id == user.id,
            )
        )
        .order_by(BugHunterBossMatch.created_at.desc())
        .limit(20)
        .all()
    )
    return [serialize_boss_match(db, m, user.id) for m in rows]
