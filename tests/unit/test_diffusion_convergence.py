from __future__ import annotations

from dsge.config.schema import DiffusionConfig
from dsge.core.edge_types import EdgeType
from dsge.core.graph_state import GraphEdge, GraphNode, GraphState
from dsge.core.node_types import NodeType
from dsge.diffusion.relevance import RelevanceDiffuser


def test_diffusion_converges_on_small_graph() -> None:
    state = GraphState()
    state.add_node(GraphNode(node_id="a", node_type=NodeType.CHUNK, text="a", relevance=1.0))
    state.add_node(GraphNode(node_id="b", node_type=NodeType.CHUNK, text="b", relevance=0.0))
    state.add_edge(GraphEdge(source_id="a", target_id="b", edge_type=EdgeType.SEMANTIC, weight=1.0))

    diffuser = RelevanceDiffuser(DiffusionConfig(alpha=0.5, max_steps=30, tolerance=1e-5))
    state.nodes["a"].seed_relevance = 1.0
    _, max_delta = diffuser.diffuse(state)
    assert max_delta <= 1e-5
    assert state.nodes["a"].relevance > state.nodes["b"].relevance
    assert state.nodes["b"].relevance > 0.0
