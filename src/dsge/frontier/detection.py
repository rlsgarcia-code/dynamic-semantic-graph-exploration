"""Frontier node detection from relevance/coverage signals."""

from __future__ import annotations

from dsge.config.schema import FrontierConfig
from dsge.core.graph_state import GraphState
from dsge.core.node_types import NodeType


class FrontierDetector:
    """Detect nodes likely to expand novel context."""

    def __init__(self, config: FrontierConfig) -> None:
        self.config = config

    def detect(self, state: GraphState) -> list[str]:
        """Return node ids with high relevance and remaining expansion utility."""

        frontier: list[str] = []
        for node_id, node in state.nodes.items():
            if node.node_type != NodeType.RAW_CHUNK:
                continue
            degree = len(state.neighbors(node_id))
            if node.metadata.get("expanded", False):
                continue
            if node.relevance >= self.config.min_relevance and degree <= self.config.max_degree:
                frontier.append(node_id)
        return frontier
