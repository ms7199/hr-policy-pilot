"""Invite queries."""

import uuid
from datetime import datetime

from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Invite


async def create(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    employee_id: uuid.UUID,
    token_hash: str,
    expires_at: datetime,
    created_by: uuid.UUID | None,
) -> Invite:
    invite = Invite(
        company_id=company_id,
        employee_id=employee_id,
        token_hash=token_hash,
        expires_at=expires_at,
        created_by=created_by,
    )
    session.add(invite)
    await session.flush()
    return invite


async def delete_unused_for_employee(
    session: AsyncSession, *, company_id: uuid.UUID, employee_id: uuid.UUID
) -> None:
    """Invalidate older links when a new one is issued."""
    await session.execute(
        delete(Invite).where(
            Invite.company_id == company_id,
            Invite.employee_id == employee_id,
            Invite.used_at.is_(None),
        )
    )


async def mark_used(
    session: AsyncSession, *, company_id: uuid.UUID, invite_id: uuid.UUID, used_at: datetime
) -> bool:
    """Atomically claim the invite. False if it was already used (race-safe)."""
    result = await session.execute(
        update(Invite)
        .where(Invite.company_id == company_id, Invite.id == invite_id, Invite.used_at.is_(None))
        .values(used_at=used_at)
        .returning(Invite.id)
    )
    return result.scalar_one_or_none() is not None
