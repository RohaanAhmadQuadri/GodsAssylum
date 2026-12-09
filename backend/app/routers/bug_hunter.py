from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.games.bug_hunter_data import BH_CATEGORIES
from app.models.user import User
from app.schemas.bug_hunter import BugHunterCodeRequest, BugHunterStartSoloRequest
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import bug_hunter_service

router = APIRouter(prefix="/api/bug-hunter", tags=["bug_hunter"])


@router.get("/meta")
async def get_bug_hunter_meta(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    bug_hunter_service.ensure_bug_hunter_catalogue(db)
    return {
        "difficulties": ["Any", "Easy", "Medium", "Hard"],
        "categories": ["Any", *BH_CATEGORIES],
        "languages": bug_hunter_service.get_runtime_languages(),
        "modes": [
            {"id": "solo", "label": "Solo Hunt", "available": True},
            {"id": "duel", "label": "1v1 Bug Duel", "available": False, "coming_in": "Phase 2"},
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
