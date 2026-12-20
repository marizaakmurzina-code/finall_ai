"""Generate multiple-choice practice quizzes from the indexed lectures."""
from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass

from . import prompts
from .llm import LLM
from .vector_store import RetrievedChunk, VectorStore


@dataclass
class QuizQuestion:
    question: str
    options: list[str]
    answer: int
    explanation: str
    source: str  # "file.pdf, p. 3"


class QuizParseError(ValueError):
    pass


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)  # strip markdown fences
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise QuizParseError("LLM did not return JSON")
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise QuizParseError(f"Invalid JSON from LLM: {exc}") from exc


def parse_quiz(text: str, chunks: list[RetrievedChunk]) -> list[QuizQuestion]:
    data = _extract_json(text)
    items = data.get("questions", data) if isinstance(data, dict) else data
    if not isinstance(items, list):
        raise QuizParseError("Expected a list of questions")
    out: list[QuizQuestion] = []
    for item in items:
        try:
            options = [str(o) for o in item["options"]]
            answer = int(item["answer"])
            question = str(item["question"]).strip()
        except (KeyError, TypeError, ValueError):
            continue  # skip malformed questions instead of failing the whole quiz
        if len(options) != 4 or not 0 <= answer < 4 or not question:
            continue
        src = str(item.get("source", "")).upper().lstrip("S")
        citation = ""
        if src.isdigit() and 1 <= int(src) <= len(chunks):
            citation = chunks[int(src) - 1].citation
        out.append(QuizQuestion(question, options, answer, str(item.get("explanation", "")), citation))
    if not out:
        raise QuizParseError("No valid questions in LLM output")
    return out


BATCH_SIZE = 3  # questions per LLM call: 10 questions in one call were cut off by the output-token limit


class NoRelevantMaterial(QuizParseError):
    pass


def select_chunks(store: VectorStore, source: str | None, topic: str | None, k: int = 6,
                  seed: int | None = None, max_distance: float | None = None) -> list[RetrievedChunk]:
    """Topic given -> semantic search (only chunks within `max_distance`, so that a topic that is not
    in the lectures does not silently produce a quiz about something else); otherwise a random
    spread over the document(s)."""
    if topic:
        hits = store.search(topic, k=k, source=source)
        return [h for h in hits if max_distance is None or h.distance <= max_distance]
    rng = random.Random(seed)
    sources = [source] if source else store.sources()
    pool = [c for s in sources for c in store.get_source_chunks(s)]
    return sorted(rng.sample(pool, min(k, len(pool))), key=lambda c: (c.source, c.page))


def _batches(chunks: list[RetrievedChunk], n: int) -> list[tuple[list[RetrievedChunk], int]]:
    """Split the request into calls of at most BATCH_SIZE questions, each with its own excerpts."""
    calls = -(-n // BATCH_SIZE)
    if len(chunks) < calls:  # few excerpts: every call sees all of them
        groups = [chunks] * calls
    else:
        groups = [chunks[i::calls] for i in range(calls)]
    sizes = [BATCH_SIZE] * (calls - 1) + [n - BATCH_SIZE * (calls - 1)]
    return list(zip(groups, sizes))


def generate_quiz(store: VectorStore, llm: LLM, n: int = 5, source: str | None = None,
                  topic: str | None = None, seed: int | None = None,
                  max_distance: float | None = None) -> list[QuizQuestion]:
    chunks = select_chunks(store, source, topic, k=max(n, 4), seed=seed, max_distance=max_distance)
    if not chunks:
        if topic and store.count():
            raise NoRelevantMaterial(f"Nothing about \"{topic}\" was found in your materials. "
                                     "Try another topic or leave the topic empty.")
        raise QuizParseError("No indexed material to build a quiz from. Upload a lecture first.")
    quiz: list[QuizQuestion] = []
    seen: set[str] = set()
    errors: list[QuizParseError] = []
    for group, size in _batches(chunks, n):
        context = "\n\n".join(f"S{i} ({c.citation}):\n{c.text}" for i, c in enumerate(group, start=1))
        batch = None
        for _attempt in range(2):  # models sometimes return broken JSON: ask once more, then give up
            raw = llm.chat(prompts.QUIZ_SYSTEM, prompts.QUIZ_USER.format(context=context, n=size))
            try:
                batch = parse_quiz(raw, group)[:size]
                break
            except QuizParseError as exc:
                errors.append(exc)
        if batch is None:  # one bad batch should not lose the others
            continue
        for q in batch:
            key = q.question.strip().lower()
            if key not in seen:
                seen.add(key)
                quiz.append(q)
    if not quiz:
        raise errors[0]
    shuffle_options(quiz, random.Random(seed))
    return quiz[:n]


def shuffle_options(quiz: list[QuizQuestion], rng: random.Random) -> None:
    """LLMs put the right answer in the same position most of the time (in our quiz evaluation it was
    option 2 in 14 of 20 questions), so the order is shuffled in code and the key is moved with it."""
    for q in quiz:
        correct = q.options[q.answer]
        rng.shuffle(q.options)
        q.answer = q.options.index(correct)
