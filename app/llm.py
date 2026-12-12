"""Small provider-agnostic LLM client.

Providers:
  mock   - no model call; callers fall back to deterministic rules (used in CI)
  ollama - free local models via Ollama (https://ollama.com)
  openai - any OpenAI-compatible chat completions API
"""
from __future__ import annotations

import json
import re

import requests

from app import config


class LLMError(RuntimeError):
    pass


def is_enabled() -> bool:
    return config.LLM_PROVIDER in {"ollama", "openai"}


def chat(system: str, user: str, temperature: float = 0.0, timeout: int = 120) -> str:
    """Send one system + user message and return the model's text reply."""
    provider = config.LLM_PROVIDER
    if provider == "ollama":
        resp = requests.post(
            f"{config.OLLAMA_URL}/api/chat",
            json={
                "model": config.OLLAMA_MODEL,
                "stream": False,
                "options": {"temperature": temperature},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]
    if provider == "openai":
        if not config.OPENAI_API_KEY:
            raise LLMError("OPENAI_API_KEY is not set")
        resp = requests.post(
            f"{config.OPENAI_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {config.OPENAI_API_KEY}"},
            json={
                "model": config.OPENAI_MODEL,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=timeout,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    raise LLMError(f"LLM provider '{provider}' does not call a model")


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply (models often wrap it in prose)."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise LLMError("No JSON object found in model reply")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise LLMError(f"Model returned invalid JSON: {exc}") from exc
