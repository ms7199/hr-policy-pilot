"""Builds the answer prompt from passages and validates the model's JSON reply.

Prompts are versioned files in `prompts/`; the version is stored with every answer so a
change in quality can be traced to a prompt change.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Final

from pydantic import BaseModel, Field, ValidationError

from app.llm.base import LLMError, LLMMessage

PROMPT_VERSION: Final = "answer_v1"
_PROMPTS_DIR: Final = Path(__file__).parent / "prompts"


@dataclass(frozen=True, slots=True)
class Passage:
    """One retrieved policy passage, as the model sees it. Policy text only."""

    label: str  # "S1", "S2", ...
    source: str  # e.g. "ZT-HR-002 Leave Policy v3.0 · §6.2 Sickness absence · United Kingdom"
    text: str


class AnswerPayload(BaseModel):
    """The JSON object the prompt asks for."""

    answerable: bool
    answer: str = Field(max_length=4000)
    citations: list[str] = Field(default_factory=list, max_length=20)


@cache
def system_prompt(version: str = PROMPT_VERSION) -> str:
    return (_PROMPTS_DIR / f"{version}.md").read_text(encoding="utf-8").strip()


def build_messages(question: str, passages: list[Passage]) -> list[LLMMessage]:
    blocks = "\n\n".join(f"[{p.label}] {p.source}\n{p.text.strip()}" for p in passages)
    user = f"Policy passages:\n\n{blocks}\n\nEmployee question: {question}"
    return [LLMMessage("system", system_prompt()), LLMMessage("user", user)]


def parse_answer(text: str, *, labels: set[str]) -> AnswerPayload:
    """Validate the reply. Unknown citation labels are dropped; an answer that cites
    nothing valid is treated as unanswerable (no uncited claims reach employees)."""
    try:
        payload = AnswerPayload.model_validate(json.loads(text))
    except (ValueError, ValidationError) as exc:
        raise LLMError("The model reply was not the expected JSON") from exc
    citations = list(dict.fromkeys(c for c in payload.citations if c in labels))
    if not payload.answerable or not payload.answer.strip() or not citations:
        return AnswerPayload(answerable=False, answer="", citations=[])
    return AnswerPayload(answerable=True, answer=payload.answer.strip(), citations=citations)
