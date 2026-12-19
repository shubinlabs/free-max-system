import unittest

from freemax.providers import (
    ProviderCapabilities,
    ProviderRegistry,
    ProviderRequest,
    ProviderResponse,
)


class FakeProvider:
    def __init__(self, name="fake", available=True, capabilities=None):
        self.name = name
        self._available = available
        self.capabilities = capabilities or ProviderCapabilities(text_generation=True)

    def is_available(self):
        return self._available

    def generate(self, request):
        return ProviderResponse(
            content=request.prompt,
            provider=self.name,
            model=request.model,
        )


class ProviderContractTests(unittest.TestCase):
    def test_request_and_response_are_provider_neutral(self):
        request = ProviderRequest(prompt="hello", model="test-model")
        response = FakeProvider().generate(request)
        self.assertEqual(response.content, "hello")
        self.assertEqual(response.provider, "fake")
        self.assertEqual(response.model, "test-model")

    def test_register_and_get_provider(self):
        provider = FakeProvider()
        registry = ProviderRegistry()
        registry.register(provider)
        self.assertIs(registry.get("fake"), provider)

    def test_duplicate_provider_is_rejected(self):
        registry = ProviderRegistry([FakeProvider()])
        with self.assertRaises(ValueError):
            registry.register(FakeProvider())

    def test_capability_discovery(self):
        text_provider = FakeProvider("text")
        image_provider = FakeProvider(
            "image",
            capabilities=ProviderCapabilities(text_generation=True, image_input=True),
        )
        registry = ProviderRegistry([text_provider, image_provider])
        self.assertEqual(
            [p.name for p in registry.find(capability="image_input")],
            ["image"],
        )

    def test_unavailable_provider_is_excluded_by_default(self):
        registry = ProviderRegistry([FakeProvider(available=False)])
        self.assertEqual(registry.find(capability="text_generation"), [])
        self.assertEqual(len(registry.list(available_only=False)), 1)

    def test_unknown_capability_is_rejected(self):
        registry = ProviderRegistry([FakeProvider()])
        with self.assertRaises(ValueError):
            registry.find(capability="telepathy")


if __name__ == "__main__":
    unittest.main()
