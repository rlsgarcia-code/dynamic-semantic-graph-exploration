"""Chunking utilities for document segmentation."""

from __future__ import annotations

from dsge.config.schema import DataConfig
from dsge.data.models import ChunkRecord, DocumentRecord


def _split_paragraphs(text: str) -> list[str]:
    paragraphs = [part.strip() for part in text.replace("\r\n", "\n").split("\n\n")]
    return [paragraph for paragraph in paragraphs if paragraph]


class ChunkingStrategy:
    """Create stable chunks from local document collections."""

    def __init__(self, config: DataConfig) -> None:
        self.config = config

    def chunk_document(self, document: DocumentRecord) -> list[ChunkRecord]:
        """Chunk one document using paragraph-first and sliding-window fallbacks."""

        normalized = " ".join(document.text.split())
        if not normalized:
            return []
        all_words = normalized.split()

        chunks: list[ChunkRecord] = []
        paragraphs = _split_paragraphs(document.text) if self.config.paragraph_first else []
        if paragraphs:
            word_cursor = 0
            for index, paragraph in enumerate(paragraphs):
                words = paragraph.split()
                if len(words) < self.config.min_chunk_words:
                    continue
                chunk_text = " ".join(words)
                chunks.append(
                    ChunkRecord(
                        chunk_id=f"{document.document_id}::p{index}",
                        document_id=document.document_id,
                        text=chunk_text,
                        title=document.title,
                        position=index,
                        start_word=word_cursor,
                        end_word=word_cursor + len(words),
                        metadata={
                            "chunking_strategy": "paragraph",
                            "source_document_title": document.title,
                            **document.metadata,
                        },
                    )
                )
                word_cursor += len(words)
            if chunks:
                return chunks

        words = all_words
        size = max(1, self.config.chunk_size_words)
        overlap = min(max(0, self.config.chunk_overlap_words), size - 1)
        stride = max(1, size - overlap)
        for index, start in enumerate(range(0, len(words), stride)):
            end = min(len(words), start + size)
            window = words[start:end]
            if len(window) < self.config.min_chunk_words and chunks:
                continue
            chunks.append(
                ChunkRecord(
                    chunk_id=f"{document.document_id}::w{index}",
                    document_id=document.document_id,
                    text=" ".join(window),
                    title=document.title,
                    position=index,
                    start_word=start,
                    end_word=end,
                    metadata={
                        "chunking_strategy": "sliding_window",
                        "source_document_title": document.title,
                        **document.metadata,
                    },
                )
            )
            if end >= len(words):
                break
        if not chunks:
            chunks.append(
                ChunkRecord(
                    chunk_id=f"{document.document_id}::fallback",
                    document_id=document.document_id,
                    text=normalized,
                    title=document.title,
                    position=0,
                    start_word=0,
                    end_word=len(all_words),
                    metadata={
                        "chunking_strategy": "fallback_full_document",
                        "source_document_title": document.title,
                        **document.metadata,
                    },
                )
            )
        return chunks

    def chunk_documents(self, documents: list[DocumentRecord]) -> list[ChunkRecord]:
        """Chunk all provided documents while preserving order."""

        chunks: list[ChunkRecord] = []
        for document in documents:
            chunks.extend(self.chunk_document(document))
        return chunks
