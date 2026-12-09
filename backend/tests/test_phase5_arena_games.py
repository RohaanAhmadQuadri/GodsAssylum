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
    db_file = tmp_path / "test_phase5.db"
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


def _start_match(alice: TestClient, bob: TestClient, game_type: str) -> tuple[str, str, str]:
    alice_id = alice.get("/api/auth/me").json()["id"]
    bob_id = bob.get("/api/auth/me").json()["id"]
    chal = alice.post(
        "/api/arena/challenges",
        json={"opponent_id": bob_id, "game_type": game_type},
        headers=_csrf(alice),
    )
    assert chal.status_code == 201, chal.text
    mid = chal.json()["id"]
    acc = bob.post(f"/api/arena/matches/{mid}/accept", headers=_csrf(bob))
    assert acc.status_code == 200
    return mid, alice_id, bob_id


def test_rock_paper_scissors_hidden_choices_and_best_of_3(test_env):
    app, _ = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    mid, alice_id, _ = _start_match(alice, bob, "rock_paper_scissors")

    # Invalid choice rejected
    assert alice.post(
        f"/api/arena/matches/{mid}/move",
        json={"move": {"choice": "laser"}},
        headers=_csrf(alice),
    ).status_code == 422

    # Alice picks rock -> Bob does NOT see "rock" before submitting
    r1a = alice.post(
        f"/api/arena/matches/{mid}/move",
        json={"move": {"choice": "rock"}},
        headers=_csrf(alice),
    )
    assert r1a.status_code == 200
    bob_view = next(m for m in bob.get("/api/arena/matches").json() if m["id"] == mid)
    assert bob_view["game_state"]["opponent_submitted"] is True
    assert bob_view["game_state"]["my_choice"] is None
    assert "rock" not in json.dumps(bob_view["game_state"]).lower()

    # Duplicate submit in same round rejected
    assert alice.post(
        f"/api/arena/matches/{mid}/move",
        json={"move": {"choice": "paper"}},
        headers=_csrf(alice),
    ).status_code == 400

    # Bob picks scissors -> Alice wins Round 1
    r1b = bob.post(
        f"/api/arena/matches/{mid}/move",
        json={"move": {"choice": "scissors"}},
        headers=_csrf(bob),
    )
    assert r1b.status_code == 200
    assert r1b.json()["score_x"] == 1
    assert r1b.json()["score_o"] == 0

    # Round 2: Alice paper vs Bob rock -> Alice wins 2-0!
    assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"choice": "paper"}}, headers=_csrf(alice)).status_code == 200
    r2b = bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"choice": "rock"}}, headers=_csrf(bob))
    assert r2b.status_code == 200
    assert r2b.json()["status"] == "completed"
    assert r2b.json()["winner_id"] == alice_id
    assert r2b.json()["score_x"] == 2


def test_connect_four_gravity_and_win_detection(test_env):
    app, _ = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    mid, alice_id, _ = _start_match(alice, bob, "connect_four")

    # Wrong turn rejected
    assert bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"column": 0}}, headers=_csrf(bob)).status_code == 400

    # Alice drops col 0 (3 times), Bob drops col 1 (3 times), Alice drops col 0 -> 4 in a row vertical!
    for _ in range(3):
        assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"column": 0}}, headers=_csrf(alice)).status_code == 200
        assert bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"column": 1}}, headers=_csrf(bob)).status_code == 200

    win = alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"column": 0}}, headers=_csrf(alice))
    assert win.status_code == 200
    data = win.json()
    assert data["status"] == "completed"
    assert data["winner_id"] == alice_id
    assert len(data["game_state"]["winning_cells"]) == 4


def test_chess_legal_moves_and_fools_mate(test_env):
    app, _ = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    mid, _, bob_id = _start_match(alice, bob, "chess")

    # Illegal move rejected
    assert alice.post(
        f"/api/arena/matches/{mid}/move",
        json={"move": {"from": "e2", "to": "e5"}},
        headers=_csrf(alice),
    ).status_code == 400

    # Fool's mate: 1. f3 e5 2. g4 Qh4#
    assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"from": "f2", "to": "f3"}}, headers=_csrf(alice)).status_code == 200
    assert bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"from": "e7", "to": "e5"}}, headers=_csrf(bob)).status_code == 200
    assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"from": "g2", "to": "g4"}}, headers=_csrf(alice)).status_code == 200
    mate = bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"from": "d8", "to": "h4"}}, headers=_csrf(bob))
    assert mate.status_code == 200
    data = mate.json()
    assert data["status"] == "completed"
    assert data["winner_id"] == bob_id
    assert data["game_state"]["in_check"] is True


