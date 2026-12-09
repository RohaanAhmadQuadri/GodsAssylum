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
