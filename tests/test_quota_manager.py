import unittest

from freemax.providers.quota import QuotaLimit, QuotaManager


class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class QuotaManagerTests(unittest.TestCase):
    def test_request_limit_blocks_after_budget_is_consumed(self):
        manager = QuotaManager({"groq": QuotaLimit(max_requests=1)})
        self.assertTrue(manager.acquire("groq"))
        self.assertFalse(manager.acquire("groq"))
        self.assertEqual(manager.snapshot("groq")["requests"], 1)

    def test_token_limit_uses_estimate_and_actual_usage(self):
        manager = QuotaManager({"groq": QuotaLimit(max_tokens=100)})
        self.assertTrue(manager.acquire("groq", estimated_tokens=80))
        manager.record_usage("groq", 35)
        self.assertTrue(manager.can_acquire("groq", estimated_tokens=65))
        self.assertFalse(manager.can_acquire("groq", estimated_tokens=66))

    def test_rolling_window_expires_old_events(self):
        clock = FakeClock()
        manager = QuotaManager(
            {"groq": QuotaLimit(max_requests=1, window_seconds=10)},
            clock=clock,
        )
        self.assertTrue(manager.acquire("groq"))
        clock.advance(10)
        self.assertTrue(manager.acquire("groq"))

    def test_cooldown_expires(self):
        clock = FakeClock()
        manager = QuotaManager(clock=clock)
        manager.set_cooldown("groq", 5)
        self.assertFalse(manager.can_acquire("groq"))
        clock.advance(5)
        self.assertTrue(manager.can_acquire("groq"))

    def test_invalid_limits_are_rejected(self):
        with self.assertRaises(ValueError):
            QuotaLimit(max_requests=0)


if __name__ == "__main__":
    unittest.main()
