"""Markdown parsing and section chunking."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml

from sk_assistant.models import DocumentMeta, SectionChunk

_FRONT_MATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_H2_RE = re.compile(r"^## (.+)$", re.MULTILINE)
_H3_RE = re.compile(r"^### (.+)$", re.MULTILINE)


def slugify(value: str) -> str:
    text = value.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text).strip("-") or "section"


def parse_front_matter(text: str) -> tuple[dict, str]:
    match = _FRONT_MATTER_RE.match(text)
    if not match:
        return {}, text
    meta = yaml.safe_load(match.group(1)) or {}
    body = text[match.end() :]
    return meta, body


def is_searchable_status(status: str | None) -> bool:
    if not status:
        return True
    lowered = status.lower()
    return "superseded" not in lowered


def load_document_meta(path: Path) -> DocumentMeta:
    raw = path.read_text(encoding="utf-8")
    meta, _ = parse_front_matter(raw)
    status = str(meta.get("status", "current"))
    return DocumentMeta(
        path=str(path),
        title=str(meta.get("title", path.stem)),
        doc_id=str(meta.get("doc_id", path.stem)),
        team=str(meta.get("team", "all")),
        doc_date=_parse_date(meta.get("date")),
        version=str(meta.get("version", "1.0")),
        status=status,
        searchable=is_searchable_status(status),
    )


def _parse_date(value: object) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def select_searchable_documents(docs: list[DocumentMeta]) -> list[DocumentMeta]:
    """Drop superseded; for duplicate doc_id keep latest date then highest version string."""
    by_id: dict[str, list[DocumentMeta]] = {}
    for doc in docs:
        by_id.setdefault(doc.doc_id, []).append(doc)

    chosen: list[DocumentMeta] = []
    for group in by_id.values():
        searchable = [d for d in group if d.searchable]
        if not searchable:
            continue
        if len(searchable) == 1:
            chosen.append(searchable[0])
            continue
        searchable.sort(key=lambda d: (d.doc_date or date.min, d.version), reverse=True)
        chosen.append(searchable[0])
    return chosen


def chunk_document(path: Path, chunk_level: str = "##") -> list[SectionChunk]:
    raw = path.read_text(encoding="utf-8")
    meta, body = parse_front_matter(raw)
    doc = load_document_meta(path)

    if chunk_level == "###":
        return _chunk_by_h3(doc, body)
    return _chunk_by_h2(doc, body)


def _chunk_by_h2(doc: DocumentMeta, body: str) -> list[SectionChunk]:
    parts = re.split(r"(?=^## )", body, flags=re.MULTILINE)
    chunks: list[SectionChunk] = []
    for part in parts:
        part = part.strip()
        if not part.startswith("## "):
            continue
        heading_match = re.match(r"^## (.+?)(?:\n|$)", part)
        if not heading_match:
            continue
        heading = heading_match.group(1).strip()
        slug = slugify(heading)
        subsection = _first_subsection_ref(part)
        chunks.append(
            SectionChunk(
                chunk_id=f"{doc.doc_id}::{slug}",
                doc_id=doc.doc_id,
                title=doc.title,
                team=doc.team,
                section_heading=heading,
                section_slug=slug,
                subsection_ref=subsection,
                text=part,
                version=doc.version,
                citation_label=_citation_label(doc.title, heading, subsection),
            )
        )
    return chunks


def _chunk_by_h3(doc: DocumentMeta, body: str) -> list[SectionChunk]:
    """Split on ### within each ## chapter (handbook-style)."""
    chapters = re.split(r"(?=^## )", body, flags=re.MULTILINE)
    chunks: list[SectionChunk] = []
    for chapter in chapters:
        chapter = chapter.strip()
        if not chapter.startswith("## "):
            continue
        chapter_heading_match = re.match(r"^## (.+?)(?:\n|$)", chapter)
        if not chapter_heading_match:
            continue
        chapter_heading = chapter_heading_match.group(1).strip()
        subparts = re.split(r"(?=^### )", chapter, flags=re.MULTILINE)
        for part in subparts:
            part = part.strip()
            if not part.startswith("### "):
                continue
            sub_match = re.match(r"^### (.+?)(?:\n|$)", part)
            if not sub_match:
                continue
            sub_heading = sub_match.group(1).strip()
            subsection_ref = _subsection_number(sub_heading)
            slug = slugify(sub_heading) or slugify(chapter_heading)
            display_heading = chapter_heading
            chunks.append(
                SectionChunk(
                    chunk_id=f"{doc.doc_id}::{slug}",
                    doc_id=doc.doc_id,
                    title=doc.title,
                    team=doc.team,
                    section_heading=display_heading,
                    section_slug=slug,
                    subsection_ref=subsection_ref,
                    text=part,
                    version=doc.version,
                    citation_label=_citation_label(doc.title, display_heading, subsection_ref),
                )
            )
    return chunks


def _first_subsection_ref(section_text: str) -> str | None:
    for line in section_text.splitlines():
        if line.startswith("### "):
            return _subsection_number(line.removeprefix("### ").strip())
    return None


def _subsection_number(heading: str) -> str | None:
    match = re.match(r"^(\d+(?:\.\d+)+)\b", heading.strip())
    return match.group(1) if match else None


def _citation_label(title: str, section: str, subsection: str | None) -> str:
    section_clean = re.sub(r"^\d+\.\s*", "", section).strip()
    if subsection:
        return f"{section_clean}, {subsection}"
    return f"{title}, {section_clean}"