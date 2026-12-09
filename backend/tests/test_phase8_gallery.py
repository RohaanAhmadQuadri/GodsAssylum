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
    """Set up an isolated SQLite DB and temporary upload directory for Phase 8 tests."""
    db_file = tmp_path / "test_ga_p8.db"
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
    pending = User(
        username="pending_user",
        display_name="Pending",
        email="pending@example.com",
        password_hash=hash_password("PendingPass@123"),
        role="member",
        status="pending",
    )
    db.add_all([admin, alice, bob, pending])
    db.commit()
    db.close()

    client = TestClient(main_mod.app)
    yield client, TestingSessionLocal, upload_dir

    main_mod.app.dependency_overrides.clear()
    engine.dispose()


def _login(client: TestClient, username: str, password: str) -> str:
    csrf_resp = client.get("/api/auth/csrf-token")
    assert csrf_resp.status_code == 200
    csrf = csrf_resp.json()["csrf_token"]
    resp = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 200, resp.text
    return client.cookies.get("ga_csrf") or csrf


def _make_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (32, 24)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(20, 110, 220))
    img.save(buf, format=fmt)
    return buf.getvalue()


def test_gallery_requires_authentication(test_env):
    client, _, _ = test_env
    assert client.get("/api/gallery/photos").status_code == 401
    assert client.get("/api/gallery/media/" + ("a" * 48) + ".png").status_code == 401
    resp = client.post("/api/gallery/photos", files={"file": ("x.png", _make_image_bytes(), "image/png")})
    assert resp.status_code in (401, 403)


def test_gallery_upload_list_serve_and_delete(test_env):
    client, _, upload_dir = test_env
    csrf = _login(client, "alice", "AlicePass@123")

    png_bytes = _make_image_bytes("PNG", (64, 48))
    up_resp = client.post(
        "/api/gallery/photos",
        files={"file": ("secret_vacation.png", png_bytes, "image/png")},
        data={"caption": "Night ops HQ"},
        headers={"X-CSRF-Token": csrf},
    )
    assert up_resp.status_code == 201, up_resp.text
    photo = up_resp.json()
    assert photo["caption"] == "Night ops HQ"
    assert photo["width"] == 64
    assert photo["height"] == 48
    assert photo["mime_type"] == "image/png"
    assert photo["uploader"]["username"] == "alice"
    assert photo["can_delete"] is True
    assert "secret_vacation" not in photo["image_url"]
    assert photo["image_url"].startswith("/api/gallery/media/")

    # List gallery
    list_resp = client.get("/api/gallery/photos")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Filter by username
    filtered_alice = client.get("/api/gallery/photos?username=alice")
    assert filtered_alice.json()["total"] == 1
    filtered_bob = client.get("/api/gallery/photos?username=bob")
    assert filtered_bob.json()["total"] == 0

    # Serve private image to authenticated user
    media_resp = client.get(photo["image_url"])
    assert media_resp.status_code == 200
    assert media_resp.headers["content-type"].startswith("image/png")
    assert media_resp.headers.get("x-content-type-options") == "nosniff"
    assert media_resp.headers.get("cache-control") == "private, max-age=3600"
    assert "frame-ancestors 'none'" in (media_resp.headers.get("content-security-policy") or "")

    # Update caption
    patch_resp = client.patch(
        f"/api/gallery/photos/{photo['id']}",
        json={"caption": "Updated HQ caption"},
        headers={"X-CSRF-Token": csrf},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["caption"] == "Updated HQ caption"

    # Delete own photo -> file removed & media 404
    filename = photo["image_url"].split("/")[-1]
    stored_path = upload_dir / "gallery" / filename
    assert stored_path.is_file()

    del_resp = client.delete(
        f"/api/gallery/photos/{photo['id']}",
        headers={"X-CSRF-Token": csrf},
    )
    assert del_resp.status_code == 200
    assert not stored_path.exists()
    assert client.get(photo["image_url"]).status_code == 404


def test_gallery_rejects_executables_and_invalid_files(test_env):
    client, _, _ = test_env
    csrf = _login(client, "alice", "AlicePass@123")

    # Executable / script masquerading as PNG
    bad_resp = client.post(
        "/api/gallery/photos",
        files={"file": ("payload.png", b"MZ\x90\x00<script>alert(1)</script>", "image/png")},
        data={"caption": "bad"},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_resp.status_code == 422

    # Empty file
    empty_resp = client.post(
        "/api/gallery/photos",
        files={"file": ("empty.png", b"", "image/png")},
        data={"caption": ""},
        headers={"X-CSRF-Token": csrf},
    )
    assert empty_resp.status_code == 422

    # Path traversal on media endpoint (400 by WAF middleware or 404 by router)
    assert client.get("/api/gallery/media/..%2F..%2Fmain.py").status_code in (400, 404)
    assert client.get("/api/gallery/media/not-a-valid-hex-name.png").status_code == 404


def test_gallery_ownership_and_admin_moderation(test_env):
    client, SessionLocal, _ = test_env
    alice_csrf = _login(client, "alice", "AlicePass@123")

    up_resp = client.post(
        "/api/gallery/photos",
        files={"file": ("alice.jpg", _make_image_bytes("JPEG"), "image/jpeg")},
        data={"caption": "Alice photo"},
        headers={"X-CSRF-Token": alice_csrf},
    )
    assert up_resp.status_code == 201
    photo_id = up_resp.json()["id"]

    # Bob cannot edit or delete Alice's photo, and cannot access admin moderation
    bob_csrf = _login(client, "bob", "BobPass@123")
    assert client.patch(
        f"/api/gallery/photos/{photo_id}",
        json={"caption": "Hacked"},
        headers={"X-CSRF-Token": bob_csrf},
    ).status_code == 403
    assert client.delete(
        f"/api/gallery/photos/{photo_id}",
        headers={"X-CSRF-Token": bob_csrf},
    ).status_code == 403
    assert client.get("/api/admin/gallery/photos").status_code == 403

    # Admin can list and moderate Alice's photo
    admin_csrf = _login(client, "admin", "AdminPass@123")
    admin_list = client.get("/api/admin/gallery/photos")
    assert admin_list.status_code == 200
    assert admin_list.json()["total"] == 1

    mod_del = client.delete(
        f"/api/admin/gallery/photos/{photo_id}",
        headers={"X-CSRF-Token": admin_csrf},
    )
    assert mod_del.status_code == 200

    # Verify security log recorded admin moderation
    from app.models.security_log import SecurityLog
    db = SessionLocal()
    try:
        logs = db.query(SecurityLog).filter(SecurityLog.event_type == "admin_action").all()
        assert any("removed gallery photo" in (l.description or "") for l in logs)
    finally:
        db.close()
