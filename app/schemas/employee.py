"""Employee management schemas (HR admin)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.schemas.common import CountryCode

Role = Literal["hr_admin", "employee"]
EmployeeStatus = Literal["invited", "active", "disabled"]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    emp_code: str | None
    email: str
    full_name: str
    role: Role
    status: EmployeeStatus
    country: str
    office: str | None
    department: str | None
    designation: str | None
    grade: str | None
    manager_id: uuid.UUID | None
    date_of_joining: date | None
    employment_type: str | None
    employment_status: str | None
    work_arrangement: str | None
    last_login_at: datetime | None
    created_at: datetime


class InviteEmployeeRequest(BaseModel):
    email: EmailStr
    full_name: ShortText
    country: CountryCode
    role: Role = "employee"
    emp_code: ShortText | None = None
    office: ShortText | None = None
    department: ShortText | None = None
    designation: ShortText | None = None
    grade: ShortText | None = None
    manager_id: uuid.UUID | None = None
    date_of_joining: date | None = None
    employment_type: ShortText | None = None
    employment_status: ShortText | None = None
    work_arrangement: ShortText | None = None


class InviteLink(BaseModel):
    invite_url: str = Field(description="Share this link with the employee. Shown only once.")
    expires_at: datetime


class InviteEmployeeResponse(BaseModel):
    employee: EmployeeOut
    invite: InviteLink


class EmployeeUpdateRequest(BaseModel):
    """HR can change the role or disable/re-enable an account."""

    role: Role | None = None
    status: Literal["active", "disabled"] | None = None


class ImportRowError(BaseModel):
    row: int = Field(description="Line number in the CSV (header is line 1).")
    emp_code: str | None
    error: str


class ImportedInvite(BaseModel):
    emp_code: str | None
    email: str
    invite_url: str


class ImportEmployeesResponse(BaseModel):
    created: int
    skipped_existing: int
    errors: list[ImportRowError]
    invites: list[ImportedInvite]
    invites_expire_at: datetime
