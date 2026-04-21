# Agent Release Log

## Versioning Rule
- Format: `vMAJOR.MINOR.PATCH`
- Current baseline snapshot: `v1.0.0`
- This folder stores immutable snapshots before new edits.

## Change Workflow (must follow from now on)
1. Before any new modification, copy current working files to a new version folder under `ppt_agent/release/`.
2. Then modify source files in `ppt_agent/`.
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
  - Added `ppt_agent/logic.md` with runtime logic and class diagram.
  - Added sequence diagram and detailed function/class responsibilities.

### v0.11.0
- Date: 2026-03-02
- Summary:
  - Synced README and code arguments.
  - Added CLI aliases:
    - `--paper` for `--papers`
    - `--image-dir` for `--images-dir`
  - Updated run examples to real project data (`ppt_agent/fodder/curator.pdf`, `ppt_agent/fodder/image`).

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
- Snapshot folder: `ppt_agent/release/v1.0.0/`
- Included files:
  - `ppt_agent.py`
  - `README.md`
  - `logic.md`
  - `requirements.txt`
- Notes:
  - This is the first formal archived baseline after introducing the release folder/process.

### v1.1.0
- Date: 2026-03-03
- Snapshot folder: `ppt_agent/release/v1.1.0/`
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
    - final/attempt PPT files are stored under `E:\\workspace\\agentdemo\\ppt_agent\\output\\ppt`
    - evaluation JSON files are stored under `E:\\workspace\\agentdemo\\ppt_agent\\output\\json`
  - Synced this output-path change across markdown docs:
    - `README.md`
    - `logic.md`
    - `skill.md`
    - `skill_zh.md`

### v1.1.1
- Date: 2026-03-03
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/AGENTS.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/README.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
- Summary:
  - Fixed language consistency bug:
    - when `--language zh-CN` is used, generation/review/render now consistently enforce Chinese output.
  - Added language-aware helpers and localized fallback/render labels.
  - Added language-consistency criterion in quality review loop.
  - Added permanent AGENTS rule: every code change must sync related markdown docs in the same turn.

### v1.1.2
- Date: 2026-03-03
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/README.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
- Summary:
  - Improved PPT layout safety to prevent text being blocked by images.
  - Applied fixed two-column geometry (left text / right image) on content slides.
  - Added text-length and bullet-density controls to reduce overflow and crowding.
  - Added `layout_risk` diagnostics into evaluation summary.
  - Updated LLM scoring criteria to emphasize visual aesthetics and overlap risk; layout issues can now block pass.

### v1.1.3
- Date: 2026-03-03
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Changed default LLM model from `deepseek-reasoner` to `deepseek-v3.2-thinking`.
  - Synced model-default updates across code and documentation.

### v1.1.4
- Date: 2026-03-03
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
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
- Snapshot folder: `ppt_agent/release/v1.1.5/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Fixed normalization crash on under-filled module slides:
    - previous behavior: throw `ValueError` when module actual slide count < expected;
    - new behavior: auto-fill bullets and auto-pad missing slides to expected count.
  - This keeps generation-evaluation loop running instead of terminating early on sparse LLM output.

### v1.1.6
- Date: 2026-03-04
- Snapshot folder: `ppt_agent/release/v1.1.6/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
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
- Snapshot folder: `ppt_agent/release/v1.1.7/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Updated deck narrative chain to SIGMOD-style presentation flow.
  - Added per-slide `sigmod_stage` support and fallback mapping.
  - Added lightweight vector graphics across all slide types:
    - title/divider: SIGMOD roadmap strip
    - content: SIGMOD stage badge
  - Extended LLM evaluation with SIGMOD-flow fitness and vector-guidance checks.

### v1.1.8
- Date: 2026-03-04
- Snapshot folder: `ppt_agent/release/v1.1.8/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added adaptive image rendering (`contain-fit + center`) to prevent figure deformation.
  - Switched divider/content image placement to flexible proportional scaling.
  - Removed SIGMOD stage markers from rendered slides.

### v1.1.9
- Date: 2026-03-04
- Snapshot folder: `ppt_agent/release/v1.1.9/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Removed images from big-title pages (module-divider pages now text-first).
  - Added lightweight vector sketches for text-only explanation slides.
  - Kept aspect-ratio-safe image placement for content image slides.

### v1.1.10
- Date: 2026-03-04
- Snapshot folder: `ppt_agent/release/v1.1.10/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Enforced module C as experiment-only content.
  - Added mandatory `experiment_conclusion` field for module C slides.
  - Enforced image evidence on every module C slide and retained figure-text explanation constraints.
  - Updated rendering to show experiment conclusion text block on module C slides.

### v1.1.11
- Date: 2026-03-04
- Snapshot folder: `ppt_agent/release/v1.1.11/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Enforced global image-coverage cap: non-divider slides without images must be <= 3.
  - Updated image assignment to keep image usage for remaining slides and select best available figure.
  - Added prompt/review policy to prioritize image-folder assets and paper figure/table references.

### v1.1.12
- Date: 2026-03-05
- Snapshot folder: `ppt_agent/release/v1.1.12/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/requirements.txt`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Enforced one-image-one-use policy across content slides.
  - Added optional web-image supplementation (`--allow-web-images`, `--web-image-max`) via Wikimedia Commons.
  - Added uniqueness-capacity checks and clearer error when unique image pool is insufficient.

### v1.1.13
- Date: 2026-03-05
- Snapshot folder: `ppt_agent/release/v1.1.13/`
- Changed files:
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Documentation-only update:
    - changed README run-example model to `deepseek-reasoner`;
    - aligned docs to recommend `deepseek-reasoner`;
    - explicitly noted code default remains `deepseek-v3.2-thinking`.

### v1.1.14
- Date: 2026-03-05
- Snapshot folder: `ppt_agent/release/v1.1.14/`
- Changed files:
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Documentation-only quality round:
    - rewrote `README.md` section `Run (project sample data)` with practical pre-checks and two runnable commands (local-only / web-image supplement);
    - added aligned operator run examples in `logic.md`;
    - synced update notes in `skill.md` and `skill_zh.md`;
    - updated session history and release log for traceability.

### v1.1.15
- Date: 2026-03-05
- Snapshot folder: `ppt_agent/release/v1.1.15/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Fixed crash in image assignment when unique image count is insufficient.
  - New fallback behavior:
    - keep optional web-image supplementation (`--allow-web-images`);
    - if still insufficient, auto-generate placeholder figures (`output/auto_drawn_images`) and continue rendering.

