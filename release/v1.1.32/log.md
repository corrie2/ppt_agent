# Agent Release Log

## Versioning Rule
- Format: `vMAJOR.MINOR.PATCH`
- Current baseline snapshot: `v1.0.0`
- This folder stores immutable snapshots before new edits.

## Change Workflow (must follow from now on)
1. Before any new modification, copy current working files to a new version folder under `agent1/release/`.
2. Then modify source files in `agent1/`.
3. Append one log entry in this file with:
   - version
   - date
   - changed files
   - improvement summary
4. Keep log entry and version folder strictly aligned (one version -> one log record).

---

## Historical Improvements (reconstructed)

### v0.1.0
- Date: 2026-03-02
- Summary:
  - Enforced 4-module PPT structure (A/B/C/D).
  - Added module divider slides.
  - Forced 16:9 page size.

### v0.2.0
- Date: 2026-03-02
- Summary:
  - Added total slide constraints (`>=27`, recommended 30-34).
  - Added module-wise page distribution logic.

### v0.3.0
- Date: 2026-03-02
- Summary:
  - Strengthened narrative chain for graduate seminar:
    - Problem -> Why hard -> Why prior fails -> Curator design -> Algorithm details -> Experiments -> Insights/limitations.

### v0.4.0
- Date: 2026-03-02
- Summary:
  - Added automatic speaker-note mode.
  - Notes include 30-45s script + transition + Q&A prompts.

### v0.5.0
- Date: 2026-03-02
- Summary:
  - Upgraded Q&A from generic to keyword-driven customized Q&A
    (complexity/ablation/significance/generalization/failure cases).

### v0.6.0
- Date: 2026-03-02
- Summary:
  - Forced LLM-generated slide text for PPT content.
  - Added runtime API-key input path for DeepSeek when CLI key omitted.

### v0.7.0
- Date: 2026-03-02
- Summary:
  - Added strict image alignment fields:
    - `image_caption`
    - `image_rationale`
    - `image_part_mapping`
  - Rendered figure-to-content mapping block on each slide.

### v0.8.0
- Date: 2026-03-02
- Summary:
  - Added generate-review-regenerate loop.
  - End condition: review passed OR retry limit reached.

### v0.9.0
- Date: 2026-03-02
- Summary:
  - Persisted each review result as `output.eval_attemptN.json`.

### v0.10.0
- Date: 2026-03-02
- Summary:
  - Added `agent1/logic.md` with runtime logic and class diagram.
  - Added sequence diagram and detailed function/class responsibilities.

### v0.11.0
- Date: 2026-03-02
- Summary:
  - Synced README and code arguments.
  - Added CLI aliases:
    - `--paper` for `--papers`
    - `--image-dir` for `--images-dir`
  - Updated run examples to real project data (`agent1/fodder/curator.pdf`, `agent1/fodder/image`).

### v0.12.0
- Date: 2026-03-02
- Summary:
  - Enhanced innovation-depth requirements:
    - detailed innovation explanation (`innovation_detail`)
    - detailed new data-structure explanation (`data_structure_explanation`)
  - Added these dimensions into generation, rendering, and quality review criteria.

---

## Current Snapshot

### v1.0.0
- Date: 2026-03-02
- Snapshot folder: `agent1/release/v1.0.0/`
- Included files:
  - `ppt_agent.py`
  - `README.md`
  - `logic.md`
  - `requirements.txt`
- Notes:
  - This is the first formal archived baseline after introducing the release folder/process.

### v1.1.0
- Date: 2026-03-03
- Snapshot folder: `agent1/release/v1.1.0/`
- Included files:
  - `ppt_agent.py`
  - `README.md`
  - `logic.md`
  - `skill.md`
  - `skill_zh.md`
  - `history.md`
  - `requirements.txt`
