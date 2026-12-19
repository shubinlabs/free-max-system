# Provider architecture — Gemini adapter increment

## Current scope

The provider-neutral contract and registry remain vendor-independent. This increment adds **Gemini Developer API** only. Ollama is intentionally deferred: no local model is downloaded, installed, started, or contacted, so this work adds no local-model load to the Mac.

## Gemini adapter

- Uses Python standard library only; no mandatory SDK or extra package.
- Uses Google's recommended **Interactions API**: `POST /v1beta/interactions`.
- Reads the key from `GEMINI_API_KEY`; optional model override: `GEMINI_MODEL`.
- Default model identifier: `gemini-3.5-flash-lite`; callers can override it per request.
- Uses the `x-goog-api-key` header; the key is never placed in URL, request metadata, or source control.
- Maps the common prompt, system prompt, temperature, and max-token settings into the API request.
- Normalizes generated text into `ProviderResponse`.
- Sets `store=false` on every request so prompts and responses are not retained as Interactions resources by default.
- Availability checks local configuration only and make no network call.
- Every generation call requires explicit per-request consent: `metadata={"allow_cloud": True}`. Without it, the adapter fails before making a request.
- Unit tests mock the HTTP boundary; they do not contact Google or consume quota.

## Free-tier and privacy boundaries

A valid API key does not guarantee free usage. Google controls model availability, quotas, rate limits, and billing eligibility; these can vary by account, region, and time. Verify the selected model's current quota and pricing in AI Studio before live testing. The adapter does not promise a permanently free quota and does not retry or silently switch providers.

The user must supply their own key through a local environment variable or secure local configuration. Never commit the key. Do not send user content to Gemini unless the specific request has explicit cloud consent.

## Deferred

- Ollama adapter and any local model runtime — deferred at the user's request.
- Quota accounting, retry policy, and fallback orchestration — later increment.
- Live Gemini API verification — requires the user's own configured key and explicit approval to send a real test request.

## Verification

The adapter tests mock the HTTP boundary and verify common-interface compatibility, request mapping, response normalization, unavailable configuration, privacy default (`store=false`), and the cloud-consent gate.
