from __future__ import annotations

import io
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend root is importable
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


@pytest.fixture()
def test_env(tmp_path, monkeypatch):
    """Set up an isolated SQLite DB and temporary upload directory for each test session."""
    db_file = tmp_path / "test_ga.db"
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
    from app.security.password import hash_password
    from app.security.rate_limiter import limiter
    from app.models.user import User

    limiter._storage.reset()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main_mod.app.dependency_overrides[db_mod.get_db] = override_get_db

    # Seed admin + 3 members (alice, bob, charlie) + 1 pending user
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

    yield main_mod.app, TestingSessionLocal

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


def test_unauthenticated_chat_rejected(test_env):
    app, _ = test_env
    anon = TestClient(app)
    assert anon.get("/api/chat/group/messages").status_code == 401
    assert anon.get("/api/chat/dm/conversations").status_code == 401
    assert anon.get("/api/chat/members").status_code == 401

    with pytest.raises(Exception):
        with anon.websocket_connect("/api/ws/chat") as ws:
            ws.receive_json()


def test_group_chat_messaging_replies_pagination_and_deletion(test_env):
    app, _ = test_env
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")
    admin = _login_client(app, "admin", "AdminPass@123")

    # Post 3 messages
    m1 = alice.post(
        "/api/chat/group/messages",
        json={"content": "First transmission"},
        headers=_csrf_headers(alice),
    )
    assert m1.status_code == 201
    m1_id = m1.json()["id"]

    m2 = bob.post(
        "/api/chat/group/messages",
        json={"content": "Second reply", "reply_to_id": m1_id},
        headers=_csrf_headers(bob),
    )
    assert m2.status_code == 201
    assert m2.json()["reply_to"]["id"] == m1_id
    assert m2.json()["reply_to"]["content"] == "First transmission"

    m3 = alice.post(
        "/api/chat/group/messages",
        json={"content": "Third message 🚀"},
        headers=_csrf_headers(alice),
    )
    assert m3.status_code == 201

    # Pagination: fetch latest 2, then cursor older
    page1 = alice.get("/api/chat/group/messages?limit=2").json()
    assert len(page1["messages"]) == 2
    assert page1["has_more"] is True
    assert [m["content"] for m in page1["messages"]] == ["Second reply", "Third message 🚀"]

    page2 = alice.get(f"/api/chat/group/messages?limit=2&before_id={page1['next_cursor']}").json()
    assert len(page2["messages"]) == 1
    assert page2["has_more"] is False
    assert page2["messages"][0]["content"] == "First transmission"

    # Authorization: Bob cannot delete Alice's message
    m3_id = m3.json()["id"]
    forbid = bob.delete(f"/api/chat/group/messages/{m3_id}", headers=_csrf_headers(bob))
    assert forbid.status_code == 403

    # Alice can delete her own message
    del_own = alice.delete(f"/api/chat/group/messages/{m3_id}", headers=_csrf_headers(alice))
    assert del_own.status_code == 200
    assert del_own.json()["is_deleted"] is True
    assert del_own.json()["content"] == ""

    # Admin can delete Bob's message
    m2_id = m2.json()["id"]
    del_admin = admin.delete(f"/api/chat/group/messages/{m2_id}", headers=_csrf_headers(admin))
    assert del_admin.status_code == 200
    assert del_admin.json()["is_deleted"] is True


def test_group_image_upload_validation_and_serving(test_env):
    app, _ = test_env
    alice = _login_client(app, "alice", "AlicePass@123")
    anon = TestClient(app)

    # Reject executable/fake file
    bad = alice.post(
        "/api/chat/group/messages/upload",
        files={"file": ("malware.exe", b"MZ\x90\x00not_an_image_at_all", "application/octet-stream")},
        data={"content": "bad"},
        headers=_csrf_headers(alice),
    )
    assert bad.status_code == 422

    # Valid PNG upload
    png_bytes = _make_png_bytes()
    good = alice.post(
        "/api/chat/group/messages/upload",
        files={"file": ("photo.png", png_bytes, "image/png")},
        data={"content": "Check this out"},
        headers=_csrf_headers(alice),
    )
    assert good.status_code == 201
    image_url = good.json()["image_url"]
    assert image_url.startswith("/api/chat/media/group/")

    # Unauthenticated user cannot access chat media
    assert anon.get(image_url).status_code == 401

    # Authenticated member can access
    media_resp = alice.get(image_url)
    assert media_resp.status_code == 200
    assert media_resp.headers["content-type"] == "image/png"
    assert media_resp.headers["x-content-type-options"] == "nosniff"

    # Path traversal blocked (400 by WAF middleware or 404 by router)
    assert alice.get("/api/chat/media/group/../../.env").status_code in (400, 404)


