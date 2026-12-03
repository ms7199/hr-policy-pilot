"""Retrieval test search (HR): which policy passages a question finds, with scores."""

import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import CountryCode


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, examples=["How many days of earned leave do I get in India?"])
    country: CountryCode | None = Field(
        default=None,
        description="Search as an employee of this country. Defaults to your own country.",
        examples=["IN"],
    )


class SearchHit(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    doc_code: str
    title: str
    version: str
    section_no: str | None
    section_title: str | None
    heading_path: str
    page_start: int | None
    page_end: int | None
    country: str | None = Field(description="null = company-wide")
    chunk_type: Literal["text", "table", "ocr", "chart"]
    content: str
    rerank_score: float | None = Field(description="Cross-encoder relevance, 0-1")
    rrf_score: float
    keyword_rank: int | None = Field(description="Rank in keyword search; null = not found")
    vector_rank: int | None = Field(description="Rank in vector search; null = not found")


class SearchResponse(BaseModel):
    query: str
    country: str
    found: bool = Field(description="False: nothing passed the relevance threshold")
    threshold: float
    results: list[SearchHit] = Field(description="Passages above the threshold, best first")
    below_threshold: list[SearchHit] = Field(
        description="The next best candidates that did not pass, for tuning"
    )
    timings_ms: dict[str, float]
