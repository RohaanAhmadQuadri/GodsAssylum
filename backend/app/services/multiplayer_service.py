from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DBSession, joinedload

from app.games import multiplayer_engine
from app.models.multiplayer import MultiplayerPlayer, MultiplayerRoom
from app.models.user import User
from app.schemas.multiplayer import (
    MultiplayerPlayerOut,
    MultiplayerRoomCreate,
    MultiplayerRoomOut,
    MultiplayerSubmitRequest,
)
from app.services.chat_service import serialize_sender

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _generate_room_code(db: DBSession) -> str:
    for _ in range(20):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if not db.query(MultiplayerRoom.id).filter(MultiplayerRoom.room_code == code).first():
            return code
    raise RuntimeError("Failed to generate unique room code.")


def load_room_orm(db: DBSession, room_id: str) -> MultiplayerRoom:
    room = (
        db.query(MultiplayerRoom)
        .options(
            joinedload(MultiplayerRoom.host),
            joinedload(MultiplayerRoom.winner),
            joinedload(MultiplayerRoom.players).joinedload(MultiplayerPlayer.user),
        )
        .filter(MultiplayerRoom.id == room_id)
        .first()
    )
    if not room:
        raise HTTPException(status_code=404, detail="Multiplayer room not found.")
    return room


def serialize_room(room: MultiplayerRoom, viewer_id: str) -> MultiplayerRoomOut:
    raw_state = json.loads(room.state_json) if room.state_json else {}
    gs = (
        multiplayer_engine.public_state(raw_state, room.current_round, viewer_id, room.status)
        if raw_state
        else {}
    )
    players_sorted = sorted(
        room.players,
        key=lambda p: (-p.score, p.joined_at),
    )
    return MultiplayerRoomOut(
        id=room.id,
        room_code=room.room_code,
        title=room.title,
        game_type=room.game_type,
        host_id=room.host_id,
        host=serialize_sender(room.host),
        max_players=room.max_players,
        total_rounds=room.total_rounds,
        round_duration_seconds=room.round_duration_seconds,
        status=room.status,
        current_round=room.current_round,
        winner_id=room.winner_id,
        winner=serialize_sender(room.winner) if room.winner else None,
        players=[
            MultiplayerPlayerOut(
                user_id=p.user_id,
                user=serialize_sender(p.user),
                score=p.score,
                is_ready=p.is_ready,
                joined_at=_to_utc(p.joined_at),
            )
            for p in players_sorted
        ],
        game_state=gs,
        created_at=_to_utc(room.created_at),
        started_at=_to_utc(room.started_at),
        ended_at=_to_utc(room.ended_at),
    )


def _require_membership(room: MultiplayerRoom, user_id: str) -> MultiplayerPlayer:
    for p in room.players:
        if p.user_id == user_id:
            return p
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not a member of this room.",
    )


def create_room(
    db: DBSession,
    host: User,
    data: MultiplayerRoomCreate,
) -> MultiplayerRoom:
    custom_qs = (
        [q.model_dump() for q in data.custom_questions]
        if data.custom_questions
        else None
    )
    if data.game_type == "custom" and custom_qs:
        for q in custom_qs:
            if q["correct_index"] >= len(q["options"]):
                raise HTTPException(
                    status_code=422,
                    detail="Custom question correct_index out of range for its options.",
                )

    state = multiplayer_engine.initial_state(
        game_type=data.game_type,
        total_rounds=data.total_rounds,
        round_duration_seconds=data.round_duration_seconds,
        custom_questions=custom_qs,
    )

    room = MultiplayerRoom(
        room_code=_generate_room_code(db),
        title=data.title,
        game_type=data.game_type,
        host_id=host.id,
        max_players=data.max_players,
        total_rounds=data.total_rounds,
        round_duration_seconds=data.round_duration_seconds,
        status="waiting",
        current_round=0,
        state_json=json.dumps(state),
    )
    db.add(room)
    db.flush()

    player = MultiplayerPlayer(room_id=room.id, user_id=host.id, score=0, is_ready=True)
    db.add(player)
    db.commit()
    return load_room_orm(db, room.id)


