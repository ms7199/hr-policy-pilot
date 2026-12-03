"""Health (liveness) and readiness endpoints.

/health -> the process is up. No dependencies; used by Docker HEALTHCHECK.
/ready  -> the app can serve traffic: database reachable and pgvector installed.
/health/llm -> the LLM answers (one tiny real call, cached). Separate from /ready so an
           LLM outage doesn't take uploads, search and documents out of rotation.
"""

import asyncio
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text

from app.api.deps import EngineDep, SettingsDep
from app.core.logging import get_logger
from app.services.llm_health_service import LLMHealthChecker, LLMStatus

router = APIRouter(tags=["health"])
log = get_logger(__name__)

CheckStatus = Literal["ok", "error"]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: dict[str, CheckStatus]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
)
async def ready(engine: EngineDep, settings: SettingsDep) -> JSONResponse:
    checks: dict[str, CheckStatus] = {"database": "error", "pgvector": "error"}
    try:
        async with asyncio.timeout(settings.db_connect_timeout_seconds):
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
                checks["database"] = "ok"
                has_vector = await conn.scalar(
                    text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")
                )
                checks["pgvector"] = "ok" if has_vector else "error"
    except Exception as exc:  # readiness must report, never crash
        log.warning("readiness_check_failed", error_type=type(exc).__name__, error=str(exc))

    is_ready = all(value == "ok" for value in checks.values())
    body = ReadinessResponse(status="ready" if is_ready else "not_ready", checks=checks)
    return JSONResponse(
        status_code=status.HTTP_200_OK if is_ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=body.model_dump(),
    )


class LLMHealthResponse(BaseModel):
    status: LLMStatus
    model: str | None
    latency_ms: float | None
    checked_at: datetime
    cached: bool
    error: str | None


@router.get(
    "/health/llm",
    response_model=LLMHealthResponse,
    responses={503: {"model": LLMHealthResponse}},
    summary="Does the LLM answer? (one tiny real call, cached)",
)
async def llm_health(request: Request) -> JSONResponse:
    checker: LLMHealthChecker = request.app.state.llm_health
    result = await checker.check(request.app.state.llm)
    body = LLMHealthResponse(
        status=result.status,
        model=result.model,
        latency_ms=result.latency_ms,
        checked_at=result.checked_at,
        cached=result.cached,
        error=result.error,
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK
        if result.status == "ok"
        else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=body.model_dump(mode="json"),
    )
