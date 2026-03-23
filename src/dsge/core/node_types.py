"""Node taxonomy for DSGE graph representation."""

from enum import Enum


class NodeType(str, Enum):
    """Supported node categories for prototype execution."""

    RAW_CHUNK = "raw_chunk"
    CHUNK = "raw_chunk"
    SYNTHESIS = "synthesis"
    QUERY = "query"
    CONTROL = "control"
