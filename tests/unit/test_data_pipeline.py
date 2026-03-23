from __future__ import annotations

import json

from dsge.config.defaults import default_config
from dsge.data.chunking import ChunkingStrategy
from dsge.data.loaders import DatasetLoader
from dsge.data.models import DocumentRecord


def test_loader_reads_json_documents(tmp_path) -> None:
    dataset_path = tmp_path / "docs.json"
    dataset_path.write_text(
        json.dumps(
            {
                "documents": [
                    {"document_id": "doc-a", "title": "A", "text": "alpha beta gamma"},
                    {"document_id": "doc-b", "title": "B", "text": "delta epsilon zeta"},
                ]
            }
        ),
        encoding="utf-8",
    )

    documents = DatasetLoader().load_documents(dataset_path)
    assert [document.document_id for document in documents] == ["doc-a", "doc-b"]
    assert documents[0].title == "A"


def test_chunking_strategy_emits_multiple_chunks_for_long_document() -> None:
    config = default_config()
    config.data.chunk_size_words = 8
    config.data.chunk_overlap_words = 2
    config.data.paragraph_first = False
    config.data.min_chunk_words = 4

    strategy = ChunkingStrategy(config.data)
    documents = [
        DocumentRecord(
            document_id="doc-1",
            text="one two three four five six seven eight nine ten eleven twelve",
            title="Doc 1",
        )
    ]
    chunks = strategy.chunk_documents(documents)
    assert len(chunks) >= 2
    assert all(chunk.document_id == "doc-1" for chunk in chunks)
