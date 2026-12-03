"""Policy document uploads, reads and deletes.

Upload does the cheap checks up front (type, size, signature, duplicate, version) and
queues the heavy work; `ingestion_service.run_job` does the parsing in the background.
"""

import hashlib
import io
import re
import uuid
import zipfile
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import PurePath
from typing import Final

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.principal import CurrentUser
from app.db.models import Chunk, Document, IngestionJob
from app.db.repositories import audit_repo, chunk_repo, document_repo, job_repo
from app.storage import FileStorage

MIME_TYPES: Final = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
_VERSION = re.compile(r"^\d+(?:\.\d+){0,3}$")
_DOC_CODE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_FILENAME_CODE = re.compile(r"^(?P<code>[A-Za-z]+-[A-Za-z]+-\d+)[ _-]+(?P<rest>.+)$")
_FILENAME_VERSION = re.compile(r"[ _-]v(?P<version>\d+(?:\.\d+){0,3})(?=$|[ _-])", re.IGNORECASE)
_FILENAME_NOISE = re.compile(r"[ _-]+(superseded|scanned|draft|final|copy)$", re.IGNORECASE)


# ---------------------------------------------------------------------- metadata
@dataclass(frozen=True, slots=True)
class DocumentMeta:
    doc_code: str
    title: str
    version: str


def metadata_from_filename(filename: str) -> DocumentMeta | None:
    """'ZT-HR-002_Leave_Policy_v3.0.pdf' -> ('ZT-HR-002', 'Leave Policy', '3.0').

    Files without a version ('..._Holiday_Calendar_2027.pdf') get version 1.0.
    """
    match = _FILENAME_CODE.match(PurePath(filename).stem)
    if not match:
        return None
    rest = match.group("rest")
    version = "1.0"
    version_match = _FILENAME_VERSION.search(f"_{rest}")
    if version_match:
        version = version_match.group("version")
        rest = f"_{rest}"[: version_match.start()].lstrip("_")
    while _FILENAME_NOISE.search(rest):
        rest = _FILENAME_NOISE.sub("", rest)
    title = " ".join(rest.replace("_", " ").split())
    return DocumentMeta(match.group("code").upper(), title, version) if title else None


def version_key(version: str) -> list[int]:
    parts = [int(p) for p in version.split(".")]
    while len(parts) > 1 and parts[-1] == 0:  # "3.0" == "3"
        parts.pop()
    return parts


def is_newer(candidate: list[int], current: list[int]) -> bool:
    width = max(len(candidate), len(current))
    return candidate + [0] * (width - len(candidate)) > current + [0] * (width - len(current))


def _resolve_meta(
    filename: str, doc_code: str | None, title: str | None, version: str | None
) -> DocumentMeta:
    guessed = metadata_from_filename(filename)
    code = (doc_code or (guessed.doc_code if guessed else "")).strip().upper()
    final_title = (title or (guessed.title if guessed else "")).strip()
    final_version = (version or (guessed.version if guessed else "")).strip().lstrip("vV")
    if not code or not final_title or not final_version:
        raise BadRequestError(
            "Could not determine doc_code, title and version. Send them as form fields, or "
            "name the file like ZT-HR-002_Leave_Policy_v3.0.pdf."
        )
    if not _DOC_CODE.match(code):
        raise BadRequestError("doc_code may only contain letters, digits, '.', '_' and '-'.")
    if not _VERSION.match(final_version):
        raise BadRequestError("version must look like 3, 3.0 or 3.1.2.")
    return DocumentMeta(code, final_title[:300], final_version)


# ---------------------------------------------------------------------- file checks
def _check_file(filename: str, content: bytes, settings: Settings) -> str:
    """Validate and return the extension. Checks the real file signature, not just the name."""
    extension = PurePath(filename).suffix.lower().lstrip(".")
    if extension not in settings.allowed_extensions or extension not in MIME_TYPES:
        allowed = ", ".join(sorted(settings.allowed_extensions))
        raise BadRequestError(f"Unsupported file type. Allowed: {allowed}.")
    if not content:
        raise BadRequestError("The file is empty.")
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise BadRequestError(f"The file is larger than {settings.max_upload_mb} MB.")

    if extension == "pdf" and not content.startswith(b"%PDF-"):
        raise BadRequestError("This file is not a valid PDF.")
    if extension == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if "word/document.xml" not in archive.namelist():
                    raise BadRequestError("This file is not a valid Word document.")
        except zipfile.BadZipFile as exc:
            raise BadRequestError("This file is not a valid Word document.") from exc
    return extension


def _safe_filename(filename: str) -> str:
    name = PurePath(filename).name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip() or "document"
    return cleaned[:200]


