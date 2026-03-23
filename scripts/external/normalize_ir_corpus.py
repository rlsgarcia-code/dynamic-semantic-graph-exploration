from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from normalization_models import AcquisitionDocument, NormalizedDocumentRecord
from text_extractors import extract_text


def load_acquisition_documents(input_root: Path) -> list[AcquisitionDocument]:
    manifest_path = input_root / "global_manifests" / "global_manifest.json"
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    return [AcquisitionDocument.from_dict(item) for item in payload.get("documents", [])]


def ensure_layout(output_root: Path) -> dict[str, Path]:
    paths = {
        "root": output_root,
        "documents": output_root / "documents",
        "extracted": output_root / "extracted",
        "expanded_archives": output_root / "expanded_archives",
        "manifests": output_root / "manifests",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def normalized_id(source_document_id: str, source_file_path: str) -> str:
    return hashlib.sha256(f"{source_document_id}|{source_file_path}".encode("utf-8")).hexdigest()[:20]


def safe_archive_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    members: list[zipfile.ZipInfo] = []
    for member in archive.infolist():
        member_path = Path(member.filename)
        if member.is_dir():
            continue
        if member_path.is_absolute() or ".." in member_path.parts:
            continue
        members.append(member)
    return members


def write_text_artifact(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


class CorpusNormalizer:
    def __init__(self, input_root: Path, output_root: Path) -> None:
        self.input_root = input_root
        self.output_root = output_root
        self.paths = ensure_layout(output_root)
        self.records: list[NormalizedDocumentRecord] = []
        self.file_type_counts: Counter[str] = Counter()
        self.document_type_counts: Counter[str] = Counter()
        self.company_counts: defaultdict[str, Counter[str]] = defaultdict(Counter)
        self.failures: list[dict[str, Any]] = []

    def run(self) -> dict[str, Any]:
        acquisition_documents = load_acquisition_documents(self.input_root)
        total_files_scanned = len(acquisition_documents)
        for acquisition_doc in acquisition_documents:
            self._process_document(acquisition_doc)
        self._write_reports(total_files_scanned)
        return {
            "total_files_scanned": total_files_scanned,
            "normalized_documents": len(self.records),
            "output_root": str(self.output_root),
        }

    def _process_document(self, acquisition_doc: AcquisitionDocument) -> None:
        path = Path(acquisition_doc.local_path)
        if not path.exists():
            self._append_record(acquisition_doc, path, None, "source_missing", "none")
            return
        if path.suffix.lower() == ".zip":
            self._expand_archive(acquisition_doc, path)
            return
        self._extract_single(acquisition_doc, path, parent_archive_id=None)

    def _expand_archive(self, acquisition_doc: AcquisitionDocument, path: Path) -> None:
        archive_id = normalized_id(acquisition_doc.document_id, str(path))
        self._append_record(
            acquisition_doc,
            path,
            parent_archive_id=None,
            extraction_status="container_only",
            extraction_method="zip_expand",
            extracted_text_path=None,
            normalized_document_id=archive_id,
            provenance_extra={"archive_members_expected": True},
        )
        try:
            with zipfile.ZipFile(path) as archive:
                members = safe_archive_members(archive)
                for member in members:
                    expanded_path = self.paths["expanded_archives"] / acquisition_doc.document_id / member.filename
                    expanded_path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(member) as source, expanded_path.open("wb") as target:
                        target.write(source.read())
                    self._extract_single(
                        acquisition_doc,
                        expanded_path,
                        parent_archive_id=archive_id,
                    )
        except zipfile.BadZipFile:
            self.failures.append(
                {
                    "source_document_id": acquisition_doc.document_id,
                    "company_id": acquisition_doc.company_id,
                    "reason": "bad_zip_archive",
                }
            )

    def _extract_single(
        self,
        acquisition_doc: AcquisitionDocument,
        source_path: Path,
        parent_archive_id: str | None,
    ) -> None:
        result = extract_text(source_path)
        self._append_record(
            acquisition_doc,
            source_path,
            parent_archive_id=parent_archive_id,
            extraction_status=result.status,
            extraction_method=result.method,
            extracted_text=result.text,
            mime_type=result.mime_type or mimetypes.guess_type(str(source_path))[0],
            provenance_extra={"extraction_detail": result.detail},
        )
        if result.status != "extracted_successfully":
            self.failures.append(
                {
                    "source_document_id": acquisition_doc.document_id,
                    "company_id": acquisition_doc.company_id,
                    "source_file_path": str(source_path),
                    "extraction_status": result.status,
                    "detail": result.detail,
                }
            )

    def _append_record(
        self,
        acquisition_doc: AcquisitionDocument,
        source_path: Path,
        parent_archive_id: str | None,
        extraction_status: str,
        extraction_method: str,
        extracted_text: str | None = None,
        extracted_text_path: str | None = None,
        normalized_document_id: str | None = None,
        mime_type: str | None = None,
        provenance_extra: dict[str, Any] | None = None,
    ) -> None:
        normalized_document_id = normalized_document_id or normalized_id(
            acquisition_doc.document_id,
            str(source_path),
        )
        if extracted_text is not None:
            text_path = self.paths["extracted"] / f"{normalized_document_id}.txt"
            write_text_artifact(text_path, extracted_text)
            extracted_text_path = str(text_path)
        record = NormalizedDocumentRecord(
            normalized_document_id=normalized_document_id,
            source_document_id=acquisition_doc.document_id,
            company_id=acquisition_doc.company_id,
            source_file_path=str(source_path),
            extracted_text_path=extracted_text_path,
            source_url=acquisition_doc.source_url,
            section=acquisition_doc.section,
            year=acquisition_doc.year,
            document_type=acquisition_doc.document_type,
            mime_type=mime_type or mimetypes.guess_type(str(source_path))[0],
            language=acquisition_doc.language,
            extraction_status=extraction_status,
            extraction_method=extraction_method,
            extraction_detail=(provenance_extra or {}).get("extraction_detail", {}),
            is_container_child=parent_archive_id is not None,
            parent_archive_id=parent_archive_id,
            validation_detail=acquisition_doc.extra.get("validation_detail"),
            file_extension=source_path.suffix.lower().lstrip(".") or acquisition_doc.file_extension,
            provenance={
                "final_url": acquisition_doc.final_url,
                "source_validation_status": acquisition_doc.validation_status,
                "parent_page_title": acquisition_doc.parent_page_title,
                "discovery_path": acquisition_doc.discovery_path,
                "download_host": acquisition_doc.download_host,
                "is_external_hosted_document": acquisition_doc.is_external_hosted_document,
                **(provenance_extra or {}),
            },
        )
        self.records.append(record)
        self.file_type_counts[record.file_extension or "unknown"] += 1
        self.document_type_counts[record.document_type] += 1
        self.company_counts[record.company_id][record.extraction_status] += 1
        write_json(self.paths["documents"] / f"{normalized_document_id}.json", record.to_dict())

    def _write_reports(self, total_files_scanned: int) -> None:
        corpus_manifest = {
            "input_root": str(self.input_root),
            "output_root": str(self.output_root),
            "normalized_document_count": len(self.records),
            "documents": [record.to_dict() for record in self.records],
        }
        status_counts = Counter(record.extraction_status for record in self.records)
        pdf_records = [record for record in self.records if record.file_extension == "pdf"]
        extraction_report = {
            "total_files_scanned": total_files_scanned,
            "total_normalized_records": len(self.records),
            "total_files_extracted": sum(
                1 for record in self.records if record.extraction_status == "extracted_successfully"
            ),
            "total_extracted_successfully": sum(
                1 for record in self.records if record.extraction_status == "extracted_successfully"
            ),
            "extraction_failures": self.failures,
            "breakdown_by_company": {
                company_id: dict(counter) for company_id, counter in self.company_counts.items()
            },
            "breakdown_by_file_type": dict(self.file_type_counts),
            "breakdown_by_document_type": dict(self.document_type_counts),
            "breakdown_by_extraction_status": dict(status_counts),
            "pdf_report": {
                "total_pdf_files_seen": len(pdf_records),
                "total_pdfs_extracted": sum(
                    1 for record in pdf_records if record.extraction_status == "extracted_successfully"
                ),
                "total_image_only_or_no_text": sum(
                    1 for record in pdf_records if record.extraction_status == "image_only_or_no_text"
                ),
                "total_corrupted_pdf": sum(
                    1 for record in pdf_records if record.extraction_status == "corrupted_pdf"
                ),
                "total_parser_failed": sum(
                    1 for record in pdf_records if record.extraction_status == "parser_failed"
                ),
                "total_parser_unavailable": sum(
                    1 for record in pdf_records if record.extraction_status == "parser_unavailable"
                ),
            },
        }
        normalization_report = {
            "input_root": str(self.input_root),
            "output_root": str(self.output_root),
            "total_acquisition_documents": total_files_scanned,
            "total_normalized_records": len(self.records),
            "archive_children": sum(1 for record in self.records if record.parent_archive_id),
            "archive_parents": sum(
                1 for record in self.records if record.extraction_status == "container_only"
            ),
            "ready_for_dsge_ingestion": [
                record.normalized_document_id
                for record in self.records
                if record.extraction_status == "extracted_successfully"
            ],
        }
        write_json(self.paths["manifests"] / "corpus_manifest.json", corpus_manifest)
        write_json(self.paths["manifests"] / "extraction_report.json", extraction_report)
        write_json(self.paths["manifests"] / "normalization_report.json", normalization_report)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Normalize acquired IR corpora into text-ready records")
    parser.add_argument("--input-root", required=True, help="Acquired IR corpus root")
    parser.add_argument("--output-root", required=True, help="Normalized corpus root")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    normalizer = CorpusNormalizer(
        input_root=Path(args.input_root),
        output_root=Path(args.output_root),
    )
    result = normalizer.run()
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
