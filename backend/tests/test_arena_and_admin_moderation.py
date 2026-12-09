from __future__ import annotations

import io
import os
import sys

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture()
def test_env(tmp_path, monkeypatch):
    """Isolated SQLite DB and temporary upload directory for Arena & Admin tests."""
    db_file = tmp_path / "test_arena_admin.db"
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
    bob = User(
        username="bob",
        display_name="Bob",
        email="bob@example.com",
        password_hash=hash_password("BobPass@123"),
        role="member",
        status="active",
    )
    charlie = User(
        username="charlie",
        display_name="Charlie",
        email="charlie@example.com",
        password_hash=hash_password("CharliePass@123"),
        role="member",
        status="active",
    )
    pending_user = User(
        username="pendingguy",
        display_name="Pending Guy",
        email="pending@example.com",
        password_hash=hash_password("PendingPass@123"),
        role="member",
        status="pending",
    )
    db.add_all([admin, alice, bob, charlie, pending_user])
    db.commit()
    db.close()

    yield main_mod.app, TestingSessionLocal, upload_dir

    main_mod.app.dependency_overrides.clear()
    engine.dispose()


def _login_client(app, username: str, password: str) -> TestClient:
    client = TestClient(app)
    csrf_resp = client.get("/api/auth/csrf-token")
    assert csrf_resp.status_code == 200
    resp = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return client


