"""Policy documents: upload (async ingestion), list, details, versions, chunks, delete,
download."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, Request, UploadFile, status
from fastapi.responses import Response

from app.api.deps import (
    CurrentUserDep,
    HrAdminDep,
    IngestionDep,
    SettingsDep,
    StorageDep,
    TenantDb,
)
from app.core.rate_limit import limiter, upload_limit
from app.schemas.common import Page, error_responses
from app.schemas.document import (
    ChunkOut,
    DocumentDetail,
    DocumentOut,
    DocumentStatus,
    JobOut,
    UploadResponse,
)
from app.services import document_service, ingestion_service

router = APIRouter(prefix="/documents", tags=["documents"])

_ERRORS = error_responses(400, 401, 403, 404, 409, 429)


@router.post(
    "",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses=_ERRORS,
    summary="Upload a policy (PDF/DOCX); processing continues in the background",
    description=(
        "doc_code, title and version are read from a filename like "
        "`ZT-HR-002_Leave_Policy_v3.0.pdf` unless sent as form fields. Uploading a newer "
        "version of an existing doc_code replaces the active one once processing succeeds. "
        "Poll `GET /api/v1/jobs/{job_id}` for progress."
    ),
)
@limiter.limit(upload_limit)
async def upload_document(
    request: Request,
    background: BackgroundTasks,
    file: Annotated[UploadFile, File(description="PDF or DOCX")],
    admin: HrAdminDep,
    db: TenantDb,
    settings: SettingsDep,
    storage: StorageDep,
    ingestion: IngestionDep,
    doc_code: Annotated[str | None, Form(max_length=64, examples=["ZT-HR-002"])] = None,
    title: Annotated[str | None, Form(max_length=300, examples=["Leave Policy"])] = None,
    version: Annotated[str | None, Form(max_length=20, examples=["3.0"])] = None,
    effective_date: Annotated[date | None, Form()] = None,
) -> UploadResponse:
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    document, job = await document_service.upload(
        db,
        settings,
        storage,
        admin,
        filename=file.filename or "upload",
        content=content,
        doc_code=doc_code,
        title=title,
        version=version,
        effective_date=effective_date,
    )
    background.add_task(
        ingestion_service.run_job, ingestion, company_id=admin.company_id, job_id=job.id
    )
    return UploadResponse(
        document=DocumentOut.model_validate(document), job=JobOut.model_validate(job)
    )


@router.get("", response_model=Page[DocumentOut], responses=_ERRORS, summary="List documents")
async def list_documents(
    admin: HrAdminDep,
    db: TenantDb,
    status_: Annotated[DocumentStatus | None, Query(alias="status")] = None,
    doc_code: Annotated[str | None, Query(max_length=64)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[DocumentOut]:
    items, total = await document_service.list_documents(
        db, admin, status=status_, doc_code=doc_code, limit=limit, offset=offset
    )
    return Page[DocumentOut](
        items=[DocumentOut.model_validate(d) for d in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentDetail,
    responses=_ERRORS,
    summary="Document details, chunk count and latest processing job",
)
async def get_document(document_id: uuid.UUID, admin: HrAdminDep, db: TenantDb) -> DocumentDetail:
    document, chunk_count, job = await document_service.get_document(db, admin, document_id)
    return DocumentDetail(
        **DocumentOut.model_validate(document).model_dump(),
        chunk_count=chunk_count,
        latest_job=JobOut.model_validate(job) if job else None,
    )


@router.get(
    "/{document_id}/chunks",
    response_model=Page[ChunkOut],
    responses=_ERRORS,
    summary="How the document was split (for checking ingestion quality)",
)
async def list_chunks(
    document_id: uuid.UUID,
    admin: HrAdminDep,
    db: TenantDb,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ChunkOut]:
    chunks, total = await document_service.list_chunks(
        db, admin, document_id, limit=limit, offset=offset
    )
    return Page[ChunkOut](
        items=[ChunkOut.model_validate(c) for c in chunks], total=total, limit=limit, offset=offset
    )


@router.get(
    "/{document_id}/versions",
    response_model=list[DocumentOut],
    responses=_ERRORS,
    summary="All versions of this policy (same doc_code), newest first",
)
async def list_versions(
    document_id: uuid.UUID, admin: HrAdminDep, db: TenantDb
) -> list[DocumentOut]:
    versions = await document_service.list_versions(db, admin, document_id)
    return [DocumentOut.model_validate(d) for d in versions]


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRORS,
    summary="Delete a document version; its text leaves search immediately",
    description=(
        "Soft delete: the version is marked `deleted` and its chunks are removed in one "
        "transaction. Deleting the active version does not restore an older one. "
        "Returns 409 while the document is still processing."
    ),
)
async def delete_document(document_id: uuid.UUID, admin: HrAdminDep, db: TenantDb) -> Response:
    await document_service.delete_document(db, admin, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{document_id}/download",
    responses={200: {"content": {"application/pdf": {}}}, **error_responses(401, 404)},
    summary="Download the original file (employees: active policies only)",
)
async def download_document(
    document_id: uuid.UUID, user: CurrentUserDep, db: TenantDb, storage: StorageDep
) -> Response:
    document, content = await document_service.download(db, storage, user, document_id)
    return Response(
        content=content,
        media_type=document.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{document.file_name}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
