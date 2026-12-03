"""Integration fixtures: a migrated test database, wiped between tests, plus API helpers."""

import argparse
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import Settings
from app.db.models import TENANT_TABLES

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "Correct-Horse-9"


def _alembic_config(db_url: str) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.cmd_opts = argparse.Namespace(x=[f"db_url={db_url}"])
    return config


@pytest.fixture(scope="session")
def migrated_db(test_settings: Settings) -> None:
    """Rebuild the test schema from migrations once per run (also proves downgrade works)."""
    assert test_settings.database_migration_url is not None
    config = _alembic_config(test_settings.database_migration_url.get_secret_value())
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture
async def owner_engine(test_settings: Settings, migrated_db: None) -> AsyncIterator[AsyncEngine]:
    """Owner-role connection for test setup/cleanup only (bypasses RLS)."""
    assert test_settings.database_migration_url is not None
    engine = create_async_engine(test_settings.database_migration_url.get_secret_value())
    yield engine
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _clean_db(owner_engine: AsyncEngine) -> AsyncIterator[None]:
    yield
    tables = ", ".join(("companies", *TENANT_TABLES))
    async with owner_engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} CASCADE"))


# ---------------------------------------------------------------------- API helpers
@dataclass
class Account:
    token: str
    email: str
    company_id: str
    employee_id: str

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


async def signup(client: AsyncClient, company: str, email: str, country: str = "IN") -> Account:
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "company_name": company,
            "full_name": f"Admin of {company}",
            "email": email,
            "password": PASSWORD,
            "country": country,
        },
    )
    assert response.status_code == 201, response.text
    token = response.json()["access_token"]
    me = (await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})).json()
    return Account(token, email, me["company"]["id"], me["id"])


async def invite_and_accept(
    client: AsyncClient, admin: Account, email: str, *, role: str = "employee", country: str = "IN"
) -> Account:
    response = await client.post(
        "/api/v1/employees/invite",
        headers=admin.headers,
        json={"email": email, "full_name": email.split("@")[0], "country": country, "role": role},
    )
    assert response.status_code == 201, response.text
    token = response.json()["invite"]["invite_url"].split("token=")[1]
    accepted = await client.post(
        "/api/v1/auth/accept-invite", json={"token": token, "password": PASSWORD}
    )
    assert accepted.status_code == 200, accepted.text
    access = accepted.json()["access_token"]
    me = (await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})).json()
    return Account(access, email, me["company"]["id"], me["id"])


@pytest.fixture
async def acme(client: AsyncClient) -> Account:
    return await signup(client, "Acme Corp", "hr@acme.example")


@pytest.fixture
async def globex(client: AsyncClient) -> Account:
    return await signup(client, "Globex Ltd", "hr@globex.example", country="GB")
