"""Ingestion job queries."""

import uuid

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import IngestionJob


async def create(
    session: AsyncSession, *, company_id: uuid.UUID, document_id: uuid.UUID
) -> IngestionJob:
    job = IngestionJob(company_id=company_id, document_id=document_id, status="queued")
    session.add(job)
    await session.flush()
    await session.refresh(job)
    return job


async def get(
    session: AsyncSession, *, company_id: uuid.UUID, job_id: uuid.UUID
) -> IngestionJob | None:
    result = await session.execute(
        select(IngestionJob).where(IngestionJob.company_id == company_id, IngestionJob.id == job_id)
    )
    return result.scalar_one_or_none()


async def latest_for_document(
    session: AsyncSession, *, company_id: uuid.UUID, document_id: uuid.UUID
) -> IngestionJob | None:
    result = await session.execute(
        select(IngestionJob)
        .where(IngestionJob.company_id == company_id, IngestionJob.document_id == document_id)
        .order_by(IngestionJob.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def mark_interrupted(session: AsyncSession) -> int:
    """At startup: fail jobs a previous process left queued/running (all companies).

    Uses a SECURITY DEFINER function because no tenant is bound at startup.
    """
    count = await session.scalar(text("SELECT ingestion_mark_interrupted()"))
    await session.commit()
    return int(count or 0)
