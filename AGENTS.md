# AGENTS Instructions

## Session Bootstrap

At the start of every new session, read `history.md` first to understand current project status before doing any other task.

If `history.md` is missing, read `release/v1.1.0/history.md` as fallback.

## Documentation Sync Rule

For every project code change, update related markdown documentation in the same turn without waiting for a separate user request.

For `ppt_agent`, all markdown files (`ppt_agent/**/*.md`) must be kept in sync in a timely manner for each behavioral/runtime change.

For any markdown file whose name contains `_zh` (for example `skill_zh.md`), content must be written in Chinese by default.
Keep code identifiers/CLI flags/paths in their original literal form when necessary.
If any mojibake/encoding issue is found in `_zh` docs, fix it immediately and normalize file encoding to UTF-8 (with BOM on Windows).
If Chinese text in any Chinese markdown doc becomes garbled/mojibake, the agent must automatically repair it in the same turn without waiting for a separate user request.

Minimum docs to sync for `ppt_agent` code changes:
- `history.md`
- `log.md`
- `logic.md`
- `README.md`
- `skill.md`
- `skill_zh.md` (if encoding is unreadable in terminal, still append an ASCII update note)

For `logic.md` and `logic_zh.md`, do not append future runtime/doc updates as trailing `Sync Note` sections.
Integrate updates directly into the main body structure instead:
- revise the relevant existing section when possible;
- if a new topic is needed, add a normal body section/subsection with a descriptive title;
- keep English changes in `logic.md` and Chinese changes in `logic_zh.md` aligned.

## Artifact Output Rule

For `ppt_agent`, all generated outputs must stay under:
- `<ppt_agent>\artifacts`

This includes:
- normal runtime artifacts
- render-only outputs
- debug/smoke/integration test temporary files

Write test temporary files under:
- `<ppt_agent>\artifacts\test_tmp`

Do not write new outputs to `temp/`, system temp folders, repository-root ad hoc directories, or sibling non-artifact paths unless explicitly requested by the user.

## Sync Note (2026-03-09, Web Image Search Source Priority Update)
- When web image search is enabled, runtime now prefers Bing image search first.
- If Bing images are insufficient/unavailable, runtime automatically falls back to Wikimedia.
- CLI help is synced: `--allow-web-images` now states "prefer Bing, fallback to Wikimedia".

## Sync Note (2026-03-09, Paper-Content-Driven Web Image Query Update)
- Web image search queries are now derived from paper content, not only title/file name.
- Runtime extracts high-frequency paper keywords and combines them with paper stem to build query candidates.
- Query list is printed at runtime for traceability before fetching images.
- Bing remains the preferred source; Wikimedia is fallback when Bing results are insufficient.

## Sync Note (2026-03-10, Review Module Split)
- Split review functionality out of `ppt_agent.py` into new `ppt_review.py`.
- `ppt_agent.py` now calls `ppt_review` for:
  - plan summary generation,
  - render summary generation,
  - `plan-review` evaluation,
  - `render-review` evaluation,
  - hard-rule inspection on the real rendered PPT artifact.
- Main generation flow behavior is preserved while review logic is centralized in `ppt_review.py`.

## Sync Note (2026-03-10, End-to-End Reliability Hardening)
- `image_create.py` LLM calls now include transient retry, engine-overloaded extra retry, and timeout fallback retry.
- `ppt_agent.py` image insertion now auto-converts unsupported/actual-WEBP images to PNG cache before pptx rendering.
- `call_llm_json(...)` retryable-error markers now include WinError 10054/ReadError and JSON decode failures.
- End-to-end run completed through generation + rendering + plan-review + render-review + hard-rule review.

## Runtime Guardrail (2026-03-23)
- Keep `plan-review`, `render-review`, and hard-rule inspection aligned. Final pass requires all three layers.
- Hard rules must inspect the real exported PPT, not only summaries.
- Treat leaked placeholder/auto-filled slides as a real artifact issue, not just a planning note.
- Do not expose internal presentation-stage labels such as `sigmod_stage` on slides or in user-facing deck structure.
- Keep narrative flow implicit through module ordering, slide ordering, and content progression instead of visible stage chips or stage fields.
- Do not auto-discover same-directory reference `.pptx` files as image sources. Only use `--reference-ppts` when the caller explicitly opts in.

## Sync Note (2026-03-10, Kimi Test Model Preference)
- When provider is `kimi` and `--model` is not explicitly set, runtime now defaults to `kimi-k2.5` for tests.
- Existing alias mapping is reused (`kimi-k2.5` -> `kimi-k2-0905-preview`) to ensure compatibility.

## Project-Local Self-Improvement Workflow

- Record reusable fixes and lessons learned for this repository.
- When a bug is fixed, update the relevant project-local documentation if the change affects future work.
- Keep project-specific operational knowledge inside this repository instead of relying on external memory only.
