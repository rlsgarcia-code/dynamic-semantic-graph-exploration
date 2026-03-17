"""Configuration schemas for DSGE experiments.

Defines structured configuration objects for retrieval, graph, diffusion,
frontier selection, expansion budgets, synthesis, and coarsening.

TODO: align fields with Methods and Experimental Methodology sections.
"""

from dataclasses import dataclass


@dataclass
class DSGEConfig:
    """Placeholder root configuration object.

    TODO: implement complete nested schema from paper-defined parameters.
    """

    experiment_name: str = "default_experiment"
