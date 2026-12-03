"""Deterministic LLM for tests and local runs without a key. No network.

It answers with the first sentence of the first passage and cites it, in the same JSON
shape the real prompt asks for. Records every call so tests can assert what was sent.
"""

import json
import re

from app.llm.base import LLMCompletion, LLMMessage

# Matches the passage blocks built by app/llm/prompting.py: "[S1] ... \n<text>"
_PASSAGE = re.compile(
    r"^\[(S\d+)\][^\n]*\n(.+?)(?=\n\n\[S\d+\]|\n\nEmployee question:|\Z)", re.MULTILINE | re.DOTALL
)


class FakeLLM:
    model_id = "fake/echo-first-passage"

    def __init__(self) -> None:
        self.calls: list[list[LLMMessage]] = []

    async def complete_json(self, messages: list[LLMMessage]) -> LLMCompletion:
        self.calls.append(messages)
        passages = _PASSAGE.findall(messages[-1].content)
        if passages:
            label, text = passages[0]
            first_sentence = text.strip().split(". ")[0].rstrip(".") + "."
            reply = {"answerable": True, "answer": first_sentence, "citations": [label]}
        else:
            reply = {"answerable": False, "answer": "", "citations": []}
        return LLMCompletion(
            text=json.dumps(reply), model=self.model_id, tokens_in=0, tokens_out=0, latency_ms=0.0
        )

    async def aclose(self) -> None:
        return None
