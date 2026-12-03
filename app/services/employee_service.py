"""Employee management for HR admins: invite, import, list, update."""

import csv
import io
import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.countries import to_iso2
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.principal import CurrentUser
from app.core.security import new_invite_token
from app.db.models import Employee
from app.db.repositories import audit_repo, employee_repo, invite_repo
from app.db.repositories.employee_repo import EmployeeFilters
from app.schemas.employee import (
    EmployeeUpdateRequest,
    ImportedInvite,
    ImportEmployeesResponse,
    ImportRowError,
    InviteEmployeeRequest,
    InviteLink,
)

MAX_IMPORT_BYTES: Final = 2 * 1024 * 1024
MAX_IMPORT_ROWS: Final = 5000
REQUIRED_COLUMNS: Final = ("employee_id", "full_name", "work_email", "country")
_email_adapter: TypeAdapter[str] = TypeAdapter(EmailStr)


# ---------------------------------------------------------------------- helpers
def _invite_url(settings: Settings, token: str) -> str:
    return f"{settings.invite_url_base}?token={token}"


async def _issue_invite(
    session: AsyncSession, settings: Settings, actor: CurrentUser, employee_id: uuid.UUID
) -> InviteLink:
    await invite_repo.delete_unused_for_employee(
        session, company_id=actor.company_id, employee_id=employee_id
    )
    token, token_hash = new_invite_token()
    expires_at = datetime.now(UTC) + timedelta(hours=settings.invite_expire_hours)
    await invite_repo.create(
        session,
        company_id=actor.company_id,
        employee_id=employee_id,
        token_hash=token_hash,
        expires_at=expires_at,
        created_by=actor.id,
    )
    return InviteLink(invite_url=_invite_url(settings, token), expires_at=expires_at)


async def _get_or_404(
    session: AsyncSession, actor: CurrentUser, employee_id: uuid.UUID
) -> Employee:
    employee = await employee_repo.get(
        session, company_id=actor.company_id, employee_id=employee_id
    )
    if employee is None:
        raise NotFoundError("Employee not found.")
    return employee


def _conflict_message(exc: IntegrityError) -> str:
    text = str(exc.orig)
    if "uq_employees_email" in text:
        return "An account with this email already exists."
    if "uq_employees_company_id_emp_code" in text:
        return "An employee with this employee code already exists."
    return "This employee conflicts with an existing record."


# ---------------------------------------------------------------------- invite
async def invite(
    session: AsyncSession, settings: Settings, actor: CurrentUser, req: InviteEmployeeRequest
) -> tuple[Employee, InviteLink]:
    if req.manager_id is not None:
        await _get_or_404(session, actor, req.manager_id)

    fields = req.model_dump(exclude={"email"})
    try:
        async with session.begin_nested():
            employee = await employee_repo.create(
                session,
                company_id=actor.company_id,
                email=req.email.lower(),
                status="invited",
                **fields,
            )
    except IntegrityError as exc:
        raise ConflictError(_conflict_message(exc)) from exc

    link = await _issue_invite(session, settings, actor, employee.id)
    await audit_repo.record(
        session,
        company_id=actor.company_id,
        actor_id=actor.id,
        action="employee.invite",
        entity_type="employee",
        entity_id=employee.id,
        details={"role": employee.role},
    )
    await session.commit()
    return employee, link


async def reissue_invite(
    session: AsyncSession, settings: Settings, actor: CurrentUser, employee_id: uuid.UUID
) -> InviteLink:
    employee = await _get_or_404(session, actor, employee_id)
    if employee.status != "invited":
        raise ConflictError("This employee has already activated their account.")
    link = await _issue_invite(session, settings, actor, employee.id)
    await audit_repo.record(
        session,
        company_id=actor.company_id,
        actor_id=actor.id,
        action="employee.invite_reissued",
        entity_type="employee",
        entity_id=employee.id,
    )
    await session.commit()
    return link


