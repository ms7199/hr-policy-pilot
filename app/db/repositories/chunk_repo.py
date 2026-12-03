"""Chunk writes, reads and the two retrieval searches (keyword and vector).

Every search is limited to one company, to active document versions, and to chunks
for the employee's country plus company-wide ones (country IS NULL).
"""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Text,
    cast,
    delete,
    func,
    insert,
    literal_column,
    or_,
    select,
)
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from app.db.models import Chunk, Document

_TS_CONFIG: ColumnElement[Any] = literal_column("'english'::regconfig")
# ts_rank normalisation 1: divide by 1 + log(length), so long chunks don't win by size alone
_TS_RANK_NORMALIZATION = 1


async def insert_many(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    document_id: uuid.UUID,
    rows: Sequence[dict[str, Any]],
) -> None:
    if not rows:
        return
    values = [{**row, "company_id": company_id, "document_id": document_id} for row in rows]
    await session.execute(insert(Chunk), values)


async def delete_for_document(
    session: AsyncSession, *, company_id: uuid.UUID, document_id: uuid.UUID
) -> None:
    await session.execute(
        delete(Chunk).where(Chunk.company_id == company_id, Chunk.document_id == document_id)
    )


async def count_for_document(
    session: AsyncSession, *, company_id: uuid.UUID, document_id: uuid.UUID
) -> int:
    total = await session.scalar(
        select(func.count())
        .select_from(Chunk)
        .where(Chunk.company_id == company_id, Chunk.document_id == document_id)
    )
    return int(total or 0)


async def list_for_document(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    document_id: uuid.UUID,
    limit: int,
    offset: int,
) -> list[Chunk]:
    result = await session.execute(
        select(Chunk)
        .where(Chunk.company_id == company_id, Chunk.document_id == document_id)
        .order_by(Chunk.chunk_index)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars())


# ---------------------------------------------------------------------- retrieval
def _searchable(company_id: uuid.UUID, country: str) -> list[ColumnElement[bool]]:
    return [
        Chunk.company_id == company_id,
        Document.company_id == company_id,
        Document.status == "active",
        or_(Chunk.country.is_(None), Chunk.country == country),
    ]


def _any_word_query(query: str) -> ColumnElement[Any]:
    """plainto_tsquery joins words with AND, which misses most natural questions;
    switch to OR and let ts_rank reward chunks that match more of the words."""
    and_query = cast(func.plainto_tsquery(_TS_CONFIG, query), Text)
    return cast(func.replace(and_query, "&", "|"), TSQUERY)


async def keyword_search(
    session: AsyncSession, *, company_id: uuid.UUID, country: str, query: str, limit: int
) -> list[uuid.UUID]:
    """Full-text search over heading path + content (GIN index), best first."""
    ts_query = _any_word_query(query)
    rank = func.ts_rank(Chunk.tsv, ts_query, _TS_RANK_NORMALIZATION)
    result = await session.execute(
        select(Chunk.id)
        .join(Document, Document.id == Chunk.document_id)
        .where(*_searchable(company_id, country), Chunk.tsv.bool_op("@@")(ts_query))
        .order_by(rank.desc(), Chunk.id)
        .limit(limit)
    )
    return list(result.scalars())


async def vector_search(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    country: str,
    embedding: list[float],
    limit: int,
    ef_search: int,
) -> list[uuid.UUID]:
    """Nearest chunks by cosine distance (HNSW index), best first.

    Settings are transaction-local. `iterative_scan` (pgvector 0.8) makes the index keep
    scanning when the company/country/status filters reject candidates, so a filtered
    search still returns `limit` rows.
    """
    await session.execute(
        select(
            func.set_config("hnsw.ef_search", str(ef_search), True),
            func.set_config("hnsw.iterative_scan", "strict_order", True),
        )
    )
    result = await session.execute(
        select(Chunk.id)
        .join(Document, Document.id == Chunk.document_id)
        .where(*_searchable(company_id, country))
        .order_by(Chunk.embedding.cosine_distance(embedding))
        .limit(limit)
    )
    return list(result.scalars())


async def get_with_documents(
    session: AsyncSession, *, company_id: uuid.UUID, chunk_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, tuple[Chunk, Document]]:
    """Chunks plus their document, by id (without the large vector/tsv columns)."""
    if not chunk_ids:
        return {}
    result = await session.execute(
        select(Chunk, Document)
        .join(Document, Document.id == Chunk.document_id)
        .options(defer(Chunk.embedding), defer(Chunk.tsv))
        .where(
            Chunk.company_id == company_id,
            Document.company_id == company_id,
            Chunk.id.in_(chunk_ids),
        )
    )
    return {chunk.id: (chunk, document) for chunk, document in result}
