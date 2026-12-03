"""Employees. Also the login identity (email + password hash)."""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDPkMixin, check_in

ROLES: Final = ("hr_admin", "employee")
STATUSES: Final = ("invited", "active", "disabled")


class Employee(UUIDPkMixin, TenantMixin, TimestampMixin, Base):
    __tablename__ = "employees"
    __table_args__ = (
        UniqueConstraint("company_id", "emp_code"),
        CheckConstraint(check_in("role", ROLES), name="role"),
        CheckConstraint(check_in("status", STATUSES), name="status"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("country ~ '^[A-Z]{2}$'", name="country_iso2"),
    )

    emp_code: Mapped[str | None] = mapped_column(String(32))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    full_name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20), server_default="employee")
    status: Mapped[str] = mapped_column(String(20), server_default="invited")
    country: Mapped[str] = mapped_column(String(2))
    office: Mapped[str | None] = mapped_column(String(100))
    department: Mapped[str | None] = mapped_column(String(100))
    designation: Mapped[str | None] = mapped_column(String(150))
    grade: Mapped[str | None] = mapped_column(String(20))
    manager_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("employees.id", ondelete="SET NULL")
    )
    date_of_joining: Mapped[date | None] = mapped_column(Date)
    employment_type: Mapped[str | None] = mapped_column(String(50))
    employment_status: Mapped[str | None] = mapped_column(String(50))
    work_arrangement: Mapped[str | None] = mapped_column(String(50))
    password_hash: Mapped[str | None] = mapped_column(Text)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