### v1.1.16
- Date: 2026-03-05
- Snapshot folder: `ppt_agent/release/v1.1.16/`
- Changed files:
  - `ppt_agent/quick.ps1`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added quick-run PowerShell script `ppt_agent/quick.ps1`.
  - Script mirrors README project sample run commands (local mode + commented web-image mode).
  - Synced related docs and history/log records.

### v1.1.17
- Date: 2026-03-06
- Snapshot folder: `ppt_agent/release/v1.1.17/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/image_evaluation.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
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
- Snapshot folder: `ppt_agent/release/v1.1.18/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/image_create.py`
  - `ppt_agent/image_evaluation.py`
  - `ppt_agent/image_improve.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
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
- Snapshot folder: `ppt_agent/release/v1.1.19/`
- Changed files:
  - `ppt_agent/image_evaluation.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Fixed image evaluation API-format bug (`unknown variant image_url`).
  - New strategy:
    - first use Responses multimodal (`input_image`);
    - if endpoint/model rejects image payload, fallback to text-only evaluation with local image metadata.

### v1.1.20
- Date: 2026-03-06
- Snapshot folder: `ppt_agent/release/v1.1.20/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/quick.ps1`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Switched agent default LLM settings to Kimi:
    - default model: `kimi2.5`
    - default base URL: `https://api.moonshot.cn/v1`
  - Updated API key resolution priority to prefer Kimi environment variables:
    - `KIMIAPIKEY` -> `KIMI_API_KEY` -> `DEEPSEEK_API_KEY` -> `GEMINI_API_KEY` -> runtime input -> `--api-key`.

### v1.1.21
- Date: 2026-03-06
- Snapshot folder: `ppt_agent/release/v1.1.21/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Changed API key workflow to runtime user selection from environment variable names.
  - Program now lists non-empty env var names matching `API_KEY`/`APIKEY` and asks user to choose one.
  - Fallback remains manual input, then `--api-key`.

### v1.1.22
- Date: 2026-03-06
- Snapshot folder: `ppt_agent/release/v1.1.22/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Fixed runtime failure caused by transient upstream LLM errors such as `504 Gateway Time-out`.
  - `call_llm_json(...)` now uses resilient request behavior:
    - Responses API first, Chat Completions fallback;
    - transient-error retry with exponential backoff (`429/5xx/timeout/connection`).

### v1.1.23
- Date: 2026-03-06
- Snapshot folder: `ppt_agent/release/v1.1.23/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/image_create.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added CLI control for max regenerate attempts per auto-generated image.
  - New arg: `--image-max-regen` (default `5`, must be `>=1`).
  - Auto-generated image quality loop now follows user input instead of fixed hardcoded attempts.

### v1.1.24
- Date: 2026-03-07
- Snapshot folder: `ppt_agent/release/v1.1.24/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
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
- Snapshot folder: `ppt_agent/release/v1.1.25/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `archive_bug.ps1`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `ppt_agent/AGENTS.md`
- Summary:
  - Reorganized repository layout by moving `bug.md`, `bug_fix.md`, `bug_log.md`, `AGENTS.md`, `fodder/`, `output/` under `ppt_agent/`.
  - Updated markdown/code path references to new locations:
    - output root -> `E:\workspace\agentdemo\ppt_agent\output\...`
    - sample data root -> `.\ppt_agent\fodder\...`
    - AGENTS doc path -> `ppt_agent/AGENTS.md`.

### v1.1.26
- Date: 2026-03-07
- Snapshot folder: `ppt_agent/release/v1.1.26/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added multi-provider runtime selection flow for `gemini` / `deepseek` / `kimi`.
  - Runtime order is now:
    1. choose provider,
    2. choose model from provider official-doc list,
    3. choose API key from env vars (provider-matching keys prioritized).
  - `--provider`, `--model`, `--base-url` are optional overrides; empty values trigger runtime selection/defaults.

### v1.1.27
- Date: 2026-03-07
- Snapshot folder: `ppt_agent/release/v1.1.27/`
- Changed files:
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Synchronized all active markdown docs in `ppt_agent` root to current code behavior.
  - Removed stale Kimi-only default references that conflicted with current multi-provider runtime flow.
  - Current documented runtime order is:
    1. choose provider (`gemini`/`deepseek`/`kimi`),
    2. choose provider model,
    3. choose env API key (provider-related keys prioritized).
  - Release snapshots under `ppt_agent/release/*` were intentionally preserved as historical records.

### v1.1.28
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.28/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Refreshed Moonshot(Kimi) selectable model list according to official model naming in docs/blog releases.
  - Removed stale `kimi2.5` from built-in Kimi model candidates to reduce model-not-found failures.
  - Synced user-facing model candidate list in README/logic.

### v1.1.29
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.29/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Fixed runtime crash path where selected model had no permission for current key.
  - Added `/models`-based access validation after API key selection.
  - If model is unavailable, program now prompts user to reselect an accessible model before generation starts.

### v1.1.30
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.30/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Updated runtime model picker to prioritize dynamic model list from provider `/models` with current API key.
  - Reordered selection flow to key-first model discovery.
  - Static provider model list is now fallback only.

### v1.1.31
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.31/`
- Changed files:
  - `ppt_agent/test_web_image_fetch.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added web-image fetch test module for `fetch_wikimedia_images(...)`.
  - Added mocked deterministic unit coverage and optional live integration coverage.
  - Documented how to run test locally.

### v1.1.32
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.32/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added Kimi legacy model alias mapping to official ids (e.g., `kimi-k2.5` -> `kimi-k2-0905-preview`).
  - Improved `/models` timeout diagnostics to separate likely network latency from base_url misconfiguration.

### v1.1.33
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.33/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Fixed Kimi dynamic model-selection mismatch in `ensure_model_access(...)`.
  - If selected model already exists in fetched `/models`, it is preserved exactly.
  - Alias mapping is now fallback-only for unavailable selections, preventing silent remap of explicit selections (for example `kimi-k2.5`).

### v1.1.34
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.34/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Reduced default LLM transient retry attempts to 2.
  - Updated both `LLM_MAX_RETRIES` and CLI default `--llm-max-retries` to `2`.

