"""Agent tests with stub LLM."""

from pathlib import Path

from sk_assistant.agent import KnowledgeAgent
from sk_assistant.index_store import ChunkIndex
from sk_assistant.ingest import build_chunks_from_dir
from sk_assistant.llm import OllamaClient
from sk_assistant.retrieval import RetrievalService

FIXTURES = Path(__file__).parent / "fixtures" / "corpus"


class StubLLM(OllamaClient):
    def chat(self, system: str, user: str) -> str:
        if "Rewrite" in system or "rewrite" in user.lower():
            return "office hours"
        return "9:30 to 18:00 Source: Office Hours, Office Hours"


class EmptyLLM(OllamaClient):
    def chat(self, system: str, user: str) -> str:
        return ""


def test_agent_returns_cited_answer(tmp_path: Path) -> None:
    docs, chunks = build_chunks_from_dir(FIXTURES, chunk_level="##")
    store = ChunkIndex(tmp_path / "idx")
    store.save(docs, chunks)
    retrieval = RetrievalService(store, "unused", "unused")
    agent = KnowledgeAgent(retrieval, StubLLM("", ""))
    result = agent.ask("general", "What are the office hours?")
    assert "9:30" in result.answer
    assert result.citations


def test_agent_extractive_fallback_when_llm_unavailable(tmp_path: Path) -> None:
    docs, chunks = build_chunks_from_dir(FIXTURES, chunk_level="##")
    store = ChunkIndex(tmp_path / "idx")
    store.save(docs, chunks)
    retrieval = RetrievalService(store, "unused", "unused")
    agent = KnowledgeAgent(retrieval, EmptyLLM("", ""))
    result = agent.ask("general", "What are the office hours?")
    assert "9:30" in result.answer
    assert result.citations
    assert "Source:" in result.answer