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
def bh3_env(tmp_path, monkeypatch):
    db_file = tmp_path / "test_bug_hunter_p3.db"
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


def test_boss_hunt_catalogue_broken_fails_and_reference_passes():
    from app.games.bug_hunter_data import BOSS_HUNT_CATALOGUE
    from app.services.code_executor import execute_submission

    for ch in BOSS_HUNT_CATALOGUE:
        for lang in ("python", "javascript"):
            broken = execute_submission(
                language=lang,
                code=ch["broken_code"][lang],
                function_name=ch["function_name"],
                param_types=ch["param_types"],
                return_type=ch["return_type"],
                test_cases=ch["test_cases"],
                time_limit_ms=1500,
                hide_hidden_details=True,
            )
            assert broken.verdict != "Accepted", f"{ch['slug']} ({lang}) broken passed!"

            ref = execute_submission(
                language=lang,
                code=ch["reference_solution"][lang],
                function_name=ch["function_name"],
                param_types=ch["param_types"],
                return_type=ch["return_type"],
                test_cases=ch["test_cases"],
                time_limit_ms=2500,
                hide_hidden_details=True,
            )
            assert ref.verdict == "Accepted", f"{ch['slug']} ({lang}) ref failed: {ref.error_output}"


def test_bug_blitz_solo_streak_multiplier_and_finish(bh3_env):
    from app.games.bug_hunter_data import BUG_HUNTER_CATALOGUE

    c_alice, _, _, _ = bh3_env
    csrf = _login(c_alice, "alice", "AlicePass@123")

    start = c_alice.post(
        "/api/bug-hunter/blitz/start",
        json={"language": "python", "duration_seconds": 240},
        headers={"X-CSRF-Token": csrf},
    )
    assert start.status_code == 201, start.text
    sess = start.json()
    assert sess["status"] == "active"
    assert sess["total_rounds"] == len(BUG_HUNTER_CATALOGUE)

    # Round 1: Easy -> solve with reference solution (+100, streak 1)
    ch1 = sess["current_challenge"]
    assert ch1["difficulty"] == "Easy"
    ref1 = next(c["reference_solution"]["python"] for c in BUG_HUNTER_CATALOGUE if c["slug"] == ch1["slug"])

    r1 = c_alice.post(
        f"/api/bug-hunter/blitz/{sess['id']}/submit",
        json={"language": "python", "code": ref1},
        headers={"X-CSRF-Token": csrf},
    )
    assert r1.status_code == 200
    assert r1.json()["verdict"] == "Accepted"
    assert r1.json()["awarded_points"] == 100
    assert r1.json()["session"]["p1_streak"] == 1

    # Round 2: incorrect submit resets streak to 0 and awards 0
    ch2 = r1.json()["session"]["current_challenge"]
    bad_r2 = c_alice.post(
        f"/api/bug-hunter/blitz/{sess['id']}/submit",
        json={"language": "python", "code": ch2["broken_code"]["python"]},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_r2.status_code == 200
    assert bad_r2.json()["verdict"] != "Accepted"
    assert bad_r2.json()["awarded_points"] == 0
    assert bad_r2.json()["session"]["p1_streak"] == 0

    # Finish early & check blitz_best_score persisted
    fin = c_alice.post(
        f"/api/bug-hunter/blitz/{sess['id']}/finish",
        headers={"X-CSRF-Token": csrf},
    )
    assert fin.status_code == 200
    assert fin.json()["status"] == "completed"
    stats = c_alice.get("/api/bug-hunter/stats/me").json()["stats"]
    assert stats["blitz_best_score"] == 100


def test_boss_hunt_multi_bug_and_achievements(bh3_env):
    from app.games.bug_hunter_data import BOSS_HUNT_CATALOGUE

    c_alice, _, alice_id, _ = bh3_env
    csrf = _login(c_alice, "alice", "AlicePass@123")

    start = c_alice.post(
        "/api/bug-hunter/boss/start",
        json={"language": "python", "difficulty": "Medium"},
        headers={"X-CSRF-Token": csrf},
    )
    assert start.status_code == 201
    match = start.json()
    ch = match["challenge"]
    assert ch["slug"] == "boss-inventory-ledger"

    # Broken code fails
    bad = c_alice.post(
        f"/api/bug-hunter/boss/{match['id']}/submit",
        json={"language": "python", "code": ch["broken_code"]["python"]},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad.status_code == 200
    assert bad.json()["verdict"] == "Wrong Answer"

    # Reference solution passes all tests & unlocks Boss Slayer + Zero-Hint Boss Clear
    ref = next(c["reference_solution"]["python"] for c in BOSS_HUNT_CATALOGUE if c["slug"] == ch["slug"])
    good = c_alice.post(
        f"/api/bug-hunter/boss/{match['id']}/submit",
        json={"language": "python", "code": ref},
        headers={"X-CSRF-Token": csrf},
    )
    assert good.status_code == 200
    data = good.json()
    assert data["verdict"] == "Accepted"
    assert data["match"]["status"] == "completed"
    assert data["match"]["winner_id"] == alice_id
    assert "Boss Slayer" in data["unlocked_achievements"]
    assert "Zero-Hint Boss Clear" in data["unlocked_achievements"]

    stats = c_alice.get("/api/bug-hunter/stats/me").json()["stats"]
    assert stats["boss_completions"] == 1
    assert "Boss Slayer" in stats["boss_achievements"]
