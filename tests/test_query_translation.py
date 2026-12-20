"""A question in another language than the lectures is translated before the search."""
from conftest import FakeLLM
from study_assistant import prompts
from study_assistant.rag import _script

RU_QUESTION = "Когда проходят консультации и в какой аудитории?"
EN_QUESTION = "When are office hours and in which room?"


def _translator(system, user):
    return EN_QUESTION if system == prompts.TRANSLATE_SYSTEM else "Answer [1]."


def _translate_calls(llm):
    return [c for c in llm.calls if c[0] == prompts.TRANSLATE_SYSTEM]


def test_script_detection():
    assert _script("Что такое переобучение?") == "cyrillic"
    assert _script("What is overfitting?") == "latin"
    assert _script("Что такое dropout и зачем он нужен?") == "cyrillic"


def test_russian_question_about_english_lectures_is_translated(assistant):
    assistant.llm = FakeLLM(_translator)
    hits = assistant.search(RU_QUESTION)
    assert (hits[0].source, hits[0].page) == ("lecture01_intro_ml.pdf", 3)
    calls = _translate_calls(assistant.llm)
    assert len(calls) == 1 and RU_QUESTION in calls[0][1]


def test_translation_is_cached_per_question(assistant):
    assistant.llm = FakeLLM(_translator)
    assistant.search(RU_QUESTION)
    assistant.search(RU_QUESTION)
    assert len(_translate_calls(assistant.llm)) == 1


def test_same_language_question_is_not_translated(assistant):
    assistant.llm = FakeLLM(_translator)
    assistant.search(EN_QUESTION)
    assert _translate_calls(assistant.llm) == []


def test_translation_can_be_switched_off(assistant):
    assistant.llm = FakeLLM(_translator)
    assistant.settings.query_translation = "off"
    assistant.search(RU_QUESTION)
    assert assistant.llm.calls == []


def test_search_survives_a_translation_error(assistant):
    def broken(system, user):
        raise RuntimeError("API down")

    assistant.llm = FakeLLM(broken)
    assert len(assistant.search(RU_QUESTION)) == assistant.settings.top_k


def test_ask_uses_the_translated_search(assistant):
    assistant.llm = FakeLLM(_translator)
    assistant.settings.verify_answers = "off"
    answer = assistant.ask(RU_QUESTION)
    assert answer.citations == ["lecture01_intro_ml.pdf, p. 3"]
