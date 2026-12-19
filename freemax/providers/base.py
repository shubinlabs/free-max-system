"""Provider contracts shared by local and cloud AI adapters.

This module deliberately contains no network or provider-specific code.
"""
from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol, runtime_checkable


@dataclass(frozen=True)
class ProviderCapabilities:
    """Features a provider explicitly supports."""

    text_generation: bool = False
    streaming: bool = False
    image_input: bool = False
    image_generation: bool = False
    file_input: bool = False
    structured_output: bool = False
    tool_calling: bool = False


@dataclass(frozen=True)
class ProviderRequest:
    """Provider-neutral request. Keep secrets out of task/context metadata."""

    prompt: str
    system_prompt: str | None = None
    model: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProviderResponse:
    """Normalized response returned by every provider adapter."""

    content: str
    provider: str
    model: str | None = None
    usage: Mapping[str, int] = field(default_factory=dict)
    raw_metadata: Mapping[str, Any] = field(default_factory=dict)


@runtime_checkable
class AIProvider(Protocol):
    """Structural contract implemented by each provider adapter."""

    name: str
    capabilities: ProviderCapabilities

    def is_available(self) -> bool:
        """Return whether the provider can be used in the current environment."""

    def generate(self, request: ProviderRequest) -> ProviderResponse:
        """Generate a response or raise a provider-specific exception."""
