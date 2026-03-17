O repositório como um **package Python de pesquisa + framework experimental**, separando claramente:

1. **core do algoritmo**
2. **adapters de retrieval/embeddings/LLM**
3. **pipelines experimentais**
4. **métricas e avaliação**
5. **documentação científica e técnica**

Isso ajuda o projeto a funcionar ao mesmo tempo como:

* biblioteca reutilizável,
* ambiente de experimentação,
* referência de implementação do paper.

## Estrutura sugerida

```text
dynamic-semantic-graph-exploration/
├── README.md
├── LICENSE
├── pyproject.toml
├── .gitignore
├── .python-version
├── Makefile
├── mkdocs.yml
├── environment.yml
├── .env.example
│
├── src/
│   └── dsge/
│       ├── __init__.py
│       ├── config/
│       │   ├── __init__.py
│       │   ├── schema.py
│       │   └── defaults.py
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── graph_state.py
│       │   ├── node_types.py
│       │   ├── edge_types.py
│       │   ├── iteration.py
│       │   └── controller.py
│       │
│       ├── retrieval/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── dense.py
│       │   ├── lexical.py
│       │   └── hybrid.py
│       │
│       ├── graph/
│       │   ├── __init__.py
│       │   ├── builder.py
│       │   ├── similarity.py
│       │   ├── adjacency.py
│       │   └── pruning.py
│       │
│       ├── diffusion/
│       │   ├── __init__.py
│       │   ├── relevance.py
│       │   ├── propagation.py
│       │   └── convergence.py
│       │
│       ├── frontier/
│       │   ├── __init__.py
│       │   ├── detection.py
│       │   ├── scoring.py
│       │   └── selection.py
│       │
│       ├── expansion/
│       │   ├── __init__.py
│       │   ├── chunk_expansion.py
│       │   ├── neighborhood.py
│       │   └── budgeting.py
│       │
│       ├── synthesis/
│       │   ├── __init__.py
│       │   ├── clustering.py
│       │   ├── summarizer.py
│       │   └── synthesis_nodes.py
│       │
│       ├── coarsening/
│       │   ├── __init__.py
│       │   ├── merge.py
│       │   ├── compression.py
│       │   └── policies.py
│       │
│       ├── metrics/
│       │   ├── __init__.py
│       │   ├── retrieval.py
│       │   ├── graph.py
│       │   ├── exploration.py
│       │   ├── efficiency.py
│       │   ├── merge.py
│       │   └── stability.py
│       │
│       ├── evaluation/
│       │   ├── __init__.py
│       │   ├── hypotheses.py
│       │   ├── baselines.py
│       │   ├── ablations.py
│       │   ├── protocols.py
│       │   └── reporting.py
│       │
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── prompts.py
│       │   └── answer_generation.py
│       │
│       ├── embeddings/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── local.py
│       │   └── remote.py
│       │
│       ├── data/
│       │   ├── __init__.py
│       │   ├── models.py
│       │   ├── loaders.py
│       │   ├── chunking.py
│       │   └── datasets.py
│       │
│       ├── viz/
│       │   ├── __init__.py
│       │   ├── graph_plots.py
│       │   ├── diffusion_plots.py
│       │   ├── frontier_plots.py
│       │   └── diagnostics.py
│       │
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── logging.py
│       │   ├── seeds.py
│       │   ├── io.py
│       │   └── timing.py
│       │
│       └── cli/
│           ├── __init__.py
│           ├── main.py
│           ├── run_experiment.py
│           └── build_graph.py
│
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_graph_builder.py
│   │   ├── test_diffusion.py
│   │   ├── test_frontier_detection.py
│   │   ├── test_synthesis.py
│   │   └── test_merge.py
│   ├── integration/
│   │   ├── test_iteration_loop.py
│   │   ├── test_baseline_pipeline.py
│   │   └── test_full_pipeline.py
│   └── fixtures/
│       ├── toy_corpus.json
│       └── toy_queries.json
│
├── experiments/
│   ├── configs/
│   │   ├── baseline_1.yaml
│   │   ├── baseline_2.yaml
│   │   ├── baseline_3.yaml
│   │   ├── baseline_4.yaml
│   │   ├── baseline_5.yaml
│   │   └── ablations/
│   │       ├── no_diffusion.yaml
│   │       ├── no_synthesis.yaml
│   │       └── no_merge.yaml
│   ├── runs/
│   │   └── .gitkeep
│   ├── reports/
│   │   └── .gitkeep
│   └── notebooks/
│       ├── 01_dataset_inspection.ipynb
│       ├── 02_graph_diagnostics.ipynb
│       └── 03_metric_analysis.ipynb
│
├── docs/
│   ├── index.md
│   ├── getting-started.md
│   ├── architecture.md
│   ├── algorithm.md
│   ├── api.md
│   ├── experiments.md
│   ├── metrics.md
│   ├── reproducibility.md
│   ├── development.md
│   └── paper-alignment.md
│
├── paper/
│   ├── manuscript/
│   │   ├── paper.tex
│   │   ├── references.bib
│   │   └── figures/
│   ├── notes/
│   │   ├── theory.md
│   │   ├── related_work.md
│   │   └── appendix_math.md
│   └── assets/
│
├── scripts/
│   ├── setup_dev.sh
│   ├── run_baselines.sh
│   ├── run_ablation.sh
│   └── export_figures.sh
│
└── .github/
    └── workflows/
        ├── tests.yml
        ├── lint.yml
        └── docs.yml
```

