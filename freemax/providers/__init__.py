"""Provider-neutral contracts, registry, quota manager, fallback, and adapters."""

from .base import AIProvider, ProviderCapabilities, ProviderRequest, ProviderResponse
from .registry import ProviderRegistry
from .quota import QuotaLimit, QuotaManager, QuotaExceededError
from .fallback import FallbackEngine, FallbackError, ProviderAttempt
from .gemini import GeminiProvider, GeminiProviderError
from .openrouter import OpenRouterProvider, OpenRouterProviderError
from .groq import GroqProvider, GroqProviderError

__all__ = [
    "AIProvider", "ProviderCapabilities", "ProviderRequest", "ProviderResponse",
    "ProviderRegistry", "QuotaLimit", "QuotaManager", "QuotaExceededError",
    "FallbackEngine", "FallbackError", "ProviderAttempt",
    "GeminiProvider", "GeminiProviderError",
    "OpenRouterProvider", "OpenRouterProviderError",
    "GroqProvider", "GroqProviderError",
]
