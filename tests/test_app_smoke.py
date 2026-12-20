"""Smoke test: the Streamlit app renders without an API key and can index the samples."""
import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")


def test_app_renders_and_loads_samples(monkeypatch, tmp_path):
    monkeypatch.setenv("EMBEDDING_BACKEND", "hash")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("CHROMA_DIR", str(tmp_path / "chroma"))
    at = st_testing.AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    assert any("LLM_API_KEY" in e.value for e in at.error)  # tells the user how to configure
    next(b for b in at.sidebar.button if b.label == "Load sample lectures").click().run()
    assert not at.exception
    assert any("6 file(s)" in c.value for c in at.sidebar.caption)


def test_quiz_review_and_notes_with_fake_llm(monkeypatch, tmp_path):
    """Quiz -> check -> what to review -> explain mistakes, and lecture notes, with a fake LLM."""
    import json

    from study_assistant import prompts
    from study_assistant.llm import OpenAICompatibleLLM

    def fake_chat(self, system, user):
        if system == prompts.QUIZ_SYSTEM:
            return json.dumps({"questions": [{"question": "Learning rate in Lab 2?", "options": ["0.1", "0.01", "1", "2"],
                                              "answer": 1, "source": "S1", "explanation": "From the lab."}]})
        if system == prompts.FEEDBACK_SYSTEM:
            return json.dumps({"items": [{"n": 1, "why": "The lab used 0.01.", "review": "Lab 2 paragraph"}]})
        if system == prompts.SUMMARY_SYSTEM:
            return "TITLE: Intro\n[p. 3] Final project is 40%.\n[p. 3] Final project is 77%."
        return "{}"

    import streamlit

    streamlit.cache_resource.clear()  # the first test cached an assistant without an LLM
    monkeypatch.setattr(OpenAICompatibleLLM, "chat", fake_chat)
    monkeypatch.setenv("EMBEDDING_BACKEND", "hash")
    monkeypatch.setenv("LLM_API_KEY", "fake")
    monkeypatch.setenv("CHROMA_DIR", str(tmp_path / "chroma"))
    at = st_testing.AppTest.from_file("../app.py", default_timeout=60).run()
    next(b for b in at.sidebar.button if b.label == "Load sample lectures").click().run()
    next(b for b in at.button if b.label == "Generate quiz").click().run()
    assert not at.exception
    at.radio(key="q0").set_value("0.1").run()
    next(b for b in at.button if b.label == "Check answers").click().run()
    assert any("0 / 1" in m.value for m in at.metric)
    assert any("What to review" in h.value for h in at.subheader)
    next(b for b in at.button if b.label == "Explain my mistakes").click().run()
    assert any("The lab used 0.01." in m.value for m in at.markdown)
    next(b for b in at.button if b.label == "Make study notes").click().run()
    assert not at.exception
    assert any("77" in w.value for w in at.warning)  # 77% is not on the cited page
