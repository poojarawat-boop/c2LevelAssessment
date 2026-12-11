# Recording the demo

## Before you record

1. API running in **terminal 1**: `bash scripts/start_api.sh` (same as `APP_PORT=8001 ska-api`; `ska-serve` after `uv pip install -e ".[dev]"`).
2. Index built: `ska build-index` (with `[ml]` for best retrieval).
3. Ollama optional: improves `/ask` wording; extractive fallback works offline.
4. `keys.yaml` in place; blur keys in the video.
5. Corpus via `KNOWLEDGE_DOCS_DIR` — same as **DOCUMENTS_PATH** in the demo script.

## Automated run

```bash
chmod +x scripts/run_demo.sh

# Quick run (no pauses, shows all JSON)
bash scripts/run_demo.sh --pace fast

# Screen capture (~4 min with pauses)
bash scripts/run_demo.sh --pace record

# Rehearsal
bash scripts/run_demo.sh --pace slow
```

## Artifacts

| File | Purpose |
|------|---------|
| `demo-output/demo-transcript.txt` | Commands + JSON responses (review / submission notes) |
| `demo-output/demo.cast` | Reserved for optional asciinema export |

Re-run the script anytime; it overwrites the transcript.

## Manual beats (if not using the script)

See [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Eval mention (last 30s)

```bash
python3 scripts/run_eval.py --qa-path document/test_questions_all.md
```

Results go to `eval-output/` (gitignored).