from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL_DIR = ROOT / "scripts" / "external"
if str(EXTERNAL_DIR) not in sys.path:
    sys.path.insert(0, str(EXTERNAL_DIR))

from classifier import IRClassifier, PageClassification, extract_years, infer_document_period, is_archive_like
from crawler import extract_mziq_page_config, looks_like_downloadable_link
from ir_multisite_downloader import (
    ExecutionOptions,
    _filter_discovered_documents,
    company_summary_from_records,
    run_command,
    validate_existing_manifests,
    write_historical_coverage_report,
    write_site_discovery_report,
)
from manifest_models import (
    CompanyConfig,
    DatasetConfig,
    DefaultsConfig,
    DownloadRecord,
    TargetYearsConfig,
    CompanyRunSummary,
)
from progress import ProgressReporter
from storage import StorageManager
from selenium_helper import should_trigger_selenium_fallback
from validator import validate_file_detailed
from llm_helper import LLMHelper


def _company() -> CompanyConfig:
    return CompanyConfig(
        company_id="major",
        display_name="Major",
        allowed_domains=["example.com"],
        seed_urls=["https://example.com/investors"],
        entry_site="https://example.com/investors",
        priority_sections=["results"],
        keywords=["results", "annual report"],
        target_years=TargetYearsConfig(start=2020, end=2025),
    )


def _dataset(tmp_path: Path) -> DatasetConfig:
    return DatasetConfig(
        dataset_name="test_ir",
        output_root=str(tmp_path),
        defaults=DefaultsConfig(
            max_depth=1,
            max_pages=10,
            max_docs=10,
            request_delay_seconds=0.0,
            timeout_seconds=5,
            use_llm=False,
            llm_provider="auto",
            llm_model="auto",
            download_workers=2,
            allowed_file_types=["pdf", "xlsx", "zip", "xls"],
            target_years={"start": 2020, "end": 2025},
        ),
        companies=[_company()],
        target_years=TargetYearsConfig(start=2020, end=2025),
    )


def test_external_hosted_document_link_is_accepted() -> None:
    url = "https://api.mziq.com/mzfilemanager/v2/d/company/document-id?origin=2"
    assert looks_like_downloadable_link(
        url=url,
        anchor_text="Financial Statements in US$",
        context_text="Results Center 2025",
        allowed_file_types=["pdf", "xlsx"],
    )


def test_extract_mziq_page_config_reads_categories_and_language() -> None:
    html = """
    <script>
      var fmId = 'company-123';
      var fmBase = 'https://apicatalog.mziq.com/filemanager';
      var categories = [];
      categories.push({
        orderByPublished: true,
        title: "Results",
        internal_name: "central_results",
        icon: "pdf"
      })
      var configPage = {
        categories: categories,
        language: 'en_US',
      };
    </script>
    """
    config = extract_mziq_page_config(html)
    assert config is not None
    assert config["company_id"] == "company-123"
    assert config["language"] == "en_US"
    assert config["categories"] == [{"title": "Results", "internal_name": "central_results"}]


