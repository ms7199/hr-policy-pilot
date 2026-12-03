"""Background ingestion: parse -> chunk -> embed -> store, then activate the version.

Runs after the upload request has returned. Jobs are processed one at a time per
process (models are memory-heavy). Each stage is committed so HR can watch progress
via GET /jobs/{id}. Storing the chunks and switching the active version happen in
**one transaction**, so search never sees two versions, or none.
"""

import asyncio
import tempfile
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePath

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.logging import get_logger
from app.core.ml import ModelRegistry
from app.db.models import Document, IngestionJob
from app.db.repositories import audit_repo, chunk_repo, document_repo, job_repo
from app.db.tenant import bind_company
from app.ingestion.pipeline import chunk_rows, prepare_chunks
from app.services.document_service import is_newer
from app.storage import FileStorage

log = get_logger(__name__)


class IngestionError(Exception):
    """A failure with a message that is safe and useful to show HR."""


@dataclass(frozen=True, slots=True)
class IngestionContext:
    """Everything a background job needs (it outlives the upload request)."""

    settings: Settings
    session_factory: async_sessionmaker[AsyncSession]
    storage: FileStorage
    models: ModelRegistry
    lock: asyncio.Lock


async def run_job(ctx: IngestionContext, *, company_id: uuid.UUID, job_id: uuid.UUID) -> None:
    async with ctx.lock, ctx.session_factory() as session:
        await bind_company(session, company_id)
        job = await job_repo.get(session, company_id=company_id, job_id=job_id)
        if job is None or job.status != "queued":
            return
        document = await document_repo.get(
            session, company_id=company_id, document_id=job.document_id
        )
        if document is None:
            return

        document_id = document.id
        structlog_ctx = {"job_id": str(job_id), "document_id": str(document_id)}
        log.info("ingestion_started", **structlog_ctx, doc_code=document.doc_code)
        job.status, job.started_at, job.attempts = "running", datetime.now(UTC), job.attempts + 1
        try:
            chunk_count = await _process(ctx, session, job, document)
        except Exception as exc:
            failed_stage = job.stage  # read before rollback expires the object
            await session.rollback()
            message = (
                str(exc)
                if isinstance(exc, IngestionError)
                else "Processing failed unexpectedly. Check that the file opens correctly, "
                "then upload it again."
            )
            log.exception("ingestion_failed", **structlog_ctx, stage=failed_stage)
            await _mark_failed(session, company_id, job_id, document_id, message)
            return
        log.info("ingestion_succeeded", **structlog_ctx, chunks=chunk_count)


async def _set_stage(session: AsyncSession, job: IngestionJob, stage: str) -> None:
    job.stage = stage
    await session.commit()


async def _process(
    ctx: IngestionContext, session: AsyncSession, job: IngestionJob, document: Document
) -> int:
    settings = ctx.settings

    # 1. Parse (Docling needs a real file path)
    await _set_stage(session, job, "parse")
    content = await ctx.storage.read(document.storage_path)
    parser = await ctx.models.parser()
    suffix = PurePath(document.storage_path).suffix
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"original{suffix}"
        await asyncio.to_thread(path.write_bytes, content)
        parsed = await asyncio.to_thread(parser.parse, path)
    if parsed.raw_json:
        parsed_key = f"{document.company_id}/{document.id}/parsed.json"
        await ctx.storage.save(parsed_key, parsed.raw_json)
        document.parsed_path = parsed_key
    document.page_count = parsed.page_count

    # 2. Chunk + enrich
    await _set_stage(session, job, "chunk")
    drafts = prepare_chunks(
        parsed,
        title=f"{document.title} v{document.version}",
        max_words=settings.max_chunk_words,
    )
    if not drafts:
        raise IngestionError(
            "No text could be extracted from this document. If it is a scan, check that "
            "the pages are readable."
        )

    # 3. Embed
    await _set_stage(session, job, "embed")
    embedder = await ctx.models.embedder()
    vectors = await asyncio.to_thread(embedder.embed_documents, [d.embedding_text for d in drafts])

    # 4. Store + activate, atomically
    job.stage = "store"
    await session.flush()
    await chunk_repo.delete_for_document(
        session, company_id=document.company_id, document_id=document.id
    )
    await chunk_repo.insert_many(
        session,
        company_id=document.company_id,
        document_id=document.id,
        rows=chunk_rows(
            drafts,
            vectors,
            embedding_model=embedder.model_id,
            chunker_version=settings.chunker_version,
        ),
    )
    await _activate(session, document)
    job.status, job.chunk_count, job.finished_at = "succeeded", len(drafts), datetime.now(UTC)
    await session.commit()
    return len(drafts)


async def _activate(session: AsyncSession, document: Document) -> None:
    """Make this version the active one; supersede the previous active version."""
    current = await document_repo.get_active(
        session, company_id=document.company_id, doc_code=document.doc_code, for_update=True
    )
    if current is not None and current.id != document.id:
        if not is_newer(document.version_key, current.version_key):
            raise IngestionError(
                f"Version {current.version} of {document.doc_code} became active while this "
                f"file was processing, and it is not older than {document.version}."
            )
        current.status = "superseded"
        await chunk_repo.delete_for_document(
            session, company_id=current.company_id, document_id=current.id
        )
        # Flush now: the "one active version" unique index must never see two at once.
        await session.flush()
        document.supersedes_id = current.id
    document.status = "active"
    await audit_repo.record(
        session,
        company_id=document.company_id,
        actor_id=document.uploaded_by,
        action="document.replace" if current is not None else "document.activate",
        entity_type="document",
        entity_id=document.id,
        details={
            "doc_code": document.doc_code,
            "version": document.version,
            "superseded_version": current.version if current is not None else None,
        },
    )


async def _mark_failed(
    session: AsyncSession,
    company_id: uuid.UUID,
    job_id: uuid.UUID,
    document_id: uuid.UUID,
    message: str,
) -> None:
    job = await job_repo.get(session, company_id=company_id, job_id=job_id)
    document = await document_repo.get(session, company_id=company_id, document_id=document_id)
    if job is not None:
        job.status, job.error_message, job.finished_at = "failed", message, datetime.now(UTC)
    if document is not None and document.status == "processing":
        document.status = "failed"
    await chunk_repo.delete_for_document(session, company_id=company_id, document_id=document_id)
    await session.commit()
