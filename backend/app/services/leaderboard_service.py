from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session as DBSession, joinedload

from app.games import GAME_LABELS
from app.games.multiplayer_engine import MP_GAME_LABELS
from app.models.arena import ArenaMatch
from app.models.code_battle import CodeBattleMatch, CodeSubmission
from app.models.multiplayer import MultiplayerPlayer, MultiplayerRoom
from app.models.user import User
from app.services.arena_service import POINTS_DRAW, POINTS_WIN
from app.services.chat_service import serialize_sender
from app.services.code_battle_service import CODE_BATTLE_DRAW_POINTS, CODE_BATTLE_WIN_POINTS

ALL_GAME_LABELS: dict[str, str] = {
    **GAME_LABELS,
    **{k: v for k, v in MP_GAME_LABELS.items() if k != "word_guessing"},
    "code_battle": "Code Battle",
}


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _game_label(game_type: str, mode: str = "1v1") -> str:
    if mode == "multiplayer" and game_type in MP_GAME_LABELS:
        return MP_GAME_LABELS[game_type]
    return ALL_GAME_LABELS.get(game_type, game_type.replace("_", " ").title())


def _format_uptime(seconds: int) -> str:
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def get_gaming_leaderboard(
    db: DBSession,
    period: str = "all",
    game_type: str = "all",
) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc)
    cutoff: Optional[datetime] = None
    if period == "weekly":
        cutoff = now - timedelta(days=7)
    elif period == "monthly":
        cutoff = now - timedelta(days=30)

    active_users = db.query(User).filter(User.status == "active").all()
    user_map = {u.id: u for u in active_users}
    stats: dict[str, dict[str, int]] = {
        uid: {"games": 0, "wins": 0, "losses": 0, "draws": 0, "points": 0}
        for uid in user_map
    }

    # 1v1 Arena matches
    arena_q = db.query(ArenaMatch).filter(ArenaMatch.status == "completed")
    if cutoff is not None:
        arena_q = arena_q.filter(ArenaMatch.ended_at >= cutoff)
    if game_type != "all":
        arena_q = arena_q.filter(ArenaMatch.game_type == game_type)

    for m in arena_q.all():
        for pid in (m.player_x_id, m.player_o_id):
            if pid not in stats:
                continue
            stats[pid]["games"] += 1
            if m.is_draw:
                stats[pid]["draws"] += 1
                stats[pid]["points"] += POINTS_DRAW
            elif m.winner_id == pid:
                stats[pid]["wins"] += 1
                stats[pid]["points"] += POINTS_WIN
            else:
                stats[pid]["losses"] += 1

    # Multiplayer rooms
    mp_q = (
        db.query(MultiplayerRoom)
        .options(joinedload(MultiplayerRoom.players))
        .filter(MultiplayerRoom.status == "completed")
    )
    if cutoff is not None:
        mp_q = mp_q.filter(MultiplayerRoom.ended_at >= cutoff)
    if game_type != "all":
        mp_q = mp_q.filter(MultiplayerRoom.game_type == game_type)

    for r in mp_q.all():
        for p in r.players:
            if p.user_id not in stats:
                continue
            stats[p.user_id]["games"] += 1
            stats[p.user_id]["points"] += max(5, p.score // 10)
            if r.winner_id == p.user_id:
                stats[p.user_id]["wins"] += 1
            elif r.winner_id is not None:
                stats[p.user_id]["losses"] += 1
            else:
                stats[p.user_id]["draws"] += 1

    # Code Battle matches
    if game_type in ("all", "code_battle"):
        cb_q = db.query(CodeBattleMatch).filter(CodeBattleMatch.status == "completed")
        if cutoff is not None:
            cb_q = cb_q.filter(CodeBattleMatch.ended_at >= cutoff)
        for cb in cb_q.all():
            for pid in (cb.player_1_id, cb.player_2_id):
                if pid not in stats:
                    continue
                stats[pid]["games"] += 1
                if cb.is_draw:
                    stats[pid]["draws"] += 1
                    stats[pid]["points"] += CODE_BATTLE_DRAW_POINTS
                elif cb.winner_id == pid:
                    stats[pid]["wins"] += 1
                    stats[pid]["points"] += CODE_BATTLE_WIN_POINTS
                else:
                    stats[pid]["losses"] += 1

    rows = []
    for uid, s in stats.items():
        win_rate = round((s["wins"] / s["games"]) * 100, 1) if s["games"] > 0 else 0.0
        rows.append(
            {
                "user": serialize_sender(user_map[uid]).model_dump(mode="json"),
                "games_played": s["games"],
                "wins": s["wins"],
                "losses": s["losses"],
                "draws": s["draws"],
                "win_rate": win_rate,
                "points": s["points"],
                "coding_rating": user_map[uid].coding_rating,
            }
        )

    if game_type == "code_battle":
        rows.sort(
            key=lambda r: (-r["coding_rating"], -r["wins"], -r["win_rate"], -r["games_played"], r["user"]["username"])
        )
    else:
        rows.sort(
            key=lambda r: (-r["points"], -r["wins"], -r["win_rate"], -r["games_played"], r["user"]["username"])
        )
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return rows


def get_activity_leaderboard(db: DBSession) -> list[dict[str, Any]]:
    users = (
        db.query(User)
        .filter(User.status == "active")
        .order_by(User.platform_time_seconds.desc(), User.created_at.asc())
        .all()
    )
    return [
        {
            "rank": idx,
            "user": serialize_sender(u).model_dump(mode="json"),
            "platform_time_seconds": u.platform_time_seconds,
            "formatted_time": _format_uptime(u.platform_time_seconds),
        }
        for idx, u in enumerate(users, start=1)
    ]


def get_user_history_and_analytics(
    db: DBSession,
    user: User,
    game_type: str = "all",
    limit: int = 50,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []

    # 1v1 Arena matches
    arena_q = (
        db.query(ArenaMatch)
        .options(joinedload(ArenaMatch.player_x), joinedload(ArenaMatch.player_o))
        .filter(
            ArenaMatch.status == "completed",
            (ArenaMatch.player_x_id == user.id) | (ArenaMatch.player_o_id == user.id),
        )
    )
    if game_type != "all":
        arena_q = arena_q.filter(ArenaMatch.game_type == game_type)

    for m in arena_q.all():
        is_x = m.player_x_id == user.id
        opp = m.player_o if is_x else m.player_x
        started = _to_utc(m.started_at) or _to_utc(m.created_at)
        ended = _to_utc(m.ended_at) or started
        duration = max(0, int((ended - started).total_seconds())) if started and ended else 0

        sx = 1 if m.winner_id == m.player_x_id else 0
        so = 1 if m.winner_id == m.player_o_id else 0
        if m.state_json:
            raw = json.loads(m.state_json)
            sx = int(raw.get("score_x", sx))
            so = int(raw.get("score_o", so))

        if m.is_draw:
            result = "draw"
            pts = POINTS_DRAW
        elif m.winner_id == user.id:
            result = "win"
            pts = POINTS_WIN
        else:
            result = "loss"
            pts = 0

        my_score = sx if is_x else so
        opp_score = so if is_x else sx
        records.append(
            {
                "id": m.id,
                "mode": "1v1",
                "game_type": m.game_type,
                "game_label": _game_label(m.game_type, "1v1"),
                "opponent_or_room": f"{opp.display_name} (@{opp.username})" if opp else "Former Member",
                "played_at": ended,
                "duration_seconds": duration,
                "result": result,
                "score": f"{my_score} - {opp_score}",
                "points_earned": pts,
            }
        )

    # Multiplayer rooms
    mp_q = (
        db.query(MultiplayerRoom)
        .join(MultiplayerPlayer, MultiplayerPlayer.room_id == MultiplayerRoom.id)
        .options(joinedload(MultiplayerRoom.players))
        .filter(
            MultiplayerPlayer.user_id == user.id,
            MultiplayerRoom.status == "completed",
        )
    )
    if game_type != "all":
        mp_q = mp_q.filter(MultiplayerRoom.game_type == game_type)

    for r in mp_q.all():
        started = _to_utc(r.started_at) or _to_utc(r.created_at)
        ended = _to_utc(r.ended_at) or started
        duration = max(0, int((ended - started).total_seconds())) if started and ended else 0
        me_player = next((p for p in r.players if p.user_id == user.id), None)
        my_score = me_player.score if me_player else 0
        pts = max(5, my_score // 10)
        if r.winner_id == user.id:
            result = "win"
        elif r.winner_id is None:
            result = "draw"
        else:
            result = "loss"

        records.append(
            {
                "id": r.id,
                "mode": "multiplayer",
                "game_type": r.game_type,
                "game_label": _game_label(r.game_type, "multiplayer"),
                "opponent_or_room": f"{r.title} ({len(r.players)}p)",
                "played_at": ended,
                "duration_seconds": duration,
                "result": result,
                "score": f"{my_score} pts",
                "points_earned": pts,
            }
        )

    # Code Battle matches
    if game_type in ("all", "code_battle"):
        cb_q = (
            db.query(CodeBattleMatch)
            .options(
                joinedload(CodeBattleMatch.player_1),
                joinedload(CodeBattleMatch.player_2),
                joinedload(CodeBattleMatch.problem),
            )
            .filter(
                CodeBattleMatch.status == "completed",
                (CodeBattleMatch.player_1_id == user.id) | (CodeBattleMatch.player_2_id == user.id),
            )
        )
        for cb in cb_q.all():
            opp = cb.player_2 if cb.player_1_id == user.id else cb.player_1
            started = _to_utc(cb.started_at) or _to_utc(cb.created_at)
            ended = _to_utc(cb.ended_at) or started
            duration = max(0, int((ended - started).total_seconds())) if started and ended else 0
            if cb.is_draw:
                result = "draw"
                pts = CODE_BATTLE_DRAW_POINTS
            elif cb.winner_id == user.id:
                result = "win"
                pts = CODE_BATTLE_WIN_POINTS
            else:
                result = "loss"
                pts = 0

            last_sub = (
                db.query(CodeSubmission)
                .filter(CodeSubmission.match_id == cb.id, CodeSubmission.user_id == user.id, CodeSubmission.is_submit.is_(True))
                .order_by(CodeSubmission.created_at.desc())
                .first()
            )
            prob_title = cb.problem.title if cb.problem else "Code Problem"
            lang = last_sub.language if last_sub else "—"
            verdict = last_sub.verdict if last_sub else (cb.win_reason or "No submission")
            records.append(
                {
                    "id": cb.id,
                    "mode": "code_battle",
                    "game_type": "code_battle",
                    "game_label": "Code Battle",
                    "opponent_or_room": f"{opp.display_name} (@{opp.username}) · {prob_title} [{cb.difficulty}]" if opp else f"Former Member · {prob_title}",
                    "played_at": ended,
                    "duration_seconds": duration,
                    "result": result,
                    "score": f"{lang} · {verdict}",
                    "points_earned": pts,
                    "problem_title": prob_title,
                    "difficulty": cb.difficulty,
                    "language": lang,
                    "verdict": verdict,
                }
            )

    # Chronological for charts, reverse-chronological for table
    records.sort(key=lambda r: r["played_at"])

    total = len(records)
    wins = sum(1 for r in records if r["result"] == "win")
    losses = sum(1 for r in records if r["result"] == "loss")
    draws = sum(1 for r in records if r["result"] == "draw")
    win_rate = round((wins / total) * 100, 1) if total > 0 else 0.0
    total_pts = sum(r["points_earned"] for r in records)

    # Games played over time (by date)
    by_date: dict[str, dict[str, int]] = defaultdict(lambda: {"matches": 0, "wins": 0, "losses": 0})
    by_game: dict[str, dict[str, Any]] = {}
    perf_trend: list[dict[str, Any]] = []
    cum_pts = 0
    cum_wins = 0

    for idx, rec in enumerate(records, start=1):
        d_key = rec["played_at"].strftime("%Y-%m-%d")
        by_date[d_key]["matches"] += 1
        if rec["result"] == "win":
            by_date[d_key]["wins"] += 1
            cum_wins += 1
        elif rec["result"] == "loss":
            by_date[d_key]["losses"] += 1

        gk = f"{rec['mode']}:{rec['game_type']}"
        if gk not in by_game:
            by_game[gk] = {"game": rec["game_label"], "count": 0, "wins": 0}
        by_game[gk]["count"] += 1
        if rec["result"] == "win":
            by_game[gk]["wins"] += 1

        cum_pts += rec["points_earned"]
        perf_trend.append(
            {
                "match_num": idx,
                "label": f"#{idx} {rec['game_label']}",
                "points_earned": rec["points_earned"],
                "cumulative_points": cum_pts,
                "win_rate": round((cum_wins / idx) * 100, 1),
                "result": rec["result"],
            }
        )

    # Current overall rank
    lb = get_gaming_leaderboard(db, period="all", game_type="all")
    my_rank = next((row["rank"] for row in lb if row["user"]["id"] == user.id), None)

    recent_desc = list(reversed(records))[:limit]
    for r in recent_desc:
        r["played_at"] = r["played_at"].isoformat()

    return {
        "summary": {
            "total_matches": total,
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "win_rate": win_rate,
            "total_points": total_pts,
            "current_rank": my_rank,
            "total_players": len(lb),
        },
        "charts": {
            "games_over_time": [
                {"date": d, **vals} for d, vals in sorted(by_date.items())
            ],
            "win_loss_breakdown": [
                {"name": "Wins", "value": wins},
                {"name": "Losses", "value": losses},
                {"name": "Draws", "value": draws},
            ],
            "most_played_games": sorted(
                by_game.values(), key=lambda g: -g["count"]
            ),
            "performance_trend": perf_trend[-20:],
        },
        "matches": recent_desc,
    }
