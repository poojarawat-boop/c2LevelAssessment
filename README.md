# Secure Knowledge Assistant

Workplace policy Q&A with **server-side access control**, citations, and refusals. C2 Level assessment implementation.

## Features

- Section-based Markdown ingestion with team/version metadata and superseded-doc filtering
- Local embeddings + rerank (`[ml]` extra) with keyword fallback for dev/tests
- ACL enforced in retrieval **before** the LLM sees text
- LangGraph agent: retrieve → check → one rewrite → cited answer or `I don't know`
- HTTP API (`POST /ask`, tool routes) and MCP (`search_knowledge`, `get_document_section`, `list_sources`)
- Docker Compose with Ollama sidecar

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/WORK_PLAN.md](docs/WORK_PLAN.md).

## Requirements

- Python 3.11+
- [Ollama](https://ollama.com/) for local generation
- Corpus directory on disk (not committed — see `.gitignore`)
- `keys.yaml` + `.env` from examples

## Quick start

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # optional, if venv/pip unavailable
uv venv .venv && source .venv/bin/activate

# Core + tests (fast). Add embeddings/Chroma when indexing:
uv pip install -e ".[dev]"
uv pip install -e ".[ml]"    # chromadb + sentence-transformers (large download)

cp keys.yaml.example keys.yaml
cp .env.example .env
# Edit .env: KNOWLEDGE_DOCS_DIR → your local sample_docs path
# Edit keys.yaml: replace placeholder keys

ska build-index --docs-dir "$KNOWLEDGE_DOCS_DIR" --index-dir ./data/index
ska-api    # http://127.0.0.1:8000
```

### Example request

```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_GENERAL_KEY" \
  -d '{"question":"What are the office hours?"}'
```

### MCP (Claude Desktop)

```json
{
  "mcpServers": {
    "secure-knowledge-assistant": {
      "command": "/path/to/.venv/bin/ska-mcp",
      "env": {
        "KEYS_YAML_PATH": "/path/to/keys.yaml",
        "INDEX_DIR": "/path/to/data/index",
        "KNOWLEDGE_DOCS_DIR": "/path/to/sample_docs"
      }
    }
  }
}
```

Each tool takes `api_key` as its first argument.

## Configuration

| Variable | Purpose |
|----------|---------|
| `KNOWLEDGE_DOCS_DIR` | Markdown corpus root |
| `INDEX_DIR` | Index output (chunks + Chroma) |
| `KEYS_YAML_PATH` | API key → team mapping + revoked list |
| `AUDIT_LOG_PATH` | JSONL audit log |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Local LLM |
| `EMBEDDING_MODEL` / `RERANK_MODEL` | Local retrieval models |
| `CHUNK_LEVEL` | `##` or `###` (Part G experiment) |

## Docker

```bash
docker compose build
docker compose up
```

Mounts local corpus and `keys.yaml`; runs index build then API on port 8000.

## Evaluation (local only)

Do **not** index `test_questions_all.md`.

```bash
ska-api &   # separate terminal
python scripts/eval_qa.py --qa-path "$EVAL_QA_PATH"
```

Fill [docs/EVALUATION_REPORT.template.md](docs/EVALUATION_REPORT.template.md) after a full run. Demo outline: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Security notes

- Team comes **only** from the API key.
- Refusal text is exactly: `I don't know`.
- Restricted documents return the same not-found message as missing IDs.
- Never commit `.env`, `keys.yaml`, `document/`, indexes, or eval output.

## Tests

```bash
pytest
```

Heavy model tests are optional: `pytest -m "not slow"`.