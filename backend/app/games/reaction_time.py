from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from fastapi import HTTPException

TARGET_WINS = 2
MAX_ROUNDS = 3


def initial_state() -> dict[str, Any]:
    return {
        "round": 1,
        "target_wins": TARGET_WINS,
        "max_rounds": MAX_ROUNDS,
        "phase": "waiting_ready",  # waiting_ready | armed
        "ready": {"X": False, "O": False},
        "go_at": None,
        "taps": {"X": None, "O": None},  # {"ms": int | None, "false_start": bool}
        "score_x": 0,
        "score_o": 0,
        "history": [],
        "completed": False,
    }


def _resolve_round(state: dict[str, Any]) -> tuple[dict[str, Any], bool, str | None, bool]:
    tx = state["taps"]["X"]
    to = state["taps"]["O"]

    score_x = int(state["score_x"])
    score_o = int(state["score_o"])

    if tx["false_start"] and to["false_start"]:
        round_winner = "draw"
    elif tx["false_start"]:
        round_winner = "O"
        score_o += 1
    elif to["false_start"]:
        round_winner = "X"
        score_x += 1
    elif tx["ms"] < to["ms"]:
        round_winner = "X"
        score_x += 1
    elif to["ms"] < tx["ms"]:
        round_winner = "O"
        score_o += 1
    else:
        round_winner = "draw"

    history = list(state["history"])
    history.append(
        {
            "round": state["round"],
            "X": tx,
            "O": to,
            "winner": round_winner,
        }
    )

    completed = False
    winner_role: str | None = None
    is_draw = False

    if score_x >= TARGET_WINS:
        completed = True
        winner_role = "X"
    elif score_o >= TARGET_WINS:
        completed = True
        winner_role = "O"
    elif state["round"] >= MAX_ROUNDS:
        completed = True
        if score_x > score_o:
            winner_role = "X"
        elif score_o > score_x:
            winner_role = "O"
        else:
            is_draw = True

    new_state = {
        **state,
        "score_x": score_x,
        "score_o": score_o,
        "history": history,
        "completed": completed,
        "phase": "completed" if completed else "waiting_ready",
        "ready": {"X": False, "O": False},
        "go_at": None,
        "taps": {"X": None, "O": None},
        "round": state["round"] if completed else state["round"] + 1,
    }
    return new_state, completed, winner_role, is_draw


def apply_move(
    state: dict[str, Any],
    role: str,
    move: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    action = str(move.get("action", "")).strip().lower()
    phase = state["phase"]

    if action == "ready":
        if phase != "waiting_ready":
            raise HTTPException(status_code=400, detail="Round is already armed.")
        ready = dict(state["ready"])
        if ready[role]:
            raise HTTPException(status_code=400, detail="You are already ready.")
        ready[role] = True

        if ready["X"] and ready["O"]:
            delay_ms = 1200 + secrets.randbelow(2300)
            go_at = (datetime.now(timezone.utc) + timedelta(milliseconds=delay_ms)).isoformat()
            new_state = {
                **state,
                "ready": ready,
                "phase": "armed",
                "go_at": go_at,
                "taps": {"X": None, "O": None},
            }
        else:
            new_state = {**state, "ready": ready}

        return new_state, {
            "completed": False,
            "winner_role": None,
            "is_draw": False,
            "next_turn": "X",
            "score_x": new_state["score_x"],
            "score_o": new_state["score_o"],
        }

    if action == "tap":
        if phase != "armed" or not state["go_at"]:
            raise HTTPException(status_code=400, detail="Round is not armed yet.")
        taps = dict(state["taps"])
        if taps[role] is not None:
            raise HTTPException(status_code=400, detail="You already tapped this round.")

        now = datetime.now(timezone.utc)
        go_at = datetime.fromisoformat(state["go_at"])
        delta_ms = int((now - go_at).total_seconds() * 1000)

        if delta_ms < 0:
            taps[role] = {"ms": None, "false_start": True}
        else:
            taps[role] = {"ms": delta_ms, "false_start": False}

        intermediate = {**state, "taps": taps}
        if taps["X"] is not None and taps["O"] is not None:
            new_state, completed, winner_role, is_draw = _resolve_round(intermediate)
        else:
            new_state = intermediate
            completed = False
            winner_role = None
            is_draw = False

        return new_state, {
            "completed": completed,
            "winner_role": winner_role,
            "is_draw": is_draw,
            "next_turn": "X",
            "score_x": new_state["score_x"],
            "score_o": new_state["score_o"],
        }

    raise HTTPException(status_code=422, detail="Action must be 'ready' or 'tap'.")


def public_state(state: dict[str, Any], viewer_role: str | None) -> dict[str, Any]:
    return {
        "round": state["round"],
        "target_wins": state["target_wins"],
        "max_rounds": state["max_rounds"],
        "phase": state["phase"],
        "ready": state["ready"],
        "go_at": state["go_at"],
        "server_now": datetime.now(timezone.utc).isoformat(),
        "taps": state["taps"],
        "score_x": state["score_x"],
        "score_o": state["score_o"],
        "history": state["history"],
    }
