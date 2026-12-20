"""Metrics for the RAG evaluation (kept separate from the CLI so they can be unit-tested)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .vector_store import RetrievedChunk


@dataclass
class EvalItem:
    id: int
    type: str  # "general" (textbook knowledge) or "course" (only in the lecture notes)
    question: str
    reference: str
    key_facts: list[str]  # each entry: alternatives separated by "|", matched case-insensitively
    source: str
    page: int


def load_questions(path: str | Path) -> list[EvalItem]:
    items = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(EvalItem(**json.loads(line)))
    return items


def key_fact_recall(answer: str, key_facts: list[str]) -> float:
    """Share of key facts present in the answer (any alternative of a fact counts)."""
    if not key_facts:
        return 1.0
    text = answer.lower()
    hits = sum(any(alt.strip().lower() in text for alt in fact.split("|")) for fact in key_facts)
    return hits / len(key_facts)


def is_gold(chunk: RetrievedChunk, item: EvalItem) -> bool:
    return chunk.source == item.source and chunk.page == item.page


def retrieval_rank(chunks: list[RetrievedChunk], item: EvalItem) -> int | None:
    """1-based rank of the first retrieved chunk from the gold page, or None."""
    for i, c in enumerate(chunks, start=1):
        if is_gold(c, item):
            return i
    return None


def citation_scores(cited: list[RetrievedChunk], item: EvalItem) -> tuple[bool, float | None]:
    """(gold page cited?, precision of citations). Precision is None when nothing was cited."""
    if not cited:
        return False, None
    gold = [is_gold(c, item) for c in cited]
    return any(gold), sum(gold) / len(gold)


def parse_judgement(text: str) -> bool:
    t = text.strip().upper()
    return t.startswith("CORRECT") or ("CORRECT" in t and "INCORRECT" not in t)
