"""Expansion budget management."""

from __future__ import annotations


class ExpansionBudgetManager:
    """Track and consume expansion budget per iteration."""

    def __init__(self, budget: int) -> None:
        self.remaining = max(0, budget)

    def consume(self, amount: int = 1) -> bool:
        if amount <= 0:
            return True
        if self.remaining < amount:
            return False
        self.remaining -= amount
        return True

    def remaining_budget(self) -> int:
        return self.remaining
