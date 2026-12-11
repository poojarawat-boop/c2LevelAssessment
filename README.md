# Secure Knowledge Assistant

Workplace policy Q&A with **server-side access control**, citations, and refusals. C2 Level assessment implementation.

## Status

See [docs/WORK_PLAN.md](docs/WORK_PLAN.md) for phased delivery. Phase 0 provides configuration, API key registry, and audit logging primitives.

## Requirements

- Python 3.11+
- Local corpus directory (not committed — see `.gitignore`)
- Copy `keys.yaml.example` → `keys.yaml` and `.env.example` → `.env`

## Quick start (development)

```bash
# If python3 -m venv fails, use: curl -LsSf https://astral.sh/uv/install.sh | sh && uv venv .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
# Or: uv pip install -e ".[dev]"
cp keys.yaml.example keys.yaml
cp .env.example .env
# Edit .env: KNOWLEDGE_DOCS_DIR to your local sample_docs path

pytest
```

## Configuration

| Variable | Purpose |
|----------|---------|
| `KNOWLEDGE_DOCS_DIR` | Markdown corpus root |
| `INDEX_DIR` | Vector index output (gitignored) |
| `KEYS_YAML_PATH` | API key → team mapping |
| `AUDIT_LOG_PATH` | JSONL audit log |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Local LLM |
| `EMBEDDING_MODEL` / `RERANK_MODEL` | Local retrieval models |
| `CHUNK_LEVEL` | `##` or `###` (Part G experiment) |
| `EVAL_QA_PATH` | Local eval answer key (never indexed) |

## Security notes

- Team is derived **only** from the API key, never from the user message.
- Refusal text is exactly: `I don't know`.
- Do not commit `.env`, `keys.yaml`, `document/`, indexes, or evaluation output.

## Docker (stub)

```bash
docker compose build
```

Full `docker compose up` flow is completed in Phase 5.

## License

Assessment project — see your course/org guidelines.