### v1.1.35
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.35/`
- Changed files:
  - `ppt_agent/image_create.py`
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Upgraded fallback image generation to LLM-driven visual-spec generation aligned to slide text context.
  - Image regeneration policy now is: score by LLM, regenerate if score < 80, max 3 attempts.
  - Final image selection now keeps the highest-score candidate among attempts.
  - `--image-max-regen` default changed to `3` and constrained to `[1, 3]`.

### v1.1.36
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.36/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Improved timeout robustness in `call_llm_json(...)`.
  - Added Moonshot endpoint bypass for unsupported `/responses` path.
  - Added one final extended-timeout chat fallback when retry exhaustion is caused by timeout-like errors.

### v1.1.37
- Date: 2026-03-08
- Snapshot folder: `ppt_agent/release/v1.1.37/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added request-length control to reduce timeout risk from oversized LLM payloads.
  - Introduced `compact_text_for_llm(...)` with head+tail retention.
  - Applied prompt-size budgets to paper context, feedback, and evaluation summary paths.

### v1.1.38
- Date: 2026-03-09
- Snapshot folder: `ppt_agent/release/v1.1.38/`
- Changed files:
  - `ppt_agent/image_create.py`
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Upgraded LLM auto drawing to vector-driven output based on slide content.
  - Pipeline now persists vector sidecars (`.vector.json`, `.svg`) for generated images.
  - PPT rendering now prioritizes vector-spec drawing on slide and falls back to PNG when vector data is unavailable.

