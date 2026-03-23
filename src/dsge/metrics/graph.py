"""Graph structure metrics over replay artifacts."""

from __future__ import annotations

from collections import deque

from dsge.embeddings.base import cosine_similarity
from dsge.viz.replay import ReplayRun


class GraphStructureMetrics:
    """Compute graph-level diagnostics on the final replay snapshot."""

    def summarize(self, run: ReplayRun) -> dict[str, float]:
        snapshot = run.snapshots[-1]
        node_count = float(snapshot.counts.get("nodes", 0))
        edge_count = float(snapshot.counts.get("edges", 0))
        density = 0.0
        if node_count > 1:
            density = (2.0 * edge_count) / (node_count * (node_count - 1.0))

        embeddings = [node.embedding for node in snapshot.nodes if node.embedding]
        redundant_pairs = 0
        total_pairs = 0
        for index, left in enumerate(embeddings):
            for right in embeddings[index + 1 :]:
                total_pairs += 1
                if cosine_similarity(left, right) >= 0.9:
                    redundant_pairs += 1
        redundancy_ratio = (redundant_pairs / total_pairs) if total_pairs else 0.0

        purity_scores: list[float] = []
        node_lookup = {node.node_id: node for node in snapshot.nodes}
        for node in snapshot.nodes:
            if not node.is_synthesis:
                continue
            evidence_ids = list(node.provenance.get("evidence_ids", []))
            document_ids = [
                str(node_lookup[evidence_id].provenance.get("document_id", ""))
                for evidence_id in evidence_ids
                if evidence_id in node_lookup and node_lookup[evidence_id].provenance.get("document_id")
            ]
            if not document_ids:
                continue
            dominant = max(document_ids.count(document_id) for document_id in set(document_ids))
            purity_scores.append(dominant / len(document_ids))
        cluster_purity_proxy = sum(purity_scores) / len(purity_scores) if purity_scores else 0.0

        adjacency: dict[str, set[str]] = {node.node_id: set() for node in snapshot.nodes}
        for edge in snapshot.edges:
            adjacency.setdefault(edge.source_id, set()).add(edge.target_id)
            adjacency.setdefault(edge.target_id, set()).add(edge.source_id)
        diameter = self._diameter(adjacency)
        return {
            "redundancy_ratio": redundancy_ratio,
            "cluster_purity_proxy": cluster_purity_proxy,
            "graph_density": density,
            "graph_diameter": float(diameter),
        }

    def _diameter(self, adjacency: dict[str, set[str]]) -> int:
        if not adjacency:
            return 0
        best = 0
        for start in adjacency:
            distances = {start: 0}
            queue: deque[str] = deque([start])
            while queue:
                current = queue.popleft()
                for neighbor in adjacency.get(current, set()):
                    if neighbor in distances:
                        continue
                    distances[neighbor] = distances[current] + 1
                    queue.append(neighbor)
            if distances:
                best = max(best, max(distances.values()))
        return best
