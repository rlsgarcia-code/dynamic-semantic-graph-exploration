"""Prompt templates used by synthesis and answering stages."""

from __future__ import annotations


class PromptTemplateRegistry:
    """Registry of minimal prompts for paper-stage prototype."""

    def synthesis_prompt(self, evidence: list[str]) -> str:
        """Prompt for synthesis-node summarization.

        TODO(paper-stage): align with exact prompt protocol from manuscript.
        """

        joined = "\n- ".join([""] + [snippet.strip() for snippet in evidence if snippet.strip()])
        return (
            "Resuma o conjunto de evidencias em uma sintese curta e factual, "
            "preservando rastreabilidade:\n"
            f"{joined}"
        )

    def answer_prompt(self, query: str, context: list[str]) -> str:
        """Prompt for final question answering over graph context."""

        context_block = "\n".join(f"[{idx+1}] {text.strip()}" for idx, text in enumerate(context))
        return (
            f"Pergunta: {query.strip()}\n"
            "Contexto relevante do grafo:\n"
            f"{context_block}\n"
            "Responda de forma objetiva e cite os itens usados."
        )
