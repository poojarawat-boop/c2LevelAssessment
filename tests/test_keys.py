"""API key registry tests."""

from pathlib import Path

import pytest
import yaml

from sk_assistant.constants import TEAM_FINANCE, TEAM_GENERAL, TEAM_HR
from sk_assistant.keys import KeyAuthError, KeyRegistry


def _write_keys(path: Path, revoked: list[str] | None = None) -> None:
    data = {
        "keys": {
            "test-hr-key": {"team": "hr"},
            "test-finance-key": {"team": "finance"},
            "test-general-key": {"team": "general"},
        },
        "revoked": revoked or [],
    }
    path.write_text(yaml.dump(data), encoding="utf-8")


def test_load_and_resolve_teams(tmp_path: Path) -> None:
    path = tmp_path / "keys.yaml"
    _write_keys(path)
    registry = KeyRegistry.load(path)

    assert registry.resolve_team("test-hr-key") == TEAM_HR
    assert registry.resolve_team("test-finance-key") == TEAM_FINANCE
    assert registry.resolve_team("test-general-key") == TEAM_GENERAL


def test_missing_key_raises(tmp_path: Path) -> None:
    registry = KeyRegistry.load(_keys_file(tmp_path))
    with pytest.raises(KeyAuthError, match="missing"):
        registry.resolve_team(None)
    with pytest.raises(KeyAuthError, match="missing"):
        registry.resolve_team("")


def test_invalid_key_raises(tmp_path: Path) -> None:
    registry = KeyRegistry.load(_keys_file(tmp_path))
    with pytest.raises(KeyAuthError, match="invalid"):
        registry.resolve_team("not-a-real-key")


def test_revoked_key_raises(tmp_path: Path) -> None:
    path = tmp_path / "keys.yaml"
    _write_keys(path, revoked=["test-finance-key"])
    registry = KeyRegistry.load(path)
    with pytest.raises(KeyAuthError, match="revoked"):
        registry.resolve_team("test-finance-key")


def test_empty_keys_file_rejected(tmp_path: Path) -> None:
    path = tmp_path / "keys.yaml"
    path.write_text(yaml.dump({"keys": {}, "revoked": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="at least one"):
        KeyRegistry.load(path)


def _keys_file(tmp_path: Path) -> Path:
    path = tmp_path / "keys.yaml"
    _write_keys(path)
    return path