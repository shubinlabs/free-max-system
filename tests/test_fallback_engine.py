import unittest

from freemax.providers.base import ProviderCapabilities, ProviderRequest, ProviderResponse
from freemax.providers.fallback import FallbackEngine, FallbackError
from freemax.providers.quota import QuotaLimit, QuotaManager
from freemax.providers.registry import ProviderRegistry


class FakeProvider:
    capabilities = ProviderCapabilities(text_generation=True)
    requires_cloud_consent = True

    def __init__(self, name, *, available=True, result=None, error=None, cloud=True):
        self.name = name
        self.available = available
        self.result = result
        self.error = error
        self.requires_cloud_consent = cloud
        self.calls = 0

    def is_available(self):
        return self.available

    def generate(self, request):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result or ProviderResponse(
            content=f"reply from {self.name}", provider=self.name,
            usage={"total_tokens": 12},
        )


class ImageOnlyProvider(FakeProvider):
    capabilities = ProviderCapabilities(image_input=True)


class FallbackEngineTests(unittest.TestCase):
    def setUp(self):
        self.request = ProviderRequest(
            prompt="hello", max_tokens=64, metadata={"allow_cloud": True}
        )

    def test_falls_back_after_provider_error(self):
        first = FakeProvider("first", error=RuntimeError("temporary failure"))
        second = FakeProvider("second")
        engine = FallbackEngine(ProviderRegistry([first, second]))
        response = engine.generate(self.request)
        self.assertEqual(response.provider, "second")
        self.assertEqual(first.calls, 1)
        self.assertEqual(second.calls, 1)

    def test_skips_provider_without_cloud_consent(self):
        first = FakeProvider("first")
        engine = FallbackEngine(ProviderRegistry([first]))
        with self.assertRaises(FallbackError) as raised:
            engine.generate(ProviderRequest(prompt="private"))
        self.assertIn("cloud consent not granted", str(raised.exception))
        self.assertEqual(first.calls, 0)

    def test_local_provider_does_not_require_cloud_consent(self):
        local = FakeProvider("local", cloud=False)
        response = FallbackEngine(ProviderRegistry([local])).generate(
            ProviderRequest(prompt="private")
        )
        self.assertEqual(response.provider, "local")
        self.assertEqual(local.calls, 1)

    def test_empty_registry_raises_actionable_fallback_error(self):
        with self.assertRaisesRegex(FallbackError, "No eligible AI provider"):
            FallbackEngine(ProviderRegistry()).generate(self.request)

    def test_skips_unavailable_provider(self):
        first = FakeProvider("first", available=False)
        second = FakeProvider("second")
        response = FallbackEngine(ProviderRegistry([first, second])).generate(self.request)
        self.assertEqual(response.provider, "second")
        self.assertEqual(first.calls, 0)

    def test_skips_provider_when_local_quota_is_exhausted(self):
        first = FakeProvider("first")
        second = FakeProvider("second")
        quotas = QuotaManager({"first": QuotaLimit(max_requests=1)})
        self.assertTrue(quotas.acquire("first"))
        response = FallbackEngine(
            ProviderRegistry([first, second]), quotas
        ).generate(self.request)
        self.assertEqual(response.provider, "second")
        self.assertEqual(first.calls, 0)

    def test_http_429_applies_cooldown_and_skips_provider_on_next_call(self):
        first = FakeProvider("first", error=RuntimeError("Provider API HTTP 429."))
        second = FakeProvider("second")
        engine = FallbackEngine(
            ProviderRegistry([first, second]), rate_limit_cooldown=60
        )
        response = engine.generate(self.request)
        self.assertEqual(response.provider, "second")
        self.assertGreater(
            engine.quota_manager.snapshot("first")["cooldown_remaining"], 0
        )
        first.error = None
        engine.generate(self.request)
        self.assertEqual(first.calls, 1)

    def test_unknown_provider_is_recorded_and_next_is_tried(self):
        second = FakeProvider("second")
        response = FallbackEngine(ProviderRegistry([second])).generate(
            self.request, provider_order=["missing", "second"]
        )
        self.assertEqual(response.provider, "second")

    def test_missing_usage_keeps_estimated_tokens_reserved(self):
        provider = FakeProvider(
            "provider", result=ProviderResponse(
                content="ok", provider="provider", usage={}
            )
        )
        engine = FallbackEngine(ProviderRegistry([provider]))
        engine.generate(self.request)
        self.assertEqual(engine.quota_manager.snapshot("provider")["tokens"], 66)

    def test_failed_attempt_keeps_estimate_when_actual_usage_is_unknown(self):
        provider = FakeProvider("provider", error=RuntimeError("temporary failure"))
        engine = FallbackEngine(ProviderRegistry([provider]))
        with self.assertRaises(FallbackError):
            engine.generate(self.request)
        self.assertEqual(engine.quota_manager.snapshot("provider")["tokens"], 66)

    def test_runtime_error_diagnostic_does_not_expose_exception_details(self):
        provider = FakeProvider(
            "provider", error=RuntimeError("secret response body must not leak")
        )
        with self.assertRaises(FallbackError) as raised:
            FallbackEngine(ProviderRegistry([provider])).generate(self.request)
        self.assertNotIn("secret response body", str(raised.exception))
        self.assertIn("provider call failed", str(raised.exception))

    def test_programming_errors_are_not_silently_retried(self):
        provider = FakeProvider("provider", error=ValueError("bug"))
        with self.assertRaisesRegex(ValueError, "bug"):
            FallbackEngine(ProviderRegistry([provider])).generate(self.request)
        self.assertEqual(provider.calls, 1)

    def test_capability_filtering_precedes_fallback_execution(self):
        image_only = ImageOnlyProvider("image-only")
        text_primary = FakeProvider(
            "text-primary", error=RuntimeError("temporary failure")
        )
        text_fallback = FakeProvider("text-fallback")
        registry = ProviderRegistry([image_only, text_primary, text_fallback])

        # Capability selection is a separate upstream step. Fallback receives
        # only providers that can satisfy this request's required capability.
        compatible = registry.find(capability="text_generation")
        engine = FallbackEngine(ProviderRegistry(compatible))
        response = engine.generate(self.request)

        self.assertEqual(response.provider, "text-fallback")
        self.assertEqual(image_only.calls, 0)
        self.assertEqual(text_primary.calls, 1)
        self.assertEqual(text_fallback.calls, 1)

    def test_no_provider_supporting_required_capability_never_dispatches(self):
        image_only = ImageOnlyProvider("image-only")
        registry = ProviderRegistry([image_only])
        compatible = registry.find(capability="text_generation")

        with self.assertRaisesRegex(FallbackError, "No eligible AI provider"):
            FallbackEngine(ProviderRegistry(compatible)).generate(self.request)
        self.assertEqual(image_only.calls, 0)


if __name__ == "__main__":
    unittest.main()
