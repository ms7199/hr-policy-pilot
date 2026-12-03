"""Passwords (Argon2), access tokens (JWT) and invite tokens.

Pure functions; no database access here.
"""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings
from app.core.exceptions import AuthenticationError

Role = Literal["hr_admin", "employee"]


def to_role(value: str) -> Role:
    """Narrow a stored role string; anything unexpected gets the least privilege."""
    return "hr_admin" if value == "hr_admin" else "employee"


_TOKEN_ISSUER = "policypilot"  # noqa: S105  # JWT "iss" claim, not a secret
_hasher = PasswordHasher()

# Verified against when the email doesn't exist, so a failed login takes the same
# time whether or not the account exists (no user enumeration by timing).
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


# ---------------------------------------------------------------------- passwords
def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


# ---------------------------------------------------------------------- access tokens
@dataclass(frozen=True, slots=True)
class TokenClaims:
    employee_id: uuid.UUID
    company_id: uuid.UUID
    role: Role


@dataclass(frozen=True, slots=True)
class AccessToken:
    token: str
    expires_in: int  # seconds


def create_access_token(claims: TokenClaims, settings: Settings) -> AccessToken:
    now = datetime.now(UTC)
    expires_in = settings.jwt_expire_minutes * 60
    payload = {
        "sub": str(claims.employee_id),
        "cid": str(claims.company_id),
        "role": claims.role,
        "iss": _TOKEN_ISSUER,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(
        payload, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm
    )
    return AccessToken(token=token, expires_in=expires_in)


def decode_access_token(token: str, settings: Settings) -> TokenClaims:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            issuer=_TOKEN_ISSUER,
            options={"require": ["sub", "cid", "role", "exp", "iat", "iss"]},
        )
        role = payload["role"]
        if role not in ("hr_admin", "employee"):
            raise AuthenticationError("Invalid token.")
        return TokenClaims(
            employee_id=uuid.UUID(payload["sub"]),
            company_id=uuid.UUID(payload["cid"]),
            role=role,
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Your session has expired. Please log in again.") from exc
    except (jwt.InvalidTokenError, ValueError, KeyError) as exc:
        raise AuthenticationError("Invalid token.") from exc


# ---------------------------------------------------------------------- invite tokens
def new_invite_token() -> tuple[str, str]:
    """Return (token for the link, SHA-256 hash to store). The raw token is never stored."""
    token = secrets.token_urlsafe(32)
    return token, hash_invite_token(token)


def hash_invite_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
