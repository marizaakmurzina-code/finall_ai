import json

from conftest import FakeLLM
from study_assistant import prompts
from study_assistant.feedback import explain_mistakes, find_mistakes, parse_explanations, review_plan
from study_assistant.quiz import QuizQuestion

L2 = "lecture02_linear_models.pdf"


def _quiz():
    return [QuizQuestion("Learning rate in Lab 2?", ["0.1", "0.01", "1", "0.5"], 1, "", f"{L2}, p. 2"),
            QuizQuestion("Iterations in Lab 2?", ["50", "100", "500", "5000"], 2, "", f"{L2}, p. 2"),
            QuizQuestion("Logistic function?", ["ReLU", "sigmoid", "tanh", "step"], 1, "", f"{L2}, p. 3"),
            QuizQuestion("No source?", ["a", "b", "c", "d"], 0, "", "")]


def test_find_mistakes_counts_unanswered_as_wrong():
    mistakes = find_mistakes(_quiz(), ["0.1", "500", None, "a"])
    assert [(m.number, m.chosen, m.correct) for m in mistakes] == [(1, "0.1", "0.01"), (3, None, "sigmoid")]


def test_review_plan_groups_pages_most_mistakes_first(assistant):
    plan = review_plan(find_mistakes(_quiz(), ["1", "50", "ReLU", "b"]), assistant.store)
    assert [(it.citation, it.questions) for it in plan] == [(f"{L2}, p. 2", [1, 2]), (f"{L2}, p. 3", [3]), ("", [4])]
    assert "learning rate of 0.01" in plan[0].passage and plan[2].passage == ""


def test_explain_mistakes_one_call_with_source_page(assistant):
    reply = json.dumps({"items": [{"n": 1, "why": "The page says 0.01.", "review": "Lab 2, p. 2"},
                                  {"n": 7, "why": "not asked", "review": ""}]})
    llm = FakeLLM(reply)
    out = explain_mistakes(llm, find_mistakes(_quiz(), ["0.1", "500", "sigmoid", "a"]), assistant.store, "Russian")
    assert out == {1: {"why": "The page says 0.01.", "review": "Lab 2, p. 2"}}
    assert len(llm.calls) == 1 and llm.calls[0][0] == prompts.FEEDBACK_SYSTEM
    assert "learning rate of 0.01" in llm.calls[0][1] and "Student chose: 0.1" in llm.calls[0][1]
    assert "in Russian" in llm.calls[0][1]


def test_no_mistakes_no_call(assistant):
    llm = FakeLLM()
    assert explain_mistakes(llm, [], assistant.store) == {}
    assert llm.calls == []


def test_parse_explanations_bad_output():
    assert parse_explanations("sorry", [1]) == {}
    assert parse_explanations('{"items": [{"n": "x"}]}', [1]) == {}
