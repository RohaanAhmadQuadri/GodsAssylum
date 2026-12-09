"""
First-run admin setup endpoint.
Creates the initial admin account using the ADMIN_SETUP_KEY from environment.
This should only be called once — it refuses to create another admin if one exists.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database.database import get_db
from app.models.user import User
from app.security.password import hash_password
from app.security.rate_limiter import limiter
from app.services import security_log_service

router = APIRouter(prefix="/api/setup", tags=["setup"])


class AdminSetup(BaseModel):
    setup_key: str = Field(..., description="Must match ADMIN_SETUP_KEY env var")
    username: str = Field(..., min_length=3, max_length=32)
    display_name: str = Field(..., min_length=1, max_length=64)
    email: EmailStr
    password: str = Field(..., min_length=10, max_length=128)


@router.post("/admin", status_code=status.HTTP_201_CREATED)
@limiter.limit("3/hour")
async def create_initial_admin(
    request: Request,
    data: AdminSetup,
    db: DBSession = Depends(get_db),
):
    """Create the initial administrator account. Requires the ADMIN_SETUP_KEY."""
    # Check if any admin already exists
    existing_admin = db.query(User).filter(User.role == "admin").first()
    if existing_admin:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An administrator account already exists.",
        )

    # Verify setup key
    if data.setup_key != settings.admin_setup_key:
        security_log_service.log_event(
            db,
            event_type="suspicious_activity",
            description="Invalid admin setup key attempted",
            severity="critical",
            extra_data={"ip": request.client.host if request.client else None},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid setup key.",
        )

    # Check uniqueness
    if db.query(User).filter(User.username == data.username.lower()).first():
        raise HTTPException(status_code=400, detail="Username already taken.")
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(status_code=400, detail="Email already registered.")

    admin = User(
        username=data.username.lower(),
        display_name=data.display_name,
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        role="admin",
        status="active",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    security_log_service.log_event(
        db,
        event_type="admin_action",
        user_id=admin.id,
        description=f"Initial admin account created: {admin.username}",
        severity="critical",
    )

    return {
        "message": "Administrator account created successfully.",
        "user_id": admin.id,
        "username": admin.username,
    }


@router.get("/status")
async def setup_status(db: DBSession = Depends(get_db)):
    """Check whether initial setup has been completed."""
    admin_exists = db.query(User).filter(User.role == "admin").first() is not None
    return {"setup_complete": admin_exists}
