"""WHY THIS FILE EXISTS

Rule zero of RAG: evaluate retrieval SEPARATELY from generation. If the right
chunk isn't in the top-k (retrieval eval, no LLM involved, costs nothing),
then no prompt engineering will fix your answers — you'd be tuning the wrong
stage. Interview insight: "our RAG bot gives wrong answers" is two different
bugs with two different fixes, and this file is how you tell them apart.
Retrieval hit-rate moves with chunking/embedding changes; refusal accuracy
moves with the generation prompt. Watch them move independently.
"""

import json

from rich.console import Console
from rich.table import Table
from rich.text import Text

from raglab import GOLDEN_SET, REFUSAL
from raglab.generate import answer
from raglab.retrieve import retrieve

console = Console()


def load_golden_set() -> list[dict]:
    return json.loads(GOLDEN_SET.read_text(encoding="utf-8"))["questions"]


def eval_retrieval(questions: list[dict], k: int) -> None:
    """Stage 1: is the right chunk even in the top-k? No LLM involved —
    this only calls the embedding model, so it's fast and near-free."""
    answerable = [q for q in questions if q["answerable"]]
    table = Table(title=f"1/2 — RETRIEVAL EVAL (hit@{k}, no LLM)")
    table.add_column("Question", max_width=45)
    table.add_column("Expected source", style="cyan")
    table.add_column("Hit rank", justify="center")
    table.add_column("Result", justify="center")

    hits = 0
    for q in answerable:
        results = retrieve(q["question"], k=k)
        sources = [doc.metadata["source"] for doc, _ in results]
        # Hit = expected file appears anywhere in top-k. Rank tells you more:
        # rank 1 is comfortable, rank k means one worse setting away from a miss.
        rank = sources.index(q["expected_source"]) + 1 if q["expected_source"] in sources else None
        if rank:
            hits += 1
        table.add_row(
            q["question"],
            q["expected_source"],
            str(rank) if rank else "—",
            "[green]HIT[/green]" if rank else "[red]MISS[/red]",
        )

    console.print(table)
    rate = hits / len(answerable)
    console.print(f"Retrieval hit-rate: [bold]{hits}/{len(answerable)} = {rate:.0%}[/bold]")
    console.print("[dim]This number is the ceiling for generation quality — the model cannot cite a chunk it never saw.[/dim]\n")


def eval_generation(questions: list[dict], k: int) -> None:
    """Stage 2: run grounded generation. For answerable questions, check the
    expected source is cited; for unanswerable ones, check the model refused
    instead of hallucinating. Refusal accuracy should be 100% — one fabricated
    answer to an unanswerable question is a launch blocker in client work."""
    table = Table(title=f"2/2 — GENERATION EVAL (grounded mode, k={k})")
    table.add_column("Question", max_width=38)
    table.add_column("Expected", max_width=32)
    table.add_column("Model answer", max_width=45)
    table.add_column("Result", justify="center")

    passed = 0
    for q in questions:
        results = retrieve(q["question"], k=k)
        model_answer = answer(q["question"], results, grounded=True)

        if q["answerable"]:
            # Cheap proxy check: did it cite the right file? Substring checks
            # can't judge correctness — eyeball the two answer columns for that.
            ok = q["expected_source"] in model_answer
            label = "[green]CITED[/green]" if ok else "[red]NO CITE[/red]"
        else:
            ok = REFUSAL.lower() in model_answer.lower()
            label = "[green]REFUSED[/green]" if ok else "[red]HALLUCINATED[/red]"
        if ok:
            passed += 1
        # Text() keeps rich from parsing [source: ...] citations as markup.
        table.add_row(q["question"], q["expected_answer"], Text(model_answer), label)

    console.print(table)
    console.print(f"Generation checks passed: [bold]{passed}/{len(questions)}[/bold]")


def run_eval(k: int) -> None:
    questions = load_golden_set()
    # Retrieval first, on purpose: if hit-rate is low, the generation numbers
    # below are measuring a doomed pipeline and prompt changes won't help.
    eval_retrieval(questions, k)
    eval_generation(questions, k)
