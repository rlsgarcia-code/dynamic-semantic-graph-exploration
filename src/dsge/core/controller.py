"""High-level controller orchestrating DSGE phases."""

from __future__ import annotations

from uuid import uuid4

from dsge.coarsening.compression import GraphCompressor
from dsge.coarsening.merge import GraphMerger
from dsge.coarsening.policies import CoarseningPolicy
from dsge.config.defaults import config_to_dict, default_config
from dsge.config.schema import DSGEConfig
from dsge.core.graph_state import GraphState
from dsge.core.iteration import DSGERunResult, IterationRecord
from dsge.core.node_types import NodeType
from dsge.data.chunking import ChunkingStrategy
from dsge.data.models import DocumentRecord
from dsge.diffusion.relevance import RelevanceDiffuser
from dsge.embeddings.base import resolve_embedding_provider
from dsge.expansion.budgeting import ExpansionBudgetManager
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
from dsge.utils.io import ArtifactIO
from dsge.utils.seeds import set_global_seed
from dsge.utils.timing import Timer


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
        self.chunker = ChunkingStrategy(self.config.data)
        self.artifacts = ArtifactIO()

    @staticmethod
    def _iteration_events(record: IterationRecord) -> list[dict[str, object]]:
        """Return replay-friendly events derived from iteration diagnostics."""

        return [
            {
                "stage": "retrieval",
                "type": "retrieved_chunks",
                "count": record.retrieved,
                "node_ids": list(record.added_chunk_ids),
            },
            {
                "stage": "frontier_detection",
                "type": "frontier_selection",
                "count": record.frontiers,
                "node_ids": list(record.frontier_ids),
            },
            {
                "stage": "synthesis",
                "type": "synthesis_nodes",
                "count": record.synthesized,
                "node_ids": list(record.synthesized_ids),
            },
            {
                "stage": "coarsening",
                "type": "merged_or_removed_nodes",
                "count": record.merged,
                "node_ids": list(record.merged_ids),
            },
        ]

    def _build_snapshot(
        self,
        *,
        run_id: str,
        query: str,
        state: GraphState,
        record: IterationRecord,
    ) -> dict[str, object]:
        """Build a visualization-ready iteration snapshot."""

        graph_snapshot = state.snapshot()
        frontier_ids = set(record.frontier_ids)
        added_ids = set(record.added_chunk_ids)
        synthesized_ids = set(record.synthesized_ids)
        merged_ids = set(record.merged_ids)
        nodes = []
        for node in graph_snapshot["nodes"]:
            metadata = dict(node.get("metadata", {}))
            metadata.setdefault("document_id", metadata.get("document_id"))
            nodes.append(
                {
                    **node,
                    "is_frontier": node["node_id"] in frontier_ids,
                    "is_new": node["node_id"] in added_ids,
                    "is_synthesis": node["node_id"] in synthesized_ids or node["node_type"] == "synthesis",
                    "is_query": node["node_type"] == "query",
                    "was_merged": node["node_id"] in merged_ids,
                    "cluster_id": metadata.get("cluster_id"),
                    "provenance": metadata,
                }
            )
        edges = []
        for edge in graph_snapshot["edges"]:
            edges.append(
                {
                    **edge,
                    "is_new": int(edge.get("created_iteration", -1)) == record.step_index,
                }
            )
        return {
            "schema_version": "dsge.snapshot.v2",
            "run_id": run_id,
            "query": query,
            "iteration_id": record.step_index,
            "stage": "iteration_complete",
            "metrics": record.to_dict(),
            "events": self._iteration_events(record),
            "graph": {
                **graph_snapshot,
                "nodes": nodes,
                "edges": edges,
            },
        }

    def run(self, query: str, documents: list[DocumentRecord], output_dir: str | None = None) -> DSGERunResult:
        """Run the iterative DSGE pipeline and return snapshots plus final state."""

        with Timer() as timer:
            set_global_seed(self.config.controller.random_seed)
            chunks = self.chunker.chunk_documents(documents)
            run_id = f"run-{uuid4().hex[:12]}"
            state = GraphState(run_id=run_id, query_text=query)
            records: list[IterationRecord] = []
            snapshots: list[dict[str, object]] = []
            dense = DenseRetriever(self.embedding_provider)
            hybrid = HybridRetriever(dense, LexicalRetriever(), self.config.retrieval)
            builder = GraphBuilder(self.config.graph, SimilarityComputer(self.embedding_provider))
            diffuser = RelevanceDiffuser(self.config.diffusion)
            detector = FrontierDetector(self.config.frontier)
            scorer = FrontierScorer(self.config.frontier)
            selector = FrontierSelector()
            expander = ChunkExpander(self.config.expansion)
            clusterer = SynthesisClusterer(self.config.synthesis)
            summarizer = SynthesisSummarizer(self.llm_client)
            synth_nodes = SynthesisNodeBuilder()
            policy = CoarseningPolicy(self.config.coarsening)
            merger = GraphMerger(self.config.coarsening, builder.similarity)
            compressor = GraphCompressor(self.config.coarsening)
            all_chunks = list(chunks)
            seen_chunk_ids: set[str] = set()
            frontier_ids: list[str] = []
            output_root = output_dir or self.config.run.output_dir

            if not all_chunks:
                answer = AnswerGenerator(self.llm_client).generate(query, state, top_k=self.config.retrieval.top_k)
                return DSGERunResult(
                    run_id=run_id,
                    query=query,
                    state=state,
                    answer=answer,
                    records=records,
                    snapshots=snapshots,
                    elapsed_seconds=timer.elapsed,
                    metadata={"variant_name": self.config.variant.name},
                    output_dir=None,
                )

            for step in range(self.config.controller.max_iterations):
                state.iteration_id = step
                notes: list[str] = []
                if step == 0:
                    candidate_hits = hybrid.retrieve(query, all_chunks, top_k=self.config.retrieval.top_k)
                else:
                    remaining = [chunk for chunk in all_chunks if chunk.chunk_id not in seen_chunk_ids]
                    budget = ExpansionBudgetManager(self.config.expansion.max_new_chunks_per_iteration)
                    frontier_texts = [state.nodes[node_id].text for node_id in frontier_ids if node_id in state.nodes]
                    scored_chunks = expander.expand(
                        query=query,
                        frontier_texts=frontier_texts,
                        candidates=remaining,
                        already_present_ids=seen_chunk_ids,
                        budget=budget.remaining_budget(),
                    )
                    expanded_chunks = [chunk for _, chunk in scored_chunks if budget.consume()]
                    if not expanded_chunks and remaining:
                        expanded_chunks = remaining[: min(len(remaining), self.config.expansion.max_new_chunks_per_iteration)]
                        notes.append("fallback_expansion_used")
                    candidate_hits = hybrid.retrieve(
                        " ".join([query] + frontier_texts),
                        expanded_chunks,
                        top_k=min(self.config.retrieval.expansion_top_k, len(expanded_chunks)),
                    ) if expanded_chunks else []
                if not candidate_hits and step == 0:
                    candidate_hits = hybrid.retrieve(query, all_chunks, top_k=min(1, len(all_chunks)))
                added_chunk_ids = builder.from_hits(state, candidate_hits, query=query, iteration=step)
                seen_chunk_ids.update(added_chunk_ids)
                GraphPruner().prune_edges(state, self.config.graph.max_semantic_neighbors_per_node + self.config.graph.max_structural_edges_per_node)

                convergence_delta = 0.0
                if self.config.variant.enable_diffusion:
                    state, convergence_delta = diffuser.diffuse(state)
                else:
                    notes.append("diffusion_disabled")

                frontier = detector.detect(state)
                scores = scorer.score(state, frontier)
                if self.config.variant.enable_frontier_prioritization:
                    selected = selector.select(scores, self.config.frontier.frontier_top_k)
                else:
                    selected = frontier[: self.config.frontier.frontier_top_k]
                    notes.append("frontier_prioritization_disabled")
                frontier_ids = selected

                synthesized_ids: list[str] = []
                if self.config.variant.enable_synthesis:
                    for cluster_index, cluster in enumerate(clusterer.cluster(state, selected)):
                        evidence = [state.nodes[node_id].text for node_id in cluster if node_id in state.nodes]
                        summary = summarizer.summarize(evidence, max_chars=self.config.synthesis.max_summary_chars)
                        if not summary:
                            continue
                        synth_id = f"synth::{step}::{cluster_index}"
                        synth_nodes.add_synthesis_node(state, synth_id, summary, cluster)
                        synthesized_ids.append(synth_id)
                else:
                    notes.append("synthesis_disabled")

                for frontier_id in selected:
                    if frontier_id in state.nodes:
                        state.nodes[frontier_id].metadata["expanded"] = True
                        state.nodes[frontier_id].metadata["expanded_iteration"] = step

                merged_ids: list[str] = []
                removed_ids: list[str] = []
                if self.config.variant.enable_coarsening:
                    removable = {
                        node.node_id
                        for node in state.nodes.values()
                        if policy.should_remove(node) and not state.neighbors(node.node_id)
                    }
                    chunk_node_ids = [
                        node.node_id for node in state.nodes.values() if node.node_type == NodeType.RAW_CHUNK
                    ]
                    removable_chunk_ids = [
                        node_id
                        for node_id in removable
                        if node_id in state.nodes and state.nodes[node_id].node_type == NodeType.RAW_CHUNK
                    ]
                    max_removable_chunks = max(
                        0,
                        len(chunk_node_ids) - self.config.coarsening.min_preserved_chunk_nodes,
                    )
                    if len(removable_chunk_ids) > max_removable_chunks:
                        allowed_chunk_removals = set(
                            sorted(removable_chunk_ids, key=lambda node_id: state.nodes[node_id].relevance)[:max_removable_chunks]
                        )
                        removable = {
                            node_id
                            for node_id in removable
                            if state.nodes[node_id].node_type != NodeType.RAW_CHUNK or node_id in allowed_chunk_removals
                        }
                    for node_id in removable:
                        state.nodes.pop(node_id, None)
                        state.adjacency.pop(node_id, None)
                    merged_ids = merger.merge_similar_chunks(state)
                    removed_ids = compressor.compress(state)
                else:
                    notes.append("coarsening_disabled")

                counts = state.snapshot_counts()
                record = IterationRecord(
                    step_index=step,
                    retrieved=len(candidate_hits),
                    frontiers=len(selected),
                    synthesized=len(synthesized_ids),
                    expanded=len(added_chunk_ids),
                    merged=len(merged_ids) + len(removed_ids),
                    graph_nodes=counts["nodes"],
                    graph_edges=counts["edges"],
                    convergence_delta=convergence_delta,
                    frontier_ids=list(selected),
                    added_chunk_ids=list(added_chunk_ids),
                    synthesized_ids=synthesized_ids,
                    merged_ids=merged_ids + removed_ids,
                    notes=notes,
                )
                records.append(record)
                snapshot = self._build_snapshot(run_id=run_id, query=query, state=state, record=record)
                snapshot["effective_config"] = config_to_dict(self.config)
                snapshot["iteration"] = record.to_dict()
                snapshots.append(snapshot)
                state.history.append(snapshot)
                if (
                    step + 1 >= self.config.controller.min_meaningful_iterations
                    and self.config.controller.stop_if_no_new_nodes
                    and not added_chunk_ids
                ):
                    break

            answer = (
                AnswerGenerator(self.llm_client).generate(query, state, top_k=self.config.retrieval.top_k)
                if self.config.variant.enable_answer_generation
                else ""
            )
            if not self.config.variant.enable_answer_generation:
                records[-1].notes.append("answer_generation_disabled")

            run_result = DSGERunResult(
                run_id=run_id,
                query=query,
                state=state,
                answer=answer,
                records=records,
                snapshots=snapshots,
                elapsed_seconds=timer.elapsed,
                metadata={"variant_name": self.config.variant.name},
                output_dir=str(output_root) if self.config.run.persist_artifacts else None,
            )
            if self.config.run.persist_artifacts:
                run_dir = self.artifacts.make_run_dir(output_root, run_id)
                self.artifacts.write_json(run_dir / "config.json", config_to_dict(self.config))
                self.artifacts.write_json(run_dir / "records.json", [record.to_dict() for record in records])
                if self.config.run.persist_snapshots:
                    for snapshot in snapshots:
                        iteration = int(snapshot["iteration"]["step_index"])
                        self.artifacts.write_json(run_dir / f"snapshot-{iteration:02d}.json", snapshot)
                run_result.output_dir = str(run_dir)
                self.artifacts.write_json(run_dir / "result.json", run_result.to_dict())
            return run_result
