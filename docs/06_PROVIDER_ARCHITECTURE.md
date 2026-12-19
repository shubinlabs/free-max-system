# Provider architecture — OpenRouter adapter increment

## Current scope

The provider-neutral contract and registry remain vendor-independent. This increment adds **OpenRouter** as the first optional cloud provider because its free-model catalog exposes a zero-price API path and an OpenAI-compatible chat-completions interface. Gemini remains optional and is not required for FREE MAX operation. Ollama remains intentionally deferred; this work does not install, download, or start local models.

## OpenRouter adapter

- Uses Python standard library only; no mandatory SDK or extra package.
- Uses OpenRouter's OpenAI-compatible endpoint: `POST /api/v1/chat/completions`.
- Reads the key from `OPENROUTER_API_KEY`; optional model override: `OPENROUTER_MODEL`.
- Defaults to `openrouter/free`, which routes to an available free model. A specific model can be selected per request.
- Uses the `Authorization: Bearer` header; the key is never placed in the URL, request metadata, or source control.
- Maps system prompt, user prompt, temperature, and max-token settings.
- Normalizes response text, returned model, and token usage into `ProviderResponse`.
- Availability checks local configuration only and make no network call.
- Every generation call requires explicit per-request consent: `metadata={"allow_cloud": True}`. Without it, the adapter fails before making a request.
- Error messages do not echo upstream response bodies.

## Free-tier and privacy boundaries

OpenRouter currently lists free model variants with zero model pricing. Free variants are rate limited; current published limits are 20 requests per minute and 50 requests per day for accounts that have not purchased credits. Failed requests may count toward the daily cap. Limits, available models, provider routing, and terms can change. The free router must be configured to use only free variants; adding paid fallback models can create charges.

A free API allowance is not a service-level guarantee. Users must verify the selected model's current availability and data policies. Do not send sensitive content to a cloud provider unless the specific request has explicit cloud consent.

The user supplies their own key through a local environment variable or secure local configuration. Never commit the key or paste it into chat/GitHub.

## Other providers and deferred work

- Gemini remains an optional adapter; access to Gemini is not a project prerequisite.
- Groq is a candidate secondary adapter. Its free-plan limits are model- and organization-specific and will be evaluated separately.
- Ollama adapter and any local model runtime remain deferred at the user's request.
- Quota accounting, retry policy, and fallback orchestration are a later increment.
- Live OpenRouter API verification requires the user's locally configured key and explicit approval to send a real test request.

## Verification

Unit tests mock the HTTP boundary. They verify common-interface compatibility, request mapping, response normalization, unavailable configuration, and the cloud-consent gate. They do not contact OpenRouter or consume quota.

## Opt-in live smoke test

A live smoke-test script will be added after the local unit suite is run and the adapter is reviewed. The user must configure `OPENROUTER_API_KEY` locally; never request the key in chat.
