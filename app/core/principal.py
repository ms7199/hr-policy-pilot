"""The authenticated caller, as seen by services."""

import uuid
from dataclasses import dataclass

from app.core.security import Role


@dataclass(frozen=True, slots=True)
class CurrentUser:
    id: uuid.UUID
    company_id: uuid.UUID
    role: Role
    email: str
    full_name: str
    country: str

    @property
    def is_hr_admin(self) -> bool:
        return self.role == "hr_admin"
