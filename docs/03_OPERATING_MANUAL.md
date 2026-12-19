# Operating manual

## Default routing
- General writing, reasoning, planning → ChatGPT Free.
- Current facts and citations → Search; use Deep Research for multi-step research when available.
- Independent second opinion → Gemini Free or Claude Free.
- Research over a defined source set → Gemini Notebook; verify citations in originals.
- Coding → ChatGPT + GitHub; execute and test locally; ask another model to review.
- CSV/XLSX/PDF → ChatGPT file analysis for convenience; Python for repeatability; Notebook for source-grounded reading.
- Private/sensitive data → local processing only unless explicitly approved otherwise.

## Quality protocol
1. State the task and acceptance criteria.
2. Ask for sources or explicit assumptions.
3. Verify important claims against primary sources.
4. For code: inspect diffs, run tests, and keep a rollback path.
5. For data: reconcile totals, units, formulas, and missing values.
6. Save decisions and final outputs in Markdown.

## Privacy gate
Before uploading, check whether the file contains personal, financial, health, legal, customer, or company-confidential information; whether the provider is approved; and whether local processing is possible. If uncertain, do not upload.