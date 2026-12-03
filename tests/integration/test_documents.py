"""Document upload -> background ingestion -> chunks, versions, permissions, failures.

Uses the real Docling parser on small generated DOCX files (fast, no ML models) and
the fake embedder. Background tasks finish before the test client returns.
"""

import io
import zipfile

import pytest
from docx import Document as DocxDocument
from httpx import AsyncClient, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.db.repositories import job_repo
from app.db.session import create_engine, create_session_factory
from tests.integration.conftest import Account, invite_and_accept

pytestmark = pytest.mark.integration

FILLER = "Employees must follow this rule in all cases and ask HR when unsure. " * 4


def make_docx(*, el_days: int, extra: str = "") -> bytes:
    doc = DocxDocument()
    doc.add_heading("1. Purpose", level=1)
    doc.add_paragraph(f"This policy explains leave for all employees. {FILLER} {extra}")
    doc.add_heading("5. India", level=1)
    doc.add_heading("5.1 Earned leave", level=2)
    doc.add_paragraph(f"Entitlement: {el_days} working days of earned leave a year. {FILLER}")
    doc.add_heading("6. United Kingdom", level=1)
    doc.add_paragraph(f"UK employees receive 25 days of annual leave. {FILLER}")
    table = doc.add_table(rows=3, cols=2)
    for row, (a, b) in zip(
        table.rows, [("Grade", "Days"), ("L1", "25"), ("L5", "28")], strict=True
    ):
        row.cells[0].text, row.cells[1].text = a, b
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


async def upload(
    client: AsyncClient, account: Account, filename: str, content: bytes, **form: str
) -> Response:
    return await client.post(
        "/api/v1/documents",
        headers=account.headers,
        files={"file": (filename, content, DOCX_MIME)},
        data=form,
    )


async def test_upload_ingests_document_into_chunks(client: AsyncClient, acme: Account) -> None:
    response = await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    assert response.status_code == 202, response.text
    body = response.json()
    assert body["document"]["doc_code"] == "AC-HR-002"
    assert body["document"]["title"] == "Leave Policy"
    assert body["document"]["version"] == "3.0"
    assert body["job"]["status"] == "queued"

    job = (await client.get(f"/api/v1/jobs/{body['job']['id']}", headers=acme.headers)).json()
    assert job["status"] == "succeeded", job
    assert job["chunk_count"] >= 4

    doc_id = body["document"]["id"]
    detail = (await client.get(f"/api/v1/documents/{doc_id}", headers=acme.headers)).json()
    assert detail["status"] == "active"
    assert detail["chunk_count"] == job["chunk_count"]

    chunks = (await client.get(f"/api/v1/documents/{doc_id}/chunks", headers=acme.headers)).json()[
        "items"
    ]
    by_path = {c["heading_path"]: c for c in chunks}
    el = by_path["Leave Policy v3.0 > 5. India > 5.1 Earned leave"]
    assert el["section_no"] == "5.1"
    assert el["country"] == "IN"
    assert "18 working days" in el["content"]
    assert any(c["chunk_type"] == "table" and c["country"] == "GB" for c in chunks)


async def test_newer_version_supersedes_and_removes_old_chunks(
    client: AsyncClient, acme: Account, owner_engine: AsyncEngine
) -> None:
    old = (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v2.1.docx", make_docx(el_days=15))
    ).json()
    new = (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    ).json()

    old_doc = (
        await client.get(f"/api/v1/documents/{old['document']['id']}", headers=acme.headers)
    ).json()
    new_doc = (
        await client.get(f"/api/v1/documents/{new['document']['id']}", headers=acme.headers)
    ).json()
    assert old_doc["status"] == "superseded"
    assert old_doc["chunk_count"] == 0
    assert new_doc["status"] == "active"
    assert new_doc["supersedes_id"] == old["document"]["id"]

    # Only v3.0 text is searchable: "15 working days" is gone from the database.
    async with owner_engine.connect() as conn:
        contents = (await conn.execute(text("SELECT content FROM chunks"))).scalars().all()
    assert any("18 working days" in c for c in contents)
    assert not any("15 working days" in c for c in contents)

    active = (
        await client.get("/api/v1/documents", headers=acme.headers, params={"status": "active"})
    ).json()
    assert [d["version"] for d in active["items"]] == ["3.0"]


async def test_older_version_and_duplicate_file_are_rejected(
    client: AsyncClient, acme: Account
) -> None:
    content = make_docx(el_days=18)
    assert (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", content)
    ).status_code == 202

    older = await upload(client, acme, "AC-HR-002_Leave_Policy_v2.1.docx", make_docx(el_days=15))
    assert older.status_code == 409
    assert older.json()["details"]["active_version"] == "3.0"

    same_file = await upload(
        client, acme, "renamed_copy.docx", content, doc_code="AC-HR-777", title="X", version="1"
    )
    assert same_file.status_code == 409
    assert "already uploaded" in same_file.json()["message"]