def _csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("ga_csrf")
    return {"X-CSRF-Token": token} if token else {}


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(59, 130, 246))
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_arena_tic_tac_toe_win_draw_forfeit_and_rematch(test_env):
    app, _, _ = test_env
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")
    charlie = _login_client(app, "charlie", "CharliePass@123")

    alice_me = alice.get("/api/auth/me").json()
    bob_me = bob.get("/api/auth/me").json()

    # Cannot challenge self
    self_chal = alice.post(
        "/api/arena/challenges",
        json={"opponent_id": alice_me["id"], "game_type": "tic_tac_toe"},
        headers=_csrf_headers(alice),
    )
    assert self_chal.status_code == 400

    # Alice challenges Bob
    chal = alice.post(
        "/api/arena/challenges",
        json={"opponent_id": bob_me["id"], "game_type": "tic_tac_toe"},
        headers=_csrf_headers(alice),
    )
    assert chal.status_code == 201
    match_id = chal.json()["id"]
    assert chal.json()["status"] == "pending"

    # Alice cannot accept her own challenge
    assert (
        alice.post(f"/api/arena/matches/{match_id}/accept", headers=_csrf_headers(alice)).status_code
        == 403
    )

    # Bob accepts
    accepted = bob.post(f"/api/arena/matches/{match_id}/accept", headers=_csrf_headers(bob))
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "active"

    # Outsider cannot make moves
    assert (
        charlie.post(
            f"/api/arena/matches/{match_id}/move",
            json={"position": 0},
            headers=_csrf_headers(charlie),
        ).status_code
        == 403
    )

    # Bob cannot move on X's turn
    assert (
        bob.post(
            f"/api/arena/matches/{match_id}/move",
            json={"position": 0},
            headers=_csrf_headers(bob),
        ).status_code
        == 400
    )

    # Play out a win for Alice (X: 0, 1, 2; O: 3, 4)
    assert alice.post(f"/api/arena/matches/{match_id}/move", json={"position": 0}, headers=_csrf_headers(alice)).status_code == 200
    assert bob.post(f"/api/arena/matches/{match_id}/move", json={"position": 3}, headers=_csrf_headers(bob)).status_code == 200
    # Occupied square rejected
    assert alice.post(f"/api/arena/matches/{match_id}/move", json={"position": 3}, headers=_csrf_headers(alice)).status_code == 400

    assert alice.post(f"/api/arena/matches/{match_id}/move", json={"position": 1}, headers=_csrf_headers(alice)).status_code == 200
    assert bob.post(f"/api/arena/matches/{match_id}/move", json={"position": 4}, headers=_csrf_headers(bob)).status_code == 200
    win_resp = alice.post(f"/api/arena/matches/{match_id}/move", json={"position": 2}, headers=_csrf_headers(alice))
    assert win_resp.status_code == 200
    win_data = win_resp.json()
    assert win_data["status"] == "completed"
    assert win_data["winner_id"] == alice_me["id"]
    assert win_data["winning_line"] == [0, 1, 2]
    assert win_data["is_draw"] is False

    # Stats updated
    alice_after = alice.get("/api/auth/me").json()
    bob_after = bob.get("/api/auth/me").json()
    assert alice_after["games_played"] == 1
    assert alice_after["games_won"] == 1
    assert alice_after["total_points"] == 25
    assert bob_after["games_played"] == 1
    assert bob_after["games_lost"] == 1
    assert bob_after["total_points"] == 0

    # History endpoint returns completed match
    hist = alice.get("/api/arena/history/alice").json()
    assert len(hist) == 1
    assert hist[0]["id"] == match_id

    # Rematch swaps X and O
    rematch = bob.post(f"/api/arena/matches/{match_id}/rematch", headers=_csrf_headers(bob))
    assert rematch.status_code == 201
    rematch_data = rematch.json()
    rematch_id = rematch_data["id"]
    assert rematch_data["player_x_id"] == bob_me["id"]
    assert rematch_data["player_o_id"] == alice_me["id"]

    # Alice accepts rematch and plays to a draw:
    # X(bob):0, O(alice):4, X:8, O:2, X:6, O:3, X:5, O:7, X:1
    assert alice.post(f"/api/arena/matches/{rematch_id}/accept", headers=_csrf_headers(alice)).status_code == 200
    draw_seq = [
        (bob, 0),
        (alice, 4),
        (bob, 8),
        (alice, 2),
        (bob, 6),
        (alice, 3),
        (bob, 5),
        (alice, 7),
        (bob, 1),
    ]
    last_resp = None
    for client, pos in draw_seq:
        last_resp = client.post(
            f"/api/arena/matches/{rematch_id}/move",
            json={"position": pos},
            headers=_csrf_headers(client),
        )
        assert last_resp.status_code == 200
    assert last_resp.json()["status"] == "completed"
    assert last_resp.json()["is_draw"] is True
    assert last_resp.json()["winner_id"] is None

    # Forfeit test
    chal3 = alice.post(
        "/api/arena/challenges",
        json={"opponent_id": bob_me["id"], "game_type": "tic_tac_toe"},
        headers=_csrf_headers(alice),
    )
    m3_id = chal3.json()["id"]
    assert bob.post(f"/api/arena/matches/{m3_id}/accept", headers=_csrf_headers(bob)).status_code == 200
    forfeit_resp = alice.post(f"/api/arena/matches/{m3_id}/forfeit", headers=_csrf_headers(alice))
    assert forfeit_resp.status_code == 200
    assert forfeit_resp.json()["status"] == "completed"
    assert forfeit_resp.json()["winner_id"] == bob_me["id"]


