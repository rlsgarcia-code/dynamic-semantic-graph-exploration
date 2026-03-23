from __future__ import annotations

import csv
import importlib.util
import mimetypes
import subprocess
import zipfile
from dataclasses import dataclass
from pathlib import Path
from shutil import which
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup


WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
DRAWING_NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
SHEET_NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


@dataclass(slots=True)
class ExtractionResult:
    status: str
    method: str
    text: str | None
    mime_type: str | None
    detail: dict[str, str]


@dataclass(slots=True)
class PdfImagePromptPreparation:
    page_number: int
    source_pdf_path: str
    suggested_raster_path: str
    prompt_interface: str
    status: str = "not_implemented"


def answer_prompt_about_pdf_page_image(
    source_pdf_path: Path,
    page_number: int,
    prompt: str,
    rasterized_page_path: Path | None = None,
) -> dict[str, str]:
    del prompt
    return {
        "status": "not_implemented",
        "reason": "image_pdf_page_prompting_not_implemented",
        "source_pdf_path": str(source_pdf_path),
        "page_number": str(page_number),
        "suggested_raster_path": str(
            rasterized_page_path or source_pdf_path.with_suffix(f".page-{page_number}.png")
        ),
        "next_step": "Provide a vision-capable implementation that can answer arbitrary prompts about a rasterized PDF page.",
    }


def _guess_mime(path: Path) -> str | None:
    return mimetypes.guess_type(str(path))[0]


def _read_text_file(path: Path) -> ExtractionResult:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            text = path.read_text(encoding=encoding)
            return ExtractionResult(
                status="extracted_successfully" if text.strip() else "empty_no_text",
                method=f"text:{encoding}",
                text=text if text.strip() else None,
                mime_type=_guess_mime(path) or "text/plain",
                detail={"encoding": encoding},
            )
        except UnicodeDecodeError:
            continue
    return ExtractionResult(
        status="parser_failed",
        method="text",
        text=None,
        mime_type=_guess_mime(path) or "text/plain",
        detail={"reason": "decode_failed"},
    )


def _extract_html(path: Path) -> ExtractionResult:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(raw, "html.parser")
    for element in soup(["script", "style", "noscript"]):
        element.decompose()
    page_title = soup.title.get_text(" ", strip=True) if soup.title else ""
    body_text = soup.get_text("\n", strip=True)
    text = f"{page_title}\n\n{body_text}".strip() if page_title else body_text
    return ExtractionResult(
        status="extracted_successfully" if text.strip() else "empty_no_text",
        method="html_bs4",
        text=text if text.strip() else None,
        mime_type=_guess_mime(path) or "text/html",
        detail={"parser": "bs4", "title": page_title},
    )


def _extract_pdf(path: Path) -> ExtractionResult:
    parser_failure: ExtractionResult | None = None
    for module_name in ("pypdf", "PyPDF2"):
        if not importlib.util.find_spec(module_name):
            continue
        try:
            module = __import__(module_name, fromlist=["PdfReader"])
            reader = module.PdfReader(str(path))
            page_texts = [page.extract_text() or "" for page in reader.pages]
            text = "\n\n".join(page_texts)
            if text.strip():
                return ExtractionResult(
                    status="extracted_successfully",
                    method=f"{module_name}_text",
                    text=text,
                    mime_type="application/pdf",
                    detail={"parser": module_name, "page_count": str(len(reader.pages))},
                )
            return ExtractionResult(
                status="image_only_or_no_text",
                method=f"{module_name}_text",
                text=None,
                mime_type="application/pdf",
                detail={
                    "parser": module_name,
                    "page_count": str(len(reader.pages)),
                    "image_prompt_ready_function": "answer_prompt_about_pdf_page_image",
                },
            )
        except Exception as exc:
            reason = type(exc).__name__
            status = "corrupted_pdf" if "Pdf" in reason or "PdfRead" in reason else "parser_failed"
            parser_failure = ExtractionResult(
                status=status,
                method=f"{module_name}_text",
                text=None,
                mime_type="application/pdf",
                detail={"parser": module_name, "reason": reason},
            )
            break
    fallback = _extract_pdf_with_pdftotext(path, parser_failure)
    if fallback is not None:
        return fallback
    if parser_failure is not None:
        return parser_failure
    return ExtractionResult(
        status="parser_unavailable",
        method="pdf_unavailable",
        text=None,
        mime_type="application/pdf",
        detail={"reason": "pdf_parser_unavailable"},
    )


