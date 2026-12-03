"""Company A must never see or change company B's data: through the API, and in the
database itself (Row-Level Security), even if application code forgets a filter."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from app.core.config import Settings
from app.db.models import Employee
from app.db.session import create_engine, create_session_factory
from app.db.tenant import bind_company
from tests.integration.conftest import Account, invite_and_accept

pytestmark = pytest.mark.integration


async def test_api_never_shows_another_companys_employees(
    client: AsyncClient, acme: Account, globex: Account
) -> None:
    globex_worker = await invite_and_accept(client, globex, "worker@globex.example", country="GB")

    acme_list = (await client.get("/api/v1/employees", headers=acme.headers)).json()
    assert {e["email"] for e in acme_list["items"]} == {"hr@acme.example"}

    # Guessing another company's IDs gets "not found", not "forbidden" (no existence leak).
    for method, body in [("GET", None), ("PATCH", {"status": "disabled"})]:
        response = await client.request(
            method,
            f"/api/v1/employees/{globex_worker.employee_id}",
            headers=acme.headers,
            json=body,
        )
        assert response.status_code == 404, method
    reissue = await client.post(
        f"/api/v1/employees/{globex_worker.employee_id}/invite", headers=acme.headers
    )
    assert reissue.status_code == 404

    # Globex's worker is untouched.
    assert (await client.get("/api/v1/auth/me", headers=globex_worker.headers)).status_code == 200


async def test_row_level_security_in_the_database(
    test_settings: Settings, acme: Account, globex: Account
) -> None:
    """Queries with NO company filter, as the app's DB role."""
    engine = create_engine(test_settings)
    factory = create_session_factory(engine)
    try:
        async with factory() as unbound:
            rows = (await unbound.execute(select(Employee))).scalars().all()
            assert rows == [], "a session without a tenant must see nothing"

        async with factory() as session:
            await bind_company(session, uuid.UUID(acme.company_id))
            emails = (await session.execute(select(Employee.email))).scalars().all()
            assert emails == ["hr@acme.example"]

            # Tenant survives a commit (re-applied on every new transaction).
            await session.commit()
            emails = (await session.execute(select(Employee.email))).scalars().all()
            assert emails == ["hr@acme.example"]

            # Writing a row for another company is blocked by the policy's WITH CHECK.
            with pytest.raises(DBAPIError, match="row-level security"):
                await session.execute(
                    text(
                        "INSERT INTO employees (company_id, email, full_name, country) "
                        "VALUES (:cid, 'sneaky@globex.example', 'Sneaky', 'GB')"
                    ),
                    {"cid": globex.company_id},
                )
            await session.rollback()
    finally:
        await engine.dispose()


async def test_app_role_cannot_change_the_schema(
    test_settings: Settings, migrated_db: None
) -> None:
    engine = create_engine(test_settings)
    try:
        async with engine.connect() as conn:
            with pytest.raises(DBAPIError, match=r"must be owner|permission denied"):
                await conn.execute(text("ALTER TABLE employees DISABLE ROW LEVEL SECURITY"))
    finally:
        await engine.dispose()