def test_admin_suspend_block_and_unblock_enforcement(test_env):
    app, _, _ = test_env
    admin = _login_client(app, "admin", "AdminPass@123")
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")

    users = admin.get("/api/admin/users").json()
    alice_row = next(u for u in users if u["username"] == "alice")
    bob_row = next(u for u in users if u["username"] == "bob")
    admin_row = next(u for u in users if u["username"] == "admin")
    pending_row = next(u for u in users if u["username"] == "pendingguy")

    # Non-admin cannot suspend/block/delete
    assert bob.post(f"/api/admin/users/{alice_row['id']}/suspend", headers=_csrf_headers(bob)).status_code == 403
    assert bob.post(f"/api/admin/users/{alice_row['id']}/block", headers=_csrf_headers(bob)).status_code == 403
    assert bob.delete(f"/api/admin/users/{alice_row['id']}", headers=_csrf_headers(bob)).status_code == 403

    # Admin cannot suspend, block, or delete self
    assert admin.post(f"/api/admin/users/{admin_row['id']}/suspend", headers=_csrf_headers(admin)).status_code == 400
    assert admin.post(f"/api/admin/users/{admin_row['id']}/block", headers=_csrf_headers(admin)).status_code == 400
    assert admin.delete(f"/api/admin/users/{admin_row['id']}", headers=_csrf_headers(admin)).status_code == 400

    # Cannot unsuspend or unblock a pending user
    assert admin.post(f"/api/admin/users/{pending_row['id']}/unsuspend", headers=_csrf_headers(admin)).status_code == 400
    assert admin.post(f"/api/admin/users/{pending_row['id']}/unblock", headers=_csrf_headers(admin)).status_code == 400

    # Suspend Alice while she has an active WebSocket
    with alice.websocket_connect("/api/ws/chat") as ws_alice:
        assert ws_alice.receive_json()["type"] == "connected"
        susp = admin.post(f"/api/admin/users/{alice_row['id']}/suspend", headers=_csrf_headers(admin))
        assert susp.status_code == 200
        assert susp.json()["status"] == "suspended"
        with pytest.raises(Exception):
            ws_alice.receive_json()

    # Alice's existing session is revoked and login is blocked with 403
    assert alice.get("/api/auth/me").status_code == 401
    guest = TestClient(app)
    guest.get("/api/auth/csrf-token")
    susp_login = guest.post("/api/auth/login", json={"username": "alice", "password": "AlicePass@123"})
    assert susp_login.status_code == 403
    assert "suspended" in susp_login.json()["detail"].lower()

    # Unsuspend restores access
    from app.security.rate_limiter import limiter

    limiter._storage.reset()
    unsusp = admin.post(f"/api/admin/users/{alice_row['id']}/unsuspend", headers=_csrf_headers(admin))
    assert unsusp.status_code == 200
    assert unsusp.json()["status"] == "active"
    alice_again = _login_client(app, "alice", "AlicePass@123")
    assert alice_again.get("/api/auth/me").status_code == 200

    # Block Bob
    blk = admin.post(f"/api/admin/users/{bob_row['id']}/block", headers=_csrf_headers(admin))
    assert blk.status_code == 200
    assert blk.json()["status"] == "blocked"
    assert bob.get("/api/auth/me").status_code == 401

    guest2 = TestClient(app)
    guest2.get("/api/auth/csrf-token")
    blk_login = guest2.post("/api/auth/login", json={"username": "bob", "password": "BobPass@123"})
    assert blk_login.status_code == 403
    assert "blocked" in blk_login.json()["detail"].lower()

    # Stats reflect suspended/blocked counts
    stats = admin.get("/api/admin/stats").json()
    assert stats["users"]["blocked"] == 1
    assert stats["users"]["suspended"] == 0

    # Unblock Bob restores access
    unblk = admin.post(f"/api/admin/users/{bob_row['id']}/unblock", headers=_csrf_headers(admin))
    assert unblk.status_code == 200
    assert unblk.json()["status"] == "active"
    bob_again = _login_client(app, "bob", "BobPass@123")
    assert bob_again.get("/api/auth/me").status_code == 200


