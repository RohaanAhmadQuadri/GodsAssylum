from __future__ import annotations

import io
import os
import re
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session as DBSession, joinedload

from app.config import settings
from app.models.chat import GroupMessage, PrivateConversation, PrivateMessage
from app.models.user import User
from app.schemas.chat import (
    MAX_MESSAGE_LENGTH,
    ChatSenderOut,
    GroupMessageOut,
    PrivateConversationOut,
    PrivateMessageOut,
    ReplyPreviewOut,
)

# ---------------------------------------------------------------------------
# Allowed Arena games for 1v1 challenge invites in Private Chat
# ---------------------------------------------------------------------------
ALLOWED_CHALLENGE_GAMES: dict[str, str] = {
    "tic_tac_toe": "Tic-Tac-Toe",
    "rock_paper_scissors": "Rock Paper Scissors",
    "connect_four": "Connect Four",
    "chess": "Chess",
    "battleship": "Battleship",
    "word_guessing": "Word Guessing",
    "reaction_time": "Reaction-Time Challenge",
}

# Strict safe filename pattern: 48 hex chars + allowed extension
_SAFE_FILENAME_RE = re.compile(r"^[a-f0-9]{48}\.(jpg|png|webp|gif)$")

_FORMAT_TO_EXT = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "GIF": ".gif",
}

_EXT_TO_MEDIA_TYPE = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _clean_content(text: Optional[str]) -> str:
    if text is None:
        return ""
    cleaned = text.replace("\x00", "").strip()
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Message cannot exceed {MAX_MESSAGE_LENGTH} characters.",
        )
    return cleaned


def _validate_image_magic(data: bytes) -> bool:
    if data[:3] == b"\xff\xd8\xff":
        return True
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return True
    if data[:4] in (b"GIF87", b"GIF89"):
        return True
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return True
    return False


async def save_chat_image(file: UploadFile) -> str:
    """
    Validate and store an uploaded chat image inside private storage.
    - Max 5 MB
    - Magic-byte check + full PIL verification (prevents polyglots / corrupt files)
    - Random hex filename (prevents path traversal / collisions)
    """
    max_bytes = settings.max_chat_image_size_bytes
    raw = await file.read(max_bytes + 1)

    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image must be 5 MB or smaller.",
        )
    if len(raw) < 12 or not _validate_image_magic(raw):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only valid JPEG, PNG, WebP, or GIF images are allowed.",
        )

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = img.format
            img.verify()
    except (UnidentifiedImageError, Image.DecompressionBombError, Exception):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid or corrupted image file.",
        )

    ext = _FORMAT_TO_EXT.get(fmt or "")
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unsupported image format.",
        )

    safe_name = f"{secrets.token_hex(24)}{ext}"
    chat_dir = settings.chat_upload_dir
    os.makedirs(chat_dir, exist_ok=True)
    dest = os.path.join(chat_dir, safe_name)

    with open(dest, "wb") as f:
        f.write(raw)

    return safe_name


def delete_chat_image_file(filename: Optional[str]) -> None:
    """Safely remove a chat image file from private storage."""
    if not filename or not _SAFE_FILENAME_RE.match(filename):
        return
    base_dir = os.path.realpath(settings.chat_upload_dir)
    target = os.path.realpath(os.path.join(base_dir, filename))
    if not target.startswith(base_dir + os.sep):
        return
    if os.path.isfile(target):
        try:
            os.remove(target)
        except OSError:
            pass


def resolve_chat_image_path(filename: str) -> tuple[str, str]:
    """Validate filename format and resolve safe path + media type."""
    if not _SAFE_FILENAME_RE.match(filename):
        raise HTTPException(status_code=404, detail="Media not found.")
    base_dir = os.path.realpath(settings.chat_upload_dir)
    target = os.path.realpath(os.path.join(base_dir, filename))
    if not target.startswith(base_dir + os.sep) or not os.path.isfile(target):
        raise HTTPException(status_code=404, detail="Media not found.")
    _, ext = os.path.splitext(filename)
    media_type = _EXT_TO_MEDIA_TYPE.get(ext.lower(), "application/octet-stream")
    return target, media_type


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------

