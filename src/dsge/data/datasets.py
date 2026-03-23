"""Dataset registry helpers for local experiments."""

from __future__ import annotations

from pathlib import Path

from dsge.data.loaders import DatasetLoader
from dsge.data.models import DatasetRecord


class DatasetRegistry:
    """Register and load named local datasets."""

    def __init__(self, loader: DatasetLoader | None = None) -> None:
        self.loader = loader or DatasetLoader()
        self._paths: dict[str, Path] = {}

    def register_path(self, name: str, path: str | Path) -> None:
        self._paths[name] = Path(path)

    def list_all(self) -> dict[str, str]:
        return {name: str(path) for name, path in self._paths.items()}

    def load(self, name: str) -> DatasetRecord:
        if name not in self._paths:
            raise KeyError(f"Unknown dataset '{name}'.")
        path = self._paths[name]
        return DatasetRecord(
            name=name,
            documents=self.loader.load_documents(path),
            metadata={"source_path": str(path)},
        )
