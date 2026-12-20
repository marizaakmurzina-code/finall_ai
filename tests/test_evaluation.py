from pathlib import Path

from study_assistant.evaluation import (EvalItem, citation_scores, is_gold, key_fact_recall,
                                        load_questions, parse_judgement, retrieval_rank)
from study_assistant.vector_store import RetrievedChunk

ITEM = EvalItem(1, "course", "q", "ref", ["80", "42"], "l1.pdf", 2)


def test_question_set_is_complete():
    items = load_questions(Path(__file__).parent.parent / "eval" / "questions.jsonl")
    assert 25 <= len(items) <= 40
    assert len({i.id for i in items}) == len(items)
    assert {i.type for i in items} == {"course", "general"}


def test_key_fact_recall_with_alternatives():
    assert key_fact_recall("We use an 80/20 split, random_state=42", ITEM.key_facts) == 1.0
    assert key_fact_recall("80 percent", ITEM.key_facts) == 0.5
    assert key_fact_recall("L1 regularisation", ["l2|l1"]) == 1.0


def test_retrieval_rank_and_citations():
    gold = RetrievedChunk("l1.pdf", 2, "", 0.1)
    other = RetrievedChunk("l1.pdf", 3, "", 0.2)
    assert is_gold(gold, ITEM) and not is_gold(other, ITEM)
    assert retrieval_rank([other, gold], ITEM) == 2
    assert retrieval_rank([other], ITEM) is None
    assert citation_scores([gold, other], ITEM) == (True, 0.5)
    assert citation_scores([], ITEM) == (False, None)


def test_parse_judgement():
    assert parse_judgement("CORRECT")
    assert parse_judgement(" correct.")
    assert not parse_judgement("INCORRECT")
    assert not parse_judgement("The answer is incorrect")
