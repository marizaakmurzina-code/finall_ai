import pytest

from study_assistant.config import Settings
from study_assistant.embeddings import get_embedder


def test_default_backend_is_multilingual_with_short_chunks(monkeypatch):
    for var in ("EMBEDDING_BACKEND", "CHUNK_SIZE", "CHUNK_OVERLAP", "MAX_DISTANCE", "TOP_K"):
        monkeypatch.delenv(var, raising=False)
    s = Settings()
    assert (s.embedding_backend, s.chunk_size, s.chunk_overlap, s.max_distance, s.top_k) == ("multilingual", 400, 80, 0.65, 8)


def test_english_backend_keeps_its_own_defaults(monkeypatch):
    monkeypatch.setenv("EMBEDDING_BACKEND", "onnx")
    for var in ("CHUNK_SIZE", "CHUNK_OVERLAP", "MAX_DISTANCE", "TOP_K"):
        monkeypatch.delenv(var, raising=False)
    s = Settings()
    assert (s.chunk_size, s.chunk_overlap, s.max_distance, s.top_k) == (800, 150, 0.8, 4)


def test_env_overrides_backend_defaults(monkeypatch):
    monkeypatch.setenv("CHUNK_SIZE", "300")
    assert Settings().chunk_size == 300


def test_unknown_backend_is_rejected():
    with pytest.raises(ValueError):
        get_embedder("nope")


def test_multilingual_model_is_kept_in_a_permanent_folder(monkeypatch, tmp_path):
    """fastembed's default cache is a temp folder that macOS cleans; we pass our own."""
    import fastembed

    seen = {}

    class FakeTextEmbedding:
        def __init__(self, model, cache_dir=None):
            seen.update(model=model, cache_dir=cache_dir)

    monkeypatch.setattr(fastembed, "TextEmbedding", FakeTextEmbedding)
    monkeypatch.delenv("EMBEDDING_CACHE_DIR", raising=False)
    get_embedder("multilingual")
    assert seen["cache_dir"].endswith("study_assistant/fastembed") or seen["cache_dir"].endswith("study_assistant\\fastembed")
    monkeypatch.setenv("EMBEDDING_CACHE_DIR", str(tmp_path))
    get_embedder("multilingual")
    assert seen["cache_dir"] == str(tmp_path)
