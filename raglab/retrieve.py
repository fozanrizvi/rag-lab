"""WHY THIS FILE EXISTS

Most RAG hallucinations are retrieval failures in disguise — this file is
where you look FIRST when answers go wrong. If the right chunk isn't in the
top-k, no prompt can save you; the model literally never saw the answer.
The debug panel here is the single most important feature of the project:
it shows exactly what context the generator received, so you can tell a
retrieval failure (wrong/low-score chunks) apart from a generation failure
(right chunks, wrong answer).
"""

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from raglab import CHROMA_DIR, COLLECTION_NAME, EMBED_MODEL

console = Console()


def get_store() -> Chroma:
    """Open the existing Chroma collection (run `raglab ingest` first)."""
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    return Chroma(
        client=client,
        collection_name=COLLECTION_NAME,
        # The SAME embedding model as ingestion, always — query and chunks
        # must live in the same vector space or scores are garbage.
        embedding_function=OpenAIEmbeddings(model=EMBED_MODEL),
    )


def retrieve(question: str, k: int) -> list[tuple[Document, float]]:
    """Embed the question, return the k nearest chunks with similarity scores.

    Chroma returns cosine DISTANCE (0 = identical, lower = closer). We flip it
    to similarity = 1 - distance so higher = better, which is how every human
    reads a score. Rough intuition for this corpus: > 0.5 usually on-topic,
    < 0.3 usually noise — but thresholds are corpus-specific, never universal.
    """
    results = get_store().similarity_search_with_score(question, k=k)
    return [(doc, 1.0 - distance) for doc, distance in results]


def print_debug_panel(results: list[tuple[Document, float]]) -> None:
    """Show every retrieved chunk in full. This is the ground truth for what
    the LLM is about to see — read it BEFORE reading the model's answer."""
    console.print("\n[bold yellow]── RETRIEVAL DEBUG: context the model will receive ──[/bold yellow]")
    for rank, (doc, score) in enumerate(results, start=1):
        console.print(
            Panel(
                # Text() = no rich markup parsing; chunk text is data, and
                # anything in [brackets] would be eaten as a style tag.
                Text(doc.page_content),
                title=f"#{rank}  {doc.metadata['source']}  ·  similarity {score:.3f}",
                title_align="left",
                border_style="green" if score > 0.4 else "red",
            )
        )
