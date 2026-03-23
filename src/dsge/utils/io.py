"""I/O helpers for artifacts."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any


class ArtifactIO:
    """Read/write JSON artifacts for prototype runs."""

    def write_json(self, path: str | Path, payload: dict[str, object] | list[object]) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")

    def read_json(self, path: str | Path) -> dict[str, object]:
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def make_run_dir(self, base_dir: str | Path, run_id: str) -> Path:
        target = Path(base_dir) / run_id
        target.mkdir(parents=True, exist_ok=True)
        return target

    def to_jsonable(self, payload: Any) -> Any:
        if is_dataclass(payload):
            return asdict(payload)
        if isinstance(payload, dict):
            return {str(key): self.to_jsonable(value) for key, value in payload.items()}
        if isinstance(payload, list):
            return [self.to_jsonable(value) for value in payload]
        return payload
