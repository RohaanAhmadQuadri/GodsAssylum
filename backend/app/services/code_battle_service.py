from __future__ import annotations

import json
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Sequence

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.games.code_problems_data import PROBLEMS_CATALOGUE
from app.models.code_battle import (
    CodeBattleMatch,
    CodeBattleQueue,
    CodeProblem,
    CodeSubmission,
)
from app.models.user import User
from app.services import chat_service, code_executor
from app.services.arena_service import POINTS_DRAW, POINTS_WIN
from app.services.chat_service import serialize_sender
from app.services.random_picker import pick_varied
from app.websocket.chat_manager import chat_ws_manager

CODE_BATTLE_WIN_POINTS = max(POINTS_WIN, 35)
CODE_BATTLE_DRAW_POINTS = max(POINTS_DRAW, 12)


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def ensure_problem_catalogue(db: DBSession) -> None:
    """Idempotently seed the curated LeetCode problem catalogue."""
    existing = {p.slug: p for p in db.query(CodeProblem).all()}
    changed = False
    for item in PROBLEMS_CATALOGUE:
        if item["slug"] in existing:
            continue
        payload_constraints = json.dumps(
            {
                "constraints": item["constraints"],
                "param_types": item["param_types"],
                "return_type": item["return_type"],
            }
        )
        prob = CodeProblem(
            slug=item["slug"],
            title=item["title"],
            difficulty=item["difficulty"],
            topic=item["topic"],
            description=item["description"],
            examples_json=json.dumps(item["examples"]),
            constraints_json=payload_constraints,
            leetcode_url=item["leetcode_url"],
            function_name=item["function_name"],
            starter_code_json=json.dumps(item["starter_code"]),
            test_cases_json=json.dumps(item["test_cases"]),
        )
        db.add(prob)
        changed = True
    if changed:
        db.commit()


def _pick_problem(
    db: DBSession,
    difficulty: str = "Any",
    topic: str = "Any",
    user_ids: Sequence[str] | None = None,
) -> CodeProblem:
    ensure_problem_catalogue(db)
    q = db.query(CodeProblem)
    if difficulty and difficulty != "Any":
        q = q.filter(CodeProblem.difficulty == difficulty)
    if topic and topic != "Any":
        q = q.filter(CodeProblem.topic == topic)
    candidates = q.all()
    if not candidates and topic != "Any":
        # Fallback to matching difficulty if exact topic+difficulty has no problem yet
        q2 = db.query(CodeProblem)
        if difficulty and difficulty != "Any":
            q2 = q2.filter(CodeProblem.difficulty == difficulty)
        candidates = q2.all()
    if not candidates:
        candidates = db.query(CodeProblem).all()
    if not candidates:
        raise HTTPException(status_code=500, detail="No coding problems available in catalogue.")

    recent_ids: list[str] = []
    if user_ids:
        recent_rows = (
            db.query(CodeBattleMatch.problem_id)
            .filter(
                or_(
                    CodeBattleMatch.player_1_id.in_(user_ids),
                    CodeBattleMatch.player_2_id.in_(user_ids),
                )
            )
            .order_by(CodeBattleMatch.created_at.desc())
            .limit(15)
            .all()
        )
        recent_ids = [r[0] for r in recent_rows]

    return pick_varied(candidates, recent_ids)


def _parse_problem(prob: CodeProblem, include_hidden: bool = False) -> dict[str, Any]:
    meta = json.loads(prob.constraints_json)
    constraints = meta.get("constraints", []) if isinstance(meta, dict) else meta
    param_types = meta.get("param_types", []) if isinstance(meta, dict) else []
    return_type = meta.get("return_type", "int") if isinstance(meta, dict) else "int"
    all_cases = json.loads(prob.test_cases_json)
    visible_cases = [c for c in all_cases if not c.get("hidden", False)]
    return {
        "id": prob.id,
        "slug": prob.slug,
        "title": prob.title,
        "difficulty": prob.difficulty,
        "topic": prob.topic,
        "description": prob.description,
        "examples": json.loads(prob.examples_json),
        "constraints": constraints,
        "param_types": param_types,
        "return_type": return_type,
        "leetcode_url": prob.leetcode_url,
        "function_name": prob.function_name,
        "starter_code": json.loads(prob.starter_code_json),
        "public_test_cases": visible_cases,
        "total_test_cases": len(all_cases),
        "time_limit_ms": prob.time_limit_ms,
        "memory_limit_mb": prob.memory_limit_mb,
        **({"test_cases": all_cases} if include_hidden else {}),
    }


