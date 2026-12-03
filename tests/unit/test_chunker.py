"""Section-aware chunking and country tagging (pure functions, no models)."""

from app.ingestion.chunker import chunk_document, looks_like_noise
from app.ingestion.enricher import detect_country
from app.ingestion.pipeline import prepare_chunks
from app.ingestion.types import Block, ParsedDocument


def _doc(*blocks: Block) -> ParsedDocument:
    return ParsedDocument(blocks=list(blocks), page_count=None)


def _h(text: str, page: int | None = 1, level: int | None = None) -> Block:
    return Block("heading", text, page=page, level=level)


def _t(text: str, page: int | None = 1) -> Block:
    return Block("text", text, page=page)


LONG = "word " * 40  # above the small-chunk merge threshold


def test_heading_path_and_section_numbers() -> None:
    chunks = chunk_document(
        _doc(
            _h("5. India"),
            _t(LONG),
            _h("5.1 Earned leave"),
            _t(LONG),
            _h("6. United Kingdom"),
            _t(LONG),
        ),
        title="Leave Policy v3.0",
        max_words=300,
    )
    assert [(c.section_no, c.heading_path) for c in chunks] == [
        ("5", "Leave Policy v3.0 > 5. India"),
        ("5.1", "Leave Policy v3.0 > 5. India > 5.1 Earned leave"),
        ("6", "Leave Policy v3.0 > 6. United Kingdom"),
    ]
    assert chunks[1].section_title == "Earned leave"


def test_out_of_order_numbered_heading_does_not_get_wrong_parent() -> None:
    # Two-column OCR can read "2.3" before "2": it must not land under "1".
    chunks = chunk_document(
        _doc(_h("1. About"), _t(LONG), _h("2.3 Room rent"), _t(LONG)), title="Guide", max_words=300
    )
    assert chunks[1].heading_path == "Guide > 2.3 Room rent"


def test_unnumbered_headings_use_parser_level() -> None:
    chunks = chunk_document(
        _doc(
            _h("Benefits", level=1),
            _h("Dental", level=2),
            _t(LONG),
            _h("Vision", level=2),
            _t(LONG),
        ),
        title="T",
        max_words=300,
    )
    assert [c.heading_path for c in chunks] == ["T > Benefits > Dental", "T > Benefits > Vision"]


def test_long_section_is_split_at_paragraphs() -> None:
    paragraphs = [_t(f"para{i} " + "x " * 99) for i in range(5)]  # 100 words each
    chunks = chunk_document(_doc(_h("1. Rules"), *paragraphs), title="T", max_words=250)
    assert [len(c.content.split()) for c in chunks] == [200, 200, 100]
    assert all(c.heading_path == "T > 1. Rules" for c in chunks)


def test_tables_are_separate_and_large_ones_repeat_the_header() -> None:
    header = "| Grade | Limit |\n|---|---|\n"
    rows = "".join(f"| L{i} | {i * 100} rupees per night here |\n" for i in range(40))
    chunks = chunk_document(
        _doc(_h("3. Limits"), _t(LONG), Block("table", header + rows, page=2)),
        title="T",
        max_words=120,
    )
    tables = [c for c in chunks if c.chunk_type == "table"]
    assert len(tables) > 1
    assert all(t.content.startswith("| Grade | Limit |\n|---|---|") for t in tables)
    rows_seen = [line for t in tables for line in t.content.splitlines() if line.startswith("| L")]
    assert rows_seen == [f"| L{i} | {i * 100} rupees per night here |" for i in range(40)]
    assert tables[0].page_start == 2


def test_small_fragments_merge_into_same_section() -> None:
    chunks = chunk_document(
        _doc(
            _h("3. Summary"),
            Block("table", "| a | b |\n|---|---|\n| 1 | 2 |", page=2),
            _t("Table 1: Summary of leave.", page=2),  # caption: tiny
            _h("4. Next"),
            _t(LONG, page=3),
        ),
        title="T",
        max_words=300,
    )
    assert len(chunks) == 2
    assert chunks[0].chunk_type == "table"
    assert chunks[0].content.endswith("Table 1: Summary of leave.")
    assert [c.chunk_index for c in chunks] == [0, 1]


def test_gibberish_heading_from_chart_ocr_is_dropped() -> None:
    assert looks_like_noise("da d s nl s  ann a a")
    assert not looks_like_noise("5.1 Earned leave (EL)")
    chunks = chunk_document(
        _doc(_h("3. Summary"), _t(LONG), _h("da d s nl s ann a a"), _t("Figure 1: " + LONG)),
        title="T",
        max_words=1000,
    )
    assert {c.heading_path for c in chunks} == {"T > 3. Summary"}


def test_ocr_text_is_marked() -> None:
    chunks = chunk_document(
        _doc(_h("1. Cover"), Block("text", LONG, page=1, from_ocr=True)), title="T", max_words=300
    )
    assert chunks[0].chunk_type == "ocr"


def test_country_comes_from_heading_path_only() -> None:
    assert detect_country("Leave v3 > 5. India > 5.1 Earned leave") == "IN"
    assert detect_country("Leave v3 > 6. United Kingdom") == "GB"
    assert detect_country("Holidays > Dubai office") == "AE"
    assert detect_country("Leave v3 > 2. General rules") is None
    assert detect_country("Exit > 4. Notice periods: India and UK") is None  # several countries
    # The document title is ignored ("India Payroll Guide" applies to the whole doc's audience)
    assert detect_country("India Payroll Guide > 1. Purpose") is None
    # The deepest country wins.
    assert detect_country("Policy > 5. India > 5.4 Note for UK secondees") == "GB"


def test_prepare_chunks_tags_countries() -> None:
    chunks = prepare_chunks(
        _doc(_h("5. India"), _t(LONG), _h("7. United Arab Emirates"), _t(LONG)),
        title="Leave",
        max_words=300,
    )
    assert [c.country for c in chunks] == ["IN", "AE"]
    assert chunks[0].embedding_text.startswith("Leave > 5. India\n\n")
