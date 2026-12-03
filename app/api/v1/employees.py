"""Employee management (HR admins only)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile, status

from app.api.deps import HrAdminDep, SettingsDep, TenantDb
from app.db.repositories.employee_repo import EmployeeFilters
from app.schemas.common import CountryCode, Page, error_responses
from app.schemas.employee import (
    EmployeeOut,
    EmployeeStatus,
    EmployeeUpdateRequest,
    ImportEmployeesResponse,
    InviteEmployeeRequest,
    InviteEmployeeResponse,
    InviteLink,
    Role,
)
from app.services import employee_service

router = APIRouter(prefix="/employees", tags=["employees"])

_ERRORS = error_responses(400, 401, 403, 404, 409)


@router.get("", response_model=Page[EmployeeOut], responses=_ERRORS, summary="List employees")
async def list_employees(
    admin: HrAdminDep,
    db: TenantDb,
    status_: Annotated[EmployeeStatus | None, Query(alias="status")] = None,
    role: Role | None = None,
    country: CountryCode | None = None,
    q: Annotated[str | None, Query(max_length=100, description="Name, email or code")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[EmployeeOut]:
    filters = EmployeeFilters(status=status_, role=role, country=country, search=q)
    items, total = await employee_service.list_employees(
        db, admin, filters=filters, limit=limit, offset=offset
    )
    return Page[EmployeeOut](
        items=[EmployeeOut.model_validate(e) for e in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/invite",
    response_model=InviteEmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    responses=_ERRORS,
    summary="Add an employee and get their invite link",
)
async def invite_employee(
    body: InviteEmployeeRequest, admin: HrAdminDep, db: TenantDb, settings: SettingsDep
) -> InviteEmployeeResponse:
    employee, link = await employee_service.invite(db, settings, admin, body)
    return InviteEmployeeResponse(employee=EmployeeOut.model_validate(employee), invite=link)


@router.post(
    "/import",
    response_model=ImportEmployeesResponse,
    responses=_ERRORS,
    summary="Import employees from a CSV (employees.csv format)",
)
async def import_employees(
    file: Annotated[UploadFile, File(description="CSV, UTF-8, max 2 MB")],
    admin: HrAdminDep,
    db: TenantDb,
    settings: SettingsDep,
) -> ImportEmployeesResponse:
    content = await file.read(employee_service.MAX_IMPORT_BYTES + 1)
    return await employee_service.import_csv(db, settings, admin, content)


@router.get(
    "/{employee_id}", response_model=EmployeeOut, responses=_ERRORS, summary="Get an employee"
)
async def get_employee(employee_id: uuid.UUID, admin: HrAdminDep, db: TenantDb) -> EmployeeOut:
    employee = await employee_service.get_employee(db, admin, employee_id)
    return EmployeeOut.model_validate(employee)


@router.patch(
    "/{employee_id}",
    response_model=EmployeeOut,
    responses=_ERRORS,
    summary="Change role, or disable / re-enable an account",
)
async def update_employee(
    employee_id: uuid.UUID, body: EmployeeUpdateRequest, admin: HrAdminDep, db: TenantDb
) -> EmployeeOut:
    employee = await employee_service.update_employee(db, admin, employee_id, body)
    return EmployeeOut.model_validate(employee)


@router.post(
    "/{employee_id}/invite",
    response_model=InviteLink,
    status_code=status.HTTP_201_CREATED,
    responses=_ERRORS,
    summary="Issue a new invite link (old unused links stop working)",
)
async def reissue_invite(
    employee_id: uuid.UUID, admin: HrAdminDep, db: TenantDb, settings: SettingsDep
) -> InviteLink:
    return await employee_service.reissue_invite(db, settings, admin, employee_id)