def serialize_submission(sub: CodeSubmission) -> dict[str, Any]:
    created_at = _to_utc(sub.created_at)
    return {
        "id": sub.id,
        "match_id": sub.match_id,
        "user_id": sub.user_id,
        "language": sub.language,
        "is_submit": sub.is_submit,
        "verdict": sub.verdict,
        "passed_count": sub.passed_count,
        "total_count": sub.total_count,
        "runtime_ms": sub.runtime_ms,
        "memory_kb": sub.memory_kb,
        "error_output": sub.error_output,
        "created_at": created_at.isoformat() if created_at else None,
    }


def serialize_match(db: DBSession, match: CodeBattleMatch, viewer_id: str) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    expires_at = _to_utc(match.expires_at)
    remaining_seconds = 0
    if match.status == "active" and expires_at is not None:
        remaining_seconds = max(0, int((expires_at - now).total_seconds()))

    my_subs = (
        db.query(CodeSubmission)
        .filter(CodeSubmission.match_id == match.id, CodeSubmission.user_id == viewer_id)
        .order_by(CodeSubmission.created_at.desc())
        .limit(20)
        .all()
    )
    opp_id = match.player_2_id if match.player_1_id == viewer_id else match.player_1_id
    opp_attempts = (
        db.query(CodeSubmission)
        .filter(
            CodeSubmission.match_id == match.id,
            CodeSubmission.user_id == opp_id,
            CodeSubmission.is_submit.is_(True),
        )
        .count()
    )
    opp_accepted = (
        db.query(CodeSubmission)
        .filter(
            CodeSubmission.match_id == match.id,
            CodeSubmission.user_id == opp_id,
            CodeSubmission.is_submit.is_(True),
            CodeSubmission.verdict == "Accepted",
        )
        .first()
        is not None
    )
    my_accepted = any(s.is_submit and s.verdict == "Accepted" for s in my_subs)

    created_at = _to_utc(match.created_at)
    started_at = _to_utc(match.started_at)
    ended_at = _to_utc(match.ended_at)

    return {
        "id": match.id,
        "status": match.status,
        "difficulty": match.difficulty,
        "topic": match.topic,
        "duration_seconds": match.duration_seconds,
        "remaining_seconds": remaining_seconds,
        "winner_id": match.winner_id,
        "is_draw": match.is_draw,
        "win_reason": match.win_reason,
        "created_at": created_at.isoformat() if created_at else None,
        "started_at": started_at.isoformat() if started_at else None,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "ended_at": ended_at.isoformat() if ended_at else None,
        "player_1": serialize_sender(match.player_1).model_dump(mode="json") if match.player_1 else None,
        "player_2": serialize_sender(match.player_2).model_dump(mode="json") if match.player_2 else None,
        "problem": _parse_problem(match.problem, include_hidden=False) if match.problem else None,
        "my_submissions": [serialize_submission(s) for s in my_subs],
        "opponent_attempts": opp_attempts,
        "opponent_accepted": opp_accepted,
        "my_accepted": my_accepted,
    }


async def _announce_battle_to_group_chat(db: DBSession, match: CodeBattleMatch) -> None:
    """Announce completed Code Battle results in the Group Chat."""
    try:
        problem_title = match.problem.title if match.problem else "Coding Challenge"
        p1 = match.player_1.display_name or match.player_1.username
        p2 = match.player_2.display_name or match.player_2.username
        if match.is_draw:
            text = f"⚔️ Code Battle Draw: {p1} vs {p2} on \"{problem_title}\" ({match.difficulty}) — {match.win_reason or 'Time expired'}."
            sender = match.player_1
        else:
            winner = match.player_1 if match.winner_id == match.player_1_id else match.player_2
            loser = match.player_2 if match.winner_id == match.player_1_id else match.player_1
            w_name = winner.display_name or winner.username
            l_name = loser.display_name or loser.username
            text = f"🏆 Code Battle Victory: {w_name} defeated {l_name} on \"{problem_title}\" ({match.difficulty}) — {match.win_reason or 'Accepted'}!"
            sender = winner

        msg = chat_service.create_group_message(db=db, sender=sender, content=text)
        await chat_ws_manager.broadcast_to_room(
            "group",
            {"type": "group_message", "message": msg.model_dump(mode="json")},
        )
    except Exception:
        pass


