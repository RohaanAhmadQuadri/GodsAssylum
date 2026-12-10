"""
GOD'S ASSYLUM — FastAPI Application Entry Point
=================================================
Run with:  uvicorn main:app --host 127.0.0.1 --port 8000 --reload
"""
from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.database.database import Base, engine
from app.middleware.security import SecurityHeadersMiddleware
from app.security.rate_limiter import limiter

# Import models so metadata is populated for create_all / Alembic
import app.models  # noqa: F401

# ---------------------------------------------------------------------------
# Create tables (dev convenience — use Alembic migrations in production)
# ---------------------------------------------------------------------------
Base.metadata.create_all(bind=engine)


def _ensure_arena_state_column() -> None:
    """Ensure incremental columns exist on pre-existing SQLite databases."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "arena_matches" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("arena_matches")}
        if "state_json" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE arena_matches ADD COLUMN state_json TEXT"))
    if "users" in inspector.get_table_names():
        u_cols = {c["name"] for c in inspector.get_columns("users")}
        with engine.begin() as conn:
            if "leetcode_username" not in u_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN leetcode_username VARCHAR(64)"))
            if "coding_rating" not in u_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN coding_rating INTEGER NOT NULL DEFAULT 1200"))
            if "preferred_language" not in u_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN preferred_language VARCHAR(24)"))
    if "bug_hunter_user_stats" in inspector.get_table_names():
        bh_cols = {c["name"] for c in inspector.get_columns("bug_hunter_user_stats")}
        bh_migrations = [
            ("duel_matches", "INTEGER NOT NULL DEFAULT 0"),
            ("duel_wins", "INTEGER NOT NULL DEFAULT 0"),
            ("duel_losses", "INTEGER NOT NULL DEFAULT 0"),
            ("duel_draws", "INTEGER NOT NULL DEFAULT 0"),
            ("blitz_best_score", "INTEGER NOT NULL DEFAULT 0"),
            ("boss_completions", "INTEGER NOT NULL DEFAULT 0"),
            ("boss_achievements_json", "TEXT NOT NULL DEFAULT '[]'"),
            ("daily_streak", "INTEGER NOT NULL DEFAULT 0"),
            ("last_daily_date", "VARCHAR(16)"),
        ]
        with engine.begin() as conn:
            for col_name, col_def in bh_migrations:
                if col_name not in bh_cols:
                    conn.execute(text(f"ALTER TABLE bug_hunter_user_stats ADD COLUMN {col_name} {col_def}"))


_ensure_arena_state_column()

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title="God's Assylum API",
    version="1.0.0",
    docs_url="/api/docs" if not settings.is_production else None,
    redoc_url="/api/redoc" if not settings.is_production else None,
    openapi_url="/api/openapi.json" if not settings.is_production else None,
)

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token", "Authorization"],
)

# ---------------------------------------------------------------------------
# Security headers middleware
# ---------------------------------------------------------------------------
app.add_middleware(SecurityHeadersMiddleware)

# ---------------------------------------------------------------------------
# Static files — serve avatars behind /api/uploads/avatars/{filename}
# ---------------------------------------------------------------------------
avatar_dir = settings.avatar_upload_dir
os.makedirs(avatar_dir, exist_ok=True)
app.mount("/api/uploads/avatars", StaticFiles(directory=avatar_dir), name="avatars")

# Private chat media directory (NEVER mounted as public StaticFiles; served via authorized API)
os.makedirs(settings.chat_upload_dir, exist_ok=True)
# Private gallery media directory (NEVER mounted as public StaticFiles; served via authorized API)
os.makedirs(settings.gallery_upload_dir, exist_ok=True)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
from app.routers import auth, admin, invitations, users, chat, ws, arena, multiplayer, leaderboard, gallery, code_battle, code_golf, bug_hunter  # noqa: E402

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(invitations.router)
app.include_router(users.router)
app.include_router(chat.router)
app.include_router(ws.router)
app.include_router(arena.router)
app.include_router(multiplayer.router)
app.include_router(leaderboard.router)
app.include_router(gallery.router)
app.include_router(code_battle.router)
app.include_router(code_golf.router)
app.include_router(bug_hunter.router)


# ---------------------------------------------------------------------------
# Admin setup endpoint (first-run only)
# ---------------------------------------------------------------------------
from app.routers.setup import router as setup_router  # noqa: E402

app.include_router(setup_router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": "God's Assylum"}


# ---------------------------------------------------------------------------
# Production React SPA serving (when frontend/build exists)
# ---------------------------------------------------------------------------
from fastapi import HTTPException  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402

_FRONTEND_BUILD_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend", "build")
)
_FRONTEND_INDEX = os.path.join(_FRONTEND_BUILD_DIR, "index.html")
_FRONTEND_STATIC = os.path.join(_FRONTEND_BUILD_DIR, "static")

if os.path.isdir(_FRONTEND_STATIC):
    app.mount("/static", StaticFiles(directory=_FRONTEND_STATIC), name="frontend-static")

if os.path.isfile(_FRONTEND_INDEX):
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_react_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="Not found")
        if full_path:
            candidate = os.path.abspath(os.path.join(_FRONTEND_BUILD_DIR, full_path))
            if (
                candidate.startswith(_FRONTEND_BUILD_DIR + os.sep)
                and os.path.isfile(candidate)
            ):
                return FileResponse(candidate)
        return FileResponse(_FRONTEND_INDEX)
