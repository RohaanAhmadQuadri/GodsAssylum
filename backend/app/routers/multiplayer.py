from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.models.multiplayer import MultiplayerRoom
from app.models.user import User
from app.schemas.multiplayer import (
    MultiplayerJoinRequest,
    MultiplayerRoomCreate,
    MultiplayerRoomOut,
    MultiplayerSubmitRequest,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import multiplayer_service
from app.websocket.chat_manager import chat_ws_manager

router = APIRouter(prefix="/api/multiplayer", tags=["multiplayer"])


async def _broadcast_room(room: MultiplayerRoom, extra_user_ids: list[str] | None = None) -> None:
    targets = {p.user_id for p in room.players}
    if extra_user_ids:
        targets.update(extra_user_ids)
    for uid in targets:
        payload = {
            "type": "mp_room_update",
            "room": multiplayer_service.serialize_room(room, viewer_id=uid).model_dump(mode="json"),
        }
        await chat_ws_manager.broadcast_to_user(uid, payload)


@router.get("/rooms", response_model=list[MultiplayerRoomOut])
async def list_rooms(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return multiplayer_service.list_rooms_for_user(db, current_user.id)


@router.get("/history", response_model=list[MultiplayerRoomOut])
async def list_my_mp_history(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return multiplayer_service.list_history_for_user(db, current_user.id)


@router.get("/rooms/{room_id}", response_model=MultiplayerRoomOut)
async def get_room(
    room_id: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.load_room_orm(db, room_id)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms", response_model=MultiplayerRoomOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def create_room(
    request: Request,
    data: MultiplayerRoomCreate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.create_room(db, current_user, data)
    await _broadcast_room(room)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms/join", response_model=MultiplayerRoomOut)
async def join_room(
    data: MultiplayerJoinRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.join_room_by_code(db, current_user, data.room_code)
    await _broadcast_room(room)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms/{room_id}/leave", response_model=MultiplayerRoomOut)
async def leave_room(
    room_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room, notify_ids = multiplayer_service.leave_room(db, room_id, current_user)
    await _broadcast_room(room, extra_user_ids=notify_ids)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms/{room_id}/start", response_model=MultiplayerRoomOut)
async def start_room(
    room_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.start_room(db, room_id, current_user)
    await _broadcast_room(room)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms/{room_id}/submit", response_model=MultiplayerRoomOut)
async def submit_round(
    room_id: str,
    data: MultiplayerSubmitRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.submit_round_action(db, room_id, current_user, data)
    await _broadcast_room(room)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms/{room_id}/next-round", response_model=MultiplayerRoomOut)
async def next_round(
    room_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.advance_round(db, room_id, current_user)
    await _broadcast_room(room)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)


@router.post("/rooms/{room_id}/rematch", response_model=MultiplayerRoomOut, status_code=status.HTTP_201_CREATED)
async def rematch_room(
    room_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    room = multiplayer_service.create_rematch_room(db, room_id, current_user)
    await _broadcast_room(room)
    return multiplayer_service.serialize_room(room, viewer_id=current_user.id)
