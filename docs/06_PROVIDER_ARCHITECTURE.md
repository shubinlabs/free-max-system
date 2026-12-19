# Provider architecture — Groq and optional cloud adapters

## Current scope

The provider-neutral contract and registry remain vendor-independent. Groq is the active cloud integration for this development track because the user can access Groq. OpenRouter remains an optional adapter in the branch, but is not a prerequisite. Gemini remains optional and is not required for FREE MAX operation. Ollama remains intentionally deferred; this work does not install, download, or start local models.

## Groq adapter

- Uses Python standard library only; no third-party dependency is required.
- Uses Groq's OpenAI-compatible chat-completions endpoint: `POST https://api.groq.com/openai/v1/chat/completions`.
- Reads the key from `GROQ_API_KEY`; optional model override: `GROQ_MODEL`.
- Defaults to `openai/gpt-oss-20b`; a specific current model ID can be selected per request.
- Uses `Authorization: Bearer`; the key is never placed in the URL, request metadata, or source control.
- Maps system prompt, user prompt, temperature, and max-token settings.
- Normalizes response text, returned model, and token usage into `ProviderResponse`.
- Availability checks local configuration only and make no network call.
- Every generation call requires explicit per-request consent: `metadata={"allow_cloud": True}`. Without it, the adapter fails before making a request.
- Error messages do not echo upstream response bodies or credentials.

## Local setup and live smoke test

1. Create an API key in the Groq console: https://console.groq.com/keys
2. Set it only in the local shell or a local secret manager. Do not paste it into chat or commit it:
   ```bash
   export GROQ_API_KEY="your-key"
   ```
3. From the repository root, run the opt-in one-request test:
   ```bash
   python3 scripts/test_groq_live.py --allow-cloud
   ```
4. Optional: select a model ID from https://console.groq.com/docs/models:
   ```bash
   python3 scripts/test_groq_live.py --allow-cloud --model openai/gpt-oss-20b
   ```

The script sends one fixed, non-sensitive prompt, prints the model actually returned and token usage, and never prints the key. It refuses to make a request without both the local key and `--allow-cloud`. A successful smoke test verifies the selected account/model at that moment; it does not guarantee ongoing availability or a fixed free quota.

## Free-tier and privacy boundaries

Groq's Free tier is rate-limited. Limits depend on model and organization and can change; check the limits displayed in the user's Groq console before relying on specific RPM, RPD, TPM, or TPD values. HTTP 429 indicates a rate-limit condition. Do not configure paid services or paid model fallback without explicit approval.

A free API allowance is not a service-level guarantee. Users must verify the selected model's current availability and data policies. Do not send sensitive content to a cloud provider unless the specific request has explicit cloud consent.

## Other providers and deferred work

- OpenRouter remains an optional adapter, but the project does not depend on account access to it.
- Gemini remains optional; access to Gemini is not a project prerequisite.
- Ollama adapter and any local model runtime remain deferred at the user's request.
- Quota accounting, retry policy, and fallback orchestration are a later increment.

## Verification

Unit tests mock the HTTP boundary. They verify common-interface compatibility, request mapping, response normalization, unavailable configuration, cloud-consent enforcement, and error handling. They do not contact Groq or consume quota. Run the full suite locally:

```bash
python3 -m unittest discover -s tests -v
```
