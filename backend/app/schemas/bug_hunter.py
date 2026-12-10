from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

BHDifficulty = Literal["Any", "Easy", "Medium", "Hard"]
BHLanguage = Literal["python", "javascript", "java", "cpp"]


class BugHunterStartSoloRequest(BaseModel):
    difficulty: BHDifficulty = "Any"
    category: str = Field(default="Any", max_length=64)
    language: BHLanguage = "python"
    challenge_id: str | None = Field(default=None, max_length=36)


class BugHunterCodeRequest(BaseModel):
    language: BHLanguage
    code: str = Field(..., min_length=1, max_length=30000)


class BugDuelChallengeRequest(BaseModel):
    opponent_id: str = Field(..., min_length=1, max_length=36)
    difficulty: BHDifficulty = "Easy"
    category: str = Field(default="Any", max_length=64)
    language: BHLanguage = "python"
    duration_seconds: int = Field(default=300, ge=120, le=1800)


class BugDuelQueueRequest(BaseModel):
    difficulty: BHDifficulty = "Any"
    category: str = Field(default="Any", max_length=64)
    language: BHLanguage = "python"


class BugBlitzStartRequest(BaseModel):
    language: BHLanguage = "python"
    opponent_id: str | None = Field(default=None, max_length=36)
    duration_seconds: int = Field(default=240, ge=60, le=900)


class BugBossStartRequest(BaseModel):
    language: BHLanguage = "python"
    difficulty: BHDifficulty = "Any"
    opponent_id: str | None = Field(default=None, max_length=36)
    duration_seconds: int = Field(default=600, ge=180, le=1800)


class BugDailySubmitRequest(BaseModel):
    language: BHLanguage
    code: str = Field(..., min_length=1, max_length=30000)
    elapsed_seconds: int = Field(default=30, ge=1, le=3600)
