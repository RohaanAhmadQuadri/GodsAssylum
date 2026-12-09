from __future__ import annotations

from typing import Any
from fastapi import HTTPException

FILES = "abcdefgh"
RANKS = "87654321"  # row 0 = rank 8, row 7 = rank 1


def _initial_board() -> list[list[str]]:
    return [
        ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
        ["bP"] * 8,
        [""] * 8,
        [""] * 8,
        [""] * 8,
        [""] * 8,
        ["wP"] * 8,
        ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"],
    ]


def _parse_sq(sq: str) -> tuple[int, int]:
    if not isinstance(sq, str) or len(sq) != 2 or sq[0] not in FILES or sq[1] not in RANKS:
        raise HTTPException(status_code=422, detail=f"Invalid square '{sq}'.")
    return RANKS.index(sq[1]), FILES.index(sq[0])


def _sq_name(r: int, c: int) -> str:
    return f"{FILES[c]}{RANKS[r]}"


def _in_bounds(r: int, c: int) -> bool:
    return 0 <= r < 8 and 0 <= c < 8


def _is_square_attacked(board: list[list[str]], tr: int, tc: int, by_color: str) -> bool:
    # Pawns
    pawn_dir = -1 if by_color == "w" else 1
    pr = tr - pawn_dir
    for dc in (-1, 1):
        pc = tc + dc
        if _in_bounds(pr, pc) and board[pr][pc] == f"{by_color}P":
            return True

    # Knights
    for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
        nr, nc = tr + dr, tc + dc
        if _in_bounds(nr, nc) and board[nr][nc] == f"{by_color}N":
            return True

    # King
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = tr + dr, tc + dc
            if _in_bounds(nr, nc) and board[nr][nc] == f"{by_color}K":
                return True

    # Orthogonal rays (Rook / Queen)
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nr, nc = tr + dr, tc + dc
        while _in_bounds(nr, nc):
            piece = board[nr][nc]
            if piece:
                if piece[0] == by_color and piece[1] in ("R", "Q"):
                    return True
                break
            nr += dr
            nc += dc

    # Diagonal rays (Bishop / Queen)
    for dr, dc in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        nr, nc = tr + dr, tc + dc
        while _in_bounds(nr, nc):
            piece = board[nr][nc]
            if piece:
                if piece[0] == by_color and piece[1] in ("B", "Q"):
                    return True
                break
            nr += dr
            nc += dc

    return False


def _find_king(board: list[list[str]], color: str) -> tuple[int, int] | None:
    target = f"{color}K"
    for r in range(8):
        for c in range(8):
            if board[r][c] == target:
                return r, c
    return None


def _in_check(board: list[list[str]], color: str) -> bool:
    king_pos = _find_king(board, color)
    if not king_pos:
        return False
    opp = "b" if color == "w" else "w"
    return _is_square_attacked(board, king_pos[0], king_pos[1], opp)


def _pseudo_moves(
    board: list[list[str]],
    r: int,
    c: int,
    castling: dict[str, bool],
    ep: str | None,
) -> list[tuple[int, int]]:
    piece = board[r][c]
    if not piece:
        return []
    color, kind = piece[0], piece[1]
    opp = "b" if color == "w" else "w"
    moves: list[tuple[int, int]] = []

    if kind == "P":
        step = -1 if color == "w" else 1
        start_row = 6 if color == "w" else 1
        if _in_bounds(r + step, c) and board[r + step][c] == "":
            moves.append((r + step, c))
            if r == start_row and board[r + 2 * step][c] == "":
                moves.append((r + 2 * step, c))
        for dc in (-1, 1):
            nr, nc = r + step, c + dc
            if not _in_bounds(nr, nc):
                continue
            if board[nr][nc] and board[nr][nc][0] == opp:
                moves.append((nr, nc))
            elif ep and _sq_name(nr, nc) == ep:
                moves.append((nr, nc))

    elif kind == "N":
        for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
            nr, nc = r + dr, c + dc
            if _in_bounds(nr, nc) and (not board[nr][nc] or board[nr][nc][0] == opp):
                moves.append((nr, nc))

    elif kind in ("B", "R", "Q"):
        rays = []
        if kind in ("B", "Q"):
            rays.extend([(1, 1), (1, -1), (-1, 1), (-1, -1)])
        if kind in ("R", "Q"):
            rays.extend([(1, 0), (-1, 0), (0, 1), (0, -1)])
        for dr, dc in rays:
            nr, nc = r + dr, c + dc
            while _in_bounds(nr, nc):
                target = board[nr][nc]
                if not target:
                    moves.append((nr, nc))
                else:
                    if target[0] == opp:
                        moves.append((nr, nc))
                    break
                nr += dr
                nc += dc

    elif kind == "K":
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if _in_bounds(nr, nc) and (not board[nr][nc] or board[nr][nc][0] == opp):
                    moves.append((nr, nc))

        home_row = 7 if color == "w" else 0
        if r == home_row and c == 4 and not _is_square_attacked(board, home_row, 4, opp):
            ks_key = "wK" if color == "w" else "bK"
            qs_key = "wQ" if color == "w" else "bQ"
            if (
                castling.get(ks_key)
                and board[home_row][5] == ""
                and board[home_row][6] == ""
                and board[home_row][7] == f"{color}R"
                and not _is_square_attacked(board, home_row, 5, opp)
                and not _is_square_attacked(board, home_row, 6, opp)
            ):
                moves.append((home_row, 6))
            if (
                castling.get(qs_key)
                and board[home_row][3] == ""
                and board[home_row][2] == ""
                and board[home_row][1] == ""
                and board[home_row][0] == f"{color}R"
                and not _is_square_attacked(board, home_row, 3, opp)
                and not _is_square_attacked(board, home_row, 2, opp)
            ):
                moves.append((home_row, 2))

    return moves


def _simulate(
    board: list[list[str]],
    fr: int,
    fc: int,
    tr: int,
    tc: int,
    ep: str | None,
    promotion: str = "Q",
) -> list[list[str]]:
    nb = [list(row) for row in board]
    piece = nb[fr][fc]
    color, kind = piece[0], piece[1]

    # En passant capture
    if kind == "P" and ep and _sq_name(tr, tc) == ep and nb[tr][tc] == "":
        nb[fr][tc] = ""

    # Castling rook move
    if kind == "K" and abs(tc - fc) == 2:
        if tc == 6:
            nb[fr][5] = nb[fr][7]
            nb[fr][7] = ""
        elif tc == 2:
            nb[fr][3] = nb[fr][0]
            nb[fr][0] = ""

    nb[tr][tc] = piece
    nb[fr][fc] = ""

    # Pawn promotion
    if kind == "P" and (tr == 0 or tr == 7):
        promo = promotion.upper() if promotion.upper() in ("Q", "R", "B", "N") else "Q"
        nb[tr][tc] = f"{color}{promo}"

    return nb


def _all_legal_moves(
    board: list[list[str]],
    color: str,
    castling: dict[str, bool],
    ep: str | None,
) -> dict[str, list[str]]:
    legal: dict[str, list[str]] = {}
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if not piece or piece[0] != color:
                continue
            dests: list[str] = []
            for tr, tc in _pseudo_moves(board, r, c, castling, ep):
                nb = _simulate(board, r, c, tr, tc, ep)
                if not _in_check(nb, color):
                    dests.append(_sq_name(tr, tc))
            if dests:
                legal[_sq_name(r, c)] = dests
    return legal


def initial_state() -> dict[str, Any]:
    board = _initial_board()
    castling = {"wK": True, "wQ": True, "bK": True, "bQ": True}
    legal = _all_legal_moves(board, "w", castling, None)
    return {
        "board": board,
        "turn_color": "w",
        "castling": castling,
        "en_passant": None,
        "in_check": False,
        "legal_moves": legal,
        "last_move": None,
        "captured": {"w": [], "b": []},
        "score_x": 0,
        "score_o": 0,
    }


def apply_move(
    state: dict[str, Any],
    role: str,
    move: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    expected_role = "X" if state["turn_color"] == "w" else "O"
    if role != expected_role:
        raise HTTPException(status_code=400, detail="It is not your turn.")

    from_sq = str(move.get("from", "")).strip().lower()
    to_sq = str(move.get("to", "")).strip().lower()
    promo = str(move.get("promotion", "q")).strip().upper()
    if promo not in ("Q", "R", "B", "N"):
        promo = "Q"

    fr, fc = _parse_sq(from_sq)
    tr, tc = _parse_sq(to_sq)

    legal = state.get("legal_moves", {})
    if from_sq not in legal or to_sq not in legal[from_sq]:
        raise HTTPException(status_code=400, detail="Illegal chess move.")

    board = [list(row) for row in state["board"]]
    piece = board[fr][fc]
    color, kind = piece[0], piece[1]
    opp_color = "b" if color == "w" else "w"
    castling = dict(state["castling"])
    ep = state.get("en_passant")
    captured = {
        "w": list(state["captured"]["w"]),
        "b": list(state["captured"]["b"]),
    }

    target = board[tr][tc]
    if target:
        captured[color].append(target)
    elif kind == "P" and ep and to_sq == ep:
        captured[color].append(board[fr][tc])

    new_board = _simulate(board, fr, fc, tr, tc, ep, promo)

    # Update castling rights
    if kind == "K":
        castling[f"{color}K"] = False
        castling[f"{color}Q"] = False
    elif kind == "R":
        if color == "w" and fr == 7 and fc == 7:
            castling["wK"] = False
        elif color == "w" and fr == 7 and fc == 0:
            castling["wQ"] = False
        elif color == "b" and fr == 0 and fc == 7:
            castling["bK"] = False
        elif color == "b" and fr == 0 and fc == 0:
            castling["bQ"] = False
    if tr == 7 and tc == 7:
        castling["wK"] = False
    elif tr == 7 and tc == 0:
        castling["wQ"] = False
    elif tr == 0 and tc == 7:
        castling["bK"] = False
    elif tr == 0 and tc == 0:
        castling["bQ"] = False

    # Update en passant square
    new_ep: str | None = None
    if kind == "P" and abs(tr - fr) == 2:
        new_ep = _sq_name((fr + tr) // 2, fc)

    opp_in_check = _in_check(new_board, opp_color)
    next_legal = _all_legal_moves(new_board, opp_color, castling, new_ep)

    completed = False
    winner_role: str | None = None
    is_draw = False
    score_x = int(state.get("score_x", 0))
    score_o = int(state.get("score_o", 0))

    if not next_legal:
        completed = True
        if opp_in_check:
            winner_role = role
            if role == "X":
                score_x = 1
            else:
                score_o = 1
        else:
            is_draw = True

    next_turn_role = "O" if role == "X" else "X"
    new_state = {
        "board": new_board,
        "turn_color": opp_color,
        "castling": castling,
        "en_passant": new_ep,
        "in_check": opp_in_check,
        "legal_moves": next_legal,
        "last_move": {"from": from_sq, "to": to_sq},
        "captured": captured,
        "score_x": score_x,
        "score_o": score_o,
    }

    return new_state, {
        "completed": completed,
        "winner_role": winner_role,
        "is_draw": is_draw,
        "next_turn": next_turn_role,
        "score_x": score_x,
        "score_o": score_o,
    }


def public_state(state: dict[str, Any], viewer_role: str | None) -> dict[str, Any]:
    return {
        "board": state["board"],
        "turn_color": state["turn_color"],
        "in_check": state["in_check"],
        "legal_moves": state["legal_moves"],
        "last_move": state["last_move"],
        "captured": state["captured"],
        "score_x": state.get("score_x", 0),
        "score_o": state.get("score_o", 0),
    }
