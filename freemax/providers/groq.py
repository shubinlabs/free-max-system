"""Groq chat-completions adapter using the Python standard library only."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Callable

from .base import ProviderCapabilities, ProviderRequest, ProviderResponse


class GroqProviderError(RuntimeError):
    """Raised when Groq rejects a request or returns an invalid response."""


class GroqProvider:
    """Optional Groq cloud provider; each request requires explicit cloud consent."""

    requires_cloud_consent = True
    name = "groq"
    capabilities = ProviderCapabilities(text_generation=True)
    DEFAULT_MODEL = "openai/gpt-oss-20b"
    API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 45.0,
        opener: Callable = urllib.request.urlopen,
    ) -> None:
        self._api_key = api_key if api_key is not None else os.getenv("GROQ_API_KEY")
        self.model = model or os.getenv("GROQ_MODEL") or self.DEFAULT_MODEL
        self.timeout = timeout
        self._opener = opener

    def is_available(self) -> bool:
        """Check local configuration only; never contacts Groq."""
        return bool(self._api_key and self._api_key.strip())

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        if not self.is_available():
            raise GroqProviderError("Groq is not configured: set GROQ_API_KEY.")
        if request.metadata.get("allow_cloud") is not True:
            raise GroqProviderError(
                "Cloud use was not approved. Set metadata={'allow_cloud': True} "
                "for this request only."
            )
        if not request.prompt.strip():
            raise ValueError("Prompt must not be empty.")

        model = request.model or self.model
        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model identifier must not be empty.")

        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})
        payload = {"model": model, "messages": messages}
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens

        http_request = urllib.request.Request(
            self.API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "User-Agent": "FREE-MAX/1.1.0 (https://github.com/shubinlabs/free-max-system)",
            },
            method="POST",
        )
        try:
            with self._opener(http_request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise GroqProviderError(f"Groq API HTTP {exc.code}.") from exc
        except urllib.error.URLError as exc:
            raise GroqProviderError(
                f"Groq API connection failed: {exc.reason}"
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise GroqProviderError("Groq API returned invalid JSON.") from exc

        choices = result.get("choices")
        content = ""
        if isinstance(choices, list) and choices:
            message = choices[0].get("message", {})
            content = message.get("content", "") if isinstance(message, dict) else ""
        if not isinstance(content, str) or not content.strip():
            raise GroqProviderError("Groq returned no text output.")

        usage_data = result.get("usage") or {}
        usage = {}
        for source, target in (
            ("prompt_tokens", "input_tokens"),
            ("completion_tokens", "output_tokens"),
            ("total_tokens", "total_tokens"),
        ):
            value = usage_data.get(source)
            if isinstance(value, int):
                usage[target] = value

        return ProviderResponse(
            content=content.strip(),
            provider=self.name,
            model=result.get("model") or model,
            usage=usage,
            raw_metadata={"id": result.get("id")},
        )
