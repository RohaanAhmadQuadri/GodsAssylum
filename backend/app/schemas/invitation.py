from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class InvitationCreate(BaseModel):
    expires_hours: int = 72  # default: 3 days


class InvitationOut(BaseModel):
    id: str
    token: str
    created_by_id: str
    used_by_id: Optional[str]
    status: str
    expires_at: datetime
    created_at: datetime
    used_at: Optional[datetime]

    model_config = {"from_attributes": True}
