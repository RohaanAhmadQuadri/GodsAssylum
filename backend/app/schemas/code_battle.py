from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class CodeBattleQueueRequest(BaseModel):
    difficulty: str = Field("Any", pattern="^(Any|Easy|Medium|Hard)$")
    topic: str = Field("Any", max_length=64)
    language: str = Field("python", pattern="^(python|javascript|java|cpp)$")


class CodeBattleSoloRequest(BaseModel):
    difficulty: str = Field("Any", pattern="^(Any|Easy|Medium|Hard)$")
    topic: str = Field("Any", max_length=64)
    problem_id: Optional[str] = Field(None, max_length=36)


class CodeBattleChallengeRequest(BaseModel):
    opponent_id: str = Field(..., min_length=1, max_length=36)
    difficulty: str = Field("Easy", pattern="^(Any|Easy|Medium|Hard)$")
    topic: str = Field("Any", max_length=64)
    duration_seconds: int = Field(900, ge=180, le=3600)


class CodeBattleRunRequest(BaseModel):
    language: str = Field(..., pattern="^(python|javascript|java|cpp)$")
    code: str = Field(..., min_length=1, max_length=65536)
    custom_input: Optional[list[Any]] = None


class CodeBattleSubmitRequest(BaseModel):
    language: str = Field(..., pattern="^(python|javascript|java|cpp)$")
    code: str = Field(..., min_length=1, max_length=65536)


class LeetCodeProfileUpdate(BaseModel):
    leetcode_username: Optional[str] = Field(None, max_length=64)
    preferred_language: Optional[str] = Field(None, pattern="^(python|javascript|java|cpp)$")


class CodeSubmissionOut(BaseModel):
    id: str
    match_id: str
    user_id: str
    language: str
    is_submit: bool
    verdict: str
    passed_count: int
    total_count: int
    runtime_ms: int
    memory_kb: int
    error_output: Optional[str] = None
    created_at: datetime
