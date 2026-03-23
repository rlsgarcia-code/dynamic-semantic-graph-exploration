from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import yaml

from classifier import IRClassifier
from crawler import IRCrawler
from manifest_models import CompanyRunSummary, DatasetConfig, DownloadRecord, RobustnessReport
from progress import ProgressReporter
from storage import StorageManager
from validator import validate_file_detailed


@dataclass(slots=True)
class ExecutionOptions:
    company_ids: set[str]
    years: set[int]
    sections: set[str]
    only_missing_years: bool = False
    only_under_harvested: bool = False
    show_progress: bool = True


def load_config(path: str) -> DatasetConfig:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    return DatasetConfig.from_dict(payload)


def _reporting_year_value(record: Any) -> str | None:
    for candidate in (record.reporting_year, record.year, record.publication_year):
        if candidate and str(candidate).isdigit():
            return str(candidate)
    return record.year


def _filter_years_for_company(
    company,
    storage: StorageManager,
    options: ExecutionOptions,
) -> set[int]:
    years = set(options.years)
    if not options.only_missing_years:
        return years
    manifest_path = storage.company_manifest_dir(company) / "manifest.json"
    if not manifest_path.exists():
        return years
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    summary = payload.get("summary", {})
    years.update(int(year) for year in summary.get("missing_years", []) if str(year).isdigit())
    return years


def _filter_discovered_documents(
    *,
    documents: list[dict[str, Any]],
    discovery: dict[str, Any],
    company,
    storage: StorageManager,
    options: ExecutionOptions,
) -> list[dict[str, Any]]:
    years_filter = _filter_years_for_company(company, storage, options)
    section_filter = {item.lower() for item in options.sections}
    under_harvested = set(discovery.get("under_harvested_pages", []))
    filtered: list[dict[str, Any]] = []
    for item in documents:
        doc_class = item["document_classification"]
        candidate_years = {
            int(value)
            for value in (doc_class.reporting_year, doc_class.year, doc_class.publication_year)
            if value and str(value).isdigit()
        }
        if years_filter and not (candidate_years & years_filter):
            continue
        if section_filter and doc_class.section.lower() not in section_filter:
            continue
        if options.only_under_harvested:
            path_urls = set(item.get("discovery_path", []))
            referrer = item.get("referrer_url")
            if referrer:
                path_urls.add(referrer)
            if not (path_urls & under_harvested):
                continue
        filtered.append(item)
    return filtered


