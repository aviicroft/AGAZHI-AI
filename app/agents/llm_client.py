"""Configurable OpenAI-compatible LLM client with safe deterministic fallback."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


def llm_chat_completion(
    system_prompt: str,
    messages: list[dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 350,
) -> tuple[str | None, dict[str, Any]]:
    """Call an OpenAI-compatible /chat/completions endpoint if configured.

    Returns (content, meta). When no API key is set or an error occurs, returns (None, meta)
    so callers gracefully use deterministic fallback logic.
    """
    if not settings.llm_enabled:
        return None, {"provider": "fallback", "reason": "LLM_API_KEY not configured"}

    endpoint = f"{settings.llm_base_url}/chat/completions"
    payload = {
        "model": settings.llm_model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system_prompt}, *messages],
    }
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=settings.llm_timeout_seconds) as client:
            response = client.post(endpoint, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            text = data["choices"][0]["message"]["content"].strip()
            return text, {"provider": "openai_compatible", "model": settings.llm_model}
    except Exception as exc:
        logger.warning("LLM call failed; falling back to deterministic logic: %s", exc)
        return None, {"provider": "fallback", "reason": f"LLM error: {type(exc).__name__}"}
