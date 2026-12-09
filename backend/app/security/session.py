
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.database.database import get_db


def generate_session_token() -> str:
    """Generate a cryptographically secure URL-safe session token (48 bytes → 64 chars)."""
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    """SHA-256 hex digest of the raw token — this is what gets stored in the DB."""
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(
    db: DBSession,
    user_id: str,
    duration_seconds: int | None = None,
) -> tuple["Session", str]:  # noqa: F821
    """
    Create a new Session row.
    Returns (session_orm_object, raw_token).
    The raw token is handed to the caller once and never stored.
    """
    from app.models.session import Session

    if duration_seconds is None:
        duration_seconds = settings.session_max_age

    raw_token = generate_session_token()
    token_hash = hash_token(raw_token)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=duration_seconds)

    session = Session(
        user_id=user_id,
        session_token_hash=token_hash,
        created_at=now,
        last_active_at=now,
        expires_at=expires_at,
        session_start_at=now,
        revoked=False,
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session, raw_token


def get_session_by_token(
    db: DBSession,
    raw_token: str,
) -> Optional["Session"]:  # noqa: F821
    """Look up a valid (not revoked, not expired) session by its raw token."""
    from app.models.session import Session

    token_hash = hash_token(raw_token)

    session = db.query(Session).filter(
        Session.session_token_hash == token_hash,
        Session.revoked.is_(False),
    ).first()

    if session is None:
        return None

    # SQLite may return timezone-naive datetimes.
    expires_at = session.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    # Compare timezone-aware UTC datetimes.
    if datetime.now(timezone.utc) >= expires_at:
        session.revoked = True
        db.commit()
        return None

    return session


IDLE_ACTIVITY_CAP_SECONDS = 900  # Cap single-gap idle credit at 15 minutes


def _credit_active_gap(db: DBSession, session: "Session", until: datetime) -> None:  # noqa: F821
    from app.models.user import User

    last_active = session.last_active_at
    if last_active.tzinfo is None:
        last_active = last_active.replace(tzinfo=timezone.utc)

    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    effective_until = min(until, expires_at)
    elapsed = int((effective_until - last_active).total_seconds())
    if elapsed > 0:
        credited = min(elapsed, IDLE_ACTIVITY_CAP_SECONDS)
        user = db.query(User).filter(User.id == session.user_id).first()
        if user:
            user.platform_time_seconds += credited


def refresh_session(db: DBSession, session: "Session") -> None:  # noqa: F821
    """Update last_active_at and credit capped authenticated activity time."""
    now = datetime.now(timezone.utc)
    _credit_active_gap(db, session, now)
    session.last_active_at = now
    db.commit()


def revoke_session(db: DBSession, session: "Session") -> None:  # noqa: F821
    """Mark a single session as revoked and tally remaining capped platform time."""
    now = datetime.now(timezone.utc)
    if not session.revoked:
        _credit_active_gap(db, session, now)
        session.revoked = True
        session.last_active_at = now
    db.commit()


def revoke_all_user_sessions(db: DBSession, user_id: str) -> None:
    """Revoke every active session belonging to a user."""
    from app.models.session import Session

    sessions = db.query(Session).filter(
        Session.user_id == user_id,
        Session.revoked.is_(False),
    ).all()

    for session in sessions:
        revoke_session(db, session)


def get_current_user(
    request: Request,
    db: DBSession = Depends(get_db),
) -> "User":  # noqa: F821
    """
    FastAPI dependency.
    Reads the session cookie, validates it, and returns the authenticated User.
    Raises HTTP 401 if the session is missing, invalid, or the user is not active.
    """
    from app.models.user import User

    cookie_name = settings.session_cookie_name
    raw_token: str | None = request.cookies.get(cookie_name)

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )

    session = get_session_by_token(db, raw_token)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid.",
        )

    user = db.query(User).filter(
        User.id == session.user_id
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is {user.status}.",
        )

    # Slide the expiry window.
    refresh_session(db, session)

    # Update last_active_at on the user.
    user.last_active_at = datetime.now(timezone.utc)
    db.commit()

    return user


def get_current_user_optional(
    request: Request,
    db: DBSession = Depends(get_db),
) -> Optional["User"]:  # noqa: F821
    """Like get_current_user but returns None instead of raising for unauthenticated requests."""
    try:
        return get_current_user(request=request, db=db)
    except HTTPException:
        return None
