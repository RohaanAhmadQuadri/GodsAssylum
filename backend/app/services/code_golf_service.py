from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Sequence

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.games.code_golf_problems_data import GOLF_LANGUAGES, GOLF_PROBLEMS_CATALOGUE
from app.models.code_golf import CodeGolfMatch, CodeGolfProblem, CodeGolfSubmission
from app.models.user import User
from app.services.code_executor import execute_submission
from app.services.random_picker import pick_varied
from app.websocket.chat_manager import chat_ws_manager


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def normalize_source_code(code: str) -> str:
    """Normalize line endings to LF so character counting is consistent across OS/editors."""
    return code.replace("\r\n", "\n").replace("\r", "\n")


def count_code_chars(code: str) -> int:
    """Count exact Unicode code points after line-ending normalization."""
    return len(normalize_source_code(code))


def ensure_golf_problem_catalogue(db: DBSession) -> None:
    """Seed or update the curated Code Golf problem catalogue idempotently."""
    existing = {p.slug: p for p in db.query(CodeGolfProblem).all()}
    changed = False
    supported_langs_json = json.dumps([lang["id"] for lang in GOLF_LANGUAGES])

    for item in GOLF_PROBLEMS_CATALOGUE:
        slug = item["slug"]
        if slug in existing:
            continue
        prob = CodeGolfProblem(
            slug=slug,
            title=item["title"],
            difficulty=item["difficulty"],
            topic=item["topic"],
            description=item["description"],
            input_format=item["input_format"],
            output_format=item["output_format"],
            constraints_json=json.dumps(item["constraints"]),
            examples_json=json.dumps(item["examples"]),
            function_name=item["function_name"],
            param_types_json=json.dumps(item["param_types"]),
            return_type=item["return_type"],
            starter_code_json=json.dumps(item["starter_code"]),
            test_cases_json=json.dumps(item["test_cases"]),
            supported_languages_json=supported_langs_json,
            time_limit_ms=item.get("time_limit_ms", 2500),
            memory_limit_mb=item.get("memory_limit_mb", 128),
        )
        db.add(prob)
        changed = True

    if changed:
        db.commit()


def pick_golf_problem(
    db: DBSession,
    difficulty: str = "Any",
    topic: str = "Any",
    problem_id: str | None = None,
    user_ids: Sequence[str] | None = None,
) -> CodeGolfProblem:
    ensure_golf_problem_catalogue(db)
    if problem_id:
        specific = db.query(CodeGolfProblem).filter(CodeGolfProblem.id == problem_id).first()
        if specific:
            return specific

    query = db.query(CodeGolfProblem)
    if difficulty and difficulty != "Any":
        query = query.filter(CodeGolfProblem.difficulty == difficulty)
    if topic and topic != "Any":
        query = query.filter(CodeGolfProblem.topic == topic)
    candidates = query.all()

    if not candidates and topic != "Any":
        q2 = db.query(CodeGolfProblem)
        if difficulty and difficulty != "Any":
            q2 = q2.filter(CodeGolfProblem.difficulty == difficulty)
        candidates = q2.all()

    if not candidates:
        candidates = db.query(CodeGolfProblem).all()

    if not candidates:
        raise HTTPException(status_code=500, detail="Code Golf problem catalogue is empty.")

    recent_ids: list[str] = []
    if user_ids:
        recent_rows = (
            db.query(CodeGolfMatch.problem_id)
            .filter(
                or_(
                    CodeGolfMatch.player_1_id.in_(user_ids),
                    CodeGolfMatch.player_2_id.in_(user_ids),
                )
            )
            .order_by(CodeGolfMatch.created_at.desc())
            .limit(15)
            .all()
        )
        recent_ids = [r[0] for r in recent_rows]

    return pick_varied(candidates, recent_ids)


def _user_brief(user: User | None) -> dict[str, Any] | None:
    if not user:
        return None
    avatar_url = f"/api/uploads/avatars/{user.avatar_filename}" if user.avatar_filename else None
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "avatar_url": avatar_url,
    }


