from __future__ import annotations

import secrets
from typing import Any
from fastapi import HTTPException

GRID_SIZE = 8
FLEET_SPEC: tuple[tuple[str, int], ...] = (
    ("Carrier", 4),
    ("Cruiser", 3),
    ("Destroyer", 2),
    ("Patrol", 2),
)
TOTAL_SHIP_CELLS = sum(size for _, size in FLEET_SPEC)


def _random_fleet() -> list[dict[str, Any]]:
    occupied: set[tuple[int, int]] = set()
    ships: list[dict[str, Any]] = []

    for name, size in FLEET_SPEC:
        placed = False
        for _ in range(200):
            horizontal = secrets.randbelow(2) == 0
            r = secrets.randbelow(GRID_SIZE if not horizontal else GRID_SIZE)
            c = secrets.randbelow(GRID_SIZE if horizontal else GRID_SIZE)
            if horizontal and c + size > GRID_SIZE:
                continue
            if not horizontal and r + size > GRID_SIZE:
                continue
            cells = [
                [r, c + i] if horizontal else [r + i, c]
                for i in range(size)
            ]
            if any((cr, cc) in occupied for cr, cc in cells):
                continue
            for cr, cc in cells:
                occupied.add((cr, cc))
            ships.append({"name": name, "size": size, "cells": cells})
            placed = True
            break
        if not placed:
            raise RuntimeError("Failed to place fleet randomly.")

    return ships


def _validate_fleet(raw_ships: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_ships, list) or len(raw_ships) != len(FLEET_SPEC):
        raise HTTPException(
            status_code=422,
            detail=f"Must place exactly {len(FLEET_SPEC)} ships.",
        )

    expected_sizes = [size for _, size in FLEET_SPEC]
    occupied: set[tuple[int, int]] = set()
    validated: list[dict[str, Any]] = []

    for idx, ship in enumerate(raw_ships):
        if not isinstance(ship, dict):
            raise HTTPException(status_code=422, detail="Invalid ship format.")
        cells = ship.get("cells")
        expected_name, expected_size = FLEET_SPEC[idx]
        if not isinstance(cells, list) or len(cells) != expected_size:
            raise HTTPException(
                status_code=422,
                detail=f"{expected_name} must occupy {expected_size} cells.",
            )

        parsed: list[tuple[int, int]] = []
        for cell in cells:
            if (
                not isinstance(cell, list)
                or len(cell) != 2
                or not all(isinstance(v, int) and not isinstance(v, bool) for v in cell)
            ):
                raise HTTPException(status_code=422, detail="Invalid cell coordinates.")
            r, c = cell
            if r < 0 or r >= GRID_SIZE or c < 0 or c >= GRID_SIZE:
                raise HTTPException(status_code=422, detail="Ship cell out of bounds.")
            if (r, c) in occupied:
                raise HTTPException(status_code=422, detail="Ships cannot overlap.")
            parsed.append((r, c))

        rows = sorted(r for r, _ in parsed)
        cols = sorted(c for _, c in parsed)
        same_row = len(set(rows)) == 1 and cols == list(range(cols[0], cols[0] + expected_size))
        same_col = len(set(cols)) == 1 and rows == list(range(rows[0], rows[0] + expected_size))
        if not (same_row or same_col):
            raise HTTPException(
                status_code=422,
                detail=f"{expected_name} cells must be contiguous in a straight line.",
            )

        for coord in parsed:
            occupied.add(coord)
        validated.append(
            {
                "name": expected_name,
                "size": expected_size,
                "cells": [[r, c] for r, c in parsed],
            }
        )

    if len(occupied) != sum(expected_sizes):
        raise HTTPException(status_code=422, detail="Invalid fleet layout.")
    return validated


def initial_state() -> dict[str, Any]:
    return {
        "grid_size": GRID_SIZE,
        "phase": "placement",
        "turn": "X",
        "ships": {"X": None, "O": None},
        "shots": {"X": [], "O": []},  # each shot: {"row": r, "col": c, "hit": bool}
        "score_x": 0,
        "score_o": 0,
        "last_shot": None,
        "completed": False,
    }


