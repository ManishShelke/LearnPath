"""Configurable LLM provider adapter with timeouts, retries, and graceful fallback."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Type, TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMProviderAdapter:
    """Adapter supporting OpenAI, Gemini, Ollama, and OpenAI-compatible endpoints."""

    @property
    def configured_provider(self) -> str:
        provider = settings.LLM_PROVIDER
        if provider == "none":
            return "none"
        if provider == "auto":
            if settings.LLM_API_KEY:
                if settings.LLM_BASE_URL:
                    return "openai_compatible"
                if settings.LLM_MODEL.lower().startswith("gemini"):
                    return "gemini"
                return "openai"
            return "none"
        if provider in {"openai", "gemini", "openai_compatible"} and not settings.LLM_API_KEY:
            return "none"
        return provider

    @property
    def is_available(self) -> bool:
        return self.configured_provider != "none"

    def generate_text(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 900,
    ) -> Optional[str]:
        provider = self.configured_provider
        if provider == "none":
            return None

        for attempt in range(2):
            try:
                if provider in {"openai", "openai_compatible"}:
                    return self._call_openai_compat(system_prompt, messages, temperature, max_tokens)
                if provider == "gemini":
                    return self._call_gemini(system_prompt, messages, temperature, max_tokens)
                if provider == "ollama":
                    return self._call_ollama(system_prompt, messages, temperature, max_tokens)
            except Exception as exc:
                logger.warning("LLM call (%s) attempt %d failed: %s", provider, attempt + 1, exc)
        return None

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
        temperature: float = 0.2,
        max_tokens: int = 1200,
    ) -> Optional[T]:
        raw = self.generate_text(
            system_prompt=system_prompt + "\nRespond strictly with valid JSON matching the requested schema.",
            messages=[{"role": "user", "content": user_prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        if not raw:
            return None
        match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", raw)
        candidate = match.group(1) if match else raw
        try:
            data = json.loads(candidate)
            return schema.model_validate(data)
        except Exception as exc:
            logger.warning("LLM JSON validation failed: %s", exc)
            return None

    def _call_openai_compat(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        base_url = (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
        model = settings.LLM_MODEL or "gpt-4o-mini"
        payload = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
        }
        headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}", "Content-Type": "application/json"}
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(f"{base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return str(data["choices"][0]["message"]["content"]).strip()

    def _call_gemini(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        model = settings.LLM_MODEL or "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        contents = []
        for m in messages:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": m["content"]}]})
        payload: Dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        headers = {"x-goog-api-key": settings.LLM_API_KEY, "Content-Type": "application/json"}
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            return "\n".join(p.get("text", "") for p in parts).strip()

    def _call_ollama(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        base_url = (settings.LLM_BASE_URL or "http://localhost:11434").rstrip("/")
        model = settings.LLM_MODEL or "llama3.2"
        payload = {
            "model": model,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
            "messages": [{"role": "system", "content": system_prompt}, *messages],
        }
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(f"{base_url}/api/chat", json=payload)
            resp.raise_for_status()
            return str(resp.json()["message"]["content"]).strip()


llm_adapter = LLMProviderAdapter()
