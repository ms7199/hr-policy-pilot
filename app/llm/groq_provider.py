"""Groq chat completions over HTTP (OpenAI-compatible API), with timeouts and retries.

Uses httpx directly instead of a vendor SDK: one small, fully tested code path.
Retries: timeouts, connection errors, 429 and 5xx, with exponential backoff (honours
Retry-After). Other 4xx (bad key, bad request) fail at once.
"""

import asyncio
import time

import httpx

from app.core.config import Settings
from app.core.logging import get_logger
from app.llm.base import LLMCompletion, LLMError, LLMMessage

log = get_logger(__name__)

_RETRY_STATUS = frozenset({408, 409, 429, 500, 502, 503, 504})


class GroqProvider:
    def __init__(self, settings: Settings, *, transport: httpx.AsyncBaseTransport | None = None):
        if settings.groq_api_key is None:
            raise LLMError("GROQ_API_KEY is not set")
        self._model = settings.groq_model
        self._max_retries = settings.llm_max_retries
        self._backoff = settings.llm_retry_backoff_seconds
        self._max_backoff = settings.llm_max_backoff_seconds
        self._temperature = settings.llm_temperature
        self._max_tokens = settings.llm_max_output_tokens
        self._client = httpx.AsyncClient(
            base_url=settings.groq_base_url,
            headers={"Authorization": f"Bearer {settings.groq_api_key.get_secret_value()}"},
            timeout=httpx.Timeout(settings.llm_timeout_seconds),
            transport=transport,
        )

    @property
    def model_id(self) -> str:
        return f"groq/{self._model}"

    async def complete_json(self, messages: list[LLMMessage]) -> LLMCompletion:
        payload = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
            "response_format": {"type": "json_object"},
        }
        started = time.perf_counter()
        attempt = 0
        while True:
            attempt += 1
            retry_after: float | None = None
            try:
                response = await self._client.post("/chat/completions", json=payload)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                reason = type(exc).__name__
            else:
                if response.status_code == httpx.codes.OK:
                    return self._parse(response, started)
                if response.status_code not in _RETRY_STATUS:
                    raise LLMError(f"Groq returned {response.status_code}")
                reason = f"HTTP {response.status_code}"
                retry_after = _retry_after(response)

            if attempt > self._max_retries:
                raise LLMError(f"Groq failed after {attempt} attempts ({reason})")
            delay = min(retry_after or self._backoff * 2 ** (attempt - 1), self._max_backoff)
            log.warning("llm_retry", attempt=attempt, reason=reason, delay_s=delay)
            await asyncio.sleep(delay)

    def _parse(self, response: httpx.Response, started: float) -> LLMCompletion:
        try:
            body = response.json()
            text = body["choices"][0]["message"]["content"]
            usage = body.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError("Groq returned an unexpected response shape") from exc
        if not isinstance(text, str):
            raise LLMError("Groq returned no text")
        return LLMCompletion(
            text=text,
            model=str(body.get("model", self._model)),
            tokens_in=usage.get("prompt_tokens"),
            tokens_out=usage.get("completion_tokens"),
            latency_ms=round((time.perf_counter() - started) * 1000, 1),
        )

    async def aclose(self) -> None:
        await self._client.aclose()


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("retry-after")
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None
