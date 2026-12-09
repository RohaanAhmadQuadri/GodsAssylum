"""
GOD'S ASSYLUM — Local Server-Console Administrator Recovery Procedure
=====================================================================
Run directly on the host server console when an administrator is locked out:
    python backend/scripts/admin_console_recover.py --username <admin_username>
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.database.database import SessionLocal  # noqa: E402
from app.models.recovery_code import RecoveryCode  # noqa: E402
from app.models.user import User  # noqa: E402
from app.security.password import hash_password  # noqa: E402
from app.security.recovery import generate_recovery_codes, hash_recovery_code  # noqa: E402
from app.security.session import revoke_all_user_sessions  # noqa: E402
from app.services import security_log_service  # noqa: E402


def _validate_password(pw: str) -> bool:
    return (
        len(pw) >= 10
        and any(c.isupper() for c in pw)
        and any(c.islower() for c in pw)
        and any(c.isdigit() for c in pw)
        and any(c in "!@#$%^&*()_+-=[]{}|;':\",./<>?" for c in pw)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="God's Assylum local admin console recovery")
    parser.add_argument("--username", required=True, help="Administrator username")
    parser.add_argument("--regenerate-codes", action="store_true", help="Also regenerate 10 recovery codes")
    parser.add_argument("--disable-mfa", action="store_true", help="Disable TOTP MFA if device was lost")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == args.username.strip().lower()).first()
        if not user or user.role != "admin":
            print("Error: Administrator account not found.", file=sys.stderr)
            return 1

        pw1 = getpass.getpass("Enter new administrator password: ")
        pw2 = getpass.getpass("Confirm new administrator password: ")
        if pw1 != pw2:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1
        if not _validate_password(pw1):
            print(
                "Error: Password must be >=10 chars with uppercase, lowercase, digit, and special character.",
                file=sys.stderr,
            )
            return 1

        user.password_hash = hash_password(pw1)
        if args.disable_mfa:
            user.totp_enabled = False
            user.totp_secret = None

        revoke_all_user_sessions(db, user.id)

        new_codes = None
        if args.regenerate_codes:
            db.query(RecoveryCode).filter(RecoveryCode.user_id == user.id).delete()
            new_codes = generate_recovery_codes()
            for code in new_codes:
                db.add(RecoveryCode(user_id=user.id, code_hash=hash_recovery_code(code)))

        db.commit()

        security_log_service.log_event(
            db,
            event_type="recovery_code_used",
            user_id=user.id,
            description=f"Local server-console recovery executed for admin {user.username}",
            severity="critical",
        )

        print(f"\n[OK] Administrator '{user.username}' password updated and all active sessions revoked.")
        if new_codes:
            print("\nNew One-Time Recovery Codes (store securely — shown once):")
            for code in new_codes:
                print(f"  {code}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
