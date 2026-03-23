from __future__ import annotations

from dsge.config.defaults import default_config
from dsge.core.edge_types import EdgeType
from dsge.core.graph_state import GraphEdge, GraphNode, GraphState
from dsge.core.node_types import NodeType
from dsge.frontier.detection import FrontierDetector
from dsge.frontier.scoring import FrontierScorer
from dsge.frontier.selection import FrontierSelector
from dsge.llm.base import NullLLMClient
from dsge.synthesis.summarizer import SynthesisSummarizer


def test_frontier_detection_returns_relevant_sparse_nodes() -> None:
    config = default_config()
    state = GraphState()
    state.add_node(GraphNode(node_id="q", node_type=NodeType.QUERY, text="query", relevance=1.0, seed_relevance=1.0))
    state.add_node(GraphNode(node_id="a", node_type=NodeType.RAW_CHUNK, text="alpha", relevance=0.8, seed_relevance=0.8))
    state.add_node(GraphNode(node_id="b", node_type=NodeType.RAW_CHUNK, text="beta", relevance=0.2, seed_relevance=0.2))
    state.add_edge(GraphEdge(source_id="q", target_id="a", edge_type=EdgeType.PROVENANCE, weight=1.0))

    frontier = FrontierDetector(config.frontier).detect(state)
    scores = FrontierScorer(config.frontier).score(state, frontier)
    selected = FrontierSelector().select(scores, top_k=1)

    assert "a" in frontier
    assert selected == ["a"]


def test_synthesis_summarizer_degrades_extratively() -> None:
    summarizer = SynthesisSummarizer(NullLLMClient(reason="no backend"))
    summary = summarizer.summarize(
        [
            "DSGE builds a semantic map over document evidence.",
            "Frontiers drive expansion toward under-explored but relevant regions.",
        ],
        max_chars=160,
    )
    assert "DSGE" in summary
    assert "Frontiers" in summary
