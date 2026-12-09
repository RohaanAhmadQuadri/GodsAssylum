from __future__ import annotations

from typing import Any
from fastapi import HTTPException

VALID_CHOICES = ("rock", "paper", "scissors")
BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
TARGET_WINS = 2
MAX_ROUNDS = 5


def initial_state() -> dict[str, Any]:
    return {
        "round": 1,
        "target_wins": TARGET_WINS,
        "max_rounds": MAX_ROUNDS,
        "score_x": 0,
        "score_o": 0,
        "choices": {"X": None, "O": None},
        "history": [],
    }


def apply_move(
    state: dict[str, Any],
    role: str,
    move: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    choice = str(move.get("choice", "")).strip().lower()
    if choice not in VALID_CHOICES:
        raise HTTPException(
            status_code=422,
            detail="Choice must be 'rock', 'paper', or 'scissors'.",
        )

    choices = dict(state["choices"])
    if choices[role] is not None:
        raise HTTPException(
            status_code=400,
            detail="You have already locked in your choice for this round.",
        )

    choices[role] = choice
    new_state = {
        **state,
        "choices": choices,
        "history": list(state["history"]),
    }

    score_x = int(state["score_x"])
    score_o = int(state["score_o"])
    completed = False
    winner_role: str | None = None
    is_draw = False

    if choices["X"] is not None and choices["O"] is not None:
        cx, co = choices["X"], choices["O"]
        if cx == co:
            round_winner = "draw"
        elif BEATS[cx] == co:
            round_winner = "X"
            score_x += 1
        else:
            round_winner = "O"
            score_o += 1

        new_state["history"].append(
            {
                "round": state["round"],
                "X": cx,
                "O": co,
                "winner": round_winner,
            }
        )
        new_state["score_x"] = score_x
        new_state["score_o"] = score_o
        new_state["choices"] = {"X": None, "O": None}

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
        else:
            new_state["round"] = state["round"] + 1

    return new_state, {
        "completed": completed,
        "winner_role": winner_role,
        "is_draw": is_draw,
        "next_turn": "X",
        "score_x": score_x,
        "score_o": score_o,
    }


def public_state(state: dict[str, Any], viewer_role: str | None) -> dict[str, Any]:
    choices = state["choices"]
    my_choice = choices.get(viewer_role) if viewer_role in ("X", "O") else None
    opp_role = "O" if viewer_role == "X" else "X"
    opp_submitted = choices.get(opp_role) is not None if viewer_role in ("X", "O") else False

    return {
        "round": state["round"],
        "target_wins": state["target_wins"],
        "max_rounds": state["max_rounds"],
        "score_x": state["score_x"],
        "score_o": state["score_o"],
        "my_choice": my_choice,
        "opponent_submitted": opp_submitted,
        "history": state["history"],
    }
