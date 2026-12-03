"""Policy documents: one row per uploaded file version."""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDPkMixin, check_in

DOCUMENT_STATUSES: Final = ("processing", "active", "superseded", "failed", "deleted")


class Document(UUIDPkMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        # Lets chunks reference (document_id, company_id) so a chunk can never
        # point at another company's document.
        UniqueConstraint("id", "company_id"),
        CheckConstraint(check_in("status", DOCUMENT_STATUSES), name="status"),
        # The database guarantees at most one active version per policy.
        Index(
            "uq_documents_one_active_version",
            "company_id",
            "doc_code",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        # Same file can't be uploaded twice (unless the earlier one was deleted/failed).
        Index(
            "uq_documents_company_id_file_hash_live",
            "company_id",
            "file_hash",
            unique=True,
            postgresql_where=text("status NOT IN ('deleted', 'failed')"),
        ),
        Index("ix_documents_company_id_status", "company_id", "status"),
    )

    doc_code: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(Text)
    version: Mapped[str] = mapped_column(String(32))
    version_key: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    status: Mapped[str] = mapped_column(String(20), server_default="processing")
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("documents.id", ondelete="SET NULL")
    )
    country_scope: Mapped[list[str]] = mapped_column(ARRAY(String(2)), server_default=text("'{}'"))
    effective_date: Mapped[date | None] = mapped_column(Date)
    file_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    file_size_bytes: Mapped[int] = mapped_column(BigInteger)
    file_hash: Mapped[str] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(Text)
    parsed_path: Mapped[str | None] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("employees.id", ondelete="SET NULL")
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
