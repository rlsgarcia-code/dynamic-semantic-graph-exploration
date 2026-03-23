from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class SeleniumAvailability:
    available: bool
    reason: str | None = None


@dataclass(slots=True)
class RenderedPageResult:
    ok: bool
    html: str | None
    links: list[dict[str, str]]
    reason: str | None = None


def should_trigger_selenium_fallback(
    *,
    use_selenium_fallback: bool,
    page_url: str,
    page_text: str,
    archive_years_detected: list[int],
    document_candidates_found: int,
) -> bool:
    if not use_selenium_fallback:
        return False
    lowered = f"{page_url} {page_text[:4000]}".lower()
    js_hints = [
        "results center",
        "load more",
        "show more",
        "tab-pane",
        "accordion",
        "data-year",
        "data-quarter",
        "react",
        "__next",
        "vue",
        "ng-",
    ]
    if archive_years_detected and document_candidates_found <= max(1, len(archive_years_detected) // 2):
        return True
    return any(hint in lowered for hint in js_hints) and document_candidates_found == 0


class SeleniumFallback:
    def __init__(self, timeout_seconds: int = 20) -> None:
        self.timeout_seconds = timeout_seconds
        self._availability = self._probe()

    def is_available(self) -> SeleniumAvailability:
        return self._availability

    def _probe(self) -> SeleniumAvailability:
        try:
            import selenium  # noqa: F401
            from selenium import webdriver  # noqa: F401
            return SeleniumAvailability(True, None)
        except Exception as exc:  # pragma: no cover - optional dependency path
            return SeleniumAvailability(False, str(exc))

    def render(self, url: str) -> RenderedPageResult:
        if not self._availability.available:
            return RenderedPageResult(False, None, [], self._availability.reason or "selenium_unavailable")
        try:  # pragma: no cover - heavy runtime path
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait

            options = Options()
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            chrome_binary = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
            if chrome_binary.exists():
                options.binary_location = str(chrome_binary)
            driver = webdriver.Chrome(options=options)
            try:
                driver.set_page_load_timeout(self.timeout_seconds)
                driver.get(url)
                WebDriverWait(driver, self.timeout_seconds).until(
                    lambda current: current.execute_script("return document.readyState") == "complete"
                )
                for element in driver.find_elements(By.CSS_SELECTOR, "[aria-expanded='false'], button, [role='tab']")[:30]:
                    try:
                        element.click()
                    except Exception:
                        continue
                html = driver.page_source
                links = []
                for element in driver.find_elements(By.CSS_SELECTOR, "a[href]"):
                    href = element.get_attribute("href") or ""
                    text = (element.text or "").strip()
                    if href:
                        links.append({"href": href, "text": text})
                return RenderedPageResult(True, html, links)
            finally:
                driver.quit()
        except Exception as exc:
            return RenderedPageResult(False, None, [], str(exc))
