"""Signup, login, invites, password change, token handling."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.core.rate_limit import limiter
from app.main import create_app
from tests.integration.conftest import PASSWORD, Account, invite_and_accept, signup
from tests.utils import lifespan_client

pytestmark = pytest.mark.integration


async def test_signup_creates_company_and_hr_admin(client: AsyncClient, acme: Account) -> None:
    me = (await client.get("/api/v1/auth/me", headers=acme.headers)).json()
    assert me["role"] == "hr_admin"
    assert me["email"] == "hr@acme.example"
    assert me["company"] == {"id": acme.company_id, "name": "Acme Corp", "slug": "acme-corp"}


async def test_signup_with_existing_email_conflicts(client: AsyncClient, acme: Account) -> None:
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "company_name": "Other",
            "full_name": "X",
            "email": "HR@ACME.example",  # same email, different case
            "password": PASSWORD,
            "country": "IN",
        },
    )
    assert response.status_code == 409
    assert response.json()["code"] == "conflict"


async def test_same_company_name_gets_unique_slug(client: AsyncClient, acme: Account) -> None:
    other = await signup(client, "Acme Corp", "boss@acme2.example")
    me = (await client.get("/api/v1/auth/me", headers=other.headers)).json()
    assert me["company"]["slug"].startswith("acme-corp-")
    assert other.company_id != acme.company_id


async def test_signup_rejects_weak_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "company_name": "A",
            "full_name": "B",
            "email": "a@b.example",
            "password": "short",
            "country": "IN",
        },
    )
    assert response.status_code == 422


async def test_login_success_and_generic_failures(client: AsyncClient, acme: Account) -> None:
    ok = await client.post(
        "/api/v1/auth/login", json={"email": "hr@acme.example", "password": PASSWORD}
    )
    assert ok.status_code == 200
    assert ok.json()["token_type"] == "bearer"

    wrong_password = await client.post(
        "/api/v1/auth/login", json={"email": "hr@acme.example", "password": "nope-nope-nope"}
    )
    unknown_email = await client.post(
        "/api/v1/auth/login", json={"email": "ghost@acme.example", "password": PASSWORD}
    )
    # Same status and message either way: no hint whether the account exists.
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json()["message"] == unknown_email.json()["message"]


async def test_protected_route_requires_valid_token(
    client: AsyncClient, test_settings: Settings, acme: Account
) -> None:
    missing = await client.get("/api/v1/auth/me")
    assert missing.status_code == 401
    assert missing.headers["WWW-Authenticate"] == "Bearer"

    garbage = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer abc"})
    assert garbage.status_code == 401

    expired = jwt.encode(
        {
            "sub": acme.employee_id,
            "cid": acme.company_id,
            "role": "hr_admin",
            "iss": "policypilot",
            "iat": datetime.now(UTC) - timedelta(hours=2),
            "exp": datetime.now(UTC) - timedelta(hours=1),
        },
        test_settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert "expired" in response.json()["message"]

    forged = jwt.encode(
        {
            "sub": acme.employee_id,
            "cid": acme.company_id,
            "role": "hr_admin",
            "iss": "policypilot",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(hours=1),
        },
        "not-the-real-secret-not-the-real-secret",
        algorithm="HS256",
    )
    response = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


async def test_invite_flow_and_single_use(client: AsyncClient, acme: Account) -> None:
    invited = await client.post(
        "/api/v1/employees/invite",
        headers=acme.headers,
        json={"email": "priya@acme.example", "full_name": "Priya", "country": "IN"},
    )
    assert invited.status_code == 201
    assert invited.json()["employee"]["status"] == "invited"
    token = invited.json()["invite"]["invite_url"].split("token=")[1]

    # Invited (not yet active) employees can't log in.
    early = await client.post(
        "/api/v1/auth/login", json={"email": "priya@acme.example", "password": PASSWORD}
    )
    assert early.status_code == 401

    accepted = await client.post(
        "/api/v1/auth/accept-invite", json={"token": token, "password": PASSWORD}
    )
    assert accepted.status_code == 200

    me = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {accepted.json()['access_token']}"}
    )
    assert me.json()["role"] == "employee"

    reused = await client.post(
        "/api/v1/auth/accept-invite", json={"token": token, "password": PASSWORD}
    )
    assert reused.status_code == 400
    assert reused.json()["code"] == "invalid_invite"


async def test_expired_invite_is_rejected(
    client: AsyncClient, acme: Account, owner_engine: AsyncEngine
) -> None:
    invited = await client.post(
        "/api/v1/employees/invite",
        headers=acme.headers,
        json={"email": "late@acme.example", "full_name": "Late", "country": "IN"},
    )
    token = invited.json()["invite"]["invite_url"].split("token=")[1]
    async with owner_engine.begin() as conn:
        await conn.execute(text("UPDATE invites SET expires_at = now() - interval '1 minute'"))

    response = await client.post(
        "/api/v1/auth/accept-invite", json={"token": token, "password": PASSWORD}
    )
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_invite"


async def test_change_password(client: AsyncClient, acme: Account) -> None:
    wrong = await client.post(
        "/api/v1/auth/change-password",
        headers=acme.headers,
        json={"current_password": "not-it-at-all", "new_password": "Brand-New-Pass-1"},
    )
    assert wrong.status_code == 401

    ok = await client.post(
        "/api/v1/auth/change-password",
        headers=acme.headers,
        json={"current_password": PASSWORD, "new_password": "Brand-New-Pass-1"},
    )
    assert ok.status_code == 204

    old = await client.post("/api/v1/auth/login", json={"email": acme.email, "password": PASSWORD})
    new = await client.post(
        "/api/v1/auth/login", json={"email": acme.email, "password": "Brand-New-Pass-1"}
    )
    assert (old.status_code, new.status_code) == (401, 200)


async def test_disabled_account_is_locked_out_immediately(
    client: AsyncClient, acme: Account
) -> None:
    worker = await invite_and_accept(client, acme, "worker@acme.example")
    disabled = await client.patch(
        f"/api/v1/employees/{worker.employee_id}", headers=acme.headers, json={"status": "disabled"}
    )
    assert disabled.status_code == 200

    # Existing token stops working right away, and login fails.
    assert (await client.get("/api/v1/auth/me", headers=worker.headers)).status_code == 401
    login = await client.post(
        "/api/v1/auth/login", json={"email": worker.email, "password": PASSWORD}
    )
    assert login.status_code == 401


async def test_login_is_rate_limited(test_settings: Settings, migrated_db: None) -> None:
    # The limit string comes from process settings (RATE_LIMIT_AUTH, e.g. "10/minute").
    allowed = int(test_settings.rate_limit_auth.split("/")[0])
    limited = test_settings.model_copy(update={"rate_limit_enabled": True})
    limiter.reset()
    try:
        async with lifespan_client(create_app(limited)) as client:
            codes = [
                (
                    await client.post(
                        "/api/v1/auth/login", json={"email": "x@y.example", "password": "whatever"}
                    )
                ).status_code
                for _ in range(allowed + 1)
            ]
    finally:
        limiter.reset()
        limiter.enabled = False
    assert codes == [401] * allowed + [429]


# ---------------------------------------------------------------------- demo login
def _demo_app(test_settings: Settings, **overrides: object) -> FastAPI:
    settings = test_settings.model_copy(
        update={
            "demo_login_enabled": True,
            "demo_hr_email": "hr@acme.example",
            "demo_employee_email": "worker@acme.example",
            **overrides,
        }
    )
    return create_app(settings)


async def test_demo_login_is_off_by_default(client: AsyncClient, acme: Account) -> None:
    response = await client.post("/api/v1/auth/demo-login", json={"role": "hr_admin"})
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


async def test_demo_login_signs_in_the_configured_accounts(
    client: AsyncClient, acme: Account, test_settings: Settings
) -> None:
    await invite_and_accept(client, acme, "worker@acme.example")
    async with lifespan_client(_demo_app(test_settings)) as demo:
        for role, email in (("employee", "worker@acme.example"), ("hr_admin", "hr@acme.example")):
            response = await demo.post("/api/v1/auth/demo-login", json={"role": role})
            assert response.status_code == 200, response.text
            token = response.json()["access_token"]
            me = (
                await demo.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
            ).json()
            assert (me["email"], me["role"]) == (email, role)


async def test_demo_login_fails_cleanly_without_demo_accounts(
    test_settings: Settings, migrated_db: None
) -> None:
    async with lifespan_client(_demo_app(test_settings)) as demo:
        response = await demo.post("/api/v1/auth/demo-login", json={"role": "employee"})
    assert response.status_code == 404
    assert "not set up" in response.json()["message"]


async def test_demo_login_never_grants_a_role_the_button_did_not_ask_for(
    client: AsyncClient, acme: Account, test_settings: Settings
) -> None:
    # Misconfigured: the "employee" demo email points at an HR admin.
    app = _demo_app(test_settings, demo_employee_email="hr@acme.example")
    async with lifespan_client(app) as demo:
        response = await demo.post("/api/v1/auth/demo-login", json={"role": "employee"})
    assert response.status_code == 404


async def test_demo_login_rejects_unknown_roles(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/demo-login", json={"role": "superuser"})
    assert response.status_code == 422
