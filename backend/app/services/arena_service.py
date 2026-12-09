from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session as DBSession, joinedload

from app.games import GAME_ENGINES, GAME_LABELS
from app.models.arena import ArenaMatch
from app.models.user import User
from app.schemas.arena import ArenaMatchOut
from app.services.chat_service import serialize_sender

WIN_LINES: tuple[tuple[int, int, int], ...] = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)

POINTS_WIN = 25
POINTS_DRAW = 5


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _init_state_json(game_type: str) -> Optional[str]:
    engine = GAME_ENGINES.get(game_type)
    if engine is None:
        return None
    return json.dumps(engine.initial_state())


def serialize_match(match: ArenaMatch, viewer_id: Optional[str] = None) -> ArenaMatchOut:
    board = ["" if ch == "." else ch for ch in match.board_state]
    win_line = (
        [int(i) for i in match.winning_line.split(",")]
        if match.winning_line
        else None
    )

    viewer_role: Optional[str] = None
    if viewer_id == match.player_x_id:
        viewer_role = "X"
    elif viewer_id == match.player_o_id:
        viewer_role = "O"

    game_state: dict[str, Any] = {}
    score_x = 1 if match.winner_id == match.player_x_id else 0
    score_o = 1 if match.winner_id == match.player_o_id else 0

    engine = GAME_ENGINES.get(match.game_type)
    if engine is not None and match.state_json:
        raw_state = json.loads(match.state_json)
        game_state = engine.public_state(raw_state, viewer_role)
        score_x = int(raw_state.get("score_x", score_x))
        score_o = int(raw_state.get("score_o", score_o))

    started = _to_utc(match.started_at)
    ended = _to_utc(match.ended_at)
    duration_seconds: Optional[int] = None
    if started and ended:
        duration_seconds = max(0, int((ended - started).total_seconds()))

    return ArenaMatchOut(
        id=match.id,
        game_type=match.game_type,
        challenger_id=match.challenger_id,
        opponent_id=match.opponent_id,
        player_x_id=match.player_x_id,
        player_o_id=match.player_o_id,
        challenger=serialize_sender(match.challenger),
        opponent=serialize_sender(match.opponent),
        player_x=serialize_sender(match.player_x),
        player_o=serialize_sender(match.player_o),
        board=board,
        current_turn=match.current_turn,
        status=match.status,
        winner_id=match.winner_id,
        is_draw=match.is_draw,
        winning_line=win_line,
        moves_count=match.moves_count,
        game_state=game_state,
        score_x=score_x,
        score_o=score_o,
        duration_seconds=duration_seconds,
        created_at=_to_utc(match.created_at),
        started_at=started,
        ended_at=ended,
    )


def load_match_orm(db: DBSession, match_id: str) -> ArenaMatch:
    match = (
        db.query(ArenaMatch)
        .options(
            joinedload(ArenaMatch.challenger),
            joinedload(ArenaMatch.opponent),
            joinedload(ArenaMatch.player_x),
            joinedload(ArenaMatch.player_o),
        )
        .filter(ArenaMatch.id == match_id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    return match


def create_challenge(
    db: DBSession,
    challenger: User,
    opponent_id: str,
    game_type: str = "tic_tac_toe",
) -> ArenaMatch:
    if game_type not in GAME_LABELS:
        raise HTTPException(status_code=422, detail="Unsupported game type.")
    if opponent_id == challenger.id:
        raise HTTPException(status_code=400, detail="Cannot challenge yourself.")

    opponent = db.query(User).filter(User.id == opponent_id).first()
    if not opponent or opponent.status != "active":
        raise HTTPException(status_code=404, detail="Opponent not found or inactive.")

    match = ArenaMatch(
        game_type=game_type,
        challenger_id=challenger.id,
        opponent_id=opponent.id,
        player_x_id=challenger.id,
        player_o_id=opponent.id,
        board_state=".........",
        current_turn="X",
        status="pending",
        state_json=_init_state_json(game_type),
    )
    db.add(match)
    db.commit()
    return load_match_orm(db, match.id)


def create_active_match_from_dm(
    db: DBSession,
    challenger_id: str,
    opponent_id: str,
    game_type: str = "tic_tac_toe",
) -> ArenaMatch:
    """Create an immediately active 1v1 match when a DM challenge is accepted."""
    if game_type not in GAME_LABELS:
        raise HTTPException(status_code=422, detail="Unsupported game type.")

    match = ArenaMatch(
        game_type=game_type,
        challenger_id=challenger_id,
        opponent_id=opponent_id,
        player_x_id=challenger_id,
        player_o_id=opponent_id,
        board_state=".........",
        current_turn="X",
        status="active",
        started_at=datetime.now(timezone.utc),
        state_json=_init_state_json(game_type),
    )
    db.add(match)
    db.commit()
    return load_match_orm(db, match.id)


def respond_challenge(
    db: DBSession,
    match_id: str,
    actor: User,
    action: str,
) -> ArenaMatch:
    match = load_match_orm(db, match_id)
    if match.status != "pending":
        raise HTTPException(status_code=400, detail=f"Match is already {match.status}.")

    if action in ("accept", "decline"):
        if match.opponent_id != actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the challenged opponent can accept or decline.",
            )
        if action == "accept":
            match.status = "active"
            match.started_at = datetime.now(timezone.utc)
        else:
            match.status = "declined"
            match.ended_at = datetime.now(timezone.utc)
    elif action == "cancel":
        if match.challenger_id != actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the challenger can cancel this challenge.",
            )
        match.status = "cancelled"
        match.ended_at = datetime.now(timezone.utc)
    else:
        raise HTTPException(status_code=422, detail="Unsupported action.")

    db.commit()
    return load_match_orm(db, match.id)


