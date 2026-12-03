"""Bulk-ingest a folder of policies as a company's HR admin: `make ingest`.

Uses the same upload + background-job code as the API, one file at a time, and
prints a summary. Files are processed in name order, so an older version
(..._v2.1_SUPERSEDED.pdf) is ingested before the newer one replaces it.

    python -m scripts.ingest_folder <folder> [--as hr.admin@zentrova.example]
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.core.ml import ModelRegistry
from app.core.principal import CurrentUser
from app.core.security import to_role
from app.db.repositories import auth_repo, employee_repo, job_repo
from app.db.session import create_engine, create_session_factory
from app.db.tenant import bind_company
from app.services import document_service, ingestion_service
from app.services.ingestion_service import IngestionContext
from app.storage import create_storage


async def main(folder: Path, admin_email: str) -> int:
    settings = get_settings()
    configure_logging(level="WARNING", json_logs=False)
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    storage = create_storage(settings)
    ctx = IngestionContext(
        settings=settings,
        session_factory=factory,
        storage=storage,
        models=ModelRegistry(settings),
        lock=asyncio.Lock(),
    )
    files = await asyncio.to_thread(
        lambda: sorted(p for p in folder.iterdir() if p.suffix.lower() in {".pdf", ".docx"})
    )
    if not files:
        print(f"No PDF/DOCX files in {folder}", file=sys.stderr)  # noqa: T201
        return 1

    try:
        async with factory() as session:
            login = await auth_repo.find_login(session, email=admin_email)
            if login is None:
                print(f"No account {admin_email}; run `make seed` first.", file=sys.stderr)  # noqa: T201
                return 1
            await bind_company(session, login.company_id)
            admin = await employee_repo.get(
                session, company_id=login.company_id, employee_id=login.employee_id
            )
            if admin is None or admin.role != "hr_admin":
                print(f"{admin_email} is not an HR admin.", file=sys.stderr)  # noqa: T201
                return 1
            actor = CurrentUser(
                id=admin.id,
                company_id=admin.company_id,
                role=to_role(admin.role),
                email=admin.email,
                full_name=admin.full_name,
                country=admin.country,
            )

        print(f"Ingesting {len(files)} files as {admin_email} (models load on first file)\n")  # noqa: T201
        for path in files:
            started = time.perf_counter()
            async with factory() as session:
                await bind_company(session, actor.company_id)
                try:
                    _, job = await document_service.upload(
                        session,
                        settings,
                        storage,
                        actor,
                        filename=path.name,
                        content=await asyncio.to_thread(path.read_bytes),
                    )
                except AppError as exc:
                    print(f"  SKIP  {path.name}: {exc.message}")  # noqa: T201
                    continue
            await ingestion_service.run_job(ctx, company_id=actor.company_id, job_id=job.id)
            async with factory() as session:
                await bind_company(session, actor.company_id)
                done = await job_repo.get(session, company_id=actor.company_id, job_id=job.id)
            seconds = time.perf_counter() - started
            if done is not None and done.status == "succeeded":
                print(f"  OK    {path.name}: {done.chunk_count} chunks ({seconds:.0f}s)")  # noqa: T201
            else:
                error = done.error_message if done else "job missing"
                print(f"  FAIL  {path.name}: {error} ({seconds:.0f}s)")  # noqa: T201
        return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--as", dest="admin_email", default="hr.admin@zentrova.example")
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args.folder, args.admin_email)))
