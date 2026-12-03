"""Signup, login, invite acceptance and password changes.

Password hashing is CPU-heavy (Argon2, by design), so it runs in a worker thread
instead of blocking the event loop.
"""

import asyncio
import re
import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidInviteError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.core.principal import CurrentUser
from app.core.security import (
    AccessToken,
    TokenClaims,
    create_access_token,
    hash_invite_token,
    hash_password,
    password_needs_rehash,
    to_role,
    verify_password,
)
from app.db.models import Company, Employee
from app.db.repositories import audit_repo, auth_repo, company_repo, employee_repo, invite_repo
from app.db.tenant import bind_company
from app.schemas.auth import (
    AcceptInviteRequest,
    ChangePasswordRequest,
    DemoLoginRequest,
    LoginRequest,
    SignupRequest,
)

log = get_logger(__name__)

_INVALID_LOGIN = "Invalid email or password."
_SLUG_ATTEMPTS = 5


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60].strip("-")
    return slug or "company"


def _is_constraint(exc: IntegrityError, name: str) -> bool:
    return name in str(exc.orig)


def _token_for(employee: Employee, settings: Settings) -> AccessToken:
    claims = TokenClaims(
        employee_id=employee.id, company_id=employee.company_id, role=to_role(employee.role)
    )
    return create_access_token(claims, settings)


# ---------------------------------------------------------------------- signup
async def signup(session: AsyncSession, settings: Settings, req: SignupRequest) -> AccessToken:
    """Create a company and its first HR admin, and log them in."""
    company_id = uuid.uuid4()
    await bind_company(session, company_id)
    password_hash = await asyncio.to_thread(hash_password, req.password)

    base_slug = slugify(req.company_name)
    for attempt in range(_SLUG_ATTEMPTS):
        slug = base_slug if attempt == 0 else f"{base_slug}-{secrets.token_hex(3)}"
        try:
            async with session.begin_nested():
                await company_repo.create(
                    session, company_id=company_id, name=req.company_name, slug=slug
                )
            break
        except IntegrityError as exc:
            if not _is_constraint(exc, "uq_companies_slug"):
                raise
    else:
        raise ConflictError("Could not create the company. Please try again.")

    try:
        async with session.begin_nested():
            admin = await employee_repo.create(
                session,
                company_id=company_id,
                email=req.email.lower(),
                full_name=req.full_name,
                role="hr_admin",
                status="active",
                country=req.country,
                password_hash=password_hash,
                last_login_at=datetime.now(UTC),
            )
    except IntegrityError as exc:
        if _is_constraint(exc, "uq_employees_email"):
            raise ConflictError("An account with this email already exists.") from exc
        raise

    await audit_repo.record(
        session,
        company_id=company_id,
        actor_id=admin.id,
        action="company.signup",
        entity_type="company",
        entity_id=company_id,
        details={"slug": slug},
    )
    await session.commit()
    log.info("company_signed_up", company_id=str(company_id))
    return _token_for(admin, settings)


# ---------------------------------------------------------------------- login
async def login(session: AsyncSession, settings: Settings, req: LoginRequest) -> AccessToken:
    record = await auth_repo.find_login(session, email=req.email.lower())
    password_ok = await asyncio.to_thread(
        verify_password, req.password, record.password_hash if record else None
    )
    if record is None or not password_ok or record.status != "active" or not record.company_active:
        raise AuthenticationError(_INVALID_LOGIN)

    await bind_company(session, record.company_id)
    employee = await employee_repo.get(
        session, company_id=record.company_id, employee_id=record.employee_id
    )
    if employee is None:  # deleted between the lookup and now
        raise AuthenticationError(_INVALID_LOGIN)

    employee.last_login_at = datetime.now(UTC)
    if record.password_hash and password_needs_rehash(record.password_hash):
        employee.password_hash = await asyncio.to_thread(hash_password, req.password)
    await session.commit()
    return _token_for(employee, settings)


# ---------------------------------------------------------------------- demo login
_DEMO_MISSING = "The demo accounts are not set up yet."


async def demo_login(
    session: AsyncSession, settings: Settings, req: DemoLoginRequest
) -> AccessToken:
    """Log in as a seeded demo account without a password ("Try as employee / as HR").

    Only when DEMO_LOGIN_ENABLED is on (never in prod, see Settings). The account must
    exist, be active and have the requested role, so a misconfigured email can't hand
    out a more powerful login than the button promises.
    """
    if not settings.demo_login_enabled:
        raise NotFoundError("Demo login is not available.")
    email = settings.demo_hr_email if req.role == "hr_admin" else settings.demo_employee_email
    record = await auth_repo.find_login(session, email=email.lower())
    if record is None or record.status != "active" or not record.company_active:
        raise NotFoundError(_DEMO_MISSING)

    await bind_company(session, record.company_id)
    employee = await employee_repo.get(
        session, company_id=record.company_id, employee_id=record.employee_id
    )
    if employee is None or employee.role != req.role:
        raise NotFoundError(_DEMO_MISSING)

    employee.last_login_at = datetime.now(UTC)
    await audit_repo.record(
        session,
        company_id=record.company_id,
        actor_id=employee.id,
        action="auth.demo_login",
        entity_type="employee",
        entity_id=employee.id,
    )
    await session.commit()
    log.info("demo_login", role=req.role, company_id=str(record.company_id))
    return _token_for(employee, settings)


# ---------------------------------------------------------------------- invites
async def accept_invite(
    session: AsyncSession, settings: Settings, req: AcceptInviteRequest
) -> AccessToken:
    record = await auth_repo.find_invite(session, token_hash=hash_invite_token(req.token))
    now = datetime.now(UTC)
    if record is None or record.used_at is not None or record.expires_at <= now:
        raise InvalidInviteError()

    await bind_company(session, record.company_id)
    claimed = await invite_repo.mark_used(
        session, company_id=record.company_id, invite_id=record.invite_id, used_at=now
    )
    employee = await employee_repo.get(
        session, company_id=record.company_id, employee_id=record.employee_id
    )
    if not claimed or employee is None or employee.status == "disabled":
        await session.rollback()
        raise InvalidInviteError()

    employee.password_hash = await asyncio.to_thread(hash_password, req.password)
    employee.status = "active"
    employee.last_login_at = now
    await audit_repo.record(
        session,
        company_id=record.company_id,
        actor_id=employee.id,
        action="employee.invite_accepted",
        entity_type="employee",
        entity_id=employee.id,
    )
    await session.commit()
    return _token_for(employee, settings)


# ---------------------------------------------------------------------- current user
async def get_me(session: AsyncSession, user: CurrentUser) -> tuple[Employee, Company]:
    employee = await employee_repo.get(session, company_id=user.company_id, employee_id=user.id)
    company = await company_repo.get(session, company_id=user.company_id)
    if employee is None or company is None:
        raise NotFoundError("Account not found.")
    return employee, company


async def change_password(
    session: AsyncSession, user: CurrentUser, req: ChangePasswordRequest
) -> None:
    employee = await employee_repo.get(session, company_id=user.company_id, employee_id=user.id)
    if employee is None:
        raise NotFoundError("Account not found.")
    ok = await asyncio.to_thread(verify_password, req.current_password, employee.password_hash)
    if not ok:
        raise AuthenticationError("Current password is incorrect.")
    employee.password_hash = await asyncio.to_thread(hash_password, req.new_password)
    await audit_repo.record(
        session,
        company_id=user.company_id,
        actor_id=user.id,
        action="employee.password_changed",
        entity_type="employee",
        entity_id=user.id,
    )
    await session.commit()
