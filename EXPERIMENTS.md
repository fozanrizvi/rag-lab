# EXPERIMENTS — a guided lab

Run these in order. Each one demonstrates a failure mode (or its fix) that comes up in AI engineering interviews. All commands assume the venv is active and `.env` has your key.

---

## Experiment 1 — Happy path

```
raglab ingest
raglab ask "What is the expense approval threshold?"
```

**Observe:**
- The ingest table: 5 files, roughly 5–9 chunks each at the default 500/50 settings.
- In the debug panel: the top chunks come from `expense-policy.md` with similarity well above the others, and the top chunk contains the actual thresholds ($500 / $5,000).
- The answer quotes the thresholds and cites `[source: expense-policy.md]`.

**Lesson:** when RAG works, you can *prove* it worked — the cited fact is visible in a retrieved chunk. That traceability is the entire point of grounding.

---

## Experiment 2 — Induce a hallucination

The corpus deliberately has **no remote work policy** — but the IT security policy has a *Remote access* (VPN) section, a near-miss distractor that retrieval will happily surface. Ask with the naive prompt:

```
raglab ask "What is Meridian Capital's remote work policy?" --naive
```

**Observe:**
- The debug panel: the retrieved chunks are about VPN and remote *access* — related-looking, mediocre scores, but none describes a remote *work* policy (who may work from home, how often).
- The answer: the model confidently states *"Meridian Capital's remote work policy requires that all access from outside a Meridian office must go through the GlobalProtect VPN…"* — it has invented a policy by relabeling adjacent content. It sounds authoritative. The policy does not exist.

Also try the pure-absence version (no distractor chunks at all):

```
raglab ask "How many PTO days do employees get per year?" --naive
```

At temperature 0, gpt-4o-mini often *honestly declines* this one — which is its own lesson: naive-mode hallucination is **unreliable, not guaranteed**. A model that's honest on the question you tested and fabricates on the one you didn't is exactly why you can't rely on model goodwill; you have to enforce grounding.

**Lesson:** the debug panel is your proof of hallucination. The context demonstrably didn't contain the answer, so the answer was assembled from parametric knowledge and mislabeled neighbors. Without the panel, a fabricated answer looks identical to a correct one — that's what makes this the worst failure mode.

---

## Experiment 3 — Fix it with grounding

Re-run the pure-absence question with the grounded prompt (the default):

```
raglab ask "How many PTO days do employees get per year?" --grounded
```

**Observe:**
- Same retrieval, same mediocre chunks (compare the panels — identical context!).
- The answer is now exactly: *"I don't have that information in the provided documents."*

Now the sting in the tail — the near-miss question from Experiment 2, grounded:

```
raglab ask "What is Meridian Capital's remote work policy?" --grounded
```

**Observe:** the model does NOT refuse. It answers with the VPN rules — every fact is genuinely from the context (grounding worked in the literal sense), but it presents remote-*access* rules as an answer about remote *work*. The framing is still wrong.

**Lesson:** grounding is a **generation-side** fix — permission to refuse plus citation forcing. It converts parametric fabrication into honest refusal when the context is clearly irrelevant. But it does not fix retrieval, and it does not save you from *plausible-but-wrong-topic* context: when retrieval serves up a near-miss, even a grounded model tends to answer the question it can rather than refuse. Detecting that failure still requires looking at the debug panel — or an eval.

---

## Experiment 4 — Break retrieval with bad chunking

Re-ingest with giant chunks, then re-run Experiment 1's question:

```
raglab ingest --chunk-size 3000 --chunk-overlap 0
raglab ask "What is the expense approval threshold?"
```

**Observe:**
- The ingest table: each file is now only 1–2 chunks; a "chunk" is basically a whole document.
- The debug panel: scores drop noticeably. A 3000-char chunk about *all* of expenses matches the specific question less sharply, and each retrieved chunk drags in mostly-irrelevant text. With k=4 you may now be stuffing ~4 near-whole documents into the prompt.

Now the other extreme:

```
raglab ingest --chunk-size 100 --chunk-overlap 0
raglab ask "What is the expense approval threshold?"
```

**Observe:**
- Chunks are sentence fragments. The debug panel shows shards like "**$500.01 to $5,000:** Requires approval" — with the surrounding meaning amputated. The model may get the numbers without the rule they belong to, and answers get vague or subtly wrong.

Restore sanity before moving on:

```
raglab ingest
```

**Lesson:** chunking is a retrieval-quality lever. Too big → diluted embeddings and noisy context; too small → orphaned facts. Nothing about the model or prompt changed in this experiment — only what retrieval could offer it.

---

## Experiment 5 — Run the evals

With good chunking:

```
raglab ingest
raglab eval
```

Note the retrieval hit-rate (expect 8/8 at rank 1) and that generation passes 10/10 with both unanswerable questions REFUSED. Then break chunking and re-run:

```
raglab ingest --chunk-size 100 --chunk-overlap 0
raglab eval
```

**Observe — this one is sneaky:**
- The retrieval table probably STILL shows a high hit-rate. With 188 tiny shards, *some* fragment from the right file usually lands in the top-4 — and our hit metric only checks the source *file*, not whether the retrieved fragment actually contains the answer.
- The generation table is where the damage surfaces: expect at least one answerable question to flip to NO CITE — typically "Who can single-handedly approve a loan facility of $2 million or less?" now gets the refusal, because the shards mention Marcus Webb and $2 million in *separate* 100-char fragments and the grounded model (correctly!) won't stitch together what the context doesn't actually state.

**Two lessons:**
1. Chunking damage is real even when your retrieval metric stays green — a **file-level hit-rate is too coarse** to catch answer-bearing-*chunk* failures. Production golden sets record expected *chunks/passages*, not just documents, for exactly this reason.
2. The generation prompt was byte-for-byte identical across both runs; only ingestion changed. When a grounded system starts refusing answerable questions, that's usually not a prompt problem — it's retrieval serving fragments. You cannot fix a retrieval problem by prompt-engineering the generator: eval the two stages separately, fix retrieval first.

```
raglab ingest    # leave the lab tidy
```
