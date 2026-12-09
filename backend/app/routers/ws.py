from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.config import settings
from app.database.database import SessionLocal
from app.models.user import User
from app.schemas.chat import GroupMessageCreate, PrivateMessageCreate
from app.security.session import get_session_by_token, hash_token
from app.services import chat_service
from app.websocket.chat_manager import chat_ws_manager

router = APIRouter(tags=["websocket"])

MAX_WS_PAYLOAD_BYTES = 16384  # 16 KB per frame


def _is_allowed_ws_origin(origin: str | None) -> bool:
    if not origin:
        # Native clients / test clients may omit Origin
        return True
    normalized = origin.rstrip("/")
    allowed = {o.rstrip("/") for o in settings.allowed_origins_list}
    return normalized in allowed


def _authenticate_ws_token(raw_token: str | None) -> tuple[str, str] | None:
    """Validate session token and active user status, returning (user_id, token_hash)."""
    if not raw_token:
        return None
    db = SessionLocal()
    try:
        session = get_session_by_token(db, raw_token)
        if session is None:
            return None
        user = db.query(User).filter(User.id == session.user_id).first()
        if not user or user.status != "active":
            return None
        return user.id, hash_token(raw_token)
    finally:
        db.close()


@router.websocket("/api/ws/chat")
async def chat_websocket(websocket: WebSocket):
    origin = websocket.headers.get("origin")
    if not _is_allowed_ws_origin(origin):
        await websocket.close(code=4003, reason="Origin not allowed.")
        return

    raw_token = websocket.cookies.get(settings.session_cookie_name)
    auth = _authenticate_ws_token(raw_token)
    if not auth:
        await websocket.close(code=4001, reason="Unauthorized.")
        return

    user_id, token_hash = auth
    await chat_ws_manager.connect(websocket, user_id=user_id, session_token_hash=token_hash)
    await chat_ws_manager.send_personal(
        websocket,
        {"type": "connected", "user_id": user_id},
    )

    try:
        while True:
            raw_text = await websocket.receive_text()

            if len(raw_text.encode("utf-8", errors="ignore")) > MAX_WS_PAYLOAD_BYTES:
                await chat_ws_manager.send_personal(
                    websocket,
                    {"type": "error", "detail": "Payload size exceeds 16 KB limit."},
                )
                continue

            try:
                data = json.loads(raw_text)
            except json.JSONDecodeError:
                await chat_ws_manager.send_personal(
                    websocket,
                    {"type": "error", "detail": "Malformed JSON payload."},
                )
                continue

            if not isinstance(data, dict):
                await chat_ws_manager.send_personal(
                    websocket,
                    {"type": "error", "detail": "Payload must be a JSON object."},
                )
                continue

            if data.get("action") != "cb_code_sync" and not chat_ws_manager.check_rate_limit(user_id):
                await chat_ws_manager.send_personal(
                    websocket,
                    {"type": "error", "detail": "Rate limit exceeded. Please slow down."},
                )
                continue

            # Re-verify session & user active status on every frame
            db = SessionLocal()
            try:
                session = get_session_by_token(db, raw_token)
                user = (
                    db.query(User).filter(User.id == session.user_id).first()
                    if session
                    else None
                )
                if not session or not user or user.status != "active":
                    await websocket.close(code=4001, reason="Session revoked or expired.")
                    break

                # Keep user's last_active_at / session window fresh during active WS usage
                now = datetime.now(timezone.utc)
                session.last_active_at = now
                user.last_active_at = now
                db.commit()

                action = data.get("action")

                if action == "ping":
                    await chat_ws_manager.send_personal(websocket, {"type": "pong"})

                elif action == "subscribe":
                    room = data.get("room")
                    if room == "group":
                        chat_ws_manager.subscribe(websocket, "group")
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "subscribed", "room": "group"}
                        )
                    elif isinstance(room, str) and room.startswith("dm:") and len(room) > 3:
                        conv_id = room[3:]
                        try:
                            chat_service.get_authorized_conversation(db, conv_id, user)
                        except HTTPException as exc:
                            await chat_ws_manager.send_personal(
                                websocket, {"type": "error", "detail": exc.detail}
                            )
                            continue
                        chat_ws_manager.subscribe(websocket, room)
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "subscribed", "room": room}
                        )
                    elif isinstance(room, str) and room.startswith("mp:") and len(room) > 3:
                        mp_room_id = room[3:]
                        from app.models.multiplayer import MultiplayerPlayer

                        member = (
                            db.query(MultiplayerPlayer)
                            .filter(
                                MultiplayerPlayer.room_id == mp_room_id,
                                MultiplayerPlayer.user_id == user.id,
                            )
                            .first()
                        )
                        if not member:
                            await chat_ws_manager.send_personal(
                                websocket,
                                {"type": "error", "detail": "You are not a member of this room."},
                            )
                            continue
                        chat_ws_manager.subscribe(websocket, room)
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "subscribed", "room": room}
                        )
                    elif isinstance(room, str) and room.startswith("cb:") and len(room) > 3:
                        cb_match_id = room[3:]
                        from app.models.code_battle import CodeBattleMatch

                        cb_match = (
                            db.query(CodeBattleMatch)
                            .filter(CodeBattleMatch.id == cb_match_id)
                            .first()
                        )
                        if not cb_match or not cb_match.has_player(user.id):
                            await chat_ws_manager.send_personal(
                                websocket,
                                {"type": "error", "detail": "You are not a participant in this Code Battle."},
                            )
                            continue
                        chat_ws_manager.subscribe(websocket, room)
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "subscribed", "room": room}
                        )
                    else:
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "error", "detail": "Invalid room identifier."}
                        )

                elif action == "unsubscribe":
                    room = data.get("room")
                    if isinstance(room, str):
                        chat_ws_manager.unsubscribe(websocket, room)

                elif action == "send_group_message":
                    try:
                        payload = GroupMessageCreate(
                            content=data.get("content", ""),
                            reply_to_id=data.get("reply_to_id") or None,
                        )
                    except ValidationError as exc:
                        await chat_ws_manager.send_personal(
                            websocket,
                            {"type": "error", "detail": exc.errors()[0]["msg"]},
                        )
                        continue

                    try:
                        msg = chat_service.create_group_message(
                            db=db,
                            sender=user,
                            content=payload.content,
                            reply_to_id=payload.reply_to_id,
                        )
                    except HTTPException as exc:
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "error", "detail": exc.detail}
                        )
                        continue

                    await chat_ws_manager.broadcast_to_room(
                        "group",
                        {"type": "group_message", "message": msg.model_dump(mode="json")},
                    )

                elif action == "send_dm_message":
                    conv_id = data.get("conversation_id")
                    if not isinstance(conv_id, str) or not conv_id:
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "error", "detail": "conversation_id is required."}
                        )
                        continue

                    try:
                        payload = PrivateMessageCreate(
                            content=data.get("content", ""),
                            reply_to_id=data.get("reply_to_id") or None,
                            message_type=data.get("message_type", "text"),
                            game_type=data.get("game_type") or None,
                        )
                    except ValidationError as exc:
                        await chat_ws_manager.send_personal(
                            websocket,
                            {"type": "error", "detail": exc.errors()[0]["msg"]},
                        )
                        continue

                    try:
                        msg, conv = chat_service.create_private_message(
                            db=db,
                            conversation_id=conv_id,
                            sender=user,
                            content=payload.content,
                            reply_to_id=payload.reply_to_id,
                            message_type=payload.message_type,
                            game_type=payload.game_type,
                        )
                    except HTTPException as exc:
                        await chat_ws_manager.send_personal(
                            websocket, {"type": "error", "detail": exc.detail}
                        )
                        continue

                    event_payload = {
                        "type": "dm_message",
                        "conversation_id": conv.id,
                        "message": msg.model_dump(mode="json"),
                    }
                    await chat_ws_manager.broadcast_to_user(conv.participant_1_id, event_payload)
                    await chat_ws_manager.broadcast_to_user(conv.participant_2_id, event_payload)

                elif action == "cb_code_sync":
                    match_id = data.get("match_id")
                    language = data.get("language")
                    code = data.get("code")
                    if (
                        not isinstance(match_id, str)
                        or not isinstance(language, str)
                        or not isinstance(code, str)
                    ):
                        continue
                    from app.models.code_battle import CodeBattleMatch

                    cb_match = (
                        db.query(CodeBattleMatch)
                        .filter(CodeBattleMatch.id == match_id)
                        .first()
                    )
                    if not cb_match or not cb_match.has_player(user.id) or cb_match.status != "active":
                        continue
                    opp_id = cb_match.player_2_id if cb_match.player_1_id == user.id else cb_match.player_1_id
                    await chat_ws_manager.broadcast_to_user(
                        opp_id,
                        {
                            "type": "code_battle_typing",
                            "match_id": match_id,
                            "user_id": user.id,
                            "language": language[:24],
                            "code": code[:14000],
                        },
                    )

                else:
                    await chat_ws_manager.send_personal(
                        websocket, {"type": "error", "detail": "Unsupported action."}
                    )
            finally:
                db.close()

    except WebSocketDisconnect:
        pass
    finally:
        chat_ws_manager.disconnect(websocket)
