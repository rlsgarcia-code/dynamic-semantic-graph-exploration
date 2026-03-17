"""I/O helpers for artifacts."""

from __future__ import annotations

import json
from pathlib import Path


class ArtifactIO:
    """Read/write JSON artifacts for prototype runs."""

    def write_json(self, path: str | Path, payload: dict[str, object]) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")

    def read_json(self, path: str | Path) -> dict[str, object]:
        return json.loads(Path(path).read_text(encoding="utf-8"))
