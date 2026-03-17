"""Random seed controls for reproducibility."""

from __future__ import annotations

import random


def set_global_seed(seed: int) -> None:
    """Set deterministic seed for Python RNG."""

    random.seed(seed)
