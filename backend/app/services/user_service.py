from __future__ import annotations

import os
import secrets
import struct
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.models.user import User
from app.schemas.user import UserCreate, ProfileUpdate
from app.security.password import hash_password


# ---------------------------------------------------------------------------
# Magic-byte signatures for allowed image formats
# ---------------------------------------------------------------------------
_MAGIC: dict[str, bytes] = {
    "jpeg": b"\xff\xd8\xff",
    "png": b"\x89PNG\r\n\x1a\n",
    "gif": b"GIF8",
    "webp_riff": b"RIFF",  # WebP starts with RIFF....WEBP
}


def _validate_image_magic(data: bytes) -> bool:
    """Return True if the first bytes match a known image signature."""
    if data[:3] == _MAGIC["jpeg"]:
        return True
    if data[:8] == _MAGIC["png"]:
        return True
    if data[:4] in (_MAGIC["gif"] + b"7", _MAGIC["gif"] + b"9"):
        return True
    if data[:4] == _MAGIC["webp_riff"] and data[8:12] == b"WEBP":
        return True
    return False


def _guess_extension(data: bytes) -> str:
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] in (b"GIF87", b"GIF89"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".bin"


# ---------------------------------------------------------------------------
# User CRUD
# ---------------------------------------------------------------------------

def create_pending_user(
    db: DBSession,
    data: UserCreate,
    invitation: "Invitation",  # noqa: F821
) -> User:
    """Create a new user with status=pending linked to an invitation."""
    user = User(
        username=data.username,
        display_name=data.display_name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        role="member",
        status="pending",
        invited_by_id=invitation.created_by_id,
        invitation_id=invitation.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_username(db: DBSession, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username.lower()).first()


def get_user_by_email(db: DBSession, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email.lower()).first()


def get_user_by_id(db: DBSession, user_id: str) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def update_profile(db: DBSession, user: User, data: ProfileUpdate) -> User:
    if data.display_name is not None:
        user.display_name = data.display_name
    if data.bio is not None:
        user.bio = data.bio
    db.commit()
    db.refresh(user)
    return user


async def upload_avatar(db: DBSession, user: User, file: UploadFile) -> str:
    """
    Validate and persist an avatar upload.
    - Checks magic bytes (JPEG / PNG / WEBP / GIF)
    - Enforces 5 MB size cap
    - Saves with a random safe filename
    Returns the saved filename (not the full path).
    """
    # Read up to max+1 bytes to detect over-size in one shot
    max_bytes = settings.max_avatar_size_bytes
    raw = await file.read(max_bytes + 1)

    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Avatar must be ≤ 5 MB.",
        )

    if len(raw) < 12:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file is too small to be a valid image.",
        )

    if not _validate_image_magic(raw):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only JPEG, PNG, WebP, and GIF images are allowed.",
        )

    ext = _guess_extension(raw)
    safe_name = f"{secrets.token_hex(24)}{ext}"
    avatar_dir = settings.avatar_upload_dir
    os.makedirs(avatar_dir, exist_ok=True)
    dest = os.path.join(avatar_dir, safe_name)

    with open(dest, "wb") as f:
        f.write(raw)

    # Remove old avatar file if it exists
    if user.avatar_filename:
        old_path = os.path.join(avatar_dir, user.avatar_filename)
        if os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass  # Non-fatal

    user.avatar_filename = safe_name
    db.commit()
    db.refresh(user)
    return safe_name


def get_all_users(db: DBSession) -> list[User]:
    return db.query(User).order_by(User.created_at.desc()).all()


def get_pending_users(db: DBSession) -> list[User]:
    return db.query(User).filter(User.status == "pending").all()


def suspend_user(db: DBSession, user_id: str) -> User:
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.status = "suspended"
    db.commit()
    db.refresh(user)
    return user


def block_user(db: DBSession, user_id: str) -> User:
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.status = "blocked"
    db.commit()
    db.refresh(user)
    return user


