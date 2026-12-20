"""LLM client for any OpenAI-compatible chat-completions API."""
from __future__ import annotations

import re
import time
from typing import Protocol

from .config import Settings


class LLM(Protocol):
    def chat(self, system: str, user: str) -> str: ...


class LLMNotConfigured(RuntimeError):
    pass


class DailyLimitReached(RuntimeError):
    """The provider's daily quota is used up (Groq: "requests per day (RPD)" / "tokens per day (TPD)").
    Retrying within seconds cannot help, so it is raised at once, without the usual retries."""

    def __init__(self, model: str, retry_after: str | None, detail: str):
        super().__init__(detail)
        self.model = model
        self.retry_after = retry_after  # e.g. "14m24s" as sent by Groq, None if the message has no time


_DAILY_MARKERS = ("per day", "(rpd)", "(tpd)")
_RETRY_AFTER = re.compile(r"try again in ([0-9][0-9hms.]*)", re.IGNORECASE)


def _is_daily_limit(message: str) -> bool:
    text = message.lower()
    return any(marker in text for marker in _DAILY_MARKERS)


def _retry_after(message: str) -> str | None:
    match = _RETRY_AFTER.search(message)
    return match.group(1).rstrip(".") if match else None


class OpenAICompatibleLLM:
    def __init__(self, settings: Settings):
        if not settings.llm_api_key:
            raise LLMNotConfigured(
                "LLM_API_KEY is empty. Copy .env.example to .env and set LLM_BASE_URL, LLM_API_KEY, LLM_MODEL "
                "(for Ollama use LLM_API_KEY=ollama)."
            )
        from openai import OpenAI

        self.client = OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key, timeout=120)
        self.model = settings.llm_model
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens
        self.retries = settings.llm_retries
        self.retry_wait = 5.0  # seconds before the first retry; doubled each time

    def chat(self, system: str, user: str) -> str:
        """One chat completion. Free tiers answer 429 when a per-minute limit is hit, so rate-limit and
        connection errors are retried a few times (a daily-quota 429 is not retried: DailyLimitReached is
        raised at once, because waiting seconds cannot help); an explicit max_tokens keeps the request under
        "output tokens per minute" limits (Groq free tier: 1000 for some models)."""
        from openai import APIConnectionError, RateLimitError

        wait = self.retry_wait
        for attempt in range(self.retries + 1):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                )
                return (resp.choices[0].message.content or "").strip()
            except (RateLimitError, APIConnectionError) as exc:
                if isinstance(exc, RateLimitError) and _is_daily_limit(str(exc)):
                    raise DailyLimitReached(self.model, _retry_after(str(exc)), str(exc)) from exc
                if attempt == self.retries:
                    raise
                time.sleep(wait)
                wait *= 2
        raise RuntimeError("unreachable")  # pragma: no cover
