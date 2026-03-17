"""Relevance initialization and diffusion loop."""

from __future__ import annotations

from dsge.config.schema import DiffusionConfig
from dsge.core.graph_state import GraphState
from dsge.diffusion.convergence import ConvergenceChecker
from dsge.diffusion.propagation import PropagationEngine


class RelevanceDiffuser:
    """Run diffusion until convergence or step limit."""

    def __init__(self, config: DiffusionConfig) -> None:
        self.config = config
        self.propagation = PropagationEngine(alpha=config.alpha)
        self.convergence = ConvergenceChecker(tolerance=config.tolerance)

    def diffuse(self, state: GraphState) -> GraphState:
        """Apply iterative propagation over current graph."""

        previous = {node.node_id: node.relevance for node in state.nodes.values()}
        for _ in range(self.config.max_steps):
            current = self.propagation.step(state)
            if self.convergence.has_converged(previous, current):
                break
            previous = current
        return state
