"""Structured citation payloads for API responses."""

from __future__ import annotations

import re

from sk_assistant.models import DocumentMeta, SectionChunk


def section_title_clean(heading: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\s*", "", heading).strip() or heading


def chunk_to_citation(chunk: SectionChunk, doc: DocumentMeta | None = None) -> dict:
    title = section_title_clean(chunk.section_heading)
    return {
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "version": chunk.version,
        "date": doc.doc_date.isoformat() if doc and doc.doc_date else None,
        "section_id": chunk.section_slug,
        "section_title": title,
        "section_path": [title],
    }


def mcp_search_result(chunk: SectionChunk, doc: DocumentMeta | None, text: str | None = None) -> dict:
    cite = chunk_to_citation(chunk, doc)
    cite["text"] = text if text is not None else chunk.text[:1200]
    return cite