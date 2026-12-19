"""Provider-neutral contracts, registry, and optional adapters."""

from .base import AIProvider, ProviderCapabilities, ProviderRequest, ProviderResponse
from .registry import ProviderRegistry
from .gemini import GeminiProvider, GeminiProviderError

__all__ = [
    "AIProvider", "ProviderCapabilities", "ProviderRequest", "ProviderResponse",
    "ProviderRegistry", "GeminiProvider", "GeminiProviderError",
]
