"""Ask a question, get an answer with citations."""

from fastapi import APIRouter, Request

from app.api.deps import CurrentUserDep, LLMDep, ModelsDep, SettingsDep, TenantDb
from app.core.rate_limit import chat_limit, limiter
from app.schemas.chat import ChatRequest, ChatResponse, Citation
from app.schemas.common import error_responses
from app.services import chat_service

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post(
    "",
    response_model=ChatResponse,
    responses=error_responses(400, 401, 422, 429, 503),
    summary="Ask a policy question; answer with citations or a 'contact HR' fallback",
    description=(
        "Answers from the active policies for the caller's country plus company-wide rules. "
        "`found` is false when the policies don't cover the question: the answer then "
        "points to HR and no citations are returned."
    ),
)
@limiter.limit(chat_limit)
async def ask(
    request: Request,
    body: ChatRequest,
    user: CurrentUserDep,
    db: TenantDb,
    settings: SettingsDep,
    models: ModelsDep,
    llm: LLMDep,
) -> ChatResponse:
    result = await chat_service.ask(
        db,
        settings,
        models,
        llm,
        user,
        question=body.question,
        request_id=getattr(request.state, "request_id", None),
    )
    return ChatResponse(
        query_id=result.query_id,
        answer=result.answer,
        found=result.found,
        country=result.country,
        citations=[
            Citation(
                number=n,
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                doc_code=c.doc_code,
                title=c.title,
                version=c.version,
                section_no=c.section_no,
                section_title=c.section_title,
                heading_path=c.heading_path,
                page_start=c.page_start,
                page_end=c.page_end,
                country=c.country,
                quote=c.content,
            )
            for n, c in enumerate(result.citations, start=1)
        ],
    )
