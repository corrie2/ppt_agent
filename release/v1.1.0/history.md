# Session Work History

> Rule for future appends:
> - Append one new block at the end **when the current conversation context window has ~10% remaining OR when closing the current session**.
> - Use **dialogue version number** (not release/version tag), e.g. `DIALOG-002`.
> - Each block must include:
>   1. current goal
>   2. completed key steps
>   3. key files and change points (path + function/params, with line refs when available)

---

## DIALOG-001 (2026-03-03)

### 1) Current Goal
- Build a DeepSeek-based research PPT agent with:
  - strict 4-module structure,
  - figure-to-content mapping,
  - detailed innovation explanation and new data-structure explanation,
  - post-generation LLM quality review + iterative regeneration,
  - release/log/skill documentation and process alignment.

### 2) Completed Key Steps
- Rebuilt `agent1/ppt_agent.py` into a stable LLM-first pipeline.
- Added strict generation schema fields:
  - `innovation_detail`
  - `data_structure_explanation`
  - `image_part_mapping`
- Added quality loop:
  - generate -> evaluate -> regenerate with feedback
  - stop on pass or user-defined max retries (`--max-regen`).
- Added per-attempt artifacts:
  - `output.attemptN.pptx`
  - `output.eval_attemptN.json`
- Synced documentation to code:
  - updated `README.md`
  - added/updated `logic.md`
  - created `skill.md` and `skill_zh.md`.
- Established release snapshot process:
  - created `agent1/release/v1.0.0`
  - created/moved changelog to `agent1/log.md`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `parse_args()`: supports `--papers/--paper`, `--images-dir/--image-dir`, `--max-regen`.
  - `build_plan_with_llm(...)`: enforces schema and prompt rules for innovation/data-structure/figure mapping.
  - `normalize_plan(...)`: validates and normalizes required fields.
  - `assign_images(...)`: text-token based image matching.
  - `summarize_plan_for_eval(...)`: summary for LLM review.
  - `evaluate_ppt_quality(...)`: LLM quality gate.
  - `main()`: iterative loop + retry control + per-attempt eval json persistence.
- `/E:/workspace/agentdemo/agent1/README.md`
  - aligned run examples to real project inputs (`agent1/fodder/curator.pdf`, `agent1/fodder/image`).
  - aligned argument docs with code.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - runtime logic, class responsibilities, class diagram, sequence diagram.
- `/E:/workspace/agentdemo/agent1/log.md`
  - release-process changelog with historical reconstructed entries.
- `/E:/workspace/agentdemo/agent1/release/v1.0.0/*`
  - baseline snapshot files.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - direct LLM instruction pack (English).
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - direct LLM instruction pack (Chinese).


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
  - `render-review` evaluation.
- Main generation flow behavior is preserved while review logic is centralized in `ppt_review.py`.

## Sync Note (2026-03-10, End-to-End Reliability Hardening)
- `image_create.py` LLM calls now include transient retry, engine-overloaded extra retry, and timeout fallback retry.
- `ppt_agent.py` image insertion now auto-converts unsupported/actual-WEBP images to PNG cache before pptx rendering.
- `call_llm_json(...)` retryable-error markers now include WinError 10054/ReadError and JSON decode failures.
- End-to-end run completed through generation + rendering + plan-review + render-review.

## Sync Note (2026-03-10, Kimi Test Model Preference)
- When provider is `kimi` and `--model` is not explicitly set, runtime now defaults to `kimi-k2.5` for tests.
- Existing alias mapping is reused (`kimi-k2.5` -> `kimi-k2-0905-preview`) to ensure compatibility.
