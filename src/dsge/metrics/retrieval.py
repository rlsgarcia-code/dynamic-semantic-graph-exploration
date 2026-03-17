"""Retrieval metric interfaces for the prototype."""

from __future__ import annotations

from dsge.data.models import RetrievalHit


class RetrievalMetrics:
    """Compute simple retrieval diagnostics."""

    def summarize(self, hits: list[RetrievalHit]) -> dict[str, float]:
        if not hits:
            return {"count": 0.0, "mean_score": 0.0}
        mean_score = sum(hit.score for hit in hits) / len(hits)
        return {"count": float(len(hits)), "mean_score": mean_score}
