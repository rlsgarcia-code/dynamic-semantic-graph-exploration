"""Retrieval quality metrics over saved runs."""

from __future__ import annotations

from dsge.evaluation.protocols import EvaluationCase
from dsge.viz.replay import ReplayRun


def _tokenize(text: str) -> set[str]:
    return {token.strip(".,!?;:").lower() for token in text.split() if token.strip(".,!?;:")}


class RetrievalMetrics:
    """Compute retrieval-oriented metrics over replay artifacts."""

    def summarize(self, run: ReplayRun, case: EvaluationCase | None = None) -> dict[str, float | None]:
        final_snapshot = run.snapshots[-1]
        chunk_nodes = [node for node in final_snapshot.nodes if node.node_type == "raw_chunk"]
        retrieved_document_ids = {str(node.provenance.get("document_id", "")) for node in chunk_nodes if node.provenance.get("document_id")}
        if case and case.relevant_document_ids:
            relevant = set(case.relevant_document_ids)
            precision = len(retrieved_document_ids.intersection(relevant)) / max(1, len(retrieved_document_ids))
            recall = len(retrieved_document_ids.intersection(relevant)) / max(1, len(relevant))
            return {
                "context_precision": precision,
                "context_recall": recall,
                "context_precision_proxy": precision,
                "context_recall_proxy": recall,
            }

        query_tokens = _tokenize(run.result.get("query", ""))
        relevant_hits = 0
        for node in chunk_nodes:
            if query_tokens.intersection(_tokenize(node.preview)):
                relevant_hits += 1
        precision_proxy = relevant_hits / max(1, len(chunk_nodes))
        recall_proxy = relevant_hits / max(1, len(query_tokens))
        return {
            "context_precision": None,
            "context_recall": None,
            "context_precision_proxy": precision_proxy,
            "context_recall_proxy": min(1.0, recall_proxy),
        }
