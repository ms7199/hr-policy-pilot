"""Document queries. Every function is scoped by company_id (on top of RLS)."""

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document

LIVE_STATUSES = ("processing", "active", "superseded")


async def create(session: AsyncSession, *, company_id: uuid.UUID, **fields: Any) -> Document:
    document = Document(company_id=company_id, **fields)
    session.add(document)
    await session.flush()
    await session.refresh(document)
    return document


async def get(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    document_id: uuid.UUID,
    for_update: bool = False,
) -> Document | None:
    query = select(Document).where(Document.company_id == company_id, Document.id == document_id)
    if for_update:
        # Re-read the row after waiting for the lock (another transaction may have changed it).
        query = query.with_for_update().execution_options(populate_existing=True)
    return (await session.execute(query)).scalar_one_or_none()


async def list_versions(
    session: AsyncSession, *, company_id: uuid.UUID, doc_code: str
) -> list[Document]:
    """Every non-deleted version of one policy, newest first."""
    result = await session.execute(
        select(Document)
        .where(
            Document.company_id == company_id,
            Document.doc_code == doc_code,
            Document.status != "deleted",
        )
        .order_by(Document.version_key.desc(), Document.created_at.desc())
    )
    return list(result.scalars())


async def get_active(
    session: AsyncSession, *, company_id: uuid.UUID, doc_code: str, for_update: bool = False
) -> Document | None:
    query = select(Document).where(
        Document.company_id == company_id,
        Document.doc_code == doc_code,
        Document.status == "active",
    )
    if for_update:
        query = query.with_for_update()
    return (await session.execute(query)).scalar_one_or_none()


async def find_live_by_hash(
    session: AsyncSession, *, company_id: uuid.UUID, file_hash: str
) -> Document | None:
    result = await session.execute(
        select(Document).where(
            Document.company_id == company_id,
            Document.file_hash == file_hash,
            Document.status.in_(LIVE_STATUSES),
        )
    )
    return result.scalars().first()


async def list_page(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    status: str | None,
    doc_code: str | None,
    limit: int,
    offset: int,
) -> tuple[list[Document], int]:
    conditions = [Document.company_id == company_id]
    if status:
        conditions.append(Document.status == status)
    else:
        conditions.append(Document.status != "deleted")
    if doc_code:
        conditions.append(Document.doc_code == doc_code)

    total = await session.scalar(select(func.count()).select_from(Document).where(*conditions))
    result = await session.execute(
        select(Document)
        .where(*conditions)
        .order_by(Document.doc_code, Document.version_key.desc(), Document.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars()), int(total or 0)
