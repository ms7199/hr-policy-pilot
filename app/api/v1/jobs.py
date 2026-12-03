"""Ingestion job status (HR admins)."""

import uuid

from fastapi import APIRouter

from app.api.deps import HrAdminDep, TenantDb
from app.schemas.common import error_responses
from app.schemas.document import JobOut
from app.services import document_service

router = APIRouter(prefix="/jobs", tags=["documents"])


@router.get(
    "/{job_id}",
    response_model=JobOut,
    responses=error_responses(401, 403, 404),
    summary="Processing status: queued, running (with stage), succeeded or failed",
)
async def get_job(job_id: uuid.UUID, admin: HrAdminDep, db: TenantDb) -> JobOut:
    return JobOut.model_validate(await document_service.get_job(db, admin, job_id))
