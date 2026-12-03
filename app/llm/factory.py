"""Picks the LLM provider from config. The only place providers are constructed."""

from app.core.config import Settings
from app.llm.base import LLMProvider
from app.llm.fake_provider import FakeLLM
from app.llm.groq_provider import GroqProvider


def create_llm(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "fake":
        return FakeLLM()
    return GroqProvider(settings)
