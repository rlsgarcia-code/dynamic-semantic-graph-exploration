"""Chunk expansion from selected frontier context."""

from __future__ import annotations

from dsge.config.schema import ExpansionConfig
from dsge.data.models import ChunkRecord


def _tokenize(text: str) -> set[str]:
    return {token for token in text.lower().split() if token}


class ChunkExpander:
    """Pick unseen chunks related to selected frontier texts."""

    def __init__(self, config: ExpansionConfig) -> None:
        self.config = config

    def expand(
        self,
        query: str,
        frontier_texts: list[str],
        candidates: list[ChunkRecord],
        already_present_ids: set[str],
        budget: int,
    ) -> list[tuple[float, ChunkRecord]]:
        """Select new chunks by lexical overlap with frontier evidence."""

        seed_tokens = _tokenize(" ".join(frontier_texts + [query]))
        scored: list[tuple[float, ChunkRecord]] = []
        for chunk in candidates:
            if chunk.chunk_id in already_present_ids:
                continue
            chunk_tokens = _tokenize(chunk.text)
            overlap = len(seed_tokens.intersection(chunk_tokens))
            if overlap == 0 and frontier_texts:
                continue
            lexical_score = overlap / max(1, len(seed_tokens.union(chunk_tokens)))
            score = (self.config.lexical_overlap_weight * lexical_score) + (
                self.config.dense_similarity_weight * lexical_score
            )
            scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[: max(0, budget)]
