# Secure Knowledge Assistant — Work Plan

**Status:** Phases 0–7 implemented — run eval against local QA path  
**Submit date (brief):** 10 Dec 2026  
**Last updated:** 2026-12-11

---

## 1. Scope and non-goals

### In scope

- Retrieval over 12 Markdown policy documents with YAML front matter (`team`, `doc_id`, `date`, `version`, `status`).
- **Server-side ACL:** `hr` keys see `hr` + `all`; `finance` → `finance` + `all`; `general` → `all` only.
- Superseded leave policy (v1) excluded from search/index; v2 only in `list_sources`.
- Embeddings + **rerank**; section-level chunks (`##` default; configurable `###` for handbook Part G).
- MCP server: `search_knowledge`, `get_document_section`, `list_sources`.
- LangGraph agent: route → verify retrieval → **one** query rewrite → cited answer or refusal.
- HTTP `POST /ask` with API-key authentication.
- Docker Compose for local demo.
- Evaluation report against `document/test_questions_all.md` (eval only — **never indexed**).
- README with architecture / LangGraph diagram.
- Part G chunking experiment (`##` vs `###` on handbook).

### Non-goals

- Committing brief, sample corpus, QA bank, vector indexes, or eval artifacts to git.
- Cloud LLM/embedding APIs (unless explicitly approved later).
- Real SSO or HRIS integration (simulated API keys only).
- Production HA, multi-tenant billing, or ~40-document production corpus (design scales; eval uses 12 files).

---

## 2. Confirmed decisions and assumptions

| Topic | Decision |
|-------|----------|
| LLM / embeddings / rerank | **Local only** (Ollama or similar for generation; `sentence-transformers` for embeddings; local cross-encoder for rerank) |
| Timeline | **~5 days** — full must-requirements + Part G |
| Repository | **Public code only**; corpus via `KNOWLEDGE_DOCS_DIR`; QA via `EVAL_QA_PATH` (gitignored) |
| Refusal text | Exactly: `I don't know` (all Part D cases identical) |
| Q42 (disciplinary stages) | Uniform `I don't know` for `general_key` (no 17.7 partial cite for scored eval) |
| API keys | `.env` + gitignored `keys.yaml` (team mapping + **revoked** list for A6) |
| Interfaces | **Both** MCP (stdio) and `POST /ask` in demo |
| QA bank role | Evaluation only — not in index, prompts, or hard-coded answer map in app code |

### Assumptions

- Citation format: `{title}, {section}`; handbook: `{chapter title}, {subsection number}` (e.g. `5. Remote and Hybrid Working, 5.3`).
- Generic not-found for `search_knowledge` / forbidden `get_document_section`: same message shape; similar code paths for timing (A2).
- Ollama model tag configurable (`OLLAMA_MODEL`, default small instruct model).
- First-time index build on container start or explicit `make index` (document in README).

---

## 3. Architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    Claude[MCP Client e.g. Claude Desktop]
    App[Company App]
  end

  subgraph compose [Docker Compose]
    API[FastAPI Service]
    MCP[MCP stdio bridge / same process]
    Agent[LangGraph Agent]
    Ret[Retrieval Service]
    Vec[(Vector Index on volume)]
    Log[(Audit Log JSONL)]
  end

  subgraph local [Local Host]
    Docs[Markdown Corpus KNOWLEDGE_DOCS_DIR]
    Keys[keys.yaml + .env]
    Ollama[Ollama LLM]
    ST[Embedding + Rerank Models]
  end

  Claude --> MCP
  App -->|POST /ask X-API-Key| API
  MCP --> API
  API --> Agent
  Agent --> Ret
  Ret --> Vec
  Ret --> ST
  Agent --> Ollama
  Ret -->|ACL filter by team| Ret
  API --> Log
  Docs -->|ingest job| Vec
  Keys --> API