def join_room_by_code(db: DBSession, user: User, room_code: str) -> MultiplayerRoom:
    room = (
        db.query(MultiplayerRoom)
        .filter(MultiplayerRoom.room_code == room_code.strip().upper())
        .first()
    )
    if not room:
        raise HTTPException(status_code=404, detail="Room not found with that code.")

    room = load_room_orm(db, room.id)
    if any(p.user_id == user.id for p in room.players):
        return room

    if room.status != "waiting":
        raise HTTPException(status_code=400, detail="Match has already started or ended.")
    if len(room.players) >= room.max_players:
        raise HTTPException(status_code=400, detail="Room is full.")

    db.add(MultiplayerPlayer(room_id=room.id, user_id=user.id, score=0, is_ready=True))
    db.commit()
    return load_room_orm(db, room.id)


def leave_room(db: DBSession, room_id: str, user: User) -> tuple[MultiplayerRoom | None, list[str]]:
    room = load_room_orm(db, room_id)
    player = _require_membership(room, user.id)
    notify_ids = [p.user_id for p in room.players]

    if room.status == "active":
        raise HTTPException(status_code=400, detail="Cannot leave an active match.")

    db.delete(player)
    db.flush()

    remaining = [p for p in room.players if p.user_id != user.id]
    if not remaining:
        room.status = "cancelled"
        room.ended_at = datetime.now(timezone.utc)
        db.commit()
        return load_room_orm(db, room.id), notify_ids

    if room.host_id == user.id:
        room.host_id = remaining[0].user_id

    db.commit()
    return load_room_orm(db, room.id), notify_ids


def start_room(db: DBSession, room_id: str, actor: User) -> MultiplayerRoom:
    room = load_room_orm(db, room_id)
    if room.host_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the room host can start the match.")
    if room.status != "waiting":
        raise HTTPException(status_code=400, detail="Room is not in waiting state.")
    if len(room.players) < 2:
        raise HTTPException(status_code=400, detail="At least 2 players are required to start.")

    state = json.loads(room.state_json)
    state = multiplayer_engine.start_round(state, round_number=1)

    room.status = "active"
    room.current_round = 1
    room.started_at = datetime.now(timezone.utc)
    room.state_json = json.dumps(state)
    db.commit()
    return load_room_orm(db, room.id)


