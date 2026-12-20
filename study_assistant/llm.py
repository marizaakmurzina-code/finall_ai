"""LLM client for any OpenAI-compatible chat-completions API."""
from __future__ import annotations

import time
from typing import Protocol

from .config import Settings


class LLM(Protocol):
    def chat(self, system: str, user: str) -> str: ...


class LLMNotConfigured(RuntimeError):
    pass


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
        connection errors are retried a few times; an explicit max_tokens keeps the request under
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
            except (RateLimitError, APIConnectionError):
                if attempt == self.retries:
                    raise
                time.sleep(wait)
                wait *= 2
        raise RuntimeError("unreachable")  # pragma: no cover
