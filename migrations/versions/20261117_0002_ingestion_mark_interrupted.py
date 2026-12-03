"""Startup recovery: fail ingestion jobs left unfinished by a crash or restart.

Revision ID: 7c3e9a1f2b40
Revises: 419370075b9d
Create Date: 2026-11-17 12:00:00+00:00
"""

from collections.abc import Sequence

from alembic import op
from sqlalchemy.engine import make_url

from app.core.config import get_settings

revision: str = "7c3e9a1f2b40"
down_revision: str | Sequence[str] | None = "419370075b9d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _app_role() -> str:
    username = make_url(get_settings().database_url.get_secret_value()).username
    if not username:
        raise RuntimeError("DATABASE_URL has no username")
    return '"' + username.replace('"', '""') + '"'


def upgrade() -> None:
    # Runs across all tenants (no tenant is known at startup), so SECURITY DEFINER.
    # It can only fail unfinished jobs; it can't read or return any tenant data.
    op.execute(
        """
        CREATE FUNCTION ingestion_mark_interrupted()
        RETURNS integer
        LANGUAGE plpgsql SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
        DECLARE
            affected integer;
        BEGIN
            WITH failed_jobs AS (
                UPDATE ingestion_jobs
                SET status = 'failed', finished_at = now(), updated_at = now(),
                    error_message =
                    'Processing was interrupted by a server restart. Please upload the file again.'
                WHERE status IN ('queued', 'running')
                RETURNING document_id
            )
            UPDATE documents d
            SET status = 'failed', updated_at = now()
            FROM failed_jobs f
            WHERE d.id = f.document_id AND d.status = 'processing';

            GET DIAGNOSTICS affected = ROW_COUNT;
            RETURN affected;
        END;
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION ingestion_mark_interrupted() FROM PUBLIC")
    op.execute(f"GRANT EXECUTE ON FUNCTION ingestion_mark_interrupted() TO {_app_role()}")


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS ingestion_mark_interrupted()")
