"""Check that an answer is actually supported by the passages it cites.

Mapping `[n]` to a page only proves that the model *pointed* at a passage, not that the
passage says what the answer says. Two checks are applied after the answer is generated:

1. numeric check (free, deterministic): every number in the answer must occur in the cited
   passages, be repeated from the question, or be a sum/difference of two passage numbers.
   Numbers are where a wrong answer hurts most (dates, percentages, settings).
2. LLM check (one extra call): a second prompt sees only the cited passages and the answer and
   must reply SUPPORTED / UNSUPPORTED.

Neither check is a guarantee; measured detection rates are in README (Evaluation).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import prompts
from .llm import LLM
from .vector_store import RetrievedChunk

_CITATION = re.compile(r"\[\d+\]")
_NUMBER = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*")

SUPPORTED = "supported"
UNSUPPORTED = "unsupported"
NO_CITATION = "no_citation"
UNCHECKED = "unchecked"


@dataclass
class Grounding:
    status: str = UNCHECKED  # supported | unsupported | no_citation | unchecked
    unsupported_numbers: list[str] = field(default_factory=list)
    llm_verdict: str | None = None  # raw SUPPORTED / UNSUPPORTED from the checker, if it ran

    @property
    def ok(self) -> bool:
        return self.status == SUPPORTED


def _canonical(number: str) -> set[str]:
    """Forms under which a number may appear: '1,200' ~ '1200', '0,62' ~ '0.62', '0.80' ~ '0.8'."""
    forms = {number, number.replace(",", ""), number.replace(",", ".")}
    for f in list(forms):
        if "." in f:
            forms.add(f.rstrip("0").rstrip("."))
    return {f for f in forms if f}


def numbers_in(text: str) -> list[str]:
    return _NUMBER.findall(_CITATION.sub(" ", text))


def _value(number: str) -> float | None:
    try:
        return float(number.replace(",", "") if number.count(",") and "." in number else number.replace(",", "."))
    except ValueError:
        return None


def _derivable(number: str, source_values: list[float]) -> bool:
    """True if the number is a sum or difference of two numbers from the passages
    (e.g. "5 percentage points" from 89% and 84%). Products and ratios are left to the LLM check."""
    target = _value(number)
    if target is None:
        return False
    return any(abs(a + b - target) < 1e-6 or abs(abs(a - b) - target) < 1e-6
               for i, a in enumerate(source_values) for b in source_values[i + 1:])


def unsupported_numbers(answer: str, cited: list[RetrievedChunk], question: str = "") -> list[str]:
    """Numbers in the answer that are not in the cited passages, not repeated from the question
    (e.g. "Lab 6") and not a simple sum or difference of two passage numbers."""
    source_forms: set[str] = set()
    source_values: list[float] = []
    for chunk in cited:
        for n in numbers_in(chunk.text):
            source_forms |= _canonical(n)
            if (v := _value(n)) is not None and v not in source_values:
                source_values.append(v)
    for n in numbers_in(question):
        source_forms |= _canonical(n)
    missing = []
    for n in numbers_in(answer):
        if not (_canonical(n) & source_forms) and n not in missing and not _derivable(n, source_values):
            missing.append(n)
    return missing


def parse_verdict(text: str) -> bool:
    t = text.strip().upper()
    return t.startswith("SUPPORTED") or ("SUPPORTED" in t and "UNSUPPORTED" not in t)


def llm_supported(answer: str, cited: list[RetrievedChunk], llm: LLM, question: str = "") -> tuple[bool, str]:
    context = "\n\n".join(f"({c.citation})\n{c.text}" for c in cited)
    raw = llm.chat(prompts.GROUNDING_SYSTEM, prompts.GROUNDING_USER.format(
        context=context, question=question or "(not given)", answer=_CITATION.sub("", answer).strip()))
    return parse_verdict(raw), raw.strip()


def check_grounding(answer: str, cited: list[RetrievedChunk], llm: LLM | None = None,
                    mode: str = "llm", question: str = "") -> Grounding:
    """mode: 'llm' (numeric + LLM check), 'numbers' (numeric only) or 'off'."""
    if mode == "off":
        return Grounding(UNCHECKED)
    if not cited:
        return Grounding(NO_CITATION)
    missing = unsupported_numbers(answer, cited, question)
    if missing:
        return Grounding(UNSUPPORTED, unsupported_numbers=missing)
    if mode == "llm" and llm is not None:
        ok, raw = llm_supported(answer, cited, llm, question)
        return Grounding(SUPPORTED if ok else UNSUPPORTED, llm_verdict=raw)
    return Grounding(SUPPORTED)
