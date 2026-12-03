"""Retrieval test search for HR: see which passages a question would be answered from."""

from fastapi import APIRouter, Request

from app.api.deps import HrAdminDep, ModelsDep, SettingsDep, TenantDb
from app.core.rate_limit import chat_limit, limiter
from app.schemas.common import error_responses
from app.schemas.search import SearchHit, SearchRequest, SearchResponse
from app.services import retrieval_service

router = APIRouter(prefix="/search", tags=["search"])

# How many below-threshold candidates to show for tuning
_BELOW_THRESHOLD_SHOWN = 3


@router.post(
    "",
    response_model=SearchResponse,
    responses=error_responses(400, 401, 403, 422, 429),
    summary="Test retrieval: the policy passages a question finds, with scores",
    description=(
        "Runs the same hybrid search + rerank the chat will use, as an employee of "
        "`country` (default: yours). Only active versions, that country and company-wide "
        "passages are searched."
    ),
)
@limiter.limit(chat_limit)
async def search(
    request: Request,
    body: SearchRequest,
    admin: HrAdminDep,
    db: TenantDb,
    settings: SettingsDep,
    models: ModelsDep,
) -> SearchResponse:
    result = await retrieval_service.retrieve(
        db,
        settings,
        models,
        company_id=admin.company_id,
        country=body.country or admin.country,
        query=body.query,
    )
    selected = {chunk.chunk_id for chunk in result.chunks}
    rest = [c for c in result.candidates if c.chunk_id not in selected]
    return SearchResponse(
        query=result.query,
        country=result.country,
        found=result.found,
        threshold=settings.rerank_threshold,
        results=[SearchHit.model_validate(c, from_attributes=True) for c in result.chunks],
        below_threshold=[
            SearchHit.model_validate(c, from_attributes=True) for c in rest[:_BELOW_THRESHOLD_SHOWN]
        ],
        timings_ms=result.timings_ms,
    )
