"""Result reporting helpers."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass


class ResultReporter:
    """Produce serializable experiment summaries."""

    def to_dict(self, payload: object) -> dict[str, object]:
        if is_dataclass(payload):
            return asdict(payload)
        if isinstance(payload, dict):
            return dict(payload)
        return {"value": str(payload)}