def _award_match_stats(
    db: DBSession,
    match: CodeBattleMatch,
    winner_id: Optional[str],
    is_draw: bool,
) -> None:
    if match.player_1_id == match.player_2_id:
        return
    p1 = db.query(User).filter(User.id == match.player_1_id).first()
    p2 = db.query(User).filter(User.id == match.player_2_id).first()
    if not p1 or not p2:
        return

    p1.games_played += 1
    p2.games_played += 1

    if is_draw:
        p1.total_points += CODE_BATTLE_DRAW_POINTS
        p2.total_points += CODE_BATTLE_DRAW_POINTS
    elif winner_id == p1.id:
        p1.games_won += 1
        p2.games_lost += 1
        p1.total_points += CODE_BATTLE_WIN_POINTS
        p1.coding_rating += 25
        p2.coding_rating = max(800, p2.coding_rating - 15)
    elif winner_id == p2.id:
        p2.games_won += 1
        p1.games_lost += 1
        p2.total_points += CODE_BATTLE_WIN_POINTS
        p2.coding_rating += 25
        p1.coding_rating = max(800, p1.coding_rating - 15)


async def check_and_finalize_timeout(db: DBSession, match: CodeBattleMatch) -> CodeBattleMatch:
    if match.status != "active" or match.expires_at is None:
        return match
    now = datetime.now(timezone.utc)
    expires_at = _to_utc(match.expires_at)
    if expires_at and now >= expires_at:
        match.status = "completed"
        match.is_draw = True
        match.winner_id = None
        match.win_reason = "Time expired without an Accepted solution"
        match.ended_at = expires_at
        _award_match_stats(db, match, winner_id=None, is_draw=True)
        db.commit()
        db.refresh(match)
        await _announce_battle_to_group_chat(db, match)
        for uid in (match.player_1_id, match.player_2_id):
            await chat_ws_manager.broadcast_to_user(
                uid,
                {"type": "code_battle_update", "match": serialize_match(db, match, uid)},
            )
    return match


