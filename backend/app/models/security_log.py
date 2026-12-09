from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class SecurityLog(Base):
    __tablename__ = "security_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)

    event_type: Mapped[str] = mapped_column(
        Enum(
            "login_success",
            "login_fail",
            "logout",
            "password_reset",
            "invitation_created",
            "invitation_used",
            "account_approved",
            "account_suspended",
            "admin_action",
            "recovery_code_used",
            "session_revoked",
            "suspicious_activity",
            name="security_event_type",
        ),
        nullable=False,
        index=True,
    )

    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    severity: Mapped[str] = mapped_column(
        Enum("info", "warning", "critical", name="log_severity"),
        nullable=False,
        default="info",
    )

    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now, index=True)

    # JSON-serialised dict for extra context (IP, UA, etc.) — never plaintext secrets
    extra_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationship
    user: Mapped["User | None"] = relationship(  # noqa: F821
        "User", back_populates="security_logs", foreign_keys=[user_id]
    )

    def __repr__(self) -> str:
        return f"<SecurityLog id={self.id!r} event_type={self.event_type!r}>"
