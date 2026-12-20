"""Extract text from PDFs page by page, keeping the page number for citations.

Pages without a text layer (scans, photos of slides) are read with OCR: the page is rendered to an
image with pypdfium2 and recognised by Tesseract (Russian + Kazakh + English by default). Tesseract is
a separate program (macOS: `brew install tesseract tesseract-lang`); without it such pages are skipped
and `PdfResult.ocr_error` says why.
"""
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
    ocr: bool = False  # True if the text was recognised from an image of the page


MIN_TEXT_CHARS = 30  # a page with less extracted text than this is treated as a scan
OCR_DPI = 300


class OCRUnavailable(RuntimeError):
    pass


def ocr_image(image, langs: str = "rus+kaz+eng") -> str:
    try:
        import pytesseract
    except ImportError as exc:
        raise OCRUnavailable("pytesseract is not installed (python3 -m pip install pytesseract pypdfium2)") from exc
    try:
        return pytesseract.image_to_string(image, lang=langs)
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRUnavailable("Tesseract is not installed (macOS: brew install tesseract tesseract-lang; "
                             "Ubuntu: apt install tesseract-ocr tesseract-ocr-rus tesseract-ocr-kaz)") from exc
    except pytesseract.TesseractError as exc:  # e.g. a language pack is missing
        raise OCRUnavailable(f"Tesseract failed: {exc}") from exc


def render_page(data: bytes, index: int, dpi: int = OCR_DPI):
    """PIL image of page `index` (0-based)."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(data)
    try:
        return pdf[index].render(scale=dpi / 72).to_pil()
    finally:
        pdf.close()


def clean_text(text: str) -> str:
    """Normalise whitespace and re-join words hyphenated across line breaks."""
    text = text.replace("\x00", " ")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_pdf(file: str | Path | bytes | BinaryIO, source_name: str | None = None,
             ocr: str = "auto", ocr_langs: str = "rus+kaz+eng", report: dict | None = None) -> list[Page]:
    """Return one Page per non-empty PDF page.

    `file` may be a path, raw bytes (e.g. from Streamlit's uploader) or a file object.
    `ocr`: "auto" = OCR pages that have (almost) no text layer, "off" = never.
    `report`, if given, receives {"ocr_pages": [...], "ocr_error": str | None}.
    """
    if isinstance(file, (str, Path)):
        source_name = source_name or Path(file).name
        data = Path(file).read_bytes()
    elif isinstance(file, bytes):
        data = file
    else:
        source_name = source_name or getattr(file, "name", "uploaded.pdf")
        data = file.read()
    source_name = source_name or "uploaded.pdf"
    reader = PdfReader(io.BytesIO(data))

    report = report if report is not None else {}
    report.update(ocr_pages=[], ocr_error=None)
    pages: list[Page] = []
    for i, pdf_page in enumerate(reader.pages, start=1):
        text = clean_text(pdf_page.extract_text() or "")
        used_ocr = False
        if ocr == "auto" and len(re.sub(r"\s", "", text)) < MIN_TEXT_CHARS and report["ocr_error"] is None:
            try:
                recognised = clean_text(ocr_image(render_page(data, i - 1), ocr_langs))
            except OCRUnavailable as exc:
                report["ocr_error"] = str(exc)  # tell the user once, keep whatever text there is
            else:
                if len(recognised) > len(text):
                    text, used_ocr = recognised, True
                    report["ocr_pages"].append(i)
        if text:
            pages.append(Page(source=source_name, page=i, text=text, ocr=used_ocr))
    return pages


def load_text(text: str, source_name: str) -> list[Page]:
    """Treat a plain-text / markdown note as a single page document."""
    text = clean_text(text)
    return [Page(source=source_name, page=1, text=text)] if text else []
