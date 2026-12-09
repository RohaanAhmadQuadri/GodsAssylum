from __future__ import annotations

import secrets
from typing import List

from app.security.password import hash_password, verify_password


def _format_code(raw: str) -> str:
    """Format a 16-char hex string as XXXX-XXXX-XXXX-XXXX."""
    return f"{raw[0:4]}-{raw[4:8]}-{raw[8:12]}-{raw[12:16]}"


def generate_recovery_codes() -> List[str]:
    """
    Generate 10 one-time recovery codes.
    Each code is 16 uppercase hex characters grouped as XXXX-XXXX-XXXX-XXXX.
    """
    codes = []
    for _ in range(10):
        raw = secrets.token_hex(8).upper()  # 8 bytes → 16 hex chars
        codes.append(_format_code(raw))
    return codes


def hash_recovery_code(code: str) -> str:
    """Hash a recovery code with Argon2id (strip dashes before hashing)."""
    normalised = code.replace("-", "").upper()
    return hash_password(normalised)


def verify_recovery_code(db, user_id: str, plain_code: str) -> bool:
    """
    Try the provided plain-text code against all unused recovery codes for a user.
    If a match is found, marks it as used and returns True.
    Returns False if no match.
    """
    from app.models.recovery_code import RecoveryCode  # local import
    from datetime import datetime, timezone

    normalised = plain_code.replace("-", "").upper()
    unused_codes = (
        db.query(RecoveryCode)
        .filter(RecoveryCode.user_id == user_id, RecoveryCode.used.is_(False))
        .all()
    )

    for rc in unused_codes:
        if verify_password(normalised, rc.code_hash):
            rc.used = True
            rc.used_at = datetime.now(timezone.utc)
            db.commit()
            return True

    return False
