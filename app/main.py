"""App factory: routers, middleware, lifespan.

`create_app()` builds a fresh app (tests pass their own Settings). Resources that
cost something to create (DB engine, later the ML models) are created once in the
lifespan and released on shutdown.
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestContextMiddleware, register_exception_handlers
from app.core.ml import ModelRegistry
from app.core.rate_limit import RateLimitExceeded, limiter, rate_limit_exceeded_handler
from app.db.repositories import job_repo
from app.db.session import create_engine, create_session_factory
from app.llm.base import LLMError, LLMProvider
from app.llm.factory import create_llm
from app.services.ingestion_service import IngestionContext
from app.services.llm_health_service import LLMHealthChecker
from app.storage import create_storage

log = get_logger(__name__)


def _create_llm(settings: Settings) -> LLMProvider | None:
    """No key in development: the app still starts; /chat answers 503 until one is set."""
    try:
        return create_llm(settings)
    except LLMError as exc:
        log.warning("llm_unavailable", reason=str(exc))
        return None


async def _recover_interrupted_jobs(app: FastAPI) -> None:
    """Jobs run in this process; any still 'running' from a previous process are dead."""
    try:
        async with asyncio.timeout(10), app.state.session_factory() as session:
            count = await job_repo.mark_interrupted(session)
        if count:
            log.warning("ingestion_jobs_interrupted", documents=count)
    except Exception as exc:  # DB down or not migrated yet: /ready reports it
        log.warning("job_recovery_skipped", error_type=type(exc).__name__)


def create_app(settings: Settings | None = None, *, models: ModelRegistry | None = None) -> FastAPI:
    """Build the app. `models` lets tests share one loaded model registry across apps."""
    settings = settings or get_settings()
    configure_logging(level=settings.log_level, json_logs=settings.json_logs)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        app.state.settings = settings
        app.state.engine = engine
        session_factory = create_session_factory(engine)
        app.state.session_factory = session_factory
        app.state.storage = create_storage(settings)
        app.state.models = models or ModelRegistry(settings)
        app.state.ingestion = IngestionContext(
            settings=settings,
            session_factory=session_factory,
            storage=app.state.storage,
            models=app.state.models,
            lock=asyncio.Lock(),
        )
        app.state.llm = _create_llm(settings)
        app.state.llm_health = LLMHealthChecker(cache_seconds=settings.llm_health_cache_seconds)
        await _recover_interrupted_jobs(app)
        if settings.preload_models:
            await app.state.models.preload()
        log.info("startup", env=settings.app_env)
        try:
            yield
        finally:
            if app.state.llm is not None:
                await app.state.llm.aclose()
            await engine.dispose()
            log.info("shutdown")

    app = FastAPI(
        title="PolicyPilot API",
        version="0.1.0",
        description="Multi-tenant HR policy assistant with cited answers.",
        lifespan=lifespan,
        docs_url=None if settings.is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_prod else "/openapi.json",
    )

    # Middleware: the last one added runs first. Request context wraps everything.
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
            expose_headers=["X-Request-ID"],
        )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)
    limiter.enabled = settings.rate_limit_enabled
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.include_router(health_router)
    app.include_router(api_router)
    return app


app = create_app()
