"""Dynamic graph state containers for iterative exploration.

Paper SSOT mapping:
- Methods: dynamic graph with typed nodes/edges and iterative snapshots.
TODO(paper-stage): add immutable snapshot persistence for full reproducibility.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from dsge.core.edge_types import EdgeType
from dsge.core.node_types import NodeType


@dataclass(slots=True)
class GraphNode:
    """Node entity tracked during iterative exploration."""

    node_id: str
    node_type: NodeType
    text: str
    relevance: float = 0.0
    embedding: list[float] | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class GraphEdge:
    """Typed weighted relation between two nodes."""

    source_id: str
    target_id: str
    edge_type: EdgeType
    weight: float = 1.0
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class GraphState:
    """Mutable in-memory graph state for the DSGE loop."""

    iteration_id: int = 0
    nodes: dict[str, GraphNode] = field(default_factory=dict)
    edges: list[GraphEdge] = field(default_factory=list)
    adjacency: dict[str, set[str]] = field(default_factory=dict)

    def add_node(self, node: GraphNode) -> None:
        """Insert or update a node."""

        self.nodes[node.node_id] = node
        self.adjacency.setdefault(node.node_id, set())

    def add_edge(self, edge: GraphEdge) -> None:
        """Insert an undirected adjacency relation."""

        if edge.source_id == edge.target_id:
            return
        if edge.source_id not in self.nodes or edge.target_id not in self.nodes:
            return
        self.edges.append(edge)
        self.adjacency.setdefault(edge.source_id, set()).add(edge.target_id)
        self.adjacency.setdefault(edge.target_id, set()).add(edge.source_id)

    def neighbors(self, node_id: str) -> set[str]:
        """Get neighboring node ids for a node."""

        return self.adjacency.get(node_id, set())

    def snapshot_counts(self) -> dict[str, int]:
        """Return lightweight graph diagnostics."""

        return {"nodes": len(self.nodes), "edges": len(self.edges)}
