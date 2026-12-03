"""Shared schemas: error response, pagination, country codes."""

from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

# ISO 3166-1 alpha-2, upper case (IN, GB, AE, ...)
CountryCode = Annotated[
    str, StringConstraints(to_upper=True, pattern=r"^[A-Za-z]{2}$", min_length=2, max_length=2)
]


class ErrorResponse(BaseModel):
    """Body of every error response from the API."""

    code: str = Field(examples=["not_found"])
    message: str = Field(examples=["The requested resource was not found."])
    request_id: str | None = Field(default=None, examples=["9f1c2e7a4b5d4c3e8a1b2c3d4e5f6a7b"])
    details: Any | None = None


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """OpenAPI `responses=` entry documenting the standard error body."""
    return {code: {"model": ErrorResponse} for code in status_codes}


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
