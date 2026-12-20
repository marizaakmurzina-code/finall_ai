import httpx
import pytest
from openai import RateLimitError

from study_assistant.config import Settings
from study_assistant.llm import LLMNotConfigured, OpenAICompatibleLLM


class _Msg:
    def __init__(self, content):
        self.message = type("M", (), {"content": content})()


class FakeCompletions:
    """Stands in for client.chat.completions: fails `fail` times with HTTP 429, then answers."""

    def __init__(self, fail=0):
        self.fail, self.calls = fail, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if len(self.calls) <= self.fail:
            resp = httpx.Response(429, request=httpx.Request("POST", "http://test"))
            raise RateLimitError("rate limit", response=resp, body=None)
        return type("R", (), {"choices": [_Msg(" hello ")]})()


def make_llm(fail=0, retries=2):
    llm = OpenAICompatibleLLM(Settings(llm_api_key="test", llm_retries=retries, llm_max_tokens=123))
    fake = FakeCompletions(fail)
    llm.client = type("C", (), {"chat": type("Ch", (), {"completions": fake})()})()
    llm.retry_wait = 0.0
    return llm, fake


def test_missing_key_gives_clear_error():
    with pytest.raises(LLMNotConfigured):
        OpenAICompatibleLLM(Settings(llm_api_key=""))


def test_chat_sends_max_tokens_and_strips_answer():
    llm, fake = make_llm()
    assert llm.chat("sys", "user") == "hello"
    assert fake.calls[0]["max_tokens"] == 123
    assert [m["role"] for m in fake.calls[0]["messages"]] == ["system", "user"]


def test_rate_limit_is_retried():
    llm, fake = make_llm(fail=2)
    assert llm.chat("s", "u") == "hello" and len(fake.calls) == 3


def test_gives_up_after_configured_retries():
    llm, fake = make_llm(fail=5, retries=1)
    with pytest.raises(RateLimitError):
        llm.chat("s", "u")
    assert len(fake.calls) == 2
