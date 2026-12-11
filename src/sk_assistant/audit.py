"""Audit logging: metadata only — no raw API keys or restricted document bodies."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuditRecord:
    timestamp: str
    team: str
    tool: str
    query_summary: str
    outcome: str
    extra: dict[str, Any] | None = None


class AuditLogger:
    """Append-only JSONL audit sink."""

    def __init__(self, log_path: Path) -> None:
        self._log_path = log_path

    def log_call(
        self,
        *,
        team: str,
        tool: str,
        query: str,
        outcome: str,
        extra: dict[str, Any] | None = None,
    ) -> None:
        """Record one tool or API invocation."""
        record = AuditRecord(
            timestamp=datetime.now(timezone.utc).isoformat(),
            team=team,
            tool=tool,
            query_summary=_summarize_query(query),
            outcome=outcome,
            extra=extra,
        )
        self._append(record)

    def _append(self, record: AuditRecord) -> None:
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(asdict(record), ensure_ascii=False)
        with self._log_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
        logger.debug("audit %s %s %s", record.tool, record.team, record.outcome)


def _summarize_query(query: str, max_len: int = 200) -> str:
    text = " ".join(query.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."