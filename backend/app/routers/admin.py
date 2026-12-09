from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database.database import get_db
from app.models.password_reset import PasswordResetToken
from app.models.security_log import SecurityLog
from app.models.session import Session as SessionModel
from app.models.user import User
from app.schemas.auth import RecoveryRegenerateRequest
from app.schemas.invitation import InvitationCreate, InvitationOut
from app.schemas.user import UserOut
from app.security.csrf import verify_csrf
from app.security.password import verify_password
from app.security.recovery import generate_recovery_codes, hash_recovery_code
from app.security.session import get_current_user, hash_token, revoke_all_user_sessions, revoke_session
from app.services import gallery_service, invitation_service, security_log_service, user_service
from app.models.recovery_code import RecoveryCode
from app.websocket.chat_manager import chat_ws_manager

router = APIRouter(prefix="/api/admin", tags=["admin"])


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependency that raises 403 for non-admins."""
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required.")
    return current_user


# ---------------------------------------------------------------------------
# GET /api/admin/users  — list all member & admin accounts
# ---------------------------------------------------------------------------
@router.get("/users", response_model=list[UserOut])
async def list_all_users(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    return user_service.get_all_users(db)


# ---------------------------------------------------------------------------
# GET /api/admin/pending-users
# ---------------------------------------------------------------------------
@router.get("/pending-users", response_model=list[UserOut])
async def list_pending_users(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    return user_service.get_pending_users(db)


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/approve
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/approve", response_model=UserOut)
async def approve_user(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status != "pending":
        raise HTTPException(status_code=400, detail=f"User status is '{target.status}', not 'pending'.")

    user = user_service.activate_user(db, user_id)

    security_log_service.log_event(
        db,
        event_type="account_approved",
        user_id=target.id,
        description=f"Admin {admin.username} approved user {target.username}",
        severity="info",
        extra_data={"admin_id": admin.id},
    )
    return user


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/reject
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/reject")
async def reject_user(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status != "pending":
        raise HTTPException(status_code=400, detail="User is not in pending state.")

    security_log_service.log_event(
        db,
        event_type="admin_action",
        description=f"Admin {admin.username} rejected/deleted user {target.username}",
        severity="warning",
        extra_data={"admin_id": admin.id, "deleted_user_id": user_id},
    )

    user_service.delete_user(db, user_id)
    return {"message": "User rejected and removed."}


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/suspend
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/suspend", response_model=UserOut)
async def suspend_user(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot suspend yourself.")

    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status != "active":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot suspend user with status '{target.status}'.",
        )

    user = user_service.suspend_user(db, user_id)
    revoke_all_user_sessions(db, user_id)
    await chat_ws_manager.disconnect_user(user_id, reason="Account suspended.")

    security_log_service.log_event(
        db,
        event_type="account_suspended",
        user_id=user_id,
        description=f"Admin {admin.username} suspended user {user.username}",
        severity="warning",
        extra_data={"admin_id": admin.id},
    )
    return user


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/block
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/block", response_model=UserOut)
async def block_user(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot block yourself.")

    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status == "blocked":
        raise HTTPException(status_code=400, detail="User is already blocked.")

    user = user_service.block_user(db, user_id)
    revoke_all_user_sessions(db, user_id)
    await chat_ws_manager.disconnect_user(user_id, reason="Account blocked.")

    security_log_service.log_event(
        db,
        event_type="account_suspended",
        user_id=user_id,
        description=f"Admin {admin.username} blocked user {user.username}",
        severity="critical",
        extra_data={"admin_id": admin.id, "action": "block"},
    )
    return user


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/unsuspend
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/unsuspend", response_model=UserOut)
async def unsuspend_user(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status != "suspended":
        raise HTTPException(
            status_code=400,
            detail=f"User status is '{target.status}', not 'suspended'.",
        )

    user = user_service.activate_user(db, user_id)

    security_log_service.log_event(
        db,
        event_type="admin_action",
        user_id=user_id,
        description=f"Admin {admin.username} unsuspended user {user.username}",
        severity="info",
        extra_data={"admin_id": admin.id},
    )
    return user


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/unblock
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/unblock", response_model=UserOut)
async def unblock_user(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status != "blocked":
        raise HTTPException(
            status_code=400,
            detail=f"User status is '{target.status}', not 'blocked'.",
        )

    user = user_service.activate_user(db, user_id)

    security_log_service.log_event(
        db,
        event_type="admin_action",
        user_id=user_id,
        description=f"Admin {admin.username} unblocked user {user.username}",
        severity="info",
        extra_data={"admin_id": admin.id},
    )
    return user


# ---------------------------------------------------------------------------
# DELETE /api/admin/users/{user_id}  — permanently delete a user profile
# ---------------------------------------------------------------------------
@router.delete("/users/{user_id}")
async def delete_user_profile(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own admin account.")

    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    target_username = target.username
    await chat_ws_manager.disconnect_user(user_id, reason="Account deleted.")
    revoke_all_user_sessions(db, user_id)
    user_service.delete_user(db, user_id)

    security_log_service.log_event(
        db,
        event_type="admin_action",
        user_id=None,
        description=f"Admin {admin.username} permanently deleted user profile {target_username}",
        severity="critical",
        extra_data={"admin_id": admin.id, "deleted_user_id": user_id, "deleted_username": target_username},
    )
    return {"message": f"User '{target_username}' permanently deleted."}


# ---------------------------------------------------------------------------
# GET /api/admin/invitations
# ---------------------------------------------------------------------------
@router.get("/invitations", response_model=list[InvitationOut])
async def list_invitations(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    return invitation_service.get_all_invitations(db)


# ---------------------------------------------------------------------------
# POST /api/admin/invitations
# ---------------------------------------------------------------------------
@router.post("/invitations", response_model=InvitationOut, status_code=status.HTTP_201_CREATED)
async def create_invitation(
    data: InvitationCreate,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    invitation = invitation_service.create_invitation(db, admin, expires_hours=data.expires_hours)

    security_log_service.log_event(
        db,
        event_type="invitation_created",
        user_id=admin.id,
        description=f"Admin {admin.username} created an invitation",
        severity="info",
        extra_data={"invitation_id": invitation.id},
    )
    return invitation


# ---------------------------------------------------------------------------
# DELETE /api/admin/invitations/{invitation_id}
# ---------------------------------------------------------------------------
@router.delete("/invitations/{invitation_id}", response_model=InvitationOut)
async def revoke_invitation(
    invitation_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    return invitation_service.revoke_invitation(db, invitation_id)


# ---------------------------------------------------------------------------
# GET /api/admin/security-logs
# ---------------------------------------------------------------------------
@router.get("/security-logs")
async def get_security_logs(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    event_type: str | None = Query(None),
    severity: str | None = Query(None),
    user_id: str | None = Query(None),
    search: str | None = Query(None, max_length=120),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    query = db.query(SecurityLog)
    if event_type:
        query = query.filter(SecurityLog.event_type == event_type)
    if severity:
        query = query.filter(SecurityLog.severity == severity)
    if user_id:
        query = query.filter(SecurityLog.user_id == user_id)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                SecurityLog.description.ilike(term),
                SecurityLog.event_type.ilike(term),
                SecurityLog.user_id.ilike(term),
            )
        )

    total = query.count()
    logs = (
        query.order_by(SecurityLog.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "logs": [
            {
                "id": l.id,
                "event_type": l.event_type,
                "user_id": l.user_id,
                "severity": l.severity,
                "description": l.description,
                "created_at": l.created_at,
                "extra_data": l.extra_data,
            }
            for l in logs
        ],
    }


# ---------------------------------------------------------------------------
# GET /api/admin/stats
# ---------------------------------------------------------------------------
@router.get("/stats")
async def platform_stats(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    from app.models.user import User as UserModel
    from app.models.invitation import Invitation

    total_users = db.query(UserModel).count()
    active_users = db.query(UserModel).filter(UserModel.status == "active").count()
    pending_users = db.query(UserModel).filter(UserModel.status == "pending").count()
    suspended_users = db.query(UserModel).filter(UserModel.status == "suspended").count()
    blocked_users = db.query(UserModel).filter(UserModel.status == "blocked").count()
    total_invitations = db.query(Invitation).count()
    active_invitations = db.query(Invitation).filter(Invitation.status == "active").count()
    total_sessions = db.query(SessionModel).filter(SessionModel.revoked.is_(False)).count()
    total_logs = db.query(SecurityLog).count()

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "pending": pending_users,
            "suspended": suspended_users,
            "blocked": blocked_users,
        },
        "invitations": {
            "total": total_invitations,
            "active": active_invitations,
        },
        "active_sessions": total_sessions,
        "total_security_events": total_logs,
    }


# ---------------------------------------------------------------------------
# GET /api/admin/recovery-codes/status
# ---------------------------------------------------------------------------
@router.get("/recovery-codes/status")
async def get_recovery_vault_status(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    """Return remaining/used recovery code counts and recent recovery activity notifications."""
    total = db.query(RecoveryCode).filter(RecoveryCode.user_id == admin.id).count()
    remaining = (
        db.query(RecoveryCode)
        .filter(RecoveryCode.user_id == admin.id, RecoveryCode.used.is_(False))
        .count()
    )
    recent_events = (
        db.query(SecurityLog)
        .filter(
            SecurityLog.event_type.in_(
                ["recovery_code_used", "suspicious_activity", "admin_action"]
            ),
            or_(
                SecurityLog.event_type == "recovery_code_used",
                SecurityLog.description.ilike("%recovery%"),
            ),
        )
        .order_by(SecurityLog.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "total": total,
        "remaining": remaining,
        "used": total - remaining,
        "recent_events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "severity": e.severity,
                "description": e.description,
                "created_at": e.created_at,
            }
            for e in recent_events
        ],
    }


# ---------------------------------------------------------------------------
# POST /api/admin/recovery-codes/generate
# ---------------------------------------------------------------------------
@router.post("/recovery-codes/generate")
async def generate_admin_recovery_codes(
    data: RecoveryRegenerateRequest,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    """Regenerate 10 fresh recovery codes after administrator password re-authentication."""
    if not verify_password(data.current_password, admin.password_hash):
        security_log_service.log_event(
            db,
            event_type="admin_action",
            user_id=admin.id,
            description=f"Failed re-authentication attempt for recovery code regeneration by {admin.username}",
            severity="warning",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator password.",
        )

    # Invalidate existing recovery codes
    db.query(RecoveryCode).filter(RecoveryCode.user_id == admin.id).delete()
    db.commit()

    plain_codes = generate_recovery_codes()
    for plain in plain_codes:
        rc = RecoveryCode(
            user_id=admin.id,
            code_hash=hash_recovery_code(plain),
        )
        db.add(rc)
    db.commit()

    security_log_service.log_event(
        db,
        event_type="admin_action",
        user_id=admin.id,
        description=f"Recovery codes regenerated for admin {admin.username}",
        severity="warning",
    )

    # Codes are shown only once — the caller must store them securely
    return {
        "message": "Recovery codes generated. Store these securely — they will NOT be shown again.",
        "codes": plain_codes,
    }


# ---------------------------------------------------------------------------
# POST /api/admin/users/{user_id}/reset-password-token
# ---------------------------------------------------------------------------
@router.post("/users/{user_id}/reset-password-token")
async def issue_user_password_reset_token(
    user_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    """
    Issue a short-lived (30 min), single-use password reset token for a member.
    Administrators can never view existing passwords.
    """
    target = user_service.get_user_by_id(db, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.status != "active":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot issue reset token for user with status '{target.status}'.",
        )

    # Invalidate any previous unused reset tokens for this user
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == target.id,
        PasswordResetToken.used.is_(False),
    ).update({"used": True, "used_at": datetime.now(timezone.utc)})

    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    record = PasswordResetToken(
        user_id=target.id,
        token_hash=hash_token(raw_token),
        created_by_admin_id=admin.id,
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()

    security_log_service.log_event(
        db,
        event_type="password_reset",
        user_id=target.id,
        description=f"Admin {admin.username} issued a single-use password reset token for {target.username}",
        severity="warning",
        extra_data={"admin_id": admin.id},
    )

    return {
        "username": target.username,
        "reset_token": raw_token,
        "expires_at": expires_at,
        "message": "Single-use reset token generated (valid for 30 minutes). Share securely with the member.",
    }


# ---------------------------------------------------------------------------
# GET /api/admin/sessions
# ---------------------------------------------------------------------------
@router.get("/sessions")
async def list_all_sessions(
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    sessions = (
        db.query(SessionModel)
        .filter(SessionModel.revoked.is_(False))
        .order_by(SessionModel.last_active_at.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "user_id": s.user_id,
            "created_at": s.created_at,
            "last_active_at": s.last_active_at,
            "expires_at": s.expires_at,
        }
        for s in sessions
    ]


# ---------------------------------------------------------------------------
# DELETE /api/admin/sessions/{session_id}
# ---------------------------------------------------------------------------
@router.delete("/sessions/{session_id}")
async def admin_revoke_session(
    session_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    revoke_session(db, session)
    await chat_ws_manager.disconnect_session(session.session_token_hash)

    security_log_service.log_event(
        db,
        event_type="session_revoked",
        user_id=session.user_id,
        description=f"Admin {admin.username} revoked session {session_id}",
        severity="warning",
        extra_data={"admin_id": admin.id},
    )

    return {"message": "Session revoked."}


# ---------------------------------------------------------------------------
# GET /api/admin/gallery/photos  — Admin Photo Moderation List
# ---------------------------------------------------------------------------
@router.get("/gallery/photos")
async def admin_list_gallery_photos(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=120),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    photos, total, has_more, next_offset = gallery_service.list_gallery_photos(
        db=db,
        current_user=admin,
        limit=limit,
        offset=offset,
        search=search,
    )
    return {
        "photos": photos,
        "total": total,
        "has_more": has_more,
        "next_offset": next_offset,
    }


# ---------------------------------------------------------------------------
# DELETE /api/admin/gallery/photos/{photo_id}  — Admin Photo Moderation Delete
# ---------------------------------------------------------------------------
@router.delete("/gallery/photos/{photo_id}")
async def admin_delete_gallery_photo(
    photo_id: str,
    _csrf: None = Depends(verify_csrf),
    admin: User = Depends(require_admin),
    db: DBSession = Depends(get_db),
):
    return gallery_service.delete_gallery_photo(db=db, photo_id=photo_id, actor=admin)
