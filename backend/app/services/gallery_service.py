from __future__ import annotations

import io
import os
import re
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.models.gallery import GalleryPhoto
from app.models.user import User
from app.schemas.gallery import (
    MAX_CAPTION_LENGTH,
    GalleryPhotoOut,
    GalleryUploaderOut,
)
from app.services import security_log_service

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


def _clean_caption(caption: Optional[str]) -> str:
    if caption is None:
        return ""
    cleaned = caption.replace("\x00", "").strip()
    if len(cleaned) > MAX_CAPTION_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Caption cannot exceed {MAX_CAPTION_LENGTH} characters.",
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


async def save_gallery_image(file: UploadFile) -> tuple[str, int, int, int, str]:
    """
    Validate, sanitize, and store a gallery image inside private storage.
    Returns (filename, width, height, file_size, mime_type).
    - Max 10 MB
    - Magic-byte check + full PIL verification (rejects polyglots, executables, bombs)
    - Re-encodes JPEG/PNG/WebP to strip EXIF/metadata and trailing payloads
    - Random 48-hex-char filename (prevents path traversal and enumeration)
    """
    max_bytes = settings.max_gallery_image_size_bytes
    raw = await file.read(max_bytes + 1)

    if len(raw) == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Uploaded file is empty.",
        )
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Photo must be 10 MB or smaller.",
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

    media_type = _EXT_TO_MEDIA_TYPE[ext]
    safe_name = f"{secrets.token_hex(24)}{ext}"
    gallery_dir = settings.gallery_upload_dir
    os.makedirs(gallery_dir, exist_ok=True)
    dest = os.path.join(gallery_dir, safe_name)

    try:
        with Image.open(io.BytesIO(raw)) as img:
            width, height = img.size
            if fmt == "GIF":
                # Keep original validated GIF bytes so animations are preserved
                out_bytes = raw
            else:
                # Auto-orient from EXIF before stripping metadata via clean re-encode
                oriented = ImageOps.exif_transpose(img)
                width, height = oriented.size
                buf = io.BytesIO()
                if fmt == "JPEG":
                    if oriented.mode not in ("RGB", "L"):
                        oriented = oriented.convert("RGB")
                    oriented.save(buf, format="JPEG", quality=90, optimize=True)
                elif fmt == "PNG":
                    oriented.save(buf, format="PNG", optimize=True)
                elif fmt == "WEBP":
                    oriented.save(buf, format="WEBP", quality=90)
                out_bytes = buf.getvalue()
    except (UnidentifiedImageError, Image.DecompressionBombError, Exception):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Failed to process image file.",
        )

    with open(dest, "wb") as f:
        f.write(out_bytes)

    return safe_name, width, height, len(out_bytes), media_type


def delete_gallery_image_file(filename: Optional[str]) -> None:
    """Safely remove a gallery image file from private storage."""
    if not filename or not _SAFE_FILENAME_RE.match(filename):
        return
    base_dir = os.path.realpath(settings.gallery_upload_dir)
    target = os.path.realpath(os.path.join(base_dir, filename))
    if not target.startswith(base_dir + os.sep):
        return
    if os.path.isfile(target):
        try:
            os.remove(target)
        except OSError:
            pass


def resolve_gallery_image_path(filename: str) -> tuple[str, str]:
    """Validate filename format and resolve safe path + media type."""
    if not _SAFE_FILENAME_RE.match(filename):
        raise HTTPException(status_code=404, detail="Photo not found.")
    base_dir = os.path.realpath(settings.gallery_upload_dir)
    target = os.path.realpath(os.path.join(base_dir, filename))
    if not target.startswith(base_dir + os.sep) or not os.path.isfile(target):
        raise HTTPException(status_code=404, detail="Photo not found.")
    _, ext = os.path.splitext(filename)
    media_type = _EXT_TO_MEDIA_TYPE.get(ext.lower(), "application/octet-stream")
    return target, media_type


