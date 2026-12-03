"""SQLAlchemy ORM models. Importing this package registers every table on Base.metadata."""

from app.db.models.audit_log import AuditLog
from app.db.models.chunk import Chunk
from app.db.models.company import Company
from app.db.models.document import Document
from app.db.models.employee import Employee
from app.db.models.ingestion_job import IngestionJob
from app.db.models.invite import Invite
from app.db.models.query_log import QueryLog

__all__ = [
    "AuditLog",
    "Chunk",
    "Company",
    "Document",
    "Employee",
    "IngestionJob",
    "Invite",
    "QueryLog",
]

# Tables protected by Row-Level Security on company_id (companies uses its own id).
TENANT_TABLES: tuple[str, ...] = (
    "employees",
    "invites",
    "documents",
    "chunks",
    "ingestion_jobs",
    "query_logs",
    "audit_logs",
)
