"""Edge taxonomy used by DSGE graph operations."""

from enum import Enum


class EdgeType(str, Enum):
    """Supported edge categories for the functional prototype."""

    SEMANTIC = "semantic"
    STRUCTURAL = "structural"
    DERIVATION = "derivation"
    HIERARCHICAL = "derivation"
    PROVENANCE = "provenance"
    DIFFUSION = "diffusion"
