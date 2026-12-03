"""Ask a policy question; get an answer with citations, or a "contact HR" fallback."""

import uuid

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, examples=["How many sick days do I get?"])


class Citation(BaseModel):
    number: int = Field(description="Footnote number, 1-based, in the order cited")
    chunk_id: uuid.UUID
    document_id: uuid.UUID = Field(description="Download via /documents/{id}/download")
    doc_code: str = Field(examples=["ZT-HR-002"])
    title: str = Field(examples=["Leave Policy"])
    version: str = Field(examples=["3.0"])
    section_no: str | None = Field(examples=["6.2"])
    section_title: str | None = Field(examples=["Sickness absence and sick pay"])
    heading_path: str
    page_start: int | None
    page_end: int | None
    country: str | None = Field(description="null = company-wide")
    quote: str = Field(description="The cited policy passage")


class ChatResponse(BaseModel):
    query_id: uuid.UUID = Field(description="Id of this question in the log (for feedback)")
    answer: str
    found: bool = Field(description="False: not covered by the policies; the answer points to HR")
    country: str = Field(description="Answered for this country plus company-wide rules")
    citations: list[Citation]
