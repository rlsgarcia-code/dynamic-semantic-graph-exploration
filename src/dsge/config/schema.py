"""Typed configuration for the DSGE prototype.

Paper SSOT mapping:
- Methods: retrieval, diffusion, frontier, expansion, synthesis, coarsening.
- Experimental methodology: reproducibility and iteration controls.
TODO(paper-stage): expand fields as manuscript hyperparameters solidify.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Backend(str, Enum):
    """Backend policy used by LLM and embedding providers."""

    AUTO = "auto"
    OPENAI = "openai"
    OLLAMA = "ollama"


@dataclass(slots=True)
class OpenAISettings:
    """OpenAI settings used only by provider modules."""

    api_key_env_var: str = "OPENAI_API_KEY"
    base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"


@dataclass(slots=True)
class OllamaSettings:
    """Ollama settings used only by provider modules."""

    base_url_env_var: str = "OLLAMA_BASE_URL"
    base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.1:8b"
    embedding_model: str = "nomic-embed-text"


@dataclass(slots=True)
class LLMConfig:
    """Configuration for paper stage: answer/synthesis generation."""

    backend: Backend = Backend.AUTO
    model: str | None = None
    temperature: float = 0.0
    max_tokens: int = 256
    allow_auto_degrade: bool = True


@dataclass(slots=True)
class EmbeddingConfig:
    """Configuration for paper stage: dense retrieval and similarity."""

    backend: Backend = Backend.AUTO
    model: str | None = None
    local_dimension: int = 64


@dataclass(slots=True)
class RetrievalConfig:
    """Configuration for paper stage: hybrid seed retrieval."""

    top_k: int = 5
    dense_weight: float = 0.7
    lexical_weight: float = 0.3


@dataclass(slots=True)
class GraphConfig:
    """Configuration for paper stage: graph construction/pruning."""

    similarity_threshold: float = 0.15
    max_neighbors_per_node: int = 4


@dataclass(slots=True)
class DiffusionConfig:
    """Configuration for paper stage: relevance propagation."""

    alpha: float = 0.8
    max_steps: int = 15
    tolerance: float = 1e-4


@dataclass(slots=True)
class ExpansionConfig:
    """Configuration for paper stage: frontier expansion and budgets."""

    frontier_top_k: int = 3
    max_new_chunks_per_iteration: int = 5


@dataclass(slots=True)
class SynthesisConfig:
    """Configuration for paper stage: synthesis/coarsening controls."""

    min_cluster_size: int = 2
    max_summary_chars: int = 240
    max_total_nodes: int = 100


@dataclass(slots=True)
class ControllerConfig:
    """Top-level iterative loop controls."""

    max_iterations: int = 3
    random_seed: int = 7


@dataclass(slots=True)
class DSGEConfig:
    """Root configuration for the functional DSGE prototype."""

    experiment_name: str = "dsge-prototype"
    openai: OpenAISettings = field(default_factory=OpenAISettings)
    ollama: OllamaSettings = field(default_factory=OllamaSettings)
    llm: LLMConfig = field(default_factory=LLMConfig)
    embeddings: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    graph: GraphConfig = field(default_factory=GraphConfig)
    diffusion: DiffusionConfig = field(default_factory=DiffusionConfig)
    expansion: ExpansionConfig = field(default_factory=ExpansionConfig)
    synthesis: SynthesisConfig = field(default_factory=SynthesisConfig)
    controller: ControllerConfig = field(default_factory=ControllerConfig)
