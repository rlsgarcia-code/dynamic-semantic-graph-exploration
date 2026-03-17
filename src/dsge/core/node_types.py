"""Node taxonomy for DSGE graph representation.

Paper SSOT mapping:
- Methods: chunk nodes, synthesis nodes, optional control/query anchors.
TODO(paper-stage): include task-specific auxiliary node categories.
"""

from enum import Enum


class NodeType(str, Enum):
    """Supported node categories for prototype execution."""

    CHUNK = "chunk"
    SYNTHESIS = "synthesis"
    QUERY = "query"
    CONTROL = "control"
