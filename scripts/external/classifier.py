from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from llm_helper import LLMHelper
from manifest_models import CompanyConfig, DocumentClassification, PageClassification


YEAR_RE = re.compile(r"\b(20\d{2}|19\d{2})\b")
QUARTER_RE = re.compile(r"\b(q[1-4]|[1-4]q|first quarter|second quarter|third quarter|fourth quarter)\b", re.I)
YEAR_NEAR_QUARTER_RE = re.compile(r"\b(?:q([1-4])|([1-4])q)[\s\-_]*(20\d{2})\b", re.I)

SECTION_PATTERNS = {
    "results": ["result", "earnings", "financial report", "quarterly", "annual report"],
    "central_resultados": ["results center", "central resultados", "central de resultados"],
    "market_communications": ["market communication", "press release", "notice to the market"],
    "informacoes_mercado": ["informacoes ao mercado", "notice to the market", "material fact"],
    "regulatory_news": ["regulatory news", "filing", "sec", "form 6-k", "form 8-k"],
    "investor_relations": ["investor", "shareholder", "ir"],
}

DOCUMENT_PATTERNS = {
    "investor_kit": ["investor kit", "kit do investidor"],
    "tax_report": ["tax report", "income tax", "yield report"],
    "sustainability_report": ["sustainability report", "relatório de sustentabilidade"],
    "webcast_audio": ["webcast", "audiocast", "audio", "earnings release call"],
    "transcript": ["transcript", "prepared remarks", "webcast transcription"],
    "spreadsheet_results": ["xls", "xlsx", "spreadsheet", "data pack", "databook"],
    "presentation": ["presentation", "slides", "plano de negócios", "business plan"],
    "annual_report": ["annual report", "20-f", "reference form", "universal registration document"],
    "quarterly_results": ["quarterly", "q1", "q2", "q3", "q4", "earnings", "financial performance", "production and sales"],
    "financial_statement": ["financial statement", "financial statements", "form 20-f"],
    "material_fact": ["material fact", "fato relevante"],
    "market_communication": ["notice to the market", "press release", "communication"],
}

PAGE_TYPE_PATTERNS = {
    "listing_page": ["results center", "investors", "press releases", "reports", "archive"],
    "results_page": ["results", "earnings", "quarterly", "financial statements"],
    "market_communication": ["notice to the market", "material fact", "regulatory news"],
}
ARCHIVE_PATTERNS = [
    "archive",
    "results center",
    "historical",
    "annual reports",
    "reports",
    "publications",
    "press releases",
    "regulated information",
    "regulatory news",
    "notices to the market",
    "market communications",
    "download center",
]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _find_year(text: str) -> str | None:
    match = YEAR_RE.search(text)
    return match.group(1) if match else None


def extract_years(text: str) -> list[int]:
    return sorted({int(match) for match in YEAR_RE.findall(text or "")})


def infer_quarter(text: str) -> str | None:
    match = QUARTER_RE.search(text or "")
    if not match:
        return None
    token = match.group(1).lower()
    mapping = {
        "q1": "Q1",
        "1q": "Q1",
        "first quarter": "Q1",
        "q2": "Q2",
        "2q": "Q2",
        "second quarter": "Q2",
        "q3": "Q3",
        "3q": "Q3",
        "third quarter": "Q3",
        "q4": "Q4",
        "4q": "Q4",
        "fourth quarter": "Q4",
    }
    return mapping.get(token)


def is_archive_like(text: str) -> bool:
    normalized = _normalize(text)
    return any(pattern in normalized for pattern in ARCHIVE_PATTERNS)


def period_contains_year(start: int | None, end: int | None, year: int | None) -> bool:
    if year is None or start is None or end is None:
        return True
    return start <= year <= end


def infer_document_period(
    url: str,
    anchor_text: str,
    context_text: str,
    page_context: PageClassification | None,
) -> tuple[str | None, str | None, str | None, float | None]:
    page_title = page_context.title_hint if page_context else ""
    text_blob = " ".join([anchor_text, context_text, page_title])
    full_blob = " ".join([url, anchor_text, context_text, page_title])
    url_years = extract_years(url)
    text_years = extract_years(text_blob)
    quarter_match = YEAR_NEAR_QUARTER_RE.search(full_blob)
    if quarter_match:
        quarter = f"Q{quarter_match.group(1) or quarter_match.group(2)}"
        reporting_year = quarter_match.group(3)
    else:
        quarter = infer_quarter(full_blob)
        reporting_year = None
    if reporting_year is None and text_years:
        reporting_year = str(text_years[0])
    if reporting_year is None and page_context and page_context.year:
        reporting_year = page_context.year
    publication_year = str(max(url_years)) if url_years else None
    if publication_year is None and text_years:
        publication_year = str(max(text_years))
    if reporting_year is None and publication_year is not None:
        reporting_year = publication_year
    confidence = 0.55
    if quarter_match:
        confidence = 0.95
    elif reporting_year and publication_year and reporting_year != publication_year:
        confidence = 0.88
    elif reporting_year and publication_year and reporting_year == publication_year:
        confidence = 0.9
    elif reporting_year or publication_year:
        confidence = 0.7
    return reporting_year, publication_year, quarter, confidence


