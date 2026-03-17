"""Dynamic graph state containers for iterative exploration.

Paper mapping: Methods -> Dynamic graph representation.
TODO: define mutable state for nodes, edges, and iteration snapshots.
"""

from dataclasses import dataclass


@dataclass
class GraphState:
    """Placeholder in-memory graph state.

    TODO: include node registry, edge registry, and metadata caches.
    """

    iteration_id: int = 0