### v1.1.39
- Date: 2026-03-09
- Snapshot folder: `ppt_agent/release/v1.1.39/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/image_create.py`
  - `ppt_agent/image_evaluation.py`
  - `ppt_agent/image_improve.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Added user-controlled `thinking` switch for `kimi-k2.5` (`--kimi-thinking auto|on|off`).
  - Thinking selection is now propagated across plan generation, deck evaluation, and image-related LLM calls.
  - Auto mode supports runtime prompt so user decides per run.

### v1.1.40
- Date: 2026-03-09
- Snapshot folder: `ppt_agent/release/v1.1.40/`
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - Synced auth to prioritize Moonshot env key names (`MOONSHOT_API_KEY`, `MOONSHOTAPIKEY`).
  - Kept legacy Kimi env key names as fallback for compatibility.

## Sync Note (2026-03-09, Web Image Search Source Priority Update)
- When web image search is enabled, runtime now prefers Bing image search first.
- If Bing images are insufficient/unavailable, runtime automatically falls back to Wikimedia.
- CLI help is synced: `--allow-web-images` now states "prefer Bing, fallback to Wikimedia".

## Sync Note (2026-03-09, Paper-Content-Driven Web Image Query Update)
- Web image search queries are now derived from paper content, not only title/file name.
- Runtime extracts high-frequency paper keywords and combines them with paper stem to build query candidates.
- Query list is printed at runtime for traceability before fetching images.
- Bing remains the preferred source; Wikimedia is fallback when Bing results are insufficient.

## Sync Note (2026-03-10, Two-Stage Review Split)
- PPT review flow is split into two stages:
  - `plan-review`: evaluate logic, structure, module order, and language consistency on plan summary.
  - `render-review`: evaluate rendered PPT quality after export.
- Overall pass now requires `plan-review.passed=true`, `render-review.passed=true`, and `hard_rule_review.passed=true`.
- Evaluation payload now stores both review blocks and their summary inputs.

## Sync Note (2026-03-10, Stream Unicode Console-Safe Output)
- Fixed Kimi streaming output crash on Windows GBK console (`UnicodeEncodeError`).
- Added safe stream emission fallback: if direct print fails, emit escaped unicode text instead of crashing.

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
## 2026-03-10 Weak-Match Image Rule Alignment

- Found a policy conflict between docs and runtime: `logic_zh.md` allowed weak matches to downgrade to text-only, but `assign_images(...)` still forced nearly all non-C slides back to `use_image=true`.
- Updated runtime so explicit `use_image=false` is preserved and low-affinity non-C slides downgrade to text-only.
- Synced logic/history notes to reflect the new rule.

## 2026-03-10 Image Metadata Retrieval Upgrade

- Expanded `ImageAsset` to carry caption, optional OCR text, figure type, source paper, source section, figure id, keywords, and an embedding vector.
- `collect_images(...)` now writes per-image sidecar metadata caches and reuses them on later runs.
- `assign_images(...)` now ranks candidates by embedding similarity plus figure-type and metadata constraints instead of filename token overlap alone.

## 2026-03-11 Non-Interactive Auth/Model Selection Hardening

- `get_api_key(...)` now uses `--api-key` directly in non-interactive runs and keeps provider-matching env keys ahead of unrelated keys.
- `choose_model(...)` no longer rewrites CLI aliases before availability checks.
- `ensure_model_access(...)` now auto-selects the first provider-available model when the selected model is unavailable and the run is non-interactive.

## 2026-03-11 Repair Classification + Per-Attempt Repair Report

- `normalize_plan(...)` now classifies fixes into legality repairs and content repairs.
- Slides touched by content repairs are marked with `auto_repaired=true`, plus `repair_origin` and `repair_summary`.
- Evaluation JSON now includes `repair_report` with native slides, rule-repaired slides, truncated fields, and high-risk auto-repair slides.

## 2026-03-11 Repair Module Split

- Moved repair logic out of `ppt_agent.py` into new `ppt_repair.py`.
- Main flow now calls `ppt_repair.normalize_plan(...)`.
- Full end-to-end regression after the split succeeded and still emitted `repair_report` in attempt JSON.

## 2026-03-12 Targeted High-Risk Slide Repair

- Added a targeted repair stage that rewrites only `high_risk_auto_repair_slides` before image assignment.
- Repaired slides are merged back via `ppt_repair.merge_targeted_slide_repairs(...)`.
- `repair_report` now tracks `targeted_repaired_slides`.

## 2026-03-12 Skip-Review Regression Path

- Added `--skip-review` to bypass plan/render review for smoke and regression runs.
- Verified targeted-repair flow end-to-end through PPT + eval JSON artifacts under the skip-review path.

## 2026-03-12 Review Early-Stop Guards

- Added two early-stop rules to the reviewed regenerate loop:
  - stop if score does not improve for 3 consecutive rounds;
  - stop if the new round resolves none of the prior issues and also adds more issues.
- Eval JSON now includes `early_stop_reason` for traceability.

## 2026-03-12 RunContext + Manifest Artifact Layout

- Added `--artifact-root` and `--run-id`.
- Runtime artifacts now live under `artifact_root/runs/<run_id>/`.
- Added `manifest.json` and per-attempt raw/normalized plan snapshots.

## 2026-03-12 Review Failure Persistence

- Added an outer exception guard around plan-review and render-review.
- If review fails, runtime still writes a failed `eval_attemptN.json`, copies the current attempt PPT to final output, and marks manifest status as `review_failed`.

## 2026-03-13 Agent1 Artifact Tree Alignment

- Default artifact root now points to `ppt_agent/artifacts`.
- Each run directory now explicitly includes `logs/run.log` and `images/local_index.json`.
- The runtime artifact tree now matches the stable layout under `artifacts/runs/<run_id>/`.

## 2026-03-18 Non-Interactive Runtime Defaults + Pytest Harness Cleanup

- `choose_provider(...)` now defaults to `kimi` in non-interactive / EOF scenarios instead of waiting on stdin.
- `choose_model(...)` now auto-selects the first discovered/default model in non-interactive / EOF scenarios.
- `choose_kimi_thinking_mode(...)` now defaults to OFF in non-interactive / EOF scenarios.
- `main()` now reuses the first `/models` fetch result when calling `ensure_model_access(...)`, removing a duplicate startup network round trip.
- `assign_images(...)` now caches per-slide query preprocessing during image scoring, reducing repeated embedding/token work.
- `fetch_wikimedia_images(...)` now stages downloads inside the destination directory instead of system temp.
- Added `pytest.ini` to exclude archived `release/` tests from collection and disable `cacheprovider` for this environment.
- `test_web_image_fetch.py` temp artifacts currently fall back to `ppt_agent/.test_tmp` because `E:\workspace\agentdemo\temp` is not writable in the current environment.

## 2026-03-18 PPT Quality Upgrade

- Strengthened `build_plan_with_llm(...)` prompt rules so slide titles/core messages are more presentation-ready and adjacent slides vary framing more.
- Strengthened `build_targeted_slide_repairs_with_llm(...)` so repaired slides optimize for presentation quality, not just schema legality.
- `render_ppt(...)` now uses the existing `divider_image_path` for module divider pages.
- Added visual hierarchy upgrades in rendering:
  - title-slide roadmap chips;
  - module-divider image/stage panels;
  - content-slide card containers;
  - per-slide SIGMOD-stage chip;
  - image metadata chip above figure area.
- `set_shape_text(...)` now applies text-frame margins plus paragraph spacing/line spacing to improve readability.

## 2026-03-18 Lightweight Post-Generation Polish Pass

- Added `polish_plan_content(...)` between plan normalization/targeted repair and image assignment.
- This polish pass is local heuristic logic, not another LLM request.
- It now:
  - replaces generic slide titles with stronger claim-oriented wording derived from `core_message` or bullets;
  - compresses verbose `core_message` values into a clearer takeaway sentence;
  - removes near-duplicate bullets and backfills up to 4 concise bullets;
  - reduces repetition between adjacent slide titles.

## 2026-03-18 Auto Image Extraction from Paper PDF

- `--images-dir` is now optional.
- Runtime now extracts image candidates directly from the input paper PDFs first.
- `--reference-ppts` / `--reference-ppt` is kept only as an optional secondary source for extra `.pptx` image extraction.
- Added:
  - `extract_images_from_papers(...)`
  - `discover_reference_ppts(...)`
  - `extract_images_from_ppts(...)`
  - `collect_candidate_images(...)`
- Added `extracted_image_filter_reason(...)` to skip obvious icons/logos/decorations during PDF/PPTX extraction.
- Runtime now merges PDF-extracted assets, optional image-directory assets, and optional PPTX-extracted assets into one retrieval pool.
- Added unit coverage for both PDF image extraction and PPTX media extraction in `test_web_image_fetch.py`.
- `ImageAsset` now includes `source_kind` and `quality_score`.
- `score_image_asset(...)` now uses source/quality weighting so final PPT image assignment prefers stronger figure candidates, not just semantic similarity.

## 2026-03-19 Decouple `ppt_agent.py` to Render-Only

- Copied the previous full pipeline entry into new `ppt_pipeline.py`.
- Rewrote `ppt_agent.py` as a render-only module/CLI.
- `ppt_agent.py` now owns only:
  - text/layout/render helpers;
  - `render_ppt(...)`;
  - render CLI args such as `--plan-json`, `--output`, `--language`, `--image-cache-dir`.
- Updated tests to import pipeline-only image-fetch/extraction helpers from `ppt_pipeline.py`.
- Updated `quick.ps1` to call `ppt_pipeline.py`.

## 2026-03-19 Usage Command Refresh

- README command examples now default to paper-only pipeline runs with automatic PDF image extraction.
- Local image directory usage is now documented as optional `--image-dir`, not as the default path.
- Web-image example was updated to omit unnecessary local-image assumptions.
- Render-only command example for `ppt_agent.py --plan-json ...` remains documented separately.

## 2026-03-19 Prevent Cross-Paper Local Image Pollution

- Added:
  - `build_current_paper_aliases(...)`
  - `asset_is_current_paper_aligned(...)`
  - `filter_images_for_current_papers(...)`
- If PDF-extracted images exist for the current paper, unaligned `local_dir` assets are dropped before assignment.
- Runtime now logs how many unrelated local library images were filtered out.
- Added test coverage to ensure `other_paper.pdf` local assets are rejected when current-paper PDF images exist.

## 2026-03-19 Stricter Experiment-Figure Preference

- `score_image_asset(...)` now penalizes:
  - `local_dir` assets with empty `source_paper`;
  - experiment/table candidates without `figure_id`;
  - any candidate without `figure_id` when the slide query explicitly references `Figure`/`Table`.
- Added test coverage to ensure unlabeled local experiment images lose to current-paper PDF images with matching `figure_id`.

## 2026-03-19 Artifact Path Unified

- Merged legacy runs from repository-root `artifacts/runs/` into `ppt_agent/artifacts/runs/`.
- Removed the old repository-root `artifacts/` directory.
- User-facing artifact lookup is now unified to `ppt_agent/artifacts/` only.

## 2026-03-23 Layered Review With Hard-Rule Inspection

- Split review into three coordinated result blocks:
  - `plan-review` (LLM)
  - `render-review` (LLM)
  - `hard_rule_review` (deterministic artifact inspection)
- Added real-PPT hard checks in `ppt_review.py` for:
  - block/page overflow,
  - minimum rendered font size,
  - repeated content-slide titles,
  - text/image overlap,
  - caption vs retrieved `figure_id` mismatch,
  - experiment-slide figure/table reference mismatch,
  - placeholder / auto-filled slide leakage.
- Pipeline pass condition now requires all review layers to pass.
- Tightened overlap inspection to only count text-vs-image collisions, reducing false positives from nearby text boxes.
- Relaxed experiment-slide hard failure logic so missing `figure_id` does not fail by itself; citation is enforced when a concrete resolved id exists.
- Localized rendered SIGMOD stage chips so internal stage tokens do not leak into zh output.
- Disabled implicit same-directory reference PPT discovery; `.pptx` extraction now requires explicit `--reference-ppts`.
- Demoted `reference_ppt_extract` assets relative to current-paper PDF extracts during image ranking.
- Changed image-shortage policy to keep the strongest real-evidence matches first, downgrade the weakest image slides to text-only, and only then generate auto-drawn fallback figures.
- Plan summaries now include real-image budget plus `image_shortage` downgrade reasons so plan-review can evaluate conservative evidence-preserving fallbacks explicitly.
- Relaxed plan-review image-coverage scoring so the usual `<=3` no-image target becomes soft when the plan reports limited real-image budget and explicit shortage downgrades.
- Tightened dense-slide rendering:
  - long titles truncate earlier and render inside a taller title box;
  - experiment slides render fewer bullets and shorter support text;
  - image metadata chips stay above the figure canvas;
  - caption / rationale / mapping boxes use tighter budgets.
- Regression run `20260323_192155_123_DeepSeek_Review_Chec_deepseek_deepseek_reasone_9d0163fd` passed all review layers with `hard_rule_review.score=100`.
- Added a Windows-only PDF page-render fallback for vector-heavy papers when `pypdf` cannot extract bitmap figures.
- Verified on `DRFANNS.pdf`: run `20260323_200946_DRFANNS_Review_Check_deepseek_deepseek_reasone_8c13f0f2` produced 4 paper-derived image candidates, including rendered experiment pages 10/11/12.
- Added canonical internal `sigmod_stage` normalization before review/image assignment to prevent mixed zh/en stage labels from causing false plan-review failures.
- Added localized cover-title selection for zh output mode so English-only CLI titles do not leak into the rendered cover slide.
- Verified on `DRFANNS.pdf` run `20260323_221717_DRFANNS_Review_Check_deepseek_deepseek_reasone_9b5bcce0`: `render_review` passed and `hard_rule_review.score=100`.
- Placeholder `image_part_mapping` values are now rewritten into explicit region-to-claim mappings before review.
- Plan-review summaries now include assigned image asset names and explicit duplicate-image reporting.
- `DRFANNS.pdf` run `20260324_110947_DRFANNS_Review_Check_deepseek_deepseek_reasone_f2cae1a8` passed all three review layers.
- The Windows PDF-render fallback now crops the main figure/table region before admitting rendered PDF pages into the image pool.
- `DRFANNS.pdf` run `20260324_115546_DRFANNS_Review_Check_deepseek_deepseek_reasone_09ff83d8` still passed all three review layers after switching from whole-page rendered assets to cropped figure-region assets.
- Strengthened image-slide text generation and rendering:
  - `use_image=true` slides now aim for more figure-grounded bullets during planning;
  - planning now pushes image slides toward comparison / trend / local-evidence bullet structure;
  - repair auto-adds missing figure-explanation bullets from caption / rationale / mapping;
  - rendered image slides now show more visible explanatory text alongside the figure.
- Removed explicit stage-label plumbing from the active runtime:
  - `sigmod_stage` no longer appears in the active slide schema,
  - plan-review summaries no longer carry stage text,
  - title/divider/content slides no longer render roadmap or stage chips.
- Added richer fallback visuals for text-only slides:
  - text-only slides now default to a right-side explanatory visual,
  - that visual rotates across multiple deterministic layouts instead of repeating a single sketch.
- Expanded vector-PDF fallback image supply:
  - rendered experiment/table pages can now contribute the main crop plus a few deterministic sub-region crops,
  - which raises the count of real paper-derived image candidates during shortage handling.
- Added project-local canvas self-draw fallback before LLM auto-draw:
  - shortage policy now uses `real image -> canvas self-draw -> LLM generated`;
  - added `ppt_agent/canvas_draw.py` to emit deterministic PNG/SVG/vector artifacts under `images/canvas/`;
  - canvas artifacts keep sidecar metadata so normal retrieval and PPT rendering can reuse them.
- Tightened rendered-PDF figure cropping:
  - text-like edge bands are now trimmed from rendered PDF crops before they enter the image pool;
  - rendered sub-crops are re-cropped again after splitting, reducing正文 leakage into extracted figure assets.
- Replaced coarse rendered-page splitting with local-region detection:
  - rendered fallback pages now emit detected local figure/table regions instead of `top/bottom` coarse cuts;
  - when local regions exist, the original full rendered page is removed from the candidate pool.
- Added rendered text-fragment filtering:
  -正文片段主导的 rendered crops are now filtered before indexing;
  - this reduces “paper paragraph screenshot” images from reaching final slide assignment.
- Tightened rendered-page retention:
  - once local-region detection succeeds, the original full rendered page is removed from the candidate pool.
- Tightened rendered table/text handling:
  - text-heavy rendered table crops now face stricter filtering;
  - they are also down-ranked during assignment unless the slide explicitly needs a table/index-cost artifact.

## v1.1.41
- Date: 2026-04-07
- Changed files:
  - `ppt_agent/details.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/README.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added a dedicated ReAct-oriented architecture review doc (`details.md`);
  - corrected docs to reflect that `ppt_pipeline.py` is the active full entry and `ppt_agent.py` is render-only;
  - linked the new details doc from the maintained documentation set.