- Summary:
  - Changed output logic in code:
    - final/attempt PPT files are stored under `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
    - evaluation JSON files are stored under `E:\\workspace\\agentdemo\\agent1\\output\\json`
  - Synced this output-path change across markdown docs:
    - `README.md`
    - `logic.md`
    - `skill.md`
    - `skill_zh.md`

### v1.1.1
- Date: 2026-03-03
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/AGENTS.md`
  - `agent1/history.md`
  - `agent1/log.md`
  - `agent1/logic.md`
  - `agent1/README.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
- Summary:
  - Fixed language consistency bug:
    - when `--language zh-CN` is used, generation/review/render now consistently enforce Chinese output.
  - Added language-aware helpers and localized fallback/render labels.
  - Added language-consistency criterion in quality review loop.
  - Added permanent AGENTS rule: every code change must sync related markdown docs in the same turn.

### v1.1.2
- Date: 2026-03-03
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/history.md`
  - `agent1/log.md`
  - `agent1/logic.md`
  - `agent1/README.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
- Summary:
  - Improved PPT layout safety to prevent text being blocked by images.
  - Applied fixed two-column geometry (left text / right image) on content slides.
  - Added text-length and bullet-density controls to reduce overflow and crowding.
  - Added `layout_risk` diagnostics into evaluation summary.
  - Updated LLM scoring criteria to emphasize visual aesthetics and overlap risk; layout issues can now block pass.

### v1.1.3
- Date: 2026-03-03
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Changed default LLM model from `deepseek-reasoner` to `deepseek-v3.2-thinking`.
  - Synced model-default updates across code and documentation.

### v1.1.4
- Date: 2026-03-03
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Updated API key resolution priority:
    1) `DEEPSEEK_API_KEY`
    2) `GEMINI_API_KEY`
    3) runtime user input
    4) `--api-key` fallback
  - Added auth-source logging without exposing key content.
  - Synced API policy docs with the new key priority chain.

### v1.1.5
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.5/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Fixed normalization crash on under-filled module slides:
    - previous behavior: throw `ValueError` when module actual slide count < expected;
    - new behavior: auto-fill bullets and auto-pad missing slides to expected count.
  - This keeps generation-evaluation loop running instead of terminating early on sparse LLM output.

### v1.1.6
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.6/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added optional image mode per slide (`use_image`), so not every slide must include a figure.
  - Strengthened figure-text consistency:
    - if a slide uses a figure, text must explain the figure and mapped parts;
    - weak image match now auto-falls back to text-only mode.
    - divider image selection no longer blocks content slides from using best-matched figures.
  - Strengthened deck-level logic requirement in generation and evaluation prompts.
  - Updated rendering to support full-width text layout on text-only slides.

### v1.1.7
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.7/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Updated deck narrative chain to SIGMOD-style presentation flow.
  - Added per-slide `sigmod_stage` support and fallback mapping.
  - Added lightweight vector graphics across all slide types:
    - title/divider: SIGMOD roadmap strip
    - content: SIGMOD stage badge
  - Extended LLM evaluation with SIGMOD-flow fitness and vector-guidance checks.

### v1.1.8
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.8/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added adaptive image rendering (`contain-fit + center`) to prevent figure deformation.
  - Switched divider/content image placement to flexible proportional scaling.
  - Removed SIGMOD stage markers from rendered slides.

### v1.1.9
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.9/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Removed images from big-title pages (module-divider pages now text-first).
  - Added lightweight vector sketches for text-only explanation slides.
  - Kept aspect-ratio-safe image placement for content image slides.

### v1.1.10
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.10/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Enforced module C as experiment-only content.
  - Added mandatory `experiment_conclusion` field for module C slides.
  - Enforced image evidence on every module C slide and retained figure-text explanation constraints.
  - Updated rendering to show experiment conclusion text block on module C slides.

### v1.1.11
- Date: 2026-03-04
- Snapshot folder: `agent1/release/v1.1.11/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Enforced global image-coverage cap: non-divider slides without images must be <= 3.
  - Updated image assignment to keep image usage for remaining slides and select best available figure.
  - Added prompt/review policy to prioritize image-folder assets and paper figure/table references.

### v1.1.12
- Date: 2026-03-05
- Snapshot folder: `agent1/release/v1.1.12/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/requirements.txt`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Enforced one-image-one-use policy across content slides.
  - Added optional web-image supplementation (`--allow-web-images`, `--web-image-max`) via Wikimedia Commons.
  - Added uniqueness-capacity checks and clearer error when unique image pool is insufficient.

