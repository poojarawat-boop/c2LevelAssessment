"""Configuration loading tests."""

from pathlib import Path

import pytest

from sk_assistant.config import Settings
from sk_assistant.constants import REFUSAL_TEXT


def test_refusal_text_constant() -> None:
    assert REFUSAL_TEXT == "I don't know"


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CHUNK_LEVEL", raising=False)
    settings = Settings(_env_file=None)
    assert settings.app_port == 8000
    assert settings.chunk_level == "##"
    assert settings.ollama_base_url.startswith("http")


def test_chunk_level_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHUNK_LEVEL", "invalid")
    with pytest.raises(ValueError):
        Settings(_env_file=None)


def test_settings_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("INDEX_DIR", str(tmp_path / "idx"))
    monkeypatch.setenv("CHUNK_LEVEL", "###")
    settings = Settings(_env_file=None)
    assert settings.index_dir == tmp_path / "idx"
    assert settings.chunk_level == "###"