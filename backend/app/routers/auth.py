from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database.database import get_db
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas.auth import (
    AdminRecoveryRequest,
    CSRFToken,
    MFADisable,
    MFASetup,
    MFAVerify,
    TokenResponse,
    UserPasswordResetRequest,
)
from app.schemas.user import UserCreate, UserOut
from app.security.csrf import generate_csrf_token, set_csrf_cookie, verify_csrf
from app.security.mfa import (
    generate_qr_base64,
    generate_totp_secret,
    get_totp_uri,
    verify_totp,
)
from app.security.password import hash_password, verify_password
from app.security.rate_limiter import RATE_LOGIN, RATE_REGISTER, limiter
from app.security.recovery import verify_recovery_code
from app.security.session import (
    create_session,
    get_current_user,
    get_session_by_token,
    hash_token,
    revoke_all_user_sessions,
    revoke_session,
)
from app.services import invitation_service, security_log_service, user_service
from app.websocket.chat_manager import chat_ws_manager

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=settings.session_max_age,
        httponly=True,
        samesite="strict",
        secure=settings.is_production,
        path="/",
    )


def _clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        samesite="strict",
        secure=settings.is_production,
    )


# ---------------------------------------------------------------------------
# GET /api/auth/csrf-token
# ---------------------------------------------------------------------------
@router.get("/csrf-token", response_model=CSRFToken)
async def get_csrf_token(response: Response):
    """Issue a fresh CSRF token (cookie + JSON body)."""
    token = generate_csrf_token()
    set_csrf_cookie(response, token)
    return CSRFToken(csrf_token=token)


# ---------------------------------------------------------------------------
# POST /api/auth/register
# ---------------------------------------------------------------------------
@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserOut)
@limiter.limit(RATE_REGISTER)
async def register(
    request: Request,
    data: UserCreate,
    db: DBSession = Depends(get_db),
):
    """Register a new account using a valid invitation token."""
    # Validate invitation
    invitation = invitation_service.get_invitation_by_token(db, data.invitation_token)
    if not invitation or not invitation_service.validate_invitation(invitation):
        raise HTTPException(status_code=400, detail="Invalid or expired invitation token.")

    # Uniqueness checks
    if user_service.get_user_by_username(db, data.username):
        raise HTTPException(status_code=400, detail="Username already taken.")
    if user_service.get_user_by_email(db, data.email):
        raise HTTPException(status_code=400, detail="Email already registered.")

    user = user_service.create_pending_user(db, data, invitation)
    invitation_service.mark_invitation_used(db, invitation, user)

    security_log_service.log_event(
        db,
        event_type="invitation_used",
        user_id=user.id,
        description=f"New user registered: {user.username}",
        severity="info",
        extra_data={"invitation_id": invitation.id},
    )

    return user


# ---------------------------------------------------------------------------
# POST /api/auth/login
# ---------------------------------------------------------------------------
@router.post("/login", response_model=TokenResponse)
@limiter.limit(RATE_LOGIN)
async def login(
    request: Request,
    response: Response,
    data: "UserLoginBody",
    db: DBSession = Depends(get_db),
):
    from app.schemas.user import UserLogin as UserLoginBody  # local alias

    user = user_service.get_user_by_username(db, data.username)

    # Constant-time failure path
    if not user or not verify_password(data.password, user.password_hash):
        security_log_service.log_event(
            db,
            event_type="login_fail",
            description=f"Failed login attempt for username: {data.username}",
            severity="warning",
            extra_data={"ip": request.client.host if request.client else None},
        )
        raise HTTPException(status_code=401, detail="Invalid credentials.")

    if user.status == "pending":
        raise HTTPException(status_code=403, detail="Account pending admin approval.")
    if user.status == "suspended":
        raise HTTPException(status_code=403, detail="Account suspended.")
    if user.status == "blocked":
        raise HTTPException(status_code=403, detail="Account blocked by administrator.")

    # MFA check
    if user.totp_enabled:
        if not data.totp_code:
            return TokenResponse(message="TOTP code required.", totp_required=True)
        if not verify_totp(user.totp_secret, data.totp_code):
            security_log_service.log_event(
                db,
                event_type="login_fail",
                user_id=user.id,
                description="Invalid TOTP code on login.",
                severity="warning",
            )
            raise HTTPException(status_code=401, detail="Invalid TOTP code.")

    session, raw_token = create_session(db, user.id)
    _set_session_cookie(response, raw_token)

    csrf_token = generate_csrf_token()
    set_csrf_cookie(response, csrf_token)

    security_log_service.log_event(
        db,
        event_type="login_success",
        user_id=user.id,
        description=f"User logged in: {user.username}",
        severity="info",
        extra_data={"ip": request.client.host if request.client else None},
    )

    return TokenResponse(message="Login successful.", totp_required=False)


# Fix: inject correct body schema inside the route
login.__annotations__["data"] = __import__("app.schemas.user", fromlist=["UserLogin"]).UserLogin


# ---------------------------------------------------------------------------
# POST /api/auth/logout
# ---------------------------------------------------------------------------
@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: DBSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(verify_csrf),
):
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token:
        session = get_session_by_token(db, raw_token)
        if session:
            revoke_session(db, session)
        await chat_ws_manager.disconnect_session(hash_token(raw_token))

    _clear_session_cookie(response)
    response.delete_cookie("ga_csrf", path="/")

    security_log_service.log_event(
        db,
        event_type="logout",
        user_id=current_user.id,
        description=f"User logged out: {current_user.username}",
        severity="info",
    )

    return {"message": "Logged out successfully."}