def test_private_chat_isolation_challenges_and_media_auth(test_env):
    app, _ = test_env
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")
    charlie = _login_client(app, "charlie", "CharliePass@123")

    # Member directory returns no email or online/last_active_at fields
    members = alice.get("/api/chat/members").json()
    bob_entry = next(m for m in members if m["username"] == "bob")
    assert "email" not in bob_entry
    assert "last_active_at" not in bob_entry
    assert "online" not in bob_entry

    # Cannot start DM with pending user
    pending_try = alice.post(
        "/api/chat/dm/conversations",
        json={"target_username": "pendingguy"},
        headers=_csrf_headers(alice),
    )
    assert pending_try.status_code == 404

    # Alice starts DM with Bob (and Bob starting with Alice returns same ID)
    conv1 = alice.post(
        "/api/chat/dm/conversations",
        json={"target_id": bob_entry["id"]} if False else {"target_user_id": bob_entry["id"]},
        headers=_csrf_headers(alice),
    )
    assert conv1.status_code == 200
    conv_id = conv1.json()["id"]

    conv2 = bob.post(
        "/api/chat/dm/conversations",
        json={"target_username": "alice"},
        headers=_csrf_headers(bob),
    )
    assert conv2.status_code == 200
    assert conv2.json()["id"] == conv_id

    # Alice sends private image to Bob
    img_msg = alice.post(
        f"/api/chat/dm/conversations/{conv_id}/messages/upload",
        files={"file": ("secret.png", _make_png_bytes(), "image/png")},
        data={"content": "Private screenshot"},
        headers=_csrf_headers(alice),
    )
    assert img_msg.status_code == 201
    dm_image_url = img_msg.json()["image_url"]

    # Bob can view it, Charlie (outsider) gets 403 on messages, sending, and image!
    assert bob.get(dm_image_url).status_code == 200
    assert charlie.get(dm_image_url).status_code == 403
    assert charlie.get(f"/api/chat/dm/conversations/{conv_id}/messages").status_code == 403
    assert (
        charlie.post(
            f"/api/chat/dm/conversations/{conv_id}/messages",
            json={"content": "snooping"},
            headers=_csrf_headers(charlie),
        ).status_code
        == 403
    )

    # Game challenge workflow
    invite = alice.post(
        f"/api/chat/dm/conversations/{conv_id}/messages",
        json={"message_type": "game_invite", "game_type": "chess", "content": "1v1 Chess?"},
        headers=_csrf_headers(alice),
    )
    assert invite.status_code == 201
    invite_id = invite.json()["id"]
    assert invite.json()["challenge_status"] == "pending"

    # Alice cannot accept her own challenge
    self_accept = alice.post(
        f"/api/chat/dm/conversations/{conv_id}/messages/{invite_id}/challenge",
        json={"action": "accept"},
        headers=_csrf_headers(alice),
    )
    assert self_accept.status_code == 403

    # Bob accepts challenge
    bob_accept = bob.post(
        f"/api/chat/dm/conversations/{conv_id}/messages/{invite_id}/challenge",
        json={"action": "accept"},
        headers=_csrf_headers(bob),
    )
    assert bob_accept.status_code == 200
    assert bob_accept.json()["challenge_status"] == "accepted"

    # Cannot respond again once accepted
    re_reject = bob.post(
        f"/api/chat/dm/conversations/{conv_id}/messages/{invite_id}/challenge",
        json={"action": "reject"},
        headers=_csrf_headers(bob),
    )
    assert re_reject.status_code == 400


