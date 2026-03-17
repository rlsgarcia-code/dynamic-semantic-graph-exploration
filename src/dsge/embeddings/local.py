"""Local deterministic embedding backend.

Paper SSOT mapping:
- Methods: fallback support for dense retrieval in offline settings.
TODO(paper-stage): replace hash embedding with local encoder baseline.
"""

from __future__ import annotations

import hashlib


class LocalEmbeddingProvider:
    """Simple, deterministic hash-based embedding provider."""

    def __init__(self, dimension: int = 64) -> None:
        self.dimension = max(8, dimension)

    def embed_text(self, text: str) -> list[float]:
        """Embed text into a fixed-size vector without network dependencies."""

        vector = [0.0 for _ in range(self.dimension)]
        tokens = [token for token in text.lower().split() if token]
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for idx in range(self.dimension):
                byte = digest[idx % len(digest)]
                vector[idx] += (byte / 255.0) - 0.5
        scale = float(len(tokens))
        return [value / scale for value in vector]
