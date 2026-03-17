"""Iteration bookkeeping for DSGE execution loop.

Paper mapping: Methods -> End-to-end DSGE loop.
TODO: track per-iteration diagnostics, budgets, and stopping signals.
"""

from dataclasses import dataclass


@dataclass
class IterationRecord:
    """Placeholder iteration record."""

    step_index: int = 0
