"""Coarsening policies for merge/compression decisions."""

from __future__ import annotations

from dsge.config.schema import CoarseningConfig
from dsge.core.graph_state import GraphNode
from dsge.core.node_types import NodeType


class CoarseningPolicy:
    """Minimal policy driven by relevance threshold."""

    def __init__(self, config: CoarseningConfig) -> None:
        self.config = config

    def should_remove(self, node: GraphNode) -> bool:
        if node.node_type == NodeType.QUERY and self.config.preserve_query_node:
            return False
        return node.relevance < self.config.min_relevance
