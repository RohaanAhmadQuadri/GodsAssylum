from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.models.arena import ArenaMatch
from app.models.user import User
from app.schemas.arena import ArenaChallengeCreate, ArenaMatchOut, ArenaMoveRequest
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import arena_service
from app.websocket.chat_manager import chat_ws_manager

router = APIRouter(prefix="/api/arena", tags=["arena"])


async def _broadcast_match(match: ArenaMatch) -> None:
    """Broadcast viewer-sanitized match state to each participant."""
    for player_id in (match.player_x_id, match.player_o_id):
        payload = {
            "type": "arena_update",
            "match": arena_service.serialize_match(match, viewer_id=player_id).model_dump(mode="json"),
        }
        await chat_ws_manager.broadcast_to_user(player_id, payload)


@router.get("/matches", response_model=list[ArenaMatchOut])
async def list_my_matches(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return arena_service.list_matches_for_user(db, current_user.id)


@router.get("/history/{username}", response_model=list[ArenaMatchOut])
async def get_member_match_history(
    username: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return arena_service.list_completed_history_for_username(
        db, username, viewer_id=current_user.id
    )


@router.post("/challenges", response_model=ArenaMatchOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def create_arena_challenge(
    request: Request,
    data: ArenaChallengeCreate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.create_challenge(
        db=db,
        challenger=current_user,
        opponent_id=data.opponent_id,
        game_type=data.game_type,
    )
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)


@router.post("/matches/{match_id}/accept", response_model=ArenaMatchOut)
async def accept_arena_challenge(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.respond_challenge(db, match_id, current_user, "accept")
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)


@router.post("/matches/{match_id}/decline", response_model=ArenaMatchOut)
async def decline_arena_challenge(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.respond_challenge(db, match_id, current_user, "decline")
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)


@router.post("/matches/{match_id}/cancel", response_model=ArenaMatchOut)
async def cancel_arena_challenge(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.respond_challenge(db, match_id, current_user, "cancel")
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)


@router.post("/matches/{match_id}/move", response_model=ArenaMatchOut)
async def make_arena_move(
    match_id: str,
    data: ArenaMoveRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.make_move(
        db, match_id, current_user, position=data.position, move=data.move
    )
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)


@router.post("/matches/{match_id}/forfeit", response_model=ArenaMatchOut)
async def forfeit_arena_match(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.forfeit_match(db, match_id, current_user)
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)


@router.post("/matches/{match_id}/rematch", response_model=ArenaMatchOut, status_code=status.HTTP_201_CREATED)
async def rematch_arena_match(
    match_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    match = arena_service.create_rematch(db, match_id, current_user)
    await _broadcast_match(match)
    return arena_service.serialize_match(match, viewer_id=current_user.id)
