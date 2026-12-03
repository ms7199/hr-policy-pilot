"""Reciprocal Rank Fusion of keyword and vector results.

RRF combines ranked lists without comparing their raw scores (ts_rank and cosine
distance are on different scales): each list adds 1 / (k + rank) for every item in it.
Items found by both searches rise to the top.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FusedHit:
    chunk_id: uuid.UUID
    rrf_score: float
    keyword_rank: int | None  # 1-based; None = not found by keyword search
    vector_rank: int | None  # 1-based; None = not found by vector search


def rrf_fuse(
    keyword_ids: Sequence[uuid.UUID], vector_ids: Sequence[uuid.UUID], *, k: int
) -> list[FusedHit]:
    """Fuse two best-first id lists; returns every id once, best first."""
    keyword_rank = {chunk_id: rank for rank, chunk_id in enumerate(keyword_ids, start=1)}
    vector_rank = {chunk_id: rank for rank, chunk_id in enumerate(vector_ids, start=1)}
    hits = []
    for chunk_id in dict.fromkeys([*keyword_ids, *vector_ids]):  # keeps first-seen order
        kw, vec = keyword_rank.get(chunk_id), vector_rank.get(chunk_id)
        score = (1 / (k + kw) if kw else 0.0) + (1 / (k + vec) if vec else 0.0)
        hits.append(FusedHit(chunk_id, score, kw, vec))
    # Stable sort: ties keep keyword-first order, so results are deterministic.
    return sorted(hits, key=lambda hit: hit.rrf_score, reverse=True)
