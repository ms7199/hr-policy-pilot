"""Health endpoint, request IDs and the standard error format (no database needed)."""

import re

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import BaseModel, SecretStr

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.main import create_app
from tests.utils import lifespan_client

HEX_ID = re.compile(r"^[0-9a-f]{32}$")


@pytest.fixture
def app(test_settings: Settings) -> FastAPI:
    """App with a few extra routes that raise errors on purpose."""
    application = create_app(test_settings)

    class Item(BaseModel):
        quantity: int

    @application.get("/_test/not-found")
    async def raise_not_found() -> None:
        raise NotFoundError("Policy not found.", details={"doc_code": "ZT-HR-999"})

    @application.post("/_test/validate")
    async def validate(item: Item) -> Item:
        return item

    @application.get("/_test/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal detail")

    return application


async def test_health_ok_and_has_generated_request_id(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert HEX_ID.match(response.headers["X-Request-ID"])


async def test_safe_incoming_request_id_is_kept(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


async def test_unsafe_incoming_request_id_is_replaced(client: AsyncClient) -> None:
    response = await client.get("/health", headers={"X-Request-ID": "<script>"})
    assert HEX_ID.match(response.headers["X-Request-ID"])


async def test_unknown_route_uses_error_format(client: AsyncClient) -> None:
    response = await client.get("/does-not-exist")
    body = response.json()
    assert response.status_code == 404
    assert body["code"] == "not_found"
    assert body["request_id"] == response.headers["X-Request-ID"]


async def test_app_error_uses_error_format(client: AsyncClient) -> None:
    response = await client.get("/_test/not-found")
    assert response.status_code == 404
    assert response.json() == {
        "code": "not_found",
        "message": "Policy not found.",
        "request_id": response.headers["X-Request-ID"],
        "details": {"doc_code": "ZT-HR-999"},
    }


async def test_validation_error_does_not_echo_input(client: AsyncClient) -> None:
    response = await client.post("/_test/validate", json={"quantity": "my-password"})
    body = response.json()
    assert response.status_code == 422
    assert body["code"] == "validation_error"
    assert "my-password" not in response.text


async def test_unhandled_error_hides_details(client_no_raise: AsyncClient) -> None:
    response = await client_no_raise.get("/_test/crash")
    body = response.json()
    assert response.status_code == 500
    assert body["code"] == "internal_error"
    assert "secret internal detail" not in response.text
    assert body["request_id"] == response.headers["X-Request-ID"]


async def test_ready_reports_unavailable_database(test_settings: Settings) -> None:
    unreachable = test_settings.model_copy(
        update={
            "database_url": SecretStr("postgresql+asyncpg://u:p@127.0.0.1:1/nope_test"),
            "db_connect_timeout_seconds": 2.0,
        }
    )
    async with lifespan_client(create_app(unreachable)) as client:
        response = await client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {
            "status": "not_ready",
            "checks": {"database": "error", "pgvector": "error"},
        }


async def test_cors_allows_the_methods_the_web_app_uses(test_settings: Settings) -> None:
    settings = test_settings.model_copy(update={"cors_origins": ["http://web.test"]})
    async with lifespan_client(create_app(settings)) as client:
        for method in ("GET", "POST", "PATCH", "DELETE"):
            response = await client.options(
                "/api/v1/employees/00000000-0000-0000-0000-000000000000",
                headers={
                    "Origin": "http://web.test",
                    "Access-Control-Request-Method": method,
                    "Access-Control-Request-Headers": "authorization,content-type",
                },
            )
            assert response.status_code == 200, method
            assert method in response.headers["access-control-allow-methods"]
