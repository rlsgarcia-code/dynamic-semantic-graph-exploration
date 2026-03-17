# Getting Started

## Purpose

This repository contains the first functional DSGE research prototype with modular stages, configurable providers, and smoke-tested orchestration.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

## First Steps

- Review `docs/algorithm.md` and `docs/paper-alignment.md`.
- Run a smoke experiment with:
  - `python -m dsge.cli.main run-experiment --query "your question"`
- Build an initial graph with:
  - `python -m dsge.cli.main build-graph --query "your question"`
- Validate changes with tests and reproducibility notes.
