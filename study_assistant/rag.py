"""Retrieval-augmented question answering with (file, page) citations."""
from __future__ import annotations

import json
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


_KAZAKH_LETTERS = set("әғқңөұүһіӘҒҚҢӨҰҮҺІ")
LANGUAGE_NAMES = {"en": "English", "ru": "Russian", "kk": "Kazakh"}


def detect_language(text: str) -> str:
    """"en", "ru" or "kk" by the letters used. Kazakh is written in Cyrillic too, so it is told
    from Russian by its own letters (ә, ғ, қ, ң, ө, ұ, ү, һ, і), which Russian never uses."""
    cyr = sum(1 for ch in text if "\u0400" <= ch <= "\u04ff")
    lat = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    if cyr <= lat:
        return "en"
    kk = sum(1 for ch in text if ch in _KAZAKH_LETTERS)
    return "kk" if kk >= max(1, 0.02 * cyr) else "ru"


def _script(text: str) -> str:
    """"cyrillic" or "latin", by which letters are in the majority."""
    return "latin" if detect_language(text) == "en" else "cyrillic"


def parse_translations(raw: str, targets: list[str]) -> dict[str, str]:
    """The translator returns JSON {"en": "...", "ru": "..."}; with one target plain text is accepted."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            return {lang: str(data[lang]).strip() for lang in targets if str(data.get(lang, "")).strip()}
        except (json.JSONDecodeError, AttributeError):
            pass
    if len(targets) == 1 and text and "{" not in text:
        return {targets[0]: text}
    return {}


class StudyAssistant:
    def __init__(self, store: VectorStore, llm: LLM | None, settings: Settings):
        self.store = store
        self.llm = llm
        self.settings = settings
        self.translator: LLM | None = None  # another model for translations (used by the evaluation to save quota)
        self._translations: dict[str, dict[str, str]] = {}  # question -> {language: translation}
        self._source_languages: dict[str, str] = {}  # file -> main language of its text
        self.last_ingest: dict = {}  # OCR report of the last PDF: {"ocr_pages": [...], "ocr_error": ...}

    # ---- ingestion -----------------------------------------------------
    def ingest_pages(self, pages: list[Page]) -> int:
        if not pages:
            return 0
        for source in {p.source for p in pages}:
            self.store.delete_source(source)  # re-uploading a file replaces it
            self._source_languages.pop(source, None)
        chunks = chunk_pages(pages, self.settings.chunk_size, self.settings.chunk_overlap)
        return self.store.add_chunks(chunks)

    def _load_pdf(self, file, name: str | None = None) -> list[Page]:
        self.last_ingest = {}
        return load_pdf(file, source_name=name, ocr=self.settings.ocr, ocr_langs=self.settings.ocr_langs,
                        report=self.last_ingest)

    def ingest_file(self, path: str | Path) -> int:
        path = Path(path)
        if path.suffix.lower() == ".pdf":
            return self.ingest_pages(self._load_pdf(path))
        return self.ingest_pages(load_text(path.read_text(encoding="utf-8"), path.name))

    def ingest_bytes(self, data: bytes, name: str) -> int:
        if name.lower().endswith(".pdf"):
            return self.ingest_pages(self._load_pdf(data, name))
        return self.ingest_pages(load_text(data.decode("utf-8", errors="ignore"), name))

    # ---- QA ------------------------------------------------------------
    def source_language(self, source: str) -> str:
        if source not in self._source_languages:
            chunks = self.store.get_source_chunks(source)
            langs = [detect_language(c.text) for c in chunks]
            self._source_languages[source] = max(set(langs), key=langs.count) if langs else "en"
        return self._source_languages[source]

    def material_languages(self, source: str | None = None) -> set[str]:
        """Languages of the files in scope (one file, or all indexed files)."""
        return {self.source_language(s) for s in ([source] if source else self.store.sources())}

    def translate(self, question: str, targets: list[str], hits: list[RetrievedChunk]) -> dict[str, str]:
        """One LLM call translates the question into every language in `targets` (cached)."""
        cached = self._translations.get(question, {})
        missing = [t for t in targets if t not in cached]
        if missing:
            excerpts = []
            for lang in missing:  # a short excerpt per language shows the model the terms the lectures use
                sample = next((h for h in hits if detect_language(h.text) == lang), None)
                if sample:
                    excerpts.append(f"{LANGUAGE_NAMES[lang]} excerpt: {sample.text[:200]}")
            raw = (self.translator or self.llm).chat(prompts.TRANSLATE_SYSTEM, prompts.TRANSLATE_USER.format(
                languages=", ".join(f'"{t}" ({LANGUAGE_NAMES[t]})' for t in missing),
                excerpts="\n".join(excerpts) or "(none)", question=question))
            cached = {**cached, **parse_translations(raw, missing)}
            self._translations[question] = cached
        return {t: cached[t] for t in targets if cached.get(t) and cached[t] != question}

    def search(self, question: str, k: int | None = None, source: str | None = None) -> list[RetrievedChunk]:
        """Top-k candidates, before the relevance threshold.

        If some of the files in scope are in another language than the question (a Russian question
        about English slides, a Kazakh question when Russian and English lectures are indexed, ...),
        the question is translated into those languages with one LLM call, every version is searched,
        and each chunk is ranked by its distance to the version of the question in the chunk's own
        language. Measured in DECISIONS.md D18 and D19: the multilingual embedding model alone is weak
        across languages, and very weak for Kazakh."""
        k = k or self.settings.top_k
        hits = self.store.search(question, k, source=source)
        if self.llm is None or self.settings.query_translation != "auto" or not hits:
            return hits
        qlang = detect_language(question)
        targets = sorted(self.material_languages(source) - {qlang})
        if not targets:
            return hits
        try:
            translations = self.translate(question, targets, hits)
        except Exception:  # translation is an extra; an API error must not break the search
            return hits
        if not translations:
            return hits
        # A match between a query and a chunk in the same language is far more reliable than a
        # cross-language match (measured), so same-language matches of any version go first,
        # best first; cross-language matches only fill the remaining places.
        ranked: dict[tuple, tuple[bool, RetrievedChunk]] = {}
        for lang, query in [(qlang, question)] + list(translations.items()):
            results = hits if query is question else self.store.search(query, k, source=source)
            for h in results:
                key = (h.source, h.page, h.text)
                cross = detect_language(h.text) != lang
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
