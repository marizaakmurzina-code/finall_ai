import httpx
import pytest
from openai import RateLimitError

from study_assistant.config import Settings
from study_assistant.llm import DailyLimitReached, LLMNotConfigured, OpenAICompatibleLLM


class _Msg:
    def __init__(self, content):
        self.message = type("M", (), {"content": content})()


class FakeCompletions:
    """Stands in for client.chat.completions: fails `fail` times with HTTP 429, then answers."""

    def __init__(self, fail=0, message="rate limit"):
        self.fail, self.calls, self.message = fail, [], message

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if len(self.calls) <= self.fail:
            resp = httpx.Response(429, request=httpx.Request("POST", "http://test"))
            raise RateLimitError(self.message, response=resp, body=None)
        return type("R", (), {"choices": [_Msg(" hello ")]})()


def make_llm(fail=0, retries=2, message="rate limit"):
    llm = OpenAICompatibleLLM(Settings(llm_api_key="test", llm_retries=retries, llm_max_tokens=123))
    fake = FakeCompletions(fail, message)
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


# Real Groq 429 texts (shortened), see agent-logs/raw/eval_run1_gpt-oss-120b_crashed.log
DAILY_429 = ("Error code: 429 - Rate limit reached for model `m` in organization `org_x` service tier `on_demand` "
             "on requests per day (RPD): Limit 100, Used 100, Requested 1. Please try again in 14m24s.")
MINUTE_429 = ("Error code: 429 - Rate limit reached for model `m` in organization `org_x` service tier `on_demand` "
              "on tokens per minute (TPM): Limit 6000, Used 5800, Requested 900. Please try again in 7.5s.")


def test_daily_limit_is_not_retried():
    llm, fake = make_llm(fail=5, retries=2, message=DAILY_429)
    with pytest.raises(DailyLimitReached) as info:
        llm.chat("s", "u")
    assert len(fake.calls) == 1  # no retries, no waiting
    assert info.value.retry_after == "14m24s"
    assert info.value.model == llm.model


def test_daily_token_limit_is_detected():
    llm, fake = make_llm(fail=5, message=DAILY_429.replace("requests per day (RPD)", "tokens per day (TPD)"))
    with pytest.raises(DailyLimitReached):
        llm.chat("s", "u")
    assert len(fake.calls) == 1


def test_daily_limit_without_time():
    llm, _ = make_llm(fail=5, message="Error code: 429 - limit reached on requests per day (RPD)")
    with pytest.raises(DailyLimitReached) as info:
        llm.chat("s", "u")
    assert info.value.retry_after is None


def test_minute_limit_is_still_retried():
    llm, fake = make_llm(fail=2, retries=2, message=MINUTE_429)
    assert llm.chat("s", "u") == "hello" and len(fake.calls) == 3