def serialize_sender(user: User) -> ChatSenderOut:
    return ChatSenderOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        avatar_filename=user.avatar_filename,
        role=user.role,
    )


def _serialize_reply(reply_msg: Optional[GroupMessage | PrivateMessage]) -> Optional[ReplyPreviewOut]:
    if reply_msg is None:
        return None
    snippet = ""
    if not reply_msg.is_deleted:
        snippet = reply_msg.content[:140]
    return ReplyPreviewOut(
        id=reply_msg.id,
        sender_id=reply_msg.sender_id,
        sender_username=reply_msg.sender.username if reply_msg.sender else "unknown",
        sender_display_name=reply_msg.sender.display_name if reply_msg.sender else "Unknown",
        content=snippet,
        has_image=bool(reply_msg.image_filename) and not reply_msg.is_deleted,
        is_deleted=reply_msg.is_deleted,
    )


def serialize_group_message(msg: GroupMessage) -> GroupMessageOut:
    return GroupMessageOut(
        id=msg.id,
        sender_id=msg.sender_id,
        sender=serialize_sender(msg.sender),
        content="" if msg.is_deleted else msg.content,
        image_url=(
            f"/api/chat/media/group/{msg.image_filename}"
            if msg.image_filename and not msg.is_deleted
            else None
        ),
        reply_to_id=msg.reply_to_id,
        reply_to=_serialize_reply(msg.reply_to),
        is_deleted=msg.is_deleted,
        created_at=_to_utc(msg.created_at),
    )


def serialize_private_message(msg: PrivateMessage) -> PrivateMessageOut:
    return PrivateMessageOut(
        id=msg.id,
        conversation_id=msg.conversation_id,
        sender_id=msg.sender_id,
        sender=serialize_sender(msg.sender),
        message_type=msg.message_type,
        content="" if msg.is_deleted else msg.content,
        image_url=(
            f"/api/chat/media/dm/{msg.conversation_id}/{msg.image_filename}"
            if msg.image_filename and not msg.is_deleted
            else None
        ),
        reply_to_id=msg.reply_to_id,
        reply_to=_serialize_reply(msg.reply_to),
        game_type=None if msg.is_deleted else msg.game_type,
        challenge_status=None if msg.is_deleted else msg.challenge_status,
        challenge_responded_at=_to_utc(msg.challenge_responded_at),
        is_deleted=msg.is_deleted,
        created_at=_to_utc(msg.created_at),
    )


# ---------------------------------------------------------------------------
# Active Member Directory (privacy-preserving: no presence/online/last-seen)
# ---------------------------------------------------------------------------

def list_active_members(db: DBSession, exclude_user_id: Optional[str] = None) -> list[ChatSenderOut]:
    query = db.query(User).filter(User.status == "active")
    if exclude_user_id:
        query = query.filter(User.id != exclude_user_id)
    users = query.order_by(User.display_name.asc()).all()
    return [serialize_sender(u) for u in users]


# ---------------------------------------------------------------------------
# Group Chat
# ---------------------------------------------------------------------------

