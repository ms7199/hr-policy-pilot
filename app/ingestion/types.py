"""Data passed between ingestion stages. Plain dataclasses, independent of Docling."""

from dataclasses import dataclass, field
from typing import Literal

BlockKind = Literal["heading", "text", "table"]
ChunkType = Literal["text", "table", "ocr", "chart"]


@dataclass(frozen=True, slots=True)
class Block:
    """One element of a parsed document, in reading order."""

    kind: BlockKind
    text: str  # tables: markdown
    page: int | None = None
    level: int | None = None  # headings only, if the parser knows it
    from_ocr: bool = False


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    blocks: list[Block]
    page_count: int | None
    raw_json: bytes | None = None  # parser's native output, cached so re-chunking skips parsing


@dataclass(slots=True)
class ChunkDraft:
    """A chunk before embedding."""

    chunk_index: int
    section_no: str | None
    section_title: str | None
    heading_path: str
    page_start: int | None
    page_end: int | None
    chunk_type: ChunkType
    content: str
    country: str | None = None
    token_count: int = 0
    pages: list[int] = field(default_factory=list)

    @property
    def embedding_text(self) -> str:
        """What gets embedded: the heading path gives the chunk its context."""
        return f"{self.heading_path}\n\n{self.content}" if self.heading_path else self.content