def company_summary_from_records(
    company_id: str,
    display_name: str,
    pages_crawled: int,
    records: list,
    classifier: IRClassifier,
    documents_discovered: int | None = None,
    requested_year_start: int | None = None,
    requested_year_end: int | None = None,
    years_detected_on_site: list[int] | None = None,
    discovered_sections: list[str] | None = None,
    archive_pages: list[dict[str, Any]] | None = None,
    under_harvested_pages: list[str] | None = None,
    blocked_pages: list[str] | None = None,
    selenium_used: bool = False,
    selenium_pages: list[str] | None = None,
    selenium_discovered_documents: int = 0,
) -> CompanyRunSummary:
    documents_downloaded = len(records)
    valid_documents = sum(1 for record in records if record.validation_status == "valid")
    duplicate_documents = sum(1 for record in records if record.validation_status == "duplicate")
    failure_modes = sorted(
        {
            record.validation_status
            for record in records
            if record.validation_status not in {"valid", "duplicate", "dry_run"}
        }
    )
    if valid_documents >= 3:
        status = "success_auto"
    elif valid_documents >= 1 or documents_downloaded >= 1:
        status = "partial_auto"
    else:
        status = "failed"
    documents_by_year = Counter(_reporting_year_value(record) for record in records if _reporting_year_value(record))
    documents_by_quarter = Counter(
        f"{_reporting_year_value(record)}:{record.quarter}"
        for record in records
        if _reporting_year_value(record) and record.quarter
    )
    documents_by_section = Counter(record.section for record in records if record.section)
    documents_by_type = Counter(record.document_type for record in records if record.document_type)
    quarters_by_year: defaultdict[str, set[str]] = defaultdict(set)
    year_confidence_sum: defaultdict[str, float] = defaultdict(float)
    year_confidence_count: defaultdict[str, int] = defaultdict(int)
    for record in records:
        year_key = _reporting_year_value(record)
        if record.quarter and year_key:
            quarters_by_year[year_key].add(record.quarter)
        if year_key and record.year_confidence is not None:
            year_confidence_sum[year_key] += float(record.year_confidence)
            year_confidence_count[year_key] += 1
    years_covered_in_downloads = sorted(
        {
            int(_reporting_year_value(record))
            for record in records
            if _reporting_year_value(record) and str(_reporting_year_value(record)).isdigit()
        }
    )
    requested_years = (
        list(range(requested_year_start, requested_year_end + 1))
        if requested_year_start is not None and requested_year_end is not None
        else []
    )
    missing_years = [year for year in requested_years if year not in years_covered_in_downloads]
    likely_gaps = [f"missing_year:{year}" for year in missing_years]
    for year in years_covered_in_downloads:
        harvested_quarters = sorted(quarters_by_year.get(str(year), set()))
        if harvested_quarters and len(harvested_quarters) < 4:
            likely_gaps.append(f"incomplete_quarters:{year}:{','.join(harvested_quarters)}")
    year_detection_ratio = (
        len(years_covered_in_downloads) / len(requested_years)
        if requested_years
        else 1.0
    )
    validation_ratio = (valid_documents / documents_downloaded) if documents_downloaded else 0.0
    coverage_confidence = round(min(0.99, (0.65 * year_detection_ratio) + (0.35 * validation_ratio)), 3)
    return CompanyRunSummary(
        company_id=company_id,
        display_name=display_name,
        pages_crawled=pages_crawled,
        documents_discovered=documents_discovered if documents_discovered is not None else documents_downloaded,
        documents_downloaded=documents_downloaded,
        valid_documents=valid_documents,
        duplicate_documents=duplicate_documents,
        status=status,
        failure_modes=failure_modes,
        llm_attempted=classifier.stats.llm_attempted,
        llm_successes=classifier.stats.llm_successes,
        llm_failures=classifier.stats.llm_failures,
        example_files=[record.local_path for record in records[:3]],
        requested_year_start=requested_year_start,
        requested_year_end=requested_year_end,
        years_detected_on_site=years_detected_on_site or [],
        years_covered_in_downloads=years_covered_in_downloads,
        missing_years=missing_years,
        documents_by_year={str(key): value for key, value in sorted(documents_by_year.items())},
        documents_by_quarter=dict(sorted(documents_by_quarter.items())),
        documents_by_section=dict(sorted(documents_by_section.items())),
        documents_by_type=dict(sorted(documents_by_type.items())),
        quarters_harvested_by_year={year: sorted(values) for year, values in sorted(quarters_by_year.items())},
        year_attribution_confidence={
            year: round(year_confidence_sum[year] / year_confidence_count[year], 3)
            for year in sorted(year_confidence_sum)
            if year_confidence_count[year]
        },
        likely_gaps=likely_gaps,
        under_harvested_pages=under_harvested_pages or [],
        blocked_pages=blocked_pages or [],
        discovered_archive_pages=[item["url"] for item in (archive_pages or [])][:25],
        selenium_used=selenium_used,
        selenium_pages=selenium_pages or [],
        selenium_discovered_documents=selenium_discovered_documents,
        coverage_confidence=coverage_confidence,
    )


