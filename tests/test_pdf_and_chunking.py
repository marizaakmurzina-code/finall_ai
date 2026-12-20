import pytest

from conftest import SAMPLE_DIR
from study_assistant.chunking import chunk_pages, split_text
from study_assistant.pdf_loader import Page, clean_text, load_pdf, load_text


def test_load_pdf_keeps_page_numbers():
    pages = load_pdf(SAMPLE_DIR / "lecture01_intro_ml.pdf")
    assert [p.page for p in pages] == [1, 2, 3]
    assert pages[0].source == "lecture01_intro_ml.pdf"
    assert "Office hours" in pages[2].text


def test_load_pdf_from_bytes_uses_given_name():
    data = (SAMPLE_DIR / "lecture02_linear_models.pdf").read_bytes()
    pages = load_pdf(data, source_name="my.pdf")
    assert pages and all(p.source == "my.pdf" for p in pages)


def test_clean_text_joins_hyphenation_and_spaces():
    assert clean_text("gradi-\nent   descent") == "gradient descent"


def test_load_text_empty_returns_nothing():
    assert load_text("   \n ", "empty.md") == []


def test_split_text_respects_size_and_overlap():
    text = " ".join(f"Sentence number {i} is here." for i in range(100))
    chunks = split_text(text, chunk_size=200, overlap=50)
    assert len(chunks) > 5
    assert all(len(c) <= 200 for c in chunks)
    # consecutive chunks share text (overlap)
    assert chunks[0].split(". ")[-1].rstrip(".") in chunks[1]


def test_split_text_hard_wraps_long_sentence():
    chunks = split_text("x" * 1000, chunk_size=300, overlap=50)
    assert all(len(c) <= 300 for c in chunks)
    assert len(chunks) >= 4


@pytest.mark.parametrize("size,overlap", [(0, 0), (100, 100), (100, -1)])
def test_split_text_rejects_bad_params(size, overlap):
    with pytest.raises(ValueError):
        split_text("abc", size, overlap)


def test_chunks_never_cross_pages_and_ids_unique():
    pages = [Page("a.pdf", 1, "Alpha. " * 200), Page("a.pdf", 2, "Beta. " * 200)]
    chunks = chunk_pages(pages, chunk_size=300, overlap=50)
    assert {c.page for c in chunks} == {1, 2}
    assert all(("Alpha" in c.text) != ("Beta" in c.text) for c in chunks)
    assert len({c.id for c in chunks}) == len(chunks)


def test_russian_pdf_text_is_extracted():
    pages = load_pdf(SAMPLE_DIR.parent / "sample_lectures_ru" / "lecture05_clustering_trees_ru.pdf")
    assert [p.page for p in pages] == [1, 2, 3]
    assert "коэффициент силуэта составил 0,62" in pages[1].text.replace("\n", " ")
