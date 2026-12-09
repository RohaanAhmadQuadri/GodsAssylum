from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

GolfDifficulty = Literal["Any", "Easy", "Medium", "Hard"]
GolfLanguage = Literal["python", "javascript", "java", "cpp"]


class CodeGolfChallengeRequest(BaseModel):
    opponent_id: str = Field(..., min_length=1, max_length=36)
    difficulty: GolfDifficulty = "Easy"
    topic: str = Field(default="Any", max_length=64)
    duration_seconds: int = Field(default=300, ge=120, le=1800)


class CodeGolfSoloRequest(BaseModel):
    difficulty: GolfDifficulty = "Any"
    topic: str = Field(default="Any", max_length=64)
    problem_id: str | None = Field(default=None, max_length=36)


class CodeGolfSubmitRequest(BaseModel):
    language: GolfLanguage
    code: str = Field(..., min_length=1, max_length=30000)
