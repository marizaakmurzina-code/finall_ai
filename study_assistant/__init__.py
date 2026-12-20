"""AI Study Assistant: RAG over lecture PDFs + practice quiz generation."""
from __future__ import annotations

from .config import Settings, get_settings
from .embeddings import get_embedder
from .llm import LLMNotConfigured, OpenAICompatibleLLM
from .rag import StudyAssistant
from .vector_store import VectorStore


def build_assistant(settings: Settings | None = None, with_llm: bool = True) -> StudyAssistant:
    """Wire up embedder + Chroma store + LLM from environment settings."""
    settings = settings or get_settings()
    store = VectorStore(get_embedder(settings.embedding_backend, settings.embedding_model), settings.chroma_dir, settings.collection_name)
    llm = None
    if with_llm:
        try:
            llm = OpenAICompatibleLLM(settings)
        except LLMNotConfigured:
            llm = None
    return StudyAssistant(store, llm, settings)


__all__ = ["Settings", "get_settings", "build_assistant", "StudyAssistant", "VectorStore", "LLMNotConfigured"]
