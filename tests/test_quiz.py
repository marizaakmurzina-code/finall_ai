import json

import pytest

from conftest import FakeLLM
from study_assistant.quiz import QuizParseError, generate_quiz, parse_quiz
from study_assistant.vector_store import RetrievedChunk

CHUNKS = [RetrievedChunk("l1.pdf", 2, "text", 0.1), RetrievedChunk("l2.pdf", 3, "text", 0.2)]


def _q(answer=1, options=4, source="S2"):
    return {"question": "Q?", "options": [f"o{i}" for i in range(options)], "answer": answer,
            "source": source, "explanation": "because"}


def test_parse_valid_json_with_fences():
    raw = "```json\n" + json.dumps({"questions": [_q()]}) + "\n```"
    quiz = parse_quiz(raw, CHUNKS)
    assert quiz[0].answer == 1 and quiz[0].source == "l2.pdf, p. 3"


def test_parse_json_surrounded_by_prose():
    raw = "Here is your quiz: " + json.dumps({"questions": [_q()]}) + " Good luck!"
    assert len(parse_quiz(raw, CHUNKS)) == 1


def test_parse_skips_malformed_questions():
    raw = json.dumps({"questions": [_q(), _q(answer=7), _q(options=3), {"question": "no options"}]})
    assert len(parse_quiz(raw, CHUNKS)) == 1


def test_parse_unknown_source_gives_empty_citation():
    assert parse_quiz(json.dumps([_q(source="S9")]), CHUNKS)[0].source == ""


@pytest.mark.parametrize("raw", ["not json at all", json.dumps({"questions": []}), "{broken"])
def test_parse_errors(raw):
    with pytest.raises(QuizParseError):
        parse_quiz(raw, CHUNKS)


def test_generate_quiz_end_to_end_with_fake_llm(assistant):
    llm = FakeLLM(json.dumps({"questions": [dict(_q(source="S1"), question=f"Q{i}?") for i in range(5)]}))
    quiz = generate_quiz(assistant.store, llm, n=3, topic="gradient descent")
    assert len(quiz) == 3
    assert "S1 (" in llm.calls[0][1]
    assert all(q.source for q in quiz)


def test_generate_quiz_random_sample_from_one_file(assistant):
    llm = FakeLLM(json.dumps({"questions": [_q(source="S1")]}))
    quiz = generate_quiz(assistant.store, llm, n=1, source="lecture03_model_evaluation.pdf", seed=1)
    assert quiz[0].source.startswith("lecture03_model_evaluation.pdf")


def test_generate_quiz_empty_store(store):
    with pytest.raises(QuizParseError):
        generate_quiz(store, FakeLLM(), n=2)


def test_options_are_shuffled_and_key_follows(assistant):
    raw = json.dumps({"questions": [{"question": f"Q{i}?", "options": ["right", "w1", "w2", "w3"], "answer": 0,
                                     "source": "S1", "explanation": "e"} for i in range(8)]})
    quiz = generate_quiz(assistant.store, FakeLLM(raw), n=8, topic="gradient descent", seed=3)
    assert all(q.options[q.answer] == "right" for q in quiz)
    assert len({q.answer for q in quiz}) > 1  # not always the same position


def test_large_quiz_is_generated_in_batches_of_three(assistant):
    # found in a live run: 10 questions in one call were cut off by the output-token limit
    counter = {"i": 0}

    def reply(system, user):
        counter["i"] += 1
        return json.dumps({"questions": [dict(_q(source="S1"), question=f"Q{counter['i']}-{j}?") for j in range(3)]})
    llm = FakeLLM(reply)
    quiz = generate_quiz(assistant.store, llm, n=10, source="lecture03_model_evaluation.pdf", seed=1)
    assert len(quiz) == 10 and len(llm.calls) == 4
    assert "Write 3 multiple-choice" in llm.calls[0][1] and "Write 1 multiple-choice" in llm.calls[3][1]


def test_one_broken_batch_does_not_lose_the_quiz(assistant):
    replies = iter(["not json", "still not json", json.dumps({"questions": [_q(source="S1")]})])
    llm = FakeLLM(lambda s, u: next(replies))
    quiz = generate_quiz(assistant.store, llm, n=4, source="lecture03_model_evaluation.pdf", seed=1)
    assert len(quiz) == 1 and len(llm.calls) == 3  # first batch tried twice, second batch once


def test_broken_json_is_requested_once_more(assistant):
    replies = iter(["{broken", json.dumps({"questions": [_q(source="S1")]})])
    llm = FakeLLM(lambda s, u: next(replies))
    assert len(generate_quiz(assistant.store, llm, n=1, topic="gradient descent")) == 1 and len(llm.calls) == 2


def test_duplicate_questions_are_removed(assistant):
    llm = FakeLLM(json.dumps({"questions": [_q(source="S1"), _q(source="S1")]}))
    assert len(generate_quiz(assistant.store, llm, n=2, topic="gradient descent")) == 1


def test_topic_outside_the_lectures_is_refused(assistant):
    from study_assistant.quiz import NoRelevantMaterial
    llm = FakeLLM(json.dumps({"questions": [_q(source="S1")]}))
    with pytest.raises(NoRelevantMaterial):
        generate_quiz(assistant.store, llm, n=2, topic="gradient descent", max_distance=0.0)
    assert llm.calls == []


def test_quiz_prompt_asks_for_the_language_of_the_excerpts(assistant):
    llm = FakeLLM(json.dumps({"questions": [_q(source="S1")]}))
    generate_quiz(assistant.store, llm, n=1, topic="gradient descent")
    assert "same language as the excerpts" in llm.calls[0][1]


def test_quiz_topic_uses_the_given_search(assistant):
    seen = []

    def search(query, k=None, source=None):
        seen.append(query)
        return assistant.store.search("gradient descent learning rate", k=k, source=source)

    llm = FakeLLM(json.dumps({"questions": [_q(source="S1")]}))
    quiz = generate_quiz(assistant.store, llm, n=1, topic="градиентный спуск", search=search)
    assert seen[0] == "градиентный спуск" and quiz[0].source.startswith("lecture02")


def test_quiz_language_option(assistant):
    llm = FakeLLM(json.dumps({"questions": [_q(source="S1")]}))
    generate_quiz(assistant.store, llm, n=1, topic="gradient descent", language="Kazakh")
    assert "in Kazakh" in llm.calls[0][1]
    generate_quiz(assistant.store, llm, n=1, topic="gradient descent")
    assert "same language as the excerpts" in llm.calls[1][1]


def test_topic_quiz_uses_only_the_best_matching_file(assistant):
    from study_assistant.quiz import select_chunks

    chunks = select_chunks(assistant.store, None, "learning rate gradient descent Lab 2", k=6)
    assert chunks and {c.source for c in chunks} == {chunks[0].source}
