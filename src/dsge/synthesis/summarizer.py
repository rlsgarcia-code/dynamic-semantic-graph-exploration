"""Summarization for synthesis clusters."""

from __future__ import annotations

from dsge.llm.base import BaseLLMClient
from dsge.llm.prompts import PromptTemplateRegistry


class SynthesisSummarizer:
    """Create cluster summaries, optionally using an LLM backend."""

    def __init__(self, llm: BaseLLMClient, prompts: PromptTemplateRegistry | None = None) -> None:
        self.llm = llm
        self.prompts = prompts or PromptTemplateRegistry()

    def summarize(self, evidence_texts: list[str], max_chars: int = 240) -> str:
        """Generate summary for synthesis-node content."""

        if not evidence_texts:
            return ""
        extractive = self._extractive_summary(evidence_texts, max_chars=max_chars)
        prompt = self.prompts.synthesis_prompt(evidence_texts)
        text = self.llm.complete(prompt, system_prompt="Gere uma sintese curta e fiel ao contexto.")
        text = " ".join(text.split())
        if not text or text.startswith("[degraded-llm]"):
            return extractive
        return text[:max_chars]

    def _extractive_summary(self, evidence_texts: list[str], max_chars: int) -> str:
        snippets: list[str] = []
        for text in evidence_texts:
            snippet = " ".join(text.split())
            if not snippet:
                continue
            snippets.append(snippet)
            joined = " | ".join(snippets)
            if len(joined) >= max_chars:
                break
        return " | ".join(snippets)[:max_chars]
