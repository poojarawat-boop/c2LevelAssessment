"""Domain models for documents and chunks."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DocumentMeta:
    """One source document on disk."""

    path: str
    title: str
    doc_id: str
    team: str
    doc_date: date | None
    version: str
    status: str
    searchable: bool


@dataclass(frozen=True)
class SectionChunk:
    """Retrieval unit: one section or subsection of a document."""

    chunk_id: str
    doc_id: str
    title: str
    team: str
    section_heading: str
    section_slug: str
    subsection_ref: str | None
    text: str
    version: str
    citation_label: str