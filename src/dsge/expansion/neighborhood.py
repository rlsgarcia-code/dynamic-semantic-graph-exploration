"""Neighborhood expansion helpers."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class NeighborhoodExpander:
    """Collect local neighborhoods around selected frontier nodes."""

    def expand(self, state: GraphState, seeds: list[str], hop_limit: int = 1) -> set[str]:
        visited: set[str] = set(seeds)
        frontier: set[str] = set(seeds)
        for _ in range(max(0, hop_limit)):
            next_frontier: set[str] = set()
            for node_id in frontier:
                next_frontier.update(state.neighbors(node_id))
            next_frontier -= visited
            visited.update(next_frontier)
            frontier = next_frontier
            if not frontier:
                break
        return visited