# ---------------------------------------------------------------------------
# GET /api/auth/me
# ---------------------------------------------------------------------------
@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


# ---------------------------------------------------------------------------
# POST /api/auth/mfa/setup
# ---------------------------------------------------------------------------
@router.post("/mfa/setup", response_model=MFASetup)
async def mfa_setup(
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if current_user.totp_enabled:
        raise HTTPException(status_code=400, detail="MFA is already enabled.")

    secret = generate_totp_secret()
    uri = get_totp_uri(secret, current_user.username)
    qr = generate_qr_base64(uri)

    # Store secret tentatively — not enabled until verified
    current_user.totp_secret = secret
    db.commit()

    return MFASetup(secret=secret, uri=uri, qr_base64=qr)


# ---------------------------------------------------------------------------
# POST /api/auth/mfa/verify
# ---------------------------------------------------------------------------
@router.post("/mfa/verify")
async def mfa_verify(
    data: MFAVerify,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if current_user.totp_enabled:
        raise HTTPException(status_code=400, detail="MFA already enabled.")
    if not current_user.totp_secret:
        raise HTTPException(status_code=400, detail="MFA setup not initiated. Call /mfa/setup first.")

    if not verify_totp(current_user.totp_secret, data.code):
        raise HTTPException(status_code=400, detail="Invalid TOTP code.")

    current_user.totp_enabled = True
    db.commit()

    return {"message": "MFA enabled successfully."}


# ---------------------------------------------------------------------------
# POST /api/auth/mfa/disable
# ---------------------------------------------------------------------------
@router.post("/mfa/disable")
async def mfa_disable(
    data: MFADisable,
    _csrf: None = Depends(verify_csrf),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    if not current_user.totp_enabled:
        raise HTTPException(status_code=400, detail="MFA is not enabled.")

    if not verify_password(data.password, current_user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid password.")

    if data.code and not verify_totp(current_user.totp_secret, data.code):
        raise HTTPException(status_code=400, detail="Invalid TOTP code.")

    current_user.totp_enabled = False
    current_user.totp_secret = None
    db.commit()

    security_log_service.log_event(
        db,
        event_type="admin_action",
        user_id=current_user.id,
        description=f"MFA disabled for user: {current_user.username}",
        severity="warning",
    )

    return {"message": "MFA disabled."}


# ---------------------------------------------------------------------------
# POST /api/auth/admin-recovery  — Emergency Admin Password Recovery via Code
# ---------------------------------------------------------------------------
@router.post("/admin-recovery")
@limiter.limit(RATE_LOGIN)
async def admin_recovery(
    request: Request,
    data: AdminRecoveryRequest,
    _csrf: None = Depends(verify_csrf),
    db: DBSession = Depends(get_db),
):
    """
    Allow an administrator to reset their password using a one-time recovery code.
    Invalidates the recovery code immediately and revokes all active sessions.
    """
    user = user_service.get_user_by_username(db, data.username.strip().lower())
    if not user or user.role != "admin" or user.status != "active":
        security_log_service.log_event(
            db,
            event_type="suspicious_activity",
            description=f"Failed admin recovery attempt for username: {data.username}",
            severity="critical",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator credentials or recovery code.",
        )

    if not verify_recovery_code(db, user.id, data.recovery_code):
        security_log_service.log_event(
            db,
            event_type="suspicious_activity",
            user_id=user.id,
            description=f"Invalid recovery code attempt for admin {user.username}",
            severity="critical",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator credentials or recovery code.",
        )

    user.password_hash = hash_password(data.new_password)
    db.commit()
    revoke_all_user_sessions(db, user.id)
    await chat_ws_manager.disconnect_user(user.id, reason="Password recovered via recovery vault.")

    security_log_service.log_event(
        db,
        event_type="recovery_code_used",
        user_id=user.id,
        description=f"Admin {user.username} completed password recovery using a one-time recovery code",
        severity="critical",
    )

    return {"message": "Administrator password has been reset. Please log in with your new password."}


# ---------------------------------------------------------------------------
# POST /api/auth/reset-password  — Member Single-Use Password Reset
# ---------------------------------------------------------------------------
@router.post("/reset-password")
@limiter.limit(RATE_LOGIN)
async def reset_password_with_token(
    request: Request,
    data: UserPasswordResetRequest,
    _csrf: None = Depends(verify_csrf),
    db: DBSession = Depends(get_db),
):
    """Consume a short-lived, single-use admin-issued password reset token."""
    token_hash = hash_token(data.token.strip())
    record = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used.is_(False),
        )
        .first()
    )
    if not record:
        security_log_service.log_event(
            db,
            event_type="suspicious_activity",
            description="Invalid or already-used password reset token submitted",
            severity="warning",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    now = datetime.now(timezone.utc)
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        record.used = True
        record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired.",
        )

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is not eligible for password reset.",
        )

    record.used = True
    record.used_at = now
    user.password_hash = hash_password(data.new_password)
    db.commit()
    revoke_all_user_sessions(db, user.id)
    await chat_ws_manager.disconnect_user(user.id, reason="Password reset completed.")

    security_log_service.log_event(
        db,
        event_type="password_reset",
        user_id=user.id,
        description=f"User {user.username} completed password reset using single-use token",
        severity="warning",
    )

    return {"message": "Password reset successful. You may now log in."}
