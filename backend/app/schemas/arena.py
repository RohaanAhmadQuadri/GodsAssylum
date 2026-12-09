from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.chat import ChatSenderOut

GAME_TYPE_LITERAL = Literal[
    "tic_tac_toe",
    "rock_paper_scissors",
    "connect_four",
    "chess",
    "battleship",
    "word_guessing",
    "reaction_time",
]


class ArenaChallengeCreate(BaseModel):
    opponent_id: str = Field(..., min_length=1, max_length=36)
    game_type: GAME_TYPE_LITERAL = "tic_tac_toe"


class ArenaMoveRequest(BaseModel):
    position: Optional[int] = Field(None, ge=0, le=8)
    move: Optional[dict[str, Any]] = None


class ArenaMatchOut(BaseModel):
    id: str
    game_type: str
    challenger_id: str
    opponent_id: str
    player_x_id: str
    player_o_id: str
    challenger: ChatSenderOut
    opponent: ChatSenderOut
    player_x: ChatSenderOut
    player_o: ChatSenderOut
    board: list[str]
    current_turn: str
    status: str
    winner_id: Optional[str] = None
    is_draw: bool = False
    winning_line: Optional[list[int]] = None
    moves_count: int = 0
    game_state: dict[str, Any] = Field(default_factory=dict)
    score_x: int = 0
    score_o: int = 0
    duration_seconds: Optional[int] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
