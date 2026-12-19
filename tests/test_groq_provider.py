import json
import unittest
from unittest.mock import Mock

from freemax.providers import ProviderRegistry, ProviderRequest
from freemax.providers.groq import GroqProvider, GroqProviderError


class FakeHTTPResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class GroqProviderTests(unittest.TestCase):
    def test_unconfigured_provider_is_unavailable_without_network(self):
        self.assertFalse(GroqProvider(api_key="").is_available())

    def test_cloud_consent_is_required_before_network(self):
        opener = Mock()
        provider = GroqProvider(api_key="test-key", opener=opener)
        with self.assertRaises(GroqProviderError):
            provider.generate(ProviderRequest(prompt="hello"))
        opener.assert_not_called()

    def test_generate_uses_chat_completions_and_normalizes_response(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "id": "chatcmpl-123",
            "model": "openai/gpt-oss-20b",
            "choices": [{"message": {"role": "assistant", "content": "Hello there"}}],
            "usage": {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10},
        }))
        provider = GroqProvider(api_key="test-key", opener=opener)
        registry = ProviderRegistry([provider])
        self.assertIs(registry.get("groq"), provider)
        response = provider.generate(ProviderRequest(
            prompt="hello", system_prompt="Be concise", temperature=0.2,
            max_tokens=64, metadata={"allow_cloud": True},
        ))
        self.assertEqual(response.content, "Hello there")
        self.assertEqual(response.provider, "groq")
        self.assertEqual(response.model, "openai/gpt-oss-20b")
        self.assertEqual(response.usage["input_tokens"], 7)
        req = opener.call_args.args[0]
        self.assertEqual(req.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(req.get_header("User-agent"), "FREE-MAX/1.1.0 (https://github.com/shubinlabs/free-max-system)")
        self.assertEqual(req.full_url, GroqProvider.API_URL)
        sent = json.loads(req.data)
        self.assertEqual(sent["model"], GroqProvider.DEFAULT_MODEL)
        self.assertEqual(sent["messages"][0], {"role": "system", "content": "Be concise"})
        self.assertEqual(sent["messages"][1], {"role": "user", "content": "hello"})
        self.assertEqual(sent["max_tokens"], 64)

    def test_request_model_overrides_default(self):
        opener = Mock(return_value=FakeHTTPResponse({
            "choices": [{"message": {"content": "ok"}}]
        }))
        provider = GroqProvider(api_key="test-key", opener=opener)
        response = provider.generate(ProviderRequest(
            prompt="hello", model="openai/gpt-oss-120b",
            metadata={"allow_cloud": True},
        ))
        self.assertEqual(response.model, "openai/gpt-oss-120b")
        self.assertEqual(json.loads(opener.call_args.args[0].data)["model"],
                         "openai/gpt-oss-120b")

    def test_http_error_is_reported_without_echoing_body(self):
        import io
        import urllib.error

        opener = Mock(side_effect=urllib.error.HTTPError(
            GroqProvider.API_URL, 429, "Too Many Requests",
            hdrs=None, fp=io.BytesIO(b'{"error":"sensitive detail"}'),
        ))
        provider = GroqProvider(api_key="test-key", opener=opener)
        with self.assertRaisesRegex(GroqProviderError, "HTTP 429") as raised:
            provider.generate(ProviderRequest(
                prompt="hello", metadata={"allow_cloud": True}
            ))
        self.assertNotIn("sensitive detail", str(raised.exception))

    def test_empty_response_is_reported(self):
        provider = GroqProvider(
            api_key="test-key",
            opener=Mock(return_value=FakeHTTPResponse({"choices": []})),
        )
        with self.assertRaises(GroqProviderError):
            provider.generate(ProviderRequest(prompt="hello", metadata={"allow_cloud": True}))


if __name__ == "__main__":
    unittest.main()
