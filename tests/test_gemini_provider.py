import json
import unittest
from unittest.mock import Mock

from freemax.providers import ProviderRegistry, ProviderRequest
from freemax.providers.gemini import GeminiProvider, GeminiProviderError


class FakeHTTPResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.payload


class GeminiProviderTests(unittest.TestCase):
    def test_unconfigured_provider_is_unavailable_without_network(self):
        self.assertFalse(GeminiProvider(api_key="").is_available())

    def test_cloud_consent_is_required_before_network(self):
        opener = Mock()
        provider = GeminiProvider(api_key="test-key", opener=opener)
        with self.assertRaises(GeminiProviderError):
            provider.generate(ProviderRequest(prompt="hello"))
        opener.assert_not_called()

    def test_generate_uses_common_contract_and_normalizes_response(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "candidates": [{"content": {"parts": [{"text": "Hello "}, {"text": "there"}]},
                           "finishReason": "STOP"}],
            "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2,
                              "totalTokenCount": 5},
        }))
        provider = GeminiProvider(api_key="test-key", opener=opener)
        registry = ProviderRegistry([provider])
        self.assertIs(registry.get("gemini"), provider)
        response = provider.generate(ProviderRequest(
            prompt="hello", system_prompt="Be concise", temperature=0.2,
            max_tokens=64, metadata={"allow_cloud": True},
        ))
        self.assertEqual(response.content, "Hello there")
        self.assertEqual(response.provider, "gemini")
        self.assertEqual(response.model, GeminiProvider.DEFAULT_MODEL)
        self.assertEqual(response.usage["total_tokens"], 5)
        req = opener.call_args.args[0]
        self.assertEqual(req.get_header("X-goog-api-key"), "test-key")
        sent = json.loads(req.data)
        self.assertEqual(sent["systemInstruction"]["parts"][0]["text"], "Be concise")
        self.assertEqual(sent["generationConfig"]["maxOutputTokens"], 64)

    def test_request_model_overrides_default(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "candidates": [{"content": {"parts": [{"text": "ok"}]}}]
        }))
        provider = GeminiProvider(api_key="test-key", opener=opener)
        response = provider.generate(ProviderRequest(
            prompt="hello", model="gemini-test", metadata={"allow_cloud": True}
        ))
        self.assertEqual(response.model, "gemini-test")
        self.assertIn("/gemini-test:generateContent", opener.call_args.args[0].full_url)

    def test_empty_response_is_reported(self):
        provider = GeminiProvider(api_key="test-key",
                                  opener=Mock(return_value=FakeHTTPResponse({"candidates": []})))
        with self.assertRaises(GeminiProviderError):
            provider.generate(ProviderRequest(prompt="hello", metadata={"allow_cloud": True}))


if __name__ == "__main__":
    unittest.main()