def validate_existing_manifests(
    config: DatasetConfig,
    storage: StorageManager,
    companies: list | None = None,
) -> list[CompanyRunSummary]:
    summaries: list[CompanyRunSummary] = []
    for company in companies or config.companies:
        manifest_path = storage.company_manifest_dir(company) / "manifest.json"
        if not manifest_path.exists():
            summaries.append(
                CompanyRunSummary(
                    company_id=company.company_id,
                    display_name=company.display_name,
                    pages_crawled=0,
                    documents_discovered=0,
                    documents_downloaded=0,
                    valid_documents=0,
                    duplicate_documents=0,
                    status="failed",
                    failure_modes=["manifest_missing"],
                )
            )
            continue
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        records = payload.get("documents", [])
        summary_payload = payload.get("summary", {})
        valid_documents = 0
        duplicate_documents = 0
        failure_modes: set[str] = set()
        for record in records:
            result = validate_file_detailed(Path(record["local_path"]))
            record["validation_status"] = result.status
            record["validation_detail"] = result.detail
            record["sha256"] = result.sha256 or ""
            record["size_bytes"] = result.size_bytes
            status = result.status
            if status == "valid":
                valid_documents += 1
            elif status == "duplicate":
                duplicate_documents += 1
            else:
                failure_modes.add(status)
        payload["summary"]["valid_documents"] = valid_documents
        payload["summary"]["duplicate_documents"] = duplicate_documents
        payload["summary"]["failure_modes"] = sorted(failure_modes)
        storage.write_json(manifest_path, payload)
        storage.write_jsonl(
            storage.company_manifest_dir(company) / "manifest.jsonl",
            records,
        )
        if valid_documents >= 3:
            status = "success_auto"
        elif valid_documents >= 1:
            status = "partial_auto"
        else:
            status = "failed"
        summaries.append(
            CompanyRunSummary(
                company_id=company.company_id,
                display_name=company.display_name,
                pages_crawled=summary_payload.get("pages_crawled", 0),
                documents_discovered=summary_payload.get("documents_discovered", len(records)),
                documents_downloaded=len(records),
                valid_documents=valid_documents,
                duplicate_documents=duplicate_documents,
                status=status,
                failure_modes=sorted(failure_modes),
                llm_attempted=bool(summary_payload.get("llm_attempted", False)),
                llm_successes=int(summary_payload.get("llm_successes", 0)),
                llm_failures=int(summary_payload.get("llm_failures", 0)),
                manifest_path=str(manifest_path),
                example_files=[record["local_path"] for record in records[:3]],
                requested_year_start=summary_payload.get("requested_year_start"),
                requested_year_end=summary_payload.get("requested_year_end"),
                years_detected_on_site=summary_payload.get("years_detected_on_site", []),
                years_covered_in_downloads=summary_payload.get("years_covered_in_downloads", []),
                missing_years=summary_payload.get("missing_years", []),
                documents_by_year=summary_payload.get("documents_by_year", {}),
                documents_by_quarter=summary_payload.get("documents_by_quarter", {}),
                documents_by_section=summary_payload.get("documents_by_section", {}),
                documents_by_type=summary_payload.get("documents_by_type", {}),
                quarters_harvested_by_year=summary_payload.get("quarters_harvested_by_year", {}),
                year_attribution_confidence=summary_payload.get("year_attribution_confidence", {}),
                likely_gaps=summary_payload.get("likely_gaps", []),
                under_harvested_pages=summary_payload.get("under_harvested_pages", []),
                blocked_pages=summary_payload.get("blocked_pages", []),
                discovered_archive_pages=summary_payload.get("discovered_archive_pages", []),
                selenium_used=summary_payload.get("selenium_used", False),
                selenium_pages=summary_payload.get("selenium_pages", []),
                selenium_discovered_documents=int(summary_payload.get("selenium_discovered_documents", 0)),
                coverage_confidence=float(summary_payload.get("coverage_confidence", 0.0)),
            )
        )
    return summaries


