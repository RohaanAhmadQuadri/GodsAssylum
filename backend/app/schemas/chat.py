from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


MAX_MESSAGE_LENGTH = 2000


def _clean_text(v: Optional[str]) -> str:
    if v is None:
        return ""
    # Strip NUL bytes and trim outer whitespace
    cleaned = v.replace("\x00", "").strip()
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"Message cannot exceed {MAX_MESSAGE_LENGTH} characters.")
    return cleaned


class ChatSenderOut(BaseModel):
    """Minimal sender identity — strictly omits email and any online/last-seen fields."""
    id: str
    username: str
    display_name: str
    avatar_filename: Optional[str] = None
    role: str = "member"

    model_config = {"from_attributes": True}


class ReplyPreviewOut(BaseModel):
    id: str
    sender_id: str
    sender_username: str
    sender_display_name: str
    content: str
    has_image: bool = False
    is_deleted: bool = False


class GroupMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=MAX_MESSAGE_LENGTH)
    reply_to_id: Optional[str] = Field(None, max_length=36)

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        cleaned = _clean_text(v)
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        return cleaned


class GroupMessageOut(BaseModel):
    id: str
    sender_id: str
    sender: ChatSenderOut
    content: str
    image_url: Optional[str] = None
    reply_to_id: Optional[str] = None
    reply_to: Optional[ReplyPreviewOut] = None
    is_deleted: bool = False
    created_at: datetime


class GroupMessagesPageOut(BaseModel):
    messages: list[GroupMessageOut]
    has_more: bool
    next_cursor: Optional[str] = None


class ConversationCreate(BaseModel):
    target_user_id: Optional[str] = Field(None, max_length=36)
    target_username: Optional[str] = Field(None, max_length=32)


class PrivateMessageCreate(BaseModel):
    content: str = Field("", max_length=MAX_MESSAGE_LENGTH)
    reply_to_id: Optional[str] = Field(None, max_length=36)
    message_type: Literal["text", "game_invite"] = "text"
    game_type: Optional[str] = Field(None, max_length=64)

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        return _clean_text(v)


class ChallengeActionRequest(BaseModel):
    action: Literal["accept", "reject", "cancel"]


class PrivateMessageOut(BaseModel):
    id: str
    conversation_id: str
    sender_id: str
    sender: ChatSenderOut
    message_type: str
    content: str
    image_url: Optional[str] = None
    reply_to_id: Optional[str] = None
    reply_to: Optional[ReplyPreviewOut] = None
    game_type: Optional[str] = None
    challenge_status: Optional[str] = None
    challenge_responded_at: Optional[datetime] = None
    match_id: Optional[str] = None
    is_deleted: bool = False
    created_at: datetime


class PrivateConversationOut(BaseModel):
    id: str
    other_user: ChatSenderOut
    last_message: Optional[PrivateMessageOut] = None
    last_message_at: Optional[datetime] = None
    created_at: datetime


class PrivateMessagesPageOut(BaseModel):
    messages: list[PrivateMessageOut]
    has_more: bool
    next_cursor: Optional[str] = None
