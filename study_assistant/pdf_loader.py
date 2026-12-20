"""Extract text from PDFs page by page, keeping the page number for citations."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from pypdf import PdfReader


@dataclass
class Page:
    source: str  # file name shown in citations, e.g. "lecture02_linear_models.pdf"
    page: int  # 1-based page number
    text: str


def clean_text(text: str) -> str:
    """Normalise whitespace and re-join words hyphenated across line breaks."""
    text = text.replace("\x00", " ")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_pdf(file: str | Path | bytes | BinaryIO, source_name: str | None = None) -> list[Page]:
    """Return one Page per non-empty PDF page.

    `file` may be a path, raw bytes (e.g. from Streamlit's uploader) or a file object.
    """
    if isinstance(file, (str, Path)):
        source_name = source_name or Path(file).name
        reader = PdfReader(str(file))
    else:
        if isinstance(file, bytes):
            file = io.BytesIO(file)
        source_name = source_name or getattr(file, "name", "uploaded.pdf")
        reader = PdfReader(file)

    pages: list[Page] = []
    for i, pdf_page in enumerate(reader.pages, start=1):
        text = clean_text(pdf_page.extract_text() or "")
        if text:
            pages.append(Page(source=source_name, page=i, text=text))
    return pages


def load_text(text: str, source_name: str) -> list[Page]:
    """Treat a plain-text / markdown note as a single page document."""
    text = clean_text(text)
    return [Page(source=source_name, page=1, text=text)] if text else []
