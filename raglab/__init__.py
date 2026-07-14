"""Shared constants for rag-lab. Kept in one visible place, no config framework."""

from pathlib import Path

# Anchor all paths to the project root (the folder containing this package),
# so `raglab` works no matter which directory you run it from.
ROOT = Path(__file__).resolve().parent.parent

CORPUS_DIR = ROOT / "corpus"
CHROMA_DIR = str(ROOT / "chroma_db")
GOLDEN_SET = ROOT / "golden_set.json"

COLLECTION_NAME = "raglab"
EMBED_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-4o-mini"

# The exact refusal string the grounded prompt demands. It lives here because
# THREE places must agree on it verbatim: the system prompt (generate.py),
# the golden set, and the refusal check (evaluate.py).
REFUSAL = "I don't have that information in the provided documents."
