"""Timing utilities for experiment instrumentation."""

from __future__ import annotations

import time
from dataclasses import dataclass


@dataclass(slots=True)
class Timer:
    """Simple context-friendly timer."""

    start: float = 0.0
    end: float = 0.0

    def __enter__(self) -> "Timer":
        self.start = time.perf_counter()
        self.end = 0.0
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        del exc_type, exc, tb
        self.end = time.perf_counter()

    @property
    def elapsed(self) -> float:
        if self.end > 0.0:
            return self.end - self.start
        return time.perf_counter() - self.start
