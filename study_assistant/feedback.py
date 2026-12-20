"""After a quiz: what to review for every wrong answer.

Two levels:
* `review_plan` (free, no LLM): the pages behind the wrong answers, most mistakes first, with the
  passage to re-read. Every quiz question already knows its source page (quiz.py).
* `explain_mistakes` (one LLM call for all wrong answers): why the chosen option is wrong and the
  keyed one is right, using only the source page, plus what exactly to re-read.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from . import prompts
from .llm import LLM
from .quiz import QuizQuestion
from .summary import _join
from .vector_store import VectorStore

_CITATION = re.compile(r"(.+), p\. (\d+)$")


@dataclass
class Mistake:
    number: int  # 1-based position in the quiz
    question: QuizQuestion
    chosen: str | None  # None = not answered

    @property
    def correct(self) -> str:
        return self.question.options[self.question.answer]


@dataclass
class ReviewItem:
    citation: str  # "file.pdf, p. 3" ("" if the question had no source)
    questions: list[int] = field(default_factory=list)  # quiz numbers answered wrongly
    passage: str = ""  # text of that page, to re-read


def find_mistakes(quiz: list[QuizQuestion], choices: list[str | None]) -> list[Mistake]:
    return [Mistake(i, q, c) for i, (q, c) in enumerate(zip(quiz, choices), start=1)
            if c != q.options[q.answer]]


def page_text(store: VectorStore, citation: str) -> str:
    m = _CITATION.match(citation or "")
    if not m:
        return ""
    chunks = [c.text for c in store.get_source_chunks(m.group(1)) if c.page == int(m.group(2))]
    text = ""  # same overlap-free page rebuild as the study notes
    for c in chunks:
        text = _join(text, c) if text else c
    return text


def review_plan(mistakes: list[Mistake], store: VectorStore | None = None) -> list[ReviewItem]:
    items: dict[str, ReviewItem] = {}
    for m in mistakes:
        item = items.setdefault(m.question.source, ReviewItem(m.question.source))
        item.questions.append(m.number)
    plan = sorted(items.values(), key=lambda it: (-len(it.questions), it.citation == "", it.citation))
    if store is not None:
        for it in plan:
            it.passage = page_text(store, it.citation)
    return plan


def parse_explanations(raw: str, numbers: list[int]) -> dict[int, dict[str, str]]:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}
    out = {}
    for item in data.get("items", []) if isinstance(data, dict) else []:
        try:
            n = int(item["n"])
        except (KeyError, TypeError, ValueError):
            continue
        if n in numbers:
            out[n] = {"why": str(item.get("why", "")).strip(), "review": str(item.get("review", "")).strip()}
    return out


def explain_mistakes(llm: LLM, mistakes: list[Mistake], store: VectorStore,
                     language: str | None = None) -> dict[int, dict[str, str]]:
    """Quiz number -> {"why": ..., "review": ...}. One LLM call for all mistakes."""
    if not mistakes:
        return {}
    blocks = []
    for m in mistakes:
        blocks.append(
            f"Question {m.number}: {m.question.question}\n"
            f"Options: " + " | ".join(m.question.options) + "\n"
            f"Student chose: {m.chosen or '(no answer)'}\n"
            f"Correct option: {m.correct}\n"
            f"Source page ({m.question.source or 'unknown'}):\n{page_text(store, m.question.source)[:1500]}")
    lang_rule = (f"Write in {language}." if language else "Write in the same language as the questions.")
    numbers = [m.number for m in mistakes]
    out: dict[int, dict[str, str]] = {}
    for _attempt in range(2):  # broken JSON (measured: 1 of 5 calls) is asked once more
        raw = llm.chat(prompts.FEEDBACK_SYSTEM, prompts.FEEDBACK_USER.format(
            mistakes="\n\n".join(blocks), language_rule=lang_rule))
        out = parse_explanations(raw, numbers)
        if out:
            break
    return out
