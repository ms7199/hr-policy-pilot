"""Seed demo data for local development: `make seed`.

Creates two companies through the same code paths as the API (so RLS applies):
- Zentrova Technologies: the 420 employees from the test dataset. Everyone in
  People Operations becomes an HR admin. All accounts are active with DEMO_PASSWORD.
- Northwind Traders: a small second tenant, used to check isolation.

Safe to run again: existing companies are left as they are. Refuses to run unless
APP_ENV=local, so demo passwords never reach a real deployment.
"""

import asyncio
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.principal import CurrentUser
from app.core.security import hash_password
from app.db.repositories import company_repo, employee_repo
from app.db.session import create_engine, create_session_factory
from app.db.tenant import bind_company
from app.services import employee_service

ROOT = Path(__file__).resolve().parents[1]
EMPLOYEES_CSV = ROOT / "data/Zentrova_HR_test_dataset/employee_data/employees.csv"
_NAMESPACE = uuid.UUID("6f1d3c2e-8a8b-4f5e-9c1d-2b7a4e6f8a90")


@dataclass(frozen=True)
class DemoCompany:
    slug: str
    name: str
    admin_email: str
    admin_name: str
    admin_country: str
    employees_csv: bytes | None = None
    hr_department: str | None = None

    @property
    def id(self) -> uuid.UUID:
        """Deterministic, so re-running the seed finds the same company."""
        return uuid.uuid5(_NAMESPACE, self.slug)


NORTHWIND_CSV = (
    b"employee_id,full_name,work_email,country,office,department,designation\n"
    b"NW001,Olivia Grant,olivia.grant@northwind.example,United Kingdom,London,Sales,Account Lead\n"
    b"NW002,Rahul Mehta,rahul.mehta@northwind.example,India,Pune,Finance,Analyst\n"
)

DEMO_ACCOUNTS = [
    ("hr.admin@zentrova.example", "Zentrova", "hr_admin", "IN", "Demo HR admin"),
    ("meera.krishnan@zentrova.example", "Zentrova", "hr_admin", "IN", "Chief People Officer"),
    ("aditya.nair@zentrova.example", "Zentrova", "employee", "IN", "India rules"),
    ("daniel.okafor@zentrova.example", "Zentrova", "employee", "GB", "UK rules"),
    ("maria.farouk@zentrova.example", "Zentrova", "employee", "AE", "UAE rules"),
    ("hr@northwind.example", "Northwind", "hr_admin", "GB", "Other tenant (isolation)"),
    ("olivia.grant@northwind.example", "Northwind", "employee", "GB", "Other tenant"),
]


async def _seed_company(settings: Settings, company: DemoCompany, password_hash: str) -> str:
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    try:
        async with factory() as session:
            await bind_company(session, company.id)
            if await company_repo.get(session, company_id=company.id) is not None:
                return f"{company.name}: already seeded, skipped"

            await company_repo.create(
                session, company_id=company.id, name=company.name, slug=company.slug
            )
            admin = await employee_repo.create(
                session,
                company_id=company.id,
                email=company.admin_email,
                full_name=company.admin_name,
                role="hr_admin",
                status="active",
                country=company.admin_country,
                password_hash=password_hash,
            )
            await session.commit()

            actor = CurrentUser(
                id=admin.id,
                company_id=company.id,
                role="hr_admin",
                email=admin.email,
                full_name=admin.full_name,
                country=admin.country,
            )
            created = 0
            if company.employees_csv:
                result = await employee_service.import_csv(
                    session,
                    settings,
                    actor,
                    company.employees_csv,
                    activate_with_password_hash=password_hash,
                )
                if result.errors:
                    raise RuntimeError(f"{company.name} import errors: {result.errors[:5]}")
                created = result.created
            promoted = 0
            if company.hr_department:
                promoted = await employee_repo.set_role_for_department(
                    session,
                    company_id=company.id,
                    department=company.hr_department,
                    role="hr_admin",
                )
                await session.commit()
            return f"{company.name}: 1 admin + {created} employees ({promoted} HR admins)"
    finally:
        await engine.dispose()


async def main() -> int:
    settings = get_settings()
    configure_logging(level="WARNING", json_logs=False)
    if settings.app_env != "local":
        print("Refusing to seed: APP_ENV must be 'local'.", file=sys.stderr)  # noqa: T201
        return 1
    if settings.demo_password is None or len(settings.demo_password.get_secret_value()) < 10:
        print("Set DEMO_PASSWORD (10+ characters) in .env first.", file=sys.stderr)  # noqa: T201
        return 1

    # One hash for every demo account: hashing 420 passwords separately is slow and pointless.
    password_hash = hash_password(settings.demo_password.get_secret_value())
    companies = [
        DemoCompany(
            slug="zentrova",
            name="Zentrova Technologies",
            admin_email="hr.admin@zentrova.example",
            admin_name="Demo HR Admin",
            admin_country="IN",
            employees_csv=EMPLOYEES_CSV.read_bytes(),
            hr_department="People Operations",
        ),
        DemoCompany(
            slug="northwind",
            name="Northwind Traders",
            admin_email="hr@northwind.example",
            admin_name="Northwind HR",
            admin_country="GB",
            employees_csv=NORTHWIND_CSV,
        ),
    ]
    for company in companies:
        print(await _seed_company(settings, company, password_hash))  # noqa: T201

    print("\nDemo logins (password = DEMO_PASSWORD in .env):")  # noqa: T201
    for email, tenant, role, country, note in DEMO_ACCOUNTS:
        print(f"  {email:<34} {tenant:<10} {role:<9} {country}  {note}")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
