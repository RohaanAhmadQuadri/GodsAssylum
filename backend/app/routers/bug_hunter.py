from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.games.bug_hunter_data import BH_CATEGORIES
from app.models.bug_hunter import BugHunterDuelQueue
from app.models.user import User
from app.schemas.bug_hunter import (
    BugBlitzStartRequest,
    BugBossStartRequest,
    BugDailySubmitRequest,
    BugDuelChallengeRequest,
    BugDuelQueueRequest,
    BugHunterCodeRequest,
    BugHunterStartSoloRequest,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import (
    bug_hunter_duel_service,
    bug_hunter_phase3_service,
    bug_hunter_phase4_service,
    bug_hunter_service,
)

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
            {"id": "blitz", "label": "Bug Blitz", "available": True},
            {"id": "boss", "label": "Boss Hunt", "available": True},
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


# ---------------------------------------------------------------------------
# Phase 3 — Bug Blitz Endpoints
# ---------------------------------------------------------------------------
@router.get("/blitz")
async def list_my_blitz(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase3_service.list_user_blitz_sessions(db, current_user)


@router.post("/blitz/start", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def start_blitz(
    request: Request,
    data: BugBlitzStartRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_phase3_service.start_blitz_session(
        db=db,
        user=current_user,
        language=data.language,
        opponent_id=data.opponent_id,
        duration_seconds=data.duration_seconds,
    )


@router.get("/blitz/{session_id}")
async def get_blitz(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    sess = bug_hunter_phase3_service._get_authorized_blitz(db, session_id, current_user)
    sess = await bug_hunter_phase3_service.check_blitz_timeout(db, sess)
    return bug_hunter_phase3_service.serialize_blitz_session(db, sess, current_user.id)


@router.post("/blitz/{session_id}/accept")
async def accept_blitz(
    session_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_phase3_service.accept_blitz_session(db, session_id, current_user)


@router.post("/blitz/{session_id}/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_blitz_round(
    request: Request,
    session_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_phase3_service.submit_blitz_round(
        db=db,
        session_id=session_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.post("/blitz/{session_id}/finish")
async def finish_blitz(
    session_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    sess = bug_hunter_phase3_service._get_authorized_blitz(db, session_id, current_user)
    sess = await bug_hunter_phase3_service.finalize_blitz(db, sess)
    return bug_hunter_phase3_service.serialize_blitz_session(db, sess, current_user.id)


# ---------------------------------------------------------------------------
# Phase 3 — Boss Hunt Endpoints
# ---------------------------------------------------------------------------
@router.get("/boss")
async def list_my_boss(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase3_service.list_user_boss_matches(db, current_user)


@router.post("/boss/start", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def start_boss(
    request: Request,
    data: BugBossStartRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_phase3_service.start_boss_hunt(
        db=db,
        user=current_user,
        language=data.language,
        difficulty=data.difficulty,
        opponent_id=data.opponent_id,
        duration_seconds=data.duration_seconds,
    )


@router.get("/boss/{match_id}")
async def get_boss(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = bug_hunter_phase3_service._get_authorized_boss(db, match_id, current_user)
    match = await bug_hunter_phase3_service.finalize_boss_timeout(db, match)
    return bug_hunter_phase3_service.serialize_boss_match(db, match, current_user.id)


@router.post("/boss/{match_id}/accept")
async def accept_boss(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_phase3_service.accept_boss_hunt(db, match_id, current_user)


@router.post("/boss/{match_id}/run")
@limiter.limit(RATE_GENERAL_WRITE)
async def run_boss(
    request: Request,
    match_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase3_service.run_boss_samples(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.post("/boss/{match_id}/hint")
async def hint_boss(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase3_service.request_boss_hint(db, match_id, current_user)


@router.post("/boss/{match_id}/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_boss(
    request: Request,
    match_id: str,
    data: BugHunterCodeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await bug_hunter_phase3_service.submit_boss_fix(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


# ---------------------------------------------------------------------------
# Phase 4 — Leaderboard, Achievements, Profile Stats & Daily Challenge
# ---------------------------------------------------------------------------
@router.get("/leaderboard")
async def bug_hunter_leaderboard(
    period: str = Query("all", pattern="^(all|daily|weekly|monthly)$"),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return {
        "period": period,
        "rankings": bug_hunter_phase4_service.get_bug_hunter_leaderboard(db, period=period),
    }


@router.get("/stats/{user_id}")
async def bug_hunter_user_profile_stats(
    user_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase4_service.get_bug_hunter_profile_stats(db, user_id)


@router.get("/achievements")
async def bug_hunter_achievements(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    stats = bug_hunter_phase4_service.get_bug_hunter_profile_stats(db, current_user.id)
    return {
        "unlocked": stats["achievements"],
        "catalogue": bug_hunter_phase4_service.ACHIEVEMENT_DEFS,
    }


@router.get("/daily")
async def get_daily_bug_challenge(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase4_service.get_daily_challenge_state(db, current_user)


@router.post("/daily/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_daily_bug_challenge(
    request: Request,
    data: BugDailySubmitRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return bug_hunter_phase4_service.submit_daily_challenge(
        db=db,
        user=current_user,
        language=data.language,
        code=data.code,
        elapsed_seconds=data.elapsed_seconds,
    )
