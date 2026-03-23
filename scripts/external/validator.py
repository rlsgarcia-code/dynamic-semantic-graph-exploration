from __future__ import annotations

import hashlib
import importlib.util
import zipfile
from dataclasses import dataclass
from pathlib import Path


PDF_READERS = ("pypdf", "PyPDF2")
OLE_HEADER = bytes.fromhex("D0CF11E0A1B11AE1")


@dataclass(slots=True)
class ValidationResult:
    status: str
    sha256: str | None
    size_bytes: int
    detail: dict[str, str]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_pdf_reader() -> type | None:
    for module_name in PDF_READERS:
        if not importlib.util.find_spec(module_name):
            continue
        module = __import__(module_name, fromlist=["PdfReader"])
        return getattr(module, "PdfReader", None)
    return None


def pdf_has_pages(path: Path) -> bool:
    try:
        content = path.read_bytes()
    except OSError:
        return False
    if not content.startswith(b"%PDF"):
        return False
    eof_markers = (b"%%EOF", b"startxref")
    return (b"/Type /Page" in content or b"/Count " in content) and any(
        marker in content for marker in eof_markers
    )


def _validate_pdf(path: Path, sha256: str, size_bytes: int) -> ValidationResult:
    reader_cls = _load_pdf_reader()
    if reader_cls is not None:
        try:
            reader = reader_cls(str(path))
            page_count = len(reader.pages)
            if page_count > 0:
                return ValidationResult(
                    status="valid",
                    sha256=sha256,
                    size_bytes=size_bytes,
                    detail={"validator": "pdf_reader", "page_count": str(page_count)},
                )
            return ValidationResult(
                status="pdf_corrupted",
                sha256=sha256,
                size_bytes=size_bytes,
                detail={"validator": "pdf_reader", "reason": "zero_pages"},
            )
        except Exception as exc:
            return ValidationResult(
                status="pdf_corrupted",
                sha256=sha256,
                size_bytes=size_bytes,
                detail={"validator": "pdf_reader", "reason": type(exc).__name__},
            )
    if pdf_has_pages(path):
        return ValidationResult(
            status="valid",
            sha256=sha256,
            size_bytes=size_bytes,
            detail={"validator": "basic_pdf_signature", "limitation": "parser_unavailable"},
        )
    return ValidationResult(
        status="pdf_validation_limited",
        sha256=sha256,
        size_bytes=size_bytes,
        detail={"validator": "basic_pdf_signature", "reason": "parser_unavailable_or_heuristic_failed"},
    )


def _validate_zip_like(path: Path, sha256: str, size_bytes: int) -> ValidationResult:
    try:
        with zipfile.ZipFile(path) as archive:
            bad_name = archive.testzip()
            if bad_name:
                return ValidationResult(
                    status="zip_corrupted",
                    sha256=sha256,
                    size_bytes=size_bytes,
                    detail={"validator": "zipfile", "reason": f"crc_failed:{bad_name}"},
                )
            names = set(archive.namelist())
    except zipfile.BadZipFile:
        return ValidationResult(
            status="zip_corrupted",
            sha256=sha256,
            size_bytes=size_bytes,
            detail={"validator": "zipfile", "reason": "bad_zip"},
        )
    suffix = path.suffix.lower()
    required_entries = {
        ".xlsx": {"[Content_Types].xml", "xl/workbook.xml"},
        ".docx": {"[Content_Types].xml", "word/document.xml"},
        ".pptx": {"[Content_Types].xml", "ppt/presentation.xml"},
        ".zip": set(),
    }.get(suffix, set())
    missing = sorted(entry for entry in required_entries if entry not in names)
    if missing:
        return ValidationResult(
            status="office_container_invalid" if suffix != ".zip" else "zip_corrupted",
            sha256=sha256,
            size_bytes=size_bytes,
            detail={"validator": "zipfile", "reason": "missing_entries", "entries": ",".join(missing)},
        )
    return ValidationResult(
        status="valid",
        sha256=sha256,
        size_bytes=size_bytes,
        detail={"validator": "zipfile", "entries_checked": str(len(required_entries))},
    )


def _validate_xls(path: Path, sha256: str, size_bytes: int) -> ValidationResult:
    try:
        header = path.read_bytes()[:8]
    except OSError:
        return ValidationResult(
            status="missing",
            sha256=sha256,
            size_bytes=size_bytes,
            detail={"validator": "ole_header", "reason": "read_failed"},
        )
    if header == OLE_HEADER:
        return ValidationResult(
            status="valid",
            sha256=sha256,
            size_bytes=size_bytes,
            detail={"validator": "ole_header", "limitation": "structure_not_fully_parsed"},
        )
    return ValidationResult(
        status="xls_corrupted",
        sha256=sha256,
        size_bytes=size_bytes,
        detail={"validator": "ole_header", "reason": "bad_header"},
    )


def validate_file_detailed(path: Path) -> ValidationResult:
    if not path.exists():
        return ValidationResult("missing", None, 0, {"reason": "file_missing"})
    size_bytes = path.stat().st_size
    if size_bytes <= 0:
        return ValidationResult("empty", None, size_bytes, {"reason": "empty_file"})
    digest = sha256_file(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _validate_pdf(path, digest, size_bytes)
    if suffix in {".zip", ".xlsx", ".docx", ".pptx"}:
        return _validate_zip_like(path, digest, size_bytes)
    if suffix == ".xls":
        return _validate_xls(path, digest, size_bytes)
    return ValidationResult("valid", digest, size_bytes, {"validator": "basic_size_hash"})


def validate_file(path: Path) -> tuple[str, str | None, int]:
    result = validate_file_detailed(path)
    return result.status, result.sha256, result.size_bytes
