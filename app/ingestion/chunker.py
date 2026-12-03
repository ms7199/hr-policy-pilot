"""Section-aware chunking.

Rules:
- A new chunk starts at every heading. Headings build a path such as
  "Leave Policy v3.0 > 5 India > 5.1 Earned Leave".
- Section numbers ("5.1", "5.1.2") set the heading depth when present; otherwise the
  parser's level is used.
- Text in one section is merged until it reaches `max_words`, then split at a
  paragraph boundary.
- Each table is its own chunk (answers often sit in one cell). Large tables are split
  by rows, repeating the header row so every piece still makes sense alone.
"""

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass

from app.ingestion.types import Block, ChunkDraft, ChunkType, ParsedDocument

_SECTION_NUMBER = re.compile(r"^\s*(?:section\s+)?(\d+(?:\.\d+)*)\.?\s+(.+)$", re.IGNORECASE)
_TOKENS_PER_WORD = 1.3
# Text chunks shorter than this are merged into a neighbour from the same section.
MIN_CHUNK_WORDS = 25


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text.split()) * _TOKENS_PER_WORD)


@dataclass(slots=True)
class _Heading:
    depth: int
    number: str | None
    title: str
    text: str


def _parse_heading(block: Block) -> _Heading:
    text = " ".join(block.text.split())
    match = _SECTION_NUMBER.match(text)
    if match:
        number, title = match.group(1), match.group(2).strip()
        return _Heading(depth=number.count(".") + 1, number=number, title=title, text=text)
    return _Heading(depth=block.level or 1, number=None, title=text, text=text)


def _is_parent(parent: str, child: str) -> bool:
    return child.startswith(parent + ".")


def _split_table(markdown: str, max_words: int) -> list[str]:
    lines = [line for line in markdown.strip().splitlines() if line.strip()]
    if len(markdown.split()) <= max_words or len(lines) <= 3:
        return [markdown.strip()]
    header = lines[:2] if set(lines[1].replace("|", "").strip()) <= set("-: ") else lines[:1]
    rows = lines[len(header) :]
    header_words = sum(len(h.split()) for h in header)
    pieces: list[str] = []
    current: list[str] = []
    words = header_words
    for row in rows:
        row_words = len(row.split())
        if current and words + row_words > max_words:
            pieces.append("\n".join([*header, *current]))
            current, words = [], header_words
        current.append(row)
        words += row_words
    if current:
        pieces.append("\n".join([*header, *current]))
    return pieces


class _Builder:
    def __init__(self, title: str, max_words: int) -> None:
        self.title = title
        self.max_words = max_words
        self.stack: list[_Heading] = []
        self.chunks: list[ChunkDraft] = []
        self._paragraphs: list[str] = []
        self._pages: list[int] = []
        self._ocr = False

    # ------------------------------------------------------------------ headings
    def heading(self, block: Block) -> None:
        self.flush()
        heading = _parse_heading(block)
        while self.stack and self.stack[-1].depth >= heading.depth:
            self.stack.pop()
        if heading.number:
            # "2.3" may only sit under "2" (or unnumbered headings), never under "1".
            # Guards against out-of-order reading in multi-column / OCR'd layouts.
            self.stack = [
                h for h in self.stack if h.number is None or _is_parent(h.number, heading.number)
            ]
        self.stack.append(heading)

    @property
    def heading_path(self) -> str:
        return " > ".join([self.title, *(h.text for h in self.stack)])

    def _section(self) -> tuple[str | None, str | None]:
        if not self.stack:
            return None, None
        numbered = next((h for h in reversed(self.stack) if h.number), None)
        return (numbered.number if numbered else None), self.stack[-1].title

    # ------------------------------------------------------------------ content
    def text(self, block: Block) -> None:
        words = len(block.text.split())
        if self._paragraphs and self._word_count() + words > self.max_words:
            self.flush()
        self._paragraphs.append(block.text.strip())
        if block.page is not None:
            self._pages.append(block.page)
        self._ocr = self._ocr or block.from_ocr

    def table(self, block: Block) -> None:
        self.flush()
        for piece in _split_table(block.text, self.max_words):
            pages = [block.page] if block.page is not None else []
            self._emit(piece, "table", pages)

    def flush(self) -> None:
        if self._paragraphs:
            chunk_type: ChunkType = "ocr" if self._ocr else "text"
            self._emit("\n\n".join(self._paragraphs), chunk_type, self._pages)
        self._paragraphs, self._pages, self._ocr = [], [], False

    def _word_count(self) -> int:
        return sum(len(p.split()) for p in self._paragraphs)

    def _emit(self, content: str, chunk_type: ChunkType, pages: list[int]) -> None:
        section_no, section_title = self._section()
        self.chunks.append(
            ChunkDraft(
                chunk_index=len(self.chunks),
                section_no=section_no,
                section_title=section_title,
                heading_path=self.heading_path,
                page_start=min(pages) if pages else None,
                page_end=max(pages) if pages else None,
                chunk_type=chunk_type,
                content=content,
                token_count=estimate_tokens(content),
                pages=sorted(set(pages)),
            )
        )


def chunk_document(parsed: ParsedDocument, *, title: str, max_words: int) -> list[ChunkDraft]:
    """Turn parsed blocks into section-aware chunks. `title` starts every heading path."""
    builder = _Builder(title, max_words)
    for block in _clean(parsed.blocks):
        if block.kind == "heading":
            builder.heading(block)
        elif block.kind == "table":
            builder.table(block)
        else:
            builder.text(block)
    builder.flush()
    return _merge_small(builder.chunks)


def _merge_small(chunks: list[ChunkDraft]) -> list[ChunkDraft]:
    """Fold short text fragments (captions, one-line notes) into a neighbouring chunk
    with the same heading path: previous one first, otherwise the next one."""
    merged: list[ChunkDraft] = []
    pending: ChunkDraft | None = None  # small fragment waiting for a following chunk
    for chunk in chunks:
        if pending is not None:
            if pending.heading_path == chunk.heading_path:
                _absorb(chunk, pending, prepend=True)
            else:
                merged.append(pending)
            pending = None
        small = chunk.chunk_type != "table" and len(chunk.content.split()) < MIN_CHUNK_WORDS
        if small and merged and merged[-1].heading_path == chunk.heading_path:
            _absorb(merged[-1], chunk, prepend=False)
        elif small:
            pending = chunk
        else:
            merged.append(chunk)
    if pending is not None:
        merged.append(pending)
    for index, chunk in enumerate(merged):
        chunk.chunk_index = index
    return merged


def _absorb(target: ChunkDraft, extra: ChunkDraft, *, prepend: bool) -> None:
    parts = [extra.content, target.content] if prepend else [target.content, extra.content]
    target.content = "\n\n".join(parts)
    target.pages = sorted(set(target.pages) | set(extra.pages))
    target.page_start = min(target.pages) if target.pages else None
    target.page_end = max(target.pages) if target.pages else None
    target.token_count = estimate_tokens(target.content)


_WORD = re.compile(r"[A-Za-z]+")


def looks_like_noise(text: str) -> bool:
    """OCR'd chart labels come out as letter fragments: 'da d s nl s ann a a'."""
    words = _WORD.findall(text)
    return len(words) >= 3 and sum(len(w) for w in words) / len(words) < 2.5


def _clean(blocks: Iterable[Block]) -> Iterable[Block]:
    for block in blocks:
        if not block.text.strip():
            continue
        if block.kind == "heading" and looks_like_noise(block.text):
            continue  # a bogus heading would also mislabel the text that follows it
        yield block
