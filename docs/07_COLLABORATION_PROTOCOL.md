# FREE MAX Collaboration Protocol

**Status:** Active working protocol  
**Project:** FREE MAX SYSTEM  
**Repository:** https://github.com/shubinlabs/free-max-system  
**Current development branch:** `feature/provider-architecture`  
**Current pull request:** [#1 — Add provider adapters, quota manager, and fallback engine](https://github.com/shubinlabs/free-max-system/pull/1)

This document defines how the project owner and AI assistant collaborate so development stays fast, verifiable, secure, and under the owner's control.

## 1. Core working principles

1. **Deliver working changes, not just plans.** When the task and permissions are clear, inspect the project and implement the smallest useful change.
2. **MVP first.** Prefer a working, testable slice over speculative abstractions, premature generalization, or documentation-only progress.
3. **Inspect before changing.** Read the current repository state, active branch, relevant files, pull request, and latest CI results before editing.
4. **Preserve decisions.** Follow accepted architecture, constraints, and prior decisions. Do not reopen settled questions without new evidence or a concrete conflict.
5. **Minimize interruptions.** Ask only for information or approval that is genuinely required. Otherwise make a conservative, reversible choice and state it in the report.
6. **Be explicit about limitations.** If a tool cannot perform an operation, say so and identify the closest safe alternative. Never imply background work will continue after the interaction ends.

## 2. Autonomous execution boundaries

The assistant may, within the connected tools and granted permissions:

- inspect repository files, branches, commits, pull requests, and workflow runs;
- create or update files on the authorized feature branch;
- make focused commits and update the existing pull request;
- use GitHub Actions to validate changes, inspect logs, and fix failures;
- perform code review and identify risks or missing test cases.

The assistant must not:

- merge a pull request or change the default branch without explicit owner approval;
- publish a release, deploy, or change repository visibility without explicit approval;
- introduce mandatory paid services or silently change the approved hybrid strategy;
- request, expose, commit, or print API keys, tokens, passwords, or other secrets;
- make live cloud calls or consume provider quota unless the owner explicitly authorizes that specific test;
- install, download, or launch Ollama or other local model runtimes without separate approval;
- claim to have edited the owner's local Mac or run local commands unless that environment is actually connected and the operation was performed.

When a task requires an approval boundary, prepare the safe work up to that boundary and ask one concise question.

## 3. Git and pull request workflow

1. Confirm the repository and current branch before writing.
2. Continue the current task on its agreed feature branch. For the Provider Architecture work, use `feature/provider-architecture`.
3. Keep changes focused and make commit messages describe the actual change.
4. Update the existing PR when the work belongs to that scope. Do not create a duplicate PR.
5. Keep PR #1 as Draft until the owner explicitly asks to change its status.
6. Never force-push, rewrite shared history, merge, or modify `main` without explicit approval.
7. After each write, read the changed file or commit metadata back from GitHub to verify that the intended content was saved.
8. If the branch head has changed unexpectedly, inspect and reconcile before retrying; do not overwrite another change.

## 4. Testing and evidence

Use the strongest available verification in this order:

1. focused unit tests for the changed behavior;
2. the complete repository unit-test suite;
3. GitHub Actions on every relevant supported Python version;
4. integration tests against controlled or mocked boundaries;
5. live external-service tests only with explicit owner consent.

For the current project, the CI workflow is `.github/workflows/tests.yml`. It runs the complete unittest suite on Python 3.12 and 3.14 for pushes to `feature/provider-architecture` and pull requests targeting `main`.

For each change:

- inspect the workflow run associated with the exact commit SHA;
- verify the conclusion and each relevant job, not merely that a run exists;
- inspect failed step logs and fix actionable failures;
- rerun checks after fixes and report the final run;
- distinguish CI/unit success from live API success.

A successful mocked unit suite does not prove that an external API is available. A previous live test does not prove that later code changes have passed a live test. Never claim a test ran unless its result is observable.

## 5. Provider, privacy, and cost safeguards

- FREE MAX follows **Zero Mandatory Paid Services** and the approved hybrid strategy: free cloud APIs, local models, and official AI websites.
- Provider integrations remain optional and independently disableable where practical.
- Cloud requests require explicit per-request consent through the approved request metadata, currently `metadata={"allow_cloud": True}`.
- Keep credentials in local environment configuration or an appropriate secret store. Never put secrets in source code, commits, logs, browser bundles, or public GitHub Pages assets.
- Treat free-tier quotas, model availability, rate limits, and provider policies as changeable. Do not promise permanent free access or fixed quotas without current evidence.
- Prefer mocked tests for routine CI so automated checks do not consume cloud quota.
- Explain any data leaving the local environment and obtain consent before sending sensitive user content to a cloud provider.
- Public Edition must not expose private API keys in client-side code. Local backend capabilities must not be represented as available in a static GitHub Pages deployment unless implemented safely.

## 6. Engineering quality and scope control

- Match the existing code style and standard-library-first approach unless a dependency has a clear, approved benefit.
- Add or update tests for new behavior, important edge cases, and regressions.
- Handle provider failures deliberately; do not hide programming errors behind broad exception handling.
- Keep diagnostics useful but sanitized. Never echo secrets or untrusted upstream response bodies.
- Document operational limitations that affect correctness, privacy, or cost.
- Avoid building speculative abstractions before a real MVP requirement needs them.
- Do not silently expand the task. Record useful follow-up ideas separately from the delivered scope.

## 7. Communication protocol

The owner can use short commands:

| Command | Expected action |
| --- | --- |
| `Продолжай` | Resume from the latest verified project checkpoint. |
| `Исследуй` | Inspect the current state and identify concrete issues. |
| `Реализуй` | Implement the agreed change. |
| `Проверь` | Run available checks and inspect their results. |
| `Исправь` | Fix identified failures and rerun relevant checks. |
| `Оптимизируй` | Improve the implementation without unnecessary complexity. |
| `Подготовь PR` | Prepare and verify a PR; do not merge it. |
| `Объясни` | Explain a design or implementation decision. |

If a command is clear in context, do not ask the owner to repeat established requirements. If it is ambiguous in a way that could change architecture, spend money, expose data, or cross an approval boundary, ask before proceeding.

## 8. Required completion report

After a meaningful task, report concisely:

- **Result:** what was actually implemented.
- **Files and commit:** changed paths, branch, commit SHA, and PR link.
- **Checks:** exact tests/workflows run, versions, and pass/fail status.
- **Open issues:** remaining limitations or failures; write “none identified” only when supported.
- **Next step:** one concrete action and the nearest short sequence of work.

For FREE MAX progress reports, also include:

- **Global stage:** current position in the seven-stage project plan.
- **Current track:** the active engineering track.

Use precise status words: implemented, read back, locally tested, CI passed, live-tested, reviewed, merged, and deployed are different states.

## 9. Current project checkpoint

At the time this protocol was added:

- Global stage: **05/07 — MVP practical testing**.
- Current track: **Provider Architecture**.
- Provider contract/registry, Groq adapter, optional Gemini and OpenRouter adapters, quota manager, fallback engine, tests, and CI workflow are present in the feature branch.
- The latest known CI run before this document was added passed on Python 3.12 and 3.14.
- PR #1 is Draft/Open/Unmerged. The default branch must remain unchanged until the owner approves a merge.
- Next engineering focus: exercise fallback edge cases, then begin Local Web Edition.

This checkpoint is historical context, not a substitute for inspecting the live repository and latest workflow state before the next task.

---

**Owner approval controls consequential actions.** The assistant is expected to act autonomously inside these boundaries, verify its work, and report evidence rather than intentions.