def _score_patterns(text: str, patterns: dict[str, list[str]]) -> tuple[str, float, list[str]]:
    normalized = _normalize(text)
    best_label = "unknown"
    best_score = 0.0
    best_hits: list[str] = []
    for label, terms in patterns.items():
        hits = [term for term in terms if term in normalized]
        score = float(len(hits))
        if score > best_score:
            best_label = label
            best_score = score
            best_hits = hits
    return best_label, min(0.99, 0.35 + (0.12 * best_score)), best_hits


def _language_from_url(url: str) -> str | None:
    path = urlparse(url).path.lower()
    if "/en/" in path or path.endswith("/en"):
        return "en"
    if "/pt/" in path or "/pt-br/" in path or path.endswith("/pt-br"):
        return "pt"
    return None


@dataclass(slots=True)
class ClassificationStats:
    llm_attempted: bool = False
    llm_successes: int = 0
    llm_failures: int = 0


class IRClassifier:
    def __init__(
        self,
        company: CompanyConfig,
        use_llm: bool,
        llm_provider: str,
        llm_model: str,
        timeout_seconds: int,
    ) -> None:
        self.company = company
        self.use_llm = use_llm
        self.llm = LLMHelper(llm_provider, llm_model, timeout_seconds) if use_llm else None
        self.stats = ClassificationStats()
        self._page_keep_cache: dict[str, tuple[bool, float]] = {}

    def classify_page(
        self,
        url: str,
        title: str,
        headings: list[str],
        breadcrumbs: list[str],
        nearby_text: str,
    ) -> PageClassification:
        combined = " ".join([url, title, *headings, *breadcrumbs, nearby_text, *self.company.keywords])
        page_type, page_conf, page_hits = _score_patterns(combined, PAGE_TYPE_PATTERNS)
        section, section_conf, section_hits = _score_patterns(
            combined + " " + " ".join(self.company.priority_sections),
            SECTION_PATTERNS,
        )
        year = _find_year(combined)
        language = _language_from_url(url)
        evidence = page_hits + section_hits
        result = PageClassification(
            page_type=page_type,
            section=section,
            year=year,
            title_hint=title or headings[0] if headings else title,
            language=language,
            classification_method="heuristic",
            classification_confidence=round(max(page_conf, section_conf), 3),
            evidence=evidence,
        )
        llm_result = self._classify_with_llm(
            url=url,
            title=title,
            headings=headings,
            nearby_text=nearby_text,
            current=result,
        )
        return llm_result or result

    def classify_document(
        self,
        url: str,
        anchor_text: str,
        context_text: str,
        page_context: PageClassification | None,
    ) -> DocumentClassification:
        combined = " ".join(
            [
                url,
                anchor_text,
                context_text,
                page_context.title_hint if page_context else "",
                page_context.section if page_context else "",
                " ".join(self.company.keywords),
            ]
        )
        document_type, doc_conf, doc_hits = _score_patterns(combined, DOCUMENT_PATTERNS)
        section, section_conf, section_hits = _score_patterns(
            combined + " " + " ".join(self.company.priority_sections),
            SECTION_PATTERNS,
        )
        year = _find_year(combined) or (page_context.year if page_context else None)
        reporting_year, publication_year, quarter, year_confidence = infer_document_period(
            url=url,
            anchor_text=anchor_text,
            context_text=context_text,
            page_context=page_context,
        )
        year = reporting_year or year
        title_hint = anchor_text.strip() or (page_context.title_hint if page_context else url.rsplit("/", 1)[-1])
        language = _language_from_url(url) or (page_context.language if page_context else None)
        classification = DocumentClassification(
            section=section,
            year=year,
            reporting_year=reporting_year,
            publication_year=publication_year,
            quarter=quarter,
            year_confidence=year_confidence,
            document_type=document_type,
            title_hint=title_hint,
            language=language,
            classification_method="heuristic",
            classification_confidence=round(max(doc_conf, section_conf), 3),
            page_type=page_context.page_type if page_context else None,
            evidence=doc_hits + section_hits,
        )
        llm_result = self._classify_with_llm(
            url=url,
            title=title_hint,
            headings=[],
            nearby_text=context_text,
            current=classification,
        )
        if isinstance(llm_result, DocumentClassification):
            return llm_result
        return classification

    def _classify_with_llm(
        self,
        url: str,
        title: str,
        headings: list[str],
        nearby_text: str,
        current: PageClassification | DocumentClassification,
    ) -> PageClassification | DocumentClassification | None:
        if not self.use_llm or self.llm is None or not self.llm.is_enabled():
            return None
        self.stats.llm_attempted = True
        prompt = (
            f"Company: {self.company.display_name}\n"
            f"URL: {url}\n"
            f"Title: {title}\n"
            f"Headings: {headings}\n"
            f"Nearby text: {nearby_text[:1500]}\n"
            f"Current heuristic classification: {current}\n"
            "Prefer IR-specific labels only."
        )
        result = self.llm.classify(prompt)
        if not result.ok or not result.content:
            self.stats.llm_failures += 1
            return None
        self.stats.llm_successes += 1
        payload: dict[str, Any] = result.content
        method = "hybrid"
        raw_confidence = payload.get("confidence", current.classification_confidence)
        try:
            confidence = float(
                current.classification_confidence if raw_confidence is None else raw_confidence
            )
        except (TypeError, ValueError):
            confidence = current.classification_confidence
        if isinstance(current, PageClassification):
            return PageClassification(
                page_type=str(payload.get("page_type") or current.page_type),
                section=str(payload.get("section") or current.section),
                year=str(payload.get("year")) if payload.get("year") else current.year,
                title_hint=str(payload.get("title_hint") or current.title_hint),
                language=str(payload.get("language") or current.language)
                if payload.get("language") or current.language
                else None,
                classification_method=method,
                classification_confidence=round(confidence, 3),
                evidence=current.evidence,
            )
        return DocumentClassification(
            section=str(payload.get("section") or current.section),
            year=str(payload.get("year")) if payload.get("year") else current.year,
            reporting_year=str(payload.get("reporting_year")) if payload.get("reporting_year") else current.reporting_year,
            publication_year=str(payload.get("publication_year")) if payload.get("publication_year") else current.publication_year,
            quarter=str(payload.get("quarter")) if payload.get("quarter") else current.quarter,
            year_confidence=round(confidence, 3),
            document_type=str(payload.get("document_type") or current.document_type),
            title_hint=str(payload.get("title_hint") or current.title_hint),
            language=str(payload.get("language") or current.language)
            if payload.get("language") or current.language
            else None,
            classification_method=method,
            classification_confidence=round(confidence, 3),
            page_type=str(payload.get("page_type") or current.page_type)
            if payload.get("page_type") or current.page_type
            else None,
            evidence=current.evidence,
        )

    def should_keep_page(
        self,
        *,
        url: str,
        anchor_text: str,
        context_text: str,
        page_context: PageClassification | None,
        heuristic_score: float,
        default_keep: bool,
    ) -> bool:
        if not default_keep:
            return False
        if not self.use_llm or self.llm is None or not self.llm.is_enabled():
            return default_keep
        cache_key = "|".join(
            [
                url,
                anchor_text[:200],
                context_text[:400],
                page_context.page_type if page_context else "",
                str(round(heuristic_score, 3)),
            ]
        )
        cached = self._page_keep_cache.get(cache_key)
        if cached is not None:
            return cached[0]
        if heuristic_score >= 3.0:
            self._page_keep_cache[cache_key] = (True, heuristic_score)
            return True
        self.stats.llm_attempted = True
        prompt = (
            f"Company: {self.company.display_name}\n"
            f"URL: {url}\n"
            f"Anchor: {anchor_text[:300]}\n"
            f"Context: {context_text[:1000]}\n"
            f"Current page context: {page_context}\n"
            f"Heuristic score: {heuristic_score}\n"
            "Task: decide whether this page should remain in an Investor Relations historical discovery crawl. "
            "Return JSON only with keys keep_page, relevance, section, page_type, confidence. "
            "Use keep_page=false for broad corporate, marketing, startup, careers, or unrelated non-IR pages."
        )
        result = self.llm.classify(prompt)
        if not result.ok or not result.content:
            self.stats.llm_failures += 1
            self._page_keep_cache[cache_key] = (default_keep, heuristic_score)
            return default_keep
        self.stats.llm_successes += 1
        payload = result.content
        keep_page = bool(payload.get("keep_page", payload.get("relevance", "keep") != "drop"))
        confidence = float(payload.get("confidence", heuristic_score) or heuristic_score)
        if confidence < 0.55:
            keep_page = default_keep
        self._page_keep_cache[cache_key] = (keep_page, confidence)
        return keep_page
