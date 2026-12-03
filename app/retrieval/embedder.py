"""Embedder interface, BGE-M3 implementation, and a deterministic fake for tests.

Embedding is CPU-bound and blocking: callers run it in a worker thread.
"""

import hashlib
import math
from typing import Protocol

from app.core.config import Settings
from app.db.models.chunk import EMBEDDING_DIM


class Embedder(Protocol):
    @property
    def model_id(self) -> str:
        """Model name + revision, stored on every chunk."""
        ...

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class BGEM3Embedder:
    """BAAI/bge-m3 dense vectors (1024-dim, normalised) via sentence-transformers."""

    def __init__(self, settings: Settings) -> None:
        from sentence_transformers import SentenceTransformer  # heavy import, load lazily

        self._model = SentenceTransformer(
            settings.embedding_model,
            revision=settings.embedding_model_revision,
            device=settings.model_device,
        )
        dim = self._model.get_sentence_embedding_dimension()
        if dim != EMBEDDING_DIM:
            raise RuntimeError(
                f"{settings.embedding_model} has dim {dim}, expected {EMBEDDING_DIM}"
            )
        self._batch_size = settings.embedding_batch_size
        self._model_id = f"{settings.embedding_model}@{settings.embedding_model_revision}"

    @property
    def model_id(self) -> str:
        return self._model_id

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts,
            batch_size=self._batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vectors]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class FakeEmbedder:
    """Deterministic pseudo-vectors from a hash of the words. No model download.

    Texts that share words get similar vectors, which is enough for pipeline and
    API tests (not for judging retrieval quality).
    """

    model_id = "fake-hash-embedder@v1"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIM
        for word in text.lower().split():
            digest = hashlib.sha256(word.encode()).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
            vector[index] += 1.0 if digest[4] % 2 else -1.0
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / norm for x in vector]


def create_embedder(settings: Settings) -> Embedder:
    if settings.embedder_backend == "fake":
        return FakeEmbedder()
    return BGEM3Embedder(settings)
