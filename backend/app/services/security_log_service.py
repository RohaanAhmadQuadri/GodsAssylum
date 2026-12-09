from __future__ import annotations

import json
from typing import Any, Optional

from sqlalchemy.orm import Session as DBSession

from app.models.security_log import SecurityLog


def log_event(
    db: DBSession,
    event_type: str,
    user_id: Optional[str] = None,
    description: str = "",
    severity: str = "info",
    extra_data: Optional[dict[str, Any]] = None,
) -> None:
    """
    Persist a security event to the database.
    extra_data is serialised to JSON text — never include passwords or raw tokens.
    """
    extra_json: Optional[str] = None
    if extra_data:
        try:
            extra_json = json.dumps(extra_data, default=str)
        except (TypeError, ValueError):
            extra_json = str(extra_data)

    log = SecurityLog(
        event_type=event_type,
        user_id=user_id,
        description=description,
        severity=severity,
        extra_data=extra_json,
    )
    db.add(log)
    db.commit()
