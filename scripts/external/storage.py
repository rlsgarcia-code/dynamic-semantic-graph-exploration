from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from manifest_models import CompanyConfig, DatasetConfig, DownloadRecord, dataset_root


class StorageManager:
    def __init__(self, config: DatasetConfig) -> None:
        self.config = config
        self.root = dataset_root(config)
        self.global_manifest_dir = self.root / "global_manifests"

    def ensure_layout(self) -> None:
        self.global_manifest_dir.mkdir(parents=True, exist_ok=True)

    def company_root(self, company: CompanyConfig) -> Path:
        return self.root / company.company_id

    def company_manifest_dir(self, company: CompanyConfig) -> Path:
        return self.company_root(company) / "_manifests"

    def company_log_dir(self, company: CompanyConfig) -> Path:
        return self.company_root(company) / "_logs"

    def company_checkpoint_dir(self, company: CompanyConfig) -> Path:
        return self.company_root(company) / "_checkpoints"

    def build_document_path(
        self, company: CompanyConfig, section: str, year: str, document_type: str, filename: str
    ) -> Path:
        return (
            self.company_root(company)
            / section
            / year
            / document_type
            / filename
        )

    def write_json(self, path: Path, payload: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n")

    def write_jsonl(self, path: Path, rows: Iterable[dict]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    def write_company_manifest(
        self, company: CompanyConfig, records: list[DownloadRecord], summary: dict
    ) -> Path:
        manifest_dir = self.company_manifest_dir(company)
        manifest_dir.mkdir(parents=True, exist_ok=True)
        path = manifest_dir / "manifest.json"
        payload = {
            "company_id": company.company_id,
            "display_name": company.display_name,
            "document_count": len(records),
            "summary": summary,
            "documents": [record.to_dict() for record in records],
        }
        self.write_json(path, payload)
        self.write_jsonl(manifest_dir / "manifest.jsonl", [record.to_dict() for record in records])
        return path

    def write_company_checkpoint(self, company: CompanyConfig, name: str, payload: dict) -> Path:
        path = self.company_checkpoint_dir(company) / f"{name}.json"
        self.write_json(path, payload)
        return path

    def read_company_checkpoint(self, company: CompanyConfig, name: str) -> dict | None:
        path = self.company_checkpoint_dir(company) / f"{name}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def write_global_manifest(self, records: list[DownloadRecord]) -> Path:
        path = self.global_manifest_dir / "global_manifest.json"
        payload = {
            "dataset_name": self.config.dataset_name,
            "document_count": len(records),
            "documents": [record.to_dict() for record in records],
        }
        self.write_json(path, payload)
        self.write_jsonl(
            self.global_manifest_dir / "global_manifest.jsonl",
            [record.to_dict() for record in records],
        )
        return path