async def test_versions_list_shows_every_version_newest_first(
    client: AsyncClient, acme: Account
) -> None:
    ids = {}
    for version, days in (("1.0", 10), ("1.9", 11), ("1.10", 12)):
        body = (
            await upload(
                client, acme, f"AC-HR-002_Leave_Policy_v{version}.docx", make_docx(el_days=days)
            )
        ).json()
        ids[version] = body["document"]["id"]
    await upload(client, acme, "AC-HR-009_Other_Policy_v1.docx", make_docx(el_days=1))

    response = await client.get(f"/api/v1/documents/{ids['1.0']}/versions", headers=acme.headers)
    assert response.status_code == 200, response.text
    versions = response.json()
    # 1.10 is newer than 1.9 (numeric ordering), and other policies are not included.
    assert [(v["version"], v["status"]) for v in versions] == [
        ("1.10", "active"),
        ("1.9", "superseded"),
        ("1.0", "superseded"),
    ]


async def test_delete_active_version_removes_it_from_search(
    client: AsyncClient, acme: Account, owner_engine: AsyncEngine
) -> None:
    old = (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v2.1.docx", make_docx(el_days=15))
    ).json()
    content = make_docx(el_days=18)
    new = (await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", content)).json()
    new_id = new["document"]["id"]

    response = await client.delete(f"/api/v1/documents/{new_id}", headers=acme.headers)
    assert response.status_code == 204, response.text

    # Its text is gone from the database, and nothing else was restored in its place.
    async with owner_engine.connect() as conn:
        assert (await conn.execute(text("SELECT count(*) FROM chunks"))).scalar_one() == 0
        row = (
            await conn.execute(
                text("SELECT status, deleted_at FROM documents WHERE id = :id"), {"id": new_id}
            )
        ).one()
        audit = (
            await conn.execute(
                text("SELECT details FROM audit_logs WHERE action = 'document.delete'")
            )
        ).scalar_one()
    assert row.status == "deleted"
    assert row.deleted_at is not None
    assert audit == {"doc_code": "AC-HR-002", "version": "3.0", "previous_status": "active"}

    # Hidden from every read; deleting twice is a 404.
    for path in (
        f"/api/v1/documents/{new_id}",
        f"/api/v1/documents/{new_id}/chunks",
        f"/api/v1/documents/{new_id}/versions",
        f"/api/v1/documents/{new_id}/download",
    ):
        assert (await client.get(path, headers=acme.headers)).status_code == 404, path
    assert (
        await client.delete(f"/api/v1/documents/{new_id}", headers=acme.headers)
    ).status_code == 404
    listed = (await client.get("/api/v1/documents", headers=acme.headers)).json()["items"]
    assert [(d["version"], d["status"]) for d in listed] == [("2.1", "superseded")]
    versions = (
        await client.get(
            f"/api/v1/documents/{old['document']['id']}/versions", headers=acme.headers
        )
    ).json()
    assert [v["version"] for v in versions] == ["2.1"]

    # The same file can be uploaded again and becomes the active version.
    again = await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", content)
    assert again.status_code == 202, again.text
    detail = (
        await client.get(
            f"/api/v1/documents/{again.json()['document']['id']}", headers=acme.headers
        )
    ).json()
    assert detail["status"] == "active"
    assert detail["chunk_count"] > 0


async def test_delete_superseded_version_keeps_active_one(
    client: AsyncClient, acme: Account
) -> None:
    old = (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v2.1.docx", make_docx(el_days=15))
    ).json()
    new = (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    ).json()

    response = await client.delete(
        f"/api/v1/documents/{old['document']['id']}", headers=acme.headers
    )
    assert response.status_code == 204

    detail = (
        await client.get(f"/api/v1/documents/{new['document']['id']}", headers=acme.headers)
    ).json()
    assert detail["status"] == "active"
    assert detail["chunk_count"] > 0


async def test_delete_is_refused_while_processing(
    client: AsyncClient, acme: Account, owner_engine: AsyncEngine
) -> None:
    body = (await upload(client, acme, "AC-HR-1_Policy_v1.docx", make_docx(el_days=1))).json()
    doc_id = body["document"]["id"]
    async with owner_engine.begin() as conn:
        await conn.execute(
            text("UPDATE documents SET status = 'processing' WHERE id = :id"), {"id": doc_id}
        )

    response = await client.delete(f"/api/v1/documents/{doc_id}", headers=acme.headers)
    assert response.status_code == 409
    assert response.json()["details"]["status"] == "processing"
    detail = (await client.get(f"/api/v1/documents/{doc_id}", headers=acme.headers)).json()
    assert detail["status"] == "processing"
    assert detail["chunk_count"] > 0


async def test_upload_validation(client: AsyncClient, acme: Account) -> None:
    fake_pdf = await client.post(
        "/api/v1/documents",
        headers=acme.headers,
        files={"file": ("AC-HR-1_Policy_v1.pdf", b"<html>hi</html>", "application/pdf")},
    )
    assert fake_pdf.status_code == 400
    no_meta = await upload(client, acme, "policy.docx", make_docx(el_days=1))
    assert no_meta.status_code == 400
    assert "doc_code" in no_meta.json()["message"]


async def test_unparseable_file_fails_job_with_readable_error(
    client: AsyncClient, acme: Account
) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:  # passes the signature check, but is junk
        archive.writestr("word/document.xml", "this is not word xml")
    response = await upload(client, acme, "AC-HR-9_Broken_v1.docx", buffer.getvalue())
    assert response.status_code == 202

    job = (
        await client.get(f"/api/v1/jobs/{response.json()['job']['id']}", headers=acme.headers)
    ).json()
    assert job["status"] == "failed"
    assert job["stage"] == "parse"
    assert "upload it again" in job["error_message"]
    detail = (
        await client.get(
            f"/api/v1/documents/{response.json()['document']['id']}", headers=acme.headers
        )
    ).json()
    assert detail["status"] == "failed"
    # A failed upload doesn't block a corrected re-upload of the same version.
    fixed = await upload(client, acme, "AC-HR-9_Broken_v1.docx", make_docx(el_days=3))
    assert fixed.status_code == 202


async def test_permissions_and_downloads(client: AsyncClient, acme: Account) -> None:
    worker = await invite_and_accept(client, acme, "worker@acme.example")
    assert (
        await upload(client, worker, "AC-HR-1_Policy_v1.docx", make_docx(el_days=1))
    ).status_code == 403
    assert (await client.get("/api/v1/documents", headers=worker.headers)).status_code == 403

    hr_doc = (await upload(client, acme, "AC-HR-3_Policy_v1.docx", make_docx(el_days=3))).json()
    hr_doc_id = hr_doc["document"]["id"]
    assert (
        await client.delete(f"/api/v1/documents/{hr_doc_id}", headers=worker.headers)
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/documents/{hr_doc_id}/versions", headers=worker.headers)
    ).status_code == 403

    old = (await upload(client, acme, "AC-HR-2_Leave_v1.docx", make_docx(el_days=10))).json()
    new = (await upload(client, acme, "AC-HR-2_Leave_v2.docx", make_docx(el_days=12))).json()

    # Employees can download the active version (for citations), not superseded ones.
    ok = await client.get(
        f"/api/v1/documents/{new['document']['id']}/download", headers=worker.headers
    )
    assert ok.status_code == 200
    assert ok.headers["content-type"] == DOCX_MIME
    assert 'filename="AC-HR-2_Leave_v2.docx"' in ok.headers["content-disposition"]
    assert ok.content[:2] == b"PK"
    hidden = await client.get(
        f"/api/v1/documents/{old['document']['id']}/download", headers=worker.headers
    )
    assert hidden.status_code == 404
    # HR can still download the old version.
    hr_old = await client.get(
        f"/api/v1/documents/{old['document']['id']}/download", headers=acme.headers
    )
    assert hr_old.status_code == 200


async def test_documents_are_isolated_between_companies(
    client: AsyncClient, acme: Account, globex: Account
) -> None:
    body = (await upload(client, acme, "AC-HR-1_Policy_v1.docx", make_docx(el_days=1))).json()
    doc_id, job_id = body["document"]["id"], body["job"]["id"]
    for path in (
        f"/api/v1/documents/{doc_id}",
        f"/api/v1/documents/{doc_id}/chunks",
        f"/api/v1/documents/{doc_id}/versions",
        f"/api/v1/documents/{doc_id}/download",
        f"/api/v1/jobs/{job_id}",
    ):
        assert (await client.get(path, headers=globex.headers)).status_code == 404, path
    # Another company can't delete it either, and it stays intact.
    assert (
        await client.delete(f"/api/v1/documents/{doc_id}", headers=globex.headers)
    ).status_code == 404
    detail = (await client.get(f"/api/v1/documents/{doc_id}", headers=acme.headers)).json()
    assert detail["status"] == "active"
    assert (await client.get("/api/v1/documents", headers=globex.headers)).json()["total"] == 0
    # Same doc_code and same file in another company is fine: tenants are independent.
    again = await upload(client, globex, "AC-HR-1_Policy_v1.docx", make_docx(el_days=1))
    assert again.status_code == 202


async def test_interrupted_jobs_are_failed_on_startup(
    client: AsyncClient, acme: Account, owner_engine: AsyncEngine, test_settings: Settings
) -> None:
    body = (await upload(client, acme, "AC-HR-1_Policy_v1.docx", make_docx(el_days=1))).json()
    # Simulate a crash mid-processing.
    async with owner_engine.begin() as conn:
        await conn.execute(text("UPDATE ingestion_jobs SET status = 'running'"))
        await conn.execute(text("UPDATE documents SET status = 'processing'"))

    engine = create_engine(test_settings)
    try:
        async with create_session_factory(engine)() as session:
            assert await job_repo.mark_interrupted(session) == 1
    finally:
        await engine.dispose()

    job = (await client.get(f"/api/v1/jobs/{body['job']['id']}", headers=acme.headers)).json()
    assert job["status"] == "failed"
    assert "server restart" in job["error_message"]
