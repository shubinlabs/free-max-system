# Provider architecture — quota-aware fallback MVP

## Current scope

The provider-neutral contract and registry remain vendor-independent. Groq is the active cloud integration for this development track because the user can access Groq. OpenRouter and Gemini remain optional adapters and are not prerequisites. Ollama remains intentionally deferred; this work does not install, download, or start local models.

## Groq adapter

- Python standard library only; no third-party dependency is required.
- Uses Groq's OpenAI-compatible chat-completions endpoint: POST https://api.groq.com/openai/v1/chat/completions.
- Reads the key from GROQ_API_KEY; optional model override: GROQ_MODEL.
- Defaults to openai/gpt-oss-20b.
- Uses Authorization: Bearer; the key is never placed in the URL, request metadata, or source control.
- Maps system prompt, user prompt, temperature, and max-token settings.
- Normalizes response text, returned model, and token usage into ProviderResponse.
- Availability checks local configuration only and make no network call.
- Every generation call requires explicit per-request consent: metadata={"allow_cloud": True}. Without it, the adapter fails before making a request.
- Error messages do not echo upstream response bodies or credentials.

## Quota Manager MVP

QuotaManager applies configurable, process-local rolling-window limits per provider:

- Optional maximum requests and tokens per window.
- Request slots are consumed before a provider call, so failed attempts still count against the local request budget. If a call fails before usage is known, its token estimate is conservatively retained rather than assuming zero usage.
- Estimated output tokens are reserved atomically before dispatch; normalized actual token usage replaces the matching reservation after success. Each reservation has an ID, so concurrent provider responses cannot overwrite another request's accounting. If usage is absent, the estimate remains charged.
- HTTP 429/rate-limit failures trigger a configurable local cooldown (30 seconds by default).
- Limits are local safety controls, not a live view of provider account quotas. State resets when the process restarts.

Example:

```python
from freemax.providers import QuotaLimit, QuotaManager

quotas = QuotaManager({
    "groq": QuotaLimit(max_requests=30, max_tokens=120_000, window_seconds=60),
})
```

## Fallback Engine MVP

FallbackEngine tries providers in the requested order (or registry order):

1. Skip providers that are not configured.
2. Skip cloud providers unless the individual request explicitly includes metadata={"allow_cloud": True}.
3. Skip providers whose local quota or cooldown blocks dispatch.
4. Reserve a request/token slot with a unique reservation ID, then try the provider; on provider runtime errors, record a sanitized failure and continue.
5. Return the first successful normalized ProviderResponse; otherwise raise FallbackError with provider-level reasons.

No paid provider is added automatically. Only providers explicitly registered by the application can be selected. The engine does not retry programming errors or silently grant cloud consent.

Example:

```python
from freemax.providers import FallbackEngine, ProviderRegistry, QuotaManager

engine = FallbackEngine(ProviderRegistry([groq, openrouter]), QuotaManager())
response = engine.generate(request, provider_order=["groq", "openrouter"])
```

## Privacy and free-tier boundaries

A cloud request must carry explicit per-request consent. Do not send sensitive content to a cloud provider without that consent. Provider availability checks are local configuration checks only. Free-tier limits vary by model/account and can change; verify current limits in each provider console. No paid services or paid fallback are configured by this MVP.

## Local setup and Groq live smoke test

1. Create a key in the Groq console: https://console.groq.com/keys
2. Set it only in the local shell or a local secret manager; do not paste it into chat or commit it:
   ```bash
   export GROQ_API_KEY="your-key"
   ```
3. Run the opt-in one-request test:
   ```bash
   python3 scripts/test_groq_live.py --allow-cloud
   ```

The script sends one fixed, non-sensitive prompt and never prints the key. A successful smoke test verifies the selected account/model at that moment; it does not guarantee ongoing availability or a fixed free quota.

## Verification

Unit tests mock provider boundaries and do not contact cloud APIs or consume provider quota. Run the full suite locally:

```bash
PYTHONPATH=. python3 -m unittest discover -s tests -v
```

The quota manager is in-memory and single-process. Reservation IDs prevent cross-request reconciliation races within the process. Persistent cross-process accounting, live provider quota discovery, adaptive token estimation, exponential backoff, and health-based routing are intentionally deferred. Programming errors are not swallowed as provider failures; the engine only falls back on RuntimeError from provider adapters.

## Routing boundary: task recommendations vs API provider selection

The existing freemax.router is the deterministic, local CLI router described in the MVP architecture. It classifies a human task and recommends an official website/tool workflow. It does not choose API adapters, inspect provider capabilities, or send task content to a model. The MVP therefore routes people, not API requests.

The provider layer is a separate, optional execution path:

1. An API-facing caller determines the request's required capability (for example, text_generation, image_input, or structured_output).
2. It uses ProviderRegistry.find(capability=...) to build the compatible candidate set. The registry excludes unavailable providers by default.
3. It passes only that compatible set and the desired priority order to FallbackEngine.
4. FallbackEngine handles availability re-checks, cloud consent, local quotas/cooldowns, provider errors, and ordered retry. It does not broaden the candidate set or override capability requirements.

Do not pass the full registry to fallback when a request has a capability requirement. If no provider supports the required capability, fail before dispatch; never try an incompatible provider as a fallback. Capability filtering is deliberately outside FallbackEngine, so fallback cannot silently weaken a request's requirements.

Integration-style unit tests cover the contract: incompatible providers are excluded before fallback, compatible providers retain their order, and an empty compatible set results in no provider calls. A dedicated production API Task Router/Provider Selector is not part of the current CLI MVP and should be introduced only when an API execution entry point is added.
