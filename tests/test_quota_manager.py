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

    def test_reservations_reconcile_their_own_event_out_of_order(self):
        manager = QuotaManager({"groq": QuotaLimit(max_tokens=200)})
        first = manager.reserve("groq", estimated_tokens=80)
        second = manager.reserve("groq", estimated_tokens=70)
        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        manager.record_usage("groq", 20, reservation_id=first)
        manager.record_usage("groq", 30, reservation_id=second)
        self.assertEqual(manager.snapshot("groq")["tokens"], 50)

    def test_unknown_or_expired_reservation_does_not_mutate_another_event(self):
        manager = QuotaManager({"groq": QuotaLimit(max_tokens=200)})
        reservation = manager.reserve("groq", estimated_tokens=40)
        manager.record_usage("groq", 15, reservation_id="not-the-reservation")
        self.assertEqual(manager.snapshot("groq")["tokens"], 40)
        manager.record_usage("groq", 10, reservation_id=reservation)
        self.assertEqual(manager.snapshot("groq")["tokens"], 10)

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
