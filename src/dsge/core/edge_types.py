"""Edge taxonomy used by DSGE.

Paper mapping: Methods -> Edge types.
TODO: define semantic similarity, hierarchy, temporal, and provenance edges.
"""

from enum import Enum


class EdgeType(str, Enum):
    """Placeholder edge type enum."""

    SEMANTIC = "semantic"
    HIERARCHICAL = "hierarchical"
    PROVENANCE = "provenance"
