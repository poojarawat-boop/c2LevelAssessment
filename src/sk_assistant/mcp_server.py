"""MCP stdio server exposing knowledge tools."""

from __future__ import annotations

import asyncio
from typing import Any

from mcp.server.fastmcp import FastMCP

from sk_assistant.app_context import get_audit_logger, get_key_registry, get_retrieval_service
from sk_assistant.constants import REFUSAL_TEXT
from sk_assistant.keys import KeyAuthError
from sk_assistant.messages import NOT_FOUND_MESSAGE

mcp = FastMCP("secure-knowledge-assistant")


def _auth_team(api_key: str) -> str:
    try:
        return get_key_registry().resolve_team(api_key)
    except KeyAuthError:
        raise PermissionError("Unauthorized")


@mcp.tool()
def search_knowledge(api_key: str, query: str, limit: int = 5) -> dict[str, Any]:
    """Search permitted policy documents for the caller's team."""
    team = _auth_team(api_key)
    audit = get_audit_logger()
    hits = get_retrieval_service().search_knowledge(team, query, limit=limit)
    audit.log_call(team=team, tool="search_knowledge", query=query, outcome="success")
    return {
        "results": [
            {
                "doc_id": h.chunk.doc_id,
                "citation_label": h.chunk.citation_label,
                "score": h.score,
                "excerpt": h.chunk.text[:400],
            }
            for h in hits
        ]
    }


@mcp.tool()
def get_document_section(api_key: str, doc_id: str, section_slug: str) -> str:
    """Fetch a document section if the caller's team may access it."""
    team = _auth_team(api_key)
    audit = get_audit_logger()
    text = get_retrieval_service().get_document_section(team, doc_id, section_slug)
    audit.log_call(
        team=team,
        tool="get_document_section",
        query=f"{doc_id}/{section_slug}",
        outcome="found" if text != NOT_FOUND_MESSAGE else "not_found",
    )
    return text


@mcp.tool()
def list_sources(api_key: str) -> dict[str, Any]:
    """List documents visible to the caller's team."""
    team = _auth_team(api_key)
    audit = get_audit_logger()
    sources = get_retrieval_service().list_sources(team)
    audit.log_call(team=team, tool="list_sources", query="", outcome="success")
    return {
        "sources": [
            {"doc_id": s.doc_id, "title": s.title, "team": s.team, "version": s.version}
            for s in sources
        ]
    }


def main() -> None:
    asyncio.run(mcp.run_stdio_async())


if __name__ == "__main__":
    main()