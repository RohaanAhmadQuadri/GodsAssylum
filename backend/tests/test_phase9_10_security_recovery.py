from __future__ import annotations

import os
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture()
def test_env(tmp_path, monkeypatch):
    """Set up an isolated SQLite DB for Phase 9/10 security & recovery tests."""
    db_file = tmp_path / "test_ga_p9.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://localhost:3000")

    from app.config import get_settings, settings
    get_settings.cache_clear()
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{db_file}")
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))

    from app.database import database as db_mod
    from app.database.database import Base

    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    monkeypatch.setattr(db_mod, "engine", engine)
    monkeypatch.setattr(db_mod, "SessionLocal", TestingSessionLocal)

    import app.models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    import main as main_mod
    from app.models.user import User
    from app.security.password import hash_password
    from app.security.rate_limiter import limiter

    limiter._storage.reset()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main_mod.app.dependency_overrides[db_mod.get_db] = override_get_db

    db = TestingSessionLocal()
    admin = User(
        username="admin",
        display_name="Commander",
        email="admin@example.com",
        password_hash=hash_password("AdminPass@123"),
        role="admin",
        status="active",
    )
    alice = User(
        username="alice",
        display_name="Alice",
        email="alice@example.com",
        password_hash=hash_password("AlicePass@123"),
        role="member",
        status="active",
    )
    db.add_all([admin, alice])
    db.commit()
    db.refresh(admin)
    db.refresh(alice)
    alice_id = alice.id
    db.close()

    client = TestClient(main_mod.app)
    yield client, TestingSessionLocal, db_file, alice_id, tmp_path

    main_mod.app.dependency_overrides.clear()
    engine.dispose()


def _login(client: TestClient, username: str, password: str) -> str:
    csrf_resp = client.get("/api/auth/csrf-token")
    csrf = csrf_resp.json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 200, resp.text
    return client.cookies.get("ga_csrf") or csrf


def test_admin_recovery_vault_reauth_and_one_time_recovery(test_env):
    client, _, _, _, _ = test_env
    admin_csrf = _login(client, "admin", "AdminPass@123")

    # Wrong password for regeneration must fail
    bad_gen = client.post(
        "/api/admin/recovery-codes/generate",
        json={"current_password": "WrongPassword@99"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert bad_gen.status_code == 401

    # Valid re-authentication generates 10 codes
    gen = client.post(
        "/api/admin/recovery-codes/generate",
        json={"current_password": "AdminPass@123"},
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert gen.status_code == 200
    codes = gen.json()["codes"]
    assert len(codes) == 10

    status_resp = client.get("/api/admin/recovery-codes/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["remaining"] == 10

    # Use one recovery code to reset admin password
    csrf = client.get("/api/auth/csrf-token").json()["csrf_token"]
    rec_resp = client.post(
        "/api/auth/admin-recovery",
        json={
            "username": "admin",
            "recovery_code": codes[0],
            "new_password": "NewAdminPass@456",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert rec_resp.status_code == 200

    # Reusing the same code must fail
    reuse_resp = client.post(
        "/api/auth/admin-recovery",
        json={
            "username": "admin",
            "recovery_code": codes[0],
            "new_password": "AnotherPass@789",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert reuse_resp.status_code == 401

    # Log in with new password and check remaining codes == 9
    _login(client, "admin", "NewAdminPass@456")
    status_after = client.get("/api/admin/recovery-codes/status").json()
    assert status_after["remaining"] == 9
    assert status_after["used"] == 1


def test_admin_issued_single_use_member_password_reset(test_env):
    client, _, _, alice_id, _ = test_env

    # Ordinary member cannot issue reset tokens
    alice_csrf = _login(client, "alice", "AlicePass@123")
    assert client.post(
        f"/api/admin/users/{alice_id}/reset-password-token",
        headers={"X-CSRF-Token": alice_csrf},
    ).status_code == 403

    # Admin issues reset token for Alice
    admin_csrf = _login(client, "admin", "AdminPass@123")
    tok_resp = client.post(
        f"/api/admin/users/{alice_id}/reset-password-token",
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert tok_resp.status_code == 200
    reset_token = tok_resp.json()["reset_token"]

    # Consume token once
    csrf = client.get("/api/auth/csrf-token").json()["csrf_token"]
    reset_resp = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "AliceNewPass@789"},
        headers={"X-CSRF-Token": csrf},
    )
    assert reset_resp.status_code == 200

    # Reusing token must fail
    reuse_resp = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "AliceNewPass@000"},
        headers={"X-CSRF-Token": csrf},
    )
    assert reuse_resp.status_code == 400

    # Alice logs in with new password
    _login(client, "alice", "AliceNewPass@789")


def test_security_middleware_suspicious_detection_and_log_filtering(test_env):
    client, _, _, _, _ = test_env

    # Trigger suspicious user-agent detection
    probe = client.get("/api/health", headers={"User-Agent": "sqlmap/1.7"})
    assert probe.status_code == 400

    _login(client, "admin", "AdminPass@123")
    logs_resp = client.get("/api/admin/security-logs?event_type=suspicious_activity&search=suspicious")
    assert logs_resp.status_code == 200
    assert logs_resp.json()["total"] >= 1


def test_encrypted_backup_and_restore_integrity(test_env):
    _, _, db_file, _, tmp_path = test_env
    from scripts.backup_db import create_encrypted_backup, restore_encrypted_backup

    backup_file = tmp_path / "backups" / "ga_test.enc"
    restored_db = tmp_path / "restored.db"

    create_encrypted_backup(str(db_file), str(backup_file), "SuperSecretPassphrase123!")
    assert backup_file.is_file()

    # Wrong passphrase must fail
    with pytest.raises(ValueError):
        restore_encrypted_backup(str(backup_file), str(restored_db), "WrongPassphrase123!")

    # Correct passphrase restores valid SQLite DB
    restore_encrypted_backup(str(backup_file), str(restored_db), "SuperSecretPassphrase123!")
    conn = sqlite3.connect(str(restored_db))
    try:
        count = conn.execute("SELECT COUNT(*) FROM users;").fetchone()[0]
        assert count == 2
    finally:
        conn.close()