def test_battleship_secret_hiding_and_sinking_fleet(test_env):
    app, _ = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    mid, alice_id, _ = _start_match(alice, bob, "battleship")

    # Reject overlapping fleet
    bad_fleet = [
        {"cells": [[0, 0], [0, 1], [0, 2], [0, 3]]},
        {"cells": [[0, 0], [1, 0], [2, 0]]},
        {"cells": [[4, 0], [4, 1]]},
        {"cells": [[5, 0], [5, 1]]},
    ]
    assert alice.post(
        f"/api/arena/matches/{mid}/move",
        json={"move": {"action": "place", "ships": bad_fleet}},
        headers=_csrf(alice),
    ).status_code == 422

    # Valid placement for Alice & Bob
    alice_fleet = [
        {"cells": [[0, 0], [0, 1], [0, 2], [0, 3]]},
        {"cells": [[1, 0], [1, 1], [1, 2]]},
        {"cells": [[2, 0], [2, 1]]},
        {"cells": [[3, 0], [3, 1]]},
    ]
    bob_fleet = [
        {"cells": [[4, 0], [4, 1], [4, 2], [4, 3]]},
        {"cells": [[5, 0], [5, 1], [5, 2]]},
        {"cells": [[6, 0], [6, 1]]},
        {"cells": [[7, 0], [7, 1]]},
    ]
    assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "place", "ships": alice_fleet}}, headers=_csrf(alice)).status_code == 200
    battle = bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "place", "ships": bob_fleet}}, headers=_csrf(bob))
    assert battle.status_code == 200
    assert battle.json()["game_state"]["phase"] == "battle"

    # Alice's view must NOT contain Bob's unhit ship coordinates
    alice_view = next(m for m in alice.get("/api/arena/matches").json() if m["id"] == mid)
    assert alice_view["game_state"]["opponent_sunk_ships"] == []

    # Alice sinks all 11 cells of Bob's fleet while Bob fires at empty row 7 col 7..0 (Wait: row 7 col 0-1 is Bob's, so Bob fires at row 7!)
    bob_targets = [c for ship in bob_fleet for c in ship["cells"]]
    miss_cols = [(7, c) for c in range(7, -1, -1)] + [(6, c) for c in range(7, 4, -1)]
    last_resp = None
    for idx, (r, c) in enumerate(bob_targets):
        last_resp = alice.post(
            f"/api/arena/matches/{mid}/move",
            json={"move": {"action": "fire", "row": r, "col": c}},
            headers=_csrf(alice),
        )
        assert last_resp.status_code == 200
        if idx < len(bob_targets) - 1:
            mr, mc = miss_cols[idx]
            assert bob.post(
                f"/api/arena/matches/{mid}/move",
                json={"move": {"action": "fire", "row": mr, "col": mc}},
                headers=_csrf(bob),
            ).status_code == 200

    assert last_resp.json()["status"] == "completed"
    assert last_resp.json()["winner_id"] == alice_id
    assert last_resp.json()["score_x"] == 11


def test_word_guessing_secret_hidden_and_solve(test_env):
    app, SessionLocal = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    mid, alice_id, _ = _start_match(alice, bob, "word_guessing")

    # Read secret from DB to test solving deterministically, verify API hides it while active
    from app.models.arena import ArenaMatch

    db = SessionLocal()
    m_row = db.query(ArenaMatch).filter(ArenaMatch.id == mid).first()
    secret = json.loads(m_row.state_json)["secret_word"]
    db.close()

    wrong_guess = "ZZZZZ" if secret != "ZZZZZ" else "AAAAA"
    g1 = bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"guess": wrong_guess}}, headers=_csrf(bob))
    assert g1.status_code == 200
    assert g1.json()["game_state"]["secret_word"] is None

    # Alice solves in 1 guess -> Bob already has 1 guess without solving -> Alice wins immediately!
    win = alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"guess": secret}}, headers=_csrf(alice))
    assert win.status_code == 200
    assert win.json()["status"] == "completed"
    assert win.json()["winner_id"] == alice_id
    assert win.json()["game_state"]["secret_word"] == secret


def test_reaction_time_false_start_and_server_timing(test_env):
    app, SessionLocal = test_env
    alice = _login(app, "alice", "AlicePass@123")
    bob = _login(app, "bob", "BobPass@123")
    mid, alice_id, _ = _start_match(alice, bob, "reaction_time")

    from app.models.arena import ArenaMatch

    # Round 1: Both ready -> Bob taps early (false start), Alice taps after go_at -> Alice wins R1
    assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "ready"}}, headers=_csrf(alice)).status_code == 200
    armed = bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "ready"}}, headers=_csrf(bob))
    assert armed.status_code == 200
    assert armed.json()["game_state"]["phase"] == "armed"

    # Bob false-starts immediately (go_at is >= 1.2s in future)
    b_early = bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "tap"}}, headers=_csrf(bob))
    assert b_early.status_code == 200
    assert b_early.json()["game_state"]["taps"]["O"]["false_start"] is True

    # Set go_at slightly in the past so Alice's tap is valid without sleeping
    db = SessionLocal()
    m_row = db.query(ArenaMatch).filter(ArenaMatch.id == mid).first()
    st = json.loads(m_row.state_json)
    st["go_at"] = (datetime.now(timezone.utc) - timedelta(milliseconds=150)).isoformat()
    m_row.state_json = json.dumps(st)
    db.commit()
    db.close()

    r1_done = alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "tap"}}, headers=_csrf(alice))
    assert r1_done.status_code == 200
    assert r1_done.json()["score_x"] == 1

    # Round 2: Both ready -> Bob false-starts again -> Alice wins 2-0!
    assert alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "ready"}}, headers=_csrf(alice)).status_code == 200
    assert bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "ready"}}, headers=_csrf(bob)).status_code == 200
    assert bob.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "tap"}}, headers=_csrf(bob)).status_code == 200

    db = SessionLocal()
    m_row = db.query(ArenaMatch).filter(ArenaMatch.id == mid).first()
    st = json.loads(m_row.state_json)
    st["go_at"] = (datetime.now(timezone.utc) - timedelta(milliseconds=120)).isoformat()
    m_row.state_json = json.dumps(st)
    db.commit()
    db.close()

    r2_done = alice.post(f"/api/arena/matches/{mid}/move", json={"move": {"action": "tap"}}, headers=_csrf(alice))
    assert r2_done.status_code == 200
    assert r2_done.json()["status"] == "completed"
    assert r2_done.json()["winner_id"] == alice_id