def _award_completion_stats(
    db: DBSession,
    match: ArenaMatch,
    winner_id: Optional[str],
    is_draw: bool,
) -> None:
    px = db.query(User).filter(User.id == match.player_x_id).first()
    po = db.query(User).filter(User.id == match.player_o_id).first()
    if not px or not po:
        return

    px.games_played += 1
    po.games_played += 1

    if is_draw:
        px.total_points += POINTS_DRAW
        po.total_points += POINTS_DRAW
    elif winner_id == px.id:
        px.games_won += 1
        px.total_points += POINTS_WIN
        po.games_lost += 1
    elif winner_id == po.id:
        po.games_won += 1
        po.total_points += POINTS_WIN
        px.games_lost += 1


def make_move(
    db: DBSession,
    match_id: str,
    player: User,
    position: Optional[int] = None,
    move: Optional[dict[str, Any]] = None,
) -> ArenaMatch:
    match = load_match_orm(db, match_id)
    if not match.has_player(player.id):
        raise HTTPException(status_code=403, detail="You are not a participant in this match.")
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Match is not active.")

    other_player = match.player_o if player.id == match.player_x_id else match.player_x
    if not other_player or other_player.status != "active":
        raise HTTPException(status_code=400, detail="Opponent account is currently inactive.")

    player_role = "X" if player.id == match.player_x_id else "O"

    if match.game_type == "tic_tac_toe":
        pos = position if position is not None else (move.get("position") if move else None)
        if not isinstance(pos, int) or isinstance(pos, bool) or pos < 0 or pos > 8:
            raise HTTPException(status_code=422, detail="Position must be between 0 and 8.")

        expected_player_id = match.player_x_id if match.current_turn == "X" else match.player_o_id
        if player.id != expected_player_id:
            raise HTTPException(status_code=400, detail="It is not your turn.")

        cells = list(match.board_state)
        if cells[pos] != ".":
            raise HTTPException(status_code=400, detail="That square is already occupied.")

        mark = match.current_turn
        cells[pos] = mark
        match.board_state = "".join(cells)
        match.moves_count += 1

        won_line: Optional[tuple[int, int, int]] = None
        for a, b, c in WIN_LINES:
            if cells[a] != "." and cells[a] == cells[b] == cells[c]:
                won_line = (a, b, c)
                break

        now = datetime.now(timezone.utc)
        if won_line is not None:
            match.status = "completed"
            match.winner_id = player.id
            match.is_draw = False
            match.winning_line = ",".join(str(i) for i in won_line)
            match.ended_at = now
            _award_completion_stats(db, match, winner_id=player.id, is_draw=False)
        elif "." not in cells:
            match.status = "completed"
            match.winner_id = None
            match.is_draw = True
            match.ended_at = now
            _award_completion_stats(db, match, winner_id=None, is_draw=True)
        else:
            match.current_turn = "O" if mark == "X" else "X"

        db.commit()
        return load_match_orm(db, match.id)

    engine = GAME_ENGINES.get(match.game_type)
    if engine is None:
        raise HTTPException(status_code=422, detail="Unsupported game type.")

    raw_state = json.loads(match.state_json) if match.state_json else engine.initial_state()
    new_state, outcome = engine.apply_move(raw_state, player_role, move or {})

    match.state_json = json.dumps(new_state)
    match.moves_count += 1
    match.current_turn = outcome.get("next_turn", match.current_turn)

    if outcome["completed"]:
        now = datetime.now(timezone.utc)
        match.status = "completed"
        match.ended_at = now
        if outcome["is_draw"]:
            match.winner_id = None
            match.is_draw = True
            _award_completion_stats(db, match, winner_id=None, is_draw=True)
        else:
            w_role = outcome["winner_role"]
            winner_id = match.player_x_id if w_role == "X" else match.player_o_id
            match.winner_id = winner_id
            match.is_draw = False
            _award_completion_stats(db, match, winner_id=winner_id, is_draw=False)

    db.commit()
    return load_match_orm(db, match.id)


