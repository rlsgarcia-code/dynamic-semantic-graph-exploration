"""Merge/coarsening metrics over replay artifacts."""

from __future__ import annotations

from dsge.viz.replay import ReplayRun


class MergeMetrics:
    """Compute merge/coarsening proxies from run records."""

    def summarize(self, run: ReplayRun) -> dict[str, float]:
        node_counts = [float(snapshot.counts.get("nodes", 0)) for snapshot in run.snapshots]
        peak_nodes = max(node_counts, default=0.0)
        final_nodes = node_counts[-1] if node_counts else 0.0
        merge_events = sum(float(snapshot.metrics.get("merged", 0.0)) for snapshot in run.snapshots)
        compression_ratio = (peak_nodes / final_nodes) if final_nodes else 0.0
        merge_accuracy_proxy = merge_events / max(1.0, peak_nodes)
        return {
            "merge_compression_ratio": compression_ratio,
            "merge_accuracy_proxy": merge_accuracy_proxy,
        }
