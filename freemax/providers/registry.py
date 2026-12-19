"""Provider registration and capability-based discovery."""
from __future__ import annotations

from typing import Iterable

from .base import AIProvider, ProviderCapabilities


class ProviderRegistry:
    """In-memory registry; registration never performs network requests."""

    def __init__(self, providers: Iterable[AIProvider] = ()) -> None:
        self._providers: dict[str, AIProvider] = {}
        for provider in providers:
            self.register(provider)

    def register(self, provider: AIProvider) -> None:
        name = getattr(provider, "name", "")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Provider must have a non-empty name.")
        if not isinstance(getattr(provider, "capabilities", None), ProviderCapabilities):
            raise TypeError("Provider capabilities must be ProviderCapabilities.")
        if name in self._providers:
            raise ValueError(f"Provider already registered: {name}")
        if not callable(getattr(provider, "is_available", None)):
            raise TypeError("Provider must implement is_available().")
        if not callable(getattr(provider, "generate", None)):
            raise TypeError("Provider must implement generate().")
        self._providers[name] = provider

    def get(self, name: str) -> AIProvider:
        try:
            return self._providers[name]
        except KeyError as exc:
            raise KeyError(f"Unknown provider: {name}") from exc

    def list(self, *, available_only: bool = False) -> list[AIProvider]:
        providers = list(self._providers.values())
        if available_only:
            providers = [p for p in providers if p.is_available()]
        return providers

    def find(
        self,
        *,
        capability: str | None = None,
        available_only: bool = True,
    ) -> list[AIProvider]:
        """Find providers supporting a named boolean capability."""
        if capability is not None and capability not in ProviderCapabilities.__dataclass_fields__:
            raise ValueError(f"Unknown capability: {capability}")
        candidates = self.list(available_only=available_only)
        if capability is None:
            return candidates
        return [
            provider for provider in candidates
            if getattr(provider.capabilities, capability)
        ]