def activate_user(db: DBSession, user_id: str) -> User:
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.status = "active"
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: DBSession, user_id: str) -> None:
    from sqlalchemy import or_
    from app.models.arena import ArenaMatch
    from app.models.chat import GroupMessage, PrivateConversation, PrivateMessage
    from app.models.invitation import Invitation
    from app.models.multiplayer import MultiplayerPlayer, MultiplayerRoom
    from app.models.security_log import SecurityLog
    from app.services.chat_service import delete_chat_image_file

    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    # Clean up avatar file
    if user.avatar_filename:
        avatar_path = os.path.join(settings.avatar_upload_dir, user.avatar_filename)
        if os.path.isfile(avatar_path):
            try:
                os.remove(avatar_path)
            except OSError:
                pass

    # Clean up chat images authored by user or inside deleted conversations
    user_convs = (
        db.query(PrivateConversation)
        .filter(
            or_(
                PrivateConversation.participant_1_id == user_id,
                PrivateConversation.participant_2_id == user_id,
            )
        )
        .all()
    )
    conv_ids = [c.id for c in user_convs]

    user_group_msgs = db.query(GroupMessage).filter(GroupMessage.sender_id == user_id).all()
    user_group_msg_ids = [gm.id for gm in user_group_msgs]
    for gm in user_group_msgs:
        if gm.image_filename:
            delete_chat_image_file(gm.image_filename)

    if conv_ids:
        for pm in (
            db.query(PrivateMessage)
            .filter(PrivateMessage.conversation_id.in_(conv_ids))
            .all()
        ):
            if pm.image_filename:
                delete_chat_image_file(pm.image_filename)

    # Clear nullable references to this user or their deleted rows
    db.query(User).filter(User.invited_by_id == user_id).update(
        {User.invited_by_id: None}, synchronize_session=False
    )
    db.query(Invitation).filter(Invitation.used_by_id == user_id).update(
        {Invitation.used_by_id: None}, synchronize_session=False
    )
    db.query(SecurityLog).filter(SecurityLog.user_id == user_id).update(
        {SecurityLog.user_id: None}, synchronize_session=False
    )
    db.query(GroupMessage).filter(GroupMessage.deleted_by_id == user_id).update(
        {GroupMessage.deleted_by_id: None}, synchronize_session=False
    )
    db.query(PrivateMessage).filter(PrivateMessage.deleted_by_id == user_id).update(
        {PrivateMessage.deleted_by_id: None}, synchronize_session=False
    )
    if user_group_msg_ids:
        db.query(GroupMessage).filter(
            GroupMessage.reply_to_id.in_(user_group_msg_ids)
        ).update({GroupMessage.reply_to_id: None}, synchronize_session=False)

    # Clear dependent rows that have NOT NULL foreign keys to users
    db.query(ArenaMatch).filter(
        or_(
            ArenaMatch.challenger_id == user_id,
            ArenaMatch.opponent_id == user_id,
            ArenaMatch.player_x_id == user_id,
            ArenaMatch.player_o_id == user_id,
        )
    ).delete(synchronize_session=False)

    db.query(MultiplayerRoom).filter(MultiplayerRoom.winner_id == user_id).update(
        {MultiplayerRoom.winner_id: None}, synchronize_session=False
    )
    db.query(MultiplayerPlayer).filter(MultiplayerPlayer.user_id == user_id).delete(
        synchronize_session=False
    )
    db.query(MultiplayerRoom).filter(MultiplayerRoom.host_id == user_id).delete(
        synchronize_session=False
    )

    if conv_ids:
        db.query(PrivateMessage).filter(
            PrivateMessage.conversation_id.in_(conv_ids)
        ).delete(synchronize_session=False)
        db.query(PrivateConversation).filter(
            PrivateConversation.id.in_(conv_ids)
        ).delete(synchronize_session=False)

    db.query(GroupMessage).filter(GroupMessage.sender_id == user_id).delete(
        synchronize_session=False
    )
    created_inv_ids = [
        inv.id
        for inv in db.query(Invitation.id).filter(Invitation.created_by_id == user_id).all()
    ]
    if created_inv_ids:
        db.query(User).filter(User.invitation_id.in_(created_inv_ids)).update(
            {User.invitation_id: None}, synchronize_session=False
        )
    db.query(Invitation).filter(Invitation.created_by_id == user_id).delete(
        synchronize_session=False
    )
    db.flush()

    db.delete(user)
    db.commit()
