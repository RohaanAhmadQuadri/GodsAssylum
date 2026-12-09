from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.database import Base


class GalleryPhoto(Base):
    """Private photo gallery entry owned by an approved member."""

    __tablename__ = "gallery_photos"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename = Column(String(128), unique=True, nullable=False, index=True)
    caption = Column(String(500), nullable=False, default="")
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(64), nullable=False)
    is_deleted = Column(Boolean, nullable=False, default=False)
    deleted_by_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    uploader = relationship("User", foreign_keys=[user_id], lazy="joined")
