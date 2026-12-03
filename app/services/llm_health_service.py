"""LLM health: one tiny real completion, cached, so the check can't burn the rate limit.

Proves the key, network and provider work end to end. Kept out of /ready on purpose:
platforms poll /ready constantly, and an LLM outage must not take the whole API
(uploads, search, documents) out of rotation.
"""

import asyncio
import json
import time
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Literal

from app.core.logging import get_logger
from app.llm.base import LLMError, LLMMessage, LLMProvider

log = get_logger(__name__)

LLMStatus = Literal["ok", "error", "not_configured"]

_PING = [
    LLMMessage("system", "You are a health check. Reply with one JSON object only."),
    LLMMessage("user", 'Reply with {"ok": true}'),
]


@dataclass(frozen=True, slots=True)
class LLMHealth:
    status: LLMStatus
    model: str | None
    latency_ms: float | None
    checked_at: datetime
    cached: bool = False
    error: str | None = None


class LLMHealthChecker:
    """Caches the last result for `cache_seconds`; concurrent callers share one call."""

    def __init__(self, *, cache_seconds: float) -> None:
        self._cache_seconds = cache_seconds
        self._last: LLMHealth | None = None
        self._last_at = 0.0
        self._lock = asyncio.Lock()

    async def check(self, llm: LLMProvider | None) -> LLMHealth:
        if llm is None:
            return LLMHealth(
                "not_configured", None, None, datetime.now(UTC), error="No API key set"
            )
        async with self._lock:
            if self._last is not None and time.monotonic() - self._last_at < self._cache_seconds:
                return replace(self._last, cached=True)
            self._last = await self._ping(llm)
            self._last_at = time.monotonic()
            return self._last

    @staticmethod
    async def _ping(llm: LLMProvider) -> LLMHealth:
        now = datetime.now(UTC)
        try:
            completion = await llm.complete_json(_PING)
            if not isinstance(json.loads(completion.text), dict):
                raise LLMError("reply was not a JSON object")
        except (LLMError, ValueError) as exc:
            log.warning("llm_health_failed", error=str(exc), llm=llm.model_id)
            return LLMHealth("error", llm.model_id, None, now, error=str(exc))
        return LLMHealth("ok", completion.model, completion.latency_ms, now)
