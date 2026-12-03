"""POST /api/v1/chat with the fake LLM: cited answers, the HR fallback, country scope,
what is sent to the LLM, failures, logging and tenant isolation."""

import json

import pytest
from fastapi import FastAPI
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.llm.base import LLMCompletion, LLMError, LLMMessage
from app.llm.fake_provider import FakeLLM
from app.services.chat_service import FALLBACK_ANSWER
from tests.integration.conftest import Account, invite_and_accept
from tests.integration.test_documents import make_docx, upload

pytestmark = pytest.mark.integration


async def ask(client: AsyncClient, account: Account, question: str) -> Response:
    return await client.post("/api/v1/chat", headers=account.headers, json={"question": question})


class ScriptedLLM:
    """Replies with a fixed text (or raises), recording calls."""

    model_id = "test/scripted"

    def __init__(self, reply: str | Exception) -> None:
        self.reply = reply
        self.calls = 0

    async def complete_json(self, messages: list[LLMMessage]) -> LLMCompletion:
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return LLMCompletion(self.reply, self.model_id, 10, 5, 1.0)

    async def aclose(self) -> None:
        return None


async def test_employee_gets_a_cited_answer_and_it_is_logged(
    client: AsyncClient, app: FastAPI, acme: Account, owner_engine: AsyncEngine
) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    worker = await invite_and_accept(client, acme, "worker@acme.example")

    response = await ask(client, worker, "How many working days of earned leave a year?")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["found"] is True
    assert body["country"] == "IN"
    assert body["answer"] != FALLBACK_ANSWER
    citation = body["citations"][0]
    assert citation["number"] == 1
    assert citation["doc_code"] == "AC-HR-002"
    assert citation["version"] == "3.0"
    assert citation["country"] in (None, "IN")
    assert citation["quote"]

    # Only policy text and the question reach the LLM: no employee details.
    llm: FakeLLM = app.state.llm
    assert len(llm.calls) == 1
    sent = "\n".join(m.content for m in llm.calls[0])
    assert "Employee question: How many working days of earned leave a year?" in sent
    assert "worker@acme.example" not in sent
    assert "AC-HR-002 Leave Policy v3.0" in sent

    async with owner_engine.connect() as conn:
        row = (
            await conn.execute(
                text(
                    "SELECT employee_id, is_fallback, prompt_version, llm_model, citations, "
                    "latency_ms FROM query_logs WHERE id = :id"
                ),
                {"id": body["query_id"]},
            )
        ).one()
    assert row.is_fallback is False
    assert row.prompt_version == "answer_v1"
    assert row.llm_model == FakeLLM.model_id
    assert row.citations[0]["chunk_id"] == citation["chunk_id"]
    assert {"embed", "keyword", "vector", "rerank", "llm", "total"} <= set(row.latency_ms)


async def test_question_not_in_policies_gets_hr_fallback_without_llm_call(
    client: AsyncClient, app: FastAPI, acme: Account, owner_engine: AsyncEngine
) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    response = await ask(client, acme, "quantum spaceship banana")
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "query_id": body["query_id"],
        "answer": FALLBACK_ANSWER,
        "found": False,
        "country": "IN",
        "citations": [],
    }
    assert app.state.llm.calls == []
    async with owner_engine.connect() as conn:
        row = (
            await conn.execute(
                text("SELECT is_fallback, llm_model FROM query_logs WHERE id = :id"),
                {"id": body["query_id"]},
            )
        ).one()
    assert (row.is_fallback, row.llm_model) == (True, None)


async def test_answers_use_the_employees_country(client: AsyncClient, acme: Account) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    uk_worker = await invite_and_accept(client, acme, "uk@acme.example", country="GB")

    body = (await ask(client, uk_worker, "How many days of annual leave do I get?")).json()
    assert body["country"] == "GB"
    assert body["found"] is True
    assert all(c["country"] in (None, "GB") for c in body["citations"])
    assert "18 working days" not in body["answer"]


async def test_uncited_llm_answer_becomes_the_hr_fallback(
    client: AsyncClient, app: FastAPI, acme: Account
) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    app.state.llm = ScriptedLLM(
        json.dumps({"answerable": True, "answer": "You get 99 days.", "citations": ["S42"]})
    )
    body = (await ask(client, acme, "earned leave working days")).json()
    assert body["found"] is False
    assert body["answer"] == FALLBACK_ANSWER
    assert body["citations"] == []


async def test_llm_failure_returns_503(client: AsyncClient, app: FastAPI, acme: Account) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    app.state.llm = ScriptedLLM(LLMError("Groq failed after 4 attempts (HTTP 503)"))
    response = await ask(client, acme, "earned leave working days")
    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"
    assert "Groq" not in response.json()["message"]  # provider details stay in the logs

    app.state.llm = ScriptedLLM("not json at all")
    assert (await ask(client, acme, "earned leave working days")).status_code == 503


async def test_chat_without_llm_configured_returns_503(
    client: AsyncClient, app: FastAPI, acme: Account
) -> None:
    app.state.llm = None
    response = await ask(client, acme, "earned leave")
    assert response.status_code == 503
    assert "not configured" in response.json()["message"]


async def test_chat_is_isolated_between_companies(
    client: AsyncClient, acme: Account, globex: Account
) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    body = (await ask(client, globex, "earned leave working days a year")).json()
    assert body["found"] is False
    assert body["citations"] == []


async def test_chat_validation_and_auth(client: AsyncClient, acme: Account) -> None:
    assert (await client.post("/api/v1/chat", json={"question": "hi"})).status_code == 401
    assert (await ask(client, acme, "")).status_code == 422
    assert (await ask(client, acme, "   ")).status_code == 400
    assert (await ask(client, acme, "x" * 501)).status_code == 400
