from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture()
def test_env(tmp_path, monkeypatch):
    db_file = tmp_path / "test_phase7.db"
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

    import app.routers.ws as ws_mod

    monkeypatch.setattr(ws_mod, "SessionLocal", TestingSessionLocal)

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
    alice = User(
        username="alice",
        display_name="Alice",
        email="alice@example.com",
        password_hash=hash_password("AlicePass@123"),
        role="member",
        status="active",
        platform_time_seconds=3600,
    )
    bob = User(
        username="bob",
        display_name="Bob",
        email="bob@example.com",
        password_hash=hash_password("BobPass@123"),
        role="member",
        status="active",
        platform_time_seconds=1200,
    )
    db.add_all([alice, bob])
    db.commit()
    db.close()

    yield main_mod.app, TestingSessionLocal

    main_mod.app.dependency_overrides.clear()
    engine.dispose()


def _login(app, username: str, password: str) -> TestClient:
    c = TestClient(app)
    assert c.get("/api/auth/csrf-token").status_code == 200
    assert c.post("/api/auth/login", json={"username": username, "password": password}).status_code == 200
    return c


def _csrf(c: TestClient) -> dict[str, str]:
    token = c.cookies.get("ga_csrf")
    return {"X-CSRF-Token": token} if token else {}


def test_leaderboards_history_and_capped_uptime(test_env):
    app, SessionLocal = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    alice_id = alice.get("/api/auth/me").json()["id"]
    bob_id = bob.get("/api/auth/me").json()["id"]

    # Create and complete a 1v1 Tic-Tac-Toe match (Alice wins)
    chal = alice.post(
        "/api/arena/challenges",
        json={"opponent_id": bob_id, "game_type": "tic_tac_toe"},
        headers=_csrf(alice),
    )
    mid = chal.json()["id"]
    assert bob.post(f"/api/arena/matches/{mid}/accept", headers=_csrf(bob)).status_code == 200
    for pos, cl in ((0, alice), (3, bob), (1, alice), (4, bob), (2, alice)):
        assert cl.post(f"/api/arena/matches/{mid}/move", json={"position": pos}, headers=_csrf(cl)).status_code == 200

    # Gaming leaderboard (all-time & weekly & game-specific)
    lb = alice.get("/api/leaderboard/gaming?period=all&game_type=all").json()["rankings"]
    assert lb[0]["user"]["id"] == alice_id
    assert lb[0]["wins"] == 1
    assert lb[0]["points"] == 25
    assert "email" not in lb[0]["user"]
    assert "online" not in lb[0]["user"]

    lb_chess = alice.get("/api/leaderboard/gaming?period=weekly&game_type=chess").json()["rankings"]
    assert all(r["games_played"] == 0 for r in lb_chess)

    # Activity (Platform uptime) leaderboard is separate and omits online status
    act = alice.get("/api/leaderboard/activity").json()["rankings"]
    assert act[0]["user"]["id"] == alice_id
    assert act[0]["platform_time_seconds"] >= 3600
    assert "online" not in act[0]["user"]

    # Verify idle time cap (even if session.last_active_at was 10 hours ago, only <= 900s is credited)
    from app.models.session import Session as SessionModel
    from app.security.session import refresh_session

    db = SessionLocal()
    sess = db.query(SessionModel).filter(SessionModel.user_id == bob_id, SessionModel.revoked.is_(False)).first()
    sess.last_active_at = datetime.now(timezone.utc) - timedelta(hours=10)
    db.commit()
    refresh_session(db, sess)
    from app.models.user import User

    bob_after = db.query(User).filter(User.id == bob_id).first()
    assert bob_after.platform_time_seconds == 1200 + 900
    db.close()

    # Personal history & analytics
    hist = alice.get("/api/history/me").json()
    assert hist["summary"]["total_matches"] == 1
    assert hist["summary"]["wins"] == 1
    assert hist["summary"]["win_rate"] == 100.0
    assert len(hist["charts"]["games_over_time"]) == 1
    assert len(hist["charts"]["most_played_games"]) == 1
    assert hist["matches"][0]["id"] == mid
