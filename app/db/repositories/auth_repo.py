"""Pre-tenant lookups for login and invite acceptance.

These call SECURITY DEFINER functions (see the initial migration) because the tenant
isn't known yet, so Row-Level Security would hide the row from a normal query.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True, slots=True)
class LoginRecord:
    employee_id: uuid.UUID
    company_id: uuid.UUID
    password_hash: str | None
    status: str
    company_active: bool


@dataclass(frozen=True, slots=True)
class InviteRecord:
    invite_id: uuid.UUID
    company_id: uuid.UUID
    employee_id: uuid.UUID
    expires_at: datetime
    used_at: datetime | None


async def find_login(session: AsyncSession, *, email: str) -> LoginRecord | None:
    row = (
        await session.execute(text("SELECT * FROM auth_find_login(:email)"), {"email": email})
    ).one_or_none()
    return LoginRecord(*row) if row else None


async def find_invite(session: AsyncSession, *, token_hash: str) -> InviteRecord | None:
    row = (
        await session.execute(
            text("SELECT * FROM auth_find_invite(:token_hash)"), {"token_hash": token_hash}
        )
    ).one_or_none()
    return InviteRecord(*row) if row else None
