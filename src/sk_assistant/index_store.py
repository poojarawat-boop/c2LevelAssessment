"""Persist chunks and embeddings in Chroma."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

from sk_assistant.models import DocumentMeta, SectionChunk


def _doc_to_json(doc: DocumentMeta) -> dict:
    data = asdict(doc)
    if isinstance(data.get("doc_date"), date):
        data["doc_date"] = data["doc_date"].isoformat()
    return data


def _doc_from_json(data: dict) -> DocumentMeta:
    raw_date = data.get("doc_date")
    parsed = date.fromisoformat(raw_date) if raw_date else None
    return DocumentMeta(
        path=data["path"],
        title=data["title"],
        doc_id=data["doc_id"],
        team=data["team"],
        doc_date=parsed,
        version=data["version"],
        status=data["status"],
        searchable=data["searchable"],
    )


class ChunkIndex:
    """File-backed chunk store with optional Chroma embeddings."""

    def __init__(self, index_dir: Path) -> None:
        self.index_dir = index_dir
        self.chunks_path = index_dir / "chunks.jsonl"
        self.meta_path = index_dir / "documents.json"
        self._chroma = None
        self._collection = None

    def save(self, documents: list[DocumentMeta], chunks: list[SectionChunk]) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.meta_path.write_text(
            json.dumps([_doc_to_json(doc) for doc in documents], indent=2),
            encoding="utf-8",
        )
        with self.chunks_path.open("w", encoding="utf-8") as handle:
            for chunk in chunks:
                handle.write(json.dumps(chunk.__dict__, ensure_ascii=False) + "\n")

    def load_chunks(self) -> list[SectionChunk]:
        if not self.chunks_path.is_file():
            return []
        chunks: list[SectionChunk] = []
        for line in self.chunks_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            data = json.loads(line)
            chunks.append(SectionChunk(**data))
        return chunks

    def load_documents(self) -> list[DocumentMeta]:
        if not self.meta_path.is_file():
            return []
        raw = json.loads(self.meta_path.read_text(encoding="utf-8"))
        return [_doc_from_json(item) for item in raw]

    def ensure_chroma(self, embedding_model: str) -> None:
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        chroma_path = self.index_dir / "chroma"
        chroma_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(chroma_path))
        embed_fn = SentenceTransformerEmbeddingFunction(model_name=embedding_model)
        self._chroma = client
        self._collection = client.get_or_create_collection(
            name="knowledge",
            embedding_function=embed_fn,
        )

    def rebuild_chroma(self, chunks: list[SectionChunk], embedding_model: str) -> None:
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        chroma_path = self.index_dir / "chroma"
        chroma_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(chroma_path))
        try:
            client.delete_collection("knowledge")
        except Exception:
            pass
        embed_fn = SentenceTransformerEmbeddingFunction(model_name=embedding_model)
        collection = client.create_collection(name="knowledge", embedding_function=embed_fn)
        if not chunks:
            self._collection = collection
            return
        collection.add(
            ids=[c.chunk_id for c in chunks],
            documents=[c.text for c in chunks],
            metadatas=[
                {
                    "doc_id": c.doc_id,
                    "title": c.title,
                    "team": c.team,
                    "section_heading": c.section_heading,
                    "section_slug": c.section_slug,
                    "subsection_ref": c.subsection_ref or "",
                    "citation_label": c.citation_label,
                    "version": c.version,
                }
                for c in chunks
            ],
        )
        self._chroma = client
        self._collection = collection

    @property
    def collection(self):
        if self._collection is None:
            raise RuntimeError("Chroma collection not initialized; run index build first")
        return self._collection