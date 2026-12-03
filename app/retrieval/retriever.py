"""Retrieval results and the final selection step (rerank score threshold + top-n).

The orchestration (embed, filtered searches, fusion, rerank) lives in
`app/services/retrieval_service.py`; this module holds the pure parts.
"""

import uuid
from dataclasses import dataclass, field, replace


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    doc_code: str
    title: str
    version: str
    section_no: str | None
    section_title: str | None
    heading_path: str
    page_start: int | None
    page_end: int | None
    country: str | None
    chunk_type: str
    content: str
    keyword_rank: int | None
    vector_rank: int | None
    rrf_score: float
    rerank_score: float | None = None

    @property
    def rerank_text(self) -> str:
        """What the reranker reads: the same heading-path context the embedder saw."""
        return f"{self.heading_path}\n\n{self.content}" if self.heading_path else self.content


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    query: str
    country: str
    chunks: list[RetrievedChunk]  # final: reranked, above the threshold, best first
    candidates: list[RetrievedChunk]  # everything the reranker saw, best first
    # Diagnostics for evaluation and logs: each search's own ranking, and stage timings
    keyword_ids: list[uuid.UUID] = field(default_factory=list)
    vector_ids: list[uuid.UUID] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)

    @property
    def found(self) -> bool:
        """False means nothing relevant: the answer step must say so and point to HR."""
        return bool(self.chunks)


def select_reranked(
    candidates: list[RetrievedChunk], scores: list[float], *, threshold: float, top_n: int
) -> tuple[list[RetrievedChunk], list[RetrievedChunk]]:
    """Attach scores, order best first, keep the top_n at or above the threshold.

    Returns (selected, all scored candidates).
    """
    if len(scores) != len(candidates):
        raise ValueError(f"got {len(scores)} scores for {len(candidates)} candidates")
    scored = sorted(
        (replace(c, rerank_score=s) for c, s in zip(candidates, scores, strict=True)),
        key=lambda c: c.rerank_score or 0.0,
        reverse=True,
    )
    selected = [c for c in scored if (c.rerank_score or 0.0) >= threshold][:top_n]
    return selected, scored
