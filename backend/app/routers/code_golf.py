from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.games.code_golf_problems_data import GOLF_LANGUAGES, GOLF_TOPICS
from app.models.code_golf import CodeGolfProblem
from app.models.user import User
from app.schemas.code_golf import (
    CodeGolfChallengeRequest,
    CodeGolfSoloRequest,
    CodeGolfSubmitRequest,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import code_golf_service

router = APIRouter(prefix="/api/code-golf", tags=["code_golf"])


@router.get("/meta")
async def get_code_golf_meta(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    code_golf_service.ensure_golf_problem_catalogue(db)
    return {
        "difficulties": ["Any", "Easy", "Medium", "Hard"],
        "topics": ["Any", *GOLF_TOPICS],
        "languages": GOLF_LANGUAGES,
        "default_duration_seconds": 300,
    }


@router.get("/problems")
async def list_golf_problems(
    difficulty: str = "Any",
    topic: str = "Any",
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    code_golf_service.ensure_golf_problem_catalogue(db)
    q = db.query(CodeGolfProblem)
    if difficulty and difficulty != "Any":
        q = q.filter(CodeGolfProblem.difficulty == difficulty)
    if topic and topic != "Any":
        q = q.filter(CodeGolfProblem.topic == topic)
    problems = q.order_by(CodeGolfProblem.difficulty.asc(), CodeGolfProblem.title.asc()).all()
    return [code_golf_service.serialize_problem(p) for p in problems]


@router.get("/matches")
async def list_my_golf_matches(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_golf_service.list_user_matches(db, current_user)


@router.get("/matches/{match_id}")
async def get_golf_match(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = code_golf_service.get_authorized_match(db, match_id, current_user)
    match = await code_golf_service.check_and_finalize_timeout(db, match)
    return code_golf_service.serialize_match(db, match, current_user.id)


@router.post("/challenge", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def challenge_player(
    request: Request,
    data: CodeGolfChallengeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_golf_service.create_challenge(
        db=db,
        challenger=current_user,
        opponent_id=data.opponent_id,
        difficulty=data.difficulty,
        topic=data.topic,
        duration_seconds=data.duration_seconds,
    )


@router.post("/matches/{match_id}/accept")
async def accept_golf_challenge(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_golf_service.accept_challenge(db, match_id, current_user)


@router.post("/matches/{match_id}/decline")
async def decline_golf_challenge(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_golf_service.decline_challenge(db, match_id, current_user)


@router.post("/matches/{match_id}/forfeit")
async def forfeit_golf_match(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_golf_service.forfeit_match(db, match_id, current_user)


@router.post("/solo", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def start_solo_golf(
    request: Request,
    data: CodeGolfSoloRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_golf_service.start_solo_practice(
        db=db,
        user=current_user,
        difficulty=data.difficulty,
        topic=data.topic,
        problem_id=data.problem_id,
    )


@router.post("/matches/{match_id}/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_golf_solution(
    request: Request,
    match_id: str,
    data: CodeGolfSubmitRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_golf_service.submit_solution(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.get("/stats/me")
async def my_golf_stats(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_golf_service.get_user_code_golf_stats(db, current_user.id)


@router.get("/stats/{user_id}")
async def user_golf_stats(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_golf_service.get_user_code_golf_stats(db, user_id)


@router.get("/leaderboard")
async def golf_leaderboard(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return {"rankings": code_golf_service.get_code_golf_leaderboard(db)}