## v1.1.42
- Date: 2026-04-07
- Changed files:
  - `ppt_agent/details.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - rewrote `details.md` to explain the current workflow more explicitly;
  - added a Mermaid workflow diagram for the full pipeline;
  - clarified the split between `ppt_pipeline.py` and render-only `ppt_agent.py`.

## v1.1.43
- Date: 2026-04-07
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - fixed module C auto-fill so missing experiment slides remain image-required;
  - replaced corrupted Chinese repair/fallback strings in active code paths;
  - made `--api-key` deterministically override environment-key selection;
  - expanded hard-rule review from content-only checking to full-deck artifact checks;
  - added regression tests covering the repaired behaviors.

## v1.1.44
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - prevented module C from being downgraded to text-only during image-shortage policy handling;
  - replaced the duplicated render-only renderer with a thin wrapper over `ppt_pipeline.render_ppt(...)`;
  - replaced mojibake test fixtures with proper UTF-8 Chinese text;
  - added regression coverage for module C shortage fallback and render-only delegation;
  - corrected remaining documentation drift about the active entrypoint and render-only behavior.

## v1.1.45
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - aligned render-only output naming with the full pipeline and added early top-level plan validation;
  - recorded `image_policy_reason=weak_match` for non-C slides downgraded from image mode;
  - added real render-only smoke coverage plus invalid-plan and weak-match policy regressions.

## v1.1.46
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - stopped treating an empty initial image pool as a `weak_match` downgrade for non-C slides;
  - exposed `downgraded_for_weak_match` at deck level in the image-policy summary;
  - updated plan-review wording so conservative weak-match fallback is not conflated with arbitrary missing evidence;
  - added regressions for empty-pool canvas fallback and weak-match summary visibility.

## v1.1.47
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added divider-image assignment records to `image_policy_report`;
  - surfaced divider-image coverage in the plan-review summary;
  - added regressions for divider-image reporting visibility.

## v1.1.48
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - exposed divider/content image reuse via `divider_content_duplicate_assets`;
  - updated plan-review summary and prompt wording to rely on explicit divider/content overlap data;
  - added regressions for divider/content overlap visibility.

## v1.1.49
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - made divider-image selection prefer unused assets after content-slide assignment;
  - kept divider/content overlap reporting only for unavoidable reuse cases;
  - added regressions for both de-dup preference and unavoidable overlap fallback.

## v1.1.50
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added divider-quality compromise metadata to image-policy reporting;
  - exposed divider de-dup quality tradeoffs in the plan-review summary;
  - added regressions for divider-quality compromise visibility.

## v1.1.51
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - allowed divider/content reuse when the divider-quality gap to the best unused candidate is too large;
  - exposed `reuse_reason=quality_gap` / `reuse_reason=pool_exhausted` in divider assignment metadata and review summary;
  - added regressions for quality-gap-driven divider reuse fallback and threshold override;
  - made the divider reuse quality-gap threshold configurable via `--divider-reuse-quality-gap-threshold`.

## v1.1.52
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - kept canvas / LLM fallback images attempt-local so failed retries no longer mutate the shared candidate image pool;
  - made divider `quality_compromised_to_avoid_reuse` reflect the actual quality gap instead of the configured reuse threshold;
  - added regressions for attempt-local fallback isolation and threshold-independent divider quality-compromise reporting.

## v1.1.53
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - marked `--skip-review` outputs as unreviewed instead of passed;
  - deduplicated hard-rule placeholder penalties to one issue per slide;
  - tightened render-only nested plan validation and added regressions for all three behaviors.

## v1.1.54
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - replaced mojibake-only Chinese placeholder detection with normal UTF-8 `自动补齐页`;
  - updated placeholder regressions to use UTF-8 Chinese fixtures and added a Chinese-only placeholder detection test;
  - added CLI-level regression coverage for divider-threshold validation and manifest persistence.

## v1.1.55
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - made `run_id` generation collision-resistant for rapid consecutive runs;
  - moved numeric CLI validation ahead of provider/model selection and run-dir side effects;
  - added regressions for rapid run-id uniqueness and side-effect-free invalid threshold rejection.

## v1.1.56
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - replaced the remaining active zh repair mojibake with normal UTF-8 visual-evidence text;
  - rejected explicit duplicate `--run-id` reuse instead of silently merging artifacts into an older run;
  - added regressions for UTF-8 zh repair-helper output and duplicate run-id rejection.

## v1.1.57
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed `repair_report` to distinguish auto-filled vs rewritten image-part mappings;
  - moved invalid `--total-slides` rejection into the early no-side-effect CLI validation stage;
  - added regressions for both behaviors.

## v1.1.58
- Date: 2026-04-08
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed targeted repair so slides switched to `use_image=false` no longer keep stale assigned-image artifacts;
  - preserved detailed targeted-repair `content_repairs` reason codes instead of collapsing them to only `targeted_llm_repair_applied`;
  - added regressions for stale-image cleanup and targeted-repair telemetry.

## v1.1.59
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed targeted-repair risk reporting so detailed targeted repairs no longer force `high_risk=false`;
  - restored `high_risk_auto_repair_slides` tracking for targeted repairs when merged repair reasons remain substantial;
  - extended targeted-repair regressions to cover slide-level and deck-level high-risk telemetry.

## v1.1.60
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed targeted-repair deck-level high-risk telemetry so inherited legality reasons are preserved in `high_risk_auto_repair_slides`;
  - added a regression for inherited-legality targeted high-risk reporting;
  - kept targeted repair audit output aligned between slide-level and deck-level risk explanations.

## v1.1.61
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed targeted-repair legality telemetry so resolved inherited legality reasons are cleared instead of remaining stale;
  - kept unresolved inherited legality reasons visible in deck-level high-risk reporting;
  - added regressions for both legality-preservation and legality-clearance cases.

## v1.1.62
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - extended targeted legality cleanup to resolved list-shape legality reasons such as `image_query_not_list_replaced` and `image_part_mapping_not_list_replaced`;
  - made targeted high-risk state recomputable instead of sticky from the previous slide state alone;
  - added regressions for legality cleanup and high-risk de-escalation after targeted repair.

## v1.1.63
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - cleared stale inherited content-repair reasons during targeted repair when caption/rationale/mapping are explicitly supplied later;
  - allowed high-risk targeted slides to de-escalate once those stale inherited content-repair reasons are resolved;
  - added regressions for content-repair cleanup and the resulting risk downgrade.

## v1.1.64
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - made targeted inherited content-repair cleanup depend on the final merged slide state rather than only on explicit field overrides in the latest targeted edit;
  - allowed stale inherited content reasons to clear during later unrelated targeted edits when the current slide state was already fixed;
  - added regressions for current-state cleanup and the resulting high-risk downgrade.

## v1.1.65
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_repair.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - cleared stale inherited image-shape legality reasons when targeted repair intentionally converts a slide to text-only mode;
  - allowed that text-only transition to remove the resulting stale high-risk state;
  - added a regression for the text-only legality/high-risk cleanup path.

## v1.1.66
- Date: 2026-04-09
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - added explicit constrained-real-image-budget telemetry so plan-review does not falsely fail text-heavy decks that intentionally preserve scarce real evidence images;
  - reconciled stale caption figure ids to the actually assigned image metadata during image assignment, preventing hard-rule figure-id mismatch errors;
  - moved cover-slide decorative shapes fully inside the slide canvas and added regressions for cover bounds, budget telemetry, and caption/id alignment;
  - re-ran the full `curator.pdf` workflow and verified a pass on attempt 1 with `hard-rule review: score=100`.

## v1.1.67
- Date: 2026-04-10
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - limited hard-rule blocking to structural/export defects instead of failing on every warning;
  - deduplicated hard-rule text/image overlap penalties to one count per slide;
  - restored independent image metadata backfill for missing `source_paper` / `source_section` even when caption sidecar data already exists.

## v1.1.68
- Date: 2026-04-10
- Changed files:
  - `AGENTS.md`
  - `ppt_agent/AGENTS.md`
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/test_web_image_fetch.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - unified test, render-only, and normal runtime outputs under `ppt_agent/artifacts`;
  - moved test temp roots to `ppt_agent/artifacts/test_tmp`;
  - rejected render-only and full-pipeline output roots outside `ppt_agent/artifacts`.

## v1.1.69
- Date: 2026-04-10
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_agent.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - moved full-pipeline `--artifact-root` rejection ahead of provider/model/API setup so invalid output roots fail without extra side effects;
  - replaced render-only string-prefix containment checks with real artifact-path ancestry checks;
  - normalized relative full-pipeline `--artifact-root` and relative render-only `--image-cache-dir` values into `ppt_agent/artifacts`, preserved repo-relative `ppt_agent/artifacts/...` paths without double nesting, delayed render-only directory creation until cache validation passes, and kept the new regressions isolated under `ppt_agent/artifacts/test_tmp`.

## v1.1.70
- Date: 2026-04-11
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - stopped immediately downgrading non-Module-C weak-match slides and now gives them canvas / LLM fallback-image attempts first;
  - added zh terminology cleanup plus tighter Module B data-structure compression in the final plan-polish pass;
  - added regressions for weak-match fallback behavior, forced weak-match downgrade without fallback, and Module B text cleanup.

## v1.1.71
- Date: 2026-04-13
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/canvas_draw.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `.learnings/ERRORS.md`
- Summary:
  - replaced zh term-localization placeholder question marks with real UTF-8 Chinese terminology in `polish_plan_content(...)`;
  - repaired `canvas_draw.py` zh keyword matching and fallback labels so canvas fallback figures no longer render mojibake text;
  - added regression coverage for both the localized terminology output and UTF-8 canvas-label generation.

## v1.1.72
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/README.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/test_agent_logic.py`
- Summary:
  - cleaned current-facing docs so the active output policy consistently points to `ppt_agent/artifacts/runs/<run_id>/...`;
  - clarified that legacy folders such as `ppt_agent/output` and `.test_tmp` are leftover directories, not the canonical destination for new artifacts;
  - replaced stale test fixture paths that still referenced `ppt_agent/output/...`.

