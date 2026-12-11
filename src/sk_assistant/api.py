"""FastAPI HTTP API."""

from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from sk_assistant.app_context import get_agent, get_audit_logger, get_key_registry, get_retrieval_service
from sk_assistant.citations import mcp_search_result
from sk_assistant.constants import REFUSAL_TEXT
from sk_assistant.keys import KeyAuthError, KeyRegistry
from sk_assistant.messages import NOT_FOUND_MESSAGE

app = FastAPI(title="Secure Knowledge Assistant", version="0.1.0")


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


class AskResponse(BaseModel):
    answer: str
    answerable: bool = False
    citations: list[dict[str, Any]] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)
    mcp_format: bool = Field(default=False)


def resolve_team(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    registry: KeyRegistry = Depends(get_key_registry),
) -> str:
    try:
        return registry.resolve_team(x_api_key)
    except KeyAuthError as exc:
        raise HTTPException(status_code=401, detail="Unauthorized") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


def _is_catalog_question(question: str) -> bool:
    text = question.lower()
    patterns = (
        "what documents can i search",
        "which documents can i search",
        "what documents are available",
        "what can i search",
        "what sources",
        "which sources",
    )
    return any(p in text for p in patterns)


@app.post("/ask", response_model=AskResponse)
def ask(
    body: AskRequest,
    team: str = Depends(resolve_team),
) -> AskResponse:
    audit = get_audit_logger()
    retrieval = get_retrieval_service()
    try:
        if _is_catalog_question(body.question):
            catalog = retrieval.list_source_catalog(team)
            listing = "; ".join(f"{item['title']} (v{item['version']})" for item in catalog)
            answer = f"You can search these documents: {listing}."
            audit.log_call(
                team=team,
                tool="ask",
                query=body.question,
                outcome="catalog",
                extra={"count": len(catalog)},
            )
            return AskResponse(answer=answer, answerable=False, citations=[])

        agent = get_agent()
        result = agent.ask(team, body.question)
        audit.log_call(
            team=team,
            tool="ask",
            query=body.question,
            outcome="answered" if result.answerable else "refused",
            extra={"citations": result.structured_citations},
        )
        return AskResponse(
            answer=result.answer,
            answerable=result.answerable,
            citations=result.structured_citations,
        )
    except Exception:
        audit.log_call(team=team, tool="ask", query=body.question, outcome="error")
        raise


@app.post("/tools/search_knowledge")
def search_knowledge(
    body: SearchRequest,
    team: str = Depends(resolve_team),
) -> dict[str, Any]:
    audit = get_audit_logger()
    retrieval = get_retrieval_service()
    hits = retrieval.search_knowledge(team, body.query, limit=body.limit)
    audit.log_call(
        team=team,
        tool="search_knowledge",
        query=body.query,
        outcome="success",
        extra={"count": len(hits)},
    )
    if body.mcp_format:
        results = [
            mcp_search_result(
                h.chunk,
                retrieval.document_meta(h.chunk.doc_id),
            )
            for h in hits
        ]
        return {"found": bool(results), "message": None, "results": results}

    return {
        "results": [
            {
                "doc_id": h.chunk.doc_id,
                "title": h.chunk.title,
                "section": h.chunk.section_heading,
                "section_slug": h.chunk.section_slug,
                "citation_label": h.chunk.citation_label,
                "score": h.score,
                "excerpt": h.chunk.text[:500],
            }
            for h in hits
        ]
    }


def _list_sources_response(team: str) -> dict[str, Any]:
    audit = get_audit_logger()
    retrieval = get_retrieval_service()
    catalog = retrieval.list_source_catalog(team)
    audit.log_call(team=team, tool="list_sources", query="", outcome="success")
    return {"sources": catalog}


@app.get("/sources")
def sources(team: str = Depends(resolve_team)) -> dict[str, Any]:
    return _list_sources_response(team)


@app.get("/tools/list_sources")
def list_sources(team: str = Depends(resolve_team)) -> dict[str, Any]:
    return _list_sources_response(team)


class GetSectionRequest(BaseModel):
    doc_id: str
    section_slug: str


@app.post("/tools/get_document_section")
def get_document_section(
    body: GetSectionRequest,
    team: str = Depends(resolve_team),
) -> dict[str, str]:
    audit = get_audit_logger()
    retrieval = get_retrieval_service()
    text = retrieval.get_document_section(team, body.doc_id, body.section_slug)
    found = text != NOT_FOUND_MESSAGE
    audit.log_call(
        team=team,
        tool="get_document_section",
        query=f"{body.doc_id}/{body.section_slug}",
        outcome="found" if found else "not_found",
    )
    if not found:
        return {"content": NOT_FOUND_MESSAGE}
    return {"content": text}