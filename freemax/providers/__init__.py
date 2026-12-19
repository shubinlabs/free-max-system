"""Provider-neutral contracts, registry, and optional adapters."""

from .base import AIProvider, ProviderCapabilities, ProviderRequest, ProviderResponse
from .registry import ProviderRegistry
from .gemini import GeminiProvider, GeminiProviderError
from .openrouter import OpenRouterProvider, OpenRouterProviderError

__all__ = [
    "AIProvider", "ProviderCapabilities", "ProviderRequest", "ProviderResponse",
    "ProviderRegistry", "GeminiProvider", "GeminiProviderError",
    "OpenRouterProvider", "OpenRouterProviderError",
]