### v1.1.13
- Date: 2026-03-05
- Snapshot folder: `agent1/release/v1.1.13/`
- Changed files:
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Documentation-only update:
    - changed README run-example model to `deepseek-reasoner`;
    - aligned docs to recommend `deepseek-reasoner`;
    - explicitly noted code default remains `deepseek-v3.2-thinking`.

### v1.1.14
- Date: 2026-03-05
- Snapshot folder: `agent1/release/v1.1.14/`
- Changed files:
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Documentation-only quality round:
    - rewrote `README.md` section `Run (project sample data)` with practical pre-checks and two runnable commands (local-only / web-image supplement);
    - added aligned operator run examples in `logic.md`;
    - synced update notes in `skill.md` and `skill_zh.md`;
    - updated session history and release log for traceability.

### v1.1.15
- Date: 2026-03-05
- Snapshot folder: `agent1/release/v1.1.15/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Fixed crash in image assignment when unique image count is insufficient.
  - New fallback behavior:
    - keep optional web-image supplementation (`--allow-web-images`);
    - if still insufficient, auto-generate placeholder figures (`output/auto_drawn_images`) and continue rendering.

### v1.1.16
- Date: 2026-03-05
- Snapshot folder: `agent1/release/v1.1.16/`
- Changed files:
  - `agent1/quick.ps1`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added quick-run PowerShell script `agent1/quick.ps1`.
  - Script mirrors README project sample run commands (local mode + commented web-image mode).
  - Synced related docs and history/log records.

### v1.1.17
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.17/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/image_evaluation.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added LLM-based quality evaluation for generated placeholder images.
  - New image loop:
    - generate image -> evaluate quality -> if failed regenerate (max 10 attempts per image).
  - Image quality criteria:
    - correspondence with paper content,
    - no fabricated data/claims,
    - clarity and reasonable expression.

### v1.1.18
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.18/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/image_create.py`
  - `agent1/image_evaluation.py`
  - `agent1/image_improve.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Decoupled generated-image lifecycle from `ppt_agent.py`.
  - Added modular pipeline:
    - `image_create.py`: image creation/regeneration orchestration,
    - `image_evaluation.py`: LLM image quality evaluation,
    - `image_improve.py`: LLM improvement suggestions.
  - Enforced per-image loop:
    - create -> evaluate -> improve -> recreate, max 10 attempts.

### v1.1.19
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.19/`
- Changed files:
  - `agent1/image_evaluation.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Fixed image evaluation API-format bug (`unknown variant image_url`).
  - New strategy:
    - first use Responses multimodal (`input_image`);
    - if endpoint/model rejects image payload, fallback to text-only evaluation with local image metadata.

### v1.1.20
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.20/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/quick.ps1`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Switched agent default LLM settings to Kimi:
    - default model: `kimi2.5`
    - default base URL: `https://api.moonshot.cn/v1`
  - Updated API key resolution priority to prefer Kimi environment variables:
    - `KIMIAPIKEY` -> `KIMI_API_KEY` -> `DEEPSEEK_API_KEY` -> `GEMINI_API_KEY` -> runtime input -> `--api-key`.

### v1.1.21
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.21/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Changed API key workflow to runtime user selection from environment variable names.
  - Program now lists non-empty env var names matching `API_KEY`/`APIKEY` and asks user to choose one.
  - Fallback remains manual input, then `--api-key`.

### v1.1.22
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.22/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Fixed runtime failure caused by transient upstream LLM errors such as `504 Gateway Time-out`.
  - `call_llm_json(...)` now uses resilient request behavior:
    - Responses API first, Chat Completions fallback;
    - transient-error retry with exponential backoff (`429/5xx/timeout/connection`).

