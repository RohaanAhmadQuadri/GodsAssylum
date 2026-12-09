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
def golf_env(tmp_path, monkeypatch):
    db_file = tmp_path / "test_code_golf.db"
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


def test_code_golf_multiplayer_shortest_valid_wins_and_hides_opponent_code(golf_env):
    c_alice, c_bob, alice_id, bob_id = golf_env
    alice_csrf = _login(c_alice, "alice", "AlicePass@123")
    bob_csrf = _login(c_bob, "bob", "BobPass@123")

    # Alice connects WebSocket so she receives automatic match start
    with c_alice.websocket_connect("/api/ws/chat") as ws_alice:
        conn_evt = ws_alice.receive_json()
        assert conn_evt["type"] == "connected"

        # Challenge Bob on Mathematics/Easy (Digital Root: addDigits)
        ch_resp = c_alice.post(
            "/api/code-golf/challenge",
            json={
                "opponent_id": bob_id,
                "difficulty": "Easy",
                "topic": "Mathematics",
                "duration_seconds": 300,
            },
            headers={"X-CSRF-Token": alice_csrf},
        )
        assert ch_resp.status_code == 201, ch_resp.text
        match = ch_resp.json()
        match_id = match["id"]
        assert match["status"] == "pending"
        assert match["duration_seconds"] == 300
        # Hidden test cases must not be exposed
        assert len(match["problem"]["public_test_cases"]) < match["problem"]["total_test_cases"]

        # Bob accepts -> Alice automatically gets code_golf_started via WebSocket
        acc_resp = c_bob.post(
            f"/api/code-golf/matches/{match_id}/accept",
            headers={"X-CSRF-Token": bob_csrf},
        )
        assert acc_resp.status_code == 200
        assert acc_resp.json()["status"] == "active"
        assert acc_resp.json()["remaining_seconds"] > 0

        started_evt = ws_alice.receive_json()
        assert started_evt["type"] == "code_golf_started"
        assert started_evt["match"]["id"] == match_id

        # Alice submits a longer valid Python solution (with CRLF to test normalization)
        alice_code = "def addDigits(n):\r\n    return 0 if n==0 else 1+(n-1)%9\r\n"
        sub_a = c_alice.post(
            f"/api/code-golf/matches/{match_id}/submit",
            json={"language": "python", "code": alice_code},
            headers={"X-CSRF-Token": alice_csrf},
        )
        assert sub_a.status_code == 200, sub_a.text
        assert sub_a.json()["submission"]["verdict"] == "Accepted"
        assert sub_a.json()["submission"]["char_count"] == len(alice_code.replace("\r\n", "\n"))

        # Duplicate submission by Alice must be rejected
        dup_a = c_alice.post(
            f"/api/code-golf/matches/{match_id}/submit",
            json={"language": "python", "code": alice_code},
            headers={"X-CSRF-Token": alice_csrf},
        )
        assert dup_a.status_code == 409

        # Before Bob submits, Bob MUST NOT see Alice's code
        bob_view = c_bob.get(f"/api/code-golf/matches/{match_id}").json()
        assert bob_view["player_1_submitted"] is True
        alice_sub_visible_to_bob = [s for s in bob_view["submissions"] if s["user_id"] == alice_id][0]
        assert alice_sub_visible_to_bob["code"] is None
        assert alice_sub_visible_to_bob["char_count"] is None

        # Bob submits a SHORTER but INVALID solution -> Alice must still win!
        bob_bad_code = "def addDigits(n):return 0"
        sub_b = c_bob.post(
            f"/api/code-golf/matches/{match_id}/submit",
            json={"language": "python", "code": bob_bad_code},
            headers={"X-CSRF-Token": bob_csrf},
        )
        assert sub_b.status_code == 200
        finished = sub_b.json()["match"]
        assert finished["status"] == "completed"
        assert finished["winner_id"] == alice_id
        assert finished["is_draw"] is False
        # Both codes are now revealed
        assert all(s["code"] is not None for s in finished["submissions"])


def test_code_golf_solo_practice_and_leaderboard_separation(golf_env):
    c_alice, _, alice_id, _ = golf_env
    alice_csrf = _login(c_alice, "alice", "AlicePass@123")

    solo_resp = c_alice.post(
        "/api/code-golf/solo",
        json={"difficulty": "Easy", "topic": "Bit Manipulation"},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert solo_resp.status_code == 201
    match = solo_resp.json()
    assert match["mode"] == "solo"
    assert match["problem"]["function_name"] == "singleNumber"

    # Submit valid short solution
    code = "def singleNumber(a):\n r=0\n for x in a:r^=x\n return r"
    sub = c_alice.post(
        f"/api/code-golf/matches/{match['id']}/submit",
        json={"language": "python", "code": code},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert sub.status_code == 200
    assert sub.json()["submission"]["verdict"] == "Accepted"
    assert sub.json()["match"]["status"] == "completed"

    # Stats & leaderboard are populated and independent of Code Battle
    stats = c_alice.get("/api/code-golf/stats/me").json()
    assert stats["shortest_accepted_chars"] == len(code)
    assert stats["favourite_language"] == "python"
    assert len(stats["personal_records"]) == 1

    lb = c_alice.get("/api/code-golf/leaderboard").json()["rankings"]
    assert len(lb) == 1
    assert lb[0]["user_id"] == alice_id
    assert lb[0]["shortest_accepted_chars"] == len(code)