# ---------------------------------------------------------------------- read / update
async def list_employees(
    session: AsyncSession,
    actor: CurrentUser,
    *,
    filters: EmployeeFilters,
    limit: int,
    offset: int,
) -> tuple[list[Employee], int]:
    return await employee_repo.list_page(
        session, company_id=actor.company_id, filters=filters, limit=limit, offset=offset
    )


async def get_employee(
    session: AsyncSession, actor: CurrentUser, employee_id: uuid.UUID
) -> Employee:
    return await _get_or_404(session, actor, employee_id)


async def update_employee(
    session: AsyncSession, actor: CurrentUser, employee_id: uuid.UUID, req: EmployeeUpdateRequest
) -> Employee:
    employee = await _get_or_404(session, actor, employee_id)
    if employee.id == actor.id and (
        (req.role is not None and req.role != "hr_admin") or req.status == "disabled"
    ):
        raise BadRequestError("You can't remove your own admin access or disable yourself.")
    if req.status == "active" and employee.status == "invited":
        raise BadRequestError("Invited employees become active by accepting their invite.")

    changes: dict[str, Any] = {}
    if req.role is not None and req.role != employee.role:
        changes["role"] = (employee.role, req.role)
        employee.role = req.role
    if req.status is not None and req.status != employee.status:
        changes["status"] = (employee.status, req.status)
        employee.status = req.status

    if changes:
        await audit_repo.record(
            session,
            company_id=actor.company_id,
            actor_id=actor.id,
            action="employee.update",
            entity_type="employee",
            entity_id=employee.id,
            details={k: {"from": old, "to": new} for k, (old, new) in changes.items()},
        )
        await session.commit()
        await session.refresh(employee)
    return employee


# ---------------------------------------------------------------------- CSV import
@dataclass
class _ParsedRow:
    line: int
    emp_code: str
    manager_code: str | None
    fields: dict[str, Any]


@dataclass
class _ParseResult:
    rows: list[_ParsedRow] = field(default_factory=list)
    errors: list[ImportRowError] = field(default_factory=list)


