"""High-level controller orchestrating DSGE phases."""

from __future__ import annotations

from dsge.coarsening.compression import GraphCompressor
from dsge.coarsening.merge import GraphMerger
from dsge.coarsening.policies import CoarseningPolicy
from dsge.config.defaults import default_config
from dsge.config.schema import DSGEConfig
from dsge.core.graph_state import GraphState
from dsge.core.iteration import IterationRecord
from dsge.data.models import ChunkRecord, DocumentRecord
from dsge.diffusion.relevance import RelevanceDiffuser
from dsge.embeddings.base import resolve_embedding_provider
from dsge.expansion.chunk_expansion import ChunkExpander
from dsge.frontier.detection import FrontierDetector
from dsge.frontier.scoring import FrontierScorer
from dsge.frontier.selection import FrontierSelector
from dsge.graph.builder import GraphBuilder
from dsge.graph.pruning import GraphPruner
from dsge.graph.similarity import SimilarityComputer
from dsge.llm.answer_generation import AnswerGenerator
from dsge.llm.base import resolve_llm_client
from dsge.retrieval.dense import DenseRetriever
from dsge.retrieval.hybrid import HybridRetriever
from dsge.retrieval.lexical import LexicalRetriever
from dsge.synthesis.clustering import SynthesisClusterer
from dsge.synthesis.summarizer import SynthesisSummarizer
from dsge.synthesis.synthesis_nodes import SynthesisNodeBuilder


class DSGEController:
    """Orchestrate the minimal end-to-end DSGE prototype."""

    def __init__(self, config: DSGEConfig | None = None) -> None:
        self.config = config or default_config()
        self.embedding_provider = resolve_embedding_provider(
            self.config.embeddings,
            self.config.openai,
            self.config.ollama,
        )
        self.llm_client = resolve_llm_client(self.config.llm, self.config.openai, self.config.ollama)

    @staticmethod
    def _to_chunks(documents: list[DocumentRecord]) -> list[ChunkRecord]:
        chunks: list[ChunkRecord] = []
        for document in documents:
            text = " ".join(document.text.split())
            if not text:
                continue
            chunks.append(
                ChunkRecord(
                    chunk_id=f"{document.document_id}::0",
                    document_id=document.document_id,
                    text=text,
                    position=0,
                    metadata=dict(document.metadata),
                )
            )
        return chunks

    def run(self, query: str, documents: list[DocumentRecord]) -> tuple[GraphState, str, list[IterationRecord]]:
        """Run iterative DSGE pipeline and generate an answer."""

        chunks = self._to_chunks(documents)
        state = GraphState()
        records: list[IterationRecord] = []
        dense = DenseRetriever(self.embedding_provider)
        hybrid = HybridRetriever(dense, LexicalRetriever(), self.config.retrieval)
        builder = GraphBuilder(self.config.graph, SimilarityComputer(self.embedding_provider))
        diffuser = RelevanceDiffuser(self.config.diffusion)
        detector = FrontierDetector()
        scorer = FrontierScorer()
        selector = FrontierSelector()
        expander = ChunkExpander()
        clusterer = SynthesisClusterer()
        summarizer = SynthesisSummarizer(self.llm_client)
        synth_nodes = SynthesisNodeBuilder()
        policy = CoarseningPolicy()
        merger = GraphMerger()
        compressor = GraphCompressor()

        for step in range(self.config.controller.max_iterations):
            state.iteration_id = step
            hits = hybrid.retrieve(query, chunks, top_k=self.config.retrieval.top_k)
            builder.from_hits(state, hits)
            GraphPruner().prune_edges(state, self.config.graph.max_neighbors_per_node)
            diffuser.diffuse(state)
            frontier = detector.detect(state)
            scores = scorer.score(state, frontier)
            selected = selector.select(scores, self.config.expansion.frontier_top_k)
            selected_texts = [state.nodes[node_id].text for node_id in selected if node_id in state.nodes]
            expanded = expander.expand(
                frontier_texts=selected_texts,
                candidates=chunks,
                already_present_ids=set(state.nodes),
                budget=self.config.expansion.max_new_chunks_per_iteration,
            )
            if expanded:
                builder.from_hits(state, [hit for hit in hybrid.retrieve(query, expanded, top_k=len(expanded))])
            synthesized = 0
            for cluster_index, cluster in enumerate(clusterer.cluster(state, selected)):
                if len(cluster) < self.config.synthesis.min_cluster_size:
                    continue
                evidence = [state.nodes[node_id].text for node_id in cluster if node_id in state.nodes]
                summary = summarizer.summarize(evidence, max_chars=self.config.synthesis.max_summary_chars)
                if not summary:
                    continue
                synth_id = f"synth::{step}::{cluster_index}"
                synth_nodes.add_synthesis_node(state, synth_id, summary, cluster)
                synthesized += 1

            removable = {node.node_id for node in state.nodes.values() if policy.should_remove(node)}
            merger.merge_isolated(state, removable)
            compressor.compress(state, self.config.synthesis.max_total_nodes)

            counts = state.snapshot_counts()
            records.append(
                IterationRecord(
                    step_index=step,
                    retrieved=len(hits),
                    frontiers=len(selected),
                    synthesized=synthesized,
                    graph_nodes=counts["nodes"],
                    graph_edges=counts["edges"],
                )
            )

        answer = AnswerGenerator(self.llm_client).generate(query, state, top_k=self.config.retrieval.top_k)
        return state, answer, records
