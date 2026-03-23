from __future__ import annotations

import importlib.util
import json
import sys
import zipfile
from pathlib import Path
from shutil import which

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL_DIR = ROOT / "scripts" / "external"
if str(EXTERNAL_DIR) not in sys.path:
    sys.path.insert(0, str(EXTERNAL_DIR))

from normalize_ir_corpus import CorpusNormalizer, load_acquisition_documents
from text_extractors import answer_prompt_about_pdf_page_image, extract_text


def _write_manifest(input_root: Path, documents: list[dict]) -> None:
    manifest_dir = input_root / "global_manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    payload = {"document_count": len(documents), "documents": documents}
    (manifest_dir / "global_manifest.json").write_text(
        json.dumps(payload, indent=2),
        encoding="utf-8",
    )


def test_load_acquisition_documents_from_manifest(tmp_path: Path) -> None:
    input_root = tmp_path / "input"
    source_file = input_root / "company" / "results" / "2025" / "report.txt"
    source_file.parent.mkdir(parents=True, exist_ok=True)
    source_file.write_text("hello", encoding="utf-8")
    _write_manifest(
        input_root,
        [
            {
                "document_id": "doc-1",
                "company_id": "major",
                "local_path": str(source_file),
                "source_url": "https://example.com/report.txt",
                "final_url": "https://example.com/report.txt",
                "section": "results",
                "year": "2025",
                "document_type": "quarterly_results",
                "language": "en",
                "validation_status": "valid",
                "file_extension": "txt",
                "discovery_path": ["https://example.com/results"],
            }
        ],
    )
    documents = load_acquisition_documents(input_root)
    assert len(documents) == 1
    assert documents[0].document_id == "doc-1"
    assert documents[0].company_id == "major"


def test_normalizer_expands_zip_and_preserves_parent_archive_id(tmp_path: Path) -> None:
    input_root = tmp_path / "input"
    output_root = tmp_path / "normalized"
    archive_path = input_root / "major" / "results" / "2025" / "bundle.zip"
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("nested/summary.txt", "Revenue up")
    _write_manifest(
        input_root,
        [
            {
                "document_id": "zip-1",
                "company_id": "major",
                "local_path": str(archive_path),
                "source_url": "https://example.com/bundle.zip",
                "final_url": "https://example.com/bundle.zip",
                "section": "results",
                "year": "2025",
                "document_type": "quarterly_results",
                "language": "en",
                "validation_status": "valid",
                "file_extension": "zip",
            }
        ],
    )
    result = CorpusNormalizer(input_root=input_root, output_root=output_root).run()
    assert result["normalized_documents"] == 2
    corpus_manifest = json.loads((output_root / "manifests" / "corpus_manifest.json").read_text())
    parent = next(item for item in corpus_manifest["documents"] if item["parent_archive_id"] is None)
    child = next(item for item in corpus_manifest["documents"] if item["parent_archive_id"] is not None)
    assert parent["extraction_status"] == "container_only"
    assert child["parent_archive_id"] == parent["normalized_document_id"]
    assert child["is_container_child"] is True
    assert Path(child["extracted_text_path"]).exists()


def test_normalized_schema_and_reports_are_written(tmp_path: Path) -> None:
    input_root = tmp_path / "input"
    output_root = tmp_path / "normalized"
    source_file = input_root / "major" / "results" / "2025" / "report.md"
    source_file.parent.mkdir(parents=True, exist_ok=True)
    source_file.write_text("# Results\nStrong quarter", encoding="utf-8")
    _write_manifest(
        input_root,
        [
            {
                "document_id": "doc-2",
                "company_id": "major",
                "local_path": str(source_file),
                "source_url": "https://example.com/report.md",
                "final_url": "https://example.com/report.md",
                "section": "results",
                "year": "2025",
                "document_type": "quarterly_results",
                "language": "en",
                "validation_status": "valid",
                "file_extension": "md",
                "parent_page_title": "Results Center",
                "download_host": "example.com",
                "is_external_hosted_document": False,
            }
        ],
    )
    CorpusNormalizer(input_root=input_root, output_root=output_root).run()
    extraction_report = json.loads((output_root / "manifests" / "extraction_report.json").read_text())
    normalization_report = json.loads((output_root / "manifests" / "normalization_report.json").read_text())
    corpus_manifest = json.loads((output_root / "manifests" / "corpus_manifest.json").read_text())
    assert extraction_report["total_files_scanned"] == 1
    assert extraction_report["total_files_extracted"] == 1
    assert extraction_report["breakdown_by_extraction_status"]["extracted_successfully"] == 1
    assert normalization_report["total_normalized_records"] == 1
    record = corpus_manifest["documents"][0]
    assert record["normalized_document_id"]
    assert record["extraction_status"] == "extracted_successfully"
    assert record["provenance"]["parent_page_title"] == "Results Center"


