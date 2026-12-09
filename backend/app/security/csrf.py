from __future__ import annotations

import secrets

from fastapi import HTTPException, Request, Response, status

from app.config import settings

CSRF_COOKIE_NAME = "ga_csrf"
CSRF_HEADER_NAME = "X-CSRF-Token"


def generate_csrf_token() -> str:
    """Generate a 32-byte URL-safe CSRF token."""
    return secrets.token_urlsafe(32)


def set_csrf_cookie(response: Response, token: str) -> None:
    """
    Set the CSRF token in a readable (non-HttpOnly) cookie so the
    frontend JS can read it and include it as a request header.
    """
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=token,
        max_age=settings.session_max_age,
        httponly=False,          # Must be readable by JS for double-submit pattern
        samesite="strict",
        secure=settings.is_production,
        path="/",
    )


def verify_csrf(request: Request) -> None:
    """
    FastAPI dependency — double-submit cookie pattern.
    Compares the CSRF token in the cookie with the one in the X-CSRF-Token header.
    Safe-methods (GET, HEAD, OPTIONS) are skipped.
    """
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return

    cookie_token: str | None = request.cookies.get(CSRF_COOKIE_NAME)
    header_token: str | None = request.headers.get(CSRF_HEADER_NAME)

    if not cookie_token or not header_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing.",
        )

    # Constant-time comparison to prevent timing attacks
    if not secrets.compare_digest(cookie_token, header_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token mismatch.",
        )
