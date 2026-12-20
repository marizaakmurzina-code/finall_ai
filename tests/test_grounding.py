from conftest import FakeLLM
from study_assistant.grounding import (Grounding, check_grounding, numbers_in, parse_verdict,
                                       unsupported_numbers)
from study_assistant.vector_store import RetrievedChunk

CHUNK = RetrievedChunk("l2.pdf", 2, "We used a learning rate of 0.01 for 500 iterations on 1,200 records. "
                                    "Коэффициент силуэта составил 0,62.", 0.2)


def test_numbers_ignore_citation_markers():
    assert numbers_in("Rate 0.01 for 500 steps [1][2].") == ["0.01", "500"]


def test_numbers_in_sources_are_supported_in_any_format():
    assert unsupported_numbers("0.010 rate, 500 iterations, 1200 records, silhouette 0.62 [1]", [CHUNK]) == []


def test_wrong_number_is_reported():
    assert unsupported_numbers("A learning rate of 0.05 for 500 iterations [1].", [CHUNK]) == ["0.05"]


def test_no_citation_status_and_off_mode():
    assert check_grounding("Some claim.", [], FakeLLM("SUPPORTED")).status == "no_citation"
    assert check_grounding("Some claim.", [], None, mode="off").status == "unchecked"


def test_wrong_number_fails_without_calling_llm():
    llm = FakeLLM("SUPPORTED")
    g = check_grounding("Rate 0.05 [1].", [CHUNK], llm)
    assert g.status == "unsupported" and g.unsupported_numbers == ["0.05"] and llm.calls == []


def test_llm_verdict_decides_when_numbers_match():
    assert check_grounding("Rate 0.01 [1].", [CHUNK], FakeLLM("SUPPORTED")).ok
    bad = check_grounding("The lab was run on Friday [1].", [CHUNK], FakeLLM("UNSUPPORTED"))
    assert bad.status == "unsupported" and bad.llm_verdict == "UNSUPPORTED"


def test_numbers_mode_does_not_call_llm():
    llm = FakeLLM("UNSUPPORTED")
    assert check_grounding("Rate 0.01 [1].", [CHUNK], llm, mode="numbers").ok and llm.calls == []


def test_checker_sees_only_cited_passages():
    llm = FakeLLM("SUPPORTED")
    check_grounding("Rate 0.01 [1].", [CHUNK], llm)
    assert "learning rate of 0.01" in llm.calls[0][1] and "Rate 0.01" in llm.calls[0][1] and "[1]" not in llm.calls[0][1].split("Answer to check:")[1]


def test_parse_verdict():
    assert parse_verdict("SUPPORTED") and parse_verdict(" supported.")
    assert not parse_verdict("UNSUPPORTED") and not parse_verdict("The answer is unsupported")


def test_ask_attaches_grounding(assistant, fake_llm):
    fake_llm.reply = lambda system, user: "SUPPORTED" if "fact checker" in system else "Office hours are on Tuesday [1]."
    ans = assistant.ask("When are office hours?")
    assert ans.grounding.ok and len(fake_llm.calls) == 2


def test_ask_flags_answer_without_citation(assistant, fake_llm):
    fake_llm.reply = "Office hours are on Tuesday."
    assert assistant.ask("When are office hours?").grounding.status == "no_citation"


def test_ask_survives_checker_api_error(assistant, fake_llm):
    def reply(system, user):
        if "fact checker" in system:
            raise RuntimeError("rate limit")
        return "Office hours are on Tuesday [1]."
    fake_llm.reply = reply
    ans = assistant.ask("When are office hours?")
    assert ans.text.startswith("Office hours") and isinstance(ans.grounding, Grounding)


def test_numbers_repeated_from_the_question_are_not_flagged():
    # found in a live run: "Lab 6" from the question was reported as an unsupported number
    assert unsupported_numbers("In Lab 6 the silhouette was 0,62 [1].", [CHUNK], question="Silhouette in Lab 6?") == []
    assert unsupported_numbers("In Lab 6 the silhouette was 0,62 [1].", [CHUNK]) == ["6"]


def test_sum_or_difference_of_source_numbers_is_accepted():
    two = [RetrievedChunk("a.pdf", 1, "Random forest reached 89% and logistic regression 84%.", 0.1)]
    assert unsupported_numbers("That is a difference of 5 percentage points [1].", two) == []
    assert unsupported_numbers("That is a difference of 7 percentage points [1].", two) == ["7"]


def test_answer_is_checked_against_the_whole_cited_page(assistant, fake_llm):
    # found in a live run: with short chunks the fact and its context are in different chunks of one page
    seen = {}

    def reply(system, user):
        if "fact checker" in system:
            seen["prompt"] = user
            return "SUPPORTED"
        return "Office hours are on Tuesday [1]."
    fake_llm.reply = reply
    ans = assistant.ask("When are office hours?")
    page = [c for c in assistant.store.get_source_chunks(ans.cited[0].source) if c.page == ans.cited[0].page]
    assert all(c.text in seen["prompt"] for c in page)
    assert "When are office hours?" in seen["prompt"]
