from __future__ import annotations

import concurrent.futures
import hashlib
import mimetypes
import re
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup
from requests import HTTPError
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from classifier import IRClassifier, extract_years, infer_quarter, is_archive_like
from manifest_models import (
    CompanyConfig,
    DatasetConfig,
    DocumentClassification,
    DownloadRecord,
    PageCandidate,
    PageClassification,
    ensure_text_filename,
)
from storage import StorageManager
from selenium_helper import SeleniumFallback, should_trigger_selenium_fallback
from validator import validate_file_detailed


BLOCKED_PATH_PARTS = {"mailto:", "javascript:", "#"}
DOWNLOAD_HOST_PATTERNS = (
    "api.mziq.com",
    "apicatalog.mziq.com",
)
DOWNLOAD_PATH_HINTS = (
    "download",
    "filemanager",
    "document",
    "attachment",
    "arquivo",
)
DOCUMENT_TEXT_HINTS = (
    "results",
    "earnings",
    "financial statements",
    "financial statement",
    "quarterly",
    "annual report",
    "transcript",
    "presentation",
    "excel",
    "spreadsheet",
    "production and sales report",
    "notice to the market",
    "material fact",
    "databook",
    "slides",
    "report",
    "statements",
)
SECTION_DISCOVERY_HINTS = (
    "results",
    "results center",
    "earnings",
    "financial statements",
    "reports",
    "presentations",
    "transcript",
    "audiocast",
    "webcast",
    "notice to the market",
    "market communications",
    "regulatory news",
    "regulated information",
    "filings",
    "annual reports",
    "archive",
)
PAGE_PATH_HINTS = (
    "investor",
    "result",
    "report",
    "presentation",
    "transcript",
    "filing",
    "regulatory",
    "regulated-information",
    "press-release",
    "annual",
    "quarter",
    "download",
    "notice",
)


@dataclass(slots=True)
class DiscoveryResult:
    pages_crawled: int
    documents: list[dict]
    archive_pages: list[dict]
    years_detected_on_site: list[int]
    discovered_sections: list[str]
    under_harvested_pages: list[str]
    blocked_pages: list[str]
    selenium_used: bool
    selenium_pages: list[str]


def canonicalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower() or "https"
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    filtered_query = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.lower().startswith("utm_")
    ]
    filtered_query.sort()
    return urlunparse((scheme, netloc, path, "", "&".join(f"{k}={v}" for k, v in filtered_query), ""))


def is_document_url(url: str, allowed_file_types: list[str]) -> bool:
    lowered = url.lower().split("?", 1)[0]
    return any(lowered.endswith(f".{ext}") for ext in allowed_file_types)


def looks_like_downloadable_link(
    url: str,
    anchor_text: str,
    context_text: str,
    allowed_file_types: list[str],
) -> bool:
    parsed = urlparse(url)
    url_text = f"{parsed.netloc} {parsed.path}".lower()
    text = f"{anchor_text} {context_text}".lower()
    if is_document_url(url, allowed_file_types):
        return True
    if any(host in parsed.netloc.lower() for host in DOWNLOAD_HOST_PATTERNS):
        return True
    if any(hint in url_text for hint in DOWNLOAD_PATH_HINTS) and any(
        token in text for token in DOCUMENT_TEXT_HINTS
    ):
        return True
    return False


def infer_extension(
    source_url: str,
    final_url: str,
    content_type: str | None,
    content_disposition: str | None,
    allowed_file_types: list[str],
) -> str:
    for candidate_url in (final_url, source_url):
        path = urlparse(candidate_url).path.lower()
        for extension in allowed_file_types:
            if path.endswith(f".{extension}"):
                return extension
    if content_disposition:
        match = re.search(r"filename\*?=(?:UTF-8''|\"?)([^\";]+)", content_disposition, re.I)
        if match:
            filename = unquote(match.group(1).strip().strip('"'))
            suffix = Path(filename).suffix.lower().lstrip(".")
            if suffix:
                return suffix
    if content_type:
        guessed = mimetypes.guess_extension(content_type.split(";", 1)[0].strip())
        if guessed:
            return guessed.lstrip(".")
    return "bin"


