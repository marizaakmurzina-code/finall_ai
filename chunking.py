"""Split pages into overlapping chunks. Chunks never cross page boundaries,
so every chunk can be cited as (file, page)."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from .pdf_loader import Page


@dataclass
class Chunk:
    id: str
    source: str
    page: int
    text: str

    @property
    def metadata(self) -> dict:
        return {"source": self.source, "page": self.page}


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
    return [p.strip() for p in parts if p and p.strip()]


def split_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """Greedy sentence packing up to `chunk_size` characters, with ~`overlap`
    characters of trailing sentences repeated at the start of the next chunk."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    sentences: list[str] = []
    for s in _split_sentences(text):
        # hard-wrap sentences that are longer than a chunk on their own
        while len(s) > chunk_size:
            sentences.append(s[:chunk_size])
            s = s[chunk_size - overlap:]
        sentences.append(s)

    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for s in sentences:
        if current and length + len(s) + 1 > chunk_size:
            chunks.append(" ".join(current))
            # keep the tail of the previous chunk as overlap
            tail: list[str] = []
            tail_len = 0
            for prev in reversed(current):
                if tail_len + len(prev) + 1 > overlap:
                    break
                tail.insert(0, prev)
                tail_len += len(prev) + 1
            current, length = tail, tail_len
        current.append(s)
        length += len(s) + 1
    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_pages(pages: list[Page], chunk_size: int = 800, overlap: int = 150) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        for i, piece in enumerate(split_text(page.text, chunk_size, overlap)):
            digest = hashlib.sha1(f"{page.source}|{page.page}|{i}|{piece}".encode()).hexdigest()[:16]
            chunks.append(Chunk(id=digest, source=page.source, page=page.page, text=piece))
    return chunks
