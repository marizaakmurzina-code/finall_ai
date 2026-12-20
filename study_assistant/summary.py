"""Study notes (a "konspekt") for one lecture file, every point with the page it comes from.

The lecture is sent to the LLM page by page with page markers and comes back as lines "[p. N] point"; long lectures are split into parts of
about `max_chars` characters and the notes of the parts are joined (no second "summary of summaries"
call: every point keeps the page it was written from, and the free daily quota is spent once).
Every point is then checked in code: its pages must exist in the file, and every number in it must be
on those pages (the same numeric check as for answers, grounding.py).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import prompts
from .grounding import unsupported_numbers
from .llm import LLM
from .vector_store import RetrievedChunk, VectorStore


class SummaryError(ValueError):
    pass


@dataclass
class SummaryPoint:
    text: str
    pages: list[int]
    unsupported_numbers: list[str] = field(default_factory=list)  # numbers not found on `pages`

    @property
    def ok(self) -> bool:
        return bool(self.pages) and not self.unsupported_numbers


@dataclass
class LectureSummary:
    source: str
    title: str
    points: list[SummaryPoint]
    calls: int = 0  # LLM calls used

    def markdown(self) -> str:
        lines = [f"### {self.title}" if self.title else f"### {self.source}", ""]
        for p in self.points:
            pages = ", ".join(str(n) for n in p.pages)
            lines.append(f"- {p.text} *({self.source}, p. {pages})*" if pages else f"- {p.text} *(no source page)*")
        return "\n".join(lines)


def page_texts(store: VectorStore, source: str) -> dict[int, str]:
    """Page number -> text of that page, rebuilt from the stored chunks (overlaps removed)."""
    pages: dict[int, str] = {}
    for chunk in store.get_source_chunks(source):
        prev = pages.get(chunk.page, "")
        pages[chunk.page] = _join(prev, chunk.text) if prev else chunk.text
    return dict(sorted(pages.items()))


def _join(a: str, b: str, min_overlap: int = 20) -> str:
    """Append chunk b to a without repeating the overlap that chunking added."""
    for size in range(min(len(a), len(b)), min_overlap - 1, -1):
        if a.endswith(b[:size]):
            return a + b[size:]
    return a + " " + b


def split_parts(pages: dict[int, str], max_chars: int) -> list[dict[int, str]]:
    parts: list[dict[int, str]] = [{}]
    size = 0
    for page, text in pages.items():
        if parts[-1] and size + len(text) > max_chars:
            parts.append({})
            size = 0
        parts[-1][page] = text
        size += len(text)
    return parts


_POINT = re.compile(r"^\s*(?:[-*•]|\d+[.)])?\s*\[\s*(?:p|pp|стр|бет)?\.?\s*([\d,\s–-]+)\]\s*(.+)$", re.IGNORECASE)


def _pages(spec: str) -> list[int]:
    out: list[int] = []
    for part in re.split(r"[,\s]+", spec.strip()):
        if re.fullmatch(r"\d+[–-]\d+", part):
            a, b = map(int, re.split(r"[–-]", part))
            out += list(range(a, b + 1))
        elif part.isdigit():
            out.append(int(part))
    return out


def parse_points(raw: str, valid_pages: set[int]) -> tuple[str, list[SummaryPoint]]:
    """Lines "TITLE: ..." and "[p. 2] point" / "[p. 1, 3] point"; other lines are ignored."""
    title, points = "", []
    for line in raw.strip().splitlines():
        line = line.strip().replace("**", "")
        if line.upper().startswith("TITLE:"):
            title = title or line[6:].strip()
            continue
        m = _POINT.match(line)
        if not m or not m.group(2).strip():
            continue
        pages = [n for n in dict.fromkeys(_pages(m.group(1))) if n in valid_pages]  # pages not in this part are dropped
        points.append(SummaryPoint(m.group(2).strip(), sorted(pages)))
    if not points:
        raise SummaryError("No study notes in the LLM output")
    return title, points


NOTES_MAX_TOKENS = 2500  # reasoning models count their hidden reasoning in max_tokens; 900 cut notes off


def summarize(store: VectorStore, llm: LLM, source: str, language: str | None = None,
              max_chars: int = 6000) -> LectureSummary:
    """`language`: None = the language of the lecture, otherwise e.g. "Russian" or "Kazakh"."""
    old_limit = getattr(llm, "max_tokens", None)
    if old_limit is not None and old_limit < NOTES_MAX_TOKENS:
        llm.max_tokens = NOTES_MAX_TOKENS  # notes are longer than answers (measured: 3 of 9 cut off at 900)
    try:
        return _summarize(store, llm, source, language, max_chars)
    finally:
        if old_limit is not None:
            llm.max_tokens = old_limit


def _summarize(store: VectorStore, llm: LLM, source: str, language: str | None, max_chars: int) -> LectureSummary:
    pages = page_texts(store, source)
    if not pages:
        raise SummaryError(f"{source} is not indexed")
    lang_rule = (f"Write the notes in {language}." if language else
                 "Write the notes in the same language as the lecture.")
    title, points, calls = "", [], 0
    for part in split_parts(pages, max_chars):
        context = "\n\n".join(f"[p. {n}]\n{text}" for n, text in part.items())
        raw, error = "", None
        for _attempt in range(2):  # a reply without any "[p. N] ..." line is asked once more
            raw = llm.chat(prompts.SUMMARY_SYSTEM, prompts.SUMMARY_USER.format(
                source=source, context=context, language_rule=lang_rule))
            calls += 1
            try:
                part_title, part_points = parse_points(raw, set(part))
                break
            except SummaryError as exc:
                error = exc
        else:
            raise error
        title = title or part_title
        points += part_points
    for p in points:
        evidence = [RetrievedChunk(source, n, pages[n], 0.0) for n in p.pages]
        p.unsupported_numbers = unsupported_numbers(p.text, evidence) if evidence else []
    return LectureSummary(source, title, points, calls)