### v1.1.23
- Date: 2026-03-06
- Snapshot folder: `agent1/release/v1.1.23/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/image_create.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added CLI control for max regenerate attempts per auto-generated image.
  - New arg: `--image-max-regen` (default `5`, must be `>=1`).
  - Auto-generated image quality loop now follows user input instead of fixed hardcoded attempts.

### v1.1.24
- Date: 2026-03-07
- Snapshot folder: `agent1/release/v1.1.24/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Fixed timeout failure path where repeated `ReadTimeout/APITimeoutError` still aborted generation.
  - Added user-configurable LLM resilience args:
    - `--llm-max-retries` (default `6`)
    - `--llm-timeout-sec` (default `180`)
  - Applied the same retry/timeout controls to both:
    - plan generation (`build_plan_with_llm`)
    - quality evaluation (`evaluate_ppt_quality`).


### v1.1.25
- Date: 2026-03-07
- Snapshot folder: `agent1/release/v1.1.25/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `archive_bug.ps1`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
  - `agent1/AGENTS.md`
- Summary:
  - Reorganized repository layout by moving `bug.md`, `bug_fix.md`, `bug_log.md`, `AGENTS.md`, `fodder/`, `output/` under `agent1/`.
  - Updated markdown/code path references to new locations:
    - output root -> `E:\workspace\agentdemo\agent1\output\...`
    - sample data root -> `.\agent1\fodder\...`
    - AGENTS doc path -> `agent1/AGENTS.md`.

### v1.1.26
- Date: 2026-03-07
- Snapshot folder: `agent1/release/v1.1.26/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added multi-provider runtime selection flow for `gemini` / `deepseek` / `kimi`.
  - Runtime order is now:
    1. choose provider,
    2. choose model from provider official-doc list,
    3. choose API key from env vars (provider-matching keys prioritized).
  - `--provider`, `--model`, `--base-url` are optional overrides; empty values trigger runtime selection/defaults.

### v1.1.27
- Date: 2026-03-07
- Snapshot folder: `agent1/release/v1.1.27/`
- Changed files:
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Synchronized all active markdown docs in `agent1` root to current code behavior.
  - Removed stale Kimi-only default references that conflicted with current multi-provider runtime flow.
  - Current documented runtime order is:
    1. choose provider (`gemini`/`deepseek`/`kimi`),
    2. choose provider model,
    3. choose env API key (provider-related keys prioritized).
  - Release snapshots under `agent1/release/*` were intentionally preserved as historical records.

### v1.1.28
- Date: 2026-03-08
- Snapshot folder: `agent1/release/v1.1.28/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Refreshed Moonshot(Kimi) selectable model list according to official model naming in docs/blog releases.
  - Removed stale `kimi2.5` from built-in Kimi model candidates to reduce model-not-found failures.
  - Synced user-facing model candidate list in README/logic.

### v1.1.29
- Date: 2026-03-08
- Snapshot folder: `agent1/release/v1.1.29/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Fixed runtime crash path where selected model had no permission for current key.
  - Added `/models`-based access validation after API key selection.
  - If model is unavailable, program now prompts user to reselect an accessible model before generation starts.

### v1.1.30
- Date: 2026-03-08
- Snapshot folder: `agent1/release/v1.1.30/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Updated runtime model picker to prioritize dynamic model list from provider `/models` with current API key.
  - Reordered selection flow to key-first model discovery.
  - Static provider model list is now fallback only.

### v1.1.31
- Date: 2026-03-08
- Snapshot folder: `agent1/release/v1.1.31/`
- Changed files:
  - `agent1/test_web_image_fetch.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added web-image fetch test module for `fetch_wikimedia_images(...)`.
  - Added mocked deterministic unit coverage and optional live integration coverage.
  - Documented how to run test locally.

### v1.1.32
- Date: 2026-03-08
- Snapshot folder: `agent1/release/v1.1.32/`
- Changed files:
  - `agent1/ppt_agent.py`
  - `agent1/README.md`
  - `agent1/logic.md`
  - `agent1/skill.md`
  - `agent1/skill_zh.md`
  - `agent1/history.md`
  - `agent1/log.md`
- Summary:
  - Added Kimi legacy model alias mapping to official ids (e.g., `kimi-k2.5` -> `kimi-k2-0905-preview`).
  - Improved `/models` timeout diagnostics to separate likely network latency from base_url misconfiguration.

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