def _get_authorized_match(db: DBSession, match_id: str, user: User) -> CodeBattleMatch:
    match = db.query(CodeBattleMatch).filter(CodeBattleMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Code Battle match not found.")
    if not match.has_player(user.id):
        raise HTTPException(status_code=403, detail="You are not a participant in this Code Battle.")
    return match


async def join_quick_match(
    db: DBSession,
    user: User,
    difficulty: str,
    topic: str,
    language: str,
) -> dict[str, Any]:
    # Check for compatible queued opponent
    queue_entries = (
        db.query(CodeBattleQueue)
        .filter(CodeBattleQueue.user_id != user.id)
        .order_by(CodeBattleQueue.created_at.asc())
        .all()
    )
    matched_entry: Optional[CodeBattleQueue] = None
    for entry in queue_entries:
        diff_ok = difficulty == "Any" or entry.difficulty == "Any" or entry.difficulty == difficulty
        topic_ok = topic == "Any" or entry.topic == "Any" or entry.topic == topic
        if diff_ok and topic_ok:
            matched_entry = entry
            break

    if matched_entry:
        eff_diff = difficulty if difficulty != "Any" else matched_entry.difficulty
        eff_topic = topic if topic != "Any" else matched_entry.topic
        problem = _pick_problem(
            db, difficulty=eff_diff, topic=eff_topic, user_ids=[matched_entry.user_id, user.id]
        )
        now = datetime.now(timezone.utc)
        duration = 900
        match = CodeBattleMatch(
            problem_id=problem.id,
            player_1_id=matched_entry.user_id,
            player_2_id=user.id,
            difficulty=problem.difficulty,
            topic=problem.topic,
            status="active",
            duration_seconds=duration,
            started_at=now,
            expires_at=now + timedelta(seconds=duration),
        )
        db.delete(matched_entry)
        db.query(CodeBattleQueue).filter(CodeBattleQueue.user_id == user.id).delete()
        db.add(match)
        db.commit()
        db.refresh(match)

        for uid in (match.player_1_id, match.player_2_id):
            await chat_ws_manager.broadcast_to_user(
                uid,
                {"type": "code_battle_started", "match": serialize_match(db, match, uid)},
            )
        return {"queued": False, "match": serialize_match(db, match, user.id)}

    # Upsert queue entry
    existing = db.query(CodeBattleQueue).filter(CodeBattleQueue.user_id == user.id).first()
    if existing:
        existing.difficulty = difficulty
        existing.topic = topic
        existing.language = language
        existing.created_at = datetime.now(timezone.utc)
    else:
        db.add(
            CodeBattleQueue(
                user_id=user.id,
                difficulty=difficulty,
                topic=topic,
                language=language,
            )
        )
    db.commit()
    return {"queued": True, "difficulty": difficulty, "topic": topic, "language": language}


def leave_quick_match(db: DBSession, user: User) -> dict[str, Any]:
    db.query(CodeBattleQueue).filter(CodeBattleQueue.user_id == user.id).delete()
    db.commit()
    return {"queued": False}


async def create_challenge(
    db: DBSession,
    challenger: User,
    opponent_id: str,
    difficulty: str,
    topic: str,
    duration_seconds: int = 900,
) -> dict[str, Any]:
    if opponent_id == challenger.id:
        raise HTTPException(status_code=400, detail="You cannot challenge yourself.")
    opponent = db.query(User).filter(User.id == opponent_id, User.status == "active").first()
    if not opponent:
        raise HTTPException(status_code=404, detail="Opponent not found or inactive.")

    problem = _pick_problem(
        db, difficulty=difficulty, topic=topic, user_ids=[challenger.id, opponent.id]
    )
    match = CodeBattleMatch(
        problem_id=problem.id,
        player_1_id=challenger.id,
        player_2_id=opponent.id,
        difficulty=problem.difficulty,
        topic=problem.topic,
        status="pending",
        duration_seconds=duration_seconds,
    )
    db.add(match)
    db.commit()
    db.refresh(match)

    await chat_ws_manager.broadcast_to_user(
        opponent.id,
        {"type": "code_battle_challenge", "match": serialize_match(db, match, opponent.id)},
    )
    return serialize_match(db, match, challenger.id)


async def accept_challenge(db: DBSession, match_id: str, actor: User) -> dict[str, Any]:
    match = _get_authorized_match(db, match_id, actor)
    if match.player_2_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the challenged player can accept.")
    if match.status != "pending":
        raise HTTPException(status_code=400, detail=f"Match is '{match.status}', not pending.")

    p1 = db.query(User).filter(User.id == match.player_1_id, User.status == "active").first()
    p2 = db.query(User).filter(User.id == match.player_2_id, User.status == "active").first()
    if not p1 or not p2:
        raise HTTPException(status_code=400, detail="Both participants must be active members.")

    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=match.duration_seconds)

    # Atomic conditional update prevents simultaneous double-acceptance race conditions
    updated_rows = (
        db.query(CodeBattleMatch)
        .filter(CodeBattleMatch.id == match.id, CodeBattleMatch.status == "pending")
        .update(
            {
                CodeBattleMatch.status: "active",
                CodeBattleMatch.started_at: now,
                CodeBattleMatch.expires_at: expires,
            },
            synchronize_session=False,
        )
    )
    if updated_rows == 0:
        db.rollback()
        raise HTTPException(status_code=409, detail="Challenge is no longer pending.")

    db.commit()
    db.refresh(match)

    for uid in (match.player_1_id, match.player_2_id):
        await chat_ws_manager.broadcast_to_user(
            uid,
            {"type": "code_battle_started", "match": serialize_match(db, match, uid)},
        )
    return serialize_match(db, match, actor.id)


async def decline_or_cancel(db: DBSession, match_id: str, actor: User) -> dict[str, Any]:
    match = _get_authorized_match(db, match_id, actor)
    if match.status == "pending":
        match.status = "declined" if match.player_2_id == actor.id else "cancelled"
        match.ended_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(match)
    elif match.status == "active":
        # Forfeit active battle -> opponent wins
        opp_id = match.player_2_id if match.player_1_id == actor.id else match.player_1_id
        match.status = "completed"
        match.winner_id = opp_id
        match.is_draw = False
        match.win_reason = f"Opponent ({actor.display_name or actor.username}) forfeited"
        match.ended_at = datetime.now(timezone.utc)
        _award_match_stats(db, match, winner_id=opp_id, is_draw=False)
        db.commit()
        db.refresh(match)
        await _announce_battle_to_group_chat(db, match)
    else:
        raise HTTPException(status_code=400, detail="Match is already finished.")

    for uid in (match.player_1_id, match.player_2_id):
        await chat_ws_manager.broadcast_to_user(
            uid,
            {"type": "code_battle_update", "match": serialize_match(db, match, uid)},
        )
    return serialize_match(db, match, actor.id)


