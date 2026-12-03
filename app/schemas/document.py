"""Document, ingestion job and chunk schemas."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DocumentStatus = Literal["processing", "active", "superseded", "failed", "deleted"]
JobStatus = Literal["queued", "running", "succeeded", "failed"]
JobStage = Literal["parse", "chunk", "embed", "store"]


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    doc_code: str = Field(examples=["ZT-HR-002"])
    title: str = Field(examples=["Leave Policy"])
    version: str = Field(examples=["3.0"])
    status: DocumentStatus
    supersedes_id: uuid.UUID | None
    effective_date: date | None
    file_name: str
    mime_type: str
    file_size_bytes: int
    page_count: int | None
    uploaded_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID
    status: JobStatus
    stage: JobStage | None = Field(description="Current stage, or where it failed.")
    error_message: str | None
    attempts: int
    chunk_count: int | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime


class UploadResponse(BaseModel):
    document: DocumentOut
    job: JobOut


class DocumentDetail(DocumentOut):
    chunk_count: int
    latest_job: JobOut | None


class ChunkOut(BaseModel):
    """A stored chunk, for checking how a document was split (no embedding)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    chunk_index: int
    section_no: str | None
    section_title: str | None
    heading_path: str
    page_start: int | None
    page_end: int | None
    country: str | None
    chunk_type: Literal["text", "table", "ocr", "chart"]
    token_count: int
    content: str
