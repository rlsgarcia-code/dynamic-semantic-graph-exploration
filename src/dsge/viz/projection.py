"""Stable 2D projection utilities for semantic cartography views."""

from __future__ import annotations

import hashlib
from math import sqrt

from dsge.viz.replay import ReplayNode, ReplaySnapshot


def _hash_unit(seed: str) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    value = int.from_bytes(digest[:8], "big") / float(2**64)
    return (2.0 * value) - 1.0


def _hash_vector(seed: str, dimension: int = 16) -> list[float]:
    return [_hash_unit(f"{seed}:{index}") for index in range(dimension)]


class StableProjector:
    """Project nodes into a stable 2D semantic plane."""

    def _vector_for_node(self, node: ReplayNode) -> list[float]:
        if node.embedding:
            return [float(value) for value in node.embedding]
        return _hash_vector(f"{node.node_id}:{node.preview}", dimension=16)

    def _axis(self, dimension: int, seed: str) -> list[float]:
        axis = _hash_vector(seed, dimension=dimension)
        norm = sqrt(sum(value * value for value in axis)) or 1.0
        return [value / norm for value in axis]

    def project_snapshot(self, snapshot: ReplaySnapshot) -> dict[str, tuple[float, float]]:
        """Return normalized [0, 1] positions keyed by node id."""

        if not snapshot.nodes:
            return {}
        vectors = {node.node_id: self._vector_for_node(node) for node in snapshot.nodes}
        dimension = max(len(vector) for vector in vectors.values())
        axis_x = self._axis(dimension, "dsge.semantic.axis.x")
        axis_y = self._axis(dimension, "dsge.semantic.axis.y")

        raw: dict[str, tuple[float, float]] = {}
        for node in snapshot.nodes:
            vector = vectors[node.node_id]
            padded = vector + [0.0] * (dimension - len(vector))
            x = sum(value * weight for value, weight in zip(padded, axis_x))
            y = sum(value * weight for value, weight in zip(padded, axis_y))
            raw[node.node_id] = (x, y)

        xs = [coord[0] for coord in raw.values()]
        ys = [coord[1] for coord in raw.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        positions: dict[str, tuple[float, float]] = {}
        for node in snapshot.nodes:
            x, y = raw[node.node_id]
            norm_x = 0.5 if max_x == min_x else (x - min_x) / (max_x - min_x)
            norm_y = 0.5 if max_y == min_y else (y - min_y) / (max_y - min_y)
            positions[node.node_id] = (0.08 + (0.84 * norm_x), 0.08 + (0.84 * norm_y))
        return positions
