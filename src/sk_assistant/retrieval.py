"""Search, rerank, and ACL-filtered retrieval."""

from __future__ import annotations

import re
from dataclasses import dataclass
from sk_assistant.acl import caller_may_access_doc
from sk_assistant.chunking import slugify
from sk_assistant.index_store import ChunkIndex
from sk_assistant.messages import NOT_FOUND_MESSAGE
from sk_assistant.citations import chunk_to_citation, section_title_clean
from sk_assistant.models import DocumentMeta, SectionChunk


@dataclass(frozen=True)
class SearchHit:
    chunk: SectionChunk
    score: float


@dataclass(frozen=True)
class SourceSummary:
    doc_id: str
    title: str
    team: str
    version: str


class RetrievalService:
    """ACL-enforced retrieval over an on-disk index."""

    def __init__(self, index: ChunkIndex, embedding_model: str, rerank_model: str) -> None:
        self._index = index
        self._embedding_model = embedding_model
        self._rerank_model = rerank_model
        self._chunks: list[SectionChunk] | None = None
        self._documents: list[DocumentMeta] | None = None
        self._reranker = None

    def _ensure_loaded(self) -> None:
        if self._chunks is None:
            self._chunks = self._index.load_chunks()
        if self._documents is None:
            self._documents = self._index.load_documents()

    def list_sources(self, caller_team: str) -> list[SourceSummary]:
        self._ensure_loaded()
        assert self._documents is not None
        visible = [
            d
            for d in self._documents
            if caller_may_access_doc(caller_team, d.team)
        ]
        visible.sort(key=lambda d: d.title.lower())
        return [
            SourceSummary(doc_id=d.doc_id, title=d.title, team=d.team, version=d.version)
            for d in visible
        ]

    def document_meta(self, doc_id: str) -> DocumentMeta | None:
        self._ensure_loaded()
        assert self._documents is not None
        for doc in self._documents:
            if doc.doc_id == doc_id:
                return doc
        return None

    def citation_for_chunk(self, chunk: SectionChunk) -> dict:
        return chunk_to_citation(chunk, self.document_meta(chunk.doc_id))

    def list_source_catalog(self, caller_team: str) -> list[dict]:
        """Documents visible to team with section index (for list_sources / demo)."""
        self._ensure_loaded()
        assert self._chunks is not None
        summaries = self.list_sources(caller_team)
        seen: dict[str, set[str]] = {}
        section_map: dict[str, list[dict]] = {}
        for chunk in self._chunks:
            if not caller_may_access_doc(caller_team, chunk.team):
                continue
            seen.setdefault(chunk.doc_id, set())
            if chunk.section_slug in seen[chunk.doc_id]:
                continue
            seen[chunk.doc_id].add(chunk.section_slug)
            section_map.setdefault(chunk.doc_id, []).append(
                {
                    "section_id": chunk.section_slug,
                    "section_title": section_title_clean(chunk.section_heading),
                }
            )
        catalog: list[dict] = []
        for summary in summaries:
            doc = self.document_meta(summary.doc_id)
            sections = sorted(
                section_map.get(summary.doc_id, []),
                key=lambda item: item["section_id"],
            )
            catalog.append(
                {
                    "doc_id": summary.doc_id,
                    "title": summary.title,
                    "version": summary.version,
                    "date": doc.doc_date.isoformat() if doc and doc.doc_date else None,
                    "sections": sections,
                }
            )
        return catalog

    def get_document_section(
        self,
        caller_team: str,
        doc_id: str,
        section_slug: str,
    ) -> str:
        """Return section text or uniform not-found (no existence leak)."""
        self._ensure_loaded()
        assert self._chunks is not None
        target_slug = slugify(section_slug)

        for chunk in self._chunks:
            if chunk.doc_id != doc_id:
                continue
            if not caller_may_access_doc(caller_team, chunk.team):
                continue
            if chunk.section_slug == target_slug:
                return chunk.text
        return NOT_FOUND_MESSAGE

    def search_knowledge(
        self,
        caller_team: str,
        query: str,
        limit: int = 5,
    ) -> list[SearchHit]:
        self._ensure_loaded()
        assert self._chunks is not None
        candidate_ids = {
            c.chunk_id
            for c in self._chunks
            if caller_may_access_doc(caller_team, c.team)
        }
        if not candidate_ids:
            return []

        chroma_hits = self._chroma_search(query, candidate_ids, fetch_k=max(limit * 4, 20))
        if not chroma_hits:
            chroma_hits = self._keyword_search(query, candidate_ids, fetch_k=max(limit * 4, 20))

        reranked = self._rerank(query, chroma_hits)
        return reranked[:limit]

    def _chroma_search(
        self,
        query: str,
        allowed_ids: set[str],
        fetch_k: int,
    ) -> list[SearchHit]:
        chroma_dir = self._index.index_dir / "chroma"
        if not chroma_dir.is_dir():
            return []
        try:
            self._index.ensure_chroma(self._embedding_model)
            result = self._index.collection.query(
                query_texts=[query],
                n_results=min(fetch_k, max(len(allowed_ids), 1)),
            )
        except Exception:
            return []

        hits: list[SearchHit] = []
        ids = (result.get("ids") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        chunk_map = {c.chunk_id: c for c in self._chunks or []}
        for chunk_id, dist in zip(ids, distances):
            if chunk_id not in allowed_ids:
                continue
            chunk = chunk_map.get(chunk_id)
            if chunk is None:
                continue
            score = 1.0 / (1.0 + float(dist))
            hits.append(SearchHit(chunk=chunk, score=score))
        return hits

    def _keyword_search(
        self,
        query: str,
        allowed_ids: set[str],
        fetch_k: int,
    ) -> list[SearchHit]:
        assert self._chunks is not None
        terms = _tokenize(query)
        if not terms:
            return []
        query_lower = query.lower()
        scored: list[SearchHit] = []
        for chunk in self._chunks:
            if chunk.chunk_id not in allowed_ids:
                continue
            text_terms = _tokenize(chunk.text)
            if not text_terms:
                continue
            overlap = sum(text_terms.count(t) for t in terms)
            if overlap == 0:
                continue
            # Normalize by chunk size so huge FAQ sections do not always win.
            score = overlap / (len(text_terms) ** 0.5)
            heading_terms = set(_tokenize(chunk.section_heading))
            score += 4.0 * sum(1 for t in terms if t in heading_terms)
            for idx in range(len(terms) - 1):
                phrase = f"{terms[idx]} {terms[idx + 1]}"
                if len(phrase) > 5 and phrase in query_lower and phrase in chunk.text.lower():
                    score += 6.0
            scored.append(SearchHit(chunk=chunk, score=score))
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:fetch_k]

    def _rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        if len(hits) <= 1:
            return hits
        # Keyword-only indexes (--no-embed): skip cross-encoder download.
        if not (self._index.index_dir / "chroma").is_dir():
            return sorted(hits, key=lambda h: h.score, reverse=True)
        try:
            if self._reranker is None:
                from sentence_transformers import CrossEncoder

                self._reranker = CrossEncoder(self._rerank_model)
            pairs = [(query, h.chunk.text[:1500]) for h in hits]
            scores = self._reranker.predict(pairs)
            combined = [
                SearchHit(chunk=h.chunk, score=float(s))
                for h, s in zip(hits, scores)
            ]
            combined.sort(key=lambda x: x.score, reverse=True)
            return combined
        except Exception:
            return sorted(hits, key=lambda h: h.score, reverse=True)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())