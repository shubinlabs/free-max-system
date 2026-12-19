# Provider architecture — initial contract

## Purpose

Introduce a provider-neutral boundary so FREE MAX can use local and cloud models without coupling routing logic to a vendor SDK. This is an interface and discovery layer only; no provider API is called in this increment.

## Contract

- `AIProvider`: provider name, declared capabilities, availability check, and generation method.
- `ProviderRequest`: common prompt, optional system prompt/model/generation settings, and metadata.
- `ProviderResponse`: normalized text, provider/model identity, usage, and optional raw metadata.
- `ProviderCapabilities`: explicit feature flags for text, streaming, image input/generation, files, structured output, and tool calling.
- `ProviderRegistry`: unique registration, lookup, listing, availability filtering, and capability-based discovery.

## Safety and cost boundaries

- Registering or discovering a provider performs no network requests.
- No paid service is mandatory. Provider adapters must be optional and independently disableable.
- Credentials must not be stored in source control or request metadata. Local configuration will use environment variables or the operating system credential store.
- A provider must advertise only capabilities it actually supports.
- Availability means locally configured/reachable, not that free quota is guaranteed.
- Cloud consent, quota tracking, retries, and fallback policy belong in later layers, not in the provider contract.

## Next implementation increment

Add separate Ollama and Gemini adapters behind this contract, with configuration validation and mocked tests. Keep network calls out of unit tests. Verify actual Ollama connectivity locally and Gemini access only when the user supplies/configures their own API key.
