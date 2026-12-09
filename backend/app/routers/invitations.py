from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.models.user import User
from app.schemas.invitation import InvitationCreate, InvitationOut
from app.security.csrf import verify_csrf
from app.security.rate_limiter import RATE_INVITATION_CREATE, limiter
from app.security.session import get_current_user
from app.services import invitation_service, security_log_service

router = APIRouter(prefix="/api/invitations", tags=["invitations"])


# ---------------------------------------------------------------------------
# POST /api/invitations  — create (member-level, rate limited)
# ---------------------------------------------------------------------------
@router.post("", response_model=InvitationOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_INVITATION_CREATE)
async def create_invitation(
    request: Request,
    data: InvitationCreate,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if current_user.status != "active":
        raise HTTPException(status_code=403, detail="Account not active.")

    invitation = invitation_service.create_invitation(
        db, current_user, expires_hours=data.expires_hours
    )

    security_log_service.log_event(
        db,
        event_type="invitation_created",
        user_id=current_user.id,
        description=f"User {current_user.username} created an invitation",
        severity="info",
        extra_data={"invitation_id": invitation.id},
    )

    return invitation


# ---------------------------------------------------------------------------
# GET /api/invitations  — own invitations
# ---------------------------------------------------------------------------
@router.get("", response_model=list[InvitationOut])
async def list_my_invitations(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return invitation_service.get_invitations_by_user(db, current_user.id)


# ---------------------------------------------------------------------------
# GET /api/invitations/validate/{token}  — no auth required (registration form)
# ---------------------------------------------------------------------------
@router.get("/validate/{token}")
async def validate_invitation_token(
    token: str,
    db: DBSession = Depends(get_db),
):
    invitation = invitation_service.get_invitation_by_token(db, token)
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found.")
    valid = invitation_service.validate_invitation(invitation)
    if not valid:
        raise HTTPException(status_code=400, detail=f"Invitation is {invitation.status}.")
    return {
        "valid": True,
        "expires_at": invitation.expires_at,
        "created_by_id": invitation.created_by_id,
    }


# ---------------------------------------------------------------------------
# DELETE /api/invitations/{id}  — revoke own invitation
# ---------------------------------------------------------------------------
@router.delete("/{invitation_id}", response_model=InvitationOut)
async def revoke_my_invitation(
    invitation_id: str,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    invitation = invitation_service.get_invitation_by_token(db, invitation_id)
    if not invitation:
        # Try by id
        from app.models.invitation import Invitation
        invitation = db.query(Invitation).filter(Invitation.id == invitation_id).first()

    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found.")
    if invitation.created_by_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your invitation.")

    return invitation_service.revoke_invitation(db, invitation.id)
