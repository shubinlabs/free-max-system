"""Gemini Interactions API adapter using the Python standard library only."""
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
    """Optional cloud text provider. Requires explicit consent and disables storage."""

    requires_cloud_consent = True
    name = "gemini"
    capabilities = ProviderCapabilities(text_generation=True)
    DEFAULT_MODEL = "gemini-3.5-flash-lite"
    API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 timeout: float = 30.0, opener: Callable = urllib.request.urlopen) -> None:
        self._api_key = api_key if api_key is not None else os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL") or self.DEFAULT_MODEL
        self.timeout = timeout
        self._opener = opener

    def is_available(self) -> bool:
        """Check local configuration only; never contacts Google."""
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

        payload = {
            "model": model,
            "input": request.prompt,
            # Gemini Interactions stores data by default; opt out for privacy.
            "store": False,
        }
        if request.system_prompt:
            payload["system_instruction"] = request.system_prompt
        generation_config = {}
        if request.temperature is not None:
            generation_config["temperature"] = request.temperature
        if request.max_tokens is not None:
            generation_config["max_output_tokens"] = request.max_tokens
        if generation_config:
            payload["generation_config"] = generation_config

        http_request = urllib.request.Request(
            self.API_URL, data=json.dumps(payload).encode("utf-8"),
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

        content = result.get("output_text", "")
        if not isinstance(content, str) or not content.strip():
            # Be tolerant of REST responses exposing text only in model-output steps.
            chunks = []
            for step in result.get("steps", []):
                if step.get("type") != "model_output":
                    continue
                for block in step.get("content", []):
                    if block.get("type") == "text" and isinstance(block.get("text"), str):
                        chunks.append(block["text"])
            content = "".join(chunks).strip()
        if not content:
            status = result.get("status", "unknown")
            raise GeminiProviderError(
                f"Gemini returned no text output (interaction status: {status})."
            )

        return ProviderResponse(
            content=content, provider=self.name, model=model,
            raw_metadata={
                "interaction_id": result.get("id"),
                "status": result.get("status"),
                "stored": result.get("store", False),
            },
        )
