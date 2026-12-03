"""FastAPI dependencies: settings, DB sessions, authentication, roles.

Two kinds of DB session:
- `DbSession`: not bound to a company. Only for public endpoints (signup, login,
  accept-invite), which bind the company themselves once they know it.
- `TenantDb`: bound to the caller's company (from the JWT) before any query, so
  Row-Level Security applies to everything the request does.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.exceptions import (
    AuthenticationError,
    PermissionDeniedError,
    ServiceUnavailableError,
)
from app.core.ml import ModelRegistry
from app.core.principal import CurrentUser
from app.core.security import TokenClaims, decode_access_token, to_role
from app.db.repositories import employee_repo
from app.db.tenant import bind_company
from app.llm.base import LLMProvider
from app.services.ingestion_service import IngestionContext
from app.storage import FileStorage

_bearer = HTTPBearer(auto_error=False, description="JWT from /api/v1/auth/login")


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_engine(request: Request) -> AsyncEngine:
    engine: AsyncEngine = request.app.state.engine
    return engine


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
EngineDep = Annotated[AsyncEngine, Depends(get_engine)]


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """One session per request. Services commit explicitly; anything uncommitted rolls back."""
    factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


DbSession = Annotated[AsyncSession, Depends(get_db)]


def get_token_claims(
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> TokenClaims:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError()
    return decode_access_token(credentials.credentials, settings)


ClaimsDep = Annotated[TokenClaims, Depends(get_token_claims)]


async def get_tenant_db(claims: ClaimsDep, request: Request) -> AsyncIterator[AsyncSession]:
    factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with factory() as session:
        await bind_company(session, claims.company_id)
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


TenantDb = Annotated[AsyncSession, Depends(get_tenant_db)]


async def get_current_user(claims: ClaimsDep, db: TenantDb) -> CurrentUser:
    """Load the caller fresh from the DB, so disabling an account or changing a role
    takes effect immediately, not when the token expires."""
    employee = await employee_repo.get(
        db, company_id=claims.company_id, employee_id=claims.employee_id
    )
    if employee is None or employee.status != "active":
        raise AuthenticationError("Your account is not active.")
    return CurrentUser(
        id=employee.id,
        company_id=employee.company_id,
        role=to_role(employee.role),
        email=employee.email,
        full_name=employee.full_name,
        country=employee.country,
    )


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_hr_admin(user: CurrentUserDep) -> CurrentUser:
    if not user.is_hr_admin:
        raise PermissionDeniedError("Only HR admins can do this.")
    return user


HrAdminDep = Annotated[CurrentUser, Depends(require_hr_admin)]


def get_storage(request: Request) -> FileStorage:
    storage: FileStorage = request.app.state.storage
    return storage


def get_ingestion_context(request: Request) -> IngestionContext:
    ctx: IngestionContext = request.app.state.ingestion
    return ctx


def get_models(request: Request) -> ModelRegistry:
    models: ModelRegistry = request.app.state.models
    return models


StorageDep = Annotated[FileStorage, Depends(get_storage)]
ModelsDep = Annotated[ModelRegistry, Depends(get_models)]


def get_llm(request: Request) -> LLMProvider:
    llm: LLMProvider | None = request.app.state.llm
    if llm is None:
        raise ServiceUnavailableError("The answer service is not configured (no LLM API key).")
    return llm


LLMDep = Annotated[LLMProvider, Depends(get_llm)]
IngestionDep = Annotated[IngestionContext, Depends(get_ingestion_context)]
