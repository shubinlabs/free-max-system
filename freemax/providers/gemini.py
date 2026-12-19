"""Gemini Developer API adapter using the Python standard library only."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Callable

from .base import ProviderCapabilities, ProviderRequest, ProviderResponse


class GeminiProviderError(RuntimeError):
    """Raised when Gemini rejects a request or returns an invalid response."""


class GeminiProvider:
    """Optional cloud text provider. Each request requires explicit cloud consent."""

    name = "gemini"
    capabilities = ProviderCapabilities(text_generation=True)
    DEFAULT_MODEL = "gemini-3.5-flash-lite"
    API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 timeout: float = 30.0, opener: Callable = urllib.request.urlopen) -> None:
        self._api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL") or self.DEFAULT_MODEL
        self.timeout = timeout
        self._opener = opener

    def is_available(self) -> bool:
        """Check local configuration only; this method never contacts Google."""
        return bool(self._api_key and self._api_key.strip())

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        if not self.is_available():
            raise GeminiProviderError("Gemini is not configured: set GEMINI_API_KEY.")
        if request.metadata.get("allow_cloud") is not True:
            raise GeminiProviderError(
                "Cloud use was not approved. Set metadata={'allow_cloud': True} "
                "for this request only."
            )
        if not request.prompt.strip():
            raise ValueError("Prompt must not be empty.")

        model = request.model or self.model
        if not model or "/" in model or ":" in model:
            raise ValueError("Invalid Gemini model identifier.")

        payload = {"contents": [{"role": "user", "parts": [{"text": request.prompt}]}]}
        if request.system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": request.system_prompt}]}
        generation_config = {}
        if request.temperature is not None:
            generation_config["temperature"] = request.temperature
        if request.max_tokens is not None:
            generation_config["maxOutputTokens"] = request.max_tokens
        if generation_config:
            payload["generationConfig"] = generation_config

        url = f"{self.API_BASE}/{model}:generateContent"
        http_request = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self._api_key},
            method="POST",
        )
        try:
            with self._opener(http_request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise GeminiProviderError(f"Gemini API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise GeminiProviderError(f"Gemini API connection failed: {exc.reason}") from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise GeminiProviderError("Gemini API returned invalid JSON.") from exc

        try:
            candidate = result["candidates"][0]
            content = "".join(part.get("text", "") for part in candidate["content"]["parts"]).strip()
        except (KeyError, IndexError, TypeError) as exc:
            message = result.get("promptFeedback", {}).get("blockReason", "unknown")
            raise GeminiProviderError(
                f"Gemini returned no text candidate (reason: {message})."
            ) from exc
        if not content:
            raise GeminiProviderError("Gemini returned an empty text response.")

        usage_metadata = result.get("usageMetadata", {})
        usage = {}
        if isinstance(usage_metadata, dict):
            for source, target in (("promptTokenCount", "prompt_tokens"),
                                   ("candidatesTokenCount", "completion_tokens"),
                                   ("totalTokenCount", "total_tokens")):
                value = usage_metadata.get(source)
                if isinstance(value, int):
                    usage[target] = value
        return ProviderResponse(
            content=content, provider=self.name, model=model, usage=usage,
            raw_metadata={"finish_reason": candidate.get("finishReason")},
        )
