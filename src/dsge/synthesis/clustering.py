"""Evidence clustering before synthesis-node creation."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class SynthesisClusterer:
    """Create coarse clusters from neighborhoods around frontier nodes."""

    def cluster(self, state: GraphState, seed_node_ids: list[str]) -> list[list[str]]:
        clusters: list[list[str]] = []
        for seed in seed_node_ids:
            neighborhood = {seed}
            neighborhood.update(state.neighbors(seed))
            clusters.append(sorted(neighborhood))
        return clusters
