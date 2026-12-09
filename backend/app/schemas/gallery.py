from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

MAX_CAPTION_LENGTH = 500


class GalleryUploaderOut(BaseModel):
    id: str
    username: str
    display_name: Optional[str] = None
    avatar_filename: Optional[str] = None
    role: str

    model_config = {"from_attributes": True}


class GalleryPhotoOut(BaseModel):
    id: str
    caption: str = ""
    image_url: str
    width: Optional[int] = None
    height: Optional[int] = None
    file_size: int
    mime_type: str
    created_at: datetime
    uploader: GalleryUploaderOut
    can_delete: bool = False


class GalleryPageOut(BaseModel):
    photos: list[GalleryPhotoOut]
    total: int
    has_more: bool
    next_offset: Optional[int] = None


class GalleryCaptionUpdate(BaseModel):
    caption: str = Field("", max_length=MAX_CAPTION_LENGTH)