def write_robustness_report(
    config: DatasetConfig,
    storage: StorageManager,
    summaries: list[CompanyRunSummary],
) -> Path:
    counts = Counter(summary.status for summary in summaries)
    failure_counts = Counter(
        failure_mode
        for summary in summaries
        for failure_mode in summary.failure_modes
    )
    llm_attempted = sum(1 for summary in summaries if summary.llm_attempted)
    llm_successes = sum(summary.llm_successes for summary in summaries)
    llm_failures = sum(summary.llm_failures for summary in summaries)
    report = RobustnessReport(
        dataset_name=config.dataset_name,
        companies_configured=len(config.companies),
        companies_tested=len(summaries),
        companies_succeeded_auto=counts.get("success_auto", 0),
        companies_partial_auto=counts.get("partial_auto", 0),
        companies_failed=counts.get("failed", 0),
        auto_success_rate=round(
            counts.get("success_auto", 0) / len(summaries), 3
        )
        if summaries
        else 0.0,
        per_company_summary=[summary.to_dict() for summary in summaries],
        top_failure_modes=[
            {"failure_mode": failure_mode, "count": count}
            for failure_mode, count in failure_counts.most_common(10)
        ],
        llm_usage_summary={
            "companies_with_llm_attempts": llm_attempted,
            "llm_successes": llm_successes,
            "llm_failures": llm_failures,
        },
        examples_of_downloaded_files=[
            example
            for summary in summaries
            for example in summary.example_files[:2]
        ][:10],
    )
    path = storage.global_manifest_dir / "robustness_report.json"
    storage.write_json(path, report.to_dict())
    return path


def write_historical_coverage_report(
    config: DatasetConfig,
    storage: StorageManager,
    summaries: list[CompanyRunSummary],
    records: list | None = None,
) -> Path:
    per_year_summary: defaultdict[str, dict[str, Any]] = defaultdict(
        lambda: {"documents": 0, "companies": set(), "sections": Counter(), "types": Counter()}
    )
    company_coverage_summary = []
    missing_year_diagnostics = []
    for summary in summaries:
        company_coverage_summary.append(
            {
                "company_id": summary.company_id,
                "requested_year_start": summary.requested_year_start,
                "requested_year_end": summary.requested_year_end,
                "years_detected_on_site": summary.years_detected_on_site,
                "years_covered_in_downloads": summary.years_covered_in_downloads,
                "missing_years": summary.missing_years,
                "documents_by_year": summary.documents_by_year,
                "documents_by_quarter": summary.documents_by_quarter,
                "documents_by_section": summary.documents_by_section,
                "documents_by_type": summary.documents_by_type,
                "year_attribution_confidence": summary.year_attribution_confidence,
                "blocked_pages": summary.blocked_pages,
                "selenium_discovered_documents": summary.selenium_discovered_documents,
            }
        )
        if summary.missing_years:
            missing_year_diagnostics.append(
                {
                    "company_id": summary.company_id,
                    "missing_years": summary.missing_years,
                    "years_detected_on_site": summary.years_detected_on_site,
                }
            )
    if records:
        for record in records:
            year = str(_reporting_year_value(record) or record.year)
            entry = per_year_summary[year]
            entry["documents"] += 1
            entry["companies"].add(record.company_id)
            entry["sections"][record.section] += 1
            entry["types"][record.document_type] += 1
    else:
        for summary in summaries:
            for year, count in summary.documents_by_year.items():
                entry = per_year_summary[year]
                entry["documents"] += count
                entry["companies"].add(summary.company_id)
    payload = {
        "dataset_name": config.dataset_name,
        "requested_period": config.target_years.as_dict() if config.target_years else None,
        "company_coverage_summary": company_coverage_summary,
        "per_year_coverage_summary": {
            year: {
                "documents": value["documents"],
                "companies": sorted(value["companies"]),
                "sections": dict(value["sections"]),
                "types": dict(value["types"]),
            }
            for year, value in sorted(per_year_summary.items())
        },
        "missing_year_diagnostics": missing_year_diagnostics,
    }
    path = storage.global_manifest_dir / "historical_coverage_report.json"
    storage.write_json(path, payload)
    return path


