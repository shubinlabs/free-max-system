import json
import unittest
from unittest.mock import Mock

from freemax.providers import ProviderRegistry, ProviderRequest
from freemax.providers.openrouter import OpenRouterProvider, OpenRouterProviderError


class FakeHTTPResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class OpenRouterProviderTests(unittest.TestCase):
    def test_unconfigured_provider_is_unavailable_without_network(self):
        self.assertFalse(OpenRouterProvider(api_key="").is_available())

    def test_cloud_consent_is_required_before_network(self):
        opener = Mock()
        provider = OpenRouterProvider(api_key="test-key", opener=opener)
        with self.assertRaises(OpenRouterProviderError):
            provider.generate(ProviderRequest(prompt="hello"))
        opener.assert_not_called()

    def test_generate_uses_chat_completions_and_normalizes_response(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "id": "chatcmpl-123",
            "model": "provider/model-free",
            "choices": [{"message": {"role": "assistant", "content": "Hello there"}}],
            "usage": {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10},
        }))
        provider = OpenRouterProvider(api_key="test-key", opener=opener)
        registry = ProviderRegistry([provider])
        self.assertIs(registry.get("openrouter"), provider)
        response = provider.generate(ProviderRequest(
            prompt="hello", system_prompt="Be concise", temperature=0.2,
            max_tokens=64, metadata={"allow_cloud": True},
        ))
        self.assertEqual(response.content, "Hello there")
        self.assertEqual(response.provider, "openrouter")
        self.assertEqual(response.model, "provider/model-free")
        self.assertEqual(response.usage["input_tokens"], 7)
        req = opener.call_args.args[0]
        self.assertEqual(req.get_header("Authorization"), "Bearer test-key")
        self.assertTrue(req.full_url.endswith("/chat/completions"))
        sent = json.loads(req.data)
        self.assertEqual(sent["model"], "openrouter/free")
        self.assertEqual(sent["messages"][0], {"role": "system", "content": "Be concise"})
        self.assertEqual(sent["messages"][1], {"role": "user", "content": "hello"})
        self.assertEqual(sent["max_tokens"], 64)

    def test_request_model_overrides_default(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "choices": [{"message": {"content": "ok"}}]
        }))
        provider = OpenRouterProvider(api_key="test-key", opener=opener)
        response = provider.generate(ProviderRequest(
            prompt="hello", model="vendor/model:free",
            metadata={"allow_cloud": True},
        ))
        self.assertEqual(response.model, "vendor/model:free")
        self.assertEqual(json.loads(opener.call_args.args[0].data)["model"], "vendor/model:free")

    def test_empty_response_is_reported(self):
        provider = OpenRouterProvider(
            api_key="test-key",
            opener=Mock(return_value=FakeHTTPResponse({"choices": []})),
        )
        with self.assertRaises(OpenRouterProviderError):
            provider.generate(ProviderRequest(prompt="hello", metadata={"allow_cloud": True}))

    def test_http_error_is_reported_without_echoing_response_body(self):
        import io
        import urllib.error

        opener = Mock(side_effect=urllib.error.HTTPError(
            OpenRouterProvider.API_URL, 429, "Too Many Requests",
            hdrs=None, fp=io.BytesIO(b'{"error":"private upstream detail"}'),
        ))
        provider = OpenRouterProvider(api_key="test-key", opener=opener)
        with self.assertRaisesRegex(OpenRouterProviderError, "HTTP 429") as raised:
            provider.generate(ProviderRequest(
                prompt="hello", metadata={"allow_cloud": True}
            ))
        self.assertNotIn("private upstream detail", str(raised.exception))

    def test_invalid_json_is_reported(self):
        class InvalidJSONResponse(FakeHTTPResponse):
            def __init__(self):
                self.payload = b"not-json"

        provider = OpenRouterProvider(
            api_key="test-key",
            opener=Mock(return_value=InvalidJSONResponse()),
        )
        with self.assertRaisesRegex(OpenRouterProviderError, "invalid JSON"):
            provider.generate(ProviderRequest(
                prompt="hello", metadata={"allow_cloud": True}
            ))


if __name__ == "__main__":
    unittest.main()