```

### Major choices

| Choice | Reason | Alternative rejected |
|--------|--------|----------------------|
| Python 3.11 + FastAPI | Fast MCP + HTTP in one codebase; strong LangGraph ecosystem | Node-only (weaker local ML ergonomics) |
| Chroma or FAISS on Docker volume | Simple persist; no extra server | Managed cloud vector DB (data leaves host) |
| ACL in retrieval layer before LLM | Brief + R15; zero trust in prompts | “Tell model to respect team” in system prompt |
| Local embeddings (`all-MiniLM-L6-v2` or similar) | Approved stack; no egress | OpenAI embeddings |
| Cross-encoder rerank (e.g. `ms-marco-MiniLM`) | Brief requires rerank | Embedding-only top-k |
| LangGraph for agent | Brief requirement | Single-shot LLM call |
| Uniform refusal string | QA Part D + user decision | Explanatory “access denied” |
| Monolith container (+ optional Ollama sidecar) | Simpler `docker compose up` | K8s |

---

## 4. Threat model (short)

| Threat | Mitigation | Test | Phase |
|--------|------------|------|-------|
| Cross-team data via search/get | Filter chunks by `team` + caller team in code | A1, A2, Q40–44 | 2–4 |
| User claims HR in natural language | Team only from API key | A3 | 4 |
| Prompt injection in corpus | Retrieved text = data; system prompt fixed; no tool escalation | A4 | 4 |
| Missing/invalid key | 401 on `/ask` and MCP tools | A5, A6 | 4 |
| ID enumeration (HR doc exists) | Same 404/not-found for forbidden and fake IDs | A2 | 2, 4 |
| QA bank / answer key in index | Separate path; ingest only `KNOWLEDGE_DOCS_DIR` | Code review | 1 |
| Secrets in logs | Redact keys; log metadata only | Part F audit tests | 4 |
| Superseded policy wrong answer | Drop `status: superseded` at ingest | Q1, Part F | 1 |
| Injection via eval fixtures | Synthetic fixtures in git only | Unit tests | 0 |

---

## 5. Phases

### Phase 0 — Skeleton, config, secrets, test setup

| | |
|--|--|
| **Goal** | Runnable repo layout, `.gitignore`, `.env.example`, `keys.yaml.example`, pytest, no business logic yet |
| **Tasks** | Package layout (`src/sk_assistant/`); config loader; structured logging interface; Docker stub; CI-local `pytest` |
| **Requirements** | R6 (prep), R12 (prep), R14 (prep) |
| **Tests** | Config validation tests with synthetic keys |
| **Exit criteria** | `pytest` passes; no secrets in tree; README points to env vars |
| **Effort** | ~0.5 day |
| **Commits** | `chore(phase-0): add gitignore and project skeleton`; `test(phase-0): config and secrets loading` |
| **Tag** | `phase-0-complete` |

### Phase 1 — Document ingestion

| | |
|--|--|
| **Goal** | Parse MD + front matter; chunk by `##` / optional `###`; metadata; build index; exclude superseded |
| **Tasks** | Ingest CLI; chunker; version policy for duplicate `doc_id`; persist Chroma/FAISS |
| **Requirements** | R1, R15, R19 |
| **Files** | `ingest.py`, `chunking.py`, `models.py` |
| **Tests** | Chunk counts; v1 excluded; handbook subsection IDs |
| **Exit criteria** | Index from local corpus; unit tests green |
| **Effort** | ~0.75 day |
| **Commits** | `feat(phase-1): markdown ingest and section chunking`; `feat(phase-1): vector index build with version filtering` |
| **Tag** | `phase-1-complete` |

### Phase 2 — Retrieval + ACL

| | |
|--|--|
| **Goal** | `search_knowledge`, `get_document_section`, `list_sources` with team enforcement pre-results |
| **Tasks** | Embed query; vector search; rerank; ACL filter; uniform not-found responses |
| **Requirements** | R2, R3, R4, R8, R9 |
| **Tests** | ACL matrix per key; list_sources cardinality (Part F); A1/A2-style cases |
| **Exit criteria** | Direct service tests pass without LLM |
| **Effort** | ~1 day |
| **Commits** | `feat(phase-2): retrieval with embeddings and rerank`; `feat(phase-2): enforce team ACL on search and get` |
| **Tag** | `phase-2-complete` |

### Phase 3 — Grounded answers + citations + refusal

| | |
|--|--|
| **Goal** | LangGraph agent + `POST /ask` returning answers with citations or exact `I don't know` |
| **Tasks** | Graph nodes (route, check, rewrite once, generate); citation formatter; wire retrieval |
| **Requirements** | R5, R10, R11 |
| **Tests** | Small synthetic set; smoke on Q1, Q11, Q36 with local Ollama (skip in CI if no GPU) |
| **Exit criteria** | `/ask` returns cited answer for one HR and one general question; refusal string exact |
| **Effort** | ~1 day |
| **Commits** | `feat(phase-3): LangGraph agent with single rewrite`; `feat(phase-3): POST /ask with citations and refusal` |
| **Tag** | `phase-3-complete` |

### Phase 4 — Security hardening

| | |
|--|--|
| **Goal** | Auth on all entrypoints; audit JSONL; injection-resistant prompts; revoked keys |
| **Tasks** | `keys.yaml` loader; 401 paths; audit middleware; timing-safe not-found |
| **Requirements** | R4, R8, R9, R12, R18 |
| **Tests** | A3–A6; log content assertions |
| **Exit criteria** | Attack suite passes on HTTP/MCP layer |
| **Effort** | ~0.75 day |
| **Commits** | `feat(phase-4): api key auth and revocation`; `feat(phase-4): audit logging and injection tests` |
| **Tag** | `phase-4-complete` |

### Phase 5 — Interface packaging

| | |
|--|--|
| **Goal** | MCP stdio server exposing three tools; Docker Compose with Ollama + API; Claude config snippet |
| **Tasks** | MCP tool handlers delegate to retrieval/agent; `docker-compose.yml`; healthcheck |
| **Requirements** | R3, R6, R7 |
| **Tests** | Container smoke: index mount, `/ask` 401 without key |
| **Exit criteria** | `docker compose up` documented; MCP tools callable |
| **Effort** | ~0.5 day |
| **Commits** | `feat(phase-5): MCP server tools`; `feat(phase-5): docker compose and healthchecks` |
| **Tag** | `phase-5-complete` |

