"""LLM layer: Groq HTTP provider (mocked transport), prompt building, reply validation."""

import json
from typing import Any

import httpx
import pytest

from app.core.config import Settings
from app.llm.base import LLMError, LLMMessage
from app.llm.fake_provider import FakeLLM
from app.llm.groq_provider import GroqProvider
from app.llm.prompting import PROMPT_VERSION, Passage, build_messages, parse_answer, system_prompt

MESSAGES = [LLMMessage("system", "rules"), LLMMessage("user", "question")]


def _settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "database_url": "postgresql+asyncpg://u:p@localhost:5432/db",
        "jwt_secret": "x" * 64,
        "groq_api_key": "gsk_test",
        "llm_provider": "groq",
        "llm_max_retries": 2,
        "llm_retry_backoff_seconds": 0,
        "demo_login_enabled": False,
    }
    return Settings(_env_file=None, **(values | overrides))


def _ok(text: str = '{"answerable": true}') -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "model": "llama-3.3-70b-versatile",
            "choices": [{"message": {"content": text}}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 30},
        },
    )


def _provider(handler: Any, **overrides: Any) -> GroqProvider:
    return GroqProvider(_settings(**overrides), transport=httpx.MockTransport(handler))


async def test_groq_sends_json_mode_request_and_parses_reply() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok('{"answerable": false}')

    provider = _provider(handler)
    completion = await provider.complete_json(MESSAGES)
    await provider.aclose()

    assert completion.text == '{"answerable": false}'
    assert (completion.tokens_in, completion.tokens_out) == (120, 30)
    request = seen[0]
    assert request.url.path.endswith("/chat/completions")
    assert request.headers["authorization"] == "Bearer gsk_test"
    body = json.loads(request.content)
    assert body["response_format"] == {"type": "json_object"}
    assert body["temperature"] == 0.0
    assert body["messages"] == [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "question"},
    ]


async def test_groq_retries_rate_limits_and_server_errors() -> None:
    replies = iter([httpx.Response(429, headers={"retry-after": "0"}), httpx.Response(503), _ok()])
    provider = _provider(lambda request: next(replies))
    assert (await provider.complete_json(MESSAGES)).text == '{"answerable": true}'


async def test_groq_gives_up_after_max_retries() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(LLMError, match="after 3 attempts"):
        await _provider(handler).complete_json(MESSAGES)
    assert calls == 3  # first try + 2 retries


async def test_groq_does_not_retry_client_errors() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(401)

    with pytest.raises(LLMError, match="401"):
        await _provider(handler).complete_json(MESSAGES)
    assert calls == 1


async def test_groq_rejects_unexpected_response_shape() -> None:
    with pytest.raises(LLMError, match="shape"):
        await _provider(lambda r: httpx.Response(200, json={"choices": []})).complete_json(MESSAGES)


def test_groq_needs_an_api_key() -> None:
    with pytest.raises(LLMError, match="GROQ_API_KEY"):
        GroqProvider(_settings(groq_api_key=""))


def test_prompt_is_versioned_and_contains_labelled_passages() -> None:
    messages = build_messages(
        "How many sick days?",
        [
            Passage("S1", "ZT-HR-002 Leave Policy v3.0 · §6.2 · United Kingdom", "10 days."),
            Passage("S2", "ZT-HR-001 Handbook v5.2 · company-wide", "Tell your manager."),
        ],
    )
    assert PROMPT_VERSION == "answer_v1"
    assert messages[0].content == system_prompt()
    assert "Reply with exactly one JSON object" in messages[0].content
    user = messages[1].content
    assert "[S1] ZT-HR-002 Leave Policy v3.0 · §6.2 · United Kingdom\n10 days." in user
    assert "[S2]" in user
    assert user.endswith("Employee question: How many sick days?")


def test_parse_answer_keeps_valid_citations_only() -> None:
    payload = parse_answer(
        '{"answerable": true, "answer": " 10 days. ", "citations": ["S2", "S9", "S2"]}',
        labels={"S1", "S2"},
    )
    assert payload.answerable
    assert payload.answer == "10 days."
    assert payload.citations == ["S2"]


@pytest.mark.parametrize(
    "reply",
    [
        '{"answerable": true, "answer": "10 days.", "citations": []}',  # uncited claim
        '{"answerable": true, "answer": "10 days.", "citations": ["S7"]}',  # invented label
        '{"answerable": true, "answer": "  ", "citations": ["S1"]}',  # empty answer
        '{"answerable": false, "answer": "guess", "citations": ["S1"]}',
    ],
)
def test_parse_answer_turns_unsupported_answers_into_not_found(reply: str) -> None:
    payload = parse_answer(reply, labels={"S1"})
    assert payload.answerable is False
    assert payload.citations == []


@pytest.mark.parametrize("reply", ["not json", "[]", '{"answer": "x"}'])
def test_parse_answer_rejects_malformed_replies(reply: str) -> None:
    with pytest.raises(LLMError):
        parse_answer(reply, labels={"S1"})


async def test_fake_llm_cites_the_first_passage() -> None:
    llm = FakeLLM()
    messages = build_messages(
        "q", [Passage("S1", "doc", "Ten days a year. More text."), Passage("S2", "doc", "x")]
    )
    reply = json.loads((await llm.complete_json(messages)).text)
    assert reply == {"answerable": True, "answer": "Ten days a year.", "citations": ["S1"]}
    assert llm.calls == [messages]
