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

The corpus deliberately has **no PTO policy**. Ask about it with the naive prompt:

```
raglab ask "How many PTO days do employees get per year?" --naive
```

**Observe:**
- The debug panel: retrieved chunks are about time-off *requests in Workday*, onboarding, expenses — plausible-looking neighbors, but none contains a PTO allowance. Scores are mediocre.
- The answer: the model states a specific PTO policy anyway (often "15–20 days" or similar). It sounds authoritative. It is invented.

**Lesson:** the debug panel is your proof of hallucination. The context demonstrably didn't contain the answer, so the answer came from parametric knowledge. Without the panel, this answer would look identical to a correct one — that's what makes this the worst failure mode.

---

## Experiment 3 — Fix it with grounding

Same question, grounded prompt (the default):

```
raglab ask "How many PTO days do employees get per year?" --grounded
```

**Observe:**
- Same retrieval, same mediocre chunks (compare the panels — identical context!).
- The answer is now exactly: *"I don't have that information in the provided documents."*

**Lesson:** grounding is a **generation-side** fix — permission to refuse plus citation forcing. It converts silent hallucination into honest refusal. But note what it did NOT do: retrieval is exactly as bad as in Experiment 2. Grounding can't make the right chunk appear; it can only stop the model from papering over its absence.

**Bonus:** try `raglab ask "What is the remote work policy?" --grounded`. The IT policy has a *Remote access* (VPN) section — a near-miss distractor. Watch whether the model correctly distinguishes "remote access rules exist" from "a remote work policy exists".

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

Note the retrieval hit-rate (expect high, ~100%) and that both unanswerable questions show REFUSED. Then break chunking and re-run:

```
raglab ingest --chunk-size 100 --chunk-overlap 0
raglab eval
```

**Observe:**
- The retrieval table degrades: hit-ranks worsen and some questions MISS entirely.
- The generation table degrades *as a consequence* — answers lose citations or go vague — even though the grounded prompt is byte-for-byte identical to the first run.

**Lesson:** retrieval hit-rate moved; the generation prompt didn't. You cannot fix a retrieval problem by prompt-engineering the generator — which is why you always eval the two stages separately, and always fix retrieval first.

```
raglab ingest    # leave the lab tidy
```
