"""Health (liveness) and readiness endpoints.

/health -> the process is up. No dependencies; used by Docker HEALTHCHECK.
/ready  -> the app can serve traffic: database reachable and pgvector installed.
           Later phases add checks for loaded models.
"""

import asyncio
from typing import Literal

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text

from app.api.deps import EngineDep, SettingsDep
from app.core.logging import get_logger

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
