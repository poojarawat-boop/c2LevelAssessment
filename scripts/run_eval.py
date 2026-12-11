#!/usr/bin/env python3
"""Run evaluation harness; writes to eval-output/ (gitignored)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate /ask against local QA markdown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Outputs under eval-output/ (gitignored).",
    )
    parser.add_argument(
        "--qa-path",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "document" / "test_questions_all.md",
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--report", type=Path, default=ROOT / "eval-output" / "report.md")
    args = parser.parse_args()

    if not args.qa_path.is_file():
        print(f"QA file not found: {args.qa_path}", file=sys.stderr)
        print("Set --qa-path to your local test_questions_all.md (never commit it).", file=sys.stderr)
        return 1

    args.report.parent.mkdir(parents=True, exist_ok=True)
    script = ROOT / "scripts" / "eval_qa.py"
    cmd = [
        sys.executable,
        str(script),
        "--qa-path",
        str(args.qa_path),
        "--base-url",
        args.base_url,
        "--report",
        str(args.report),
    ]
    return subprocess.call(cmd)


if __name__ == "__main__":
    raise SystemExit(main())