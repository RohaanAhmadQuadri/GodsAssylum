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
def bh_env(tmp_path, monkeypatch):
    db_file = tmp_path / "test_bug_hunter_p1.db"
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
    db.add(alice)
    db.commit()
    db.close()

    client = TestClient(main_mod.app)
    yield client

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


def test_all_catalogue_challenges_have_failing_broken_and_passing_reference():
    from app.games.bug_hunter_data import BUG_HUNTER_CATALOGUE
    from app.services.code_executor import execute_submission

    for ch in BUG_HUNTER_CATALOGUE:
        for lang in ("python", "javascript"):
            broken_res = execute_submission(
                language=lang,
                code=ch["broken_code"][lang],
                function_name=ch["function_name"],
                param_types=ch["param_types"],
                return_type=ch["return_type"],
                test_cases=ch["test_cases"],
                time_limit_ms=600,
                hide_hidden_details=True,
            )
            assert broken_res.verdict != "Accepted", (
                f"{ch['slug']} ({lang}) broken_code unexpectedly passed!"
            )

            ref_res = execute_submission(
                language=lang,
                code=ch["reference_solution"][lang],
                function_name=ch["function_name"],
                param_types=ch["param_types"],
                return_type=ch["return_type"],
                test_cases=ch["test_cases"],
                time_limit_ms=2500,
                hide_hidden_details=True,
            )
            assert ref_res.verdict == "Accepted", (
                f"{ch['slug']} ({lang}) reference_solution failed: {ref_res.error_output}"
            )


def test_bug_hunter_solo_hunt_end_to_end(bh_env):
    client = bh_env
    csrf = _login(client, "alice", "AlicePass@123")

    meta = client.get("/api/bug-hunter/meta").json()
    modes = {m["id"]: m["available"] for m in meta["modes"]}
    assert modes["solo"] is True
    assert modes["duel"] is True
    assert modes["blitz"] is True
    assert modes["boss"] is True

    # Start Solo Hunt on Easy / Logical Errors (findMax)
    from app.database import database as db_mod
    from app.models.bug_hunter import BugHunterChallenge

    with db_mod.SessionLocal() as db:
        find_max_ch = (
            db.query(BugHunterChallenge)
            .filter(BugHunterChallenge.slug == "bh-logical-max-val")
            .first()
        )
        assert find_max_ch is not None
        find_max_id = find_max_ch.id

    start_resp = client.post(
        "/api/bug-hunter/solo",
        json={
            "difficulty": "Easy",
            "category": "Logical Errors",
            "language": "python",
            "challenge_id": find_max_id,
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert start_resp.status_code == 201, start_resp.text
    attempt = start_resp.json()
    attempt_id = attempt["id"]
    ch = attempt["challenge"]
    assert ch["function_name"] == "findMax"
    # Hidden test cases & reference solution must not be exposed
    assert len(ch["sample_test_cases"]) < ch["total_test_cases"]
    assert "reference_solution" not in ch
    assert "bug_explanation" not in ch

    # Run sample tests on broken code -> passes sample [3,9,2,5]
    run_resp = client.post(
        f"/api/bug-hunter/attempts/{attempt_id}/run",
        json={"language": "python", "code": ch["broken_code"]["python"]},
        headers={"X-CSRF-Token": csrf},
    )
    assert run_resp.status_code == 200
    assert run_resp.json()["verdict"] == "Accepted"

    # Submit broken code -> fails hidden negative test cases, awards 0 pts
    bad_sub = client.post(
        f"/api/bug-hunter/attempts/{attempt_id}/submit",
        json={"language": "python", "code": ch["broken_code"]["python"]},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_sub.status_code == 200
    assert bad_sub.json()["verdict"] == "Wrong Answer"
    assert bad_sub.json()["score_breakdown"]["total"] == 0

    # Request hint (-10 pts penalty)
    hint_resp = client.post(
        f"/api/bug-hunter/attempts/{attempt_id}/hint",
        headers={"X-CSRF-Token": csrf},
    )
    assert hint_resp.status_code == 200
    assert hint_resp.json()["hints_used"] == 1
    assert len(hint_resp.json()["challenge"]["unlocked_hints"]) == 1

    # Submit fixed code -> Accepted, reveals explanation & reference solution
    fixed_code = "def findMax(nums):\n    best = nums[0]\n    for x in nums:\n        if x > best:\n            best = x\n    return best\n"
    good_sub = client.post(
        f"/api/bug-hunter/attempts/{attempt_id}/submit",
        json={"language": "python", "code": fixed_code},
        headers={"X-CSRF-Token": csrf},
    )
    assert good_sub.status_code == 200
    data = good_sub.json()
    assert data["verdict"] == "Accepted"
    assert data["score_breakdown"]["base"] == 100
    assert data["score_breakdown"]["hidden_bonus"] == 50
    assert data["score_breakdown"]["first_attempt_bonus"] == 0
    assert data["score_breakdown"]["hint_penalty"] == -10
    assert data["attempt"]["status"] == "completed"
    assert data["attempt"]["is_solved"] is True
    assert "reference_solution" in data["attempt"]["challenge"]
    assert "bug_explanation" in data["attempt"]["challenge"]

    # Stats persisted
    stats_resp = client.get("/api/bug-hunter/stats/me").json()
    assert stats_resp["stats"]["solo_completed"] == 1
    assert stats_resp["stats"]["total_score"] == data["score_breakdown"]["total"]
    assert stats_resp["stats"]["accuracy"] == 50.0
