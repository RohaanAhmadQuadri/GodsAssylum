from __future__ import annotations

import re

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import settings

# User-agent patterns to outright reject (scanners, exploit kits, etc.)
_BLOCKED_UA_PATTERNS = [
    re.compile(r"sqlmap", re.I),
    re.compile(r"nikto", re.I),
    re.compile(r"masscan", re.I),
    re.compile(r"zgrab", re.I),
    re.compile(r"nmap", re.I),
    re.compile(r"python-requests/0\.", re.I),
]

_SUSPICIOUS_PATH_PATTERNS = [
    re.compile(r"\.\./|\.\.\\", re.I),
    re.compile(r"(/etc/passwd|/proc/self|wp-admin|wp-login\.php|\.env$|\.git/)", re.I),
]


def _record_suspicious_event(description: str, path: str) -> None:
    """Best-effort security log entry for blocked/suspicious API probes (no PII/secrets)."""
    try:
        from app.database import database as db_mod
        from app.services import security_log_service

        db = db_mod.SessionLocal()
        try:
            security_log_service.log_event(
                db,
                event_type="suspicious_activity",
                description=description,
                severity="warning",
                extra_data={"path": path[:120]},
            )
        finally:
            db.close()
    except Exception:
        pass


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Add security-hardening HTTP response headers and enforce:
    - Request body size limit
    - Suspicious user-agent blocking
    """

    async def dispatch(self, request: Request, call_next):
        # ----------------------------------------------------------------
        # 1. Block clearly malicious user-agents
        # ----------------------------------------------------------------
        ua = request.headers.get("user-agent", "")
        path = request.url.path or ""
        for pattern in _BLOCKED_UA_PATTERNS:
            if pattern.search(ua):
                _record_suspicious_event(
                    f"Blocked request with suspicious user-agent pattern on {path[:80]}",
                    path,
                )
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Bad request."},
                )

        for pattern in _SUSPICIOUS_PATH_PATTERNS:
            if pattern.search(path):
                _record_suspicious_event(
                    f"Blocked suspicious path probe: {path[:80]}",
                    path,
                )
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Bad request."},
                )

        # ----------------------------------------------------------------
        # 2. Enforce request body size limit (before reading body)
        # ----------------------------------------------------------------
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                cl = int(content_length)
                if cl > settings.max_request_size_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request body too large."},
                    )
            except ValueError:
                pass  # Let the framework handle malformed content-length

        # ----------------------------------------------------------------
        # 3. Process the request
        # ----------------------------------------------------------------
        response: Response = await call_next(request)

        # ----------------------------------------------------------------
        # 4. Attach security headers to every response
        # ----------------------------------------------------------------
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )

        # Build a strict CSP — adjust 'connect-src' for your frontend origin
        frontend_origins = " ".join(settings.allowed_origins_list)
        csp_parts = [
            "default-src 'self'",
            f"connect-src 'self' ws: wss: {frontend_origins}",
            "img-src 'self' data:",
            "script-src 'self'",
            "style-src 'self' 'unsafe-inline'",
            "font-src 'self'",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "frame-ancestors 'none'",
        ]
        response.headers["Content-Security-Policy"] = "; ".join(csp_parts)

        if settings.is_production:
            response.headers["Strict-Transport-Security"] = (
                "max-age=63072000; includeSubDomains; preload"
            )

        return response
