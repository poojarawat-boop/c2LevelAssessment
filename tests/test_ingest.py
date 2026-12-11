"""Phase 1 ingestion tests."""

from pathlib import Path

from sk_assistant.chunking import chunk_document, load_document_meta, select_searchable_documents
from sk_assistant.ingest import build_chunks_from_dir

FIXTURES = Path(__file__).parent / "fixtures" / "corpus"


def test_superseded_leave_policy_excluded_from_searchable_set() -> None:
    paths = sorted(FIXTURES.glob("hr_leave_policy*.md"))
    metas = [load_document_meta(p) for p in paths]
    selected = select_searchable_documents(metas)
    leave = [d for d in selected if d.doc_id == "hr-leave-policy"]
    assert len(leave) == 1
    assert leave[0].version == "2.0"


def test_build_chunks_uses_current_leave_counts() -> None:
    _docs, chunks = build_chunks_from_dir(FIXTURES, chunk_level="##")
    annual = [c for c in chunks if c.section_slug == "annual-leave"]
    assert len(annual) == 1
    assert "24 days" in annual[0].text
    assert "20 days" not in annual[0].text


def test_handbook_subsection_chunk_level(tmp_path: Path) -> None:
    path = tmp_path / "handbook.md"
    path.write_text(
        """---
title: Employee Handbook 2026
doc_id: all-employee-handbook
team: all
date: 2026-01-10
version: 4.0
status: current
---
# Handbook

## 5. Remote Work

### 5.3 International days

Up to 20 working days abroad.
""",
        encoding="utf-8",
    )
    chunks = chunk_document(path, chunk_level="###")
    assert len(chunks) == 1
    assert chunks[0].subsection_ref == "5.3"
    assert "20 working days" in chunks[0].text