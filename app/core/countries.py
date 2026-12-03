"""Country names to ISO 3166-1 alpha-2 codes (for CSV imports)."""

from typing import Final

_NAMES: Final[dict[str, str]] = {
    "india": "IN",
    "united kingdom": "GB",
    "uk": "GB",
    "great britain": "GB",
    "united arab emirates": "AE",
    "uae": "AE",
}


def to_iso2(value: str) -> str | None:
    """'India' -> 'IN', 'in' -> 'IN'. None if unknown."""
    cleaned = value.strip()
    if len(cleaned) == 2 and cleaned.isalpha():
        return cleaned.upper()
    return _NAMES.get(cleaned.lower())
