#!/usr/bin/env python3
"""Pretty-print demo / MCP-style output for run_demo.sh."""

from __future__ import annotations

import json
import sys


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: demo_print.py pretty|mcp_summary|title_list <json>", file=sys.stderr)
        return 1
    cmd = sys.argv[1]
    raw = sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read()
    data = json.loads(raw)

    if cmd == "pretty":
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    if cmd == "mcp_summary":
        team = sys.argv[3] if len(sys.argv) > 3 else "unknown"
        sources = data.get("sources") or []
        print(f"MCP list_sources ({team})")
        titles = ", ".join(s.get("title", "?") for s in sources)
        print(f"{len(sources)} document(s): {titles}")
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0

    if cmd == "title_list":
        sources = data.get("sources") or []
        print(", ".join(s.get("title", "?") for s in sources))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())