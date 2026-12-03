"""Company queries."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Company


async def create(session: AsyncSession, *, company_id: uuid.UUID, name: str, slug: str) -> Company:
    company = Company(id=company_id, name=name, slug=slug)
    session.add(company)
    await session.flush()
    return company


async def get(session: AsyncSession, *, company_id: uuid.UUID) -> Company | None:
    result = await session.execute(select(Company).where(Company.id == company_id))
    return result.scalar_one_or_none()
