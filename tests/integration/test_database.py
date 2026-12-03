"""Real Postgres checks: readiness and the app's database role."""

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.core.config import Settings
from app.db.session import create_engine

pytestmark = pytest.mark.integration


async def test_ready_when_database_is_up(client: AsyncClient) -> None:
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"database": "ok", "pgvector": "ok"},
    }


async def test_app_role_cannot_bypass_row_level_security(test_settings: Settings) -> None:
    engine = create_engine(test_settings)
    try:
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    text(
                        "SELECT current_database(), rolsuper, rolbypassrls "
                        "FROM pg_roles WHERE rolname = current_user"
                    )
                )
            ).one()
    finally:
        await engine.dispose()

    database, is_superuser, bypasses_rls = row
    assert database.endswith("_test")
    assert is_superuser is False
    assert bypasses_rls is False
