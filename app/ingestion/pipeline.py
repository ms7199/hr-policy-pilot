"""Pure pipeline steps between parsing and embedding (no I/O, easy to test)."""

import hashlib
from typing import Any

from app.ingestion.chunker import chunk_document
from app.ingestion.enricher import enrich
from app.ingestion.types import ChunkDraft, ParsedDocument


def prepare_chunks(parsed: ParsedDocument, *, title: str, max_words: int) -> list[ChunkDraft]:
    """parse result -> section-aware chunks with country tags."""
    return enrich(chunk_document(parsed, title=title, max_words=max_words))


def chunk_rows(
    drafts: list[ChunkDraft],
    vectors: list[list[float]],
    *,
    embedding_model: str,
    chunker_version: str,
) -> list[dict[str, Any]]:
    """Combine drafts and their vectors into rows for the chunks table."""
    if len(drafts) != len(vectors):
        raise ValueError("Each chunk needs exactly one embedding")
    return [
        {
            "chunk_index": d.chunk_index,
            "section_no": d.section_no,
            "section_title": d.section_title,
            "heading_path": d.heading_path,
            "page_start": d.page_start,
            "page_end": d.page_end,
            "country": d.country,
            "chunk_type": d.chunk_type,
            "content": d.content,
            "content_hash": hashlib.sha256(d.content.encode()).hexdigest(),
            "token_count": d.token_count,
            "embedding": vector,
            "embedding_model": embedding_model,
            "chunker_version": chunker_version,
        }
        for d, vector in zip(drafts, vectors, strict=True)
    ]