def serialize_problem(problem: CodeGolfProblem) -> dict[str, Any]:
    all_cases = json.loads(problem.test_cases_json)
    public_cases = [
        {"input": c["input"], "expected": c["expected"]}
        for c in all_cases
        if not c.get("hidden", False)
    ]
    return {
        "id": problem.id,
        "slug": problem.slug,
        "title": problem.title,
        "difficulty": problem.difficulty,
        "topic": problem.topic,
        "description": problem.description,
        "input_format": problem.input_format,
        "output_format": problem.output_format,
        "constraints": json.loads(problem.constraints_json),
        "examples": json.loads(problem.examples_json),
        "function_name": problem.function_name,
        "param_types": json.loads(problem.param_types_json),
        "return_type": problem.return_type,
        "starter_code": json.loads(problem.starter_code_json),
        "supported_languages": json.loads(problem.supported_languages_json),
        "public_test_cases": public_cases,
        "total_test_cases": len(all_cases),
        "time_limit_ms": problem.time_limit_ms,
        "memory_limit_mb": problem.memory_limit_mb,
    }


def _serialize_submission(sub: CodeGolfSubmission, reveal_code: bool) -> dict[str, Any]:
    return {
        "id": sub.id,
        "match_id": sub.match_id,
        "user_id": sub.user_id,
        "language": sub.language,
        "char_count": sub.char_count if reveal_code else None,
        "code": sub.code if reveal_code else None,
        "verdict": sub.verdict if reveal_code else "Submitted",
        "passed_count": sub.passed_count if reveal_code else None,
        "total_count": sub.total_count if reveal_code else None,
        "runtime_ms": sub.runtime_ms if reveal_code else None,
        "memory_kb": sub.memory_kb if reveal_code else None,
        "error_output": sub.error_output if reveal_code else None,
        "created_at": sub.created_at.isoformat() if sub.created_at else None,
    }


def serialize_match(
    db: DBSession,
    match: CodeGolfMatch,
    viewer_id: str,
) -> dict[str, Any]:
    now = _now()
    expires_at = _ensure_utc(match.expires_at)
    remaining_seconds = 0
    if match.mode == "multiplayer" and match.status == "active" and expires_at is not None:
        remaining_seconds = max(0, int((expires_at - now).total_seconds()))

    subs = (
        db.query(CodeGolfSubmission)
        .filter(CodeGolfSubmission.match_id == match.id)
        .order_by(CodeGolfSubmission.created_at.asc())
        .all()
    )

    is_completed = match.status == "completed"
    serialized_subs = [
        _serialize_submission(s, reveal_code=(is_completed or s.user_id == viewer_id))
        for s in subs
    ]

    p1_sub = next((s for s in subs if s.user_id == match.player_1_id), None)
    p2_sub = next((s for s in subs if match.player_2_id and s.user_id == match.player_2_id), None)

    return {
        "id": match.id,
        "mode": match.mode,
        "difficulty": match.difficulty,
        "topic": match.topic,
        "status": match.status,
        "duration_seconds": match.duration_seconds,
        "remaining_seconds": remaining_seconds,
        "winner_id": match.winner_id,
        "is_draw": match.is_draw,
        "win_reason": match.win_reason,
        "created_at": match.created_at.isoformat() if match.created_at else None,
        "started_at": match.started_at.isoformat() if match.started_at else None,
        "expires_at": match.expires_at.isoformat() if match.expires_at else None,
        "ended_at": match.ended_at.isoformat() if match.ended_at else None,
        "player_1": _user_brief(match.player_1),
        "player_2": _user_brief(match.player_2),
        "player_1_submitted": p1_sub is not None,
        "player_2_submitted": p2_sub is not None,
        "problem": serialize_problem(match.problem),
        "submissions": serialized_subs,
    }


