"""Chunk expansion from selected frontier context."""

from __future__ import annotations

from dsge.data.models import ChunkRecord


def _tokenize(text: str) -> set[str]:
    return {token for token in text.lower().split() if token}


class ChunkExpander:
    """Pick unseen chunks related to selected frontier texts."""

    def expand(
        self,
        frontier_texts: list[str],
        candidates: list[ChunkRecord],
        already_present_ids: set[str],
        budget: int,
    ) -> list[ChunkRecord]:
        """Select new chunks by lexical overlap with frontier evidence."""

        seed_tokens = _tokenize(" ".join(frontier_texts))
        scored: list[tuple[float, ChunkRecord]] = []
        for chunk in candidates:
            if chunk.chunk_id in already_present_ids:
                continue
            overlap = len(seed_tokens.intersection(_tokenize(chunk.text)))
            if overlap == 0:
                continue
            scored.append((float(overlap), chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [chunk for _, chunk in scored[: max(0, budget)]]