def write_site_discovery_report(
    config: DatasetConfig,
    storage: StorageManager,
    discovery_dump: dict[str, Any],
    summaries: list[CompanyRunSummary],
) -> Path:
    summary_lookup = {summary.company_id: summary for summary in summaries}
    payload = {
        "dataset_name": config.dataset_name,
        "requested_period": config.target_years.as_dict() if config.target_years else None,
        "companies": [],
    }
    for item in discovery_dump.get("companies", []):
        summary = summary_lookup.get(item["company_id"])
        payload["companies"].append(
            {
                "company_id": item["company_id"],
                "display_name": item["display_name"],
                "pages_crawled": item["pages_crawled"],
                "documents_discovered": item["documents_discovered"],
                "discovered_sections": item.get("discovered_sections", []),
                "archive_pages": item.get("archive_pages", []),
                "under_harvested_pages": item.get("under_harvested_pages", []),
                "blocked_pages": item.get("blocked_pages", []),
                "selenium_used": item.get("selenium_used", False),
                "selenium_pages": item.get("selenium_pages", []),
                "selenium_discovered_documents": summary.selenium_discovered_documents if summary else 0,
                "years_detected_on_site": item.get("years_detected_on_site", []),
                "years_covered_in_downloads": summary.years_covered_in_downloads if summary else [],
                "likely_archive_pages_discovered_but_not_fully_harvested": [
                    page
                    for page in item.get("archive_pages", [])
                    if set(page.get("years_detected", [])) - set(summary.years_covered_in_downloads if summary else [])
                ],
            }
        )
    path = storage.global_manifest_dir / "site_discovery_report.json"
    storage.write_json(path, payload)
    return path


def write_completeness_diagnostics(
    config: DatasetConfig,
    storage: StorageManager,
    summaries: list[CompanyRunSummary],
) -> Path:
    payload = {
        "dataset_name": config.dataset_name,
        "requested_period": config.target_years.as_dict() if config.target_years else None,
        "companies": [
            {
                "company_id": summary.company_id,
                "coverage_confidence": summary.coverage_confidence,
                "likely_gaps": summary.likely_gaps,
                "missing_years": summary.missing_years,
                "quarters_harvested_by_year": summary.quarters_harvested_by_year,
                "documents_by_quarter": summary.documents_by_quarter,
                "year_attribution_confidence": summary.year_attribution_confidence,
                "under_harvested_pages": summary.under_harvested_pages,
                "blocked_pages": summary.blocked_pages,
                "selenium_used": summary.selenium_used,
                "selenium_pages": summary.selenium_pages,
                "selenium_discovered_documents": summary.selenium_discovered_documents,
            }
            for summary in summaries
        ],
    }
    path = storage.global_manifest_dir / "completeness_diagnostics.json"
    storage.write_json(path, payload)
    return path


def _serialize_document_discovery(item: dict[str, Any]) -> dict[str, Any]:
    doc_class = item["document_classification"]
    return {
        **item,
        "document_classification": {
            "section": doc_class.section,
            "year": doc_class.year,
            "reporting_year": doc_class.reporting_year,
            "publication_year": doc_class.publication_year,
            "quarter": doc_class.quarter,
            "year_confidence": doc_class.year_confidence,
            "document_type": doc_class.document_type,
            "title_hint": doc_class.title_hint,
            "language": doc_class.language,
            "classification_method": doc_class.classification_method,
            "classification_confidence": doc_class.classification_confidence,
            "page_type": doc_class.page_type,
            "evidence": doc_class.evidence,
        },
        "page_context": None,
    }


def _deserialize_document_discovery(item: dict[str, Any]) -> dict[str, Any]:
    from manifest_models import DocumentClassification

    payload = dict(item)
    payload["document_classification"] = DocumentClassification(**payload["document_classification"])
    payload["page_context"] = None
    return payload


