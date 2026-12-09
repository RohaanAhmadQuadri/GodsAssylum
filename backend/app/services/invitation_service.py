from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DBSession

from app.models.invitation import Invitation
from app.models.user import User


def create_invitation(
    db: DBSession,
    created_by_user: User,
    expires_hours: int = 72,
) -> Invitation:
    """Create a new, single-use invitation token."""
    expires_at = datetime.now(timezone.utc) + timedelta(hours=expires_hours)
    invitation = Invitation(
        created_by_id=created_by_user.id,
        expires_at=expires_at,
        status="active",
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return invitation


def get_invitation_by_token(db: DBSession, token: str) -> Optional[Invitation]:
    return db.query(Invitation).filter(Invitation.token == token).first()


def validate_invitation(invitation: Invitation) -> bool:
    """
    Return True if the invitation is usable:
    - status == 'active'
    - not expired
    """
    if invitation.status != "active":
        return False
    now = datetime.now(timezone.utc)
    exp = invitation.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if now >= exp:
        invitation.status = "expired"
        return False
    return True


def mark_invitation_used(
    db: DBSession,
    invitation: Invitation,
    used_by_user: User,
) -> None:
    invitation.status = "used"
    invitation.used_by_id = used_by_user.id
    invitation.used_at = datetime.now(timezone.utc)
    db.commit()


def revoke_invitation(db: DBSession, invitation_id: str) -> Invitation:
    invitation = db.query(Invitation).filter(Invitation.id == invitation_id).first()
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found.")
    if invitation.status == "used":
        raise HTTPException(status_code=400, detail="Cannot revoke an already-used invitation.")
    invitation.status = "revoked"
    db.commit()
    db.refresh(invitation)
    return invitation


def get_invitations_by_user(db: DBSession, user_id: str) -> list[Invitation]:
    return (
        db.query(Invitation)
        .filter(Invitation.created_by_id == user_id)
        .order_by(Invitation.created_at.desc())
        .all()
    )


def get_all_invitations(db: DBSession) -> list[Invitation]:
    return db.query(Invitation).order_by(Invitation.created_at.desc()).all()
