from __future__ import annotations

import os
import shutil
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
    db_file = tmp_path / "test_code_battle.db"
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
    db.refresh(alice)
    db.refresh(bob)
    alice_id, bob_id = alice.id, bob.id
    db.close()

    try:
        yield main_mod.app, TestingSessionLocal, alice_id, bob_id
    finally:
        main_mod.app.dependency_overrides.clear()


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    csrf = r.cookies.get("ga_csrf", "")
    return {"X-CSRF-Token": csrf}


def _solve_code_for_slug(slug: str) -> str:
    solutions = {
        "two-sum": (
            "def twoSum(nums, target):\n"
            "    seen = {}\n"
            "    for i, x in enumerate(nums):\n"
            "        if target - x in seen:\n"
            "            return [seen[target - x], i]\n"
            "        seen[x] = i\n"
        ),
        "valid-parentheses": (
            "def isValid(s):\n"
            "    st = []\n"
            "    m = {')': '(', ']': '[', '}': '{'}\n"
            "    for ch in s:\n"
            "        if ch in m:\n"
            "            if not st or st.pop() != m[ch]:\n"
            "                return False\n"
            "        else:\n"
            "            st.append(ch)\n"
            "    return not st\n"
        ),
        "valid-palindrome": (
            "def isPalindrome(s):\n"
            "    c = ''.join(ch.lower() for ch in s if ch.isalnum())\n"
            "    return c == c[::-1]\n"
        ),
        "binary-search": (
            "def search(nums, target):\n"
            "    lo, hi = 0, len(nums) - 1\n"
            "    while lo <= hi:\n"
            "        mid = (lo + hi) // 2\n"
            "        if nums[mid] == target:\n"
            "            return mid\n"
            "        if nums[mid] < target:\n"
            "            lo = mid + 1\n"
            "        else:\n"
            "            hi = mid - 1\n"
            "    return -1\n"
        ),
        "climbing-stairs": (
            "def climbStairs(n):\n"
            "    a, b = 1, 1\n"
            "    for _ in range(n - 1):\n"
            "        a, b = b, a + b\n"
            "    return b\n"
        ),
    }
    return solutions[slug]