def run_command(
    config: DatasetConfig,
    command: str,
    dry_run: bool = False,
    options: ExecutionOptions | None = None,
) -> dict[str, Any]:
    options = options or ExecutionOptions(company_ids=set(), years=set(), sections=set())
    storage = StorageManager(config)
    storage.ensure_layout()
    global_records = []
    company_summaries: list[CompanyRunSummary] = []
    discovery_dump: dict[str, Any] = {"dataset_name": config.dataset_name, "companies": []}
    companies = [
        company
        for company in config.companies
        if not options.company_ids or company.company_id in options.company_ids
    ]
    progress = ProgressReporter(enabled=options.show_progress)
    progress.start_run(total_companies=len(companies), max_docs_per_company=config.defaults.max_docs)

    if command == "validate":
        company_summaries = validate_existing_manifests(config, storage, companies=companies)
        robustness_path = write_robustness_report(config, storage, company_summaries)
        coverage_path = write_historical_coverage_report(config, storage, company_summaries)
        progress.close()
        return {
            "dataset_root": str(storage.root),
            "discovery_report": None,
            "robustness_report": str(robustness_path),
            "historical_coverage_report": str(coverage_path),
            "company_summaries": [summary.to_dict() for summary in company_summaries],
        }

    for company in companies:
        progress.start_company(company.company_id, config.defaults.max_pages, config.defaults.max_docs)
        checkpoint_status = storage.read_company_checkpoint(company, "status") if config.defaults.resume_enabled else None
        if (
            checkpoint_status
            and checkpoint_status.get("status") == "completed"
            and command in {"download", "full-run"}
        ):
            manifest_path = storage.company_manifest_dir(company) / "manifest.json"
            if manifest_path.exists():
                payload = json.loads(manifest_path.read_text(encoding="utf-8"))
                summary = CompanyRunSummary(**payload.get("summary", {}))
                summary.manifest_path = str(manifest_path)
                company_summaries.append(summary)
                global_records.extend(DownloadRecord(**item) for item in payload.get("documents", []))
                progress.resume(company.company_id, "completed checkpoint restored")
                progress.complete_company(company.company_id)
                continue

        last_error: str | None = None
        discovery = None
        classifier = None
        for attempt in range(config.defaults.max_company_retries + 1):
            classifier = IRClassifier(
                company=company,
                use_llm=config.defaults.use_llm,
                llm_provider=config.defaults.llm_provider,
                llm_model=config.defaults.llm_model,
                timeout_seconds=config.defaults.timeout_seconds,
            )
            crawler = IRCrawler(config=config, storage=storage, classifier=classifier, progress=progress)
            try:
                checkpoint = storage.read_company_checkpoint(company, "discovery") if config.defaults.resume_enabled else None
                if checkpoint and checkpoint.get("documents"):
                    discovery = checkpoint
                    documents = [_deserialize_document_discovery(item) for item in checkpoint["documents"]]
                    progress.resume(company.company_id, f"discovery checkpoint restored ({len(documents)} docs)")
                else:
                    discovery_result = crawler.discover_company(company)
                    if discovery_result.pages_crawled == 0 and not discovery_result.documents:
                        raise RuntimeError("zero_page_discovery")
                    documents = discovery_result.documents
                    discovery = {
                        "pages_crawled": discovery_result.pages_crawled,
                        "archive_pages": discovery_result.archive_pages,
                        "years_detected_on_site": discovery_result.years_detected_on_site,
                        "discovered_sections": discovery_result.discovered_sections,
                        "under_harvested_pages": discovery_result.under_harvested_pages,
                        "blocked_pages": discovery_result.blocked_pages,
                        "selenium_used": discovery_result.selenium_used,
                        "selenium_pages": discovery_result.selenium_pages,
                        "documents": [_serialize_document_discovery(item) for item in discovery_result.documents],
                    }
                    storage.write_company_checkpoint(company, "discovery", discovery)
                break
            except Exception as exc:
                last_error = str(exc)
                progress.retry(company.company_id, "discover", attempt + 1, last_error)
                storage.write_company_checkpoint(
                    company,
                    "status",
                    {"status": "discover_failed", "attempt": attempt + 1, "error": last_error},
                )
                time.sleep(min(2 * (attempt + 1), 10))
        else:
            company_summaries.append(
                CompanyRunSummary(
                    company_id=company.company_id,
                    display_name=company.display_name,
                    pages_crawled=0,
                    documents_discovered=0,
                    documents_downloaded=0,
                    valid_documents=0,
                    duplicate_documents=0,
                    status="failed",
                    failure_modes=[f"company_discovery_failed:{last_error or 'unknown'}"],
                    requested_year_start=company.target_years.start if company.target_years else None,
                    requested_year_end=company.target_years.end if company.target_years else None,
                )
            )
            progress.complete_company(company.company_id)
            continue

        assert classifier is not None
        discovery_dump["companies"].append(
            {
                "company_id": company.company_id,
                "display_name": company.display_name,
                "pages_crawled": discovery["pages_crawled"],
                "documents_discovered": len(documents),
                "archive_pages": discovery.get("archive_pages", []),
                "years_detected_on_site": discovery.get("years_detected_on_site", []),
                "discovered_sections": discovery.get("discovered_sections", []),
                "under_harvested_pages": discovery.get("under_harvested_pages", []),
                "blocked_pages": discovery.get("blocked_pages", []),
                "selenium_used": discovery.get("selenium_used", False),
                "selenium_pages": discovery.get("selenium_pages", []),
                "documents": [
                    {
                        "source_url": item["source_url"],
                        "referrer_url": item["referrer_url"],
                        "anchor_text": item["anchor_text"],
                        "priority_score": item["priority_score"],
                        "document_classification": {
                            "section": item["document_classification"].section,
                            "year": item["document_classification"].year,
                            "reporting_year": item["document_classification"].reporting_year,
                            "publication_year": item["document_classification"].publication_year,
                            "quarter": item["document_classification"].quarter,
                            "document_type": item["document_classification"].document_type,
                            "title_hint": item["document_classification"].title_hint,
                            "classification_method": item["document_classification"].classification_method,
                            "classification_confidence": item["document_classification"].classification_confidence,
                        },
                    }
                    for item in documents
                ],
            }
        )
        documents = _filter_discovered_documents(
            documents=documents,
            discovery=discovery,
            company=company,
            storage=storage,
            options=options,
        )
        if command == "discover":
            summary = CompanyRunSummary(
                company_id=company.company_id,
                display_name=company.display_name,
                pages_crawled=discovery["pages_crawled"],
                documents_discovered=len(documents),
                documents_downloaded=0,
                valid_documents=0,
                duplicate_documents=0,
                status="discover_only",
                llm_attempted=classifier.stats.llm_attempted,
                llm_successes=classifier.stats.llm_successes,
                llm_failures=classifier.stats.llm_failures,
                requested_year_start=company.target_years.start if company.target_years else None,
                requested_year_end=company.target_years.end if company.target_years else None,
                years_detected_on_site=discovery.get("years_detected_on_site", []),
                discovered_archive_pages=[item["url"] for item in discovery.get("archive_pages", [])],
                under_harvested_pages=discovery.get("under_harvested_pages", []),
                blocked_pages=discovery.get("blocked_pages", []),
                selenium_used=discovery.get("selenium_used", False),
                selenium_pages=discovery.get("selenium_pages", []),
                selenium_discovered_documents=sum(1 for item in documents if item.get("selenium_discovered")),
            )
            company_summaries.append(summary)
            progress.complete_company(company.company_id)
            continue

        for attempt in range(config.defaults.max_company_retries + 1):
            crawler = IRCrawler(config=config, storage=storage, classifier=classifier, progress=progress)
            try:
                records = crawler.download_documents(company, documents, dry_run=dry_run)
                break
            except Exception as exc:
                last_error = str(exc)
                progress.retry(company.company_id, "harvest", attempt + 1, last_error)
                storage.write_company_checkpoint(
                    company,
                    "status",
                    {"status": "harvest_failed", "attempt": attempt + 1, "error": last_error},
                )
        else:
            company_summaries.append(
                CompanyRunSummary(
                    company_id=company.company_id,
                    display_name=company.display_name,
                    pages_crawled=discovery["pages_crawled"],
                    documents_discovered=len(documents),
                    documents_downloaded=0,
                    valid_documents=0,
                    duplicate_documents=0,
                    status="failed",
                    failure_modes=[f"company_harvest_failed:{last_error or 'unknown'}"],
                    requested_year_start=company.target_years.start if company.target_years else None,
                    requested_year_end=company.target_years.end if company.target_years else None,
                    years_detected_on_site=discovery.get("years_detected_on_site", []),
                )
            )
            progress.complete_company(company.company_id)
            continue
        summary = company_summary_from_records(
            company_id=company.company_id,
            display_name=company.display_name,
            pages_crawled=discovery["pages_crawled"],
            records=records,
            classifier=classifier,
            documents_discovered=len(documents),
            requested_year_start=company.target_years.start if company.target_years else None,
            requested_year_end=company.target_years.end if company.target_years else None,
            years_detected_on_site=discovery.get("years_detected_on_site", []),
            discovered_sections=discovery.get("discovered_sections", []),
            archive_pages=discovery.get("archive_pages", []),
            under_harvested_pages=discovery.get("under_harvested_pages", []),
            blocked_pages=discovery.get("blocked_pages", []),
            selenium_used=discovery.get("selenium_used", False),
            selenium_pages=discovery.get("selenium_pages", []),
            selenium_discovered_documents=sum(1 for item in documents if item.get("selenium_discovered")),
        )
        manifest_path = storage.write_company_manifest(
            company,
            records,
            summary.to_dict(),
        )
        storage.write_company_checkpoint(
            company,
            "status",
            {"status": "completed", "manifest_path": str(manifest_path), "document_count": len(records)},
        )
        summary.manifest_path = str(manifest_path)
        company_summaries.append(summary)
        global_records.extend(records)
        progress.complete_company(company.company_id)

    discovery_path = storage.global_manifest_dir / "discovery_report.json"
    storage.write_json(discovery_path, discovery_dump)
    if command in {"download", "validate", "full-run"}:
        storage.write_global_manifest(global_records)
        robustness_path = write_robustness_report(config, storage, company_summaries)
        coverage_path = write_historical_coverage_report(config, storage, company_summaries, records=global_records)
        site_discovery_path = write_site_discovery_report(config, storage, discovery_dump, company_summaries)
        completeness_path = write_completeness_diagnostics(config, storage, company_summaries)
    else:
        robustness_path = None
        coverage_path = None
        site_discovery_path = None
        completeness_path = None
    progress.close()
    return {
        "dataset_root": str(storage.root),
        "discovery_report": str(discovery_path),
        "site_discovery_report": str(site_discovery_path) if site_discovery_path else None,
        "historical_coverage_report": str(coverage_path) if coverage_path else None,
        "completeness_diagnostics": str(completeness_path) if completeness_path else None,
        "robustness_report": str(robustness_path) if robustness_path else None,
        "company_summaries": [summary.to_dict() for summary in company_summaries],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Standalone IR multisite downloader")
    parser.add_argument(
        "command",
        choices=["discover", "download", "validate", "full-run"],
        help="Execution mode",
    )
    parser.add_argument("--config", required=True, help="Path to YAML config")
    parser.add_argument("--dry-run", action="store_true", help="Discover and classify without downloads")
    parser.add_argument(
        "--company",
        action="append",
        default=[],
        help="Restrict run to one or more company_id values. Repeatable or comma-separated.",
    )
    parser.add_argument(
        "--year",
        action="append",
        type=int,
        default=[],
        help="Restrict harvest to one or more reporting years. Repeatable.",
    )
    parser.add_argument(
        "--section",
        action="append",
        default=[],
        help="Restrict harvest to one or more sections. Repeatable.",
    )
    parser.add_argument(
        "--only-missing-years",
        action="store_true",
        help="Restrict harvest to years listed as missing in an existing company manifest.",
    )
    parser.add_argument(
        "--only-under-harvested",
        action="store_true",
        help="Restrict harvest to documents discovered from under-harvested pages.",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable terminal progress bars.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config = load_config(args.config)
    company_ids = {
        part.strip()
        for value in args.company
        for part in value.split(",")
        if part.strip()
    }
    sections = {value.strip().lower() for value in args.section if value.strip()}
    options = ExecutionOptions(
        company_ids=company_ids,
        years=set(args.year),
        sections=sections,
        only_missing_years=args.only_missing_years,
        only_under_harvested=args.only_under_harvested,
        show_progress=not args.no_progress,
    )
    result = run_command(config=config, command=args.command, dry_run=args.dry_run, options=options)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
