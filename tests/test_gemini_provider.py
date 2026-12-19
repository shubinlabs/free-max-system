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

    def test_generate_uses_interactions_contract_and_normalizes_response(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "id": "interaction-123",
            "status": "completed",
            "output_text": "Hello there",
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
        self.assertEqual(response.raw_metadata["interaction_id"], "interaction-123")
        req = opener.call_args.args[0]
        self.assertEqual(req.get_header("X-goog-api-key"), "test-key")
        self.assertTrue(req.full_url.endswith("/v1beta/interactions"))
        sent = json.loads(req.data)
        self.assertEqual(sent["input"], "hello")
        self.assertEqual(sent["system_instruction"], "Be concise")
        self.assertEqual(sent["generation_config"]["max_output_tokens"], 64)
        self.assertIs(sent["store"], False)

    def test_request_model_overrides_default(self):
        opener = Mock(return_value=FakeHTTPResponse({"output_text": "ok"}))
        provider = GeminiProvider(api_key="test-key", opener=opener)
        response = provider.generate(ProviderRequest(
            prompt="hello", model="gemini-test", metadata={"allow_cloud": True}
        ))
        self.assertEqual(response.model, "gemini-test")
        self.assertEqual(json.loads(opener.call_args.args[0].data)["model"], "gemini-test")

    def test_text_is_extracted_from_model_output_steps(self):
        provider = GeminiProvider(api_key="test-key", opener=Mock(return_value=FakeHTTPResponse({
            "steps": [{"type": "model_output", "content": [
                {"type": "text", "text": "Hello from "},
                {"type": "text", "text": "steps"},
            ]}]
        })))
        response = provider.generate(ProviderRequest(
            prompt="hello", metadata={"allow_cloud": True}
        ))
        self.assertEqual(response.content, "Hello from steps")

    def test_empty_response_is_reported(self):
        provider = GeminiProvider(api_key="test-key",
                                  opener=Mock(return_value=FakeHTTPResponse({"steps": []})))
        with self.assertRaises(GeminiProviderError):
            provider.generate(ProviderRequest(prompt="hello", metadata={"allow_cloud": True}))


if __name__ == "__main__":
    unittest.main()
