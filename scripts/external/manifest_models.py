from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


def _coerce_allowed_file_types(values: list[str] | None) -> list[str]:
    return [value.lower().lstrip(".") for value in (values or [])]


@dataclass(slots=True)
class DefaultsConfig:
    max_depth: int = 3
    max_pages: int = 250
    max_docs: int = 400
    request_delay_seconds: float = 1.0
    timeout_seconds: int = 30
    use_llm: bool = True
    llm_provider: str = "auto"
    llm_model: str = "auto"
    use_selenium_fallback: bool = False
    selenium_timeout_seconds: int = 20
    download_workers: int = 1
    max_company_retries: int = 1
    resume_enabled: bool = True
    allowed_file_types: list[str] = field(default_factory=list)
    target_years: dict[str, int] | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DefaultsConfig":
        payload = dict(data)
        payload["allowed_file_types"] = _coerce_allowed_file_types(
            payload.get("allowed_file_types")
        )
        return cls(**payload)


@dataclass(slots=True)
class TargetYearsConfig:
    start: int
    end: int

    @classmethod
    def from_value(cls, value: dict[str, Any] | None) -> "TargetYearsConfig | None":
        if not value:
            return None
        start = int(value["start"])
        end = int(value["end"])
        if start > end:
            start, end = end, start
        return cls(start=start, end=end)

    def contains(self, year: int) -> bool:
        return self.start <= year <= self.end

    def as_dict(self) -> dict[str, int]:
        return {"start": self.start, "end": self.end}


@dataclass(slots=True)
class CompanyConfig:
    company_id: str
    display_name: str
    allowed_domains: list[str]
    seed_urls: list[str] = field(default_factory=list)
    entry_site: str | None = None
    priority_sections: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    target_years: TargetYearsConfig | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CompanyConfig":
        entry_site = str(data["entry_site"]).strip() if data.get("entry_site") else None
        seed_urls = [str(item).strip() for item in data.get("seed_urls", [])]
        if entry_site and entry_site not in seed_urls:
            seed_urls = [entry_site, *seed_urls]
        return cls(
            company_id=str(data["company_id"]).strip(),
            display_name=str(data["display_name"]).strip(),
            allowed_domains=[str(item).strip().lower() for item in data["allowed_domains"]],
            seed_urls=seed_urls,
            entry_site=entry_site,
            priority_sections=[str(item).strip().lower() for item in data.get("priority_sections", [])],
            keywords=[str(item).strip().lower() for item in data.get("keywords", [])],
            target_years=TargetYearsConfig.from_value(data.get("target_years")),
        )


@dataclass(slots=True)
class DatasetConfig:
    dataset_name: str
    output_root: str
    defaults: DefaultsConfig
    companies: list[CompanyConfig]
    target_years: TargetYearsConfig | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DatasetConfig":
        defaults = DefaultsConfig.from_dict(data.get("defaults", {}))
        target_years = TargetYearsConfig.from_value(defaults.target_years)
        config = cls(
            dataset_name=str(data["dataset_name"]).strip(),
            output_root=str(data["output_root"]).strip(),
            defaults=defaults,
            companies=[CompanyConfig.from_dict(item) for item in data.get("companies", [])],
            target_years=target_years,
        )
        for company in config.companies:
            if company.target_years is None:
                company.target_years = target_years
        return config


@dataclass(slots=True)
class PageCandidate:
    url: str
    referrer_url: str | None
    depth: int
    anchor_text: str = ""
    context_text: str = ""
    priority_score: float = 0.0
    discovery_path: list[str] = field(default_factory=list)


@dataclass(slots=True)
class PageClassification:
    page_type: str
    section: str
    year: str | None
    title_hint: str
    language: str | None
    classification_method: str
    classification_confidence: float
    evidence: list[str] = field(default_factory=list)


@dataclass(slots=True)
class DocumentClassification:
    section: str
    year: str | None
    document_type: str
    title_hint: str
    language: str | None
    classification_method: str
    classification_confidence: float
    page_type: str | None = None
    evidence: list[str] = field(default_factory=list)
    reporting_year: str | None = None
    publication_year: str | None = None
    quarter: str | None = None
    year_confidence: float | None = None


@dataclass(slots=True)
class DownloadRecord:
    document_id: str
    company_id: str
    source_url: str
    referrer_url: str | None
    final_url: str
    section: str
    year: str
    document_type: str
    title_hint: str
    local_path: str
    sha256: str
    size_bytes: int
    classification_method: str
    classification_confidence: float
    validation_status: str
    validation_detail: dict[str, Any] | None = None
    language: str | None = None
    reporting_year: str | None = None
    publication_year: str | None = None
    quarter: str | None = None
    year_confidence: float | None = None
    content_type: str | None = None
    duplicate_of: str | None = None
    page_type: str | None = None
    extension: str | None = None
    file_extension: str | None = None
    parent_page_title: str | None = None
    discovery_path: list[str] = field(default_factory=list)
    site_section_confidence: float | None = None
    download_host: str | None = None
    is_external_hosted_document: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class CompanyRunSummary:
    company_id: str
    display_name: str
    pages_crawled: int
    documents_discovered: int
    documents_downloaded: int
    valid_documents: int
    duplicate_documents: int
    status: str
    failure_modes: list[str] = field(default_factory=list)
    llm_attempted: bool = False
    llm_successes: int = 0
    llm_failures: int = 0
    manifest_path: str | None = None
    example_files: list[str] = field(default_factory=list)
    requested_year_start: int | None = None
    requested_year_end: int | None = None
    years_detected_on_site: list[int] = field(default_factory=list)
    years_covered_in_downloads: list[int] = field(default_factory=list)
    missing_years: list[int] = field(default_factory=list)
    documents_by_year: dict[str, int] = field(default_factory=dict)
    documents_by_quarter: dict[str, int] = field(default_factory=dict)
    documents_by_section: dict[str, int] = field(default_factory=dict)
    documents_by_type: dict[str, int] = field(default_factory=dict)
    quarters_harvested_by_year: dict[str, list[str]] = field(default_factory=dict)
    year_attribution_confidence: dict[str, float] = field(default_factory=dict)
    likely_gaps: list[str] = field(default_factory=list)
    under_harvested_pages: list[str] = field(default_factory=list)
    blocked_pages: list[str] = field(default_factory=list)
    discovered_archive_pages: list[str] = field(default_factory=list)
    selenium_used: bool = False
    selenium_pages: list[str] = field(default_factory=list)
    selenium_discovered_documents: int = 0
    coverage_confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RobustnessReport:
    dataset_name: str
    companies_configured: int
    companies_tested: int
    companies_succeeded_auto: int
    companies_partial_auto: int
    companies_failed: int
    auto_success_rate: float
    per_company_summary: list[dict[str, Any]]
    top_failure_modes: list[dict[str, Any]]
    llm_usage_summary: dict[str, Any]
    examples_of_downloaded_files: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def ensure_text_filename(value: str, fallback: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in {"-", "_", "."} else "_" for ch in value)
    cleaned = cleaned.strip("._")
    return cleaned or fallback


def dataset_root(config: DatasetConfig) -> Path:
    return Path(config.output_root) / config.dataset_name
