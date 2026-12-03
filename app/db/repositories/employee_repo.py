"""Employee queries. Every function is scoped by company_id (on top of RLS)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Employee


@dataclass(frozen=True, slots=True)
class EmployeeFilters:
    status: str | None = None
    role: str | None = None
    country: str | None = None
    search: str | None = None  # name, email or employee code


async def create(session: AsyncSession, *, company_id: uuid.UUID, **fields: Any) -> Employee:
    employee = Employee(company_id=company_id, **fields)
    session.add(employee)
    await session.flush()
    await session.refresh(employee)
    return employee


async def get(
    session: AsyncSession, *, company_id: uuid.UUID, employee_id: uuid.UUID
) -> Employee | None:
    result = await session.execute(
        select(Employee).where(Employee.company_id == company_id, Employee.id == employee_id)
    )
    return result.scalar_one_or_none()


async def get_ids_by_emp_code(
    session: AsyncSession, *, company_id: uuid.UUID, emp_codes: Sequence[str]
) -> dict[str, uuid.UUID]:
    if not emp_codes:
        return {}
    result = await session.execute(
        select(Employee.emp_code, Employee.id).where(
            Employee.company_id == company_id, Employee.emp_code.in_(emp_codes)
        )
    )
    return {code: emp_id for code, emp_id in result if code is not None}


async def existing_emp_codes(
    session: AsyncSession, *, company_id: uuid.UUID, emp_codes: Sequence[str]
) -> set[str]:
    return set(await get_ids_by_emp_code(session, company_id=company_id, emp_codes=emp_codes))


async def list_page(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    filters: EmployeeFilters,
    limit: int,
    offset: int,
) -> tuple[list[Employee], int]:
    conditions = [Employee.company_id == company_id]
    if filters.status:
        conditions.append(Employee.status == filters.status)
    if filters.role:
        conditions.append(Employee.role == filters.role)
    if filters.country:
        conditions.append(Employee.country == filters.country)
    if filters.search:
        pattern = f"%{filters.search.strip()}%"
        conditions.append(
            or_(
                Employee.full_name.ilike(pattern),
                Employee.email.ilike(pattern),
                Employee.emp_code.ilike(pattern),
            )
        )

    total = await session.scalar(select(func.count()).select_from(Employee).where(*conditions))
    result = await session.execute(
        select(Employee)
        .where(*conditions)
        .order_by(Employee.full_name, Employee.id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars()), int(total or 0)


async def set_role_for_department(
    session: AsyncSession, *, company_id: uuid.UUID, department: str, role: str
) -> int:
    result = await session.execute(
        update(Employee)
        .where(Employee.company_id == company_id, Employee.department == department)
        .values(role=role)
        .returning(Employee.id)
    )
    return len(result.all())
