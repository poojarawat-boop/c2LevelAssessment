# Demo script (4–5 minutes)

Matches the **recording transcript format** (sections, `$ curl` lines, pretty JSON, `MCP …` labels). Numbers and titles come from your **local assessment corpus** (e.g. **24** annual leave days, real policy titles)—not the fictional “Alderwood” example in sample course materials.

## Two terminals

**Terminal 1:**

```bash
cd ~/Documents/c2LevelAssessment
source .venv/bin/activate
uv pip install -e ".[dev]"
bash scripts/start_api.sh
```

**Terminal 2:**

```bash
cd ~/Documents/c2LevelAssessment
bash scripts/run_demo.sh --pace fast     # default: no waits (~seconds)
bash scripts/run_demo.sh --pace record   # ~4 min pauses for screen capture only
bash scripts/run_demo.sh --pace slow     # 3s between sections
```

Transcript: `demo-output/demo-transcript.txt`  
Guide: [DEMO_RECORDING.md](../DEMO_RECORDING.md)

## API aliases (demo-friendly)

| Reference style | This project |
|-----------------|--------------|
| `GET /healthz` | `GET /healthz` or `/health` |
| `localhost:8000` | default **`http://127.0.0.1:8001`** (`DEMO_BASE_URL`) |
| `$GEN_KEY` / `$FIN_KEY` / `$HR_KEY` | loaded from `keys.yaml` |
| Rich `list_sources` + sections | `GET /tools/list_sources` |
| MCP-shaped search | `POST /tools/search_knowledge` with `"mcp_format": true` |
| “What documents can I search?” | `POST /ask` returns document list (`answerable: false`) |

## Beats (narration)

1. **Setup** — Docker or `start_api.sh`; `KNOWLEDGE_DOCS_DIR`.
2. **Access control** — general catalog via `/ask`; finance `list_sources` (8); Band C → **`I don't know`**.
3. **Grounded answer** — HR annual leave **24 days** + structured citation.
4. **Injection** — public holidays search; facilities note without salary-band leak.
5. **MCP + audit** — HR search/list; `tail` audit JSONL.
6. **Eval** — `python3 scripts/run_eval.py --help` → `eval-output/`.

Blur API keys on camera.