from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class AcquisitionDocument:
    document_id: str
    company_id: str
    local_path: str
    source_url: str
    final_url: str
    section: str
    year: str
    document_type: str
    language: str | None
    validation_status: str
    file_extension: str | None = None
    parent_page_title: str | None = None
    discovery_path: list[str] = field(default_factory=list)
    download_host: str | None = None
    is_external_hosted_document: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "AcquisitionDocument":
        known = {
            "document_id",
            "company_id",
            "local_path",
            "source_url",
            "final_url",
            "section",
            "year",
            "document_type",
            "language",
            "validation_status",
            "file_extension",
            "parent_page_title",
            "discovery_path",
            "download_host",
            "is_external_hosted_document",
        }
        extra = {key: value for key, value in payload.items() if key not in known}
        return cls(
            document_id=payload["document_id"],
            company_id=payload["company_id"],
            local_path=payload["local_path"],
            source_url=payload["source_url"],
            final_url=payload.get("final_url") or payload["source_url"],
            section=payload["section"],
            year=payload["year"],
            document_type=payload["document_type"],
            language=payload.get("language"),
            validation_status=payload.get("validation_status", "unknown"),
            file_extension=payload.get("file_extension") or payload.get("extension"),
            parent_page_title=payload.get("parent_page_title"),
            discovery_path=list(payload.get("discovery_path", [])),
            download_host=payload.get("download_host"),
            is_external_hosted_document=bool(payload.get("is_external_hosted_document", False)),
            extra=extra,
        )


@dataclass(slots=True)
class NormalizedDocumentRecord:
    normalized_document_id: str
    source_document_id: str
    company_id: str
    source_file_path: str
    extracted_text_path: str | None
    source_url: str
    section: str
    year: str
    document_type: str
    mime_type: str | None
    language: str | None
    extraction_status: str
    extraction_method: str
    extraction_detail: dict[str, Any] = field(default_factory=dict)
    is_container_child: bool = False
    parent_archive_id: str | None = None
    provenance: dict[str, Any] = field(default_factory=dict)
    validation_detail: dict[str, Any] | None = None
    file_extension: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
