import json
import threading
import unittest
import urllib.error
import urllib.request

from freemax.providers.base import ProviderCapabilities, ProviderResponse
from freemax.providers.registry import ProviderRegistry
from freemax.web import create_server


class FakeProvider:
    name = "fake-cloud"
    capabilities = ProviderCapabilities(text_generation=True)
    requires_cloud_consent = True

    def __init__(self):
        self.calls = 0

    def is_available(self):
        return True

    def generate(self, request):
        self.calls += 1
        self.asserted_consent = request.metadata.get("allow_cloud")
        self.last_request = request
        return ProviderResponse(content="test response", provider=self.name,
                                model="fake-model", usage={"total_tokens": 7})


class LocalWebTests(unittest.TestCase):
    def setUp(self):
        self.provider = FakeProvider()
        self.server = create_server(port=0, registry=ProviderRegistry([self.provider]))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=3) as response:
            return response.status, response.read()

    def post(self, path, payload, host=None):
        request = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode(), method="POST",
            headers={"Content-Type": "application/json",
                     **({"Host": host} if host else {})},
        )
        return urllib.request.urlopen(request, timeout=3)

    def test_health_endpoint(self):
        status, body = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")

    def test_serves_local_interface(self):
        status, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"FREE MAX", body)
        self.assertIn(b"function renderMarkdown", body)
        self.assertIn(b"message-body", body)
        self.assertIn("Каждый запрос обрабатывается независимо".encode("utf-8"), body)

    def test_route_endpoint_never_calls_provider(self):
        with self.post("/api/route", {"task": "Explain Python decorators"}) as response:
            data = json.loads(response.read())
        self.assertEqual(data["route"]["category"], "learning")
        self.assertEqual(self.provider.calls, 0)

    def test_cloud_generation_requires_explicit_per_request_consent(self):
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post("/api/chat", {"task": "Summarize this text"})
        self.assertEqual(raised.exception.code, 403)
        self.assertEqual(self.provider.calls, 0)

    def test_cloud_generation_runs_only_after_explicit_consent(self):
        with self.post("/api/chat", {
            "task": "Summarize this text", "allow_cloud": True
        }) as response:
            data = json.loads(response.read())
        self.assertEqual(data["response"]["provider"], "fake-cloud")
        self.assertEqual(self.provider.calls, 1)
        self.assertTrue(self.provider.asserted_consent)
        self.assertEqual(self.provider.last_request.max_tokens, 2048)
        self.assertIn("достаточно подробные ответы", self.provider.last_request.system_prompt)

    def test_rejects_invalid_task(self):
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post("/api/route", {"task": "   "})
        self.assertEqual(raised.exception.code, 400)

    def test_rejects_untrusted_host_header(self):
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post("/api/route", {"task": "test"}, host="attacker.example")
        self.assertEqual(raised.exception.code, 403)

    def test_server_refuses_non_local_bind_address(self):
        with self.assertRaises(ValueError):
            create_server(host="0.0.0.0", port=0)


if __name__ == "__main__":
    unittest.main()
