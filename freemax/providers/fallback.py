"""Ordered provider execution with quota-aware fallback."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .base import AIProvider, ProviderRequest, ProviderResponse
from .quota import QuotaManager
from .registry import ProviderRegistry


class FallbackError(RuntimeError):
    """Raised when no eligible provider can complete a request."""

    def __init__(self, attempts: list["ProviderAttempt"]) -> None:
        self.attempts = tuple(attempts)
        summary = "; ".join(f"{item.provider}: {item.reason}" for item in attempts)
        super().__init__(summary or "No eligible AI provider is available.")


@dataclass(frozen=True)
class ProviderAttempt:
    provider: str
    reason: str


class FallbackEngine:
    """Try providers in order, respecting availability, consent, and local quotas."""

    def __init__(
        self,
        registry: ProviderRegistry,
        quota_manager: QuotaManager | None = None,
        *,
        rate_limit_cooldown: float = 30.0,
    ) -> None:
        if rate_limit_cooldown < 0:
            raise ValueError("rate_limit_cooldown must not be negative.")
        self.registry = registry
        self.quota_manager = quota_manager or QuotaManager()
        self.rate_limit_cooldown = rate_limit_cooldown

    def generate(
        self,
        request: ProviderRequest,
        *,
        provider_order: Iterable[str] | None = None,
    ) -> ProviderResponse:
        names = list(provider_order) if provider_order is not None else [
            provider.name for provider in self.registry.list(available_only=False)
        ]
        if not names:
            raise FallbackError([])

        attempts: list[ProviderAttempt] = []
        prompt_chars = len(request.prompt) + len(request.system_prompt or "")
        estimated_tokens = (request.max_tokens or 0) + (prompt_chars + 3) // 4
        for name in names:
            try:
                provider: AIProvider = self.registry.get(name)
            except KeyError:
                attempts.append(ProviderAttempt(name, "not registered"))
                continue

            if not provider.is_available():
                attempts.append(ProviderAttempt(name, "not configured"))
                continue
            if getattr(provider, "requires_cloud_consent", False) and (
                request.metadata.get("allow_cloud") is not True
            ):
                attempts.append(ProviderAttempt(name, "cloud consent not granted"))
                continue
            reservation_id = self.quota_manager.reserve(
                name, estimated_tokens=estimated_tokens
            )
            if reservation_id is None:
                attempts.append(ProviderAttempt(name, "local quota or cooldown exhausted"))
                continue

            try:
                response = provider.generate(request)
            except RuntimeError as exc:
                detail = str(exc)
                rate_limited = "HTTP 429" in detail or "rate limit" in detail.lower()
                reason = "rate limited (HTTP 429)" if rate_limited else (
                    f"{type(exc).__name__}: provider call failed"
                )
                attempts.append(ProviderAttempt(name, reason))
                if rate_limited:
                    self.quota_manager.set_cooldown(name, self.rate_limit_cooldown)
                continue

            actual_tokens = response.usage.get("total_tokens")
            if isinstance(actual_tokens, int) and not isinstance(actual_tokens, bool) and actual_tokens >= 0:
                self.quota_manager.record_usage(
                    name, actual_tokens, reservation_id=reservation_id
                )
            return response

        raise FallbackError(attempts)
