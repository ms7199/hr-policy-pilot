"""Questions asked and answers given (for evaluation, feedback and audits)."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import QueryLog


async def create(session: AsyncSession, *, company_id: uuid.UUID, **fields: Any) -> QueryLog:
    entry = QueryLog(company_id=company_id, **fields)
    session.add(entry)
    await session.flush()
    return entry
