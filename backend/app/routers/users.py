from __future__ import annotations

import os

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database.database import get_db
from app.models.user import User
from app.schemas.user import ProfileUpdate, UserOut, UserPublicOut
from app.security.csrf import verify_csrf
from app.security.session import get_current_user
from app.services import user_service

router = APIRouter(prefix="/api/users", tags=["users"])


# ---------------------------------------------------------------------------
# GET /api/users/me
# ---------------------------------------------------------------------------
@router.get("/me", response_model=UserOut)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


# ---------------------------------------------------------------------------
# PUT /api/users/me
# ---------------------------------------------------------------------------
@router.put("/me", response_model=UserOut)
async def update_my_profile(
    data: ProfileUpdate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return user_service.update_profile(db, current_user, data)


# ---------------------------------------------------------------------------
# POST /api/users/me/avatar
# ---------------------------------------------------------------------------
@router.post("/me/avatar")
async def upload_my_avatar(
    request: Request,
    file: UploadFile = File(...),
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    filename = await user_service.upload_avatar(db, current_user, file)
    return {"message": "Avatar updated.", "avatar_filename": filename}


# ---------------------------------------------------------------------------
# GET /api/users/{username}  — public profile (authenticated only)
# ---------------------------------------------------------------------------
@router.get("/{username}", response_model=UserPublicOut)
async def get_user_profile(
    username: str,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    target = user_service.get_user_by_username(db, username)
    if not target or target.status != "active":
        raise HTTPException(status_code=404, detail="User not found.")
    return target


# ---------------------------------------------------------------------------
# GET /api/users  — admin only: list all members
# ---------------------------------------------------------------------------
@router.get("", response_model=list[UserOut])
async def list_all_users(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user_service.get_all_users(db)