# ---------------------------------------------------------------------- upload
async def upload(
    session: AsyncSession,
    settings: Settings,
    storage: FileStorage,
    actor: CurrentUser,
    *,
    filename: str,
    content: bytes,
    doc_code: str | None = None,
    title: str | None = None,
    version: str | None = None,
    effective_date: date | None = None,
) -> tuple[Document, IngestionJob]:
    extension = _check_file(filename, content, settings)
    meta = _resolve_meta(filename, doc_code, title, version)
    key = version_key(meta.version)
    file_hash = hashlib.sha256(content).hexdigest()

    duplicate = await document_repo.find_live_by_hash(
        session, company_id=actor.company_id, file_hash=file_hash
    )
    if duplicate is not None:
        raise ConflictError(
            "This exact file was already uploaded.",
            details={"document_id": str(duplicate.id), "status": duplicate.status},
        )
    active = await document_repo.get_active(
        session, company_id=actor.company_id, doc_code=meta.doc_code
    )
    if active is not None and not is_newer(key, active.version_key):
        raise ConflictError(
            f"{meta.doc_code} version {active.version} is already active. "
            "Upload a newer version, or delete the current one first.",
            details={"active_document_id": str(active.id), "active_version": active.version},
        )

    document_id = uuid.uuid4()
    storage_key = f"{actor.company_id}/{document_id}/original.{extension}"
    await storage.save(storage_key, content)
    try:
        document = await document_repo.create(
            session,
            company_id=actor.company_id,
            id=document_id,
            doc_code=meta.doc_code,
            title=meta.title,
            version=meta.version,
            version_key=key,
            status="processing",
            effective_date=effective_date,
            file_name=_safe_filename(filename),
            mime_type=MIME_TYPES[extension],
            file_size_bytes=len(content),
            file_hash=file_hash,
            storage_path=storage_key,
            uploaded_by=actor.id,
        )
        job = await job_repo.create(session, company_id=actor.company_id, document_id=document.id)
        await audit_repo.record(
            session,
            company_id=actor.company_id,
            actor_id=actor.id,
            action="document.upload",
            entity_type="document",
            entity_id=document.id,
            details={"doc_code": meta.doc_code, "version": meta.version},
        )
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        await storage.delete(storage_key)
        raise ConflictError("This file was uploaded at the same moment by someone else.") from exc
    except Exception:
        await session.rollback()
        await storage.delete(storage_key)
        raise
    return document, job


# ---------------------------------------------------------------------- reads
async def list_documents(
    session: AsyncSession,
    actor: CurrentUser,
    *,
    status: str | None,
    doc_code: str | None,
    limit: int,
    offset: int,
) -> tuple[list[Document], int]:
    return await document_repo.list_page(
        session,
        company_id=actor.company_id,
        status=status,
        doc_code=doc_code.upper() if doc_code else None,
        limit=limit,
        offset=offset,
    )


async def get_document(
    session: AsyncSession, actor: CurrentUser, document_id: uuid.UUID
) -> tuple[Document, int, IngestionJob | None]:
    document = await document_repo.get(
        session, company_id=actor.company_id, document_id=document_id
    )
    if document is None or document.status == "deleted":
        raise NotFoundError("Document not found.")
    chunk_count = await chunk_repo.count_for_document(
        session, company_id=actor.company_id, document_id=document_id
    )
    job = await job_repo.latest_for_document(
        session, company_id=actor.company_id, document_id=document_id
    )
    return document, chunk_count, job


async def list_chunks(
    session: AsyncSession, actor: CurrentUser, document_id: uuid.UUID, *, limit: int, offset: int
) -> tuple[list[Chunk], int]:
    document, chunk_count, _ = await get_document(session, actor, document_id)
    chunks = await chunk_repo.list_for_document(
        session, company_id=actor.company_id, document_id=document.id, limit=limit, offset=offset
    )
    return chunks, chunk_count


async def list_versions(
    session: AsyncSession, actor: CurrentUser, document_id: uuid.UUID
) -> list[Document]:
    """All versions of the same policy (same doc_code) as this document, newest first."""
    document, _, _ = await get_document(session, actor, document_id)
    return await document_repo.list_versions(
        session, company_id=actor.company_id, doc_code=document.doc_code
    )


# ---------------------------------------------------------------------- delete
async def delete_document(
    session: AsyncSession, actor: CurrentUser, document_id: uuid.UUID
) -> None:
    """Soft-delete a document and remove its chunks from search, in one transaction.

    Deleting the active version leaves the policy with no active version: the previous
    version's chunks were removed when it was superseded, so it is not restored.
    The original file is kept for the audit trail.
    """
    document = await document_repo.get(
        session, company_id=actor.company_id, document_id=document_id, for_update=True
    )
    if document is None or document.status == "deleted":
        raise NotFoundError("Document not found.")
    if document.status == "processing":
        raise ConflictError(
            "This document is still being processed. Wait for it to finish, then delete it.",
            details={"document_id": str(document.id), "status": document.status},
        )

    previous_status = document.status
    document.status = "deleted"
    document.deleted_at = datetime.now(UTC)
    await chunk_repo.delete_for_document(
        session, company_id=actor.company_id, document_id=document.id
    )
    await audit_repo.record(
        session,
        company_id=actor.company_id,
        actor_id=actor.id,
        action="document.delete",
        entity_type="document",
        entity_id=document.id,
        details={
            "doc_code": document.doc_code,
            "version": document.version,
            "previous_status": previous_status,
        },
    )
    await session.commit()


async def get_job(session: AsyncSession, actor: CurrentUser, job_id: uuid.UUID) -> IngestionJob:
    job = await job_repo.get(session, company_id=actor.company_id, job_id=job_id)
    if job is None:
        raise NotFoundError("Job not found.")
    return job


async def download(
    session: AsyncSession, storage: FileStorage, actor: CurrentUser, document_id: uuid.UUID
) -> tuple[Document, bytes]:
    """Employees can download active policies (for citations); HR can download any version."""
    document = await document_repo.get(
        session, company_id=actor.company_id, document_id=document_id
    )
    visible = document is not None and (
        document.status == "active" or (actor.is_hr_admin and document.status != "deleted")
    )
    if document is None or not visible:
        raise NotFoundError("Document not found.")
    return document, await storage.read(document.storage_path)
