"""Audit logger tests."""

import json
from pathlib import Path

from sk_assistant.audit import AuditLogger


def test_audit_log_writes_jsonl_without_secrets(tmp_path: Path) -> None:
    log_path = tmp_path / "audit.jsonl"
    audit = AuditLogger(log_path)
    audit.log_call(
        team="hr",
        tool="search_knowledge",
        query="annual leave days",
        outcome="success",
        extra={"result_count": 3},
    )

    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["team"] == "hr"
    assert record["tool"] == "search_knowledge"
    assert "annual leave" in record["query_summary"]
    assert "api_key" not in record