def forfeit_match(
    db: DBSession,
    match_id: str,
    player: User,
) -> ArenaMatch:
    match = load_match_orm(db, match_id)
    if not match.has_player(player.id):
        raise HTTPException(status_code=403, detail="You are not a participant in this match.")
    if match.status != "active":
        raise HTTPException(status_code=400, detail="Only active matches can be forfeited.")

    winner_id = match.player_o_id if player.id == match.player_x_id else match.player_x_id
    match.status = "completed"
    match.winner_id = winner_id
    match.is_draw = False
    match.ended_at = datetime.now(timezone.utc)
    _award_completion_stats(db, match, winner_id=winner_id, is_draw=False)

    db.commit()
    return load_match_orm(db, match.id)


def create_rematch(
    db: DBSession,
    match_id: str,
    challenger: User,
) -> ArenaMatch:
    prev = load_match_orm(db, match_id)
    if not prev.has_player(challenger.id):
        raise HTTPException(status_code=403, detail="You are not a participant in this match.")

    opponent_id = prev.player_o_id if challenger.id == prev.player_x_id else prev.player_x_id
    opponent = db.query(User).filter(User.id == opponent_id).first()
    if not opponent or opponent.status != "active":
        raise HTTPException(status_code=404, detail="Opponent is no longer active.")

    # Swap X and O relative to previous match
    new_x = prev.player_o_id
    new_o = prev.player_x_id
    match = ArenaMatch(
        game_type=prev.game_type,
        challenger_id=challenger.id,
        opponent_id=opponent_id,
        player_x_id=new_x,
        player_o_id=new_o,
        board_state=".........",
        current_turn="X",
        status="pending",
        state_json=_init_state_json(prev.game_type),
    )
    db.add(match)
    db.commit()
    return load_match_orm(db, match.id)


def list_matches_for_user(db: DBSession, user_id: str, limit: int = 30) -> list[ArenaMatchOut]:
    rows = (
        db.query(ArenaMatch)
        .options(
            joinedload(ArenaMatch.challenger),
            joinedload(ArenaMatch.opponent),
            joinedload(ArenaMatch.player_x),
            joinedload(ArenaMatch.player_o),
        )
        .filter(
            or_(
                ArenaMatch.player_x_id == user_id,
                ArenaMatch.player_o_id == user_id,
            )
        )
        .order_by(ArenaMatch.created_at.desc())
        .limit(limit)
        .all()
    )
    return [serialize_match(m, viewer_id=user_id) for m in rows]


def list_completed_history_for_username(
    db: DBSession,
    username: str,
    viewer_id: Optional[str] = None,
    limit: int = 20,
) -> list[ArenaMatchOut]:
    target = db.query(User).filter(User.username == username.lower()).first()
    if not target or target.status != "active":
        raise HTTPException(status_code=404, detail="User not found.")

    rows = (
        db.query(ArenaMatch)
        .options(
            joinedload(ArenaMatch.challenger),
            joinedload(ArenaMatch.opponent),
            joinedload(ArenaMatch.player_x),
            joinedload(ArenaMatch.player_o),
        )
        .filter(
            ArenaMatch.status == "completed",
            or_(
                ArenaMatch.player_x_id == target.id,
                ArenaMatch.player_o_id == target.id,
            ),
        )
        .order_by(ArenaMatch.ended_at.desc(), ArenaMatch.created_at.desc())
        .limit(limit)
        .all()
    )
    return [serialize_match(m, viewer_id=viewer_id) for m in rows]
