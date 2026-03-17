"""Frontier selection under budget."""

from __future__ import annotations


class FrontierSelector:
    """Select top-scoring frontier candidates."""

    def select(self, scores: dict[str, float], top_k: int) -> list[str]:
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return [node_id for node_id, _ in ranked[:top_k]]
