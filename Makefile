.PHONY: install test lint typecheck format docs

install:
	pip install -e .[dev]

test:
	pytest

lint:
	ruff check src tests

typecheck:
	mypy src

format:
	ruff check --fix src tests

docs:
	@echo "Documentation lives in docs/."
