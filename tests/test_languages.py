"""Language detection and translation into several lecture languages (Kazakh, Russian, English)."""
import json
from pathlib import Path

from conftest import FakeLLM
from study_assistant import prompts
from study_assistant.rag import detect_language, parse_translations

DATA = Path(__file__).resolve().parent.parent / "data"
KK_QUESTION = "8-зертханалық жұмыста градиенттік бустинг моделінің MAE мәні қандай болды?"


def test_detect_language():
    assert detect_language("What is overfitting?") == "en"
    assert detect_language("Что такое переобучение?") == "ru"
    assert detect_language("Шамадан тыс оқыту дегеніміз не?") == "kk"
    assert detect_language("Что такое dropout и зачем он нужен?") == "ru"
    assert detect_language("Курста шешім ағашының максималды тереңдігі қандай?") == "kk"


def test_parse_translations_json_and_plain_text():
    raw = '```json\n{"en": "What is MAE?", "ru": "Что такое MAE?", "kk": ""}\n```'
    assert parse_translations(raw, ["en", "ru"]) == {"en": "What is MAE?", "ru": "Что такое MAE?"}
    assert parse_translations("What is MAE?", ["en"]) == {"en": "What is MAE?"}
    assert parse_translations("What is MAE?", ["en", "ru"]) == {}  # two targets need JSON
    assert parse_translations("{broken", ["en"]) == {}


def _multilingual(assistant):
    for folder in ("sample_lectures_ru", "sample_lectures_kk"):
        for pdf in sorted((DATA / folder).glob("*.pdf")):
            assistant.ingest_file(pdf)
    return assistant


def test_material_languages(assistant):
    assert assistant.material_languages() == {"en"}
    _multilingual(assistant)
    assert assistant.material_languages() == {"en", "ru", "kk"}
    assert assistant.material_languages("lecture06_time_series_kk.pdf") == {"kk"}


def test_kazakh_question_is_translated_into_both_other_languages_in_one_call(assistant):
    _multilingual(assistant)

    def reply(system, user):
        return json.dumps({"en": "What was the MAE of gradient boosting in Lab 8?",
                           "ru": "Какой MAE у градиентного бустинга в лабораторной 8?"})

    assistant.llm = FakeLLM(reply)
    assistant.search(KK_QUESTION)
    calls = [c for c in assistant.llm.calls if c[0] == prompts.TRANSLATE_SYSTEM]
    assert len(calls) == 1
    assert '"en"' in calls[0][1] and '"ru"' in calls[0][1] and '"kk"' not in calls[0][1]
    assert set(assistant._translations[KK_QUESTION]) == {"en", "ru"}


def test_question_about_one_file_in_its_own_language_is_not_translated(assistant):
    _multilingual(assistant)
    assistant.llm = FakeLLM("{}")
    assistant.search(KK_QUESTION, source="lecture06_time_series_kk.pdf")
    assert assistant.llm.calls == []


def test_reingested_file_language_is_recomputed(assistant):
    assistant.source_language("lecture01_intro_ml.pdf")
    assistant.ingest_pages([])  # no-op
    assert assistant._source_languages["lecture01_intro_ml.pdf"] == "en"
    assistant.ingest_file(DATA / "sample_lectures" / "lecture01_intro_ml.pdf")
    assert "lecture01_intro_ml.pdf" not in assistant._source_languages
