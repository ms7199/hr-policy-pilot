"""DocumentParser interface and the Docling implementation.

Docling gives us reading order, heading levels and table structure for PDF and DOCX,
and runs OCR on pages that are images (the scanned insurance guide). Parsing is
CPU-heavy and blocking: callers run it in a worker thread.
"""

import json
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings
from app.ingestion.types import Block, ParsedDocument

# Pages with less extractable text than this are treated as scanned (OCR'd).
_MIN_TEXT_CHARS_PER_PAGE = 20


class DocumentParser(Protocol):
    def parse(self, path: Path) -> ParsedDocument: ...


class DoclingParser:
    def __init__(self, settings: Settings) -> None:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        pdf_options = PdfPipelineOptions(do_ocr=settings.ocr_enabled, do_table_structure=True)
        self._converter = DocumentConverter(
            allowed_formats=[InputFormat.PDF, InputFormat.DOCX],
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_options)},
        )

    def parse(self, path: Path) -> ParsedDocument:
        from docling_core.types.doc.items.node import DocItem
        from docling_core.types.doc.items.picture.picture import PictureItem
        from docling_core.types.doc.items.table.table import TableItem
        from docling_core.types.doc.items.text import SectionHeaderItem, TextItem, TitleItem
        from docling_core.types.doc.labels import DocItemLabel

        result = self._converter.convert(path, raises_on_error=True)
        doc = result.document
        ocr_pages = _scanned_pages(path) if path.suffix.lower() == ".pdf" else set()
        skip_labels = {DocItemLabel.PAGE_HEADER, DocItemLabel.PAGE_FOOTER}

        blocks: list[Block] = []
        picture_depth: int | None = None  # inside a picture: skip its text (chart labels)
        for item, depth in doc.iterate_items():
            if picture_depth is not None and depth > picture_depth:
                continue
            picture_depth = None
            if isinstance(item, PictureItem):
                picture_depth = depth
                continue  # charts are a known gap for now (facts only shown in a chart)
            if not isinstance(item, DocItem):
                continue
            page = item.prov[0].page_no if item.prov else None
            from_ocr = page in ocr_pages
            if isinstance(item, TableItem):
                markdown = item.export_to_markdown(doc=doc)
                blocks.append(Block("table", markdown, page=page, from_ocr=from_ocr))
            elif isinstance(item, TitleItem):
                continue  # the document title is added to every heading path already
            elif isinstance(item, SectionHeaderItem):
                blocks.append(
                    Block("heading", item.text, page=page, level=item.level, from_ocr=from_ocr)
                )
            elif isinstance(item, TextItem) and item.label not in skip_labels:
                blocks.append(Block("text", item.text, page=page, from_ocr=from_ocr))

        raw: dict[str, Any] = doc.export_to_dict()
        return ParsedDocument(
            blocks=blocks,
            page_count=len(doc.pages) or None,
            raw_json=json.dumps(raw).encode(),
        )


def _scanned_pages(path: Path) -> set[int]:
    """1-based numbers of PDF pages without a usable text layer."""
    import pypdfium2

    pdf = pypdfium2.PdfDocument(str(path))
    try:
        scanned: set[int] = set()
        for index in range(len(pdf)):
            page = pdf[index]
            text_page = page.get_textpage()
            if len(text_page.get_text_range().strip()) < _MIN_TEXT_CHARS_PER_PAGE:
                scanned.add(index + 1)
            text_page.close()
            page.close()
        return scanned
    finally:
        pdf.close()


def create_parser(settings: Settings) -> DocumentParser:
    return DoclingParser(settings)