## v1.1.73
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/quick.ps1`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/AGENTS.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - made the operational docs and quick script portable so `ppt_agent` can be moved and run without depending on an `agentdemo` parent folder name;
  - changed current-facing path examples from `E:\workspace\agentdemo\...` to `<ppt_agent>/...` or script-local relative paths;
  - kept runtime artifact behavior anchored to the `ppt_agent` directory itself.

## v1.1.74
- Date: 2026-04-14
- Changed files:
  - `AGENTS.md`
  - `ppt_agent/AGENTS.md`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/quick.ps1`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - renamed the active project directory from `agent1/` to `ppt_agent/`;
  - updated active docs, bootstrap rules, and current code/test path references to the new `ppt_agent` name;
  - intentionally left archived release snapshots and generated artifact payloads unchanged.

## v1.1.75
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - repaired current-facing markdown docs so they match the active runtime again;
  - fixed stale docs that still described `ppt_agent.py` as the full pipeline entry, a single `evaluate_ppt_quality(...)` review stage, or Wikimedia-only web-image supplementation;
  - corrected render-only relative-output guidance and rewrote current `_zh` mojibake sections;
  - clarified that remaining `sigmod_stage` notes are historical context only, not active runtime requirements.

## v1.1.76
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/AGENTS.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added a standing rule that if Chinese text in a Chinese markdown doc becomes garbled, the agent must repair it automatically in the same turn without waiting for a separate request;
  - synced the maintenance-rule update into session history and changelog.

