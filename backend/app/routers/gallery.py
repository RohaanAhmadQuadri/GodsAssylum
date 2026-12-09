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
from app.models.gallery import GalleryPhoto
from app.models.user import User
from app.schemas.gallery import (
    GalleryCaptionUpdate,
    GalleryPageOut,
    GalleryPhotoOut,
)
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_GENERAL_WRITE, limiter
from app.security.session import get_current_user
from app.services import gallery_service

router = APIRouter(prefix="/api/gallery", tags=["gallery"])


@router.get("/photos", response_model=GalleryPageOut)
async def list_photos(
    limit: int = Query(24, ge=1, le=100),
    offset: int = Query(0, ge=0),
    username: Optional[str] = Query(None, max_length=64),
    search: Optional[str] = Query(None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """List shared gallery photos for approved members."""
    photos, total, has_more, next_offset = gallery_service.list_gallery_photos(
        db=db,
        current_user=current_user,
        limit=limit,
        offset=offset,
        username=username,
        search=search,
    )
    return GalleryPageOut(
        photos=photos,
        total=total,
        has_more=has_more,
        next_offset=next_offset,
    )


@router.post("/photos", response_model=GalleryPhotoOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_GENERAL_WRITE)
async def upload_photo(
    request: Request,
    file: UploadFile = File(...),
    caption: str = Form(""),
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Upload a photo to the private gallery with content validation."""
    filename, width, height, file_size, mime_type = await gallery_service.save_gallery_image(file)
    try:
        return gallery_service.create_gallery_photo(
            db=db,
            uploader=current_user,
            filename=filename,
            caption=caption,
            width=width,
            height=height,
            file_size=file_size,
            mime_type=mime_type,
        )
    except Exception:
        gallery_service.delete_gallery_image_file(filename)
        raise


@router.patch("/photos/{photo_id}", response_model=GalleryPhotoOut)
@limiter.limit(RATE_GENERAL_WRITE)
async def update_photo_caption(
    request: Request,
    photo_id: str,
    data: GalleryCaptionUpdate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Update a photo's caption (owner or admin only)."""
    return gallery_service.update_gallery_caption(
        db=db,
        photo_id=photo_id,
        caption=data.caption,
        actor=current_user,
    )


@router.delete("/photos/{photo_id}")
async def delete_photo(
    photo_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Delete a gallery photo (owner or admin only)."""
    return gallery_service.delete_gallery_photo(
        db=db,
        photo_id=photo_id,
        actor=current_user,
    )


@router.get("/media/{filename}")
async def serve_gallery_photo(
    filename: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Serve a private gallery photo strictly to authenticated, approved members."""
    target_path, media_type = gallery_service.resolve_gallery_image_path(filename)
    photo = (
        db.query(GalleryPhoto)
        .filter(
            GalleryPhoto.filename == filename,
            GalleryPhoto.is_deleted.is_(False),
        )
        .first()
    )
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found.")

    return FileResponse(
        target_path,
        media_type=media_type,
        headers={
            "Content-Security-Policy": "default-src 'none'",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=3600",
        },
    )