## Princípio por trás dessa estrutura

A chave é manter a arquitetura do paper espelhada no código.

A decomposição ideal é:

* `retrieval/` → retrieval inicial
* `graph/` → construção do grafo semântico
* `diffusion/` → difusão de relevância
* `frontier/` → detecção e scoring de fronteiras
* `expansion/` → expansão do grafo
* `synthesis/` → geração de nós de síntese
* `coarsening/` → merge/coarsening
* `evaluation/` e `metrics/` → protocolo experimental

Assim, cada bloco do paper vira um módulo implementável e testável.

## Nome do package

Eu sugiro usar um nome curto no import e um nome descritivo no repositório:

* repositório: `dynamic-semantic-graph-exploration`
* package: `dsge`

Exemplo:

```python
from dsge.core.controller import DSGEController
```

## Estrutura mínima para começar

Se quiser começar mais enxuto e evoluir depois, faça assim:

```text
src/dsge/
├── core/
├── retrieval/
├── graph/
├── diffusion/
├── frontier/
├── expansion/
├── synthesis/
├── coarsening/
├── metrics/
├── evaluation/
├── data/
├── utils/
└── cli/
```

Isso já basta para a v1.

---

# Documentação inicial recomendada

Eu criaria **quatro documentos essenciais logo no primeiro commit**:

## 1. `README.md`

O README deve responder rapidamente:

* o que é o projeto
* qual problema resolve
* como instalar
* como rodar um experimento básico
* como a implementação se alinha ao paper

Estrutura recomendada:

````md
# Dynamic Semantic Graph Exploration (DSGE)

Dynamic Semantic Graph Exploration (DSGE) is a research-oriented Python package for iterative context exploration over dynamic semantic graphs.

The framework starts from an initial retrieval set and progressively builds a structured semantic map through:
- graph construction
- relevance diffusion
- frontier-based expansion
- synthesis node generation
- merge/coarsening
- iterative refinement

## Project Status

This repository is the reference implementation of the paper:
**Dynamic Semantic Graph Exploration**

Current status:
- [ ] core graph construction
- [ ] relevance diffusion
- [ ] frontier detection
- [ ] synthesis nodes
- [ ] merge/coarsening
- [ ] evaluation pipeline

## Installation