def infer_filename(
    title_hint: str,
    source_url: str,
    final_url: str,
    content_disposition: str | None,
    fallback: str,
) -> str:
    if content_disposition:
        match = re.search(r"filename\*?=(?:UTF-8''|\"?)([^\";]+)", content_disposition, re.I)
        if match:
            filename = unquote(match.group(1).strip().strip('"'))
            if filename:
                return ensure_text_filename(filename, fallback=fallback)
    for candidate in (final_url, source_url):
        basename = Path(urlparse(candidate).path).name
        if basename:
            return ensure_text_filename(basename, fallback=fallback)
    return ensure_text_filename(title_hint, fallback=fallback)


def extract_embedded_document_urls(html: str) -> list[str]:
    return list(
        {
            canonicalize_url(match)
            for match in re.findall(r"https?://[^\s\"'>]+", html)
            if any(hint in match.lower() for hint in DOWNLOAD_PATH_HINTS)
        }
    )


def extract_mziq_page_config(html: str) -> dict[str, object] | None:
    fm_id_match = re.search(r"var fmId = '([^']+)'", html)
    fm_base_match = re.search(r"var fmBase = '([^']+)'", html)
    language_match = re.search(r"language:\s*'([^']+)'", html)
    categories = re.findall(
        r"categories\.push\(\{\s*orderByPublished:\s*(?:true|false),\s*title:\s*\"([^\"]+)\"\s*,\s*internal_name:\s*\"([^\"]+)\"",
        html,
        re.MULTILINE,
    )
    if not fm_id_match or not fm_base_match or not language_match or not categories:
        return None
    return {
        "company_id": fm_id_match.group(1),
        "base_url": fm_base_match.group(1).rstrip("/"),
        "language": language_match.group(1),
        "categories": [{"title": title, "internal_name": internal_name} for title, internal_name in categories],
    }


