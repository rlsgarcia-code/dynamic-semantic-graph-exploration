"""Stability metrics over replay artifacts."""

from __future__ import annotations

from dsge.viz.replay import ReplayRun


class StabilityMetrics:
    """Track convergence and graph change across iterations."""

    def summarize(self, run: ReplayRun) -> dict[str, float]:
        deltas = [float(snapshot.metrics.get("convergence_delta", 0.0)) for snapshot in run.snapshots]
        mean_delta = (sum(deltas) / len(deltas)) if deltas else 0.0
        max_delta = max(deltas) if deltas else 0.0

        edge_changes: list[float] = []
        for left, right in zip(run.snapshots, run.snapshots[1:]):
            left_edges = {edge.edge_id for edge in left.edges}
            right_edges = {edge.edge_id for edge in right.edges}
            edge_changes.append(float(len(left_edges.symmetric_difference(right_edges))))
        graph_change = (sum(edge_changes) / len(edge_changes)) if edge_changes else 0.0
        return {
            "diffusion_convergence_max_delta": max_delta,
            "diffusion_convergence_mean_delta": mean_delta,
            "graph_change": graph_change,
        }
