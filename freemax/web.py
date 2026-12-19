"""Local-only FREE MAX web interface and API (Python standard library)."""
from __future__ import annotations
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .providers import FallbackEngine, FallbackError, GroqProvider, ProviderRegistry, ProviderRequest
from .router import route_task

STATIC_DIR = Path(__file__).with_name("static")
MAX_BODY_BYTES = 32 * 1024

def build_provider_registry() -> ProviderRegistry:
    return ProviderRegistry([GroqProvider()])

def _json_bytes(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")

def create_server(host: str = "127.0.0.1", port: int = 8765,
                  registry: ProviderRegistry | None = None) -> ThreadingHTTPServer:
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("FREE MAX web server must bind to localhost only.")
    providers = registry if registry is not None else build_provider_registry()

    class Handler(BaseHTTPRequestHandler):
        server_version = "FREE-MAX-Local/1.0"
        sys_version = ""

        def log_message(self, fmt: str, *args) -> None:
            print("FREE MAX web:", fmt % args)

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload: dict) -> None:
            self._send(status, _json_bytes(payload), "application/json; charset=utf-8")

        def _local_request(self) -> bool:
            port_number = self.server.server_port
            allowed_hosts = {f"127.0.0.1:{port_number}", f"localhost:{port_number}"}
            if self.headers.get("Host", "") not in allowed_hosts:
                return False
            origin = self.headers.get("Origin")
            return origin is None or origin in {
                f"http://127.0.0.1:{port_number}", f"http://localhost:{port_number}"
            }

        def _read_json(self) -> dict:
            length = self.headers.get("Content-Length")
            if length is None:
                raise ValueError("Content-Length is required.")
            try:
                size = int(length)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length.") from exc
            if size < 0 or size > MAX_BODY_BYTES:
                raise ValueError("Request body is too large.")
            try:
                payload = json.loads(self.rfile.read(size).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Request body must be valid UTF-8 JSON.") from exc
            if not isinstance(payload, dict):
                raise ValueError("JSON request must be an object.")
            return payload

        def do_GET(self) -> None:
            if not self._local_request():
                self._json(403, {"error": "Local requests only."})
                return
            path = urlsplit(self.path).path
            if path in {"/", "/index.html"}:
                try:
                    content = (STATIC_DIR / "index.html").read_bytes()
                except OSError:
                    self._json(500, {"error": "Web interface asset is unavailable."})
                    return
                self._send(200, content, "text/html; charset=utf-8")
            elif path == "/api/health":
                self._json(200, {"status": "ok", "mode": "local", "version": "1.0.0"})
            elif path == "/api/providers":
                items = [{
                    "name": p.name, "available": bool(p.is_available()),
                    "capabilities": vars(p.capabilities),
                    "requires_cloud_consent": bool(getattr(p, "requires_cloud_consent", False))
                } for p in providers.list()]
                self._json(200, {"providers": items})
            elif path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
            else:
                self._json(404, {"error": "Not found."})

        def do_POST(self) -> None:
            if not self._local_request():
                self._json(403, {"error": "Local requests only."})
                return
            path = urlsplit(self.path).path
            if path not in {"/api/route", "/api/chat"}:
                self._json(404, {"error": "Not found."})
                return
            try:
                payload = self._read_json()
                task = payload.get("task")
                if not isinstance(task, str) or not task.strip():
                    raise ValueError("Task must be a non-empty string.")
                if len(task) > 12000:
                    raise ValueError("Task is too long (maximum 12,000 characters).")
                route = route_task(task)
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return

            route_data = {
                "category": route.category, "primary": route.primary,
                "fallback": route.fallback, "workflow": route.workflow,
                "verification": route.verification
            }
            if path == "/api/route":
                self._json(200, {"route": route_data})
                return

            candidates = providers.find(capability="text_generation")
            if not candidates:
                self._json(503, {"error": "No configured provider supports text generation.",
                                 "route": route_data})
                return
            allow_cloud = payload.get("allow_cloud") is True
            if not allow_cloud and all(
                getattr(p, "requires_cloud_consent", False) for p in candidates
            ):
                self._json(403, {"error": "Cloud use requires explicit consent for this request.",
                                 "route": route_data, "providers": [p.name for p in candidates]})
                return

            engine = FallbackEngine(ProviderRegistry(candidates))
            request = ProviderRequest(
                prompt=task,
                system_prompt=(
                    "Отвечай на языке запроса пользователя. Давай содержательные, "
                    "самодостаточные и достаточно подробные ответы: раскрывай ключевые "
                    "аспекты, объясняй важные шаги и не пропускай существенные детали. "
                    "Для простых вопросов отвечай кратко; для сложных задач, анализа, "
                    "обучения и инструкций используй структурированную развёрнутую форму. "
                    "Не добавляй повторов и не растягивай ответ без необходимости."
                ),
                max_tokens=2048,
                metadata={"allow_cloud": allow_cloud},
            )
            try:
                response = engine.generate(request)
            except FallbackError as exc:
                self._json(502, {"error": str(exc), "route": route_data})
                return
            self._json(200, {"route": route_data, "response": {
                "content": response.content, "provider": response.provider,
                "model": response.model, "usage": dict(response.usage)
            }})

    return ThreadingHTTPServer((host, port), Handler)

def main() -> None:
    parser = argparse.ArgumentParser(description="FREE MAX local web edition")
    parser.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "localhost"))
    parser.add_argument("--port", type=int, default=int(os.getenv("FREE_MAX_PORT", "8765")))
    args = parser.parse_args()
    server = create_server(args.host, args.port)
    print(f"FREE MAX Local Edition: http://{args.host}:{server.server_port}")
    print("Local-only server. Cloud API calls require per-request consent.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping FREE MAX Local Edition.")
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
