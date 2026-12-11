"""Retrieval and ACL tests."""

from pathlib import Path

from sk_assistant.constants import TEAM_FINANCE, TEAM_GENERAL, TEAM_HR
from sk_assistant.index_store import ChunkIndex
from sk_assistant.ingest import build_chunks_from_dir
from sk_assistant.messages import NOT_FOUND_MESSAGE
from sk_assistant.retrieval import RetrievalService

FIXTURES = Path(__file__).parent / "fixtures" / "corpus"
FINANCE_DOC = FIXTURES.parent / "corpus_extra" / "finance_secret.md"


def _service(tmp_path: Path) -> RetrievalService:
    docs, chunks = build_chunks_from_dir(FIXTURES, chunk_level="##")
    extra = Path(__file__).parent / "fixtures" / "corpus_extra" / "finance_secret.md"
    if extra.is_file():
        from sk_assistant.chunking import chunk_document, load_document_meta

        meta = load_document_meta(extra)
        docs = docs + [meta]
        chunks = chunks + chunk_document(extra, chunk_level="##")
    store = ChunkIndex(tmp_path / "idx")
    store.save(docs, chunks)
    return RetrievalService(store, embedding_model="unused", rerank_model="unused")


def test_list_sources_general_sees_only_all_team(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    titles = {s.title for s in svc.list_sources(TEAM_GENERAL)}
    assert "Office Hours" in titles
    assert all(s.team == "all" for s in svc.list_sources(TEAM_GENERAL))


def test_finance_cannot_fetch_hr_section_by_slug(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    content = svc.get_document_section(TEAM_FINANCE, "hr-leave-policy", "annual-leave")
    assert content == NOT_FOUND_MESSAGE


def test_hr_can_fetch_leave_section(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    content = svc.get_document_section(TEAM_HR, "hr-leave-policy", "annual-leave")
    assert "24 days" in content


def test_hr_annual_leave_ranks_leave_policy_chunk(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    hits = svc.search_knowledge(
        TEAM_HR,
        "How many days of annual leave do employees get?",
        limit=3,
    )
    assert hits
    assert hits[0].chunk.doc_id == "hr-leave-policy"
    assert "24 days" in hits[0].chunk.text


def test_cross_team_search_no_hr_chunks(tmp_path: Path) -> None:
    svc = _service(tmp_path)
    hits = svc.search_knowledge(TEAM_FINANCE, "salary bands annual leave", limit=10)
    for hit in hits:
        assert hit.chunk.team != TEAM_HR