"""LLM provider interface. Every LLM call in the app goes through this.

Providers return raw text plus usage; callers validate the JSON with Pydantic. Only the
question and retrieved policy passages may be sent: never employee records.
"""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True, slots=True)
class LLMMessage:
    role: Literal["system", "user"]
    content: str


@dataclass(frozen=True, slots=True)
class LLMCompletion:
    text: str
    model: str
    tokens_in: int | None
    tokens_out: int | None
    latency_ms: float


class LLMError(Exception):
    """The provider failed after retries (timeout, rate limit, server error, bad reply)."""


class LLMProvider(Protocol):
    @property
    def model_id(self) -> str: ...

    async def complete_json(self, messages: list[LLMMessage]) -> LLMCompletion:
        """Ask for a single JSON object as the reply."""
        ...

    async def aclose(self) -> None:
        """Release network resources (called at shutdown)."""
        ...
