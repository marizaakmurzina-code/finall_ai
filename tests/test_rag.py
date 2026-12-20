from conftest import SAMPLE_DIR, FakeLLM
from study_assistant.rag import NOT_FOUND, StudyAssistant, extract_citations, format_context
from study_assistant.vector_store import RetrievedChunk


def _chunk(src, page):
    return RetrievedChunk(source=src, page=page, text=f"text {src} {page}", distance=0.1)


def test_ingest_indexes_all_sample_files(assistant):
    assert len(assistant.store.sources()) == 4
    assert assistant.store.count() > 12


def test_reingest_replaces_instead_of_duplicating(assistant):
    before = assistant.store.count()
    assistant.ingest_file(SAMPLE_DIR / "lecture01_intro_ml.pdf")
    assert assistant.store.count() == before


def test_retrieval_finds_course_fact(assistant):
    hits = assistant.retrieve("When are office hours and in which room?")
    assert any(h.source == "lecture01_intro_ml.pdf" and h.page == 3 for h in hits)


def test_search_can_be_limited_to_one_file(assistant):
    hits = assistant.retrieve("learning rate", source="lecture04_neural_networks.pdf")
    assert hits and all(h.source == "lecture04_neural_networks.pdf" for h in hits)


def test_ask_puts_numbered_sources_in_prompt_and_maps_citations(assistant, fake_llm):
    fake_llm.reply = "Office hours are on Tuesday [1]. Also see [99]."
    ans = assistant.ask("When are office hours?")
    system, user = fake_llm.calls[0]
    assert "[1] (" in user and "When are office hours?" in user
    assert len(ans.cited) == 1  # [99] does not exist and is ignored
    assert ans.citations[0] == ans.sources[0].citation


def test_ask_returns_not_found_when_nothing_relevant(store, settings):
    llm = FakeLLM()
    a = StudyAssistant(store, llm, settings)  # empty store
    ans = a.ask("anything")
    assert ans.text == NOT_FOUND and llm.calls == []


def test_distance_threshold_filters_chunks(assistant):
    assistant.settings.max_distance = 0.0
    assert assistant.retrieve("office hours") == []


def test_baseline_uses_no_context(assistant, fake_llm):
    assistant.ask_without_rag("What is ReLU?")
    system, user = fake_llm.calls[-1]
    assert user == "What is ReLU?"


def test_extract_and_format_helpers():
    chunks = [_chunk("a.pdf", 1), _chunk("b.pdf", 2)]
    assert "[2] (b.pdf, p. 2)" in format_context(chunks)
    assert extract_citations("x [2] y [2] z [1]", chunks) == [chunks[1], chunks[0]]