## v1.1.77
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/requirements.txt`
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added an initial optional LangGraph orchestration entry for the PPT pipeline;
  - kept the first graph coarse-grained and reused the existing plan/repair/image/render/review business functions instead of rewriting internals;
  - preserved artifact routing, skip-review semantics, and the three-layer pass rule while exposing the attempt loop as a LangGraph state graph.

## v1.1.78
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - switched the old `ppt_pipeline.py` `main()` entry to delegate through the LangGraph runtime;
  - added compatibility binding sync so existing tests and patched `ppt_pipeline.*` behaviors still flow into `ppt_graph`;
  - added delegation regression coverage and verified focused tests plus local syntax compilation.

## v1.1.79
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - refined the LangGraph orchestration from a coarse attempt node into explicit planning/repair/image/render/review/finalize nodes;
  - preserved legacy `review_failed` artifact persistence by adding a dedicated graph finalizer for review-stage errors;
  - synced current docs to the finer graph structure.

## v1.1.80
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added focused node-level regression coverage for the LangGraph runtime;
  - split provider/model/api-key setup into explicit graph state nodes (`validate_inputs`, `resolve_model_auth`, `initialize_run`);
  - kept current artifacts, review semantics, and failure finalization behavior unchanged while making the graph progression clearer.

## v1.1.81
- Date: 2026-04-14
- Changed files:
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - cleaned the review-side LangGraph flow into explicit aggregation, eval-persistence, and completion nodes;
  - added focused regression tests for review aggregation and next-step route decisions;
  - kept `review_failed`, early-stop, and normal pass/max-attempt behavior aligned with the prior runtime semantics.

## v1.1.82
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - split the old image/input preparation stage into explicit LangGraph nodes (`load_papers`, `collect_base_images`, `collect_web_images`, `finalize_image_pool`);
  - added artifact-backed graph checkpoints under `artifacts/runs/<run_id>/checkpoints/` plus `--resume-run-id <run_id>` and `--checkpoint-mode off`;
  - added focused regression coverage for image-node routing, checkpoint roundtrip, and resume entry-point dispatch.

## v1.1.83
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed LangGraph checkpoint serialization for the `python .\\ppt_pipeline.py` script-entry path where runtime dataclass objects can come from `__main__`;
  - switched serializer recognition to dataclass structure/type-name handling so `RunContext` no longer fails JSON persistence at `initialize_run`;
  - added regression coverage for script-shape `RunContext` checkpoint serialization.

## v1.1.84
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - redacted `api_key` from checkpoint JSON and slimmed `PaperDoc.text` out of checkpoint persistence;
  - allowed `--resume-run-id` to work without re-supplying `--paper`;
  - fixed relative `--artifact-root` handling so repo-local paths such as `.\\artifacts` no longer expand into nested `artifacts\\artifacts\\...`;
  - added focused regression coverage for secret redaction, resume-without-paper, and relative artifact-root resolution.

## v1.1.85
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - refreshed the paper-PDF image extraction path to keep rendered main crops together with detected regions instead of letting regions hard-replace the main figure candidate;
  - changed extracted-image filtering from mostly hard rejection to hard-filter plus soft-scoring, reducing false negatives on diagrams, tables, pipelines, and algorithm-like assets;
  - added perceptual-hash near-duplicate suppression, metadata-confidence propagation, local-image alignment demotion instead of blanket drops, and default JSONL debug reporting for image candidates;
  - added focused regression coverage for vector-page fallback triggering, black/white pipeline retention, softened local-image gating, and embedded-vs-rendered near-duplicate preference.

## v1.1.86
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - tightened `ImageAsset` fallback metadata inference so noisy numeric section titles and weak mention snippets no longer inflate `source_section` or metadata confidence;
  - added explicit fallback-confidence handling in `find_best_paper_context(...)` and stricter adoption thresholds in `build_image_asset(...)`;
  - added focused regression coverage for numeric-section rejection and meaningful-section preference.

## v1.1.87
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added a bounded local malformed-JSON repair fallback to `call_llm_json(...)` for tail-truncated model outputs;
  - kept clearly non-JSON responses on the normal failure path;
  - added focused regression coverage for repaired truncated JSON and unrepaired non-JSON content.

## v1.1.88
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - tightened `source_section` validation again so sentence-like body fragments no longer pass as fake section titles;
  - added source/extraction-specific metadata-confidence ceilings so rendered PDF fallback crops stay below embedded-image confidence levels;
  - added focused regression coverage for body-fragment section rejection and rendered metadata-confidence capping.

## v1.1.89
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added rendered-fragment risk scoring so page-like rendered crops are penalized during candidate ranking and exposed in debug output;
  - when rendered local regions already exist, page-fragment-like rendered main crops are now dropped before candidate-pool ranking instead of being kept by default;
  - verified on repeated `curator.pdf` reruns that the candidate pool dropped from `14` to `9` and rendered-main candidates dropped from `7` to `2`.

## v1.1.90
- Date: 2026-04-15
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - inspected the real assigned images in the final `curator.pdf` deck and confirmed the remaining problem was unique-image pressure forcing later slides to consume leftover high-fragment rendered mains;
  - updated `assign_images(...)` to treat high-fragment rendered main crops as unsafe capacity and proactively generate fallback figures before those page-like crops are forced onto later image-required slides;
  - verified on another real rerun that the previous bad `slide 19` assignment switched from a `page 9` rendered main crop to a rendered region, leaving only one high-fragment rendered main crop in the final deck.

## v1.1.91
- Date: 2026-04-20
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - fixed Bing web-image download temporary files so they are created under the Bing artifact directory instead of the system temp directory;
  - added a minimal local state-graph fallback in `ppt_graph.py` so missing optional `langgraph` no longer breaks test collection or the graph orchestration path in dependency-light environments;
  - synchronized `--image-max-regen` docs to the actual default `3` and valid range `1..3`.

## v1.1.92
- Date: 2026-04-20
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/test_web_image_fetch.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - hardened checkpoint serialization so nested `args.api_key` is redacted alongside top-level `api_key`;
  - added loadable-image validation for local image candidates and web-image downloads before they enter indexing/assignment;
  - imported `Any` in `ppt_pipeline.py` for the `ImageAsset.debug_info` type annotation and added regression coverage for the three fixes.

## v1.1.93
- Date: 2026-04-20
- Changed files:
  - `ppt_agent/requirements.txt`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added `pytest>=8.0.0` to required project dependencies so fresh installs can run the configured pytest harness;
  - documented that `pytesseract` remains optional because OCR gracefully skips when unavailable.

## v1.1.94
- Date: 2026-04-20
- Changed files:
  - `ppt_agent/requirements.txt`
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - installed and required `pytesseract>=0.3.13`;
  - configured OCR to auto-discover Tesseract from `TESSERACT_CMD`, the user-level Windows install, Program Files, or the project tools directory;
  - verified the local Tesseract binary at `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe` and added regression coverage for env-based command discovery.

## v1.1.95
- Date: 2026-04-21
- Changed files:
  - `ppt_agent/ppt_pipeline.py`
  - `ppt_agent/ppt_graph.py`
  - `ppt_agent/ppt_review.py`
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added single-directory-name validation for `--run-id` and `--resume-run-id`, plus resolved-path containment checks under `artifacts/runs`;
  - constrained `PPT_IMAGE_DEBUG_REPORT` so image debug reports cannot be written outside `ppt_agent/artifacts`;
  - made rendered text/image overlap a blocking hard-rule defect while keeping small-font and repeated-title warnings threshold-based;
  - kept resume output naming tied to the checkpoint state instead of applying a fresh `--output` override mid-run.

## v1.1.96
- Date: 2026-04-21
- Changed files:
  - `ppt_agent/test_agent_logic.py`
  - `ppt_agent/README.md`
  - `ppt_agent/logic.md`
  - `ppt_agent/logic_zh.md`
  - `ppt_agent/skill.md`
  - `ppt_agent/skill_zh.md`
  - `ppt_agent/history.md`
  - `ppt_agent/log.md`
- Summary:
  - added regression coverage for filename-only `PPT_IMAGE_DEBUG_REPORT` overrides;
  - verified that `PPT_IMAGE_DEBUG_REPORT=debug.jsonl` writes under the current run image artifact directory instead of the working directory.

