"""Policy Q&A: retrieve passages, ask the LLM for a cited answer, log the exchange.

- Nothing relevant retrieved -> the "contact HR" answer, and the LLM is not called.
- The LLM sees only the question and policy passages (never employee records).
- Its reply is validated JSON; citations must point at the passages it was given, and an
  answer without a valid citation is replaced by the "contact HR" answer.
"""

import time
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import get_logger
from app.core.ml import ModelRegistry
from app.core.principal import CurrentUser
from app.db.repositories import query_log_repo
from app.llm.base import LLMCompletion, LLMError, LLMProvider
from app.llm.prompting import PROMPT_VERSION, Passage, build_messages, parse_answer
from app.retrieval.retriever import RetrievedChunk
from app.services import retrieval_service

log = get_logger(__name__)

FALLBACK_ANSWER = (
    "I couldn't find this in your company's policies, so I can't answer it reliably. "
    "Please contact HR for help with this question."
)
_COUNTRY_NAMES = {"IN": "India", "GB": "United Kingdom", "AE": "UAE"}


@dataclass(frozen=True, slots=True)
class ChatResult:
    query_id: uuid.UUID
    answer: str
    found: bool
    country: str
    citations: list[RetrievedChunk]  # in footnote order


def _source(chunk: RetrievedChunk) -> str:
    parts = [f"{chunk.doc_code} {chunk.title} v{chunk.version}"]
    if chunk.section_no or chunk.section_title:
        parts.append(f"§{chunk.section_no or ''} {chunk.section_title or ''}".strip())
    parts.append(_COUNTRY_NAMES.get(chunk.country or "", chunk.country or "company-wide"))
    return " · ".join(parts)


async def ask(
    session: AsyncSession,
    settings: Settings,
    models: ModelRegistry,
    llm: LLMProvider,
    actor: CurrentUser,
    *,
    question: str,
    request_id: str | None,
) -> ChatResult:
    started = time.perf_counter()
    retrieval = await retrieval_service.retrieve(
        session,
        settings,
        models,
        company_id=actor.company_id,
        country=actor.country,
        query=question,
    )
    labelled = {f"S{i}": chunk for i, chunk in enumerate(retrieval.chunks, start=1)}

    completion: LLMCompletion | None = None
    answer, cited = FALLBACK_ANSWER, []
    if labelled:
        passages = [Passage(label, _source(c), c.content) for label, c in labelled.items()]
        try:
            completion = await llm.complete_json(build_messages(retrieval.query, passages))
            payload = parse_answer(completion.text, labels=set(labelled))
        except LLMError as exc:
            log.warning("llm_failed", error=str(exc), llm=llm.model_id)
            raise ServiceUnavailableError(
                "The answer service is busy right now. Please try again in a minute."
            ) from exc
        if payload.answerable:
            answer, cited = payload.answer, [labelled[label] for label in payload.citations]

    found = bool(cited)
    timings = {**retrieval.timings_ms, "total": round((time.perf_counter() - started) * 1000, 1)}
    if completion is not None:
        timings["llm"] = completion.latency_ms
    entry = await query_log_repo.create(
        session,
        company_id=actor.company_id,
        employee_id=actor.id,
        request_id=request_id,
        question=retrieval.query,
        route="policy",
        answer=answer,
        is_fallback=not found,
        citations=[{"chunk_id": str(c.chunk_id), "doc_code": c.doc_code} for c in cited],
        retrieved=[
            {
                "chunk_id": str(c.chunk_id),
                "rrf_score": round(c.rrf_score, 5),
                "rerank_score": round(c.rerank_score or 0.0, 4),
            }
            for c in retrieval.chunks
        ],
        llm_model=completion.model if completion else None,
        prompt_version=PROMPT_VERSION if completion else None,
        tokens_in=completion.tokens_in if completion else None,
        tokens_out=completion.tokens_out if completion else None,
        latency_ms=timings,
    )
    await session.commit()
    log.info(
        "chat_answered",
        query_id=str(entry.id),
        found=found,
        passages=len(labelled),
        cited=len(cited),
        llm_called=completion is not None,
        total_ms=timings["total"],
    )
    return ChatResult(
        query_id=entry.id, answer=answer, found=found, country=retrieval.country, citations=cited
    )
