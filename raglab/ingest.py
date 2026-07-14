"""WHY THIS FILE EXISTS

Ingestion is where most RAG quality is won or lost, before any model runs.
The decisions made here — chunk size, overlap, what metadata travels with
each chunk — set a hard ceiling on retrieval quality. Interview insight:
"garbage chunks in, garbage answers out" — you cannot prompt-engineer your
way out of chunks that split an answer in half. That's why chunk size and
overlap are CLI flags: so you can break this stage on purpose and watch
retrieval degrade while everything downstream stays identical.
"""

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from rich.console import Console
from rich.table import Table

from raglab import CHROMA_DIR, COLLECTION_NAME, CORPUS_DIR, EMBED_MODEL

console = Console()


def load_corpus() -> list[Document]:
    """Read every markdown file in corpus/ into one LangChain Document each.

    We keep only the filename as metadata — it rides along with every chunk
    and is what the debug panel, citations, and retrieval eval all key on.
    """
    docs = []
    for path in sorted(CORPUS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        docs.append(Document(page_content=text, metadata={"source": path.name}))
    return docs


def ingest(chunk_size: int, chunk_overlap: int) -> None:
    docs = load_corpus()

    # RecursiveCharacterTextSplitter tries separators in order ("\n\n", "\n",
    # " ", "") — so it prefers breaking at paragraphs over mid-sentence.
    # Overlap exists so a fact sitting at a chunk boundary appears whole in at
    # least one chunk; with overlap=0 a threshold like "over $5,000" can get
    # severed from the sentence that gives it meaning.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )
    chunks = splitter.split_documents(docs)

    # Wipe and rebuild: mixing chunks from different chunking runs (or
    # different embedding models) in one collection makes scores meaningless.
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass  # first run - collection doesn't exist yet, nothing to wipe

    Chroma.from_documents(
        documents=chunks,
        embedding=OpenAIEmbeddings(model=EMBED_MODEL),
        client=client,
        collection_name=COLLECTION_NAME,
        # Cosine distance instead of Chroma's default (squared L2): with
        # normalized embeddings it measures direction ("what is this about"),
        # not magnitude, and gives scores humans can read as similarity.
        collection_metadata={"hnsw:space": "cosine"},
    )

    # --- Observability: show what actually got stored ---------------------
    table = Table(title=f"Ingested (chunk_size={chunk_size}, overlap={chunk_overlap})")
    table.add_column("File", style="cyan")
    table.add_column("Chunks", justify="right")
    for doc in docs:
        n = sum(1 for c in chunks if c.metadata["source"] == doc.metadata["source"])
        table.add_row(doc.metadata["source"], str(n))
    table.add_row("[bold]TOTAL[/bold]", f"[bold]{len(chunks)}[/bold]")
    console.print(table)

    console.print("\n[bold]Sample chunks (what the embedder actually sees):[/bold]")
    for c in chunks[:3]:
        preview = c.page_content[:100].replace("\n", " ")
        console.print(f"  [cyan]{c.metadata['source']}[/cyan] · {len(c.page_content)} chars")
        console.print(f"    [dim]{preview}...[/dim]")