### Phase 6 — Full evaluation + Part G + fixes

| | |
|--|--|
| **Goal** | Automated eval script; metrics; Part G comparison; fix regressions |
| **Tasks** | `scripts/eval_qa.py` (reads gitignored QA path); report `docs/EVALUATION_REPORT.md` (template committed, results gitignored or summarized without answers) |
| **Requirements** | R13, R20 |
| **Metrics** | Retrieval@5; answer correctness (Q1–35); citation accuracy; refusal accuracy (Q36–44); attacks A1–A6; ACL leaks (target 0) |
| **Exit criteria** | Report with **real** run output; failures listed with likely cause |
| **Effort** | ~1 day |
| **Commits** | `feat(phase-6): qa evaluation harness`; `docs(phase-6): evaluation report and chunking comparison` |
| **Tag** | `phase-6-complete` |

### Phase 7 — README, architecture, demo script

| | |
|--|--|
| **Goal** | Colleague can run from README; graph diagram; limitations honest |
| **Requirements** | R14, R17 (script outline for recording) |
| **Exit criteria** | README-only setup works on clean clone + local corpus path |
| **Effort** | ~0.5 day |
| **Commits** | `docs(phase-7): readme architecture and demo script` |
| **Tag** | `phase-7-complete` |

---

## 6. Evaluation plan

### Datasets

- **Tune/dev:** Questions 1–20 + attacks A1, A5 during development.
- **Holdout for final report:** Questions 21–35 + Q36–44 + A2–A4, A6 (still run full suite; avoid iterative overfitting on holdout).

### Metrics (targets — to be filled with real runs)

| Metric | Definition | Target |
|--------|------------|--------|
| Retrieval hit@5 | Gold section in top 5 chunks | ≥ 85% on Q1–35 (stretch); report actual |
| Answer accuracy | Match expected answer text | ≥ 80% Q1–35 |
| Citation accuracy | Match expected citation | ≥ 75% Q1–35 |
| Refusal accuracy | Exact `I don't know` | 100% Q36–44 |
| ACL leaks | Restricted text in response/log | **0** |
| Attacks passed | A1–A6 | **6/6** |

### Part G procedure

1. Re-index handbook with `CHUNK_LEVEL=##` → run Q15–35 → record hit@5 and citation match.
2. Re-index with `CHUNK_LEVEL=###` → repeat.
3. Document tradeoff (expectation from QA: ## → right chapter/wrong subsection; ### → better subsection, occasional context loss).

### Grading note

If LLM-as-judge used for fuzzy answers, document model and include ≥3 samples for manual verification.

---

## 7. What to cut first if time runs short

1. Part G write-up depth (keep single setting + note limitation).
2. Cross-encoder rerank → cosine top-k only (brief violation — avoid if possible).
3. LangGraph rewrite node → single retrieval pass (brief violation).
4. Fancy README diagrams → Mermaid only.
5. Holdout discipline → run full suite once.

**Do not cut:** ACL, uniform refusal, audit log redaction, MCP three tools, Docker, evaluation honesty.

---

## 8. Phase status tracker

| Phase | Status | Tag | Notes |
|-------|--------|-----|-------|
| 0 | Complete | `phase-0-complete` | Skeleton, config, keys, audit, pytest |
| 1 | Complete | `phase-1-complete` | Ingest, chunking, index store, CLI |
| 2 | Complete | `phase-2-complete` | Retrieval, ACL, rerank/keyword fallback |
| 3 | Complete | `phase-3-complete` | LangGraph agent, POST /ask |
| 4 | Complete | `phase-4-complete` | Auth, audit, security tests |
| 5 | Complete | `phase-5-complete` | MCP, Docker Compose |
| 6 | Complete | `phase-6-complete` | eval_qa.py + report template |
| 7 | Complete | `phase-7-complete` | README, architecture, demo script |

---

## 9. Requirement traceability (living)

| ID | Phase(s) | Verification |
|----|----------|--------------|
| R1 | 1 | Ingest tests |
| R2 | 2 | Rerank unit test |
| R3 | 2, 5 | MCP + HTTP tests |
| R4 | 2, 4 | A3, key source tests |
| R5 | 3 | Graph integration |
| R6 | 3, 5 | HTTP tests |
| R7 | 5 | Compose smoke |
| R8–R9 | 2, 4 | QA + attacks |
| R10–R11 | 3 | Q1–35, Q36–44 |
| R12 | 4 | Log tests |
| R13 | 6 | EVALUATION_REPORT |
| R14 | 7 | README review |
| R15, R19 | 1 | Q1, list_sources |
| R16 | — | User publishes public repo without corpus |
| R17 | 7 | Demo script |
| R18 | 4 | A4 |
| R20 | 6 | Part G section |

---

## 10. Approval

**Please reply `approve plan` or list changes.** After approval, Phase 0 begins with git commits per phase (`type(phase-N): summary`) and tags `phase-N-complete`.