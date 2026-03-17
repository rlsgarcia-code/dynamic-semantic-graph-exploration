"""Node taxonomy used by DSGE.

Paper mapping: Methods -> Node types.
TODO: encode chunk, synthesis, and auxiliary node categories.
"""

from enum import Enum


class NodeType(str, Enum):
    """Placeholder node type enum."""

    CHUNK = "chunk"
    SYNTHESIS = "synthesis"
    QUERY = "query"
