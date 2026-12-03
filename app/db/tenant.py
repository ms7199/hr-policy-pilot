"""Tenant context for Row-Level Security.

A session is bound to a company with `await bind_company(session, company_id)`. From
then on, **every** transaction the session starts first runs

    SELECT set_config('app.company_id', '<uuid>', true)   -- transaction-local

so the RLS policies only let that company's rows through. Re-applying it per
transaction matters: after a commit the next transaction would otherwise have no
tenant (and see nothing). A session that was never bound sees no tenant rows at all.
"""

import uuid

from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, SessionTransaction

_COMPANY_KEY = "company_id"
_SET_TENANT = text("SELECT set_config('app.company_id', :company_id, true)")


async def bind_company(session: AsyncSession, company_id: uuid.UUID) -> None:
    """Scope this session to one company, including any transaction already open."""
    session.info[_COMPANY_KEY] = company_id
    if session.in_transaction():
        await session.execute(_SET_TENANT, {"company_id": str(company_id)})


def bound_company(session: AsyncSession) -> uuid.UUID | None:
    value = session.info.get(_COMPANY_KEY)
    return value if isinstance(value, uuid.UUID) else None


@event.listens_for(Session, "after_begin")
def _set_tenant_on_begin(
    session: Session, transaction: SessionTransaction, connection: Connection
) -> None:
    company_id = session.info.get(_COMPANY_KEY)
    if isinstance(company_id, uuid.UUID):
        connection.execute(_SET_TENANT, {"company_id": str(company_id)})
