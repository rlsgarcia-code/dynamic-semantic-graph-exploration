"""Dynamic graph state containers for iterative exploration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from dsge.core.edge_types import EdgeType
from dsge.core.node_types import NodeType


@dataclass(slots=True)
class GraphNode:
    """Node entity tracked during iterative exploration."""

    node_id: str
    node_type: NodeType
    text: str
    relevance: float = 0.0
    seed_relevance: float = 0.0
    embedding: list[float] | None = None
    created_iteration: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class GraphEdge:
    """Typed weighted relation between two nodes."""

    source_id: str
    target_id: str
    edge_type: EdgeType
    weight: float = 1.0
    created_iteration: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class GraphState:
    """Mutable in-memory graph state for the DSGE loop."""

    run_id: str = ""
    query_text: str = ""
    iteration_id: int = 0
    nodes: dict[str, GraphNode] = field(default_factory=dict)
    edges: list[GraphEdge] = field(default_factory=list)
    adjacency: dict[str, set[str]] = field(default_factory=dict)
    edge_index: set[tuple[str, str, str]] = field(default_factory=set)
    history: list[dict[str, Any]] = field(default_factory=list)

    def add_node(self, node: GraphNode) -> None:
        """Insert or update a node."""

        existing = self.nodes.get(node.node_id)
        if existing is not None:
            node.relevance = max(existing.relevance, node.relevance)
            node.seed_relevance = max(existing.seed_relevance, node.seed_relevance)
            merged_metadata = dict(existing.metadata)
            merged_metadata.update(node.metadata)
            node.metadata = merged_metadata
            if node.embedding is None:
                node.embedding = existing.embedding
            node.created_iteration = min(existing.created_iteration, node.created_iteration)
        self.nodes[node.node_id] = node
        self.adjacency.setdefault(node.node_id, set())

    def add_edge(self, edge: GraphEdge) -> None:
        """Insert an undirected adjacency relation."""

        if edge.source_id == edge.target_id:
            return
        if edge.source_id not in self.nodes or edge.target_id not in self.nodes:
            return
        left, right = sorted([edge.source_id, edge.target_id])
        key = (left, right, edge.edge_type.value)
        if key in self.edge_index:
            return
        self.edge_index.add(key)
        self.edges.append(edge)
        self.adjacency.setdefault(edge.source_id, set()).add(edge.target_id)
        self.adjacency.setdefault(edge.target_id, set()).add(edge.source_id)

    def neighbors(self, node_id: str) -> set[str]:
        """Get neighboring node ids for a node."""

        return self.adjacency.get(node_id, set())

    def snapshot_counts(self) -> dict[str, int]:
        """Return lightweight graph diagnostics."""

        type_counts: dict[str, int] = {}
        for node in self.nodes.values():
            type_counts[node.node_type.value] = type_counts.get(node.node_type.value, 0) + 1
        return {"nodes": len(self.nodes), "edges": len(self.edges), **type_counts}

    def top_nodes(self, limit: int = 5) -> list[GraphNode]:
        """Return highest-relevance nodes for diagnostics."""

        ranked = sorted(self.nodes.values(), key=lambda node: node.relevance, reverse=True)
        return ranked[:limit]

    def snapshot(self) -> dict[str, Any]:
        """Return a JSON-serializable snapshot of the current graph state."""

        return {
            "run_id": self.run_id,
            "query_text": self.query_text,
            "iteration_id": self.iteration_id,
            "counts": self.snapshot_counts(),
            "nodes": [
                {
                    "node_id": node.node_id,
                    "node_type": node.node_type.value,
                    "label": str(node.metadata.get("title") or node.node_id),
                    "preview": " ".join(node.text.split())[:120],
                    "text": node.text,
                    "relevance": node.relevance,
                    "seed_relevance": node.seed_relevance,
                    "embedding": node.embedding,
                    "created_iteration": node.created_iteration,
                    "metadata": node.metadata,
                }
                for node in sorted(self.nodes.values(), key=lambda item: item.node_id)
            ],
            "edges": [
                {
                    "edge_id": f"{edge.edge_type.value}:{edge.source_id}:{edge.target_id}",
                    "source_id": edge.source_id,
                    "target_id": edge.target_id,
                    "edge_type": edge.edge_type.value,
                    "weight": edge.weight,
                    "created_iteration": edge.created_iteration,
                    "metadata": edge.metadata,
                }
                for edge in self.edges
            ],
        }
