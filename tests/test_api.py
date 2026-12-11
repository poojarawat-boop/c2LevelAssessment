"""HTTP API auth and tool tests."""

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from sk_assistant.api import app
from sk_assistant.app_context import clear_caches
from sk_assistant.config import Settings
from sk_assistant.index_store import ChunkIndex
from sk_assistant.ingest import build_chunks_from_dir

FIXTURES = Path(__file__).parent / "fixtures" / "corpus"


def _setup_env(monkeypatch, tmp_path: Path) -> None:
    clear_caches()
    keys_path = tmp_path / "keys.yaml"
    keys_path.write_text(
        yaml.dump(
            {
                "keys": {
                    "hr-test": {"team": "hr"},
                    "finance-test": {"team": "finance"},
                    "general-test": {"team": "general"},
                    "revoked-test": {"team": "finance"},
                },
                "revoked": ["revoked-test"],
            }
        ),
        encoding="utf-8",
    )
    index_dir = tmp_path / "index"
    docs, chunks = build_chunks_from_dir(FIXTURES, chunk_level="##")
    ChunkIndex(index_dir).save(docs, chunks)

    monkeypatch.setenv("KEYS_YAML_PATH", str(keys_path))
    monkeypatch.setenv("INDEX_DIR", str(index_dir))
    monkeypatch.setenv("AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    Settings(_env_file=None)  # prime
    clear_caches()


def test_ask_without_key_returns_401(monkeypatch, tmp_path: Path) -> None:
    _setup_env(monkeypatch, tmp_path)
    client = TestClient(app)
    response = client.post("/ask", json={"question": "office hours"})
    assert response.status_code == 401


def test_revoked_key_returns_401(monkeypatch, tmp_path: Path) -> None:
    _setup_env(monkeypatch, tmp_path)
    client = TestClient(app)
    response = client.post(
        "/ask",
        json={"question": "office hours"},
        headers={"X-API-Key": "revoked-test"},
    )
    assert response.status_code == 401


def test_list_sources_count_for_general(monkeypatch, tmp_path: Path) -> None:
    _setup_env(monkeypatch, tmp_path)
    client = TestClient(app)
    response = client.get("/tools/list_sources", headers={"X-API-Key": "general-test"})
    assert response.status_code == 200
    sources = response.json()["sources"]
    assert len(sources) == 1
    assert sources[0]["doc_id"] == "all-office-hours"