"""WHY THIS FILE EXISTS

Thin wiring only — every RAG concept lives in the module named after it
(ingest / retrieve / generate / evaluate). If you're tracing how a question
becomes an answer, start at the `ask` command below: it IS the pipeline,
written as three visible steps instead of one opaque chain call.
"""

import os
import sys

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from raglab import ROOT

app = typer.Typer(help="rag-lab: a small RAG pipeline you can watch working.")
console = Console()


@app.callback()
def check_api_key() -> None:
    """Runs before every command: fail fast at the boundary if the key is missing."""
    load_dotenv(ROOT / ".env")
    if not os.environ.get("OPENAI_API_KEY"):
        console.print("[red]OPENAI_API_KEY not set. Copy .env.example to .env and add your key.[/red]")
        sys.exit(1)


@app.command()
def ingest(
    chunk_size: int = typer.Option(500, help="Characters per chunk. Try 3000 or 100 to break retrieval."),
    chunk_overlap: int = typer.Option(50, help="Characters shared between neighboring chunks."),
) -> None:
    """Load corpus/, chunk, embed, and store in Chroma (wipes previous collection)."""
    from raglab.ingest import ingest as run_ingest  # deferred: imports are slow

    run_ingest(chunk_size, chunk_overlap)


@app.command()
def ask(
    question: str,
    k: int = typer.Option(4, help="Number of chunks to retrieve."),
    grounded: bool = typer.Option(True, "--grounded/--naive", help="Grounded prompt vs bare context+question."),
    debug: bool = typer.Option(True, "--debug/--no-debug", help="Show retrieved chunks before the answer."),
) -> None:
    """Ask a question: retrieve top-k chunks, then generate an answer from them."""
    from raglab.generate import answer
    from raglab.retrieve import print_debug_panel, retrieve

    # The pipeline, in the open: retrieve → (inspect) → generate.
    results = retrieve(question, k=k)
    if debug:
        print_debug_panel(results)

    mode = "GROUNDED" if grounded else "NAIVE"
    console.print(f"\n[bold]Mode:[/bold] {mode}")
    # Text() disables rich markup parsing: citations like [source: file.md]
    # look exactly like rich style tags and would be silently swallowed.
    console.print(Panel(Text(answer(question, results, grounded=grounded)), title="Answer", border_style="blue"))


@app.command("eval")
def eval_cmd(
    k: int = typer.Option(4, help="Top-k used for both retrieval and generation eval."),
) -> None:
    """Run the golden set: retrieval eval first (no LLM), then generation eval."""
    from raglab.evaluate import run_eval

    run_eval(k)


if __name__ == "__main__":
    app()