def get_group_messages(
    db: DBSession,
    limit: int = 40,
    before_id: Optional[str] = None,
) -> tuple[list[GroupMessageOut], bool, Optional[str]]:
    query = db.query(GroupMessage).options(
        joinedload(GroupMessage.sender),
        joinedload(GroupMessage.reply_to).joinedload(GroupMessage.sender),
    )

    if before_id:
        anchor = db.query(GroupMessage).filter(GroupMessage.id == before_id).first()
        if not anchor:
            raise HTTPException(status_code=404, detail="Pagination cursor message not found.")
        query = query.filter(
            or_(
                GroupMessage.created_at < anchor.created_at,
                and_(
                    GroupMessage.created_at == anchor.created_at,
                    GroupMessage.id < anchor.id,
                ),
            )
        )

    rows = (
        query.order_by(GroupMessage.created_at.desc(), GroupMessage.id.desc())
        .limit(limit + 1)
        .all()
    )

    has_more = len(rows) > limit
    page_rows = rows[:limit]
    # Reverse to chronological order (oldest -> newest)
    page_rows.reverse()

    serialized = [serialize_group_message(m) for m in page_rows]
    next_cursor = serialized[0].id if has_more and serialized else None
    return serialized, has_more, next_cursor


def create_group_message(
    db: DBSession,
    sender: User,
    content: str = "",
    image_filename: Optional[str] = None,
    reply_to_id: Optional[str] = None,
) -> GroupMessageOut:
    cleaned = _clean_content(content)
    if not cleaned and not image_filename:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message must contain text or an image.",
        )

    if reply_to_id:
        parent = db.query(GroupMessage).filter(GroupMessage.id == reply_to_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Replied message not found.")

    msg = GroupMessage(
        sender_id=sender.id,
        content=cleaned,
        image_filename=image_filename,
        reply_to_id=reply_to_id,
    )
    db.add(msg)
    db.commit()

    loaded = (
        db.query(GroupMessage)
        .options(
            joinedload(GroupMessage.sender),
            joinedload(GroupMessage.reply_to).joinedload(GroupMessage.sender),
        )
        .filter(GroupMessage.id == msg.id)
        .first()
    )
    return serialize_group_message(loaded)


def delete_group_message(db: DBSession, message_id: str, actor: User) -> GroupMessageOut:
    msg = (
        db.query(GroupMessage)
        .options(
            joinedload(GroupMessage.sender),
            joinedload(GroupMessage.reply_to).joinedload(GroupMessage.sender),
        )
        .filter(GroupMessage.id == message_id)
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found.")

    if msg.sender_id != actor.id and actor.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this message.",
        )

    if msg.is_deleted:
        return serialize_group_message(msg)

    old_image = msg.image_filename
    msg.is_deleted = True
    msg.deleted_by_id = actor.id
    msg.content = ""
    msg.image_filename = None
    db.commit()
    db.refresh(msg)

    if old_image:
        delete_chat_image_file(old_image)

    return serialize_group_message(msg)


# ---------------------------------------------------------------------------
# Private Conversations & Messages
# ---------------------------------------------------------------------------

def get_or_create_conversation(
    db: DBSession,
    current_user: User,
    target_user_id: Optional[str] = None,
    target_username: Optional[str] = None,
) -> PrivateConversation:
    if not target_user_id and not target_username:
        raise HTTPException(
            status_code=422,
            detail="Specify either target_user_id or target_username.",
        )

    if target_user_id:
        target = db.query(User).filter(User.id == target_user_id).first()
    else:
        target = db.query(User).filter(User.username == target_username.lower()).first()

    if not target or target.status != "active":
        raise HTTPException(status_code=404, detail="Member not found or inactive.")

    if target.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="Cannot start a private conversation with yourself.",
        )

    p1, p2 = sorted([current_user.id, target.id])
    conv = (
        db.query(PrivateConversation)
        .filter(
            PrivateConversation.participant_1_id == p1,
            PrivateConversation.participant_2_id == p2,
        )
        .first()
    )
    if conv:
        return conv

    conv = PrivateConversation(participant_1_id=p1, participant_2_id=p2)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def get_authorized_conversation(
    db: DBSession,
    conversation_id: str,
    user: User,
) -> PrivateConversation:
    conv = (
        db.query(PrivateConversation)
        .filter(PrivateConversation.id == conversation_id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    if not conv.has_participant(user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )
    return conv


def list_user_conversations(db: DBSession, user: User) -> list[PrivateConversationOut]:
    convs = (
        db.query(PrivateConversation)
        .options(
            joinedload(PrivateConversation.participant_1),
            joinedload(PrivateConversation.participant_2),
        )
        .filter(
            or_(
                PrivateConversation.participant_1_id == user.id,
                PrivateConversation.participant_2_id == user.id,
            )
        )
        .order_by(
            PrivateConversation.last_message_at.desc().nullslast(),
            PrivateConversation.created_at.desc(),
        )
        .all()
    )

    results: list[PrivateConversationOut] = []
    for conv in convs:
        other = conv.participant_2 if conv.participant_1_id == user.id else conv.participant_1
        last_msg_row = (
            db.query(PrivateMessage)
            .options(
                joinedload(PrivateMessage.sender),
                joinedload(PrivateMessage.reply_to).joinedload(PrivateMessage.sender),
            )
            .filter(PrivateMessage.conversation_id == conv.id)
            .order_by(PrivateMessage.created_at.desc(), PrivateMessage.id.desc())
            .first()
        )
        results.append(
            PrivateConversationOut(
                id=conv.id,
                other_user=serialize_sender(other),
                last_message=serialize_private_message(last_msg_row) if last_msg_row else None,
                last_message_at=_to_utc(conv.last_message_at),
                created_at=_to_utc(conv.created_at),
            )
        )
    return results


def get_private_messages(
    db: DBSession,
    conversation_id: str,
    user: User,
    limit: int = 40,
    before_id: Optional[str] = None,
) -> tuple[list[PrivateMessageOut], bool, Optional[str]]:
    get_authorized_conversation(db, conversation_id, user)

    query = (
        db.query(PrivateMessage)
        .options(
            joinedload(PrivateMessage.sender),
            joinedload(PrivateMessage.reply_to).joinedload(PrivateMessage.sender),
        )
        .filter(PrivateMessage.conversation_id == conversation_id)
    )

    if before_id:
        anchor = (
            db.query(PrivateMessage)
            .filter(
                PrivateMessage.id == before_id,
                PrivateMessage.conversation_id == conversation_id,
            )
            .first()
        )
        if not anchor:
            raise HTTPException(status_code=404, detail="Pagination cursor message not found.")
        query = query.filter(
            or_(
                PrivateMessage.created_at < anchor.created_at,
                and_(
                    PrivateMessage.created_at == anchor.created_at,
                    PrivateMessage.id < anchor.id,
                ),
            )
        )

    rows = (
        query.order_by(PrivateMessage.created_at.desc(), PrivateMessage.id.desc())
        .limit(limit + 1)
        .all()
    )

    has_more = len(rows) > limit
    page_rows = rows[:limit]
    page_rows.reverse()

    serialized = [serialize_private_message(m) for m in page_rows]
    next_cursor = serialized[0].id if has_more and serialized else None
    return serialized, has_more, next_cursor


def create_private_message(
    db: DBSession,
    conversation_id: str,
    sender: User,
    content: str = "",
    image_filename: Optional[str] = None,
    reply_to_id: Optional[str] = None,
    message_type: str = "text",
    game_type: Optional[str] = None,
) -> tuple[PrivateMessageOut, PrivateConversation]:
    conv = get_authorized_conversation(db, conversation_id, sender)
    cleaned = _clean_content(content)

    # Validate reply belongs strictly to THIS conversation
    if reply_to_id:
        parent = (
            db.query(PrivateMessage)
            .filter(
                PrivateMessage.id == reply_to_id,
                PrivateMessage.conversation_id == conversation_id,
            )
            .first()
        )
        if not parent:
            raise HTTPException(status_code=404, detail="Replied message not found in this conversation.")

    challenge_status: Optional[str] = None
    if message_type == "game_invite":
        if not game_type or game_type not in ALLOWED_CHALLENGE_GAMES:
            raise HTTPException(
                status_code=422,
                detail="Invalid game type for challenge invitation.",
            )
        if image_filename:
            raise HTTPException(
                status_code=422,
                detail="Game invitations cannot include image attachments.",
            )
        challenge_status = "pending"
        if not cleaned:
            cleaned = f"Challenged you to {ALLOWED_CHALLENGE_GAMES[game_type]}!"
    elif image_filename:
        message_type = "image"
    else:
        message_type = "text"
        if not cleaned:
            raise HTTPException(
                status_code=422,
                detail="Message must contain text or an image.",
            )

    now = datetime.now(timezone.utc)
    msg = PrivateMessage(
        conversation_id=conv.id,
        sender_id=sender.id,
        message_type=message_type,
        content=cleaned,
        image_filename=image_filename,
        reply_to_id=reply_to_id,
        game_type=game_type if message_type == "game_invite" else None,
        challenge_status=challenge_status,
        created_at=now,
    )
    conv.last_message_at = now
    db.add(msg)
    db.commit()

    loaded = (
        db.query(PrivateMessage)
        .options(
            joinedload(PrivateMessage.sender),
            joinedload(PrivateMessage.reply_to).joinedload(PrivateMessage.sender),
        )
        .filter(PrivateMessage.id == msg.id)
        .first()
    )
    return serialize_private_message(loaded), conv


def respond_to_challenge(
    db: DBSession,
    conversation_id: str,
    message_id: str,
    actor: User,
    action: str,
) -> tuple[PrivateMessageOut, PrivateConversation]:
    conv = get_authorized_conversation(db, conversation_id, actor)
    msg = (
        db.query(PrivateMessage)
        .options(
            joinedload(PrivateMessage.sender),
            joinedload(PrivateMessage.reply_to).joinedload(PrivateMessage.sender),
        )
        .filter(
            PrivateMessage.id == message_id,
            PrivateMessage.conversation_id == conversation_id,
        )
        .first()
    )
    if not msg or msg.is_deleted:
        raise HTTPException(status_code=404, detail="Challenge message not found.")
    if msg.message_type != "game_invite":
        raise HTTPException(status_code=400, detail="Message is not a game challenge.")
    if msg.challenge_status != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Challenge already {msg.challenge_status}.",
        )

    if action in ("accept", "reject"):
        if msg.sender_id == actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot accept or reject your own challenge.",
            )
        msg.challenge_status = "accepted" if action == "accept" else "rejected"
    elif action == "cancel":
        if msg.sender_id != actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the challenger can cancel this invitation.",
            )
        msg.challenge_status = "cancelled"
    else:
        raise HTTPException(status_code=422, detail="Invalid challenge action.")

    msg.challenge_responded_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(msg)
    return serialize_private_message(msg), conv


def delete_private_message(
    db: DBSession,
    conversation_id: str,
    message_id: str,
    actor: User,
) -> tuple[PrivateMessageOut, PrivateConversation]:
    conv = get_authorized_conversation(db, conversation_id, actor)
    msg = (
        db.query(PrivateMessage)
        .options(
            joinedload(PrivateMessage.sender),
            joinedload(PrivateMessage.reply_to).joinedload(PrivateMessage.sender),
        )
        .filter(
            PrivateMessage.id == message_id,
            PrivateMessage.conversation_id == conversation_id,
        )
        .first()
    )
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found.")

    if msg.sender_id != actor.id and actor.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this message.",
        )

    if msg.is_deleted:
        return serialize_private_message(msg), conv

    old_image = msg.image_filename
    msg.is_deleted = True
    msg.deleted_by_id = actor.id
    msg.content = ""
    msg.image_filename = None
    if msg.message_type == "game_invite" and msg.challenge_status == "pending":
        msg.challenge_status = "cancelled"
    db.commit()
    db.refresh(msg)

    if old_image:
        delete_chat_image_file(old_image)

    return serialize_private_message(msg), conv