```bash
pip install -e .
````

## Quick Start

```bash
python -m dsge.cli.run_experiment --config experiments/configs/baseline_1.yaml
```

## Repository Structure

* `src/dsge`: main package
* `experiments`: experiment configs and outputs
* `tests`: unit and integration tests
* `docs`: technical documentation
* `paper`: scientific manuscript and notes

## Method Overview

The algorithm follows the loop:

1. initial retrieval
2. graph construction
3. relevance diffusion
4. frontier detection
5. graph expansion
6. synthesis node generation
7. merge/coarsening
8. repeat until budget or convergence

## Scientific Scope

This implementation follows the paper scope strictly:

* no model training
* no end-to-end learning
* no full GNN formulation
* no reinforcement learning

These directions are reserved for future work.

## Reproducibility

Planned reproducibility artifacts include:

* fixed seeds
* dataset configuration
* embedding configuration
* experiment configs
* hardware logging

## License

[Choose a license]

````

## 2. `docs/architecture.md`

Esse arquivo documenta a arquitetura conceitual e evita desvio futuro.

Estrutura:

```md
# Architecture

## Design Principles

The implementation mirrors the paper's algorithmic stages and preserves the draft as the conceptual source of truth.

## Core Loop

The system iterates through:
1. retrieval
2. graph update
3. diffusion
4. frontier scoring
5. expansion
6. synthesis
7. coarsening

## Graph Representation

At iteration `t`, the semantic graph is defined as:

`G(t) = (V(t), E(t))`

### Node Types
- `RawChunkNode`
- `SynthesisNode`

### Edge Types
- `semantic`
- `structural`
- `derivation`

## Module Mapping

- `dsge.retrieval` → initial and expansion retrieval
- `dsge.graph` → graph construction and maintenance
- `dsge.diffusion` → relevance propagation
- `dsge.frontier` → frontier detection and ranking
- `dsge.expansion` → context expansion
- `dsge.synthesis` → local semantic summarization
- `dsge.coarsening` → merge/compression
- `dsge.evaluation` → baselines and ablations

## Non-Goals

This repository does not implement:
- training pipelines
- reinforcement learning
- graph neural networks as core mechanism
- end-to-end learned policies
````

## 3. `docs/experiments.md`

Esse arquivo define o desenho experimental desde o início.

```md
# Experimental Methodology

## Research Hypotheses

### H1 — Context Quality Improvement
Graph-based iterative exploration improves context quality over top-k vector retrieval.

### H2 — Structural Organization of Context
Synthesis and merge/coarsening reduce redundancy and improve graph organization.

### H3 — Efficient Exploration of Semantic Space
Frontier-based expansion is more efficient than local or unguided expansion.

### H4 — Improved Token Efficiency
Structured context improves answer quality per token used.

### H5 — Controlled Graph Growth
Merge/coarsening stabilizes graph growth across iterations.

### H6 — Diffusion Stability
Relevance diffusion converges during iterative updates.

## Baselines

- Baseline 1: top-k retrieval
- Baseline 2: retrieval + local expansion
- Baseline 3: + diffusion
- Baseline 4: + synthesis
- Baseline 5: + merge/coarsening

## Ablation Plan

- without diffusion
- without synthesis nodes
- without merge/coarsening
- without frontier prioritization

## Reproducibility

Each experiment should record:
- dataset
- query set
- embedding model
- LLM configuration
- random seed
- graph parameters
- runtime environment
```

## 4. `docs/metrics.md`

Esse documento fixa as métricas de avaliação.

