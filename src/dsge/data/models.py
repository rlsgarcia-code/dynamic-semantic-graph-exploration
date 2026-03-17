"""Data model placeholders for documents, chunks, and metadata.

Paper/reference mapping: Methods -> graph input representation.
TODO: specify typed data contracts for corpus ingestion.
"""

from dataclasses import dataclass


@dataclass
class DocumentRecord:
    """Placeholder document/chunk data model."""

    document_id: str
    text: str
