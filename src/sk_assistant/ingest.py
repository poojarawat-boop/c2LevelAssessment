"""Load corpus from disk and build chunk list."""

from pathlib import Path

from sk_assistant.chunking import chunk_document, load_document_meta, select_searchable_documents
from sk_assistant.models import DocumentMeta, SectionChunk


def discover_markdown_files(docs_dir: Path) -> list[Path]:
    if not docs_dir.is_dir():
        raise FileNotFoundError(f"Corpus directory not found: {docs_dir}")
    return sorted(docs_dir.glob("*.md"))


def build_chunks_from_dir(
    docs_dir: Path,
    chunk_level: str = "##",
) -> tuple[list[DocumentMeta], list[SectionChunk]]:
    paths = discover_markdown_files(docs_dir)
    all_metas = [load_document_meta(p) for p in paths]
    documents = select_searchable_documents(all_metas)
    allowed_paths = {d.path for d in documents}
    chunks: list[SectionChunk] = []
    for path in paths:
        if str(path) not in allowed_paths:
            continue
        chunks.extend(chunk_document(path, chunk_level=chunk_level))
    return documents, chunks