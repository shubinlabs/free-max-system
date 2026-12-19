# MVP architecture

## Goal
Provide a reliable, provider-independent workflow for everyday AI work without paid APIs.

## Components
1. **Primary interface:** ChatGPT Free, based on the user's confirmed access to chat, search, Deep Research, files, Projects, Thinking, image tools, and GitHub.
2. **AI backups:** Gemini Free and Claude Free for second opinions or when ChatGPT limits are reached. Both have usage limits.
3. **Research:** ChatGPT Search/Deep Research, Perplexity Standard, and Gemini Notebook for source-grounded work.
4. **Knowledge base:** Markdown files in GitHub Free or a local Git repository. Store decisions, evidence, and final outputs—not secrets.
5. **Task router:** A local, deterministic Python CLI. It recommends a workflow; it does not transmit task content.
6. **Local tools:** Python/Jupyter for repeatable transformations. Ollama is optional, not required for MVP.

## Flow
Task → local classification → primary tool → fallback if blocked → verification → Markdown record / GitHub commit.

## Non-goals for MVP
- No paid API calls.
- No browser automation or autonomous agent.
- No credentials or secrets.
- No automatic upload of user files.
- No complex database, vector store, or orchestration server.
- No claim that a web subscription includes API access.

The MVP routes people, not API requests.