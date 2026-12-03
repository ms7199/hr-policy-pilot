"""Retrieval through POST /api/v1/search: filters, versions, tenants, permissions.

Uses the fake embedder and fake (word-overlap) reranker: these tests check what is
searchable, not ranking quality (that is `make eval-retrieval`).
"""

import pytest
from httpx import AsyncClient, Response

from tests.integration.conftest import Account, invite_and_accept
from tests.integration.test_documents import make_docx, upload

pytestmark = pytest.mark.integration


async def search(
    client: AsyncClient, account: Account, query: str, country: str | None = None
) -> Response:
    body = {"query": query} | ({"country": country} if country else {})
    return await client.post("/api/v1/search", headers=account.headers, json=body)


def contents(response: Response) -> list[str]:
    body = response.json()
    return [hit["content"] for hit in body["results"] + body["below_threshold"]]


async def test_search_finds_country_and_company_wide_passages(
    client: AsyncClient, acme: Account
) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))

    india = await search(client, acme, "earned leave working days a year", country="IN")
    assert india.status_code == 200, india.text
    body = india.json()
    assert body["found"] is True
    assert body["country"] == "IN"
    top = body["results"][0]
    assert top["doc_code"] == "AC-HR-002"
    assert top["version"] == "3.0"
    assert top["section_no"] == "5.1"
    assert "18 working days" in top["content"]
    assert top["rerank_score"] >= body["threshold"]
    assert set(body["timings_ms"]) == {"embed", "keyword", "vector", "rerank"}
    # India employees never see UK-only passages.
    assert all(hit["country"] in (None, "IN") for hit in body["results"] + body["below_threshold"])

    uk = await search(client, acme, "earned leave working days a year", country="GB")
    uk_hits = uk.json()["results"] + uk.json()["below_threshold"]
    assert uk_hits, uk.text
    assert all(hit["country"] in (None, "GB") for hit in uk_hits)
    assert not any("18 working days" in c for c in contents(uk))


async def test_search_defaults_to_the_callers_country(client: AsyncClient, acme: Account) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    response = await search(client, acme, "earned leave")
    assert response.json()["country"] == "IN"  # the acme HR admin signs up in India


async def test_only_active_versions_are_searchable(client: AsyncClient, acme: Account) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v2.1.docx", make_docx(el_days=15))
    new = (
        await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    ).json()

    found = contents(await search(client, acme, "earned leave working days", country="IN"))
    assert any("18 working days" in c for c in found)
    assert not any("15 working days" in c for c in found)

    # After deleting the only active version, nothing from this policy is found.
    await client.delete(f"/api/v1/documents/{new['document']['id']}", headers=acme.headers)
    after = await search(client, acme, "earned leave working days", country="IN")
    assert after.json()["found"] is False
    assert contents(after) == []


async def test_unrelated_question_finds_nothing(client: AsyncClient, acme: Account) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    response = await search(client, acme, "quantum spaceship banana", country="IN")
    assert response.status_code == 200
    assert response.json()["found"] is False
    assert response.json()["results"] == []


async def test_search_is_isolated_between_companies(
    client: AsyncClient, acme: Account, globex: Account
) -> None:
    await upload(client, acme, "AC-HR-002_Leave_Policy_v3.0.docx", make_docx(el_days=18))
    response = await search(client, globex, "earned leave working days", country="IN")
    assert response.status_code == 200
    assert response.json()["found"] is False
    assert contents(response) == []


async def test_search_permissions_and_validation(client: AsyncClient, acme: Account) -> None:
    worker = await invite_and_accept(client, acme, "worker@acme.example")
    assert (await search(client, worker, "earned leave")).status_code == 403
    assert (await search(client, acme, "")).status_code == 422
    assert (await search(client, acme, "   ")).status_code == 400
    assert (await search(client, acme, "x" * 501)).status_code == 400
    assert (await search(client, acme, "leave", country="India")).status_code == 422
