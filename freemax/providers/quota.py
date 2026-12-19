"""In-memory rolling-window quota accounting for provider calls."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from threading import RLock
from time import monotonic
from typing import Callable
from uuid import uuid4


class QuotaExceededError(RuntimeError):
    """Raised when a provider's local request or token budget is exhausted."""


@dataclass(frozen=True)
class QuotaLimit:
    """Optional rolling-window limits. None means unlimited."""

    max_requests: int | None = None
    max_tokens: int | None = None
    window_seconds: float = 60.0

    def __post_init__(self) -> None:
        if self.max_requests is not None and self.max_requests < 1:
            raise ValueError("max_requests must be positive or None.")
        if self.max_tokens is not None and self.max_tokens < 1:
            raise ValueError("max_tokens must be positive or None.")
        if self.window_seconds <= 0:
            raise ValueError("window_seconds must be positive.")


class QuotaManager:
    """Process-local rolling-window limits; it never queries provider accounts.

    Failed attempts count toward request limits. Token estimates are reserved
    before dispatch and reconciled by reservation ID after a successful response.
    State is intentionally in-memory for MVP.
    """

    def __init__(
        self,
        limits: dict[str, QuotaLimit] | None = None,
        *,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._limits = dict(limits or {})
        self._clock = clock
        self._events: dict[str, deque] = {}
        self._cooldowns: dict[str, float] = {}
        self._lock = RLock()

    def _limit(self, provider: str) -> QuotaLimit:
        return self._limits.get(provider, QuotaLimit())

    def _prune(self, provider: str, now: float) -> deque:
        events = self._events.setdefault(provider, deque())
        cutoff = now - self._limit(provider).window_seconds
        while events and events[0][0] <= cutoff:
            events.popleft()
        return events

    def can_acquire(self, provider: str, *, estimated_tokens: int = 0) -> bool:
        if not provider or estimated_tokens < 0:
            raise ValueError("Provider name and non-negative token estimate are required.")
        with self._lock:
            now = self._clock()
            if self._cooldowns.get(provider, 0.0) > now:
                return False
            limit = self._limit(provider)
            events = self._prune(provider, now)
            if limit.max_requests is not None and len(events) >= limit.max_requests:
                return False
            used_tokens = sum(event[1] for event in events)
            if limit.max_tokens is not None and used_tokens + estimated_tokens > limit.max_tokens:
                return False
            return True

    def reserve(self, provider: str, *, estimated_tokens: int = 0) -> str | None:
        """Atomically reserve a request slot and return its reconciliation ID."""
        if not provider or estimated_tokens < 0:
            raise ValueError("Provider name and non-negative token estimate are required.")
        with self._lock:
            now = self._clock()
            if self._cooldowns.get(provider, 0.0) > now:
                return None
            limit = self._limit(provider)
            events = self._prune(provider, now)
            if limit.max_requests is not None and len(events) >= limit.max_requests:
                return None
            used_tokens = sum(event[1] for event in events)
            if limit.max_tokens is not None and used_tokens + estimated_tokens > limit.max_tokens:
                return None
            reservation_id = uuid4().hex
            events.append([now, estimated_tokens, reservation_id])
            return reservation_id

    def acquire(self, provider: str, *, estimated_tokens: int = 0) -> bool:
        """Backward-compatible boolean reservation API."""
        return self.reserve(provider, estimated_tokens=estimated_tokens) is not None

    def record_usage(
        self, provider: str, tokens: int, *, reservation_id: str | None = None
    ) -> None:
        """Reconcile one reservation; omitted IDs retain legacy latest-event behavior."""
        if tokens < 0:
            raise ValueError("Token usage must not be negative.")
        with self._lock:
            events = self._prune(provider, self._clock())
            if reservation_id is None:
                if events:
                    events[-1][1] = tokens
                return
            for event in events:
                if event[2] == reservation_id:
                    event[1] = tokens
                    return

    def set_cooldown(self, provider: str, seconds: float) -> None:
        if not provider or seconds < 0:
            raise ValueError("Provider name and non-negative cooldown are required.")
        with self._lock:
            self._cooldowns[provider] = self._clock() + seconds

    def snapshot(self, provider: str) -> dict[str, int | float | bool]:
        """Return current local accounting without exposing credentials."""
        with self._lock:
            now = self._clock()
            events = self._prune(provider, now)
            limit = self._limit(provider)
            return {
                "requests": len(events),
                "tokens": sum(event[1] for event in events),
                "cooldown_remaining": max(0.0, self._cooldowns.get(provider, 0.0) - now),
                "max_requests": limit.max_requests or 0,
                "max_tokens": limit.max_tokens or 0,
            }
