"""Rate limiting (slowapi), keyed by client IP.

In-memory storage is enough for one process (the app runs a single worker because
the ML models live in memory). Limits come from settings; tests disable it.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.schemas.common import ErrorResponse

limiter = Limiter(key_func=get_remote_address, headers_enabled=False)


def auth_limit() -> str:
    return get_settings().rate_limit_auth


def chat_limit() -> str:
    return get_settings().rate_limit_chat


def upload_limit() -> str:
    return get_settings().rate_limit_upload


async def rate_limit_exceeded_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id: str | None = getattr(request.state, "request_id", None)
    body = ErrorResponse(
        code="rate_limited",
        message="Too many requests. Please wait a moment and try again.",
        request_id=request_id,
    )
    headers = {"Retry-After": "60"}
    if request_id:
        headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=429, content=body.model_dump(exclude_none=True), headers=headers
    )


__all__ = ["RateLimitExceeded", "limiter", "rate_limit_exceeded_handler"]