def get_authorized_match(db: DBSession, match_id: str, user: User) -> CodeGolfMatch:
    match = db.query(CodeGolfMatch).filter(CodeGolfMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Code Golf match not found.")
    if not match.has_player(user.id) and user.role != "admin":
        raise HTTPException(status_code=403, detail="You are not a participant in this match.")
    return match


def _evaluate_multiplayer_winner(
    db: DBSession,
    match: CodeGolfMatch,
) -> tuple[str | None, bool, str]:
    subs = (
        db.query(CodeGolfSubmission)
        .filter(CodeGolfSubmission.match_id == match.id)
        .order_by(CodeGolfSubmission.created_at.asc())
        .all()
    )
    accepted = [s for s in subs if s.verdict == "Accepted"]

    if not accepted:
        return None, True, "Neither player submitted an accepted solution."

    if len(accepted) == 1:
        win_sub = accepted[0]
        return (
            win_sub.user_id,
            False,
            f"Only accepted solution ({win_sub.char_count} chars).",
        )

    # Sort by shortest char_count first, then earliest submission timestamp
    accepted.sort(key=lambda s: (s.char_count, _ensure_utc(s.created_at) or _now()))
    best = accepted[0]
    other = accepted[1]
    if best.char_count < other.char_count:
        return (
            best.user_id,
            False,
            f"Shortest accepted code: {best.char_count} vs {other.char_count} chars.",
        )
    return (
        best.user_id,
        False,
        f"Tie at {best.char_count} chars — won by earlier submission.",
    )


async def _broadcast_match_event(match: CodeGolfMatch, db: DBSession, event_type: str) -> None:
    await chat_ws_manager.broadcast_to_user(
        match.player_1_id,
        {"type": event_type, "match": serialize_match(db, match, match.player_1_id)},
    )
    if match.player_2_id:
        await chat_ws_manager.broadcast_to_user(
            match.player_2_id,
            {"type": event_type, "match": serialize_match(db, match, match.player_2_id)},
        )


async def finalize_multiplayer_match(
    db: DBSession,
    match: CodeGolfMatch,
    reason_override: str | None = None,
) -> CodeGolfMatch:
    if match.status != "active":
        return match

    winner_id, is_draw, reason = _evaluate_multiplayer_winner(db, match)
    match.status = "completed"
    match.winner_id = winner_id
    match.is_draw = is_draw
    match.win_reason = reason_override or reason
    match.ended_at = _now()
    db.commit()
    db.refresh(match)

    await _broadcast_match_event(match, db, "code_golf_finished")
    return match


async def check_and_finalize_timeout(db: DBSession, match: CodeGolfMatch) -> CodeGolfMatch:
    if match.mode != "multiplayer" or match.status != "active":
        return match
    expires_at = _ensure_utc(match.expires_at)
    if expires_at is not None and _now() >= expires_at:
        return await finalize_multiplayer_match(db, match)
    return match


async def create_challenge(
    db: DBSession,
    challenger: User,
    opponent_id: str,
    difficulty: str = "Easy",
    topic: str = "Any",
    duration_seconds: int = 300,
) -> dict[str, Any]:
    if opponent_id == challenger.id:
        raise HTTPException(status_code=400, detail="You cannot challenge yourself.")

    opponent = db.query(User).filter(User.id == opponent_id).first()
    if not opponent or opponent.status != "active":
        raise HTTPException(status_code=404, detail="Opponent not found or not active.")

    problem = pick_golf_problem(
        db, difficulty=difficulty, topic=topic, user_ids=[challenger.id, opponent.id]
    )
    match = CodeGolfMatch(
        problem_id=problem.id,
        mode="multiplayer",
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
        {
            "type": "code_golf_challenge",
            "match": serialize_match(db, match, opponent.id),
        },
    )
    return serialize_match(db, match, challenger.id)


async def accept_challenge(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_match(db, match_id, user)
    if match.mode != "multiplayer":
        raise HTTPException(status_code=400, detail="Not a multiplayer challenge.")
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

    await _broadcast_match_event(match, db, "code_golf_started")
    return serialize_match(db, match, user.id)


async def decline_challenge(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_match(db, match_id, user)
    if match.status != "pending":
        raise HTTPException(status_code=400, detail=f"Challenge is already {match.status}.")
    if match.player_2_id != user.id and match.player_1_id != user.id:
        raise HTTPException(status_code=403, detail="Not authorized.")

    match.status = "declined" if match.player_2_id == user.id else "cancelled"
    match.ended_at = _now()
    db.commit()
    db.refresh(match)

    await _broadcast_match_event(match, db, "code_golf_declined")
    return serialize_match(db, match, user.id)


async def forfeit_match(db: DBSession, match_id: str, user: User) -> dict[str, Any]:
    match = get_authorized_match(db, match_id, user)
    if match.mode != "multiplayer" or match.status != "active":
        raise HTTPException(status_code=400, detail="Match is not active.")

    opponent_id = match.player_2_id if match.player_1_id == user.id else match.player_1_id
    match.status = "completed"
    match.winner_id = opponent_id
    match.is_draw = False
    match.win_reason = f"{user.username} forfeited the match."
    match.ended_at = _now()
    db.commit()
    db.refresh(match)

    await _broadcast_match_event(match, db, "code_golf_finished")
    return serialize_match(db, match, user.id)


def start_solo_practice(
    db: DBSession,
    user: User,
    difficulty: str = "Any",
    topic: str = "Any",
    problem_id: str | None = None,
) -> dict[str, Any]:
    problem = pick_golf_problem(
        db, difficulty=difficulty, topic=topic, problem_id=problem_id, user_ids=[user.id]
    )
    now = _now()
    match = CodeGolfMatch(
        problem_id=problem.id,
        mode="solo",
        player_1_id=user.id,
        player_2_id=None,
        difficulty=problem.difficulty,
        topic=problem.topic,
        status="active",
        duration_seconds=0,
        started_at=now,
    )
    db.add(match)
    db.commit()
    db.refresh(match)
    return serialize_match(db, match, user.id)


async def submit_solution(
    db: DBSession,
    match_id: str,
    user: User,
    language: str,
    code: str,
) -> dict[str, Any]:
    match = get_authorized_match(db, match_id, user)
    match = await check_and_finalize_timeout(db, match)
    if match.status != "active":
        raise HTTPException(status_code=400, detail=f"Match is {match.status}; submissions are closed.")

    if match.mode == "multiplayer":
        existing_sub = (
            db.query(CodeGolfSubmission)
            .filter(
                CodeGolfSubmission.match_id == match.id,
                CodeGolfSubmission.user_id == user.id,
            )
            .first()
        )
        if existing_sub is not None:
            raise HTTPException(
                status_code=409,
                detail="You have already submitted your solution for this match.",
            )

    normalized_code = normalize_source_code(code)
    char_count = len(normalized_code)

    problem = match.problem
    all_cases = json.loads(problem.test_cases_json)
    param_types = json.loads(problem.param_types_json)

    exec_res = execute_submission(
        language=language,
        code=normalized_code,
        function_name=problem.function_name,
        param_types=param_types,
        return_type=problem.return_type,
        test_cases=all_cases,
        time_limit_ms=problem.time_limit_ms,
        memory_limit_mb=problem.memory_limit_mb,
        hide_hidden_details=True,
    )

    sub = CodeGolfSubmission(
        match_id=match.id,
        user_id=user.id,
        language=language,
        code=normalized_code,
        char_count=char_count,
        verdict=exec_res.verdict,
        passed_count=exec_res.passed_count,
        total_count=exec_res.total_count,
        runtime_ms=exec_res.runtime_ms,
        memory_kb=exec_res.memory_kb,
        error_output=exec_res.error_output,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    if match.mode == "solo":
        if exec_res.verdict == "Accepted":
            match.status = "completed"
            match.winner_id = user.id
            match.is_draw = False
            match.win_reason = f"Solved solo in {char_count} characters."
            match.ended_at = _now()
            db.commit()
            db.refresh(match)
        return {
            "submission": _serialize_submission(sub, reveal_code=True),
            "match": serialize_match(db, match, user.id),
        }

    # Multiplayer: notify both players that this player submitted (without revealing code)
    await chat_ws_manager.broadcast_to_user(
        match.player_1_id,
        {
            "type": "code_golf_submitted",
            "match_id": match.id,
            "submitted_by": user.id,
            "match": serialize_match(db, match, match.player_1_id),
        },
    )
    if match.player_2_id:
        await chat_ws_manager.broadcast_to_user(
            match.player_2_id,
            {
                "type": "code_golf_submitted",
                "match_id": match.id,
                "submitted_by": user.id,
                "match": serialize_match(db, match, match.player_2_id),
            },
        )

    # Check if both players have submitted
    sub_user_ids = {
        row[0]
        for row in db.query(CodeGolfSubmission.user_id)
        .filter(CodeGolfSubmission.match_id == match.id)
        .all()
    }
    if match.player_1_id in sub_user_ids and match.player_2_id in sub_user_ids:
        match = await finalize_multiplayer_match(db, match)

    return {
        "submission": _serialize_submission(sub, reveal_code=True),
        "match": serialize_match(db, match, user.id),
    }


def list_user_matches(db: DBSession, user: User) -> list[dict[str, Any]]:
    matches = (
        db.query(CodeGolfMatch)
        .filter(
            or_(
                CodeGolfMatch.player_1_id == user.id,
                CodeGolfMatch.player_2_id == user.id,
            )
        )
        .order_by(CodeGolfMatch.created_at.desc())
        .limit(40)
        .all()
    )
    return [serialize_match(db, m, user.id) for m in matches]


def get_user_code_golf_stats(db: DBSession, user_id: str) -> dict[str, Any]:
    mp_matches = (
        db.query(CodeGolfMatch)
        .filter(
            CodeGolfMatch.mode == "multiplayer",
            CodeGolfMatch.status == "completed",
            or_(
                CodeGolfMatch.player_1_id == user_id,
                CodeGolfMatch.player_2_id == user_id,
            ),
        )
        .all()
    )
    total_matches = len(mp_matches)
    wins = sum(1 for m in mp_matches if m.winner_id == user_id and not m.is_draw)
    draws = sum(1 for m in mp_matches if m.is_draw)
    losses = total_matches - wins - draws
    win_rate = round((wins / total_matches) * 100, 1) if total_matches > 0 else 0.0

    all_subs = (
        db.query(CodeGolfSubmission)
        .filter(CodeGolfSubmission.user_id == user_id)
        .all()
    )
    accepted_subs = [s for s in all_subs if s.verdict == "Accepted"]
    shortest_accepted = min((s.char_count for s in accepted_subs), default=None)
    avg_code_length = (
        round(sum(s.char_count for s in accepted_subs) / len(accepted_subs), 1)
        if accepted_subs
        else None
    )

    fav_lang = None
    if all_subs:
        counts: dict[str, int] = {}
        for s in all_subs:
            counts[s.language] = counts.get(s.language, 0) + 1
        fav_lang = max(counts, key=lambda k: counts[k])

    # Solo personal records by problem
    solo_best: dict[str, dict[str, Any]] = {}
    for s in accepted_subs:
        prob = s.match.problem if s.match else None
        if not prob:
            continue
        cur = solo_best.get(prob.id)
        if cur is None or s.char_count < cur["char_count"]:
            solo_best[prob.id] = {
                "problem_id": prob.id,
                "title": prob.title,
                "difficulty": prob.difficulty,
                "topic": prob.topic,
                "language": s.language,
                "char_count": s.char_count,
                "achieved_at": s.created_at.isoformat() if s.created_at else None,
            }

    return {
        "user_id": user_id,
        "total_matches": total_matches,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": win_rate,
        "shortest_accepted_chars": shortest_accepted,
        "avg_code_length": avg_code_length,
        "favourite_language": fav_lang,
        "total_accepted_solutions": len(accepted_subs),
        "personal_records": sorted(solo_best.values(), key=lambda r: r["char_count"]),
    }


def get_code_golf_leaderboard(db: DBSession) -> list[dict[str, Any]]:
    users = db.query(User).filter(User.status == "active").all()
    rows: list[dict[str, Any]] = []
    for u in users:
        stats = get_user_code_golf_stats(db, u.id)
        if stats["total_matches"] == 0 and stats["total_accepted_solutions"] == 0:
            continue
        rows.append(
            {
                "user_id": u.id,
                "username": u.username,
                "display_name": u.display_name,
                "avatar_url": f"/api/uploads/avatars/{u.avatar_filename}" if u.avatar_filename else None,
                **{k: v for k, v in stats.items() if k != "user_id" and k != "personal_records"},
            }
        )

    rows.sort(
        key=lambda r: (
            -r["wins"],
            r["shortest_accepted_chars"] if r["shortest_accepted_chars"] is not None else 10**9,
            -r["win_rate"],
            -r["total_accepted_solutions"],
        )
    )
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return rows
