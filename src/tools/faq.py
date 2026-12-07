"""A tiny "knowledge base": fuzzy search over data/faq.json (challenge 03).

In production this would be a database or a vector search. The idea is the same:
the LLM does not memorise facts. It asks a function, and the function answers from data.
"""

from __future__ import annotations

import json
from pathlib import Path

from rapidfuzz import fuzz, process

FAQ_FILE = Path(__file__).resolve().parents[2] / "data" / "faq.json"


def load_faqs(path: Path = FAQ_FILE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["faqs"]


def search_faq(question: str, faqs: list[dict] | None = None, min_score: int = 55) -> str:
    """Return the best matching answer, or a clear 'not found' message."""
    faqs = faqs if faqs is not None else load_faqs()
    choices = [f["question"] for f in faqs]
    best = process.extractOne(question, choices, scorer=fuzz.token_set_ratio)
    if best is None or best[1] < min_score:
        return "NOT_FOUND: no FAQ entry matches. Say you are not sure and suggest asking a volunteer."
    return faqs[best[2]]["answer"]
