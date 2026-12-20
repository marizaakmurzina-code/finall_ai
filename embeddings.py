"""Embedding backends.

* ``onnx``: all-MiniLM-L6-v2 run locally through ONNX Runtime, shipped by
  Chroma. Downloads ~80 MB once to ``~/.cache/chroma``; no API key, no PyTorch.
* ``multilingual`` (default): paraphrase-multilingual-MiniLM-L12-v2 run locally through ONNX
  Runtime with the ``fastembed`` package (~220 MB download, no PyTorch). Use it for
  Russian / Kazakh lectures or for asking in Russian about English lectures.
* ``sentence-transformers``: any Hugging Face model via the sentence-transformers
  package (``pip install sentence-transformers``), chosen with EMBEDDING_MODEL. Use
  ``paraphrase-multilingual-MiniLM-L12-v2`` for Russian / Kazakh lectures, because
  all-MiniLM-L6-v2 is English-only.
* ``hash``: a deterministic bag-of-words hashing embedder. Quality is much lower,
  but it needs no download, so unit tests and offline demos use it.
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
import re
from typing import Protocol

_WORD = re.compile(r"[a-zа-яё0-9]+", re.IGNORECASE)


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class HashEmbedder:
    """Feature-hashing of unigrams + bigrams, L2-normalised."""

    def __init__(self, dim: int = 512):
        self.dim = dim

    def _index(self, token: str) -> int:
        return int(hashlib.md5(token.encode()).hexdigest(), 16) % self.dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            vec = [0.0] * self.dim
            words = [w.lower() for w in _WORD.findall(text)]
            tokens = words + [f"{a}_{b}" for a, b in zip(words, words[1:])]
            for tok in tokens:
                vec[self._index(tok)] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


class OnnxMiniLMEmbedder:
    def __init__(self):
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self._fn = DefaultEmbeddingFunction()

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self._fn(texts)]


class MultilingualEmbedder:
    MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    def __init__(self, model_name: str | None = None):
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:  # pragma: no cover
            raise ImportError("pip install fastembed to use EMBEDDING_BACKEND=multilingual") from exc
        # fastembed's own default is a temp folder that the system may clean (the 240 MB model
        # would then be downloaded again), so keep the model in a permanent place
        cache_dir = os.getenv("EMBEDDING_CACHE_DIR") or str(Path.home() / ".cache" / "study_assistant" / "fastembed")
        self._model = TextEmbedding(model_name or self.MODEL, cache_dir=cache_dir)

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for vec in self._model.embed(texts):
            norm = math.sqrt(float((vec * vec).sum())) or 1.0
            out.append([float(x) / norm for x in vec])
        return out


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover
            raise ImportError("pip install sentence-transformers to use this backend") from exc
        self._model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._model.encode(texts, normalize_embeddings=True).tolist()


def get_embedder(backend: str = "multilingual", model_name: str | None = None) -> Embedder:
    backend = (backend or "multilingual").lower()
    if backend == "multilingual":
        # EMBEDDING_MODEL may name another fastembed model; ignore sentence-transformers short names
        return MultilingualEmbedder(model_name if model_name and "/" in model_name else None)
    if backend in ("sentence-transformers", "st"):
        return SentenceTransformerEmbedder(model_name or "paraphrase-multilingual-MiniLM-L12-v2")
    if backend == "hash":
        return HashEmbedder()
    if backend == "onnx":
        return OnnxMiniLMEmbedder()
    raise ValueError(f"Unknown EMBEDDING_BACKEND '{backend}'. Use 'onnx', 'multilingual', 'sentence-transformers' or 'hash'.")
