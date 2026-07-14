"""WHY THIS FILE EXISTS

Generation is where retrieval quality gets converted into — or squandered as —
answer quality. The two prompts below are the whole lesson: the ONLY
difference between "confident hallucination" and "grounded answer or honest
refusal" is behavioral instructions. Interview insight: refusal permission is
load-bearing. Without an explicit exact phrase the model is ALLOWED to say,
it will answer from parametric memory when retrieval fails — the worst
failure mode, because it looks right.
"""

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from raglab import CHAT_MODEL, REFUSAL

# Grounded mode: hard grounding rule, citation forcing, explicit refusal
# permission. Citations do double duty — users can verify, AND a claim with
# no citable source becomes awkward for the model to make.
GROUNDED_SYSTEM = f"""You answer questions using ONLY the provided context. Rules:
- If the context does not contain the answer, reply exactly: "{REFUSAL}" Do not answer from general knowledge.
- Cite the source file for every claim, in the form [source: filename].
- Quote figures, names, and thresholds verbatim from the context; never round or paraphrase numbers."""

# Naive mode: context is provided but nothing tells the model it must use it,
# may refuse, or must cite. Watch it fall back on parametric knowledge the
# moment the context doesn't contain the answer.
NAIVE_TEMPLATE = "Context: {context}\n\nQuestion: {question}"


def format_context(results: list[tuple[Document, float]]) -> str:
    """Label each chunk with its source file so the model CAN cite it.

    Chunks are passed in retrieval order (best first) — with small k that's
    the sensible default; 'lost in the middle' only bites with long contexts.
    """
    return "\n\n".join(
        f"[source: {doc.metadata['source']}]\n{doc.page_content}"
        for doc, _score in results
    )


def answer(question: str, results: list[tuple[Document, float]], grounded: bool) -> str:
    # temperature=0 → (near-)deterministic output, so re-running an experiment
    # shows the effect of YOUR change, not sampling noise.
    llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
    context = format_context(results)

    if grounded:
        # Context first, question last — the question stays freshest in the
        # model's attention, which measurably strengthens grounding.
        messages = [
            SystemMessage(content=GROUNDED_SYSTEM),
            HumanMessage(content=f"<context>\n{context}\n</context>\n\nQuestion: {question}"),
        ]
    else:
        messages = [
            HumanMessage(content=NAIVE_TEMPLATE.format(context=context, question=question))
        ]

    return llm.invoke(messages).content
