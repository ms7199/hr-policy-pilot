"""Chunk writes and reads (search queries are added in phase 5)."""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Chunk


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
