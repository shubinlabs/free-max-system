# FREE MAX SYSTEM — MVP 1.1.0

A free-first AI ecosystem that routes work between ChatGPT Free, free alternative AI services, research tools, and a portable knowledge base.

**Design constraints**
- No mandatory paid subscription or API.
- No single-provider dependency.
- Do not send confidential material to external AI services without an explicit decision.
- Preserve important decisions and outputs outside chat.
- Prefer ready-made tools over building infrastructure.
- Verify outputs and sources; more models do not automatically mean better answers.

## Quick start

Requires Python 3.10+; no third-party packages.

```bash
python -m freemax "Compare three approaches to learning Python"
```

Or:

```bash
python -m freemax --interactive
```

Run tests:

```bash
python -m unittest discover -s tests -v
```

## What this MVP does

1. Classifies a task using intent-first rules and transparent keyword scoring. Educational intent is checked before generic programming keywords.
2. Recommends a primary tool and a fallback.
3. Gives a short workflow and a verification reminder.
4. Runs fully locally; it does not call external APIs or upload data.

This is an intentionally small, safe router—not an autonomous agent. The user opens the recommended service and submits the task. API automation is excluded because free web subscriptions do not imply free API access.

## Security

- Never paste passwords, API keys, private keys, account numbers, or confidential customer data into public AI tools.
- Treat generated code and claims as untrusted until reviewed.
- Keep originals and backups of important files.
- No API keys are required or read by this project.


## Local Web Edition (experimental MVP)

Start the local browser interface with Python 3.10+:

```bash
python -m freemax.web
```

Then open http://127.0.0.1:8765. The server binds to localhost only. Task routing works without API keys; optional cloud generation requires a configured Groq key and explicit per-request consent. See [Local Web Edition documentation](docs/08_LOCAL_WEB_EDITION.md).

Run the complete test suite:

```bash
python -m unittest discover -s tests -v
```
