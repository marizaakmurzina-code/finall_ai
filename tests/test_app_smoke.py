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
    assert any("4 file(s)" in c.value for c in at.sidebar.caption)
