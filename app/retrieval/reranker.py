"""Reranker interface, BGE cross-encoder implementation, and a deterministic fake for tests.

A cross-encoder reads the question and a passage together, so it judges relevance far
better than vector similarity alone. It is slow, so it only sees the fused top candidates.
Scoring is CPU-bound and blocking: callers run it in a worker thread.
"""

import re
from typing import Protocol

from app.core.config import Settings

_WORD = re.compile(r"[a-z0-9]+")


class Reranker(Protocol):
    @property
    def model_id(self) -> str:
        """Model name + revision, for logs and query records."""
        ...

    def score(self, query: str, passages: list[str]) -> list[float]:
        """Relevance of each passage to the query, 0-1 (higher is better)."""
        ...


class BGEReranker:
    """BAAI/bge-reranker-v2-m3 via sentence-transformers; sigmoid scores in 0-1."""

    def __init__(self, settings: Settings) -> None:
        import torch  # heavy imports, load lazily
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(
            settings.reranker_model,
            revision=settings.reranker_model_revision,
            device=settings.model_device,
            max_length=settings.reranker_max_tokens,
            activation_fn=torch.nn.Sigmoid(),
        )
        self._batch_size = settings.reranker_batch_size
        self._model_id = f"{settings.reranker_model}@{settings.reranker_model_revision}"

    @property
    def model_id(self) -> str:
        return self._model_id

    def score(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        scores = self._model.predict(
            [(query, passage) for passage in passages],
            batch_size=self._batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return [float(s) for s in scores]


class FakeReranker:
    """Share of the query's words found in the passage. No model download.

    Enough to test ordering and the score threshold, not to judge retrieval quality.
    """

    model_id = "fake-overlap-reranker@v1"

    def score(self, query: str, passages: list[str]) -> list[float]:
        query_words = set(_WORD.findall(query.lower()))
        if not query_words:
            return [0.0 for _ in passages]
        return [
            len(query_words & set(_WORD.findall(passage.lower()))) / len(query_words)
            for passage in passages
        ]


def create_reranker(settings: Settings) -> Reranker:
    if settings.reranker_backend == "fake":
        return FakeReranker()
    return BGEReranker(settings)
