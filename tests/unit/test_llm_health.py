"""GET /health/llm: real ping through the provider, cached, separate from /ready."""

import pytest
from fastapi import FastAPI

from app.core.config import Settings
from app.llm.base import LLMCompletion, LLMError, LLMMessage
from app.main import create_app
from tests.utils import lifespan_client


class CountingLLM:
    model_id = "test/counting"

    def __init__(self, reply: str | Exception = '{"ok": true}') -> None:
        self.reply = reply
        self.calls = 0

    async def complete_json(self, messages: list[LLMMessage]) -> LLMCompletion:
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return LLMCompletion(self.reply, "llama-test", 5, 3, 12.5)

    async def aclose(self) -> None:
        return None


@pytest.fixture
def app(test_settings: Settings) -> FastAPI:
    return create_app(test_settings.model_copy(update={"llm_health_cache_seconds": 60.0}))


async def test_llm_health_ok_and_cached(app: FastAPI) -> None:
    async with lifespan_client(app) as client:
        llm = CountingLLM()
        app.state.llm = llm
        first = await client.get("/health/llm")
        assert first.status_code == 200
        body = first.json()
        assert body["status"] == "ok"
        assert body["model"] == "llama-test"
        assert body["latency_ms"] == 12.5
        assert body["cached"] is False

        second = await client.get("/health/llm")
        assert second.json()["cached"] is True
        assert llm.calls == 1  # the cache stops repeated checks from calling the LLM


@pytest.mark.parametrize(
    ("reply", "error"),
    [(LLMError("Groq returned 401"), "Groq returned 401"), ("not json", "Expecting value")],
)
async def test_llm_health_reports_failures(
    app: FastAPI, reply: str | Exception, error: str
) -> None:
    async with lifespan_client(app) as client:
        app.state.llm = CountingLLM(reply)
        response = await client.get("/health/llm")
        assert response.status_code == 503
        assert response.json()["status"] == "error"
        assert error in response.json()["error"]


async def test_llm_health_without_key(app: FastAPI) -> None:
    async with lifespan_client(app) as client:
        app.state.llm = None
        response = await client.get("/health/llm")
        assert response.status_code == 503
        assert response.json()["status"] == "not_configured"


async def test_fake_llm_counts_as_healthy(test_settings: Settings) -> None:
    async with lifespan_client(create_app(test_settings)) as client:
        assert (await client.get("/health/llm")).json()["status"] == "ok"


async def test_ready_does_not_depend_on_the_llm(app: FastAPI) -> None:
    async with lifespan_client(app) as client:
        app.state.llm = CountingLLM(LLMError("down"))
        assert "llm" not in (await client.get("/ready")).json()["checks"]