class IRCrawler:
    def __init__(
        self,
        config: DatasetConfig,
        storage: StorageManager,
        classifier: IRClassifier,
        progress: object | None = None,
    ) -> None:
        self.config = config
        self.storage = storage
        self.classifier = classifier
        self.session = self._build_session()
        self.last_request_ts = 0.0
        self.progress = progress
        self.selenium = (
            SeleniumFallback(timeout_seconds=self.config.defaults.selenium_timeout_seconds)
            if self.config.defaults.use_selenium_fallback
            else None
        )

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=4,
            connect=4,
            read=4,
            backoff_factor=1.0,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "HEAD"],
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
            }
        )
        return session

    def _rate_limit(self) -> None:
        delay = self.config.defaults.request_delay_seconds
        elapsed = time.time() - self.last_request_ts
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self.last_request_ts = time.time()

    def _get(self, url: str, stream: bool = False) -> requests.Response:
        self._rate_limit()
        try:
            response = self.session.get(
                url,
                timeout=self.config.defaults.timeout_seconds,
                allow_redirects=True,
                stream=stream,
            )
            response.raise_for_status()
            return response
        except HTTPError as exc:
            if exc.response is None or exc.response.status_code not in {401, 403, 406, 429}:
                raise
            retry_headers = {
                "Referer": f"{urlparse(url).scheme}://{urlparse(url).netloc}/",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Dest": "document",
            }
            self._rate_limit()
            response = self.session.get(
                url,
                timeout=self.config.defaults.timeout_seconds,
                allow_redirects=True,
                stream=stream,
                headers={**self.session.headers, **retry_headers},
            )
            response.raise_for_status()
            return response

    def discover_company(self, company: CompanyConfig) -> DiscoveryResult:
        seed_urls = company.seed_urls or ([company.entry_site] if company.entry_site else [])
        queue: deque[PageCandidate] = deque(
            PageCandidate(
                url=canonicalize_url(seed),
                referrer_url=None,
                depth=0,
                priority_score=1.0,
                discovery_path=[canonicalize_url(seed)],
            )
            for seed in seed_urls
        )
        visited_pages: set[str] = set()
        discovered_docs: dict[str, dict] = {}
        archive_pages: dict[str, dict] = {}
        years_detected_on_site: set[int] = set()
        discovered_sections: set[str] = set()
        under_harvested_pages: set[str] = set()
        blocked_pages: set[str] = set()
        selenium_pages: set[str] = set()
        pages_crawled = 0
        allowed_exts = self.config.defaults.allowed_file_types
        target_start, target_end = self._target_year_bounds(company)

        while queue and pages_crawled < self.config.defaults.max_pages:
            candidate = queue.popleft()
            if candidate.url in visited_pages or candidate.depth > self.config.defaults.max_depth:
                continue
            visited_pages.add(candidate.url)
            try:
                response = self._get(candidate.url)
            except Exception:
                blocked_pages.add(candidate.url)
                continue
            content_type = response.headers.get("Content-Type", "").lower()
            if "html" not in content_type and not response.text.lstrip().startswith("<"):
                continue
            current_path = list(candidate.discovery_path or [candidate.url])
            response_url = canonicalize_url(response.url)
            if not current_path or current_path[-1] != response_url:
                current_path.append(response_url)

            soup = BeautifulSoup(response.text, "html.parser")
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            headings = [tag.get_text(" ", strip=True) for tag in soup.find_all(["h1", "h2"], limit=6)]
            breadcrumbs = [
                tag.get_text(" ", strip=True)
                for tag in soup.select(".breadcrumb, nav[aria-label='breadcrumb'], [class*='breadcrumb']")
            ]
            nearby_text = " ".join(
                tag.get_text(" ", strip=True) for tag in soup.find_all(["p", "li"], limit=30)
            )
            table_text = " ".join(
                tag.get_text(" ", strip=True) for tag in soup.find_all(["table"], limit=10)
            )
            page_class = self.classifier.classify_page(
                url=response.url,
                title=title,
                headings=headings,
                breadcrumbs=breadcrumbs,
                nearby_text=f"{nearby_text} {table_text}".strip(),
            )
            page_context_text = " ".join([response_url, title, *headings, *breadcrumbs, nearby_text, table_text])
            page_years = extract_years(page_context_text)
            years_detected_on_site.update(page_years)
            if page_class.section and page_class.section != "unknown":
                discovered_sections.add(page_class.section)
            if self._is_archive_page(page_context_text, page_class):
                archive_pages[response_url] = {
                    "url": response_url,
                    "title": title,
                    "section": page_class.section,
                    "page_type": page_class.page_type,
                    "years_detected": page_years,
                    "discovery_path": current_path,
                }
            pages_crawled += 1
            before_doc_count = len(discovered_docs)

            for link in soup.find_all("a", href=True):
                href = link.get("href", "").strip()
                if not href or any(href.startswith(prefix) for prefix in BLOCKED_PATH_PARTS):
                    continue
                absolute_url = canonicalize_url(urljoin(response.url, href))
                anchor_text = link.get_text(" ", strip=True)
                context_text = " ".join(link.parent.stripped_strings)[:600] if link.parent else ""
                priority_score = self._score_candidate(company, absolute_url, anchor_text, context_text)
                years_detected_on_site.update(
                    extract_years(" ".join([absolute_url, anchor_text, context_text]))
                )

                if looks_like_downloadable_link(absolute_url, anchor_text, context_text, allowed_exts):
                    if len(discovered_docs) >= self.config.defaults.max_docs:
                        continue
                    if not self._matches_period(company, absolute_url, anchor_text, context_text, page_class):
                        continue
                    if absolute_url not in discovered_docs:
                        doc_class = self.classifier.classify_document(
                            url=absolute_url,
                            anchor_text=anchor_text,
                            context_text=context_text,
                            page_context=page_class,
                        )
                        if not self._document_is_in_period(
                            company, doc_class, absolute_url, anchor_text, context_text
                        ):
                            continue
                        if doc_class.section and doc_class.section != "unknown":
                            discovered_sections.add(doc_class.section)
                        discovered_docs[absolute_url] = {
                            "source_url": absolute_url,
                            "referrer_url": response.url,
                            "anchor_text": anchor_text,
                            "context_text": context_text,
                            "page_context": page_class,
                            "document_classification": doc_class,
                            "priority_score": priority_score,
                            "parent_page_title": title,
                            "discovery_path": current_path + [absolute_url],
                            "site_section_confidence": page_class.classification_confidence,
                        }
                        if self.progress is not None:
                            self.progress.document_discovered(
                                discovered_documents=len(discovered_docs),
                                years=sorted(
                                    extract_years(" ".join([absolute_url, anchor_text, context_text]))
                                ),
                            )
                    continue
                if not self._is_allowed_domain(company, absolute_url):
                    continue
                if absolute_url not in visited_pages and self._should_enqueue_page(
                    company=company,
                    url=absolute_url,
                    anchor_text=anchor_text,
                    context_text=context_text,
                    page_context=page_class,
                    depth=candidate.depth + 1,
                ):
                    queue.append(
                        PageCandidate(
                            url=absolute_url,
                            referrer_url=response.url,
                            depth=candidate.depth + 1,
                            anchor_text=anchor_text,
                            context_text=context_text,
                            priority_score=priority_score,
                            discovery_path=current_path + [absolute_url],
                        )
                    )
            if self.progress is not None:
                self.progress.page_processed(
                    queued_pages=len(queue),
                    discovered_documents=len(discovered_docs),
                    years=sorted(
                        year
                        for year in years_detected_on_site
                        if target_start is None or target_start <= year <= target_end
                    ),
                )
            self._collect_embedded_documents(
                company=company,
                page_url=response_url,
                page_title=title,
                page_text=response.text,
                page_class=page_class,
                discovered_docs=discovered_docs,
                discovery_path=current_path,
            )
            self._collect_mziq_documents(
                company=company,
                page_url=response_url,
                page_title=title,
                page_text=response.text,
                page_class=page_class,
                discovered_docs=discovered_docs,
                discovery_path=current_path,
            )
            page_doc_delta = len(discovered_docs) - before_doc_count
            if self._is_likely_under_harvested_page(
                page_url=response_url,
                page_text=page_context_text,
                page_years=page_years,
                page_doc_delta=page_doc_delta,
            ):
                under_harvested_pages.add(response_url)
                if self._render_with_selenium_if_needed(
                    company=company,
                    page_url=response_url,
                    page_title=title,
                    page_class=page_class,
                    page_text=page_context_text,
                    page_years=page_years,
                    discovered_docs=discovered_docs,
                    discovery_path=current_path,
                ):
                    selenium_pages.add(response_url)
            queue = deque(sorted(queue, key=lambda item: item.priority_score, reverse=True))

        documents = sorted(
            discovered_docs.values(),
            key=lambda item: item["priority_score"],
            reverse=True,
        )
        return DiscoveryResult(
            pages_crawled=pages_crawled,
            documents=documents,
            archive_pages=sorted(archive_pages.values(), key=lambda item: item["url"]),
            years_detected_on_site=sorted(
                year for year in years_detected_on_site if target_start is None or target_start <= year <= target_end
            ),
            discovered_sections=sorted(discovered_sections),
            under_harvested_pages=sorted(under_harvested_pages),
            blocked_pages=sorted(blocked_pages),
            selenium_used=bool(selenium_pages),
            selenium_pages=sorted(selenium_pages),
        )

    def download_documents(
        self,
        company: CompanyConfig,
        documents: list[dict],
        dry_run: bool = False,
    ) -> list[DownloadRecord]:
        if dry_run or self.config.defaults.download_workers <= 1 or len(documents) <= 1:
            records = []
            for index, item in enumerate(documents):
                record = self._download_single_document(company, item, index + 1, dry_run)
                records.append(record)
                if self.progress is not None:
                    covered_years = [
                        int(record.reporting_year or record.year or record.publication_year)
                    ] if str(record.reporting_year or record.year or record.publication_year).isdigit() else []
                    self.progress.document_downloaded(
                        downloaded_documents=len(records),
                        years=covered_years,
                    )
        else:
            records = self._download_documents_parallel(company, documents)
        seen_hashes: dict[str, str] = {}
        deduped_records: list[DownloadRecord] = []
        for record in records:
            if record.sha256 and record.sha256 in seen_hashes:
                record.duplicate_of = seen_hashes[record.sha256]
                record.validation_status = "duplicate"
            elif record.sha256:
                seen_hashes[record.sha256] = record.source_url
            deduped_records.append(record)
        return deduped_records

    def _download_documents_parallel(
        self,
        company: CompanyConfig,
        documents: list[dict],
    ) -> list[DownloadRecord]:
        max_workers = min(max(2, self.config.defaults.download_workers), len(documents))
        ordered: dict[int, DownloadRecord] = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self._download_single_document, company, item, index + 1, False): index
                for index, item in enumerate(documents)
            }
            for future in concurrent.futures.as_completed(futures):
                index = futures[future]
                ordered[index] = future.result()
                if self.progress is not None:
                    record = ordered[index]
                    covered_years = [
                        int(record.reporting_year or record.year or record.publication_year)
                    ] if str(record.reporting_year or record.year or record.publication_year).isdigit() else []
                    self.progress.document_downloaded(
                        downloaded_documents=len(ordered),
                        years=covered_years,
                    )
        return [ordered[index] for index in sorted(ordered)]

    def _download_single_document(
        self,
        company: CompanyConfig,
        item: dict,
        sequence_number: int,
        dry_run: bool,
    ) -> DownloadRecord:
        doc_class: DocumentClassification = item["document_classification"]
        source_url = item["source_url"]
        final_url = source_url
        section = doc_class.section if doc_class.section != "unknown" else "unknown_section"
        year = doc_class.year or "unknown_year"
        document_type = (
            doc_class.document_type if doc_class.document_type != "unknown" else "unknown_type"
        )

        validation_status = "dry_run"
        sha256 = ""
        size_bytes = 0
        duplicate_of = None
        content_type = None
        content_disposition = None
        extension = self._determine_extension(source_url)
        filename = ensure_text_filename(
            doc_class.title_hint or Path(urlparse(source_url).path).name,
            fallback=f"{company.company_id}_{sequence_number}",
        )
        if extension != "bin" and not filename.lower().endswith(f".{extension}"):
            filename = f"{filename}.{extension}"
        local_path = self.storage.build_document_path(company, section, year, document_type, filename)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        if not dry_run:
            try:
                response = self._get(source_url, stream=True)
                final_url = response.url
                content_type = response.headers.get("Content-Type")
                content_disposition = response.headers.get("Content-Disposition")
                extension = infer_extension(
                    source_url=source_url,
                    final_url=final_url,
                    content_type=content_type,
                    content_disposition=content_disposition,
                    allowed_file_types=self.config.defaults.allowed_file_types,
                )
                filename = infer_filename(
                    title_hint=doc_class.title_hint,
                    source_url=source_url,
                    final_url=final_url,
                    content_disposition=content_disposition,
                    fallback=f"{company.company_id}_{sequence_number}",
                )
                if extension != "bin" and not filename.lower().endswith(f".{extension}"):
                    filename = f"{filename}.{extension}"
                local_path = self.storage.build_document_path(
                    company, section, year, document_type, filename
                )
                local_path.parent.mkdir(parents=True, exist_ok=True)
                with local_path.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=65536):
                        if chunk:
                            handle.write(chunk)
            except Exception:
                validation_status = "download_failed"
                validation_detail = {"validator": "download", "reason": "request_failed"}
            else:
                validation_result = validate_file_detailed(local_path)
                validation_status = validation_result.status
                sha256 = validation_result.sha256 or ""
                size_bytes = validation_result.size_bytes
                validation_detail = validation_result.detail
        else:
            validation_detail = {"validator": "dry_run"}
        record = DownloadRecord(
            document_id=hashlib.sha256(
                f"{company.company_id}|{source_url}|{final_url}".encode("utf-8")
            ).hexdigest()[:16],
            company_id=company.company_id,
            source_url=source_url,
            referrer_url=item.get("referrer_url"),
            final_url=final_url,
                section=section,
                year=year,
                document_type=document_type,
                title_hint=doc_class.title_hint,
                local_path=str(local_path),
                sha256=sha256,
                size_bytes=size_bytes,
                classification_method=doc_class.classification_method,
                classification_confidence=doc_class.classification_confidence,
                validation_status=validation_status,
                validation_detail=validation_detail,
                language=doc_class.language,
                reporting_year=doc_class.reporting_year,
                publication_year=doc_class.publication_year,
                quarter=doc_class.quarter,
                year_confidence=doc_class.year_confidence,
                content_type=content_type,
                duplicate_of=duplicate_of,
                page_type=doc_class.page_type,
                extension=extension,
                file_extension=extension,
                parent_page_title=item.get("parent_page_title"),
                discovery_path=item.get("discovery_path", []),
                site_section_confidence=item.get("site_section_confidence"),
                download_host=urlparse(final_url).netloc.lower() if final_url else urlparse(source_url).netloc.lower(),
            is_external_hosted_document=not self._is_allowed_domain(
                company, final_url if final_url else source_url
            ),
        )
        return record

    def _collect_embedded_documents(
        self,
        company: CompanyConfig,
        page_url: str,
        page_title: str,
        page_text: str,
        page_class: PageClassification,
        discovered_docs: dict[str, dict],
        discovery_path: list[str],
    ) -> None:
        allowed_exts = self.config.defaults.allowed_file_types
        for embedded_url in extract_embedded_document_urls(page_text):
            if len(discovered_docs) >= self.config.defaults.max_docs or embedded_url in discovered_docs:
                continue
            if not self._matches_period(company, embedded_url, "", page_title, page_class):
                continue
            doc_class = self.classifier.classify_document(
                url=embedded_url,
                anchor_text="",
                context_text=page_title,
                page_context=page_class,
            )
            if not self._document_is_in_period(company, doc_class, embedded_url, "", page_title):
                continue
            discovered_docs[embedded_url] = {
                "source_url": embedded_url,
                "referrer_url": page_url,
                "anchor_text": "",
                "context_text": page_title,
                "page_context": page_class,
                "document_classification": doc_class,
                "priority_score": self._score_candidate(company, embedded_url, "", page_title),
                "parent_page_title": page_title,
                "discovery_path": discovery_path + [embedded_url],
                "site_section_confidence": page_class.classification_confidence,
            }
            if self.progress is not None:
                self.progress.document_discovered(
                    discovered_documents=len(discovered_docs),
                    years=sorted(extract_years(" ".join([embedded_url, page_title]))),
                )

    def _collect_mziq_documents(
        self,
        company: CompanyConfig,
        page_url: str,
        page_title: str,
        page_text: str,
        page_class: PageClassification,
        discovered_docs: dict[str, dict],
        discovery_path: list[str],
    ) -> None:
        config = extract_mziq_page_config(page_text)
        if not config or len(discovered_docs) >= self.config.defaults.max_docs:
            return
        headers = {
            "Origin": f"{urlparse(page_url).scheme}://{urlparse(page_url).netloc}",
            "Referer": page_url,
        }
        categories = config["categories"]  # type: ignore[index]
        internal_names = [item["internal_name"] for item in categories]  # type: ignore[index]
        try:
            years_response = self.session.post(
                f"{config['base_url']}/company/{config['company_id']}/categoryInternalName/document/language/years",
                json={
                    "categoryInternalNames": internal_names,
                    "language_code": config["language"],
                },
                headers=headers,
                timeout=self.config.defaults.timeout_seconds,
            )
            years_response.raise_for_status()
            years_payload = years_response.json()
            years = years_payload.get("data", [])
        except Exception:
            return
        for year in years:
            try:
                year_int = int(year)
            except (TypeError, ValueError):
                continue
            if not self._year_in_target_period(company, year_int):
                continue
            if len(discovered_docs) >= self.config.defaults.max_docs:
                break
            try:
                docs_response = self.session.post(
                    f"{config['base_url']}/company/{config['company_id']}/filter/categories/year/meta",
                    json={
                        "year": year,
                        "categories": internal_names,
                        "language": config["language"],
                        "published": True,
                    },
                    headers=headers,
                    timeout=self.config.defaults.timeout_seconds,
                )
                docs_response.raise_for_status()
                docs_payload = docs_response.json()
                document_metas = docs_payload.get("data", {}).get("document_metas", [])
            except Exception:
                continue
            for meta in document_metas:
                document_url = meta.get("file_url") or meta.get("permalink") or meta.get("link_url")
                if not document_url:
                    continue
                document_url = canonicalize_url(str(document_url))
                if document_url in discovered_docs:
                    continue
                category_title = self._category_title_for_internal_name(
                    categories, meta.get("category_internal_name") or meta.get("internal_name")
                )
                anchor_text = str(meta.get("file_title") or category_title or "")
                context_text = " ".join(
                    part for part in [category_title, str(meta.get("file_year") or year)] if part
                )
                doc_class = self.classifier.classify_document(
                    url=document_url,
                    anchor_text=anchor_text,
                    context_text=context_text,
                    page_context=page_class,
                )
                if not self._document_is_in_period(company, doc_class, document_url, anchor_text, context_text):
                    continue
                discovered_docs[document_url] = {
                    "source_url": document_url,
                    "referrer_url": page_url,
                    "anchor_text": anchor_text,
                    "context_text": context_text,
                    "page_context": page_class,
                    "document_classification": doc_class,
                    "priority_score": self._score_candidate(company, document_url, anchor_text, context_text),
                    "parent_page_title": page_title,
                    "discovery_path": discovery_path + [document_url],
                    "site_section_confidence": page_class.classification_confidence,
                }
                if self.progress is not None:
                    self.progress.document_discovered(
                        discovered_documents=len(discovered_docs),
                        years=sorted(extract_years(" ".join([document_url, anchor_text, context_text]))),
                    )
                if len(discovered_docs) >= self.config.defaults.max_docs:
                    break

    def _category_title_for_internal_name(
        self, categories: list[dict[str, str]], internal_name: str | None
    ) -> str:
        if not internal_name:
            return ""
        for category in categories:
            if category.get("internal_name") == internal_name:
                return category.get("title", "")
        return ""

    def _is_allowed_domain(self, company: CompanyConfig, url: str) -> bool:
        domain = urlparse(url).netloc.lower()
        return domain in {allowed.lower() for allowed in company.allowed_domains}

    def _determine_extension(self, url: str) -> str:
        path = urlparse(url).path.lower()
        for extension in self.config.defaults.allowed_file_types:
            if path.endswith(f".{extension}"):
                return extension
        return "bin"

    def _score_candidate(
        self, company: CompanyConfig, url: str, anchor_text: str, context_text: str
    ) -> float:
        combined = f"{url} {anchor_text} {context_text}".lower()
        score = 0.0
        for keyword in company.keywords:
            if keyword in combined:
                score += 2.0
        for section in company.priority_sections:
            if section.replace("_", " ") in combined:
                score += 1.5
        for hint in SECTION_DISCOVERY_HINTS:
            if hint in combined:
                score += 1.25
        years = extract_years(combined)
        if years:
            score += 0.75
        if infer_quarter(combined):
            score += 0.5
        if is_archive_like(combined):
            score += 1.0
        start, end = self._target_year_bounds(company)
        if start is not None and end is not None and years:
            matching_years = sorted({year for year in years if start <= year <= end})
            if matching_years:
                score += 1.5
                oldest_year = matching_years[0]
                span = max(1, end - start)
                older_year_bonus = (end - oldest_year) / span
                score += round(older_year_bonus, 3)
        if "results" in combined or "earnings" in combined:
            score += 1.0
        return score

    def _target_year_bounds(self, company: CompanyConfig) -> tuple[int | None, int | None]:
        target_years = company.target_years or self.config.target_years
        if target_years is None:
            return None, None
        return target_years.start, target_years.end

    def _year_in_target_period(self, company: CompanyConfig, year: int | None) -> bool:
        start, end = self._target_year_bounds(company)
        if year is None or start is None or end is None:
            return True
        return start <= year <= end

    def _matches_period(
        self,
        company: CompanyConfig,
        url: str,
        anchor_text: str,
        context_text: str,
        page_context: PageClassification | None,
    ) -> bool:
        years = extract_years(
            " ".join([url, anchor_text, context_text, page_context.title_hint if page_context else ""])
        )
        if not years:
            return True
        return any(self._year_in_target_period(company, year) for year in years)

    def _document_is_in_period(
        self,
        company: CompanyConfig,
        doc_class: DocumentClassification,
        url: str,
        anchor_text: str,
        context_text: str,
    ) -> bool:
        years = extract_years(" ".join([url, anchor_text, context_text, doc_class.title_hint, doc_class.year or ""]))
        if doc_class.year:
            try:
                years.append(int(doc_class.year))
            except ValueError:
                pass
        if not years:
            return True
        return any(self._year_in_target_period(company, year) for year in years)

    def _should_enqueue_page(
        self,
        company: CompanyConfig,
        url: str,
        anchor_text: str,
        context_text: str,
        page_context: PageClassification | None,
        depth: int,
    ) -> bool:
        if depth > self.config.defaults.max_depth:
            return False
        combined = " ".join(
            [
                url,
                anchor_text,
                context_text,
                page_context.title_hint if page_context else "",
                page_context.section if page_context else "",
            ]
        )
        if is_archive_like(combined):
            return True
        normalized = combined.lower()
        path = urlparse(url).path.lower()
        if depth >= 2 and not any(hint in normalized or hint in path for hint in PAGE_PATH_HINTS):
            return False
        heuristic_score = self._score_candidate(company, url, anchor_text, context_text)
        default_keep = False
        if any(hint in normalized for hint in SECTION_DISCOVERY_HINTS):
            default_keep = self._matches_period(company, url, anchor_text, context_text, page_context)
        elif heuristic_score >= 1.5:
            default_keep = True
        return self.classifier.should_keep_page(
            url=url,
            anchor_text=anchor_text,
            context_text=context_text,
            page_context=page_context,
            heuristic_score=heuristic_score,
            default_keep=default_keep,
        )

    def _is_archive_page(self, text: str, page_class: PageClassification) -> bool:
        if page_class.page_type == "listing_page":
            return True
        return is_archive_like(text)

    def _is_likely_under_harvested_page(
        self,
        page_url: str,
        page_text: str,
        page_years: list[int],
        page_doc_delta: int,
    ) -> bool:
        return should_trigger_selenium_fallback(
            use_selenium_fallback=self.config.defaults.use_selenium_fallback,
            page_url=page_url,
            page_text=page_text,
            archive_years_detected=page_years,
            document_candidates_found=page_doc_delta,
        )

    def _render_with_selenium_if_needed(
        self,
        company: CompanyConfig,
        page_url: str,
        page_title: str,
        page_class: PageClassification,
        page_text: str,
        page_years: list[int],
        discovered_docs: dict[str, dict],
        discovery_path: list[str],
    ) -> bool:
        if self.selenium is None or not self.selenium.is_available().available:
            return False
        if not self._is_likely_under_harvested_page(page_url, page_text, page_years, 0):
            return False
        rendered = self.selenium.render(page_url)
        if not rendered.ok or not rendered.html:
            return False
        if self.progress is not None:
            self.progress.selenium(company.company_id, page_url)
        rendered_soup = BeautifulSoup(rendered.html, "html.parser")
        for link in rendered_soup.find_all("a", href=True):
            href = link.get("href", "").strip()
            if not href:
                continue
            absolute_url = canonicalize_url(urljoin(page_url, href))
            anchor_text = link.get_text(" ", strip=True)
            context_text = " ".join(link.parent.stripped_strings)[:600] if link.parent else ""
            if not looks_like_downloadable_link(
                absolute_url,
                anchor_text,
                context_text,
                self.config.defaults.allowed_file_types,
            ):
                continue
            if absolute_url in discovered_docs:
                continue
            doc_class = self.classifier.classify_document(
                url=absolute_url,
                anchor_text=anchor_text,
                context_text=context_text,
                page_context=page_class,
            )
            if not self._document_is_in_period(company, doc_class, absolute_url, anchor_text, context_text):
                continue
            discovered_docs[absolute_url] = {
                "source_url": absolute_url,
                "referrer_url": page_url,
                "anchor_text": anchor_text,
                "context_text": context_text,
                "page_context": page_class,
                "document_classification": doc_class,
                "priority_score": self._score_candidate(company, absolute_url, anchor_text, context_text) + 3.0,
                "parent_page_title": page_title,
                "discovery_path": discovery_path + [absolute_url],
                "site_section_confidence": page_class.classification_confidence,
                "selenium_discovered": True,
            }
            if self.progress is not None:
                self.progress.document_discovered(
                    discovered_documents=len(discovered_docs),
                    years=sorted(extract_years(" ".join([absolute_url, anchor_text, context_text]))),
                )
            if len(discovered_docs) >= self.config.defaults.max_docs:
                break
        return True
