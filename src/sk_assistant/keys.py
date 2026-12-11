"""API key registry: map key → team, support revocation."""

from dataclasses import dataclass
from pathlib import Path

import yaml

from sk_assistant.constants import VALID_TEAMS


class KeyAuthError(Exception):
    """Raised when a key is missing, unknown, or revoked."""


@dataclass(frozen=True)
class KeyRegistry:
    """In-memory key store loaded from keys.yaml."""

    key_to_team: dict[str, str]
    revoked: frozenset[str]

    @classmethod
    def load(cls, path: Path) -> "KeyRegistry":
        if not path.is_file():
            raise FileNotFoundError(f"Keys file not found: {path}")

        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        keys_block = raw.get("keys") or {}
        revoked_list = raw.get("revoked") or []

        key_to_team: dict[str, str] = {}
        for key_value, meta in keys_block.items():
            if not isinstance(meta, dict):
                raise ValueError(f"Invalid entry for key {key_value!r}")
            team = meta.get("team")
            if team not in VALID_TEAMS:
                raise ValueError(f"Invalid team {team!r} for key {key_value!r}")
            key_to_team[str(key_value)] = str(team)

        if not key_to_team:
            raise ValueError("keys.yaml must define at least one API key")

        revoked = frozenset(str(k) for k in revoked_list)
        return cls(key_to_team=key_to_team, revoked=revoked)

    def resolve_team(self, api_key: str | None) -> str:
        """Return team for a valid key; raise KeyAuthError otherwise."""
        if not api_key or not str(api_key).strip():
            raise KeyAuthError("missing_api_key")

        key = str(api_key).strip()
        if key in self.revoked:
            raise KeyAuthError("revoked_api_key")

        team = self.key_to_team.get(key)
        if team is None:
            raise KeyAuthError("invalid_api_key")

        return team