def test_code_battle_quick_match_run_submit_and_integrations(test_env):
    app, _, alice_id, bob_id = test_env
    alice_client = TestClient(app)
    bob_client = TestClient(app)

    alice_hdrs = _login(alice_client, "alice", "AlicePass@123")
    bob_hdrs = _login(bob_client, "bob", "BobPass@123")

    # Meta endpoint
    meta = alice_client.get("/api/code-battle/meta")
    assert meta.status_code == 200
    assert "Easy" in meta.json()["difficulties"]
    assert "Arrays" in meta.json()["topics"]

    # Quick Match: Alice joins queue for Easy + Arrays -> two-sum
    q1 = alice_client.post(
        "/api/code-battle/queue",
        json={"difficulty": "Easy", "topic": "Arrays", "language": "python"},
        headers=alice_hdrs,
    )
    assert q1.status_code == 200
    assert q1.json()["queued"] is True

    # Bob joins compatible queue -> immediate match
    q2 = bob_client.post(
        "/api/code-battle/queue",
        json={"difficulty": "Easy", "topic": "Any", "language": "javascript"},
        headers=bob_hdrs,
    )
    assert q2.status_code == 200
    assert q2.json()["queued"] is False
    match = q2.json()["match"]
    assert match["status"] == "active"
    assert match["problem"]["slug"] == "two-sum"
    match_id = match["id"]

    # Run Code (public cases) with wrong answer in JavaScript
    if shutil.which("node"):
        run_js = bob_client.post(
            f"/api/code-battle/matches/{match_id}/run",
            json={"language": "javascript", "code": "function twoSum(nums, target) { return [0, 0]; }"},
            headers=bob_hdrs,
        )
        assert run_js.status_code == 200
        assert run_js.json()["submission"]["verdict"] == "Wrong Answer"

    # Run Code with custom input in Python
    run_py = alice_client.post(
        f"/api/code-battle/matches/{match_id}/run",
        json={
            "language": "python",
            "code": _solve_code_for_slug("two-sum"),
            "custom_input": [[10, 20, 30], 50],
        },
        headers=alice_hdrs,
    )
    assert run_py.status_code == 200
    assert run_py.json()["submission"]["verdict"] == "Executed"
    assert run_py.json()["case_results"][0]["actual"] == [1, 2]

    # Invalid custom_input length returns 400
    bad_custom = alice_client.post(
        f"/api/code-battle/matches/{match_id}/run",
        json={
            "language": "python",
            "code": _solve_code_for_slug("two-sum"),
            "custom_input": [[10, 20]],
        },
        headers=alice_hdrs,
    )
    assert bad_custom.status_code == 400

    # Submit wrong answer first
    sub_wrong = bob_client.post(
        f"/api/code-battle/matches/{match_id}/submit",
        json={"language": "python", "code": "def twoSum(nums, target):\n    return [0, 0]\n"},
        headers=bob_hdrs,
    )
    assert sub_wrong.status_code == 200
    assert sub_wrong.json()["submission"]["verdict"] == "Wrong Answer"
    assert sub_wrong.json()["match"]["status"] == "active"

    # Submit Accepted solution by Alice -> Alice wins!
    sub_ok = alice_client.post(
        f"/api/code-battle/matches/{match_id}/submit",
        json={"language": "python", "code": _solve_code_for_slug("two-sum")},
        headers=alice_hdrs,
    )
    assert sub_ok.status_code == 200
    assert sub_ok.json()["submission"]["verdict"] == "Accepted"
    assert sub_ok.json()["match"]["status"] == "completed"
    assert sub_ok.json()["match"]["winner_id"] == alice_id

    # Leaderboard integration
    lb = alice_client.get("/api/leaderboard/gaming?period=all&game_type=code_battle")
    assert lb.status_code == 200
    rankings = lb.json()["rankings"]
    assert rankings[0]["user"]["username"] == "alice"
    assert rankings[0]["coding_rating"] == 1225
    assert rankings[0]["wins"] == 1

    # Game History integration
    hist = alice_client.get("/api/history/me?game_type=code_battle")
    assert hist.status_code == 200
    assert len(hist.json()["matches"]) == 1
    assert hist.json()["matches"][0]["game_type"] == "code_battle"
    assert hist.json()["matches"][0]["result"] == "win"

    # Group Chat announcement integration
    chat = alice_client.get("/api/chat/group/messages")
    assert chat.status_code == 200
    assert any("Code Battle Victory" in m["content"] for m in chat.json()["messages"])

    # LeetCode profile update (username only, no password)
    lc_up = alice_client.put(
        "/api/code-battle/profile/leetcode",
        json={"leetcode_username": "alice_lc", "preferred_language": "python"},
        headers=alice_hdrs,
    )
    assert lc_up.status_code == 200
    assert lc_up.json()["leetcode_username"] == "alice_lc"
    assert lc_up.json()["wins"] == 1


def test_code_battle_challenge_forfeit_and_timeout_draw(test_env):
    app, SessionLocal, alice_id, bob_id = test_env
    alice_client = TestClient(app)
    bob_client = TestClient(app)

    alice_hdrs = _login(alice_client, "alice", "AlicePass@123")
    bob_hdrs = _login(bob_client, "bob", "BobPass@123")

    # Friend challenge
    ch = alice_client.post(
        "/api/code-battle/challenge",
        json={"opponent_id": bob_id, "difficulty": "Easy", "topic": "Searching", "duration_seconds": 300},
        headers=alice_hdrs,
    )
    assert ch.status_code == 201
    match_id = ch.json()["id"]
    assert ch.json()["status"] == "pending"

    # Bob accepts
    acc = bob_client.post(f"/api/code-battle/matches/{match_id}/accept", headers=bob_hdrs)
    assert acc.status_code == 200
    assert acc.json()["status"] == "active"

    # Bob forfeits -> Alice wins
    forfeit = bob_client.post(f"/api/code-battle/matches/{match_id}/decline", headers=bob_hdrs)
    assert forfeit.status_code == 200
    assert forfeit.json()["status"] == "completed"
    assert forfeit.json()["winner_id"] == alice_id

    # Timeout draw test
    ch2 = alice_client.post(
        "/api/code-battle/challenge",
        json={"opponent_id": bob_id, "difficulty": "Easy", "topic": "Stacks", "duration_seconds": 300},
        headers=alice_hdrs,
    )
    m2_id = ch2.json()["id"]
    bob_client.post(f"/api/code-battle/matches/{m2_id}/accept", headers=bob_hdrs)

    from app.models.code_battle import CodeBattleMatch

    db = SessionLocal()
    m2 = db.query(CodeBattleMatch).filter(CodeBattleMatch.id == m2_id).first()
    m2.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db.commit()
    db.close()

    res = alice_client.get(f"/api/code-battle/matches/{m2_id}")
    assert res.status_code == 200
    assert res.json()["status"] == "completed"
    assert res.json()["is_draw"] is True