async def run_code(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
    custom_input: Optional[list[Any]] = None,
) -> dict[str, Any]:
    match = _get_authorized_match(db, match_id, user)
    match = await check_and_finalize_timeout(db, match)
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Match is not active.")

    parsed = _parse_problem(match.problem, include_hidden=True)
    if custom_input is not None:
        if len(custom_input) != len(parsed["param_types"]):
            raise HTTPException(
                status_code=400,
                detail=f"Custom input must provide {len(parsed['param_types'])} argument(s): {parsed['param_types']}.",
            )
        cases = [{"input": custom_input, "expected": None, "hidden": False}]
    else:
        cases = parsed["public_test_cases"]

    res = code_executor.execute_submission(
        language=language,
        code=code,
        function_name=parsed["function_name"],
        param_types=parsed["param_types"],
        return_type=parsed["return_type"],
        test_cases=cases,
        time_limit_ms=parsed["time_limit_ms"],
        memory_limit_mb=parsed["memory_limit_mb"],
        hide_hidden_details=False,
    )

    verdict = res.verdict
    if custom_input is not None and verdict == "Wrong Answer":
        verdict = "Executed"

    sub = CodeSubmission(
        match_id=match.id,
        user_id=user.id,
        language=language,
        code=code,
        is_submit=False,
        verdict=verdict,
        passed_count=res.passed_count,
        total_count=res.total_count,
        runtime_ms=res.runtime_ms,
        memory_kb=res.memory_kb,
        error_output=res.error_output,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    return {
        "submission": serialize_submission(sub),
        "case_results": res.case_results,
    }


async def submit_solution(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    match = _get_authorized_match(db, match_id, user)
    match = await check_and_finalize_timeout(db, match)
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Match is no longer active.")

    parsed = _parse_problem(match.problem, include_hidden=True)
    res = code_executor.execute_submission(
        language=language,
        code=code,
        function_name=parsed["function_name"],
        param_types=parsed["param_types"],
        return_type=parsed["return_type"],
        test_cases=parsed["test_cases"],
        time_limit_ms=parsed["time_limit_ms"],
        memory_limit_mb=parsed["memory_limit_mb"],
        hide_hidden_details=True,
    )

    # Refresh match to prevent race if opponent just solved it milliseconds ago
    db.refresh(match)
    if match.status != "active":
        raise HTTPException(status_code=409, detail="Match already completed while judging.")

    sub = CodeSubmission(
        match_id=match.id,
        user_id=user.id,
        language=language,
        code=code,
        is_submit=True,
        verdict=res.verdict,
        passed_count=res.passed_count,
        total_count=res.total_count,
        runtime_ms=res.runtime_ms,
        memory_kb=res.memory_kb,
        error_output=res.error_output,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    if res.verdict == "Accepted":
        match.status = "completed"
        match.winner_id = user.id
        match.is_draw = False
        match.win_reason = f"Accepted ({language}) · {res.runtime_ms} ms"
        match.ended_at = sub.created_at
        _award_match_stats(db, match, winner_id=user.id, is_draw=False)
        db.commit()
        db.refresh(match)
        if match.player_1_id != match.player_2_id:
            await _announce_battle_to_group_chat(db, match)

    for uid in (match.player_1_id, match.player_2_id):
        await chat_ws_manager.broadcast_to_user(
            uid,
            {"type": "code_battle_update", "match": serialize_match(db, match, uid)},
        )

    return {
        "submission": serialize_submission(sub),
        "case_results": res.case_results,
        "match": serialize_match(db, match, user.id),
    }


def start_solo_practice(
    db: DBSession,
    user: User,
    difficulty: str = "Any",
    topic: str = "Any",
    problem_id: Optional[str] = None,
) -> dict[str, Any]:
    ensure_problem_catalogue(db)
    if problem_id:
        problem = db.query(CodeProblem).filter(CodeProblem.id == problem_id).first()
        if not problem:
            raise HTTPException(status_code=404, detail="Problem not found.")
    else:
        problem = _pick_problem(db, difficulty=difficulty, topic=topic, user_ids=[user.id])

    now = datetime.now(timezone.utc)
    duration = 3600
    match = CodeBattleMatch(
        problem_id=problem.id,
        player_1_id=user.id,
        player_2_id=user.id,
        difficulty=problem.difficulty,
        topic=problem.topic,
        status="active",
        duration_seconds=duration,
        started_at=now,
        expires_at=now + timedelta(seconds=duration),
    )
    db.add(match)
    db.commit()
    db.refresh(match)
    return serialize_match(db, match, user.id)


def list_user_matches(db: DBSession, user: User) -> list[dict[str, Any]]:
    rows = (
        db.query(CodeBattleMatch)
        .filter(
            or_(
                CodeBattleMatch.player_1_id == user.id,
                CodeBattleMatch.player_2_id == user.id,
            )
        )
        .order_by(CodeBattleMatch.created_at.desc())
        .limit(30)
        .all()
    )
    return [serialize_match(db, m, user.id) for m in rows]


def get_user_code_battle_stats(db: DBSession, user: User) -> dict[str, Any]:
    completed = (
        db.query(CodeBattleMatch)
        .filter(
            CodeBattleMatch.status == "completed",
            or_(
                CodeBattleMatch.player_1_id == user.id,
                CodeBattleMatch.player_2_id == user.id,
            ),
        )
        .all()
    )
    wins = sum(1 for m in completed if not m.is_draw and m.winner_id == user.id)
    draws = sum(1 for m in completed if m.is_draw)
    losses = len(completed) - wins - draws
    total = len(completed)
    win_rate = round((wins / total) * 100, 1) if total > 0 else 0.0

    subs = (
        db.query(CodeSubmission.language)
        .filter(CodeSubmission.user_id == user.id)
        .all()
    )
    fav_lang = user.preferred_language
    if subs:
        fav_lang = Counter(s[0] for s in subs).most_common(1)[0][0]

    achievements: list[str] = []
    if wins >= 1:
        achievements.append("First Blood (Code Battle)")
    if wins >= 5:
        achievements.append("Algorithm Tactician")
    if user.coding_rating >= 1300:
        achievements.append("Syndicate Architect")

    return {
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "total_battles": total,
        "win_rate": win_rate,
        "coding_rating": user.coding_rating,
        "favourite_language": fav_lang or "python",
        "leetcode_username": user.leetcode_username,
        "leetcode_profile_url": (
            f"https://leetcode.com/u/{user.leetcode_username}/"
            if user.leetcode_username
            else None
        ),
        "achievements": achievements,
    }


def fetch_public_leetcode_stats(username: str) -> dict[str, Any]:
    """Fetch publicly accessible LeetCode stats without credentials or cookies."""
    clean = username.strip()
    if not clean:
        return {"username": None, "available": False}

    query = {
        "query": """
        query userPublicProfile($username: String!) {
          matchedUser(username: $username) {
            username
            submitStatsGlobal {
              acSubmissionNum {
                difficulty
                count
              }
            }
          }
        }
        """,
        "variables": {"username": clean},
    }
    try:
        req = urllib.request.Request(
            "https://leetcode.com/graphql",
            data=json.dumps(query).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "GodsAssylum-CodeBattle/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        matched = (data.get("data") or {}).get("matchedUser")
        if not matched:
            return {
                "username": clean,
                "profile_url": f"https://leetcode.com/u/{clean}/",
                "available": False,
            }
        ac_list = ((matched.get("submitStatsGlobal") or {}).get("acSubmissionNum")) or []
        counts = {item["difficulty"]: item["count"] for item in ac_list if "difficulty" in item}
        return {
            "username": matched["username"],
            "profile_url": f"https://leetcode.com/u/{matched['username']}/",
            "available": True,
            "solved_total": counts.get("All", 0),
            "solved_easy": counts.get("Easy", 0),
            "solved_medium": counts.get("Medium", 0),
            "solved_hard": counts.get("Hard", 0),
        }
    except Exception:
        return {
            "username": clean,
            "profile_url": f"https://leetcode.com/u/{clean}/",
            "available": False,
        }
