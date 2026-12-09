"""
GOD'S ASSYLUM — Encrypted Database Backup & Restoration Utility
=================================================================
Usage:
    python backend/scripts/backup_db.py backup --output ./backups/ga_backup.enc
    python backend/scripts/backup_db.py restore --input ./backups/ga_backup.enc --output ./godsassylum_restored.db
    python backend/scripts/backup_db.py verify --input ./backups/ga_backup.enc
"""
from __future__ import annotations

import argparse
import base64
import getpass
import gzip
import os
import secrets
import sqlite3
import sys
import tempfile

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_DB_PATH = os.path.join(BACKEND_DIR, "godsassylum.db")


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


def _get_passphrase(confirm: bool = False) -> str:
    env_pw = os.environ.get("BACKUP_PASSPHRASE")
    if env_pw:
        return env_pw
    pw = getpass.getpass("Backup encryption passphrase: ")
    if confirm:
        pw2 = getpass.getpass("Confirm passphrase: ")
        if pw != pw2:
            raise ValueError("Passphrases do not match.")
    if len(pw) < 12:
        raise ValueError("Passphrase must be at least 12 characters.")
    return pw


def create_encrypted_backup(db_path: str, output_path: str, passphrase: str) -> None:
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"Database file not found: {db_path}")

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp:
        tmp_path = tmp.name

    try:
        src = sqlite3.connect(db_path)
        dst = sqlite3.connect(tmp_path)
        with dst:
            src.backup(dst)
        src.close()
        dst.close()

        with open(tmp_path, "rb") as f:
            compressed = gzip.compress(f.read(), compresslevel=6)

        salt = secrets.token_bytes(16)
        fernet = Fernet(_derive_key(passphrase, salt))
        encrypted = fernet.encrypt(compressed)

        with open(output_path, "wb") as out:
            out.write(b"GABK1" + salt + encrypted)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def restore_encrypted_backup(input_path: str, output_path: str, passphrase: str) -> None:
    with open(input_path, "rb") as f:
        blob = f.read()

    if len(blob) < 22 or blob[:5] != b"GABK1":
        raise ValueError("Invalid backup file header.")

    salt = blob[5:21]
    token = blob[21:]
    fernet = Fernet(_derive_key(passphrase, salt))
    try:
        compressed = fernet.decrypt(token)
    except InvalidToken as exc:
        raise ValueError("Decryption failed: wrong passphrase or corrupted backup.") from exc

    raw_db = gzip.decompress(compressed)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "wb") as out:
        out.write(raw_db)

    # Integrity check on restored SQLite DB
    conn = sqlite3.connect(output_path)
    try:
        res = conn.execute("PRAGMA integrity_check;").fetchone()
        if not res or res[0] != "ok":
            raise RuntimeError(f"SQLite integrity check failed: {res}")
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="God's Assylum encrypted DB backup & restore")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bak = sub.add_parser("backup", help="Create an encrypted database backup")
    p_bak.add_argument("--db", default=DEFAULT_DB_PATH)
    p_bak.add_argument("--output", required=True)

    p_res = sub.add_parser("restore", help="Restore an encrypted database backup")
    p_res.add_argument("--input", required=True)
    p_res.add_argument("--output", required=True)

    p_ver = sub.add_parser("verify", help="Verify decryption and SQLite integrity of a backup")
    p_ver.add_argument("--input", required=True)

    args = parser.parse_args()

    try:
        if args.command == "backup":
            pw = _get_passphrase(confirm=True)
            create_encrypted_backup(args.db, args.output, pw)
            print(f"[OK] Encrypted backup written to: {args.output}")
        elif args.command == "restore":
            pw = _get_passphrase(confirm=False)
            restore_encrypted_backup(args.input, args.output, pw)
            print(f"[OK] Backup restored and verified at: {args.output}")
        elif args.command == "verify":
            pw = _get_passphrase(confirm=False)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as tmp:
                tmp_path = tmp.name
            try:
                restore_encrypted_backup(args.input, tmp_path, pw)
                print("[OK] Backup decrypted and passed SQLite PRAGMA integrity_check.")
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
        return 0
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