def test_code_battle_websocket_two_player_sync_and_race_safety(test_env):
    app, _, alice_id, bob_id = test_env
    alice_client = TestClient(app)
    bob_client = TestClient(app)

    alice_hdrs = _login(alice_client, "alice", "AlicePass@123")
    bob_hdrs = _login(bob_client, "bob", "BobPass@123")

    with alice_client.websocket_connect("/api/ws/chat") as ws_alice, bob_client.websocket_connect(
        "/api/ws/chat"
    ) as ws_bob:
        conn_a = ws_alice.receive_json()
        conn_b = ws_bob.receive_json()
        assert conn_a["type"] == "connected"
        assert conn_b["type"] == "connected"

        # Player A sends challenge to Player B
        ch = alice_client.post(
            "/api/code-battle/challenge",
            json={"opponent_id": bob_id, "difficulty": "Easy", "topic": "Arrays", "duration_seconds": 600},
            headers=alice_hdrs,
        )
        assert ch.status_code == 201
        match_id = ch.json()["id"]

        # Player B receives code_battle_challenge over WS
        ev_challenge = ws_bob.receive_json()
        assert ev_challenge["type"] == "code_battle_challenge"
        assert ev_challenge["match"]["id"] == match_id
        assert ev_challenge["match"]["status"] == "pending"

        # Player B accepts the challenge
        acc = bob_client.post(f"/api/code-battle/matches/{match_id}/accept", headers=bob_hdrs)
        assert acc.status_code == 200
        accepted_match = acc.json()
        assert accepted_match["status"] == "active"

        # Duplicate accept is rejected safely
        dup = bob_client.post(f"/api/code-battle/matches/{match_id}/accept", headers=bob_hdrs)
        assert dup.status_code in (400, 409)

        # BOTH Player A and Player B receive code_battle_started with identical battle details
        ev_a = ws_alice.receive_json()
        ev_b = ws_bob.receive_json()
        assert ev_a["type"] == "code_battle_started"
        assert ev_b["type"] == "code_battle_started"
        assert ev_a["match"]["id"] == match_id
        assert ev_b["match"]["id"] == match_id
        assert ev_a["match"]["status"] == "active"
        assert ev_b["match"]["status"] == "active"
        assert ev_a["match"]["problem"]["id"] == ev_b["match"]["problem"]["id"]
        assert ev_a["match"]["started_at"] == ev_b["match"]["started_at"]
        assert ev_a["match"]["expires_at"] == ev_b["match"]["expires_at"]

        # Both players can subscribe to cb:<match_id> battle room
        ws_alice.send_json({"action": "subscribe", "room": f"cb:{match_id}"})
        ws_bob.send_json({"action": "subscribe", "room": f"cb:{match_id}"})
        assert ws_alice.receive_json() == {"type": "subscribed", "room": f"cb:{match_id}"}
        assert ws_bob.receive_json() == {"type": "subscribed", "room": f"cb:{match_id}"}

        # Live typing relay: Alice types -> backend relays code_battle_typing to Bob
        assert ev_b["match"]["opponent_accepted"] is False
        relayed: list[tuple[str, dict]] = []
        from app.websocket.chat_manager import chat_ws_manager

        orig_broadcast = chat_ws_manager.broadcast_to_user

        async def _capture_broadcast(uid: str, payload: dict) -> None:
            relayed.append((uid, payload))
            return None

        chat_ws_manager.broadcast_to_user = _capture_broadcast  # type: ignore[assignment]
        try:
            ws_alice.send_json({
                "action": "cb_code_sync",
                "match_id": match_id,
                "language": "python",
                "code": "def twoSum(nums, target):\n    return [0, 1]",
            })
            ws_alice.send_json({"action": "ping"})
            assert ws_alice.receive_json() == {"type": "pong"}
        finally:
            chat_ws_manager.broadcast_to_user = orig_broadcast  # type: ignore[assignment]

        assert len(relayed) == 1
        target_uid, typing_ev = relayed[0]
        assert target_uid == bob_id
        assert typing_ev["type"] == "code_battle_typing"
        assert typing_ev["match_id"] == match_id
        assert typing_ev["user_id"] == alice_id
        assert typing_ev["language"] == "python"
        assert "return [0, 1]" in typing_ev["code"]

