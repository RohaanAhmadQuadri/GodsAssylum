from __future__ import annotations

import os
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture()
def bh4_env(tmp_path, monkeypatch):
    db_file = tmp_path / "test_bug_hunter_p4.db"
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
    from app.routers import ws as ws_mod

    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    monkeypatch.setattr(db_mod, "engine", engine)
    monkeypatch.setattr(db_mod, "SessionLocal", TestingSessionLocal)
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
    )
    bob = User(
        username="bob",
        display_name="Bob",
        email="bob@example.com",
        password_hash=hash_password("BobPass@123"),
        role="member",
        status="active",
    )
    db.add_all([alice, bob])
    db.commit()
    db.refresh(alice)
    db.refresh(bob)
    alice_id, bob_id = alice.id, bob.id
    db.close()

    c_alice = TestClient(main_mod.app)
    c_bob = TestClient(main_mod.app)
    yield c_alice, c_bob, alice_id, bob_id

    main_mod.app.dependency_overrides.clear()
    engine.dispose()


def _login(client: TestClient, username: str, password: str) -> str:
    csrf = client.get("/api/auth/csrf-token").json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 200, resp.text
    return client.cookies.get("ga_csrf") or csrf


def test_daily_challenge_shared_streak_and_leaderboard(bh4_env):
    from app.games.bug_hunter_data import BUG_HUNTER_CATALOGUE

    c_alice, c_bob, alice_id, bob_id = bh4_env
    alice_csrf = _login(c_alice, "alice", "AlicePass@123")
    bob_csrf = _login(c_bob, "bob", "BobPass@123")

    d_a = c_alice.get("/api/bug-hunter/daily").json()
    d_b = c_bob.get("/api/bug-hunter/daily").json()
    assert d_a["challenge"]["slug"] == d_b["challenge"]["slug"]
    slug = d_a["challenge"]["slug"]
    ref = next(c["reference_solution"]["python"] for c in BUG_HUNTER_CATALOGUE if c["slug"] == slug)

    # Alice submits fast valid fix -> gets Speed Demon + First Fix
    sub_a = c_alice.post(
        "/api/bug-hunter/daily/submit",
        json={"language": "python", "code": ref, "elapsed_seconds": 15},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert sub_a.status_code == 200
    assert sub_a.json()["verdict"] == "Accepted"
    assert sub_a.json()["daily"]["daily_streak"] == 1
    assert "First Fix" in sub_a.json()["unlocked_achievements"]
    assert "Speed Demon" in sub_a.json()["unlocked_achievements"]

    # Duplicate daily solve rejected with 409
    dup_a = c_alice.post(
        "/api/bug-hunter/daily/submit",
        json={"language": "python", "code": ref, "elapsed_seconds": 15},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert dup_a.status_code == 409

    # Bob solves slower -> Alice ranks #1 on daily leaderboard
    sub_b = c_bob.post(
        "/api/bug-hunter/daily/submit",
        json={"language": "python", "code": ref, "elapsed_seconds": 120},
        headers={"X-CSRF-Token": bob_csrf},
    )
    assert sub_b.status_code == 200
    daily_lb = sub_b.json()["daily"]["daily_leaderboard"]
    assert len(daily_lb) == 2
    assert daily_lb[0]["user_id"] == alice_id
    assert daily_lb[1]["user_id"] == bob_id


def test_bug_hunter_leaderboard_periods_achievements_and_profile_stats(bh4_env):
    from app.games.bug_hunter_data import BOSS_HUNT_CATALOGUE

    c_alice, _, alice_id, _ = bh4_env
    alice_csrf = _login(c_alice, "alice", "AlicePass@123")

    # Complete a Boss Hunt -> unlocks Boss Killer + First Fix
    boss_start = c_alice.post(
        "/api/bug-hunter/boss/start",
        json={"language": "python", "difficulty": "Medium"},
        headers={"X-CSRF-Token": alice_csrf},
    ).json()
    ref = next(
        c["reference_solution"]["python"]
        for c in BOSS_HUNT_CATALOGUE
        if c["slug"] == boss_start["challenge"]["slug"]
    )
    c_alice.post(
        f"/api/bug-hunter/boss/{boss_start['id']}/submit",
        json={"language": "python", "code": ref},
        headers={"X-CSRF-Token": alice_csrf},
    )

    ach = c_alice.get("/api/bug-hunter/achievements").json()
    assert "Boss Killer" in ach["unlocked"]
    assert "First Fix" in ach["unlocked"]

    # Check all leaderboard period filters
    for period in ("all", "daily", "weekly", "monthly"):
        lb = c_alice.get(f"/api/bug-hunter/leaderboard?period={period}").json()
        assert len(lb["rankings"]) >= 1
        assert lb["rankings"][0]["user_id"] == alice_id

    # Profile stats endpoint
    p_stats = c_alice.get(f"/api/bug-hunter/stats/{alice_id}").json()
    assert p_stats["boss_completions"] == 1
    assert p_stats["total_games"] >= 1
    assert "Boss Killer" in p_stats["achievements"]