def apply_move(
    state: dict[str, Any],
    role: str,
    move: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    action = str(move.get("action", "")).strip().lower()
    phase = state["phase"]

    if phase == "placement":
        ships = dict(state["ships"])
        if ships[role] is not None:
            raise HTTPException(status_code=400, detail="Your fleet is already locked in.")

        if action == "auto_place":
            fleet = _random_fleet()
        elif action == "place":
            fleet = _validate_fleet(move.get("ships"))
        else:
            raise HTTPException(
                status_code=422,
                detail="During placement, action must be 'auto_place' or 'place'.",
            )

        ships[role] = fleet
        both_ready = ships["X"] is not None and ships["O"] is not None
        new_state = {
            **state,
            "ships": ships,
            "phase": "battle" if both_ready else "placement",
        }
        return new_state, {
            "completed": False,
            "winner_role": None,
            "is_draw": False,
            "next_turn": new_state["turn"],
            "score_x": 0,
            "score_o": 0,
        }

    # Battle phase
    if action != "fire":
        raise HTTPException(status_code=422, detail="During battle, action must be 'fire'.")
    if role != state["turn"]:
        raise HTTPException(status_code=400, detail="It is not your turn.")

    row = move.get("row")
    col = move.get("col")
    if (
        not isinstance(row, int)
        or isinstance(row, bool)
        or not isinstance(col, int)
        or isinstance(col, bool)
        or row < 0
        or row >= GRID_SIZE
        or col < 0
        or col >= GRID_SIZE
    ):
        raise HTTPException(status_code=422, detail="Row and col must be between 0 and 7.")

    shots = {
        "X": list(state["shots"]["X"]),
        "O": list(state["shots"]["O"]),
    }
    if any(s["row"] == row and s["col"] == col for s in shots[role]):
        raise HTTPException(status_code=400, detail="You already fired at that coordinate.")

    opp = "O" if role == "X" else "X"
    opp_cells = {
        (c[0], c[1])
        for ship in (state["ships"][opp] or [])
        for c in ship["cells"]
    }
    is_hit = (row, col) in opp_cells
    shots[role].append({"row": row, "col": col, "hit": is_hit})

    hits_x = sum(1 for s in shots["X"] if s["hit"])
    hits_o = sum(1 for s in shots["O"] if s["hit"])

    completed = False
    winner_role: str | None = None
    next_turn = opp

    if hits_x >= TOTAL_SHIP_CELLS:
        completed = True
        winner_role = "X"
    elif hits_o >= TOTAL_SHIP_CELLS:
        completed = True
        winner_role = "O"

    new_state = {
        **state,
        "shots": shots,
        "turn": next_turn,
        "score_x": hits_x,
        "score_o": hits_o,
        "last_shot": {"by": role, "row": row, "col": col, "hit": is_hit},
        "completed": completed,
    }
    return new_state, {
        "completed": completed,
        "winner_role": winner_role,
        "is_draw": False,
        "next_turn": next_turn,
        "score_x": hits_x,
        "score_o": hits_o,
    }


def public_state(state: dict[str, Any], viewer_role: str | None) -> dict[str, Any]:
    ships = state["ships"]
    shots = state["shots"]
    completed = bool(state.get("completed", False))

    if viewer_role in ("X", "O"):
        opp = "O" if viewer_role == "X" else "X"
        my_ships = ships[viewer_role]
        my_shots = shots[viewer_role]
        shots_against_me = shots[opp]

        my_hit_coords = {(s["row"], s["col"]) for s in my_shots if s["hit"]}
        opp_sunk_ships = []
        for ship in (ships[opp] or []):
            if all((c[0], c[1]) in my_hit_coords for c in ship["cells"]):
                opp_sunk_ships.append(ship)
        revealed_opp_ships = ships[opp] if completed else opp_sunk_ships
    else:
        my_ships = None
        my_shots = []
        shots_against_me = []
        revealed_opp_ships = []

    return {
        "grid_size": state["grid_size"],
        "phase": state["phase"],
        "turn": state["turn"],
        "ready": {
            "X": ships["X"] is not None,
            "O": ships["O"] is not None,
        },
        "my_ships": my_ships,
        "my_shots": my_shots,
        "shots_against_me": shots_against_me,
        "opponent_sunk_ships": revealed_opp_ships,
        "total_ship_cells": TOTAL_SHIP_CELLS,
        "score_x": state.get("score_x", 0),
        "score_o": state.get("score_o", 0),
        "last_shot": state.get("last_shot"),
    }
