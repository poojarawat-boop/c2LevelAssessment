"""CLI entrypoints."""

from pathlib import Path

import typer

from sk_assistant.config import get_settings
from sk_assistant.index_store import ChunkIndex
from sk_assistant.ingest import build_chunks_from_dir

app = typer.Typer(help="Secure Knowledge Assistant CLI")


@app.command()
def version() -> None:
    """Print package version."""
    from sk_assistant import __version__

    typer.echo(__version__)


@app.command("build-index")
def build_index(
    docs_dir: Path | None = typer.Option(None, help="Corpus directory"),
    index_dir: Path | None = typer.Option(None, help="Index output directory"),
    chunk_level: str | None = typer.Option(None, help='## or "###"'),
    embed: bool = typer.Option(True, help="Build Chroma embeddings"),
) -> None:
    settings = get_settings()
    corpus = docs_dir or settings.knowledge_docs_dir
    out = index_dir or settings.index_dir
    level = chunk_level or settings.chunk_level

    documents, chunks = build_chunks_from_dir(corpus, chunk_level=level)
    store = ChunkIndex(out)
    store.save(documents, chunks)
    typer.echo(f"Indexed {len(documents)} documents, {len(chunks)} chunks at {out}")
    if embed:
        typer.echo("Building embeddings (first run may download models)...")
        store.rebuild_chroma(chunks, settings.embedding_model)
        typer.echo("Chroma index ready.")


def main() -> None:
    app()


if __name__ == "__main__":
    main()