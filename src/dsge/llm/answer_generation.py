"""Graph-conditioned answer generation."""

from __future__ import annotations

from dsge.core.graph_state import GraphState
from dsge.llm.base import BaseLLMClient
from dsge.llm.prompts import PromptTemplateRegistry


class AnswerGenerator:
    """Generate answers using highest-relevance graph context."""

    def __init__(self, llm: BaseLLMClient, prompts: PromptTemplateRegistry | None = None) -> None:
        self.llm = llm
        self.prompts = prompts or PromptTemplateRegistry()

    def generate(self, query: str, state: GraphState, top_k: int = 5) -> str:
        """Generate a minimal answer from graph state.

        TODO(paper-stage): integrate richer citation/provenance references.
        """

        ranked = sorted(state.nodes.values(), key=lambda node: node.relevance, reverse=True)
        context = [node.text for node in ranked[:top_k] if node.text.strip()]
        if not context:
            return "Sem contexto suficiente no grafo para responder."
        prompt = self.prompts.answer_prompt(query=query, context=context)
        response = self.llm.complete(prompt, system_prompt="Use apenas o contexto fornecido.")
        if response.startswith("[degraded-llm]"):
            bullets = [f"- {text}" for text in context[:top_k]]
            return "Resposta degradada baseada em evidencias:\n" + "\n".join(bullets)
        return response
