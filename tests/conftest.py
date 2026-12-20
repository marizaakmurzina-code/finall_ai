import sys
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from study_assistant.config import Settings  # noqa: E402
from study_assistant.embeddings import HashEmbedder  # noqa: E402
from study_assistant.rag import StudyAssistant  # noqa: E402
from study_assistant.vector_store import VectorStore  # noqa: E402

SAMPLE_DIR = ROOT / "data" / "sample_lectures"


class FakeLLM:
    """Records prompts and returns a canned reply; no network calls in tests."""

    def __init__(self, reply="Answer [1]."):
        self.reply = reply
        self.calls = []

    def chat(self, system, user):
        self.calls.append((system, user))
        return self.reply(system, user) if callable(self.reply) else self.reply


@pytest.fixture
def settings():
    return Settings(llm_api_key="test", embedding_backend="hash", chroma_dir="", max_distance=1.5)


@pytest.fixture
def store():
    return VectorStore(HashEmbedder(), persist_dir=None, collection=f"test-{uuid.uuid4().hex[:8]}")


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def assistant(store, fake_llm, settings):
    a = StudyAssistant(store, fake_llm, settings)
    for pdf in sorted(SAMPLE_DIR.glob("*.pdf")):
        a.ingest_file(pdf)
    return a
