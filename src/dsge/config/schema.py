"""Typed configuration for the DSGE Phase 1 prototype."""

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
    """Configuration for lexical, dense, and hybrid retrieval."""

    top_k: int = 6
    expansion_top_k: int = 4
    dense_weight: float = 0.7
    lexical_weight: float = 0.3
    min_score: float = 0.0


@dataclass(slots=True)
class GraphConfig:
    """Configuration for graph construction and pruning."""

    semantic_similarity_threshold: float = 0.12
    query_similarity_threshold: float = 0.05
    max_semantic_neighbors_per_node: int = 4
    max_structural_edges_per_node: int = 2


@dataclass(slots=True)
class DiffusionConfig:
    """Configuration for relevance propagation."""

    alpha: float = 0.8
    max_steps: int = 25
    tolerance: float = 1e-4
    min_seed_relevance: float = 0.05


@dataclass(slots=True)
class FrontierConfig:
    """Configuration for frontier detection and scoring."""

    min_relevance: float = 0.12
    max_degree: int = 5
    novelty_weight: float = 0.45
    frontier_top_k: int = 3


@dataclass(slots=True)
class ExpansionConfig:
    """Configuration for frontier expansion and budgets."""

    max_new_chunks_per_iteration: int = 5
    lexical_overlap_weight: float = 0.5
    dense_similarity_weight: float = 0.5
    expansion_hop_limit: int = 1


@dataclass(slots=True)
class SynthesisConfig:
    """Configuration for synthesis-node creation."""

    min_cluster_size: int = 2
    max_clusters_per_iteration: int = 2
    max_summary_chars: int = 240


@dataclass(slots=True)
class CoarseningConfig:
    """Configuration for merge and graph compression."""

    min_relevance: float = 0.02
    merge_similarity_threshold: float = 0.92
    max_total_nodes: int = 120
    min_preserved_chunk_nodes: int = 4
    preserve_query_node: bool = True


@dataclass(slots=True)
class ControllerConfig:
    """Top-level iterative loop controls."""

    max_iterations: int = 4
    random_seed: int = 7
    stop_if_no_new_nodes: bool = True
    min_meaningful_iterations: int = 2


@dataclass(slots=True)
class DataConfig:
    """Configuration for document ingestion and chunking."""

    chunk_size_words: int = 90
    chunk_overlap_words: int = 20
    paragraph_first: bool = True
    min_chunk_words: int = 12


@dataclass(slots=True)
class RunConfig:
    """Configuration for run artifact persistence."""

    output_dir: str = "experiments/runs"
    persist_artifacts: bool = True
    persist_snapshots: bool = True


@dataclass(slots=True)
class VariantConfig:
    """Config-driven stage toggles for baselines and ablations."""

    name: str = "full_dsge"
    enable_diffusion: bool = True
    enable_frontier_prioritization: bool = True
    enable_synthesis: bool = True
    enable_coarsening: bool = True
    enable_answer_generation: bool = True


@dataclass(slots=True)
class DSGEConfig:
    """Root configuration for the Phase 1 DSGE prototype."""

    experiment_name: str = "dsge-prototype"
    openai: OpenAISettings = field(default_factory=OpenAISettings)
    ollama: OllamaSettings = field(default_factory=OllamaSettings)
    llm: LLMConfig = field(default_factory=LLMConfig)
    embeddings: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    data: DataConfig = field(default_factory=DataConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    graph: GraphConfig = field(default_factory=GraphConfig)
    diffusion: DiffusionConfig = field(default_factory=DiffusionConfig)
    frontier: FrontierConfig = field(default_factory=FrontierConfig)
    expansion: ExpansionConfig = field(default_factory=ExpansionConfig)
    synthesis: SynthesisConfig = field(default_factory=SynthesisConfig)
    coarsening: CoarseningConfig = field(default_factory=CoarseningConfig)
    controller: ControllerConfig = field(default_factory=ControllerConfig)
    run: RunConfig = field(default_factory=RunConfig)
    variant: VariantConfig = field(default_factory=VariantConfig)