def _extract_pdf_with_pdftotext(path: Path, prior_failure: ExtractionResult | None) -> ExtractionResult | None:
    command = which("pdftotext")
    if not command:
        return None
    completed = subprocess.run(
        [command, "-layout", str(path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    )
    if completed.returncode == 0:
        text = completed.stdout.strip()
        detail = {"parser": "pdftotext", "command": command}
        if prior_failure is not None:
            detail["fallback_from"] = prior_failure.method
            if "reason" in prior_failure.detail:
                detail["fallback_reason"] = prior_failure.detail["reason"]
        if text:
            return ExtractionResult(
                status="extracted_successfully",
                method="pdftotext",
                text=text,
                mime_type="application/pdf",
                detail=detail,
            )
        detail["image_prompt_ready_function"] = "answer_prompt_about_pdf_page_image"
        return ExtractionResult(
            status="image_only_or_no_text",
            method="pdftotext",
            text=None,
            mime_type="application/pdf",
            detail=detail,
        )
    stderr = (completed.stderr or completed.stdout or "").lower()
    detail = {"parser": "pdftotext", "command": command, "reason": stderr[:300] or f"exit_code:{completed.returncode}"}
    if prior_failure is not None:
        detail["fallback_from"] = prior_failure.method
        if "reason" in prior_failure.detail:
            detail["fallback_reason"] = prior_failure.detail["reason"]
    if "syntax error" in stderr or "damaged" in stderr or "couldn't read xref table" in stderr:
        return ExtractionResult(
            status="corrupted_pdf",
            method="pdftotext",
            text=None,
            mime_type="application/pdf",
            detail=detail,
        )
    return ExtractionResult(
        status="parser_failed",
        method="pdftotext",
        text=None,
        mime_type="application/pdf",
        detail=detail,
    )


def _extract_docx(path: Path) -> ExtractionResult:
    try:
        if importlib.util.find_spec("docx"):
            module = __import__("docx", fromlist=["Document"])
            document = module.Document(str(path))
            paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
            text = "\n\n".join(paragraphs)
            return ExtractionResult(
                status="extracted_successfully" if text.strip() else "empty_no_text",
                method="python-docx",
                text=text if text.strip() else None,
                mime_type=_guess_mime(path),
                detail={"paragraphs": str(len(paragraphs))},
            )
        with zipfile.ZipFile(path) as archive:
            xml_text = archive.read("word/document.xml")
    except zipfile.BadZipFile:
        return ExtractionResult(
            status="corrupted_container",
            method="docx_xml",
            text=None,
            mime_type=_guess_mime(path),
            detail={"reason": "bad_zip"},
        )
    except KeyError:
        return ExtractionResult(
            status="corrupted_container",
            method="docx_xml",
            text=None,
            mime_type=_guess_mime(path),
            detail={"reason": "document_xml_missing"},
        )
    root = ET.fromstring(xml_text)
    text = "\n".join(node.text or "" for node in root.findall(".//w:t", WORD_NS))
    return ExtractionResult(
        status="extracted_successfully" if text.strip() else "empty_no_text",
        method="docx_xml",
        text=text if text.strip() else None,
        mime_type=_guess_mime(path),
        detail={"parser": "xml"},
    )


def _extract_pptx(path: Path) -> ExtractionResult:
    slide_texts: list[str] = []
    try:
        if importlib.util.find_spec("pptx"):
            module = __import__("pptx", fromlist=["Presentation"])
            presentation = module.Presentation(str(path))
            for index, slide in enumerate(presentation.slides, start=1):
                texts = []
                for shape in slide.shapes:
                    text = getattr(shape, "text", "")
                    if text and text.strip():
                        texts.append(text.strip())
                if texts:
                    slide_texts.append(f"[Slide {index}]\n" + "\n".join(texts))
        else:
            with zipfile.ZipFile(path) as archive:
                slide_names = sorted(name for name in archive.namelist() if name.startswith("ppt/slides/slide"))
                for index, slide_name in enumerate(slide_names, start=1):
                    root = ET.fromstring(archive.read(slide_name))
                    slide_text = "\n".join(node.text or "" for node in root.findall(".//a:t", DRAWING_NS))
                    if slide_text.strip():
                        slide_texts.append(f"[Slide {index}]\n{slide_text}")
    except zipfile.BadZipFile:
        return ExtractionResult(
            status="corrupted_container",
            method="pptx_xml",
            text=None,
            mime_type=_guess_mime(path),
            detail={"reason": "bad_zip"},
        )
    text = "\n\n".join(slide_texts)
    return ExtractionResult(
        status="extracted_successfully" if text.strip() else "empty_no_text",
        method="python-pptx" if importlib.util.find_spec("pptx") else "pptx_xml",
        text=text if text.strip() else None,
        mime_type=_guess_mime(path),
        detail={"slides": str(len(slide_texts))},
    )


def _extract_xlsx(path: Path) -> ExtractionResult:
    try:
        if importlib.util.find_spec("openpyxl"):
            module = __import__("openpyxl", fromlist=["load_workbook"])
            workbook = module.load_workbook(filename=str(path), read_only=True, data_only=True)
            chunks: list[str] = []
            cell_count = 0
            for worksheet in workbook.worksheets:
                chunks.append(f"[Sheet] {worksheet.title}")
                for row in worksheet.iter_rows(values_only=True):
                    values = [str(value).strip() for value in row if value not in (None, "")]
                    if values:
                        chunks.append(" | ".join(values))
                        cell_count += len(values)
            text = "\n".join(chunks)
            return ExtractionResult(
                status="extracted_successfully" if text.strip() else "empty_no_text",
                method="openpyxl",
                text=text if text.strip() else None,
                mime_type=_guess_mime(path),
                detail={"cells_with_text": str(cell_count), "sheets": str(len(workbook.worksheets))},
            )
        with zipfile.ZipFile(path) as archive:
            shared_strings: list[str] = []
            if "xl/sharedStrings.xml" in archive.namelist():
                root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
                shared_strings = [
                    "".join(node.itertext()).strip()
                    for node in root.findall(".//s:si", SHEET_NS)
                ]
            workbook_sheets: list[str] = []
            if "xl/workbook.xml" in archive.namelist():
                root = ET.fromstring(archive.read("xl/workbook.xml"))
                workbook_sheets = [node.attrib.get("name", "") for node in root.findall(".//s:sheet", SHEET_NS)]
            sheet_names = sorted(name for name in archive.namelist() if name.startswith("xl/worksheets/sheet"))
            chunks: list[str] = []
            rows_with_text = 0
            for index, sheet_name in enumerate(sheet_names, start=1):
                title = workbook_sheets[index - 1] if index - 1 < len(workbook_sheets) else sheet_name
                chunks.append(f"[Sheet] {title}")
                root = ET.fromstring(archive.read(sheet_name))
                for row in root.findall(".//s:row", SHEET_NS):
                    row_values: list[str] = []
                    for cell in row.findall("s:c", SHEET_NS):
                        cell_type = cell.attrib.get("t")
                        value = cell.find("s:v", SHEET_NS)
                        inline = cell.find(".//s:t", SHEET_NS)
                        text_value = ""
                        if inline is not None and inline.text:
                            text_value = inline.text
                        elif value is not None and value.text is not None:
                            if cell_type == "s":
                                shared_index = int(value.text)
                                text_value = (
                                    shared_strings[shared_index] if shared_index < len(shared_strings) else value.text
                                )
                            else:
                                text_value = value.text
                        if text_value.strip():
                            row_values.append(text_value.strip())
                    if row_values:
                        chunks.append(" | ".join(row_values))
                        rows_with_text += 1
    except zipfile.BadZipFile:
        return ExtractionResult(
            status="corrupted_container",
            method="xlsx_xml",
            text=None,
            mime_type=_guess_mime(path),
            detail={"reason": "bad_zip"},
        )
    text = "\n".join(chunks)
    return ExtractionResult(
        status="extracted_successfully" if text.strip() else "empty_no_text",
        method="openpyxl" if importlib.util.find_spec("openpyxl") else "xlsx_xml",
        text=text if text.strip() else None,
        mime_type=_guess_mime(path),
        detail={"rows_with_text": str(rows_with_text)},
    )


def _extract_csv(path: Path) -> ExtractionResult:
    raw = path.read_bytes()
    encodings = ("utf-8", "utf-8-sig", "latin-1")
    text_data = None
    encoding_used = None
    if importlib.util.find_spec("charset_normalizer"):
        module = __import__("charset_normalizer", fromlist=["from_bytes"])
        best = module.from_bytes(raw).best()
        if best is not None:
            text_data = str(best)
            encoding_used = best.encoding or "unknown"
    if text_data is None:
        for encoding in encodings:
            try:
                text_data = raw.decode(encoding)
                encoding_used = encoding
                break
            except UnicodeDecodeError:
                continue
    if text_data is None:
        return ExtractionResult(
            status="parser_failed",
            method="csv",
            text=None,
            mime_type=_guess_mime(path) or "text/csv",
            detail={"reason": "encoding_detection_failed"},
        )
    sample = text_data[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","
    rows: list[str] = []
    max_columns = 0
    reader = csv.reader(text_data.splitlines(), delimiter=delimiter)
    for row in reader:
        cleaned = [value.strip() for value in row]
        if any(cleaned):
            rows.append(" | ".join(cleaned))
            max_columns = max(max_columns, len(cleaned))
    rendered = "\n".join(rows)
    return ExtractionResult(
        status="extracted_successfully" if rendered.strip() else "empty_no_text",
        method="csv",
        text=rendered if rendered.strip() else None,
        mime_type=_guess_mime(path) or "text/csv",
        detail={"encoding": encoding_used or "unknown", "delimiter": delimiter, "rows": str(len(rows)), "columns_max": str(max_columns)},
    )


def _extract_doc(path: Path) -> ExtractionResult:
    commands = [
        ("antiword", ["/usr/bin/antiword", str(path)]),
        ("catdoc", ["/usr/bin/catdoc", str(path)]),
    ]
    for method, command in commands:
        if not Path(command[0]).exists():
            continue
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            check=False,
        )
        if completed.returncode == 0:
            text = completed.stdout.strip()
            return ExtractionResult(
                status="extracted_successfully" if text else "empty_no_text",
                method=method,
                text=text or None,
                mime_type=_guess_mime(path) or "application/msword",
                detail={"command": command[0]},
            )
        stderr = (completed.stderr or completed.stdout or "").lower()
        if "not a word document" in stderr or "corrupt" in stderr:
            return ExtractionResult(
                status="corrupted_file",
                method=method,
                text=None,
                mime_type=_guess_mime(path) or "application/msword",
                detail={"reason": stderr[:200] or "doc_corrupted"},
            )
        return ExtractionResult(
            status="parser_failed",
            method=method,
            text=None,
            mime_type=_guess_mime(path) or "application/msword",
            detail={"reason": stderr[:200] or f"exit_code:{completed.returncode}"},
        )
    return ExtractionResult(
        status="parser_unavailable",
        method="doc_unavailable",
        text=None,
        mime_type=_guess_mime(path) or "application/msword",
        detail={"reason": "antiword_or_catdoc_unavailable"},
    )


def extract_text(path: Path) -> ExtractionResult:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return _read_text_file(path)
    if suffix == ".csv":
        return _extract_csv(path)
    if suffix in {".html", ".htm"}:
        return _extract_html(path)
    if suffix == ".pdf":
        return _extract_pdf(path)
    if suffix == ".doc":
        return _extract_doc(path)
    if suffix == ".docx":
        return _extract_docx(path)
    if suffix == ".pptx":
        return _extract_pptx(path)
    if suffix == ".xlsx":
        return _extract_xlsx(path)
    return ExtractionResult(
        status="unsupported_format",
        method="none",
        text=None,
        mime_type=_guess_mime(path),
        detail={"reason": f"unsupported_extension:{suffix or 'none'}"},
    )
