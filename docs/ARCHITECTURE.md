# Architecture

```mermaid
flowchart LR
  subgraph entry [Entrypoints]
    HTTP[POST /ask + /tools/*]
    MCP[MCP stdio tools]
  end
  subgraph core [Core]
    Auth[KeyRegistry ACL team]
    Ret[RetrievalService]
    Agent[LangGraph KnowledgeAgent]
    LLM[Ollama]
  end
  subgraph data [Data]
    Corpus[(Markdown corpus)]
    Index[(chunks.jsonl + Chroma)]
    Audit[(audit.jsonl)]
  end
  HTTP --> Auth
  MCP --> Auth
  HTTP --> Agent
  Agent --> Ret
  Agent --> LLM
  HTTP --> Ret
  MCP --> Ret
  Ret --> Index
  Corpus --> Index
  Auth --> Audit
  Ret --> Audit
```

## Access control

- API key maps to `hr`, `finance`, or `general`.
- Filters apply in `RetrievalService` before results are returned.
- Forbidden and missing resources both return `No matching content was found.`

## Agent graph

1. `retrieve` — search with current query  
2. `check` — if empty/low score and no rewrite yet → rewrite; else answer  
3. `rewrite` — one LLM rewrite, then back to retrieve  
4. `answer` — grounded generation with citations, or exact `I don't know`