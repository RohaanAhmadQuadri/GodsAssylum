from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DBSession

from app.database.database import get_db
from app.models.user import User
from app.security.session import get_current_user
from app.services import leaderboard_service

router = APIRouter(tags=["leaderboard_history"])


@router.get("/api/leaderboard/gaming")
async def gaming_leaderboard(
    period: str = Query("all", pattern="^(all|weekly|monthly)$"),
    game_type: str = Query("all", max_length=64),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return {
        "period": period,
        "game_type": game_type,
        "rankings": leaderboard_service.get_gaming_leaderboard(
            db, period=period, game_type=game_type
        ),
    }


@router.get("/api/leaderboard/activity")
async def activity_leaderboard(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return {
        "rankings": leaderboard_service.get_activity_leaderboard(db),
    }


@router.get("/api/history/me")
async def my_game_history(
    game_type: str = Query("all", max_length=64),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    return leaderboard_service.get_user_history_and_analytics(
        db, user=current_user, game_type=game_type, limit=limit
    )
