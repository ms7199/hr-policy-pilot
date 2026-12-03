"""Auth: company signup, login, invite acceptance, current user, password change."""

from fastapi import APIRouter, Request, Response, status

from app.api.deps import CurrentUserDep, DbSession, SettingsDep, TenantDb
from app.core.rate_limit import auth_limit, limiter
from app.schemas.auth import (
    AcceptInviteRequest,
    ChangePasswordRequest,
    CompanySummary,
    DemoLoginRequest,
    LoginRequest,
    MeResponse,
    SignupRequest,
    TokenResponse,
)
from app.schemas.common import error_responses
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

_ERRORS = error_responses(400, 401, 409, 429)


@router.post(
    "/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses=_ERRORS,
    summary="Create a company and its first HR admin",
)
@limiter.limit(auth_limit)
async def signup(
    request: Request, body: SignupRequest, db: DbSession, settings: SettingsDep
) -> TokenResponse:
    token = await auth_service.signup(db, settings, body)
    return TokenResponse(access_token=token.token, expires_in=token.expires_in)


@router.post("/login", response_model=TokenResponse, responses=_ERRORS, summary="Log in")
@limiter.limit(auth_limit)
async def login(
    request: Request, body: LoginRequest, db: DbSession, settings: SettingsDep
) -> TokenResponse:
    token = await auth_service.login(db, settings, body)
    return TokenResponse(access_token=token.token, expires_in=token.expires_in)


@router.post(
    "/demo-login",
    response_model=TokenResponse,
    responses=error_responses(404, 422, 429),
    summary="Log in as a demo account (only when DEMO_LOGIN_ENABLED)",
)
@limiter.limit(auth_limit)
async def demo_login(
    request: Request, body: DemoLoginRequest, db: DbSession, settings: SettingsDep
) -> TokenResponse:
    token = await auth_service.demo_login(db, settings, body)
    return TokenResponse(access_token=token.token, expires_in=token.expires_in)


@router.post(
    "/accept-invite",
    response_model=TokenResponse,
    responses=_ERRORS,
    summary="Set a password from an invite link and log in",
)
@limiter.limit(auth_limit)
async def accept_invite(
    request: Request, body: AcceptInviteRequest, db: DbSession, settings: SettingsDep
) -> TokenResponse:
    token = await auth_service.accept_invite(db, settings, body)
    return TokenResponse(access_token=token.token, expires_in=token.expires_in)


@router.get("/me", response_model=MeResponse, responses=_ERRORS, summary="Current user")
async def me(user: CurrentUserDep, db: TenantDb) -> MeResponse:
    employee, company = await auth_service.get_me(db, user)
    return MeResponse(
        id=employee.id,
        email=employee.email,
        full_name=employee.full_name,
        role=user.role,
        country=employee.country,
        office=employee.office,
        department=employee.department,
        designation=employee.designation,
        company=CompanySummary(id=company.id, name=company.name, slug=company.slug),
    )


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRORS,
    summary="Change my password",
)
@limiter.limit(auth_limit)
async def change_password(
    request: Request, body: ChangePasswordRequest, user: CurrentUserDep, db: TenantDb
) -> Response:
    await auth_service.change_password(db, user, body)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
