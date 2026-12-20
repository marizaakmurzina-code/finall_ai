"""Retrieval-augmented question answering with (file, page) citations."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import prompts
from .chunking import chunk_pages
from .config import Settings
from .grounding import Grounding, check_grounding
from .llm import LLM
from .pdf_loader import Page, load_pdf, load_text
from .vector_store import RetrievedChunk, VectorStore

NOT_FOUND = "I could not find this in your materials."
_CITE = re.compile(r"\[(\d+)\]")


@dataclass
class Answer:
    question: str
    text: str
    sources: list[RetrievedChunk] = field(default_factory=list)  # chunks shown to the LLM
    cited: list[RetrievedChunk] = field(default_factory=list)  # chunks the answer actually cites
    grounding: Grounding = field(default_factory=Grounding)  # is the answer supported by `cited`?

    @property
    def citations(self) -> list[str]:
        seen, out = set(), []
        for c in self.cited:
            if c.citation not in seen:
                seen.add(c.citation)
                out.append(c.citation)
        return out


def format_context(chunks: list[RetrievedChunk]) -> str:
    return "\n\n".join(f"[{i}] ({c.source}, p. {c.page})\n{c.text}" for i, c in enumerate(chunks, start=1))


def extract_citations(text: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
    cited = []
    for n in _CITE.findall(text):
        idx = int(n) - 1
        if 0 <= idx < len(chunks) and chunks[idx] not in cited:
            cited.append(chunks[idx])
    return cited


def _script(text: str) -> str:
    """"cyrillic" or "latin", by which letters are in the majority."""
    cyr = sum(1 for ch in text if "\u0400" <= ch <= "\u04ff")
    lat = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    return "cyrillic" if cyr > lat else "latin"


class StudyAssistant:
    def __init__(self, store: VectorStore, llm: LLM | None, settings: Settings):
        self.store = store
        self.llm = llm
        self.settings = settings
        self._translations: dict[str, str] = {}

    # ---- ingestion -----------------------------------------------------
    def ingest_pages(self, pages: list[Page]) -> int:
        if not pages:
            return 0
        for source in {p.source for p in pages}:
            self.store.delete_source(source)  # re-uploading a file replaces it
        chunks = chunk_pages(pages, self.settings.chunk_size, self.settings.chunk_overlap)
        return self.store.add_chunks(chunks)

    def ingest_file(self, path: str | Path) -> int:
        path = Path(path)
        if path.suffix.lower() == ".pdf":
            return self.ingest_pages(load_pdf(path))
        return self.ingest_pages(load_text(path.read_text(encoding="utf-8"), path.name))

    def ingest_bytes(self, data: bytes, name: str) -> int:
        if name.lower().endswith(".pdf"):
            return self.ingest_pages(load_pdf(data, source_name=name))
        return self.ingest_pages(load_text(data.decode("utf-8", errors="ignore"), name))

    # ---- QA ------------------------------------------------------------
    def search(self, question: str, k: int | None = None, source: str | None = None) -> list[RetrievedChunk]:
        """Top-k candidates, before the relevance threshold.

        If the question and the materials are written in different scripts (a Russian question
        about English slides or the other way round), the question is also translated into the
        language of the materials and both searches are merged. Measured in DECISIONS.md D18: the
        multilingual embedding model alone is weak on such conceptual questions."""
        k = k or self.settings.top_k
        hits = self.store.search(question, k, source=source)
        if self.llm is None or self.settings.query_translation != "auto" or not hits:
            return hits
        other = [h for h in hits[:3] if _script(h.text) != _script(question)]
        if len(other) < 2:  # most of the best matches are already in the question's language
            return hits
        translated = self._translations.get(question)
        if translated is None:
            try:
                translated = self.llm.chat(
                    prompts.TRANSLATE_SYSTEM,
                    prompts.TRANSLATE_USER.format(excerpt=other[0].text[:200], question=question),
                ).strip()
            except Exception:  # translation is an extra; an API error must not break the search
                return hits
            self._translations[question] = translated
        if not translated or translated == question:
            return hits
        # A match between a query and a chunk in the same language is far more reliable than a
        # cross-language match (measured), so same-language matches of either query go first,
        # best first; cross-language matches only fill the remaining places.
        ranked: dict[tuple, tuple[bool, RetrievedChunk]] = {}
        for query in (question, translated):
            for h in hits if query is question else self.store.search(translated, k, source=source):
                key = (h.source, h.page, h.text)
                cross = _script(query) != _script(h.text)
                old = ranked.get(key)
                if old is None or (cross, h.distance) < (old[0], old[1].distance):
                    ranked[key] = (cross, h)
        ordered = sorted(ranked.values(), key=lambda pair: (pair[0], pair[1].distance))
        return [h for _, h in ordered[:k]]

    def retrieve(self, question: str, k: int | None = None, source: str | None = None) -> list[RetrievedChunk]:
        return [h for h in self.search(question, k, source) if h.distance <= self.settings.max_distance]

    def ask(self, question: str, source: str | None = None) -> Answer:
        if self.llm is None:
            raise RuntimeError("No LLM configured")
        chunks = self.retrieve(question, source=source)
        if not chunks:
            return Answer(question=question, text=NOT_FOUND)
        text = self.llm.chat(
            prompts.RAG_SYSTEM, prompts.RAG_USER.format(context=format_context(chunks), question=question)
        )
        cited = extract_citations(text, chunks)
        if text.strip().rstrip(".") == NOT_FOUND.rstrip("."):
            return Answer(question=question, text=text, sources=chunks)
        evidence = self.cited_pages(cited)
        try:
            grounding = check_grounding(text, evidence, self.llm, self.settings.verify_answers, question)
        except Exception:  # the check is an extra; an API error must not lose the answer
            grounding = check_grounding(text, evidence, None, "numbers", question)
        return Answer(question=question, text=text, sources=chunks, cited=cited, grounding=grounding)

    def cited_pages(self, cited: list[RetrievedChunk]) -> list[RetrievedChunk]:
        """All chunks of the pages the answer cites. A citation is shown to the student as
        (file, page), so the answer is checked against the whole cited page: with short chunks a
        fact and its context ("in Lab 6 ...") are often in neighbouring chunks of the same page."""
        pages = list(dict.fromkeys((c.source, c.page) for c in cited))
        out: list[RetrievedChunk] = []
        for source, page in pages:
            out += [c for c in self.store.get_source_chunks(source) if c.page == page]
        return out

    def ask_without_rag(self, question: str) -> Answer:
        """Baseline used in the evaluation: same LLM, no retrieved context."""
        if self.llm is None:
            raise RuntimeError("No LLM configured")
        return Answer(question=question, text=self.llm.chat(prompts.NO_RAG_SYSTEM, question))
