"""Shared pytest fixtures.

Tests run inside the api container (`make test`). Integration tests use the
`<db>_test` database on the same Postgres server; the dev database is never touched.
"""

import tempfile
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings
from app.core.ml import ModelRegistry
from app.main import create_app
from tests.utils import lifespan_client


def _to_test_database(url: str) -> str:
    parsed = make_url(url)
    database = parsed.database or ""
    if not database.endswith("_test"):
        parsed = parsed.set(database=f"{database}_test")
    rendered = parsed.render_as_string(hide_password=False)
    assert make_url(rendered).database.endswith("_test"), "refusing to test on a non-test DB"  # type: ignore[union-attr]
    return rendered


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    base = get_settings()
    migration_url = base.database_migration_url or base.database_url
    return base.model_copy(
        update={
            "app_env": "test",
            "llm_provider": "fake",
            "rate_limit_enabled": False,
            "embedder_backend": "fake",
            "reranker_backend": "fake",
            "preload_models": False,
            # uploaded test files go to a throwaway folder, not ./storage
            "local_storage_path": tempfile.mkdtemp(prefix="policypilot-test-storage-"),
            "database_url": SecretStr(_to_test_database(base.database_url.get_secret_value())),
            "database_migration_url": SecretStr(
                _to_test_database(migration_url.get_secret_value())
            ),
        }
    )


@pytest.fixture(scope="session")
def models(test_settings: Settings) -> ModelRegistry:
    """One registry for the whole run: the Docling parser loads once, not per test."""
    return ModelRegistry(test_settings)


@pytest.fixture
def app(test_settings: Settings, models: ModelRegistry) -> FastAPI:
    return create_app(test_settings, models=models)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with lifespan_client(app) as c:
        yield c


@pytest.fixture
async def client_no_raise(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """Client that returns 500 responses instead of re-raising server errors."""
    async with lifespan_client(app, raise_app_exceptions=False) as c:
        yield c
