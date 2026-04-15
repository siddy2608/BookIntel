"""Thin wrapper around the OpenAI SDK configured to talk to LM Studio.

LM Studio exposes OpenAI-compatible endpoints at ``/v1/...``, so we can use
the stock ``openai`` SDK and just point ``base_url`` at localhost:1234. If you
ever swap to a cloud provider, change the env vars and nothing else moves.
"""
from __future__ import annotations

import os
from functools import lru_cache

from openai import OpenAI


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    return OpenAI(
        base_url=os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1"),
        api_key=os.getenv("LM_STUDIO_API_KEY", "lm-studio"),
    )


def model_name() -> str:
    return os.getenv("LM_STUDIO_MODEL", "meta-llama-3.1-8b-instruct")


def chat(messages: list[dict], temperature: float = 0.2, max_tokens: int = 512) -> str:
    """Send a chat-completions request to LM Studio and return the content string."""
    resp = _client().chat.completions.create(
        model=model_name(),
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content or ""
