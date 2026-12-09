from __future__ import annotations

import json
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
    db_file = tmp_path / "test_phase6.db"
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
    for uname, dname in (("alice", "Alice"), ("bob", "Bob"), ("charlie", "Charlie")):
        db.add(
            User(
                username=uname,
                display_name=dname,
                email=f"{uname}@example.com",
                password_hash=hash_password(f"{dname}Pass@123"),
                role="member",
                status="active",
            )
        )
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


def test_multiplayer_custom_quiz_limits_host_controls_and_rematch(test_env):
    app, _ = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    charlie = _login(app, "charlie", "CharliePass@123")

    alice_id = alice.get("/api/auth/me").json()["id"]

    # Create a 2-player Custom room with 1 custom question
    room_resp = alice.post(
        "/api/multiplayer/rooms",
        json={
            "title": "Cipher Quiz",
            "game_type": "custom",
            "max_players": 2,
            "total_rounds": 1,
            "round_duration_seconds": 30,
            "custom_questions": [
                {
                    "prompt": "Which hash is used by God's Assylum?",
                    "options": ["MD5", "SHA1", "Argon2id", "ROT13"],
                    "correct_index": 2,
                }
            ],
        },
        headers=_csrf(alice),
    )
    assert room_resp.status_code == 201, room_resp.text
    room = room_resp.json()
    room_id = room["id"]
    code = room["room_code"]

    # Bob joins via room code
    join_bob = bob.post("/api/multiplayer/rooms/join", json={"room_code": code}, headers=_csrf(bob))
    assert join_bob.status_code == 200
    assert len(join_bob.json()["players"]) == 2

    # Charlie is rejected because max_players == 2
    join_charlie = charlie.post("/api/multiplayer/rooms/join", json={"room_code": code}, headers=_csrf(charlie))
    assert join_charlie.status_code == 400

    # Charlie cannot subscribe to mp:<room_id> WebSocket
    with charlie.websocket_connect("/api/ws/chat") as ws_charlie:
        assert ws_charlie.receive_json()["type"] == "connected"
        ws_charlie.send_json({"action": "subscribe", "room": f"mp:{room_id}"})
        err = ws_charlie.receive_json()
        assert err["type"] == "error"

    # Bob (non-host) cannot start the match
    assert bob.post(f"/api/multiplayer/rooms/{room_id}/start", headers=_csrf(bob)).status_code == 403

    # Alice (host) starts match -> correct_index is hidden while round is open
    started = alice.post(f"/api/multiplayer/rooms/{room_id}/start", headers=_csrf(alice))
    assert started.status_code == 200
    assert started.json()["status"] == "active"
    assert started.json()["game_state"]["question"]["correct_index"] is None

    # Alice answers correctly (2), Bob answers wrong (0) -> round resolves & match completes
    assert alice.post(
        f"/api/multiplayer/rooms/{room_id}/submit",
        json={"answer_index": 2},
        headers=_csrf(alice),
    ).status_code == 200

    # Duplicate submission in same round rejected
    assert alice.post(
        f"/api/multiplayer/rooms/{room_id}/submit",
        json={"answer_index": 2},
        headers=_csrf(alice),
    ).status_code == 400

    final = bob.post(
        f"/api/multiplayer/rooms/{room_id}/submit",
        json={"answer_index": 0},
        headers=_csrf(bob),
    )
    assert final.status_code == 200
    fdata = final.json()
    assert fdata["status"] == "completed"
    assert fdata["winner_id"] == alice_id
    assert fdata["game_state"]["question"]["correct_index"] == 2

    # Match history includes completed room
    hist = alice.get("/api/multiplayer/history").json()
    assert any(r["id"] == room_id for r in hist)

    # Rematch creates a fresh waiting room with same players
    rematch = alice.post(f"/api/multiplayer/rooms/{room_id}/rematch", headers=_csrf(alice))
    assert rematch.status_code == 201
    assert rematch.json()["status"] == "waiting"
    assert len(rematch.json()["players"]) == 2


def test_multiplayer_word_guessing_and_reaction_validation(test_env):
    app, SessionLocal = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    alice_id = alice.get("/api/auth/me").json()["id"]

    # Word guessing 1-round room
    wg_room = alice.post(
        "/api/multiplayer/rooms",
        json={"title": "Word Sprint", "game_type": "word_guessing", "max_players": 4, "total_rounds": 1},
        headers=_csrf(alice),
    ).json()
    wg_id = wg_room["id"]
    assert bob.post("/api/multiplayer/rooms/join", json={"room_code": wg_room["room_code"]}, headers=_csrf(bob)).status_code == 200
    assert alice.post(f"/api/multiplayer/rooms/{wg_id}/start", headers=_csrf(alice)).status_code == 200

    from app.models.multiplayer import MultiplayerRoom

    db = SessionLocal()
    row = db.query(MultiplayerRoom).filter(MultiplayerRoom.id == wg_id).first()
    secret = json.loads(row.state_json)["words"][0]
    db.close()

    # Alice solves it first
    s1 = alice.post(f"/api/multiplayer/rooms/{wg_id}/submit", json={"guess": secret}, headers=_csrf(alice))
    assert s1.status_code == 200
    assert s1.json()["players"][0]["score"] == 150

    # Reaction competition 1-round room
    rt_room = alice.post(
        "/api/multiplayer/rooms",
        json={"title": "Reflex Cup", "game_type": "reaction", "max_players": 4, "total_rounds": 1},
        headers=_csrf(alice),
    ).json()
    rt_id = rt_room["id"]
    assert bob.post("/api/multiplayer/rooms/join", json={"room_code": rt_room["room_code"]}, headers=_csrf(bob)).status_code == 200
    assert alice.post(f"/api/multiplayer/rooms/{rt_id}/start", headers=_csrf(alice)).status_code == 200

    # Bob taps immediately -> false start
    b_tap = bob.post(f"/api/multiplayer/rooms/{rt_id}/submit", json={"action": "tap"}, headers=_csrf(bob))
    assert b_tap.status_code == 200
    assert b_tap.json()["game_state"]["taps"][bob.get("/api/auth/me").json()["id"]]["false_start"] is True

    # Move go_at into past -> Alice taps cleanly and wins
    db = SessionLocal()
    rt_row = db.query(MultiplayerRoom).filter(MultiplayerRoom.id == rt_id).first()
    st = json.loads(rt_row.state_json)
    st["go_at"] = (datetime.now(timezone.utc) - timedelta(milliseconds=100)).isoformat()
    rt_row.state_json = json.dumps(st)
    db.commit()
    db.close()

    a_tap = alice.post(f"/api/multiplayer/rooms/{rt_id}/submit", json={"action": "tap"}, headers=_csrf(alice))
    assert a_tap.status_code == 200
    assert a_tap.json()["status"] == "completed"
    assert a_tap.json()["winner_id"] == alice_id
