# Provider architecture — OpenRouter adapter

## Current scope

The provider-neutral contract and registry remain vendor-independent. OpenRouter is the first optional cloud provider. Gemini remains an optional adapter and is not required for FREE MAX operation. Ollama remains intentionally deferred; this work does not install, download, or start local models.

## OpenRouter adapter

- Uses Python standard library only; no mandatory SDK or extra package.
- Follows the official OpenRouter quickstart's OpenAI-compatible chat-completions API: `POST https://openrouter.ai/api/v1/chat/completions`.
- Reads the key from `OPENROUTER_API_KEY`; optional model override: `OPENROUTER_MODEL`.
- Defaults to `openrouter/free`, the Free Models Router. A specific model slug can be selected per request.
- Uses `Authorization: Bearer`; the key is never placed in the URL, request metadata, or source control.
- Maps system prompt, user prompt, temperature, and max-token settings.
- Normalizes response text, returned model, and token usage into `ProviderResponse`.
- Availability checks local configuration only and make no network call.
- Every generation call requires explicit per-request consent: `metadata={"allow_cloud": True}`. Without it, the adapter fails before making a request.
- Error messages do not echo upstream response bodies or credentials.

## Local setup and live smoke test

1. Create an API key at https://openrouter.ai/keys.
2. Set it only in the local shell or a local secret manager. Do not paste it into chat or commit it:
   ```bash
   export OPENROUTER_API_KEY="your-key"
   ```
3. From the repository root, run the opt-in one-request test:
   ```bash
   python3 scripts/test_openrouter_live.py --allow-cloud
   ```
4. Optional: select a model slug from https://openrouter.ai/models:
   ```bash
   python3 scripts/test_openrouter_live.py --allow-cloud --model openrouter/free
   ```

The script sends one fixed, non-sensitive prompt, prints the model actually returned and token usage, and never prints the key. It refuses to make a request without both the local key and `--allow-cloud`. A successful smoke test verifies the selected account/model at that moment; it does not guarantee ongoing availability or free quota.

## Free-tier and privacy boundaries

The `openrouter/free` router selects from currently available free models. Free model availability, account rate limits, routing, and terms can change. The current FAQ describes a daily free-model request allowance that depends on account credit-purchase history; check the live limits before relying on a fixed quota. Never add paid model fallbacks to a free-only configuration unless the user explicitly approves potential charges.

A free API allowance is not a service-level guarantee. Users must verify the selected model's current availability and data policies. Do not send sensitive content to a cloud provider unless the specific request has explicit cloud consent.

## Other providers and deferred work

- Gemini remains optional; access to Gemini is not a project prerequisite.
- Groq is a candidate secondary adapter. Its free-plan limits are model- and organization-specific and will be evaluated separately.
- Ollama adapter and any local model runtime remain deferred at the user's request.
- Quota accounting, retry policy, and fallback orchestration are a later increment.

## Verification

Unit tests mock the HTTP boundary. They verify common-interface compatibility, request mapping, response normalization, unavailable configuration, cloud-consent enforcement, and error handling. They do not contact OpenRouter or consume quota. Run the full suite locally:

```bash
python3 -m unittest discover -s tests -v
```
