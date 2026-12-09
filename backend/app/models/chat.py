from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class GroupMessage(Base):
    __tablename__ = "group_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    sender_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    image_filename: Mapped[str | None] = mapped_column(String(256), nullable=True)

    reply_to_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("group_messages.id", ondelete="SET NULL"), nullable=True
    )

    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_by_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, index=True
    )

    # Relationships
    sender: Mapped["User"] = relationship("User", foreign_keys=[sender_id])  # noqa: F821
    reply_to: Mapped["GroupMessage | None"] = relationship(
        "GroupMessage", remote_side=[id], foreign_keys=[reply_to_id]
    )

    __table_args__ = (
        Index("ix_group_messages_created_id", "created_at", "id"),
    )

    def __repr__(self) -> str:
        return f"<GroupMessage id={self.id!r} sender_id={self.sender_id!r}>"


class PrivateConversation(Base):
    __tablename__ = "private_conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)

    # Always stored with participant_1_id < participant_2_id for uniqueness
    participant_1_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    participant_2_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    last_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    # Relationships
    participant_1: Mapped["User"] = relationship("User", foreign_keys=[participant_1_id])  # noqa: F821
    participant_2: Mapped["User"] = relationship("User", foreign_keys=[participant_2_id])  # noqa: F821
    messages: Mapped[list["PrivateMessage"]] = relationship(
        "PrivateMessage", back_populates="conversation", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("participant_1_id", "participant_2_id", name="uq_dm_participants"),
    )

    def has_participant(self, user_id: str) -> bool:
        return user_id == self.participant_1_id or user_id == self.participant_2_id

    def other_participant_id(self, user_id: str) -> str:
        if user_id == self.participant_1_id:
            return self.participant_2_id
        return self.participant_1_id

    def __repr__(self) -> str:
        return f"<PrivateConversation id={self.id!r}>"


class PrivateMessage(Base):
    __tablename__ = "private_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("private_conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    message_type: Mapped[str] = mapped_column(
        Enum("text", "image", "game_invite", name="private_message_type"),
        nullable=False,
        default="text",
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    image_filename: Mapped[str | None] = mapped_column(String(256), nullable=True)

    reply_to_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("private_messages.id", ondelete="SET NULL"), nullable=True
    )

    # Game challenge metadata (when message_type == "game_invite")
    game_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    challenge_status: Mapped[str | None] = mapped_column(
        Enum("pending", "accepted", "rejected", "cancelled", name="challenge_status_enum"),
        nullable=True,
    )
    challenge_responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deleted_by_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, index=True
    )

    # Relationships
    conversation: Mapped["PrivateConversation"] = relationship(
        "PrivateConversation", back_populates="messages"
    )
    sender: Mapped["User"] = relationship("User", foreign_keys=[sender_id])  # noqa: F821
    reply_to: Mapped["PrivateMessage | None"] = relationship(
        "PrivateMessage", remote_side=[id], foreign_keys=[reply_to_id]
    )

    __table_args__ = (
        Index("ix_private_messages_conv_created_id", "conversation_id", "created_at", "id"),
    )

    def __repr__(self) -> str:
        return f"<PrivateMessage id={self.id!r} conv={self.conversation_id!r}>"
