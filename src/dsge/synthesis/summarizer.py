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
        """Generate summary for synthesis-node content.

        TODO(paper-stage): add structured claims + confidence.
        """

        if not evidence_texts:
            return ""
        prompt = self.prompts.synthesis_prompt(evidence_texts)
        text = self.llm.complete(prompt, system_prompt="Gere uma sintese curta e fiel ao contexto.")
        text = " ".join(text.split())
        return text[:max_chars]
