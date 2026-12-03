"""Every question asked: what was retrieved, the answer, timings and feedback."""

import uuid
from typing import Any, Final

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    Uuid,
    false,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDPkMixin, check_in

ROUTES: Final = ("policy", "personal_data", "out_of_scope")


class QueryLog(UUIDPkMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "query_logs"
    __table_args__ = (
        CheckConstraint(check_in("route", ROUTES), name="route"),
        CheckConstraint("feedback IS NULL OR feedback IN (-1, 0, 1)", name="feedback"),
        Index("ix_query_logs_company_id_created_at", "company_id", "created_at"),
    )

    employee_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("employees.id", ondelete="SET NULL")
    )
    request_id: Mapped[str | None] = mapped_column(String(64))
    question: Mapped[str] = mapped_column(Text)
    route: Mapped[str] = mapped_column(String(20))
    answer: Mapped[str | None] = mapped_column(Text)
    is_fallback: Mapped[bool] = mapped_column(Boolean, server_default=false())
    citations: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, server_default="[]")
    retrieved: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, server_default="[]")
    llm_model: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    tokens_in: Mapped[int | None] = mapped_column(Integer)
    tokens_out: Mapped[int | None] = mapped_column(Integer)
    latency_ms: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")
    feedback: Mapped[int | None] = mapped_column(SmallInteger)
    feedback_comment: Mapped[str | None] = mapped_column(Text)
