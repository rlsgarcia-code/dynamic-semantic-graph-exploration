from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

try:
    from tqdm import tqdm
except Exception:  # pragma: no cover - optional dependency fallback
    tqdm = None


@dataclass(slots=True)
class ProgressState:
    company_id: str | None = None
    discovered_documents: int = 0
    downloaded_documents: int = 0
    queued_pages: int = 0
    years: list[int] | None = None


class ProgressReporter:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled and tqdm is not None
        self.state = ProgressState()
        self._lock = Lock()
        self._global_companies = None
        self._global_downloads = None
        self._company_pages = None
        self._company_downloads = None

    def start_run(self, total_companies: int, max_docs_per_company: int) -> None:
        if not self.enabled:
            return
        self._global_companies = tqdm(
            total=total_companies,
            desc="Companies",
            position=0,
            unit="company",
            leave=True,
        )
        self._global_downloads = tqdm(
            total=max(1, total_companies * max_docs_per_company),
            desc="Run docs",
            position=1,
            unit="doc",
            leave=True,
        )

    def start_company(self, company_id: str, max_pages: int, max_docs: int) -> None:
        self.state = ProgressState(company_id=company_id, years=[])
        if not self.enabled:
            return
        self._company_pages = tqdm(
            total=max_pages,
            desc=f"{company_id}: pages",
            position=2,
            unit="page",
            leave=False,
        )
        self._company_downloads = tqdm(
            total=max_docs,
            desc=f"{company_id}: docs",
            position=3,
            unit="doc",
            leave=False,
        )
        self._refresh_company()

    def resume(self, company_id: str, detail: str) -> None:
        self._write(f"[resume] {company_id}: {detail}")

    def retry(self, company_id: str, phase: str, attempt: int, error: str) -> None:
        self._write(f"[retry] {company_id} {phase} attempt {attempt}: {error}")

    def selenium(self, company_id: str, page_url: str) -> None:
        self._write(f"[selenium] {company_id}: {page_url}")

    def page_processed(self, queued_pages: int, discovered_documents: int, years: list[int]) -> None:
        with self._lock:
            self.state.queued_pages = queued_pages
            self.state.discovered_documents = discovered_documents
            self.state.years = years
            if self._company_pages is not None:
                self._company_pages.update(1)
            self._refresh_company()

    def document_discovered(self, discovered_documents: int, years: list[int]) -> None:
        with self._lock:
            self.state.discovered_documents = discovered_documents
            self.state.years = years
            self._refresh_company()

    def document_downloaded(self, downloaded_documents: int, years: list[int]) -> None:
        with self._lock:
            self.state.downloaded_documents = downloaded_documents
            self.state.years = years
            if self._company_downloads is not None:
                self._company_downloads.update(1)
            if self._global_downloads is not None:
                self._global_downloads.update(1)
            self._refresh_company()

    def complete_company(self, company_id: str) -> None:
        if self._global_companies is not None:
            self._global_companies.update(1)
            self._global_companies.set_postfix_str(f"current={company_id}")
        self._close_company_bars()

    def close(self) -> None:
        self._close_company_bars()
        if self._global_companies is not None:
            self._global_companies.close()
        if self._global_downloads is not None:
            self._global_downloads.close()

    def _refresh_company(self) -> None:
        if not self.enabled or self._company_pages is None or self._company_downloads is None:
            return
        years = ",".join(str(year) for year in (self.state.years or [])[-4:]) or "-"
        self._company_pages.set_postfix_str(
            f"queued={self.state.queued_pages} docs={self.state.discovered_documents} years={years}"
        )
        self._company_downloads.set_postfix_str(
            f"downloaded={self.state.downloaded_documents} discovered={self.state.discovered_documents} years={years}"
        )

    def _close_company_bars(self) -> None:
        if self._company_pages is not None:
            self._company_pages.close()
            self._company_pages = None
        if self._company_downloads is not None:
            self._company_downloads.close()
            self._company_downloads = None

    def _write(self, message: str) -> None:
        if self.enabled and tqdm is not None:
            tqdm.write(message)
        else:
            print(message)
