from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.games.bug_hunter_data import BH_CATEGORIES
from app.models.bug_hunter import BugHunterDuelQueue
from app.models.user import User
from app.schemas.bug_hunter import (
    BugDuelChallengeRequest,
    BugDuelQueueRequest,
    BugHunterCodeRequest,
    BugHunterStartSoloRequest,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import bug_hunter_duel_service, bug_hunter_service

router = APIRouter(prefix="/api/bug-hunter", tags=["bug_hunter"])


@router.get("/meta")
async def get_bug_hunter_meta(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    bug_hunter_service.ensure_bug_hunter_catalogue(db)
    in_duel_queue = (
        db.query(BugHunterDuelQueue)
        .filter(BugHunterDuelQueue.user_id == current_user.id)
        .first()
        is not None
    )
    return {
        "difficulties": ["Any", "Easy", "Medium", "Hard"],
        "categories": ["Any", *BH_CATEGORIES],
        "languages": bug_hunter_service.get_runtime_languages(),
        "in_duel_queue": in_duel_queue,
        "modes": [
            {"id": "solo", "label": "Solo Hunt", "available": True},
            {"id": "duel", "label": "1v1 Bug Duel", "available": True},
            {"id": "blitz", "label": "Bug Blitz", "available": False, "coming_in": "Phase 3"},
            {"id": "boss", "label": "Boss Hunt", "available": False, "coming_in": "Phase 3"},
        ],
    }


@router.post("/solo", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def start_solo_hunt(
    request: Request,
    data: BugHunterStartSoloRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_service.start_solo_hunt(
        db=db,
        user=current_user,
        difficulty=data.difficulty,
        category=data.category,
        language=data.language,
        challenge_id=data.challenge_id,
    )


@router.get("/attempts/{attempt_id}")
async def get_attempt(
    attempt_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    attempt = bug_hunter_service._get_authorized_attempt(db, attempt_id, current_user)
    return bug_hunter_service.serialize_attempt(db, attempt)


@router.post("/attempts/{attempt_id}/run")
@limiter.limit(RATE_GENERAL_WRITE)
async def run_attempt_samples(
    request: Request,
    attempt_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_service.run_sample_tests(
        db=db,
        attempt_id=attempt_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.post("/attempts/{attempt_id}/hint")
async def request_attempt_hint(
    attempt_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_service.request_hint(db, attempt_id, current_user)


@router.post("/attempts/{attempt_id}/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_attempt_fix(
    request: Request,
    attempt_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_service.submit_fix(
        db=db,
        attempt_id=attempt_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.get("/stats/me")
async def my_bug_hunter_stats(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_service.get_user_stats_and_history(db, current_user)


# ---------------------------------------------------------------------------
# Phase 2 — 1v1 Bug Duel Endpoints
# ---------------------------------------------------------------------------
@router.get("/duel/matches")
async def list_my_duels(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_duel_service.list_user_duels(db, current_user)


@router.get("/duel/matches/{match_id}")
async def get_duel_match(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = bug_hunter_duel_service.get_authorized_duel(db, match_id, current_user)
    match = await bug_hunter_duel_service.check_and_finalize_duel_timeout(db, match)
    return bug_hunter_duel_service.serialize_duel_match(db, match, current_user.id)


@router.post("/duel/challenge", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def challenge_bug_duel(
    request: Request,
    data: BugDuelChallengeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_duel_service.create_duel_challenge(
        db=db,
        challenger=current_user,
        opponent_id=data.opponent_id,
        difficulty=data.difficulty,
        category=data.category,
        language=data.language,
        duration_seconds=data.duration_seconds,
    )


@router.post("/duel/matches/{match_id}/accept")
async def accept_bug_duel(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_duel_service.accept_duel_challenge(db, match_id, current_user)


@router.post("/duel/matches/{match_id}/decline")
async def decline_bug_duel(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_duel_service.decline_duel_challenge(db, match_id, current_user)


@router.post("/duel/matches/{match_id}/forfeit")
async def forfeit_bug_duel(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_duel_service.forfeit_duel(db, match_id, current_user)


@router.post("/duel/queue")
@limiter.limit(RATE_GENERAL_WRITE)
async def join_bug_duel_queue(
    request: Request,
    data: BugDuelQueueRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_duel_service.join_duel_queue(
        db=db,
        user=current_user,
        difficulty=data.difficulty,
        category=data.category,
        language=data.language,
    )


@router.delete("/duel/queue")
async def leave_bug_duel_queue(
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_duel_service.leave_duel_queue(db, current_user)


@router.post("/duel/matches/{match_id}/run")
@limiter.limit(RATE_GENERAL_WRITE)
async def run_duel_samples(
    request: Request,
    match_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_duel_service.run_duel_samples(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.post("/duel/matches/{match_id}/hint")
async def request_duel_hint(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_duel_service.request_duel_hint(db, match_id, current_user)


@router.post("/duel/matches/{match_id}/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_duel_fix(
    request: Request,
    match_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_duel_service.submit_duel_fix(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )
