from __future__ import annotations

from app.games import (
    battleship,
    chess_engine,
    connect_four,
    reaction_time,
    rock_paper_scissors,
    word_guessing,
)

GAME_LABELS: dict[str, str] = {
    "tic_tac_toe": "Tic-Tac-Toe",
    "rock_paper_scissors": "Rock Paper Scissors",
    "connect_four": "Connect Four",
    "chess": "Chess",
    "battleship": "Battleship",
    "word_guessing": "Word Guessing",
    "reaction_time": "Reaction-Time Challenge",
}

GAME_ENGINES = {
    "rock_paper_scissors": rock_paper_scissors,
    "connect_four": connect_four,
    "chess": chess_engine,
    "battleship": battleship,
    "word_guessing": word_guessing,
    "reaction_time": reaction_time,
}
