"""Auth request/response schemas."""

import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints

from app.schemas.common import CountryCode

Password = Annotated[str, StringConstraints(min_length=10, max_length=128)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class SignupRequest(BaseModel):
    company_name: Name = Field(examples=["Zentrova Technologies"])
    full_name: Name = Field(examples=["Meera Krishnan"])
    email: EmailStr = Field(examples=["meera.krishnan@zentrova.example"])
    password: Password
    country: CountryCode = Field(examples=["IN"])


class LoginRequest(BaseModel):
    email: EmailStr
    # No length rules on login: never hint at the password policy to an attacker.
    password: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class DemoLoginRequest(BaseModel):
    role: Literal["employee", "hr_admin"] = Field(examples=["employee"])


class AcceptInviteRequest(BaseModel):
    token: Annotated[str, StringConstraints(min_length=20, max_length=200)]
    password: Password


class ChangePasswordRequest(BaseModel):
    current_password: Annotated[str, StringConstraints(min_length=1, max_length=256)]
    new_password: Password


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105  # OAuth2 token type name
    expires_in: int = Field(description="Seconds until the token expires.")


class CompanySummary(BaseModel):
    id: uuid.UUID
    name: str
    slug: str


class MeResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: Literal["hr_admin", "employee"]
    country: str
    office: str | None
    department: str | None
    designation: str | None
    company: CompanySummary
