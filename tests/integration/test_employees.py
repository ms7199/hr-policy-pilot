"""Employee management: permissions, listing, updates, invites, CSV import."""

import pytest
from httpx import AsyncClient

from tests.integration.conftest import ROOT, Account, invite_and_accept

pytestmark = pytest.mark.integration

ZENTROVA_BYTES = (ROOT / "data/Zentrova_HR_test_dataset/employee_data/employees.csv").read_bytes()

SMALL_CSV = (
    "employee_id,full_name,work_email,country,office,department,designation,grade,"
    "manager_id,date_of_joining,employment_type,employment_status,work_arrangement\n"
    "E1,Asha Rao,asha@acme.example,India,Bengaluru,Engineering,Lead,L5,,2020-01-06,"
    "Permanent,Confirmed,Hybrid\n"
    "E2,Ben Cole,ben@acme.example,United Kingdom,London,Engineering,Engineer,L3,E1,"
    "2022-03-01,Permanent,Confirmed,Remote\n"
    "E3,Bad Country,bad@acme.example,Atlantis,,,,,,,,,\n"
    "E4,Dup Email,asha@acme.example,India,,,,,,,,,\n"
    "E5,Bad Date,date@acme.example,India,,,,,,01/02/2020,,,\n"
)


async def _upload(client: AsyncClient, admin: Account, content: bytes) -> dict:  # type: ignore[type-arg]
    response = await client.post(
        "/api/v1/employees/import",
        headers=admin.headers,
        files={"file": ("employees.csv", content, "text/csv")},
    )
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


async def test_employees_cannot_use_hr_endpoints(client: AsyncClient, acme: Account) -> None:
    worker = await invite_and_accept(client, acme, "worker@acme.example")
    for method, path in [
        ("GET", "/api/v1/employees"),
        ("POST", "/api/v1/employees/invite"),
        ("GET", f"/api/v1/employees/{acme.employee_id}"),
    ]:
        response = await client.request(method, path, headers=worker.headers, json={})
        assert response.status_code == 403, (method, path)
        assert response.json()["code"] == "forbidden"


async def test_import_small_csv_reports_errors_and_links_managers(
    client: AsyncClient, acme: Account
) -> None:
    result = await _upload(client, acme, SMALL_CSV.encode())
    assert result["created"] == 2
    assert result["skipped_existing"] == 0
    assert [(e["row"], e["emp_code"]) for e in result["errors"]] == [
        (4, "E3"),
        (5, "E4"),
        (6, "E5"),
    ]
    assert len(result["invites"]) == 2

    listing = (
        await client.get("/api/v1/employees", headers=acme.headers, params={"q": "Ben"})
    ).json()
    ben = listing["items"][0]
    asha = (
        await client.get("/api/v1/employees", headers=acme.headers, params={"q": "Asha"})
    ).json()["items"][0]
    assert ben["country"] == "GB"
    assert ben["status"] == "invited"
    assert ben["manager_id"] == asha["id"]

    # Re-running the same import is safe.
    again = await _upload(client, acme, SMALL_CSV.encode())
    assert again["created"] == 0
    assert again["skipped_existing"] == 2


async def test_import_rejects_missing_columns(client: AsyncClient, acme: Account) -> None:
    response = await client.post(
        "/api/v1/employees/import",
        headers=acme.headers,
        files={"file": ("x.csv", b"name,email\nA,a@b.example\n", "text/csv")},
    )
    assert response.status_code == 400
    assert response.json()["details"]["missing_columns"] == [
        "employee_id",
        "full_name",
        "work_email",
        "country",
    ]


async def test_import_full_zentrova_dataset(client: AsyncClient, acme: Account) -> None:
    result = await _upload(client, acme, ZENTROVA_BYTES)
    assert result["created"] == 420
    assert result["errors"] == []

    page = (
        await client.get(
            "/api/v1/employees",
            headers=acme.headers,
            params={"country": "AE", "limit": 10, "offset": 0},
        )
    ).json()
    assert page["total"] == 44
    assert len(page["items"]) == 10


async def test_cannot_remove_own_admin_access(client: AsyncClient, acme: Account) -> None:
    response = await client.patch(
        f"/api/v1/employees/{acme.employee_id}", headers=acme.headers, json={"role": "employee"}
    )
    assert response.status_code == 400


async def test_promote_employee_to_hr_admin(client: AsyncClient, acme: Account) -> None:
    worker = await invite_and_accept(client, acme, "worker@acme.example")
    assert (await client.get("/api/v1/employees", headers=worker.headers)).status_code == 403

    promoted = await client.patch(
        f"/api/v1/employees/{worker.employee_id}", headers=acme.headers, json={"role": "hr_admin"}
    )
    assert promoted.json()["role"] == "hr_admin"
    # Takes effect with the same token, without logging in again.
    assert (await client.get("/api/v1/employees", headers=worker.headers)).status_code == 200


async def test_reissued_invite_invalidates_old_link(client: AsyncClient, acme: Account) -> None:
    invited = (
        await client.post(
            "/api/v1/employees/invite",
            headers=acme.headers,
            json={"email": "slow@acme.example", "full_name": "Slow", "country": "IN"},
        )
    ).json()
    old_token = invited["invite"]["invite_url"].split("token=")[1]
    new_link = await client.post(
        f"/api/v1/employees/{invited['employee']['id']}/invite", headers=acme.headers
    )
    assert new_link.status_code == 201
    new_token = new_link.json()["invite_url"].split("token=")[1]

    old = await client.post(
        "/api/v1/auth/accept-invite", json={"token": old_token, "password": "Another-Pass-77"}
    )
    new = await client.post(
        "/api/v1/auth/accept-invite", json={"token": new_token, "password": "Another-Pass-77"}
    )
    assert (old.status_code, new.status_code) == (400, 200)


async def test_invite_duplicate_email_conflicts(client: AsyncClient, acme: Account) -> None:
    body = {"email": "dup@acme.example", "full_name": "Dup", "country": "IN"}
    first = await client.post("/api/v1/employees/invite", headers=acme.headers, json=body)
    second = await client.post("/api/v1/employees/invite", headers=acme.headers, json=body)
    assert (first.status_code, second.status_code) == (201, 409)
