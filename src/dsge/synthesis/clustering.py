"""Evidence clustering before synthesis-node creation."""

from __future__ import annotations

from dsge.config.schema import SynthesisConfig
from dsge.core.graph_state import GraphState


class SynthesisClusterer:
    """Create coarse clusters from neighborhoods around frontier nodes."""

    def __init__(self, config: SynthesisConfig) -> None:
        self.config = config

    def cluster(self, state: GraphState, seed_node_ids: list[str]) -> list[list[str]]:
        clusters: list[list[str]] = []
        seen: list[set[str]] = []
        for seed in seed_node_ids:
            neighborhood = {seed}
            neighborhood.update(state.neighbors(seed))
            if len(neighborhood) < self.config.min_cluster_size:
                continue
            if any((len(neighborhood.intersection(existing)) / max(1, len(neighborhood.union(existing)))) > 0.6 for existing in seen):
                continue
            seen.append(set(neighborhood))
            clusters.append(sorted(neighborhood))
            if len(clusters) >= self.config.max_clusters_per_iteration:
                break
        return clusters