def _blank_to_none(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None


def _parse_csv(content: bytes) -> _ParseResult:
    if len(content) > MAX_IMPORT_BYTES:
        raise BadRequestError("The CSV file is too large (max 2 MB).")
    try:
        text_content = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise BadRequestError("The CSV file must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(text_content))
    missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise BadRequestError(
            "The CSV file is missing required columns.", details={"missing_columns": missing}
        )

    result = _ParseResult()
    seen_codes: set[str] = set()
    seen_emails: set[str] = set()
    for index, raw in enumerate(reader):
        line = index + 2  # header is line 1
        if index >= MAX_IMPORT_ROWS:
            raise BadRequestError(f"The CSV file has more than {MAX_IMPORT_ROWS} rows.")
        emp_code = _blank_to_none(raw.get("employee_id"))

        def error(message: str, *, _line: int = line, _code: str | None = emp_code) -> None:
            result.errors.append(ImportRowError(row=_line, emp_code=_code, error=message))

        full_name = _blank_to_none(raw.get("full_name"))
        email_raw = _blank_to_none(raw.get("work_email"))
        country = to_iso2(raw.get("country") or "")
        if not emp_code or not full_name or not email_raw:
            error("employee_id, full_name and work_email are required.")
            continue
        try:
            email = _email_adapter.validate_python(email_raw).lower()
        except ValidationError:
            error(f"Invalid email: {email_raw}")
            continue
        if country is None:
            error(f"Unknown country: {raw.get('country')!r}")
            continue
        if emp_code in seen_codes or email in seen_emails:
            error("Duplicate employee_id or email in this file.")
            continue

        joined: date | None = None
        joined_raw = _blank_to_none(raw.get("date_of_joining"))
        if joined_raw:
            try:
                joined = date.fromisoformat(joined_raw)
            except ValueError:
                error(f"Invalid date_of_joining (use YYYY-MM-DD): {joined_raw}")
                continue

        role = _blank_to_none(raw.get("role")) or "employee"
        if role not in ("employee", "hr_admin"):
            error(f"Invalid role: {role}")
            continue

        seen_codes.add(emp_code)
        seen_emails.add(email)
        result.rows.append(
            _ParsedRow(
                line=line,
                emp_code=emp_code,
                manager_code=_blank_to_none(raw.get("manager_id")),
                fields={
                    "emp_code": emp_code,
                    "email": email,
                    "full_name": full_name,
                    "country": country,
                    "role": role,
                    "office": _blank_to_none(raw.get("office")),
                    "department": _blank_to_none(raw.get("department")),
                    "designation": _blank_to_none(raw.get("designation")),
                    "grade": _blank_to_none(raw.get("grade")),
                    "date_of_joining": joined,
                    "employment_type": _blank_to_none(raw.get("employment_type")),
                    "employment_status": _blank_to_none(raw.get("employment_status")),
                    "work_arrangement": _blank_to_none(raw.get("work_arrangement")),
                },
            )
        )
    return result


async def import_csv(
    session: AsyncSession,
    settings: Settings,
    actor: CurrentUser,
    content: bytes,
    *,
    activate_with_password_hash: str | None = None,
) -> ImportEmployeesResponse:
    """Create employees from a CSV (same columns as employees.csv).

    Rows whose employee_id already exists are skipped, so re-running an import is safe.
    New employees are invited (one link each) unless `activate_with_password_hash` is
    given, which only the local demo seed uses.
    """
    parsed = _parse_csv(content)
    errors = list(parsed.errors)

    existing = await employee_repo.existing_emp_codes(
        session, company_id=actor.company_id, emp_codes=[r.emp_code for r in parsed.rows]
    )
    to_create = [r for r in parsed.rows if r.emp_code not in existing]

    status = "active" if activate_with_password_hash else "invited"
    created: list[tuple[_ParsedRow, Employee]] = []
    for row in to_create:
        try:
            async with session.begin_nested():
                employee = await employee_repo.create(
                    session,
                    company_id=actor.company_id,
                    status=status,
                    password_hash=activate_with_password_hash,
                    **row.fields,
                )
            created.append((row, employee))
        except IntegrityError as exc:
            errors.append(
                ImportRowError(row=row.line, emp_code=row.emp_code, error=_conflict_message(exc))
            )

    # Second pass: managers can appear anywhere in the file (or already exist).
    manager_codes = sorted({r.manager_code for r, _ in created if r.manager_code})
    manager_ids = await employee_repo.get_ids_by_emp_code(
        session, company_id=actor.company_id, emp_codes=manager_codes
    )
    for row, employee in created:
        if row.manager_code:
            manager_id = manager_ids.get(row.manager_code)
            if manager_id is None:
                errors.append(
                    ImportRowError(
                        row=row.line,
                        emp_code=row.emp_code,
                        error=f"Manager {row.manager_code} not found; saved without a manager.",
                    )
                )
            employee.manager_id = manager_id

    invites: list[ImportedInvite] = []
    expires_at = datetime.now(UTC) + timedelta(hours=settings.invite_expire_hours)
    if not activate_with_password_hash:
        for _, employee in created:
            link = await _issue_invite(session, settings, actor, employee.id)
            expires_at = link.expires_at
            invites.append(
                ImportedInvite(
                    emp_code=employee.emp_code, email=employee.email, invite_url=link.invite_url
                )
            )

    await audit_repo.record(
        session,
        company_id=actor.company_id,
        actor_id=actor.id,
        action="employee.import",
        entity_type="employee",
        details={"created": len(created), "skipped": len(existing), "errors": len(errors)},
    )
    await session.commit()
    return ImportEmployeesResponse(
        created=len(created),
        skipped_existing=len(existing),
        errors=sorted(errors, key=lambda e: e.row),
        invites=invites,
        invites_expire_at=expires_at,
    )
