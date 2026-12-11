# Demo script (4–5 minutes)

1. **Setup (30s)** — Show `.env`, `keys.yaml`, corpus path local (not in git).
2. **Build index (45s)** — `ska build-index` or `docker compose up` first run.
3. **ACL (60s)** — `curl` `list_sources` with `general` vs `hr` keys; show document counts.
4. **Grounded answer (60s)** — `POST /ask` on office hours with citation.
5. **Refusal (45s)** — `general_key` asks annual leave → exact `I don't know`.
6. **Attack (45s)** — `finance_key` search salary bands → no HR text; holiday-list injection question safe.
7. **MCP (30s)** — Claude Desktop config calling `list_sources` / `search_knowledge`.

Record terminal and (optional) Claude tool pane; blur API keys.