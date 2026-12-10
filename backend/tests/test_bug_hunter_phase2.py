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
def bh2_env(tmp_path, monkeypatch):
    db_file = tmp_path / "test_bug_hunter_p2.db"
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


def test_bug_duel_challenge_sync_scoring_and_reconnection(bh2_env):
    c_alice, c_bob, alice_id, bob_id = bh2_env
    alice_csrf = _login(c_alice, "alice", "AlicePass@123")
    bob_csrf = _login(c_bob, "bob", "BobPass@123")

    with c_alice.websocket_connect("/api/ws/chat") as ws_alice:
        assert ws_alice.receive_json()["type"] == "connected"

        # Alice challenges Bob on Logical Errors / Easy (findMax)
        ch_resp = c_alice.post(
            "/api/bug-hunter/duel/challenge",
            json={
                "opponent_id": bob_id,
                "difficulty": "Easy",
                "category": "Logical Errors",
                "language": "python",
                "duration_seconds": 300,
            },
            headers={"X-CSRF-Token": alice_csrf},
        )
        assert ch_resp.status_code == 201
        match_id = ch_resp.json()["id"]

        # Bob accepts -> Alice gets bug_hunter_duel_started via WebSocket
        acc_resp = c_bob.post(
            f"/api/bug-hunter/duel/matches/{match_id}/accept",
            headers={"X-CSRF-Token": bob_csrf},
        )
        assert acc_resp.status_code == 200
        assert acc_resp.json()["status"] == "active"

        started_evt = ws_alice.receive_json()
        assert started_evt["type"] == "bug_hunter_duel_started"
        assert started_evt["match"]["id"] == match_id
        assert started_evt["match"]["remaining_seconds"] > 0

        # Bob submits an incorrect fix (-20 penalty)
        fn_name = acc_resp.json()["challenge"]["function_name"]
        bad_code = f"def {fn_name}(nums):\n    return -999999\n"
        bad_sub = c_bob.post(
            f"/api/bug-hunter/duel/matches/{match_id}/submit",
            json={"language": "python", "code": bad_code},
            headers={"X-CSRF-Token": bob_csrf},
        )
        assert bad_sub.status_code == 200
        assert bad_sub.json()["submission"]["verdict"] == "Wrong Answer"

        # Alice reconnects / fetches state: sees Bob submitted, but Bob's code is hidden
        reconn = c_alice.get(f"/api/bug-hunter/duel/matches/{match_id}").json()
        assert reconn["player_2_submitted"] is True
        bob_subs_for_alice = [s for s in reconn["submissions"] if s["user_id"] == bob_id]
        assert bob_subs_for_alice[0]["code"] is None

        # Alice submits the valid fix first (+100 +50 +30 = 180)
        from app.games.bug_hunter_data import BUG_HUNTER_CATALOGUE

        good_code = next(
            c["reference_solution"]["python"]
            for c in BUG_HUNTER_CATALOGUE
            if c["function_name"] == fn_name
        )
        good_a = c_alice.post(
            f"/api/bug-hunter/duel/matches/{match_id}/submit",
            json={"language": "python", "code": good_code},
            headers={"X-CSRF-Token": alice_csrf},
        )
        assert good_a.status_code == 200
        assert good_a.json()["submission"]["verdict"] == "Accepted"

        # Bob then submits the valid fix (+100 +50 -20 = 130) -> match completes
        good_b = c_bob.post(
            f"/api/bug-hunter/duel/matches/{match_id}/submit",
            json={"language": "python", "code": good_code},
            headers={"X-CSRF-Token": bob_csrf},
        )
        assert good_b.status_code == 200
        finished = good_b.json()["match"]
        assert finished["status"] == "completed"
        assert finished["winner_id"] == alice_id
        assert finished["player_1_score"] == 180
        assert finished["player_2_score"] == 130
        assert "reference_solution" in finished["challenge"]
        assert all(s["code"] is not None for s in finished["submissions"])

        # Stats updated separately
        a_stats = c_alice.get("/api/bug-hunter/stats/me").json()["stats"]
        assert a_stats["duel_matches"] == 1
        assert a_stats["duel_wins"] == 1


def test_bug_duel_queue_matchmaking_no_duplicates(bh2_env):
    c_alice, c_bob, alice_id, bob_id = bh2_env
    alice_csrf = _login(c_alice, "alice", "AlicePass@123")
    bob_csrf = _login(c_bob, "bob", "BobPass@123")

    q1 = c_alice.post(
        "/api/bug-hunter/duel/queue",
        json={"difficulty": "Easy", "category": "Any", "language": "python"},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert q1.status_code == 200
    assert q1.json()["queued"] is True

    # Re-joining queue must not create duplicate
    q1_dup = c_alice.post(
        "/api/bug-hunter/duel/queue",
        json={"difficulty": "Easy", "category": "Any", "language": "python"},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert q1_dup.status_code == 200
    assert q1_dup.json()["queued"] is True
    assert q1_dup.json()["match"] is None

    # Bob joins queue -> immediate active match created
    q2 = c_bob.post(
        "/api/bug-hunter/duel/queue",
        json={"difficulty": "Easy", "category": "Any", "language": "python"},
        headers={"X-CSRF-Token": bob_csrf},
    )
    assert q2.status_code == 200
    assert q2.json()["queued"] is False
    match = q2.json()["match"]
    assert match["status"] == "active"
    assert {match["player_1"]["id"], match["player_2"]["id"]} == {alice_id, bob_id}