def test_admin_delete_user_profile_cleans_all_data(test_env):
    app, _, upload_dir = test_env
    admin = _login_client(app, "admin", "AdminPass@123")
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")

    alice_id = alice.get("/api/auth/me").json()["id"]
    bob_id = bob.get("/api/auth/me").json()["id"]

    # Alice uploads an avatar, posts a group message (with Bob replying), starts a DM & Arena match
    av_resp = alice.post(
        "/api/users/me/avatar",
        files={"file": ("avatar.png", _make_png_bytes(), "image/png")},
        headers=_csrf_headers(alice),
    )
    assert av_resp.status_code == 200
    avatar_filename = av_resp.json()["avatar_filename"]
    avatar_path = upload_dir / "avatars" / avatar_filename
    assert avatar_path.is_file()

    grp_msg = alice.post(
        "/api/chat/group/messages",
        json={"content": "Alice message before deletion"},
        headers=_csrf_headers(alice),
    )
    assert grp_msg.status_code == 201
    grp_msg_id = grp_msg.json()["id"]

    bob_reply = bob.post(
        "/api/chat/group/messages",
        json={"content": "Replying to Alice", "reply_to_id": grp_msg_id},
        headers=_csrf_headers(bob),
    )
    assert bob_reply.status_code == 201

    dm_conv = alice.post(
        "/api/chat/dm/conversations",
        json={"target_user_id": bob_id},
        headers=_csrf_headers(alice),
    )
    assert dm_conv.status_code == 200
    conv_id = dm_conv.json()["id"]

    dm_img = alice.post(
        f"/api/chat/dm/conversations/{conv_id}/messages/upload",
        files={"file": ("dm.png", _make_png_bytes(), "image/png")},
        data={"content": "DM pic"},
        headers=_csrf_headers(alice),
    )
    assert dm_img.status_code == 201

    arena_chal = alice.post(
        "/api/arena/challenges",
        json={"opponent_id": bob_id, "game_type": "tic_tac_toe"},
        headers=_csrf_headers(alice),
    )
    assert arena_chal.status_code == 201

    # Admin permanently deletes Alice's profile
    del_resp = admin.delete(f"/api/admin/users/{alice_id}", headers=_csrf_headers(admin))
    assert del_resp.status_code == 200
    assert "alice" in del_resp.json()["message"].lower()

    # Avatar file removed, session invalid, user lookup 404, Bob's reply & match list clean
    assert not avatar_path.exists()
    assert alice.get("/api/auth/me").status_code == 401
    assert bob.get("/api/users/alice").status_code == 404
    assert bob.get("/api/arena/matches").json() == []
    assert bob.get("/api/chat/dm/conversations").json() == []

    # Group chat still loads cleanly with Bob's reply intact (reply_to cleared)
    grp_page = bob.get("/api/chat/group/messages").json()
    assert len(grp_page["messages"]) == 1
    assert grp_page["messages"][0]["content"] == "Replying to Alice"
    assert grp_page["messages"][0]["reply_to"] is None

    # Security log recorded the deletion
    logs = admin.get("/api/admin/security-logs").json()["logs"]
    assert any("permanently deleted user profile alice" in l["description"].lower() for l in logs)


def test_dm_challenge_accept_starts_active_arena_match(test_env):
    app, _, _ = test_env
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")

    alice_id = alice.get("/api/auth/me").json()["id"]
    bob_id = bob.get("/api/auth/me").json()["id"]

    conv = alice.post(
        "/api/chat/dm/conversations",
        json={"target_user_id": bob_id},
        headers=_csrf_headers(alice),
    )
    assert conv.status_code == 200
    conv_id = conv.json()["id"]

    invite = alice.post(
        f"/api/chat/dm/conversations/{conv_id}/messages",
        json={"message_type": "game_invite", "game_type": "tic_tac_toe", "content": "Let's play!"},
        headers=_csrf_headers(alice),
    )
    assert invite.status_code == 201
    invite_id = invite.json()["id"]

    # Bob accepts in Private Chat -> active ArenaMatch is created automatically
    accept = bob.post(
        f"/api/chat/dm/conversations/{conv_id}/messages/{invite_id}/challenge",
        json={"action": "accept"},
        headers=_csrf_headers(bob),
    )
    assert accept.status_code == 200
    assert accept.json()["challenge_status"] == "accepted"

    alice_matches = alice.get("/api/arena/matches").json()
    assert len(alice_matches) == 1
    match = alice_matches[0]
    assert match["status"] == "active"
    assert match["player_x_id"] == alice_id
    assert match["player_o_id"] == bob_id

    # Alice can immediately make the first move
    move = alice.post(
        f"/api/arena/matches/{match['id']}/move",
        json={"position": 4},
        headers=_csrf_headers(alice),
    )
    assert move.status_code == 200
    assert move.json()["board"][4] == "X"
