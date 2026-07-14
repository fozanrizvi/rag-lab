# rag-lab

A deliberately small RAG pipeline built for **learning, not production**. Every stage is visible: you can see the chunks, the similarity scores, the exact context the model received, and separate eval numbers for retrieval vs generation. Use it to physically observe chunking effects, grounding, hallucination, and the difference between retrieval failures and generation failures. Start with [EXPERIMENTS.md](EXPERIMENTS.md).

## Setup

```powershell
cd rag-lab
python -m venv venv
venv\Scripts\activate          # PowerShell; on bash: source venv/Scripts/activate
pip install -r requirements.txt
pip install -e .               # gives you the `raglab` command
copy .env.example .env         # then put your OpenAI key in .env
```

Smoke test:

```powershell
raglab ingest
raglab ask "What is the expense approval threshold?"
```

## Architecture

Documents in `corpus/` are split into overlapping chunks (`RecursiveCharacterTextSplitter`), embedded with OpenAI `text-embedding-3-small`, and stored in a local persistent ChromaDB collection (`./chroma_db/`, cosine space). At question time the query is embedded with the same model, the top-k nearest chunks are fetched with similarity scores, and shown in a debug panel before anything is generated. The chunks are assembled into a prompt — either *grounded* (answer only from context, cite `[source: filename]`, refuse when the context lacks the answer) or *naive* (bare context + question, no rules) — and sent to `gpt-4o-mini` at temperature 0. `raglab eval` runs a golden set through two separate checks: retrieval hit-rate (no LLM) and generation citation/refusal accuracy, so you always know which stage broke.

```
 corpus/*.md
     │
     ▼
 ┌─────────┐   ┌──────────┐   ┌────────────┐
 │ chunker │──▶│ embedder │──▶│   Chroma   │        (raglab ingest)
 └─────────┘   └──────────┘   │ ./chroma_db│
                              └─────┬──────┘
                                    │ top-k + scores
 "question" ──▶ embedder ──▶  ┌─────▼──────┐
                              │ retriever  │──▶ debug panel (chunks + scores)
                              └─────┬──────┘
                                    ▼
                          ┌──────────────────┐   ┌─────────────┐
                          │ prompt assembly  │──▶│ gpt-4o-mini │──▶ answer + [source: file] citations
                          │ grounded │ naive │   └─────────────┘
                          └──────────────────┘      (raglab ask)
```

## Commands

| Command | What it does |
|---|---|
| `raglab ingest [--chunk-size 500] [--chunk-overlap 50]` | Wipe + rebuild the vector store; prints chunk counts and sample chunks |
| `raglab ask "…" [--k 4] [--grounded/--naive] [--debug/--no-debug]` | Retrieve, show the debug panel, generate |
| `raglab eval [--k 4]` | Golden-set eval: retrieval table first, then generation table |

## Corpus

Five markdown policies for a fictional private credit firm, **Meridian Capital**: expenses, loan approval, IT security, onboarding, quarterly reporting. Topics like PTO and remote work are deliberately absent so you can ask unanswerable questions and watch what each prompt mode does.