def serialize_photo(photo: GalleryPhoto, current_user: User) -> GalleryPhotoOut:
    uploader = photo.uploader
    uploader_out = GalleryUploaderOut(
        id=uploader.id if uploader else photo.user_id,
        username=uploader.username if uploader else "unknown",
        display_name=uploader.display_name if uploader else "Unknown Member",
        avatar_filename=uploader.avatar_filename if uploader else None,
        role=uploader.role if uploader else "member",
    )
    can_delete = (photo.user_id == current_user.id) or (current_user.role == "admin")
    return GalleryPhotoOut(
        id=photo.id,
        caption=photo.caption or "",
        image_url=f"/api/gallery/media/{photo.filename}",
        width=photo.width,
        height=photo.height,
        file_size=photo.file_size,
        mime_type=photo.mime_type,
        created_at=_to_utc(photo.created_at),
        uploader=uploader_out,
        can_delete=can_delete,
    )


def create_gallery_photo(
    db: DBSession,
    uploader: User,
    filename: str,
    caption: Optional[str],
    width: int,
    height: int,
    file_size: int,
    mime_type: str,
) -> GalleryPhotoOut:
    cleaned_caption = _clean_caption(caption)
    photo = GalleryPhoto(
        user_id=uploader.id,
        filename=filename,
        caption=cleaned_caption,
        width=width,
        height=height,
        file_size=file_size,
        mime_type=mime_type,
    )
    db.add(photo)
    db.commit()
    db.refresh(photo)
    return serialize_photo(photo, uploader)


def list_gallery_photos(
    db: DBSession,
    current_user: User,
    limit: int = 24,
    offset: int = 0,
    username: Optional[str] = None,
    search: Optional[str] = None,
) -> tuple[list[GalleryPhotoOut], int, bool, Optional[int]]:
    query = (
        db.query(GalleryPhoto)
        .join(User, GalleryPhoto.user_id == User.id)
        .filter(GalleryPhoto.is_deleted.is_(False))
    )

    if username:
        query = query.filter(User.username == username.strip().lower())

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                GalleryPhoto.caption.ilike(term),
                User.username.ilike(term),
                User.display_name.ilike(term),
            )
        )

    total = query.count()
    rows = (
        query.order_by(GalleryPhoto.created_at.desc())
        .offset(offset)
        .limit(limit + 1)
        .all()
    )
    has_more = len(rows) > limit
    items = rows[:limit]
    next_offset = offset + limit if has_more else None
    return [serialize_photo(p, current_user) for p in items], total, has_more, next_offset


def update_gallery_caption(
    db: DBSession,
    photo_id: str,
    caption: str,
    actor: User,
) -> GalleryPhotoOut:
    photo = (
        db.query(GalleryPhoto)
        .filter(GalleryPhoto.id == photo_id, GalleryPhoto.is_deleted.is_(False))
        .first()
    )
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found.")
    if photo.user_id != actor.id and actor.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit captions on your own photos.",
        )

    photo.caption = _clean_caption(caption)
    db.commit()
    db.refresh(photo)
    return serialize_photo(photo, actor)


def delete_gallery_photo(
    db: DBSession,
    photo_id: str,
    actor: User,
) -> dict:
    photo = (
        db.query(GalleryPhoto)
        .filter(GalleryPhoto.id == photo_id, GalleryPhoto.is_deleted.is_(False))
        .first()
    )
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found.")
    if photo.user_id != actor.id and actor.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this photo.",
        )

    filename = photo.filename
    owner_id = photo.user_id
    photo.is_deleted = True
    photo.deleted_by_id = actor.id
    db.commit()

    delete_gallery_image_file(filename)

    if actor.role == "admin" and owner_id != actor.id:
        security_log_service.log_event(
            db,
            event_type="admin_action",
            user_id=owner_id,
            description=f"Admin {actor.username} removed gallery photo {photo_id}",
            severity="warning",
            extra_data={"admin_id": actor.id, "photo_id": photo_id},
        )

    return {"message": "Photo deleted.", "id": photo_id}
