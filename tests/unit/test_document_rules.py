"""Upload rules: metadata from file names, version ordering, file signature checks."""

import io
import zipfile

import pytest

from app.core.config import Settings
from app.core.exceptions import BadRequestError
from app.services.document_service import (
    _check_file,
    _resolve_meta,
    is_newer,
    metadata_from_filename,
    version_key,
)


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("ZT-HR-002_Leave_Policy_v3.0.pdf", ("ZT-HR-002", "Leave Policy", "3.0")),
        ("ZT-HR-002_Leave_Policy_v2.1_SUPERSEDED.pdf", ("ZT-HR-002", "Leave Policy", "2.1")),
        (
            "ZT-HR-008_Compensation_Payroll_and_Benefits_v3.2.pdf",
            ("ZT-HR-008", "Compensation Payroll and Benefits", "3.2"),
        ),
        ("ZT-HR-012_Holiday_Calendar_2027.pdf", ("ZT-HR-012", "Holiday Calendar 2027", "1.0")),
        (
            "ZT-HR-013_Medical_Insurance_Benefits_Guide_2026-27_SCANNED.pdf",
            ("ZT-HR-013", "Medical Insurance Benefits Guide 2026-27", "1.0"),
        ),
        ("zt-hr-005 Attendance v2.3.docx", ("ZT-HR-005", "Attendance", "2.3")),
    ],
)
def test_metadata_from_dataset_filenames(filename: str, expected: tuple[str, str, str]) -> None:
    meta = metadata_from_filename(filename)
    assert meta is not None
    assert (meta.doc_code, meta.title, meta.version) == expected


def test_unrecognised_filename_needs_form_fields() -> None:
    assert metadata_from_filename("policy.pdf") is None
    with pytest.raises(BadRequestError):
        _resolve_meta("policy.pdf", None, None, None)
    meta = _resolve_meta("policy.pdf", "hr-9", "Travel", "v2")
    assert (meta.doc_code, meta.title, meta.version) == ("HR-9", "Travel", "2")


def test_form_fields_override_filename() -> None:
    meta = _resolve_meta("ZT-HR-002_Leave_Policy_v3.0.pdf", None, "Leave & Time Off", "3.1")
    assert (meta.doc_code, meta.title, meta.version) == ("ZT-HR-002", "Leave & Time Off", "3.1")


def test_invalid_version_rejected() -> None:
    with pytest.raises(BadRequestError, match="version"):
        _resolve_meta("x.pdf", "A-1", "T", "three")


def test_version_ordering() -> None:
    assert version_key("3.0") == [3] == version_key("3")
    assert is_newer(version_key("3.10"), version_key("3.9"))
    assert is_newer(version_key("3.0.1"), version_key("3"))
    assert not is_newer(version_key("3.0"), version_key("3"))
    assert not is_newer(version_key("2.1"), version_key("3.0"))


def _docx_bytes(with_document_xml: bool = True) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml" if with_document_xml else "other.xml", "<x/>")
    return buffer.getvalue()


def test_file_signature_checks(test_settings: Settings) -> None:
    assert _check_file("a.pdf", b"%PDF-1.7 ...", test_settings) == "pdf"
    assert _check_file("a.DOCX", _docx_bytes(), test_settings) == "docx"
    for name, content, message in [
        ("a.exe", b"MZ", "Unsupported file type"),
        ("a.pdf", b"", "empty"),
        ("a.pdf", b"<html>not a pdf</html>", "not a valid PDF"),
        ("a.docx", b"%PDF-1.7", "not a valid Word"),
        ("a.docx", _docx_bytes(with_document_xml=False), "not a valid Word"),
    ]:
        with pytest.raises(BadRequestError, match=message):
            _check_file(name, content, test_settings)


def test_file_size_limit(test_settings: Settings) -> None:
    too_big = b"%PDF-" + b"0" * (test_settings.max_upload_mb * 1024 * 1024)
    with pytest.raises(BadRequestError, match="larger than"):
        _check_file("a.pdf", too_big, test_settings)