def test_extractor_reports_pdf_limitation_or_extracts_if_parser_available(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(
        b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Count 1 /Kids [3 0 R] >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R >>endobj\nstartxref\n0\n%%EOF"
    )
    result = extract_text(pdf_path)
    if importlib.util.find_spec("pypdf") or importlib.util.find_spec("PyPDF2"):
        assert result.status in {"extracted_successfully", "image_only_or_no_text", "parser_failed", "corrupted_pdf"}
    else:
        assert result.status == "parser_unavailable"
        assert result.detail["reason"] == "pdf_parser_unavailable"


def test_pdf_image_prompt_hook_is_explicitly_prepared(tmp_path: Path) -> None:
    pdf_path = tmp_path / "image_only.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%%EOF")
    payload = answer_prompt_about_pdf_page_image(pdf_path, page_number=1, prompt="describe the image")
    assert payload["status"] == "not_implemented"
    assert payload["reason"] == "image_pdf_page_prompting_not_implemented"
    assert payload["page_number"] == "1"


def test_csv_xlsx_docx_and_pptx_contracts(tmp_path: Path) -> None:
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("name,value\nRevenue,10\nEBITDA,4\n", encoding="utf-8")
    csv_result = extract_text(csv_path)
    assert csv_result.status == "extracted_successfully"
    assert csv_result.detail["delimiter"] == ","

    xlsx_path = tmp_path / "sample.xlsx"
    with zipfile.ZipFile(xlsx_path, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'/>",
        )
        archive.writestr(
            "xl/workbook.xml",
            "<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'><sheets><sheet name='Sheet1' sheetId='1'/></sheets></workbook>",
        )
        archive.writestr(
            "xl/worksheets/sheet1.xml",
            "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'><sheetData><row><c t='inlineStr'><is><t>Revenue</t></is></c><c t='inlineStr'><is><t>10</t></is></c></row></sheetData></worksheet>",
        )
    xlsx_result = extract_text(xlsx_path)
    assert xlsx_result.status == "extracted_successfully"
    assert "[Sheet]" in (xlsx_result.text or "")

    docx_path = tmp_path / "sample.docx"
    with zipfile.ZipFile(docx_path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(
            "word/document.xml",
            "<w:document xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'><w:body><w:p><w:r><w:t>Hello DOCX</w:t></w:r></w:p></w:body></w:document>",
        )
    docx_result = extract_text(docx_path)
    assert docx_result.status == "extracted_successfully"
    assert "Hello DOCX" in (docx_result.text or "")

    pptx_path = tmp_path / "sample.pptx"
    with zipfile.ZipFile(pptx_path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(
            "ppt/slides/slide1.xml",
            "<p:sld xmlns:a='http://schemas.openxmlformats.org/drawingml/2006/main' xmlns:p='http://schemas.openxmlformats.org/presentationml/2006/main'><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Slide One</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>",
        )
    pptx_result = extract_text(pptx_path)
    assert pptx_result.status == "extracted_successfully"
    assert "[Slide 1]" in (pptx_result.text or "")


def test_doc_smoke_reports_explicit_status(tmp_path: Path) -> None:
    doc_path = tmp_path / "legacy.doc"
    doc_path.write_bytes(b"not-a-real-doc")
    result = extract_text(doc_path)
    assert result.status in {"parser_unavailable", "corrupted_file", "parser_failed", "empty_no_text", "extracted_successfully"}


def test_real_doc_fixture_extracts_when_tooling_is_available() -> None:
    fixture = ROOT / "tests" / "fixtures" / "sample_legacy.doc"
    assert fixture.exists()
    result = extract_text(fixture)
    if which("antiword") or which("catdoc"):
        assert result.status == "extracted_successfully"
        assert "Legacy DOC fixture" in (result.text or "")
    else:
        assert result.status == "parser_unavailable"