def test_classifier_identifies_annual_report_from_url_and_anchor() -> None:
    classifier = IRClassifier(
        company=_company(),
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    page = classifier.classify_page(
        url="https://example.com/investors/results",
        title="Investor results and reports",
        headings=["Investor results and reports"],
        breadcrumbs=["Investors", "Results"],
        nearby_text="Quarterly results and annual report archive",
    )
    document = classifier.classify_document(
        url="https://cdn.example.net/docs/major-annual-report-2025.pdf",
        anchor_text="Annual Report and Form 20-F 2025",
        context_text="Annual report filing",
        page_context=page,
    )
    assert page.page_type in {"listing_page", "results_page"}
    assert document.document_type == "annual_report"
    assert document.section == "results"
    assert document.year == "2025"


def test_classifier_disambiguates_petrobras_results_bundle_types() -> None:
    company = CompanyConfig(
        company_id="petrobras",
        display_name="Petrobras",
        allowed_domains=["investidorpetrobras.com.br"],
        seed_urls=["https://www.investidorpetrobras.com.br/en/"],
        entry_site="https://www.investidorpetrobras.com.br/en/",
        priority_sections=["central_resultados", "informacoes_mercado"],
        keywords=["results center", "notice to the market", "earnings"],
        target_years=TargetYearsConfig(start=2020, end=2025),
    )
    classifier = IRClassifier(
        company=company,
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    page = classifier.classify_page(
        url="https://www.investidorpetrobras.com.br/en/results-and-announcements/results-center/",
        title="Results Center - Petrobras",
        headings=["Results Center"],
        breadcrumbs=["Investors", "Results"],
        nearby_text="Financial performance, transcripts, presentations and investor kit",
    )
    assert classifier.classify_document(
        url="https://cdn.example.net/Kit_do_Investidor_-_4Q25.zip",
        anchor_text="Kit do Investidor - 4Q25",
        context_text="Investor kit 4Q25",
        page_context=page,
    ).document_type == "investor_kit"
    assert classifier.classify_document(
        url="https://cdn.example.net/Transcript_1Q25.pdf",
        anchor_text="Transcript 1Q25",
        context_text="Webcast transcription",
        page_context=page,
    ).document_type == "transcript"
    assert classifier.classify_document(
        url="https://cdn.example.net/Tax_Report_1Q25.pdf",
        anchor_text="Tax Report 1Q25",
        context_text="Yield report",
        page_context=page,
    ).document_type == "tax_report"


def test_year_extraction_and_archive_detection_heuristics() -> None:
    text = "Results archive 2025 2024 2023 annual reports and presentations"
    assert extract_years(text) == [2023, 2024, 2025]
    assert is_archive_like(text) is True


def test_year_attribution_prefers_reporting_year_when_quarter_and_year_disagree() -> None:
    reporting_year, publication_year, quarter, confidence = infer_document_period(
        url="https://cdn.example.net/results-q4-2024_2025_en.pdf",
        anchor_text="Q4 2024 results",
        context_text="published in 2025",
        page_context=None,
    )
    assert reporting_year == "2024"
    assert publication_year == "2025"
    assert quarter == "Q4"
    assert confidence and confidence >= 0.88


def test_period_filtering_helpers_respect_target_years(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    classifier = IRClassifier(
        company=config.companies[0],
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    from crawler import IRCrawler

    crawler = IRCrawler(config=config, storage=storage, classifier=classifier)
    company = config.companies[0]
    assert crawler._matches_period(company, "https://example.com/results-2024", "Results 2024", "", None) is True
    assert crawler._matches_period(company, "https://example.com/results-2018", "Results 2018", "", None) is False


def test_page_enqueuing_stays_on_ir_like_paths(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    classifier = IRClassifier(
        company=config.companies[0],
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    from crawler import IRCrawler

    crawler = IRCrawler(config=config, storage=storage, classifier=classifier)
    company = config.companies[0]
    assert crawler._is_allowed_domain(company, "https://www.example.com/investors") is False
    assert crawler._should_enqueue_page(
        company=company,
        url="https://example.com/company/innovation",
        anchor_text="Innovation",
        context_text="Corporate innovation",
        page_context=None,
        depth=1,
    ) is False
    assert crawler._should_enqueue_page(
        company=company,
        url="https://example.com/investors/results/archive",
        anchor_text="Results archive 2024",
        context_text="Results archive",
        page_context=None,
        depth=1,
    ) is True


def test_selenium_fallback_trigger_is_targeted() -> None:
    assert should_trigger_selenium_fallback(
        use_selenium_fallback=True,
        page_url="https://example.com/results-center",
        page_text="Results center 2020 2021 2022 load more",
        archive_years_detected=[2020, 2021, 2022],
        document_candidates_found=0,
    ) is True
    assert should_trigger_selenium_fallback(
        use_selenium_fallback=False,
        page_url="https://example.com/results-center",
        page_text="Results center 2020 2021 2022 load more",
        archive_years_detected=[2020, 2021, 2022],
        document_candidates_found=0,
    ) is False


def test_llm_helper_loads_provider_and_model_from_dotenv(monkeypatch, tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "EXTERNAL_IR_LLM_PROVIDER=openai\nEXTERNAL_IR_OPENAI_MODEL=gpt-4.1-mini\nOPENAI_API_KEY=test-key\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("EXTERNAL_IR_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("EXTERNAL_IR_OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    LLMHelper._env_loaded = False
    helper = LLMHelper(provider="auto", model="auto", timeout_seconds=5)
    assert helper.is_enabled() is True
    assert helper._choose_provider() == "openai"


def test_llm_pruning_can_drop_suspicious_corporate_page(monkeypatch) -> None:
    classifier = IRClassifier(
        company=_company(),
        use_llm=True,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )

    class FakeLLM:
        def is_enabled(self):
            return True

        def classify(self, prompt: str):
            class Result:
                ok = True
                content = {"keep_page": False, "confidence": 0.92}
            return Result()

    classifier.llm = FakeLLM()
    keep = classifier.should_keep_page(
        url="https://example.com/company/innovation",
        anchor_text="Innovation",
        context_text="Broad corporate innovation page",
        page_context=PageClassification(
            page_type="listing_page",
            section="investor_relations",
            year=None,
            title_hint="Innovation",
            language="en",
            classification_method="heuristic",
            classification_confidence=0.6,
        ),
        heuristic_score=1.8,
        default_keep=True,
    )
    assert keep is False


def test_rendered_link_ingestion_adds_selenium_discovered_document(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    config.defaults.use_selenium_fallback = True
    storage = StorageManager(config)
    classifier = IRClassifier(
        company=config.companies[0],
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    from crawler import IRCrawler

    crawler = IRCrawler(config=config, storage=storage, classifier=classifier)
    company = config.companies[0]
    page_class = classifier.classify_page(
        url="https://example.com/investors/results-center",
        title="Results Center",
        headings=["Results Center"],
        breadcrumbs=["Investors", "Results"],
        nearby_text="Results center load more 2024 2025",
    )

    class FakeSelenium:
        def is_available(self):
            class Availability:
                available = True
            return Availability()

        def render(self, url: str):
            from selenium_helper import RenderedPageResult

            return RenderedPageResult(
                ok=True,
                html="""
                <html><body>
                  <a href="https://cdn.example.net/results-q4-2024.pdf">Q4 2024 results pdf</a>
                </body></html>
                """,
                links=[{"href": "https://cdn.example.net/results-q4-2024.pdf", "text": "Q4 2024 results pdf"}],
                reason=None,
            )

    crawler.selenium = FakeSelenium()
    discovered_docs: dict[str, dict] = {}
    used = crawler._render_with_selenium_if_needed(
        company=company,
        page_url="https://example.com/investors/results-center",
        page_title="Results Center",
        page_class=page_class,
        page_text="Results center load more 2024 2025",
        page_years=[2024, 2025],
        discovered_docs=discovered_docs,
        discovery_path=["https://example.com/investors/results-center"],
    )
    assert used is True
    assert "https://cdn.example.net/results-q4-2024.pdf" in discovered_docs
    assert discovered_docs["https://cdn.example.net/results-q4-2024.pdf"]["selenium_discovered"] is True


def test_only_missing_years_filter_uses_existing_manifest_summary(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    storage.ensure_layout()
    company = config.companies[0]
    storage.write_company_manifest(
        company,
        [],
        {
            "company_id": company.company_id,
            "display_name": company.display_name,
            "pages_crawled": 0,
            "documents_discovered": 0,
            "documents_downloaded": 0,
            "valid_documents": 0,
            "duplicate_documents": 0,
            "status": "partial_auto",
            "missing_years": [2021, 2022],
        },
    )
    classifier = IRClassifier(
        company=company,
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    page = classifier.classify_page(
        url="https://example.com/investors/results",
        title="Results archive",
        headings=["Results archive"],
        breadcrumbs=["Investors"],
        nearby_text="2021 2022 2024",
    )
    docs = []
    for year in ["2021", "2024"]:
        doc_class = classifier.classify_document(
            url=f"https://cdn.example.net/results-q4-{year}.pdf",
            anchor_text=f"Q4 {year} results",
            context_text=f"Results {year}",
            page_context=page,
        )
        docs.append(
            {
                "source_url": f"https://cdn.example.net/results-q4-{year}.pdf",
                "referrer_url": "https://example.com/investors/results",
                "anchor_text": f"Q4 {year} results",
                "priority_score": 1.0,
                "discovery_path": ["https://example.com/investors/results"],
                "document_classification": doc_class,
            }
        )
    filtered = _filter_discovered_documents(
        documents=docs,
        discovery={"under_harvested_pages": []},
        company=company,
        storage=storage,
        options=ExecutionOptions(
            company_ids=set(),
            years=set(),
            sections=set(),
            only_missing_years=True,
            only_under_harvested=False,
            show_progress=False,
        ),
    )
    assert len(filtered) == 1
    assert filtered[0]["document_classification"].reporting_year == "2021"


def test_progress_reporter_basic_contract() -> None:
    reporter = ProgressReporter(enabled=False)
    reporter.start_run(total_companies=2, max_docs_per_company=10)
    reporter.start_company("petrobras", max_pages=20, max_docs=50)
    reporter.resume("petrobras", "checkpoint restored")
    reporter.retry("petrobras", "discover", 1, "transient")
    reporter.page_processed(queued_pages=5, discovered_documents=2, years=[2024, 2025])
    reporter.document_discovered(discovered_documents=3, years=[2024, 2025])
    reporter.document_downloaded(downloaded_documents=1, years=[2024])
    reporter.selenium("petrobras", "https://example.com/results-center")
    reporter.complete_company("petrobras")
    reporter.close()


def test_parallel_download_mode_preserves_record_count(monkeypatch, tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    classifier = IRClassifier(
        company=config.companies[0],
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    from crawler import IRCrawler

    crawler = IRCrawler(config=config, storage=storage, classifier=classifier)
    docs = []
    for index in range(3):
        docs.append(
            {
                "source_url": f"https://cdn.example.net/doc-{index}.pdf",
                "referrer_url": "https://example.com/investors/results",
                "document_classification": classifier.classify_document(
                    url=f"https://cdn.example.net/doc-{index}.pdf",
                    anchor_text=f"Results {index} 2024",
                    context_text="Quarterly results",
                    page_context=None,
                ),
            }
        )

    def fake_single(company, item, sequence_number, dry_run):
        return DownloadRecord(
            document_id=f"doc-{sequence_number}",
            company_id=company.company_id,
            source_url=item["source_url"],
            referrer_url=item["referrer_url"],
            final_url=item["source_url"],
            section="results",
            year="2024",
            document_type="quarterly_results",
            title_hint=f"Doc {sequence_number}",
            local_path=str(tmp_path / f"doc-{sequence_number}.pdf"),
            sha256=f"hash-{sequence_number}",
            size_bytes=10,
            classification_method="heuristic",
            classification_confidence=0.7,
            validation_status="valid",
        )

    monkeypatch.setattr(crawler, "_download_single_document", fake_single)
    records = crawler.download_documents(config.companies[0], docs, dry_run=False)
    assert len(records) == 3
    assert [record.document_id for record in records] == ["doc-1", "doc-2", "doc-3"]


def test_validate_file_supports_pdf_zip_xlsx_and_xls(tmp_path: Path) -> None:
    pdf_path = tmp_path / "valid.pdf"
    pdf_path.write_bytes(
        b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Count 1 /Kids [3 0 R] >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R >>endobj\nstartxref\n0\n%%EOF"
    )
    pdf_result = validate_file_detailed(pdf_path)
    assert pdf_result.status == "valid"

    zip_path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("hello.txt", "ok")
    zip_result = validate_file_detailed(zip_path)
    assert zip_result.status == "valid"

    xlsx_path = tmp_path / "book.xlsx"
    with zipfile.ZipFile(xlsx_path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/workbook.xml", "<workbook/>")
    xlsx_result = validate_file_detailed(xlsx_path)
    assert xlsx_result.status == "valid"

    xls_path = tmp_path / "legacy.xls"
    xls_path.write_bytes(bytes.fromhex("D0CF11E0A1B11AE1") + b"rest")
    xls_result = validate_file_detailed(xls_path)
    assert xls_result.status == "valid"


def test_manifest_regeneration_preserves_summary_fields(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    storage.ensure_layout()
    company = config.companies[0]

    data_file = storage.build_document_path(company, "results", "2025", "annual_report", "report.zip")
    data_file.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(data_file, "w") as archive:
        archive.writestr("report.txt", "ok")

    record = DownloadRecord(
        document_id="doc-1",
        company_id=company.company_id,
        source_url="https://cdn.example.net/report.zip",
        referrer_url="https://example.com/investors/results",
        final_url="https://cdn.example.net/report.zip",
        section="results",
        year="2025",
        document_type="annual_report",
        title_hint="Annual Report 2025",
        local_path=str(data_file),
        sha256="",
        size_bytes=0,
        classification_method="hybrid",
        classification_confidence=0.88,
        validation_status="valid",
        validation_detail={"validator": "zipfile"},
        extension="zip",
        file_extension="zip",
        parent_page_title="Results Center",
        discovery_path=["https://example.com/investors/results", "https://cdn.example.net/report.zip"],
        site_section_confidence=0.77,
        download_host="cdn.example.net",
        is_external_hosted_document=True,
    )
    manifest_path = storage.write_company_manifest(
        company,
        [record],
        {
            "company_id": company.company_id,
            "display_name": company.display_name,
            "pages_crawled": 2,
            "documents_discovered": 1,
            "documents_downloaded": 1,
            "valid_documents": 1,
            "duplicate_documents": 0,
            "status": "partial_auto",
            "failure_modes": [],
            "llm_attempted": True,
            "llm_successes": 3,
            "llm_failures": 1,
        },
    )

    summaries = validate_existing_manifests(config, storage)
    assert len(summaries) == 1
    summary = summaries[0]
    assert summary.llm_attempted is True
    assert summary.llm_successes == 3
    assert summary.llm_failures == 1

    manifest_payload = json.loads(manifest_path.read_text())
    assert manifest_payload["documents"][0]["download_host"] == "cdn.example.net"
    assert manifest_payload["documents"][0]["is_external_hosted_document"] is True
    assert manifest_payload["documents"][0]["validation_detail"]["validator"] == "zipfile"


def test_site_discovery_and_historical_coverage_reports_are_generated(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    storage.ensure_layout()
    summary = CompanyRunSummary(
        company_id="major",
        display_name="Major",
        pages_crawled=12,
        documents_discovered=6,
        documents_downloaded=6,
        valid_documents=5,
        duplicate_documents=0,
        status="success_auto",
        requested_year_start=2020,
        requested_year_end=2025,
        years_detected_on_site=[2020, 2021, 2022, 2023, 2024, 2025],
        years_covered_in_downloads=[2023, 2024, 2025],
        missing_years=[2020, 2021, 2022],
        documents_by_year={"2023": 1, "2024": 2, "2025": 3},
        documents_by_section={"results": 5, "market_communications": 1},
        documents_by_type={"quarterly_results": 4, "annual_report": 2},
        discovered_archive_pages=["https://example.com/investors/results/archive"],
    )
    discovery_dump = {
        "dataset_name": config.dataset_name,
        "companies": [
            {
                "company_id": "major",
                "display_name": "Major",
                "pages_crawled": 12,
                "documents_discovered": 6,
                "discovered_sections": ["results", "market_communications"],
                "years_detected_on_site": [2020, 2021, 2022, 2023, 2024, 2025],
                "archive_pages": [
                    {
                        "url": "https://example.com/investors/results/archive",
                        "years_detected": [2020, 2021, 2022, 2023, 2024, 2025],
                    }
                ],
            }
        ],
    }
    coverage_path = write_historical_coverage_report(config, storage, [summary])
    discovery_path = write_site_discovery_report(config, storage, discovery_dump, [summary])
    coverage_payload = json.loads(coverage_path.read_text())
    discovery_payload = json.loads(discovery_path.read_text())
    assert coverage_payload["company_coverage_summary"][0]["missing_years"] == [2020, 2021, 2022]
    assert "2025" in coverage_payload["per_year_coverage_summary"]
    assert discovery_payload["companies"][0]["likely_archive_pages_discovered_but_not_fully_harvested"]


def test_coverage_uses_reporting_year_for_historical_summary(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    classifier = IRClassifier(
        company=_company(),
        use_llm=False,
        llm_provider="auto",
        llm_model="auto",
        timeout_seconds=5,
    )
    record = DownloadRecord(
        document_id="doc-2024",
        company_id="major",
        source_url="https://cdn.example.net/results-q4-2024.pdf",
        referrer_url="https://example.com/investors/results",
        final_url="https://cdn.example.net/results-q4-2024.pdf",
        section="results",
        year="2025",
        reporting_year="2024",
        publication_year="2025",
        quarter="Q4",
        document_type="quarterly_results",
        title_hint="Q4 2024 Results",
        local_path=str(tmp_path / "results-q4-2024.pdf"),
        sha256="",
        size_bytes=1,
        classification_method="heuristic",
        classification_confidence=0.8,
        validation_status="valid",
    )
    summary = company_summary_from_records(
        company_id="major",
        display_name="Major",
        pages_crawled=5,
        records=[record],
        classifier=classifier,
        documents_discovered=1,
        requested_year_start=2024,
        requested_year_end=2025,
        years_detected_on_site=[2024, 2025],
    )
    assert summary.years_covered_in_downloads == [2024]
    assert summary.documents_by_year == {"2024": 1}
    assert summary.quarters_harvested_by_year == {"2024": ["Q4"]}


def test_company_checkpoint_round_trip(tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    storage = StorageManager(config)
    company = config.companies[0]
    payload = {"status": "discover_failed", "attempt": 1}
    storage.write_company_checkpoint(company, "status", payload)
    assert storage.read_company_checkpoint(company, "status") == payload


def test_multi_company_zero_page_discovery_retries(monkeypatch, tmp_path: Path) -> None:
    config = _dataset(tmp_path)
    config.companies = [
        _company(),
        CompanyConfig(
            company_id="second",
            display_name="Second",
            allowed_domains=["example.org"],
            seed_urls=["https://example.org/investors"],
            entry_site="https://example.org/investors",
            priority_sections=["results"],
            keywords=["results"],
            target_years=TargetYearsConfig(start=2020, end=2025),
        ),
    ]
    calls = {"second": 0}

    class DummyDiscovery:
        def __init__(self, pages_crawled: int) -> None:
            self.pages_crawled = pages_crawled
            self.documents = []
            self.archive_pages = []
            self.years_detected_on_site = []
            self.discovered_sections = []
            self.under_harvested_pages = []
            self.blocked_pages = []
            self.selenium_used = False
            self.selenium_pages = []

    def fake_discover(self, company):
        if company.company_id == "second":
            calls["second"] += 1
            if calls["second"] == 1:
                return DummyDiscovery(0)
        return DummyDiscovery(1)

    monkeypatch.setattr("crawler.IRCrawler.discover_company", fake_discover)
    result = run_command(
        config=config,
        command="discover",
        dry_run=False,
        options=ExecutionOptions(company_ids=set(), years=set(), sections=set(), show_progress=False),
    )
    second = next(item for item in result["company_summaries"] if item["company_id"] == "second")
    assert calls["second"] >= 2
    assert second["pages_crawled"] == 1
