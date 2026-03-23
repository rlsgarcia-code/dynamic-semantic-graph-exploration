"""Exploration metrics over replay artifacts."""

from __future__ import annotations

from dsge.evaluation.protocols import EvaluationProtocol
from dsge.viz.replay import ReplayRun


class ExplorationMetrics:
    """Summarize frontier-driven exploration behavior across iterations."""

    def summarize(self, run: ReplayRun, protocol: EvaluationProtocol | None = None) -> dict[str, float]:
        metrics = [snapshot.metrics for snapshot in run.snapshots]
        expanded_total = sum(float(metric.get("expanded", 0.0)) for metric in metrics)
        frontier_total = sum(float(metric.get("frontiers", 0.0)) for metric in metrics)
        frontier_utilization = frontier_total / max(1.0, expanded_total)

        node_counts = [float(metric.get("graph_nodes", 0.0)) for metric in metrics]
        information_gain_proxy = 0.0
        if len(node_counts) > 1:
            deltas = [max(0.0, right - left) for left, right in zip(node_counts, node_counts[1:])]
            information_gain_proxy = sum(deltas) / len(deltas)

        final_snapshot = run.snapshots[-1]
        covered_documents = {
            str(node.provenance.get("document_id", ""))
            for node in final_snapshot.nodes
            if node.provenance.get("document_id")
        }
        total_documents = len(protocol.documents) if protocol else max(1, len(covered_documents))
        semantic_coverage_proxy = len(covered_documents) / max(1, total_documents)
        return {
            "frontier_utilization": frontier_utilization,
            "information_gain_proxy": information_gain_proxy,
            "semantic_coverage_proxy": semantic_coverage_proxy,
        }