```md
# Evaluation Metrics

## Retrieval Quality

### Context Precision
`relevant_chunks / retrieved_chunks`

### Context Recall
`relevant_chunks_retrieved / total_relevant_chunks`

### Answer Quality
Can be assessed through:
- LLM-as-judge
- ROUGE/BLEU when applicable
- factual consistency checks

## Graph Structure

### Redundancy Ratio
Proportion of node pairs above a similarity threshold.

### Cluster Purity
Dominant-topic proportion inside each cluster.

### Graph Density
`2E / V(V-1)`

### Graph Diameter
Maximum shortest-path distance.

## Exploration

### Frontier Utilization
`nodes_expanded_from_frontier / total_expanded_nodes`

### Information Gain
`entropy_before - entropy_after`

### Coverage of Semantic Space
Approximate dispersion across cluster centroids.

## Efficiency

### Token Efficiency
`answer_quality / tokens_used`

### Node Growth Rate
`nodes_(t+1) - nodes_t`

### Runtime
Total execution time.

## Merge Efficiency

### Merge Compression Ratio
`nodes_before_merge / nodes_after_merge`

### Merge Accuracy
`correct_merges / total_merges`

## Stability

### Diffusion Convergence
`Δφ = max |φ(t+1) - φ(t)|`

### Graph Stability
Structural change between iterations.
```

---

# Arquivos de configuração iniciais

## `pyproject.toml`

Sugestão base:

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "dsge"
version = "0.1.0"
description = "Dynamic Semantic Graph Exploration research package"
readme = "README.md"
requires-python = ">=3.10"
authors = [
  { name = "Your Name" }
]
dependencies = [
  "numpy",
  "scipy",
  "networkx",
  "pydantic",
  "pyyaml",
  "typer",
  "rich",
  "scikit-learn",
  "pandas",
  "matplotlib"
]

[project.optional-dependencies]
dev = [
  "pytest",
  "pytest-cov",
  "ruff",
  "black",
  "mypy",
  "pre-commit"
]
docs = [
  "mkdocs",
  "mkdocs-material"
]
notebooks = [
  "jupyter",
  "ipykernel"
]

[project.scripts]
dsge = "dsge.cli.main:app"

[tool.setuptools.packages.find]
where = ["src"]

[tool.black]
line-length = 100

[tool.ruff]
line-length = 100

