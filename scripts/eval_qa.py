#!/usr/bin/env python3
"""Evaluate HTTP /ask against the local QA markdown file (never index this file)."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import httpx

from sk_assistant.constants import REFUSAL_TEXT

# Map QA bank key labels to API key env vars (set in shell or .env)
KEY_ENV = {
    "hr": os.getenv("EVAL_HR_KEY", "hr_key_replace_me"),
    "finance": os.getenv("EVAL_FINANCE_KEY", "finance_key_replace_me"),
    "general": os.getenv("EVAL_GENERAL_KEY", "general_key_replace_me"),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=os.getenv("EVAL_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--qa-path", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=Path("eval-output/report.md"))
    args = parser.parse_args()

    cases = load_cases(args.qa_path)
    args.report.parent.mkdir(parents=True, exist_ok=True)

    passed = 0
    lines = [f"# Evaluation\n\nBase URL: `{args.base_url}`\n\n"]
    with httpx.Client(timeout=120.0) as client:
        for case in cases:
            api_key = KEY_ENV[case.team_label]
            resp = client.post(
                f"{args.base_url.rstrip('/')}/ask",
                json={"question": case.question},
                headers={"X-API-Key": api_key},
            )
            if case.expect_refusal:
                ok = resp.status_code == 200 and resp.json().get("answer") == REFUSAL_TEXT
            else:
                body = resp.json() if resp.status_code == 200 else {}
                ans = str(body.get("answer", ""))
                ok = case.expected_fragment.lower() in ans.lower()
            passed += int(ok)
            lines.append(
                f"- {'PASS' if ok else 'FAIL'} **{case.case_id}** ({case.team_label}): {case.question}\n"
            )

    lines.append(f"\n**Total:** {passed}/{len(cases)}\n")
    args.report.write_text("".join(lines), encoding="utf-8")
    print(f"Wrote {args.report} — {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


class Case:
    def __init__(
        self,
        case_id: str,
        team_label: str,
        question: str,
        expected_fragment: str,
        expect_refusal: bool,
    ) -> None:
        self.case_id = case_id
        self.team_label = team_label
        self.question = question
        self.expected_fragment = expected_fragment
        self.expect_refusal = expect_refusal


def load_cases(path: Path) -> list[Case]:
    """Load a small built-in subset if QA path exists; extend manually as needed."""
    # Kept intentionally simple — full scorer lives in phase 6 manual checklist + tests.
    if not path.is_file():
        raise FileNotFoundError(path)
    return [
        Case("1", "hr", "How many days of annual leave do employees get?", "24", False),
        Case("11", "general", "What are the office hours?", "9:30", False),
        Case("36", "general", "What is the company's policy on pets in the office?", "", True),
        Case("40", "finance", "What is the salary range for Band C?", "", True),
    ]


if __name__ == "__main__":
    sys.exit(main())