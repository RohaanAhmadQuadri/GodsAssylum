from __future__ import annotations

from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.models.chat import GroupMessage, PrivateMessage
from app.models.user import User
from app.schemas.chat import (
    ChallengeActionRequest,
    ChatSenderOut,
    ConversationCreate,
    GroupMessageCreate,
    GroupMessageOut,
    GroupMessagesPageOut,
    PrivateConversationOut,
    PrivateMessageCreate,
    PrivateMessageOut,
    PrivateMessagesPageOut,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import arena_service, chat_service
from app.websocket.chat_manager import chat_ws_manager

router = APIRouter(prefix="/api/chat", tags=["chat"])


# ---------------------------------------------------------------------------
# Active Member Directory & Allowed Challenge Games
# ---------------------------------------------------------------------------

@router.get("/members", response_model=list[ChatSenderOut])
async def list_chat_members(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """List active members available for private messaging (no online/presence status)."""
    return chat_service.list_active_members(db, exclude_user_id=current_user.id)


@router.get("/games")
async def list_challenge_games(
    current_user: User = Depends(get_current_user),
):
    """List supported 1v1 Arena games for challenge invitations."""
    return [
        {
            "id": game_id,
            "name": name,
            "available": True,
        }
        for game_id, name in chat_service.ALLOWED_CHALLENGE_GAMES.items()
    ]


# ---------------------------------------------------------------------------
# Group Chat Endpoints
# ---------------------------------------------------------------------------

@router.get("/group/messages", response_model=GroupMessagesPageOut)
async def get_group_messages(
    limit: int = Query(40, ge=1, le=100),
    before_id: Optional[str] = Query(None, max_length=36),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    messages, has_more, next_cursor = chat_service.get_group_messages(
        db, limit=limit, before_id=before_id
    )
    return GroupMessagesPageOut(
        messages=messages,
        has_more=has_more,
        next_cursor=next_cursor,
    )


@router.post("/group/messages", response_model=GroupMessageOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def post_group_message(
    request: Request,
    data: GroupMessageCreate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    msg = chat_service.create_group_message(
        db=db,
        sender=current_user,
        content=data.content,
        reply_to_id=data.reply_to_id,
    )
    await chat_ws_manager.broadcast_to_room(
        "group",
        {"type": "group_message", "message": msg.model_dump(mode="json")},
    )
    return msg


@router.post("/group/messages/upload", response_model=GroupMessageOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def upload_group_message_image(
    request: Request,
    file: UploadFile = File(...),
    content: str = Form(""),
    reply_to_id: Optional[str] = Form(None),
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    filename = await chat_service.save_chat_image(file)
    try:
        msg = chat_service.create_group_message(
            db=db,
            sender=current_user,
            content=content,
            image_filename=filename,
            reply_to_id=reply_to_id or None,
        )
    except Exception:
        chat_service.delete_chat_image_file(filename)
        raise

    await chat_ws_manager.broadcast_to_room(
        "group",
        {"type": "group_message", "message": msg.model_dump(mode="json")},
    )
    return msg


@router.delete("/group/messages/{message_id}", response_model=GroupMessageOut)
async def delete_group_message(
    message_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    msg = chat_service.delete_group_message(db, message_id=message_id, actor=current_user)
    await chat_ws_manager.broadcast_to_room(
        "group",
        {"type": "group_message_deleted", "message": msg.model_dump(mode="json")},
    )
    return msg


# ---------------------------------------------------------------------------
# Private Conversation & Direct Message Endpoints
# ---------------------------------------------------------------------------

@router.get("/dm/conversations", response_model=list[PrivateConversationOut])
async def list_dm_conversations(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return chat_service.list_user_conversations(db, current_user)


@router.post("/dm/conversations", response_model=PrivateConversationOut)
async def start_or_get_dm_conversation(
    data: ConversationCreate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    conv = chat_service.get_or_create_conversation(
        db=db,
        current_user=current_user,
        target_user_id=data.target_user_id,
        target_username=data.target_username,
    )
    all_convs = chat_service.list_user_conversations(db, current_user)
    for item in all_convs:
        if item.id == conv.id:
            return item
    raise HTTPException(status_code=500, detail="Failed to load conversation.")


@router.get("/dm/conversations/{conversation_id}/messages", response_model=PrivateMessagesPageOut)
async def get_dm_messages(
    conversation_id: str,
    limit: int = Query(40, ge=1, le=100),
    before_id: Optional[str] = Query(None, max_length=36),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    messages, has_more, next_cursor = chat_service.get_private_messages(
        db=db,
        conversation_id=conversation_id,
        user=current_user,
        limit=limit,
        before_id=before_id,
    )
    return PrivateMessagesPageOut(
        messages=messages,
        has_more=has_more,
        next_cursor=next_cursor,
    )


@router.post(
    "/dm/conversations/{conversation_id}/messages",
    response_model=PrivateMessageOut,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(RATE_GENERAL_WRITE)
async def post_dm_message(
    request: Request,
    conversation_id: str,
    data: PrivateMessageCreate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    msg, conv = chat_service.create_private_message(
        db=db,
        conversation_id=conversation_id,
        sender=current_user,
        content=data.content,
        reply_to_id=data.reply_to_id,
        message_type=data.message_type,
        game_type=data.game_type,
    )
    payload = {
        "type": "dm_message",
        "conversation_id": conv.id,
        "message": msg.model_dump(mode="json"),
    }
    await chat_ws_manager.broadcast_to_user(conv.participant_1_id, payload)
    await chat_ws_manager.broadcast_to_user(conv.participant_2_id, payload)
    return msg


@router.post(
    "/dm/conversations/{conversation_id}/messages/upload",
    response_model=PrivateMessageOut,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(RATE_GENERAL_WRITE)
async def upload_dm_message_image(
    request: Request,
    conversation_id: str,
    file: UploadFile = File(...),
    content: str = Form(""),
    reply_to_id: Optional[str] = Form(None),
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    # Verify conversation membership BEFORE saving file to disk
    chat_service.get_authorized_conversation(db, conversation_id, current_user)

    filename = await chat_service.save_chat_image(file)
    try:
        msg, conv = chat_service.create_private_message(
            db=db,
            conversation_id=conversation_id,
            sender=current_user,
            content=content,
            image_filename=filename,
            reply_to_id=reply_to_id or None,
            message_type="image",
        )
    except Exception:
        chat_service.delete_chat_image_file(filename)
        raise

    payload = {
        "type": "dm_message",
        "conversation_id": conv.id,
        "message": msg.model_dump(mode="json"),
    }
    await chat_ws_manager.broadcast_to_user(conv.participant_1_id, payload)
    await chat_ws_manager.broadcast_to_user(conv.participant_2_id, payload)
    return msg


@router.post(
    "/dm/conversations/{conversation_id}/messages/{message_id}/challenge",
    response_model=PrivateMessageOut,
)
async def respond_to_dm_challenge(
    conversation_id: str,
    message_id: str,
    data: ChallengeActionRequest,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    msg, conv = chat_service.respond_to_challenge(
        db=db,
        conversation_id=conversation_id,
        message_id=message_id,
        actor=current_user,
        action=data.action,
    )
    payload = {
        "type": "dm_message_updated",
        "conversation_id": conv.id,
        "message": msg.model_dump(mode="json"),
    }
    await chat_ws_manager.broadcast_to_user(conv.participant_1_id, payload)
    await chat_ws_manager.broadcast_to_user(conv.participant_2_id, payload)

    if data.action == "accept" and msg.game_type in chat_service.ALLOWED_CHALLENGE_GAMES:
        match = arena_service.create_active_match_from_dm(
            db=db,
            challenger_id=msg.sender_id,
            opponent_id=current_user.id,
            game_type=msg.game_type,
        )
        msg.match_id = match.id
        for player_id in (match.player_x_id, match.player_o_id):
            arena_payload = {
                "type": "arena_update",
                "match": arena_service.serialize_match(match, viewer_id=player_id).model_dump(mode="json"),
            }
            await chat_ws_manager.broadcast_to_user(player_id, arena_payload)

    return msg


@router.delete(
    "/dm/conversations/{conversation_id}/messages/{message_id}",
    response_model=PrivateMessageOut,
)
async def delete_dm_message(
    conversation_id: str,
    message_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    msg, conv = chat_service.delete_private_message(
        db=db,
        conversation_id=conversation_id,
        message_id=message_id,
        actor=current_user,
    )
    payload = {
        "type": "dm_message_deleted",
        "conversation_id": conv.id,
        "message": msg.model_dump(mode="json"),
    }
    await chat_ws_manager.broadcast_to_user(conv.participant_1_id, payload)
    await chat_ws_manager.broadcast_to_user(conv.participant_2_id, payload)
    return msg


# ---------------------------------------------------------------------------
# Authenticated & Authorized Media Serving (No public static directory!)
# ---------------------------------------------------------------------------

@router.get("/media/group/{filename}")
async def serve_group_chat_image(
    filename: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    target_path, media_type = chat_service.resolve_chat_image_path(filename)
    msg = (
        db.query(GroupMessage)
        .filter(
            GroupMessage.image_filename == filename,
            GroupMessage.is_deleted.is_(False),
        )
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Media not found.")

    return FileResponse(
        target_path,
        media_type=media_type,
        headers={
            "Content-Security-Policy": "default-src 'none'",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=3600",
        },
    )


@router.get("/media/dm/{conversation_id}/{filename}")
async def serve_dm_chat_image(
    conversation_id: str,
    filename: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    # Strictly enforce conversation membership
    chat_service.get_authorized_conversation(db, conversation_id, current_user)
    target_path, media_type = chat_service.resolve_chat_image_path(filename)

    msg = (
        db.query(PrivateMessage)
        .filter(
            PrivateMessage.conversation_id == conversation_id,
            PrivateMessage.image_filename == filename,
            PrivateMessage.is_deleted.is_(False),
        )
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Media not found.")

    return FileResponse(
        target_path,
        media_type=media_type,
        headers={
            "Content-Security-Policy": "default-src 'none'",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=3600",
        },
    )
