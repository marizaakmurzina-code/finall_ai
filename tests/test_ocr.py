"""Scanned PDFs: pages without a text layer go through OCR."""
import shutil
from pathlib import Path

import pytest

from study_assistant import pdf_loader
from study_assistant.pdf_loader import OCRUnavailable, load_pdf

SCAN = Path(__file__).resolve().parent.parent / "data" / "sample_scans" / "lecture05_clustering_trees_ru_scan.pdf"


def test_scan_has_no_text_without_ocr():
    assert load_pdf(SCAN, ocr="off") == []


def test_pages_without_text_are_sent_to_ocr(monkeypatch):
    monkeypatch.setattr(pdf_loader, "ocr_image", lambda image, langs: "Кластеризация  относится к обучению без учителя")
    report = {}
    pages = load_pdf(SCAN, report=report)
    assert [p.page for p in pages] == [1, 2, 3] and all(p.ocr for p in pages)
    assert report == {"ocr_pages": [1, 2, 3], "ocr_error": None}
    assert pages[0].text == "Кластеризация относится к обучению без учителя"


def test_missing_tesseract_is_reported_once_and_does_not_crash(monkeypatch):
    calls = []

    def broken(image, langs):
        calls.append(1)
        raise OCRUnavailable("Tesseract is not installed")

    monkeypatch.setattr(pdf_loader, "ocr_image", broken)
    report = {}
    assert load_pdf(SCAN, report=report) == []
    assert report["ocr_error"] == "Tesseract is not installed" and len(calls) == 1


def test_text_pdf_is_not_sent_to_ocr(monkeypatch):
    monkeypatch.setattr(pdf_loader, "ocr_image", lambda *a: pytest.fail("OCR must not run"))
    pages = load_pdf(Path(__file__).resolve().parent.parent / "data" / "sample_lectures" / "lecture01_intro_ml.pdf")
    assert len(pages) == 3 and not any(p.ocr for p in pages)


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract is not installed")
def test_real_ocr_reads_the_russian_scan():
    pages = load_pdf(SCAN)
    assert "0,62" in pages[1].text and "силуэта" in pages[1].text
