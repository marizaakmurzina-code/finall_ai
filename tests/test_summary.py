import pytest

from conftest import FakeLLM
from study_assistant.summary import SummaryError, _join, page_texts, parse_points, split_parts, summarize

L2 = "lecture02_linear_models.pdf"


def test_join_removes_chunk_overlap():
    assert _join("the learning rate was 0.01 for 500 iterations", "0.01 for 500 iterations and then", 10) == \
        "the learning rate was 0.01 for 500 iterations and then"
    assert _join("abc", "xyz") == "abc xyz"


def test_page_texts_rebuilds_pages(assistant):
    pages = page_texts(assistant.store, L2)
    assert list(pages) == [1, 2, 3]
    assert "learning rate of 0.01" in pages[2]


def test_split_parts():
    pages = {1: "a" * 50, 2: "b" * 50, 3: "c" * 50}
    assert [list(p) for p in split_parts(pages, 100)] == [[1, 2], [3]]
    assert [list(p) for p in split_parts({1: "x" * 500}, 100)] == [[1]]  # a long page is never split


def test_parse_points_keeps_only_existing_pages():
    raw = ("Here are the notes:\nTITLE: T\n[p. 1, 9] A\n- **[p. 2]** B with \"quotes\"\n2. [pp. 1-2] C\n"
           "[p. 9] D\n[p. 1]\nno marker line")
    title, points = parse_points(raw, {1, 2})
    assert title == "T"
    assert [(p.text, p.pages) for p in points] == [("A", [1]), ('B with "quotes"', [2]), ("C", [1, 2]), ("D", [])]


def test_summarize_checks_numbers_against_the_cited_page(assistant):
    llm = FakeLLM("TITLE: Linear models\n[p. 2] Lab 2 used a learning rate of 0.01 for 500 iterations.\n"
                  "[p. 2] Lab 2 used a learning rate of 0.1.\n[p. 3] Logistic regression uses the sigmoid.")
    s = summarize(assistant.store, llm, L2)
    assert s.calls == 1 and s.title == "Linear models"
    assert [p.ok for p in s.points] == [True, False, True]
    assert s.points[1].unsupported_numbers == ["0.1"]
    assert "[p. 1]" in llm.calls[0][1] and "same language as the lecture" in llm.calls[0][1]
    assert f"({L2}, p. 2)" in s.markdown()


def test_summarize_long_lecture_in_parts_and_language(assistant):
    llm = FakeLLM(lambda system, user: f"[p. {user.split('[p. ')[1][0]}] x")
    s = summarize(assistant.store, llm, L2, language="Russian", max_chars=10)
    assert s.calls == 3 and [p.pages for p in s.points] == [[1], [2], [3]]
    assert "in Russian" in llm.calls[0][1]


def test_summarize_retries_once_then_fails(assistant):
    llm = FakeLLM("no json")
    with pytest.raises(SummaryError):
        summarize(assistant.store, llm, L2)
    assert len(llm.calls) == 2


def test_summarize_unknown_file(assistant):
    with pytest.raises(SummaryError):
        summarize(assistant.store, FakeLLM(), "missing.pdf")


def test_summarize_raises_the_token_limit_only_for_the_notes(assistant):
    seen = []

    class LimitedLLM(FakeLLM):
        max_tokens = 900

        def chat(self, system, user):
            seen.append(self.max_tokens)
            return "[p. 1] x"

    llm = LimitedLLM()
    summarize(assistant.store, llm, L2)
    assert seen == [2500] and llm.max_tokens == 900
