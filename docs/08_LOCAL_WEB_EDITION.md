# FREE MAX Local Web Edition — MVP

## Scope

The Local Web Edition is a dependency-free local web application served by Python's standard-library HTTP server. It is designed to run on the owner's Mac and binds only to loopback (127.0.0.1 or localhost). It is not a public web server.

## Start

From the repository root, using Python 3.10 or newer:

```bash
python -m freemax.web
```

Open http://127.0.0.1:8765. Stop the server with Ctrl+C. Set FREE_MAX_PORT or pass --port to change the port.

No third-party packages, Docker, paid services, API keys, or model downloads are required for task routing and the web UI.

## MVP features

- Local browser interface with task entry.
- POST /api/route calls the existing deterministic Task Router and returns category, primary/fallback tools, workflow, and verification reminder.
- GET /api/health reports local server health.
- GET /api/providers reports provider registration and local configuration only; it does not call provider APIs.
- POST /api/chat uses the text-generation capability filter before invoking the quota-aware Fallback Engine.
- The cloud-consent checkbox is unchecked by default and applies to one request. Without explicit consent, a cloud-only request is rejected before provider dispatch.
- The first configured cloud adapter is Groq, enabled only when GROQ_API_KEY is set in the local environment. No key is required to run the local UI or Task Router.

## Security boundaries

- Server refuses non-loopback bind addresses.
- Host and Origin checks mitigate DNS-rebinding and cross-origin browser requests.
- No CORS headers are enabled.
- Request bodies are limited to 32 KiB; task input is limited to 12,000 characters.
- Prompts are not written to server logs.
- API keys are read from environment variables by the existing provider adapter; never put them in HTML, browser JavaScript, or source control.
- Cloud generation is opt-in per request. Do not enable it for confidential or sensitive material.
- This MVP does not provide authentication or remote access; do not expose the server to a LAN or the public internet.

## Verification

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
```

The web tests use an injected fake provider and a loopback HTTP server. They do not contact external services or consume API quota.

## Deferred

Streaming, conversation persistence, file uploads, local-model runtime management, provider settings UI, multi-user access, authentication, remote hosting, and the Public Edition static build are not included in this first Local Web Edition slice.
