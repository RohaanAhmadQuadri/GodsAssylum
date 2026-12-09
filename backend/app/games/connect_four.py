from __future__ import annotations

from typing import Any
from fastapi import HTTPException

ROWS = 6
COLS = 7


def initial_state() -> dict[str, Any]:
    return {
        "rows": ROWS,
        "cols": COLS,
        "grid": [["" for _ in range(COLS)] for _ in range(ROWS)],
        "turn": "X",
        "last_move": None,
        "winning_cells": None,
        "score_x": 0,
        "score_o": 0,
    }


def _find_win(grid: list[list[str]], mark: str) -> list[list[int]] | None:
    directions = ((0, 1), (1, 0), (1, 1), (1, -1))
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c] != mark:
                continue
            for dr, dc in directions:
                cells = [[r + i * dr, c + i * dc] for i in range(4)]
                if all(0 <= nr < ROWS and 0 <= nc < COLS and grid[nr][nc] == mark for nr, nc in cells):
                    return cells
    return None


def apply_move(
    state: dict[str, Any],
    role: str,
    move: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    if role != state["turn"]:
        raise HTTPException(status_code=400, detail="It is not your turn.")

    col = move.get("column")
    if not isinstance(col, int) or isinstance(col, bool) or col < 0 or col >= COLS:
        raise HTTPException(status_code=422, detail=f"Column must be between 0 and {COLS - 1}.")

    grid = [list(row) for row in state["grid"]]
    drop_row = -1
    for r in range(ROWS - 1, -1, -1):
        if grid[r][col] == "":
            drop_row = r
            break

    if drop_row == -1:
        raise HTTPException(status_code=400, detail="That column is full.")

    grid[drop_row][col] = role
    win_cells = _find_win(grid, role)
    board_full = all(grid[0][c] != "" for c in range(COLS))

    completed = False
    winner_role: str | None = None
    is_draw = False
    score_x = int(state.get("score_x", 0))
    score_o = int(state.get("score_o", 0))
    next_turn = "O" if role == "X" else "X"

    if win_cells is not None:
        completed = True
        winner_role = role
        if role == "X":
            score_x = 1
        else:
            score_o = 1
    elif board_full:
        completed = True
        is_draw = True

    new_state = {
        **state,
        "grid": grid,
        "turn": next_turn,
        "last_move": [drop_row, col],
        "winning_cells": win_cells,
        "score_x": score_x,
        "score_o": score_o,
    }

    return new_state, {
        "completed": completed,
        "winner_role": winner_role,
        "is_draw": is_draw,
        "next_turn": next_turn,
        "score_x": score_x,
        "score_o": score_o,
    }


def public_state(state: dict[str, Any], viewer_role: str | None) -> dict[str, Any]:
    return {
        "rows": state["rows"],
        "cols": state["cols"],
        "grid": state["grid"],
        "turn": state["turn"],
        "last_move": state["last_move"],
        "winning_cells": state["winning_cells"],
        "score_x": state.get("score_x", 0),
        "score_o": state.get("score_o", 0),
    }
