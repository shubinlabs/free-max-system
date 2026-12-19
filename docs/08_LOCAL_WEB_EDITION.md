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

- Chat-style local browser interface with a centered conversation, message turns, a bottom composer, responsive layout, and a new-request control.
- Assistant output renders common Markdown safely as DOM text/elements: headings, paragraphs, emphasis, lists, quotes, inline code, and fenced code blocks. No third-party frontend runtime is loaded.
- The browser keeps the visible conversation only in the current tab; each request is sent independently and does not include previous turns as model context.
- POST /api/route calls the existing deterministic Task Router and returns category, primary/fallback tools, workflow, and verification reminder.
- GET /api/health reports local server health.
- GET /api/providers reports provider registration and local configuration only; it does not call provider APIs.
- POST /api/chat uses the text-generation capability filter before invoking the quota-aware Fallback Engine.
- Text generation uses the configured cloud provider automatically; there is no per-request consent checkbox. The interface clearly discloses cloud processing before the user submits a prompt.
- The first configured cloud adapter is Groq, enabled only when GROQ_API_KEY is set in the local environment. No key is required to run the local UI or Task Router.

## Security boundaries

- Server refuses non-loopback bind addresses.
- Host and Origin checks mitigate DNS-rebinding and cross-origin browser requests.
- No CORS headers are enabled.
- Request bodies are limited to 32 KiB; task input is limited to 12,000 characters.
- Prompts are not written to server logs.
- API keys are read from environment variables by the existing provider adapter; never put them in HTML, browser JavaScript, or source control.
- Cloud generation is automatic when a cloud provider is configured. Do not submit confidential or sensitive material.
- This MVP does not provide authentication or remote access; do not expose the server to a LAN or the public internet.

## Interface notes

The UI follows a familiar modern AI-chat layout while remaining a small static asset served by the local Python server. Cloud generation is automatic; the composer displays a persistent disclosure that prompts are sent to the configured cloud AI provider. The chat-like transcript is a visual session history only; multi-turn model context and persistent conversation storage are not implemented.

## Verification

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
```

The web tests use an injected fake provider and a loopback HTTP server. They do not contact external services or consume API quota.

## Deferred

Streaming, conversation persistence, file uploads, local-model runtime management, provider settings UI, multi-user access, authentication, remote hosting, and the Public Edition static build are not included in this first Local Web Edition slice.
