"""Efficiency metrics over replay artifacts."""

from __future__ import annotations

from dsge.viz.replay import ReplayRun


def _count_tokens(text: str) -> int:
    return len([token for token in text.split() if token])


class EfficiencyMetrics:
    """Report runtime and token-oriented proxies."""

    def summarize(self, run: ReplayRun) -> dict[str, float]:
        result = run.result
        elapsed_seconds = float(result.get("elapsed_seconds", 0.0))
        iterations = max(1, len(run.snapshots))
        seconds_per_iteration = elapsed_seconds / iterations
        final_nodes = float(run.snapshots[-1].counts.get("nodes", 0))
        first_nodes = float(run.snapshots[0].counts.get("nodes", 0))
        node_growth_rate = (final_nodes - first_nodes) / max(1.0, iterations - 1.0)
        answer_tokens = max(1, _count_tokens(str(result.get("answer", ""))))
        token_efficiency_proxy = final_nodes / answer_tokens
        return {
            "elapsed_seconds": elapsed_seconds,
            "seconds_per_iteration": seconds_per_iteration,
            "node_growth_rate": node_growth_rate,
            "token_efficiency_proxy": token_efficiency_proxy,
        }
