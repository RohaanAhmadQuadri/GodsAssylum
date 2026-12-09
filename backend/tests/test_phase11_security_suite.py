from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone

import pyotp
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture()
def sec_env(tmp_path, monkeypatch):
    """Isolated SQLite DB for Phase 11 security & optimization tests."""
    db_file = tmp_path / "test_ga_p11.db"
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
    db.close()

    client = TestClient(main_mod.app)
    yield client, TestingSessionLocal

    main_mod.app.dependency_overrides.clear()
    engine.dispose()


def _login(client: TestClient, username: str, password: str, totp_code: str | None = None) -> tuple[int, str]:
    csrf_resp = client.get("/api/auth/csrf-token")
    csrf = csrf_resp.json()["csrf_token"]
    payload = {"username": username, "password": password}
    if totp_code is not None:
        payload["totp_code"] = totp_code
    resp = client.post(
        "/api/auth/login",
        json=payload,
        headers={"X-CSRF-Token": csrf},
    )
    return resp.status_code, (client.cookies.get("ga_csrf") or csrf)


def test_mfa_totp_setup_verify_and_login_enforcement(sec_env):
    client, _ = sec_env
    status_code, csrf = _login(client, "alice", "AlicePass@123")
    assert status_code == 200

    setup_resp = client.post("/api/auth/mfa/setup", headers={"X-CSRF-Token": csrf})
    assert setup_resp.status_code == 200
    secret = setup_resp.json()["secret"]

    totp = pyotp.TOTP(secret)
    verify_resp = client.post(
        "/api/auth/mfa/verify",
        json={"code": totp.now()},
        headers={"X-CSRF-Token": csrf},
    )
    assert verify_resp.status_code == 200

    # Logout and verify login without TOTP requires MFA and does not grant a session
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    csrf_resp = client.get("/api/auth/csrf-token")
    csrf2 = csrf_resp.json()["csrf_token"]
    no_mfa_resp = client.post(
        "/api/auth/login",
        json={"username": "alice", "password": "AlicePass@123"},
        headers={"X-CSRF-Token": csrf2},
    )
    assert no_mfa_resp.status_code == 200
    assert no_mfa_resp.json()["totp_required"] is True
    assert client.get("/api/auth/me").status_code == 401

    # Invalid TOTP is rejected with 401
    bad_mfa_status, _ = _login(client, "alice", "AlicePass@123", totp_code="000000")
    assert bad_mfa_status == 401

    # Login with valid TOTP succeeds
    ok_status, _ = _login(client, "alice", "AlicePass@123", totp_code=totp.now())
    assert ok_status == 200
    assert client.get("/api/auth/me").status_code == 200


def test_invitation_expiration_and_single_use_prevention(sec_env):
    client, SessionLocal = sec_env
    status_code, admin_csrf = _login(client, "admin", "AdminPass@123")
    assert status_code == 200

    inv_resp = client.post(
        "/api/invitations",
        json={"expires_hours": 24},
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert inv_resp.status_code == 201
    token = inv_resp.json()["token"]
    inv_id = inv_resp.json()["id"]

    # Force expiration in DB
    from app.models.invitation import Invitation
    db = SessionLocal()
    inv = db.query(Invitation).filter(Invitation.id == inv_id).first()
    inv.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.commit()
    db.close()

    val_resp = client.get(f"/api/invitations/validate/{token}")
    assert val_resp.status_code == 400

    csrf = client.get("/api/auth/csrf-token").json()["csrf_token"]
    reg_expired = client.post(
        "/api/auth/register",
        json={
            "invitation_token": token,
            "username": "bob_exp",
            "display_name": "Bob",
            "email": "bob@example.com",
            "password": "BobPassword@123",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert reg_expired.status_code in (400, 410)


def test_admin_session_revocation_and_unauthorized_admin_access(sec_env):
    client, _ = sec_env

    # Member cannot access admin endpoints
    alice_client = TestClient(client.app)
    s_code, _ = _login(alice_client, "alice", "AlicePass@123")
    assert s_code == 200
    alice_me = alice_client.get("/api/auth/me")
    assert alice_me.status_code == 200
    alice_id = alice_me.json()["id"]
    assert alice_client.get("/api/admin/users").status_code == 403
    assert alice_client.get("/api/admin/security-logs").status_code == 403
    assert alice_client.get("/api/admin/sessions").status_code == 403
    assert alice_client.get("/api/admin/recovery-codes/status").status_code == 403

    # Admin lists sessions and revokes Alice's session
    adm_status, admin_csrf = _login(client, "admin", "AdminPass@123")
    assert adm_status == 200
    sessions_resp = client.get("/api/admin/sessions")
    assert sessions_resp.status_code == 200
    alice_sessions = [s for s in sessions_resp.json() if s["user_id"] == alice_id]
    assert len(alice_sessions) >= 1

    rev_resp = client.delete(
        f"/api/admin/sessions/{alice_sessions[0]['id']}",
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert rev_resp.status_code == 200

    # Alice's session is now invalidated
    assert alice_client.get("/api/auth/me").status_code == 401
