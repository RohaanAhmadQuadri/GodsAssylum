from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.games.code_problems_data import LANGUAGES, TOPICS
from app.models.code_battle import CodeBattleQueue
from app.models.user import User
from app.schemas.code_battle import (
    CodeBattleChallengeRequest,
    CodeBattleQueueRequest,
    CodeBattleRunRequest,
    CodeBattleSoloRequest,
    CodeBattleSubmitRequest,
    LeetCodeProfileUpdate,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import code_battle_service

router = APIRouter(prefix="/api/code-battle", tags=["code_battle"])


@router.get("/meta")
async def get_code_battle_meta(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    code_battle_service.ensure_problem_catalogue(db)
    in_queue = (
        db.query(CodeBattleQueue)
        .filter(CodeBattleQueue.user_id == current_user.id)
        .first()
        is not None
    )
    return {
        "difficulties": ["Any", "Easy", "Medium", "Hard"],
        "topics": ["Any", *TOPICS],
        "languages": LANGUAGES,
        "in_queue": in_queue,
    }


@router.get("/matches")
async def list_my_battles(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_battle_service.list_user_matches(db, current_user)


@router.get("/matches/{match_id}")
async def get_battle(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = code_battle_service._get_authorized_match(db, match_id, current_user)
    match = await code_battle_service.check_and_finalize_timeout(db, match)
    return code_battle_service.serialize_match(db, match, current_user.id)


@router.post("/queue")
@limiter.limit(RATE_GENERAL_WRITE)
async def join_queue(
    request: Request,
    data: CodeBattleQueueRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_battle_service.join_quick_match(
        db=db,
        user=current_user,
        difficulty=data.difficulty,
        topic=data.topic,
        language=data.language,
    )


@router.delete("/queue")
async def leave_queue(
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_battle_service.leave_quick_match(db, current_user)


@router.post("/solo", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def start_solo_battle(
    request: Request,
    data: CodeBattleSoloRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return code_battle_service.start_solo_practice(
        db=db,
        user=current_user,
        difficulty=data.difficulty,
        topic=data.topic,
        problem_id=data.problem_id,
    )


@router.post("/challenge", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def challenge_friend(
    request: Request,
    data: CodeBattleChallengeRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_battle_service.create_challenge(
        db=db,
        challenger=current_user,
        opponent_id=data.opponent_id,
        difficulty=data.difficulty,
        topic=data.topic,
        duration_seconds=data.duration_seconds,
    )


@router.post("/matches/{match_id}/accept")
async def accept_battle(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_battle_service.accept_challenge(db, match_id, current_user)


@router.post("/matches/{match_id}/decline")
async def decline_or_forfeit_battle(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_battle_service.decline_or_cancel(db, match_id, current_user)


@router.post("/matches/{match_id}/run")
@limiter.limit(RATE_GENERAL_WRITE)
async def run_battle_code(
    request: Request,
    match_id: str,
    data: CodeBattleRunRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_battle_service.run_code(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
        custom_input=data.custom_input,
    )


@router.post("/matches/{match_id}/submit")
@limiter.limit(RATE_GENERAL_WRITE)
async def submit_battle_solution(
    request: Request,
    match_id: str,
    data: CodeBattleSubmitRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return await code_battle_service.submit_solution(
        db=db,
        match_id=match_id,
        user=current_user,
        language=data.language,
        code=data.code,
    )


@router.put("/profile/leetcode")
async def update_leetcode_profile(
    data: LeetCodeProfileUpdate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if data.leetcode_username is not None:
        clean = data.leetcode_username.strip()
        current_user.leetcode_username = clean or None
    if data.preferred_language is not None:
        current_user.preferred_language = data.preferred_language
    db.commit()
    db.refresh(current_user)
    return code_battle_service.get_user_code_battle_stats(db, current_user)


@router.get("/profile/{username}")
async def get_member_code_battle_profile(
    username: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    target = db.query(User).filter(User.username == username.strip().lower()).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    stats = code_battle_service.get_user_code_battle_stats(db, target)
    if target.leetcode_username:
        stats["leetcode_public"] = code_battle_service.fetch_public_leetcode_stats(
            target.leetcode_username
        )
    else:
        stats["leetcode_public"] = None
    return stats
