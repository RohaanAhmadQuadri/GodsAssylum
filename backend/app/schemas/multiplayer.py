from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.chat import ChatSenderOut

MP_GAME_TYPE_LITERAL = Literal[
    "trivia",
    "quiz_battle",
    "word_guessing",
    "reaction",
    "general_knowledge",
    "custom",
]


class CustomQuestionIn(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=240)
    options: list[str] = Field(..., min_length=2, max_length=4)
    correct_index: int = Field(..., ge=0, le=3)

    @field_validator("options")
    @classmethod
    def check_options(cls, v: list[str]) -> list[str]:
        cleaned = [opt.strip() for opt in v if opt.strip()]
        if len(cleaned) < 2:
            raise ValueError("Each custom question must have at least 2 non-empty options.")
        return cleaned


class MultiplayerRoomCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=80)
    game_type: MP_GAME_TYPE_LITERAL = "trivia"
    max_players: int = Field(6, ge=2, le=12)
    total_rounds: int = Field(5, ge=1, le=10)
    round_duration_seconds: int = Field(20, ge=10, le=60)
    custom_questions: Optional[list[CustomQuestionIn]] = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Room title must be at least 2 characters.")
        return cleaned


class MultiplayerJoinRequest(BaseModel):
    room_code: str = Field(..., min_length=4, max_length=12)

    @field_validator("room_code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()


class MultiplayerSubmitRequest(BaseModel):
    answer_index: Optional[int] = Field(None, ge=0, le=3)
    guess: Optional[str] = Field(None, min_length=5, max_length=5)
    action: Optional[str] = Field(None, max_length=32)


class MultiplayerPlayerOut(BaseModel):
    user_id: str
    user: ChatSenderOut
    score: int
    is_ready: bool
    joined_at: datetime


class MultiplayerRoomOut(BaseModel):
    id: str
    room_code: str
    title: str
    game_type: str
    host_id: str
    host: ChatSenderOut
    max_players: int
    total_rounds: int
    round_duration_seconds: int
    status: str
    current_round: int
    winner_id: Optional[str] = None
    winner: Optional[ChatSenderOut] = None
    players: list[MultiplayerPlayerOut]
    game_state: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
