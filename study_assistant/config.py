"""Settings loaded from environment variables (and an optional .env file).

Nothing secret is hard-coded here. Copy `.env.example` to `.env` and fill it in.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # python-dotenv is optional at import time (tests do not need it)
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


# Defaults that depend on the embedding model (measured, see DECISIONS.md D7 and D12).
# The multilingual model reads only the first 128 tokens of a text, so its chunks must be shorter.
BACKEND_DEFAULTS = {
    "multilingual": {"chunk_size": 400, "chunk_overlap": 80, "max_distance": 0.65, "top_k": 8},
    "onnx": {"chunk_size": 800, "chunk_overlap": 150, "max_distance": 0.8, "top_k": 4},
}
_FALLBACK = BACKEND_DEFAULTS["onnx"]


def _backend() -> str:
    return os.getenv("EMBEDDING_BACKEND", "multilingual").lower()


def _default(key: str):
    return BACKEND_DEFAULTS.get(_backend(), _FALLBACK)[key]


@dataclass
class Settings:
    # LLM: any OpenAI-compatible endpoint (OpenAI, OpenRouter, Groq, Ollama, LM Studio ...)
    llm_base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1"))
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "meta-llama/llama-3.3-70b-instruct:free"))
    llm_temperature: float = field(default_factory=lambda: _float("LLM_TEMPERATURE", 0.1))
    llm_max_tokens: int = field(default_factory=lambda: _int("LLM_MAX_TOKENS", 900))
    llm_retries: int = field(default_factory=lambda: _int("LLM_RETRIES", 2))

    # Embeddings: "multilingual" = local paraphrase-multilingual-MiniLM-L12-v2 (default; RU/KZ/EN)
    #             "onnx" = local all-MiniLM-L6-v2 via Chroma (English only, best on English)
    #             "hash" = tiny offline hashing embedder (used by tests / no internet)
    #             "sentence-transformers" = any HF model (set EMBEDDING_MODEL), e.g. multilingual
    embedding_backend: str = field(default_factory=lambda: _backend())
    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", ""))

    # Storage + retrieval
    chroma_dir: str = field(default_factory=lambda: os.getenv("CHROMA_DIR", str(Path("storage") / "chroma")))
    collection_name: str = field(default_factory=lambda: os.getenv("COLLECTION_NAME", "lectures"))
    chunk_size: int = field(default_factory=lambda: _int("CHUNK_SIZE", _default("chunk_size")))
    chunk_overlap: int = field(default_factory=lambda: _int("CHUNK_OVERLAP", _default("chunk_overlap")))
    top_k: int = field(default_factory=lambda: _int("TOP_K", _default("top_k")))
    # cosine distance above which a chunk is considered irrelevant (0 = identical, 2 = opposite)
    # "llm" = a second LLM call checks that the answer is supported by the cited passages,
    # "numbers" = only the free numeric check, "off" = no check
    verify_answers: str = field(default_factory=lambda: os.getenv("VERIFY_ANSWERS", "llm").lower())
    max_distance: float = field(default_factory=lambda: _float("MAX_DISTANCE", _default("max_distance")))
    # "auto" = if the question and the materials are in different languages, one extra LLM call
    # translates the question before searching; "off" = never
    query_translation: str = field(default_factory=lambda: os.getenv("QUERY_TRANSLATION", "auto").lower())
    # "auto" = pages without a text layer (scans) are read with Tesseract OCR; "off" = never
    ocr: str = field(default_factory=lambda: os.getenv("OCR", "auto").lower())
    ocr_langs: str = field(default_factory=lambda: os.getenv("OCR_LANGS", "rus+kaz+eng"))


def get_settings() -> Settings:
    return Settings()