def _complete_match(db: DBSession, room: MultiplayerRoom, state: dict[str, Any]) -> None:
    room.status = "completed"
    room.ended_at = datetime.now(timezone.utc)
    state["round_phase"] = "completed"
    room.state_json = json.dumps(state)

    players_sorted = sorted(room.players, key=lambda p: (-p.score, p.joined_at))
    top_score = players_sorted[0].score if players_sorted else 0
    winners = [p for p in players_sorted if p.score == top_score and top_score > 0]
    room.winner_id = winners[0].user_id if len(winners) == 1 else None

    for p in players_sorted:
        u = db.query(User).filter(User.id == p.user_id).first()
        if not u:
            continue
        u.games_played += 1
        u.total_points += max(5, p.score // 10)
        if room.winner_id and p.user_id == room.winner_id:
            u.games_won += 1
        elif room.winner_id is not None:
            u.games_lost += 1


def submit_round_action(
    db: DBSession,
    room_id: str,
    actor: User,
    data: MultiplayerSubmitRequest,
) -> MultiplayerRoom:
    room = load_room_orm(db, room_id)
    player = _require_membership(room, actor.id)
    if room.status != "active":
        raise HTTPException(status_code=400, detail="Match is not active.")

    state = json.loads(room.state_json)
    payload: dict[str, Any] = {}
    if data.answer_index is not None:
        payload["answer_index"] = data.answer_index
    if data.guess is not None:
        payload["guess"] = data.guess
    if data.action is not None:
        payload["action"] = data.action

    new_state, pts, should_resolve = multiplayer_engine.submit_action(
        state=state,
        current_round=room.current_round,
        user_id=actor.id,
        payload=payload,
        total_players=len(room.players),
    )
    if pts > 0:
        player.score += pts

    if should_resolve:
        new_state, bonus_by_user = multiplayer_engine.resolve_round(new_state, room.current_round)
        for uid, b_pts in bonus_by_user.items():
            for p in room.players:
                if p.user_id == uid:
                    p.score += b_pts

        if room.current_round >= room.total_rounds:
            _complete_match(db, room, new_state)
        else:
            room.state_json = json.dumps(new_state)
    else:
        room.state_json = json.dumps(new_state)

    db.commit()
    return load_room_orm(db, room.id)


def advance_round(db: DBSession, room_id: str, actor: User) -> MultiplayerRoom:
    room = load_room_orm(db, room_id)
    if room.host_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the room host can advance rounds.")
    if room.status != "active":
        raise HTTPException(status_code=400, detail="Match is not active.")

    state = json.loads(room.state_json)

    # If round is still open (e.g., timer expired or host skips waiting), resolve it first
    if state.get("round_phase") == "open":
        state, bonus_by_user = multiplayer_engine.resolve_round(state, room.current_round)
        for uid, b_pts in bonus_by_user.items():
            for p in room.players:
                if p.user_id == uid:
                    p.score += b_pts

        if room.current_round >= room.total_rounds:
            _complete_match(db, room, state)
            db.commit()
            return load_room_orm(db, room.id)
        room.state_json = json.dumps(state)
        db.commit()
        return load_room_orm(db, room.id)

    # Otherwise start the next round
    next_round = room.current_round + 1
    if next_round > room.total_rounds:
        _complete_match(db, room, state)
    else:
        room.current_round = next_round
        state = multiplayer_engine.start_round(state, round_number=next_round)
        room.state_json = json.dumps(state)

    db.commit()
    return load_room_orm(db, room.id)


def create_rematch_room(db: DBSession, room_id: str, actor: User) -> MultiplayerRoom:
    prev = load_room_orm(db, room_id)
    _require_membership(prev, actor.id)
    if prev.host_id != actor.id:
        raise HTTPException(status_code=403, detail="Only the room host can initiate a rematch.")

    prev_state = json.loads(prev.state_json) if prev.state_json else {}
    custom_qs = prev_state.get("questions") if prev.game_type == "custom" else None
    new_state = multiplayer_engine.initial_state(
        game_type=prev.game_type,
        total_rounds=prev.total_rounds,
        round_duration_seconds=prev.round_duration_seconds,
        custom_questions=custom_qs,
    )

    new_room = MultiplayerRoom(
        room_code=_generate_room_code(db),
        title=prev.title,
        game_type=prev.game_type,
        host_id=actor.id,
        max_players=prev.max_players,
        total_rounds=prev.total_rounds,
        round_duration_seconds=prev.round_duration_seconds,
        status="waiting",
        current_round=0,
        state_json=json.dumps(new_state),
    )
    db.add(new_room)
    db.flush()

    for p in prev.players:
        u = db.query(User).filter(User.id == p.user_id, User.status == "active").first()
        if u:
            db.add(MultiplayerPlayer(room_id=new_room.id, user_id=u.id, score=0, is_ready=True))

    db.commit()
    return load_room_orm(db, new_room.id)


def list_rooms_for_user(db: DBSession, user_id: str) -> list[MultiplayerRoomOut]:
    rooms = (
        db.query(MultiplayerRoom)
        .options(
            joinedload(MultiplayerRoom.host),
            joinedload(MultiplayerRoom.winner),
            joinedload(MultiplayerRoom.players).joinedload(MultiplayerPlayer.user),
        )
        .filter(MultiplayerRoom.status.in_(("waiting", "active")))
        .order_by(MultiplayerRoom.created_at.desc())
        .limit(30)
        .all()
    )
    return [serialize_room(r, viewer_id=user_id) for r in rooms]


def list_history_for_user(db: DBSession, user_id: str, limit: int = 20) -> list[MultiplayerRoomOut]:
    rooms = (
        db.query(MultiplayerRoom)
        .join(MultiplayerPlayer, MultiplayerPlayer.room_id == MultiplayerRoom.id)
        .options(
            joinedload(MultiplayerRoom.host),
            joinedload(MultiplayerRoom.winner),
            joinedload(MultiplayerRoom.players).joinedload(MultiplayerPlayer.user),
        )
        .filter(
            MultiplayerPlayer.user_id == user_id,
            MultiplayerRoom.status == "completed",
        )
        .order_by(MultiplayerRoom.ended_at.desc(), MultiplayerRoom.created_at.desc())
        .limit(limit)
        .all()
    )
    return [serialize_room(r, viewer_id=user_id) for r in rooms]
