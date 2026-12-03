"""Adds metadata to chunks: which country a chunk applies to.

The country comes from the **heading path only** ("5 India > 5.1 Earned Leave",
"Holidays - London office"), not from the body text, which mentions countries in
passing and would cause wrong tags. No match means the chunk applies to everyone.
"""

import re
from typing import Final

from app.ingestion.types import ChunkDraft

_COUNTRY_PATTERNS: Final[list[tuple[str, re.Pattern[str]]]] = [
    ("IN", re.compile(r"\b(india|indian|bengaluru|bangalore|ahmedabad)\b", re.IGNORECASE)),
    ("GB", re.compile(r"\b(united kingdom|uk|england|britain|london)\b", re.IGNORECASE)),
    (
        "AE",
        re.compile(r"\b(united arab emirates|uae|dubai|abu dhabi)\b", re.IGNORECASE),
    ),
]


def detect_country(heading_path: str) -> str | None:
    """The country named deepest in the heading path, or None if none/ambiguous."""
    for part in reversed(heading_path.split(" > ")[1:]):  # skip the document title
        found = {code for code, pattern in _COUNTRY_PATTERNS if pattern.search(part)}
        if len(found) == 1:
            return found.pop()
        if len(found) > 1:
            return None  # e.g. "India and UK": applies to several countries
    return None


def enrich(chunks: list[ChunkDraft]) -> list[ChunkDraft]:
    for chunk in chunks:
        chunk.country = detect_country(chunk.heading_path)
    return chunks
