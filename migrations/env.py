"""Alembic environment (async).

Runs as the database owner role (DATABASE_MIGRATION_URL). The app itself connects
with the limited role, so it can read/write data but never change the schema.

Override the target database with:  alembic -x db_url=postgresql+asyncpg://... upgrade head
"""

import asyncio

from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

import app.db.models  # noqa: F401  # registers all models on Base.metadata
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import Base

target_metadata = Base.metadata


def _database_url() -> str:
    override = context.get_x_argument(as_dictionary=True).get("db_url")
    if override:
        return override
    settings = get_settings()
    secret = settings.database_migration_url or settings.database_url
    return secret.get_secret_value()


def _configure(**kwargs: object) -> None:
    context.configure(
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        **kwargs,  # type: ignore[arg-type]
    )


def run_migrations_offline() -> None:
    """Emit SQL to stdout instead of running it (alembic upgrade head --sql)."""
    _configure(url=_database_url(), literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def _run_sync(connection: Connection) -> None:
    _configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(_database_url())
    async with engine.connect() as connection:
        await connection.run_sync(_run_sync)
    await engine.dispose()


settings = get_settings()
configure_logging(level=settings.log_level, json_logs=settings.json_logs)

if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
