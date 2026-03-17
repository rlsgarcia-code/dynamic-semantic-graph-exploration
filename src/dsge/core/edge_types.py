"""Edge taxonomy used by DSGE graph operations.

Paper SSOT mapping:
- Methods: semantic, hierarchical, and provenance connectivity.
TODO(paper-stage): formalize temporal and diffusion-specific edge variants.
"""

from enum import Enum


class EdgeType(str, Enum):
    """Supported edge categories for the functional prototype."""

    SEMANTIC = "semantic"
    HIERARCHICAL = "hierarchical"
    PROVENANCE = "provenance"
    DIFFUSION = "diffusion"