def test_websocket_realtime_and_room_authorization(test_env):
    app, _ = test_env
    alice = _login_client(app, "alice", "AlicePass@123")
    bob = _login_client(app, "bob", "BobPass@123")
    charlie = _login_client(app, "charlie", "CharliePass@123")

    # Get or create Alice <-> Bob DM
    conv_resp = alice.post(
        "/api/chat/dm/conversations",
        json={"target_username": "bob"},
        headers=_csrf_headers(alice),
    )
    conv_id = conv_resp.json()["id"]

    with alice.websocket_connect("/api/ws/chat") as ws_alice:
        hello_a = ws_alice.receive_json()
        assert hello_a["type"] == "connected"

        ws_alice.send_json({"action": "subscribe", "room": "group"})
        assert ws_alice.receive_json() == {"type": "subscribed", "room": "group"}

        with bob.websocket_connect("/api/ws/chat") as ws_bob:
            hello_b = ws_bob.receive_json()
            assert hello_b["type"] == "connected"

            ws_bob.send_json({"action": "subscribe", "room": "group"})
            assert ws_bob.receive_json() == {"type": "subscribed", "room": "group"}

            # Alice sends group message via WS -> both receive broadcast
            ws_alice.send_json({"action": "send_group_message", "content": "Live WS ping!"})
            ev_a = ws_alice.receive_json()
            ev_b = ws_bob.receive_json()
            assert ev_a["type"] == "group_message"
            assert ev_b["type"] == "group_message"
            assert ev_b["message"]["content"] == "Live WS ping!"

            # Alice sends private message via WS -> Bob receives dm_message
            ws_alice.send_json(
                {
                    "action": "send_dm_message",
                    "conversation_id": conv_id,
                    "content": "Secret WS hello",
                }
            )
            dm_a = ws_alice.receive_json()
            dm_b = ws_bob.receive_json()
            assert dm_a["type"] == "dm_message"
            assert dm_b["type"] == "dm_message"
            assert dm_b["message"]["content"] == "Secret WS hello"

    # Charlie cannot subscribe to Alice <-> Bob DM room
    with charlie.websocket_connect("/api/ws/chat") as ws_charlie:
        assert ws_charlie.receive_json()["type"] == "connected"
        ws_charlie.send_json({"action": "subscribe", "room": f"dm:{conv_id}"})
        err = ws_charlie.receive_json()
        assert err["type"] == "error"

    # Logging out terminates open WebSocket session cleanly
    with alice.websocket_connect("/api/ws/chat") as ws_alice_logout:
        assert ws_alice_logout.receive_json()["type"] == "connected"
        logout_resp = alice.post("/api/auth/logout", headers=_csrf_headers(alice))
        assert logout_resp.status_code == 200
        with pytest.raises(Exception):
            ws_alice_logout.receive_json()


def test_phases_1_to_4_full_invitation_approval_profile_and_chat_flow(test_env):
    app, _ = test_env
    admin = _login_client(app, "admin", "AdminPass@123")

    # Phase 2: Admin creates an invitation
    inv_resp = admin.post(
        "/api/admin/invitations",
        json={"expires_hours": 24},
        headers=_csrf_headers(admin),
    )
    assert inv_resp.status_code == 201
    inv_token = inv_resp.json()["token"]

    # New user registers using invitation token
    guest = TestClient(app)
    guest.get("/api/auth/csrf-token")
    reg_resp = guest.post(
        "/api/auth/register",
        json={
            "username": "newcomer",
            "display_name": "Newcomer",
            "email": "newcomer@example.com",
            "password": "Newcomer@2026!",
            "invitation_token": inv_token,
        },
    )
    assert reg_resp.status_code == 201
    newcomer_id = reg_resp.json()["id"]

    # Pending user cannot log in yet
    pending_login = guest.post(
        "/api/auth/login",
        json={"username": "newcomer", "password": "Newcomer@2026!"},
    )
    assert pending_login.status_code == 403

    # Admin approves newcomer
    approve_resp = admin.post(
        f"/api/admin/users/{newcomer_id}/approve",
        headers=_csrf_headers(admin),
    )
    assert approve_resp.status_code == 200

    # Phase 1 & 3: Newcomer logs in and updates profile
    newcomer = _login_client(app, "newcomer", "Newcomer@2026!")
    prof_resp = newcomer.put(
        "/api/users/me",
        json={"display_name": "Agent Newcomer", "bio": "Ready for duty."},
        headers=_csrf_headers(newcomer),
    )
    assert prof_resp.status_code == 200
    assert prof_resp.json()["display_name"] == "Agent Newcomer"

    # Phase 4: Newcomer posts to Group Chat and messages Admin in Private Chat
    grp = newcomer.post(
        "/api/chat/group/messages",
        json={"content": "Reporting in!"},
        headers=_csrf_headers(newcomer),
    )
    assert grp.status_code == 201
    assert grp.json()["sender"]["display_name"] == "Agent Newcomer"

    dm_conv = newcomer.post(
        "/api/chat/dm/conversations",
        json={"target_username": "admin"},
        headers=_csrf_headers(newcomer),
    )
    assert dm_conv.status_code == 200
    conv_id = dm_conv.json()["id"]

    dm_msg = newcomer.post(
        f"/api/chat/dm/conversations/{conv_id}/messages",
        json={"content": "Thanks for approving my access."},
        headers=_csrf_headers(newcomer),
    )
    assert dm_msg.status_code == 201
    assert dm_msg.json()["content"] == "Thanks for approving my access."