[tool.pytest.ini_options]
testpaths = ["tests"]
```

## `.gitignore`

```gitignore
__pycache__/
*.pyc
.venv/
.env
.pytest_cache/
.mypy_cache/
.ruff_cache/
dist/
build/
*.egg-info/
.ipynb_checkpoints/
experiments/runs/*
experiments/reports/*
!experiments/runs/.gitkeep
!experiments/reports/.gitkeep
```

## `Makefile`

```makefile
install:
	pip install -e ".[dev,docs,notebooks]"

test:
	pytest

lint:
	ruff check .
	black --check .

format:
	black .
	ruff check . --fix

docs:
	mkdocs serve
```

---

# Organização interna do código

## `core/`

Deve conter apenas a orquestração do loop principal, sem detalhes de backend.

Arquivos principais:

* `graph_state.py`: estado do grafo dinâmico
* `iteration.py`: uma iteração completa do pipeline
* `controller.py`: loop total até budget/convergência

## `retrieval/`

Crie interfaces abstratas logo cedo.

Exemplo:

* `base.py`: `Retriever`
* `dense.py`: implementação vetorial
* `hybrid.py`: futura extensão

## `diffusion/`

Aqui deve ficar a matemática operacional da energia de relevância `φ(node)`.

Separe:

* função de atualização
* normalização
* critério de convergência

## `frontier/`

Mantenha essa lógica isolada porque ela é um diferencial científico do sistema.

Separe:

* detecção de candidatos
* scoring de fronteira
* política de seleção

## `synthesis/`

Aqui vivem:

* clusterização local
* sumarização
* criação de `SynthesisNode`

## `coarsening/`

Separe compressão de política:

* “quem pode fundir”
* “como funde”
* “como preservar rastreabilidade”

Isso é importante para não perder interpretabilidade.

---

# Convenções importantes

## 1. Preserve rastreabilidade

Cada `SynthesisNode` e cada merge devem manter proveniência.

Exemplo de metadados:

* `source_node_ids`
* `creation_iteration`
* `derivation_type`
* `summary_method`

Sem isso, depois fica difícil medir merge accuracy e interpretar o grafo.

## 2. Tudo parametrizável

Os parâmetros citados no paper precisam existir explicitamente em config:

* `growth_rate`
* `node_budget`
* `merge_threshold`
* `frontier_threshold`
* `diffusion_alpha`
* `max_iterations`

## 3. Logs experimentais desde o início

Cada run deve salvar:

* config completa
* seed
* dataset/query set
* métricas por iteração
* snapshot opcional do grafo

## 4. Separar código de pesquisa de notebook

Notebook serve para análise, não para lógica principal.

---

# Documentação adicional que vale muito a pena

Além dos 4 arquivos acima, eu abriria estes também:

## `docs/paper-alignment.md`

Mapeia seção do paper → módulo do código.

Exemplo:

```md
# Paper-to-Code Alignment

## Paper Section 3.1 — Graph Representation
Implemented in:
- `dsge.core.graph_state`
- `dsge.core.node_types`
- `dsge.core.edge_types`

## Paper Section 3.2 — Relevance Diffusion
Implemented in:
- `dsge.diffusion.relevance`
- `dsge.diffusion.propagation`

## Paper Section 3.3 — Frontier Detection
Implemented in:
- `dsge.frontier.detection`
- `dsge.frontier.scoring`

...
```

## `docs/reproducibility.md`

Lista o que uma run precisa registrar para ser reproduzível.

## `docs/development.md`

Explica como contribuir, rodar testes, style guide, convenções de commit.

---

# Primeira sequência de implementação

Eu seguiria esta ordem:

1. `data/` + `retrieval/`
2. `graph/` + `core/graph_state.py`
3. `diffusion/`
4. `frontier/`
5. `expansion/`
6. `synthesis/`
7. `coarsening/`
8. `metrics/`
9. `evaluation/`
10. `viz/`

Assim você chega rápido numa baseline funcional e depois sobe a escada experimental do paper.

---

# MVP do repositório

Para o primeiro commit útil, bastaria ter:

```text
README.md
pyproject.toml
src/dsge/
  __init__.py
  core/
  retrieval/
  graph/
  diffusion/
  frontier/
  expansion/
  synthesis/
  coarsening/
  metrics/
tests/
docs/
experiments/configs/
```

---

# Sugestão de README inicial mais acadêmico

Título:

**Dynamic Semantic Graph Exploration (DSGE): Reference Research Implementation**

Subtítulo:

**A Python framework for iterative context exploration over dynamic semantic graphs**

Isso comunica bem que o repositório não é só “app”, mas também artefato científico.

---

# Sugestão de roadmap no README

```md
## Roadmap

### Phase 1 — Core Infrastructure
- graph state representation
- initial retrieval
- semantic edge construction

### Phase 2 — Iterative Exploration
- relevance diffusion
- frontier detection
- graph expansion

### Phase 3 — Structural Compression
- synthesis node generation
- merge/coarsening
- graph growth control

### Phase 4 — Evaluation
- baseline ladder
- ablation studies
- diagnostic visualizations
```

---

# Minha recomendação final

Se você quer que o repositório sustente tanto o paper quanto a implementação, a melhor decisão é:

* **código em `src/dsge`**
* **experimentos fora do package**
* **paper separado em `paper/`**
* **documentação técnica em `docs/`**
* **alinhamento explícito paper ↔ código**

Isso evita que o projeto vire só um monte de scripts.

Posso montar para você, na próxima mensagem, um **starter kit completo** com:

* `README.md`
* `pyproject.toml`
* árvore inicial
* classes base principais (`GraphState`, `Retriever`, `Diffuser`, `FrontierDetector`)
  já em formato pronto para colar no repositório.
