import json
import re

import httpx

from ..core.config import settings
from .provider import AIProvider


def _extract_json(text: str) -> dict | None:
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    return None


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL
        self.base = "https://generativelanguage.googleapis.com/v1beta"

    def _request(self, system: str, user: str, max_tokens: int) -> str:
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        url = f"{self.base}/models/{self.model}:generateContent"
        body = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": system + "\n\n" + user},
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": max_tokens,
            },
        }
        resp = httpx.post(
            url,
            params={"key": self.api_key},
            json=body,
            timeout=90,
        )
        resp.raise_for_status()
        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini returned no candidates")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts)

    def chat(self, system: str, user: str, max_tokens: int = 1500) -> str:
        return self._request(system, user, max_tokens).strip()

    def generate_json(self, system: str, user: str, schema_hint: str) -> dict | None:
        for _ in range(2):
            try:
                text = self._request(system, user, max_tokens=2048)
                parsed = _extract_json(text)
                if parsed is not None:
                    return parsed
            except Exception:
                continue
        return None


class OllamaProvider(AIProvider):
    name = "ollama"

    def __init__(self):
        self.base = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL

    def _request(self, system: str, user: str, max_tokens: int) -> str:
        resp = httpx.post(
            f"{self.base}/api/chat",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                "options": {"num_predict": max_tokens},
            },
            timeout=180,
        )
        resp.raise_for_status()
        return resp.json().get("message", {}).get("content", "")

    def chat(self, system: str, user: str, max_tokens: int = 1500) -> str:
        return self._request(system, user, max_tokens).strip()

    def generate_json(self, system: str, user: str, schema_hint: str) -> dict | None:
        for _ in range(2):
            try:
                text = self._request(system, user, max_tokens=2048)
                parsed = _extract_json(text)
                if parsed is not None:
                    return parsed
            except Exception:
                continue
        return None
