"""Retrieval: question -> the policy passages that answer it.

1. Embed the question (BGE-M3, worker thread).
2. Keyword search (Postgres full text) and vector search (pgvector HNSW), both limited
   to the company, active versions, and the employee's country + company-wide chunks.
3. Fuse the two ranked lists with Reciprocal Rank Fusion.
4. Rerank the top candidates with a cross-encoder (worker thread).
5. Keep the best few above a score threshold. Nothing above it = "not in the policies".
"""

import asyncio
import time
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import BadRequestError
from app.core.logging import get_logger
from app.core.ml import ModelRegistry
from app.db.models import Chunk, Document
from app.db.repositories import chunk_repo
from app.retrieval.hybrid import FusedHit, rrf_fuse
from app.retrieval.retriever import RetrievalResult, RetrievedChunk, select_reranked

log = get_logger(__name__)


def to_retrieved(chunk: Chunk, document: Document, hit: FusedHit) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk.id,
        document_id=document.id,
        doc_code=document.doc_code,
        title=document.title,
        version=document.version,
        section_no=chunk.section_no,
        section_title=chunk.section_title,
        heading_path=chunk.heading_path,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
        country=chunk.country,
        chunk_type=chunk.chunk_type,
        content=chunk.content,
        keyword_rank=hit.keyword_rank,
        vector_rank=hit.vector_rank,
        rrf_score=hit.rrf_score,
    )


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)


async def retrieve(
    session: AsyncSession,
    settings: Settings,
    models: ModelRegistry,
    *,
    company_id: uuid.UUID,
    country: str,
    query: str,
) -> RetrievalResult:
    query = " ".join(query.split())
    if not query:
        raise BadRequestError("The question is empty.")
    if len(query) > settings.max_query_chars:
        raise BadRequestError(f"The question is longer than {settings.max_query_chars} characters.")
    country = country.upper()
    timings: dict[str, float] = {}

    started = time.perf_counter()
    embedder = await models.embedder()
    embedding = await asyncio.to_thread(embedder.embed_query, query)
    timings["embed"] = _elapsed_ms(started)

    started = time.perf_counter()
    keyword_ids = await chunk_repo.keyword_search(
        session,
        company_id=company_id,
        country=country,
        query=query,
        limit=settings.keyword_top_k,
    )
    timings["keyword"] = _elapsed_ms(started)

    started = time.perf_counter()
    vector_ids = await chunk_repo.vector_search(
        session,
        company_id=company_id,
        country=country,
        embedding=embedding,
        limit=settings.vector_top_k,
        ef_search=settings.hnsw_ef_search,
    )
    timings["vector"] = _elapsed_ms(started)

    fused = rrf_fuse(keyword_ids, vector_ids, k=settings.rrf_k)[: settings.rerank_candidates]
    rows = await chunk_repo.get_with_documents(
        session, company_id=company_id, chunk_ids=[hit.chunk_id for hit in fused]
    )
    candidates = [to_retrieved(*rows[hit.chunk_id], hit) for hit in fused if hit.chunk_id in rows]
    # Reranking is seconds of CPU work: end the read-only transaction first so the DB
    # connection goes back to the pool instead of idling (the next query rebinds the tenant).
    await session.commit()

    started = time.perf_counter()
    reranker = await models.reranker()
    scores = await asyncio.to_thread(
        reranker.score, query, [candidate.rerank_text for candidate in candidates]
    )
    timings["rerank"] = _elapsed_ms(started)
    selected, scored = select_reranked(
        candidates, scores, threshold=settings.rerank_threshold, top_n=settings.rerank_top_n
    )

    log.info(
        "retrieval_done",
        country=country,
        keyword_hits=len(keyword_ids),
        vector_hits=len(vector_ids),
        candidates=len(candidates),
        selected=len(selected),
        top_score=round(scored[0].rerank_score or 0.0, 3) if scored else None,
        **{f"{stage}_ms": ms for stage, ms in timings.items()},
    )
    return RetrievalResult(
        query=query,
        country=country,
        chunks=selected,
        candidates=scored,
        keyword_ids=keyword_ids,
        vector_ids=vector_ids,
        timings_ms=timings,
    )
