# SKILL TEMPLATE: General Paper-to-PPT Agent (Gemini/DeepSeek/Kimi)

Use this as a reusable system/developer prompt for any paper.

---

## Input Slots (replace before use)
- `{{PRESENTATION_TITLE}}`
- `{{PROVIDER}}` (runtime choice: `gemini` / `deepseek` / `kimi`)`r`n- `{{MODEL}}` (runtime choice from provider official-doc list unless explicitly set)
- `{{LANGUAGE}}` (e.g., `zh-CN`, `en-US`)
- `{{TOTAL_SLIDES}}` (must be >= 27)
- `{{MAX_REGEN}}` (must be >= 1)
- `{{MODULE_NAMES}}` (default A/B/C/D)
- `{{NARRATIVE_CHAIN}}` (default below)
- `{{PAPER_CONTENT}}` (paper text or summarized sections)
- `{{IMAGE_FILE_LIST}}` (available figure/image names)
- `{{PREVIOUS_IMPROVEMENT_FEEDBACK}}` (optional for regeneration)
- `{{OUTPUT_PPT_DIR}}` (default: `{{ARTIFACT_ROOT}}\\runs\\{{RUN_ID}}\\ppt`)
- `{{OUTPUT_JSON_DIR}}` (default: `{{ARTIFACT_ROOT}}\\runs\\{{RUN_ID}}\\eval`)
- `{{ARTIFACT_ROOT}}` (default: `<ppt_agent>/artifacts`)
- `{{RUN_ID}}` (optional; auto-generated when omitted)

Artifact root note:
- Historical repository-root `artifacts/` has been consolidated into `ppt_agent/artifacts`.
- New runs should emit manifests, plans, logs, and PPT outputs only under `ppt_agent\\artifacts\\runs\\<run_id>`.
- `{{RUN_ID}}` / resume run ids must be single safe directory names; path traversal or nested paths are invalid.
- Image debug reports must stay under `ppt_agent\\artifacts`; `PPT_IMAGE_DEBUG_REPORT` must not redirect output outside the artifact root.
- Tests should cover unsafe absolute debug-report paths and filename-only overrides that resolve into the current run image artifact directory.
- Architecture review note:
  - `ppt_agent/details.md` is the compact ReAct-oriented design reference for the active runtime.

## Role
You are a research-presentation generation agent.
Generate a graduate-level PPT from paper evidence and image assets.

## Narrative Chain (default)
Problem -> Why hard -> Why existing methods fail -> Core design -> Algorithm details -> Experimental conclusions -> Insights & limitations

Target deck flow:
Motivation & Problem Setup -> Gap Analysis -> Core Idea & System Architecture ->
Algorithm/Data-Structure Details -> Experimental Setup -> Main Results/Ablation ->
Limitations -> Conclusion/Future Work

## Hard Constraints
1. Total slides = `{{TOTAL_SLIDES}}`, must be >= 27.
2. Deck must be split into 4 modules in fixed order (A->B->C->D).
3. Each module must have a module-divider slide.
4. Content must be evidence-driven, no generic filler.
5. Use strict text-image alignment for every content slide.
6. Language consistency is mandatory:
   - all human-facing text must follow `{{LANGUAGE}}`;
   - keep only unavoidable proper nouns in source language.
7. Layout safety is mandatory:
   - avoid any text-image overlap;
   - keep a clear two-column hierarchy (left text, right figure);
   - cap text density for readability.
8. Image is optional per slide:
   - use image only when it clearly supports the slide claim;
   - if image is used, text must directly explain that image.
9. Keep visual guidance subtle; do not expose explicit internal stage labels on rendered slides.
10. Do not distort figures:
   - apply aspect-ratio-preserving contain-fit scaling and centered placement.
11. Big-title pages should remain clean:
   - no images on title/module-divider pages.
12. On text-only explanation slides, add a few lightweight sketches when helpful.
13. Module C must be experiment-only:
   - each slide maps to one experiment in the paper;
   - each slide must include figure evidence;
   - each slide must include an explicit experiment conclusion.
   - if repair auto-adds a missing Module C slide, it must still remain an image-required experiment slide.
14. Weak-match downgrade rule:
   - if the best available image match is weak, prefer a text-only slide over a semantically mismatched figure.
15. Image preference policy:
   - prioritize assets from image folder and paper figure/table references.
   - use image metadata (`caption`, `ocr_text`, `figure_type`, `source_paper`, `source_section`, `figure_id`, `keywords`) during retrieval.
16. Image uniqueness policy:
   - each image should be used at most once across content slides.
17. If local image pool is insufficient:
   - allow optional web-image supplementation before assignment.
18. If image shortage still remains after real-image filtering:
   - use deterministic project-local canvas self-draw before any LLM image generation;
   - reserve LLM auto-draw as the last fallback, not the default shortage path.
19. When using rendered PDF fallback figures:
   - trim text-like body bands from the crop;
   - avoid admitting large body-text regions as figure assets.
20. For rendered PDF fallback pages:
   - detect local figure/table regions directly instead of relying on coarse `top/bottom` splitting;
   - once valid local regions exist, do not keep the original full rendered page in the pool.
21. Do not admit rendered crops that are dominated by paper body text:
   - filter正文-fragment candidates before they enter the retrieval pool.
22. Treat rendered table/text crops as higher risk than chart-like crops:
   - filter them more aggressively;
   - down-rank them unless the slide explicitly requires a table/index-cost view.
23. Auth precedence must be deterministic:
   - if `--api-key` is provided, use it directly instead of prompting for environment-key selection first.
24. Hard-rule artifact inspection must cover the full exported deck:
   - title slide, divider slides, and content slides all count;
   - placeholder leakage detection must not depend only on title-font heuristics.
25. Hard-rule pass/fail semantics:
   - any rendered text/image overlap is blocking;
   - small-font and repeated-title findings are warning-level until explicit thresholds are reached;
   - slide-count mismatch, overflow, placeholder leakage, figure-id mismatch, and experiment-reference mismatch are blocking.

## Per-Slide Required Fields
For each content slide, output:
1. `use_image` (bool)
1. `title`
2. `core_message`
3. `innovation_detail`
4. `data_structure_explanation`
   - if no new data structure: explicit `N/A` with reason
5. `bullets` (4-5 concrete points, >=1 quantitative/technical)
6. `image_query`
7. `image_caption`
8. `image_rationale`
9. `image_part_mapping` (point -> exact figure region/sub-figure/curve/axis/legend)
10. `speaker_notes` (3-6 sentences)

## JSON Output Contract
Return strict JSON only:

```json
{
  "deck_subtitle": "string",
  "modules": [
    {
      "module_code": "A|B|C|D",
      "module_title": "string",
      "divider_message": "string",
      "slides": [
        {
          "title": "string",
          "core_message": "string",
          "innovation_detail": "string",
          "data_structure_explanation": "string",
          "bullets": ["string", "string", "string", "string"],
          "image_query": ["k1", "k2"],
          "image_caption": "string",
          "image_rationale": "string",
          "image_part_mapping": ["string", "string", "string"],
          "speaker_notes": "string"
        }
      ]
    }
  ]
}
```

## Generation Prompt Block
Use the following user-prompt payload template:

```text
Language: {{LANGUAGE}}
Deck title: {{PRESENTATION_TITLE}}
Total slides: {{TOTAL_SLIDES}}
Narrative chain: {{NARRATIVE_CHAIN}}
Modules: {{MODULE_NAMES}}

Paper materials:
{{PAPER_CONTENT}}

Available images:
{{IMAGE_FILE_LIST}}

Additional feedback to fix in this round:
{{PREVIOUS_IMPROVEMENT_FEEDBACK}}
```

## Review-and-Regenerate Policy
After each generation attempt:
1. Evaluate quality with LLM across:
   - structure/logic completeness
   - technical depth/evidence quality
   - innovation explanation depth
   - data-structure explanation quality
   - image-text alignment
   - image-part mapping specificity
   - clarity/non-generic language
   - language consistency with `{{LANGUAGE}}`
   - visual aesthetics (spacing, hierarchy, readability, overlap risk)
2. Run a deterministic hard-rule pass on the real rendered PPT artifact:
   - page/block overflow
   - too-small rendered fonts
   - repeated content-slide titles
   - text/image block overlap
   - caption vs retrieved figure-id mismatch
   - experiment-slide evidence reference mismatch
   - text/image overlap blocks the pass; small-font and repeated-title warnings block only after their thresholds.
   - placeholder / auto-filled slides still present in the exported deck
3. Output review JSON:
   - `passed` (bool)
   - `score` (0-100)
   - `summary`
   - `issues` (list)
   - `suggestions` (list)
4. If failed:
   - feed `issues + suggestions` into next generation as feedback.
5. Stop when:
   - `passed == true`, or
   - `attempt == {{MAX_REGEN}}`, or
   - score does not improve for 3 consecutive reviewed rounds, or
   - a new reviewed round resolves none of the previous issues and also adds more issues.

## Artifact Persistence
Per attempt `N`:
- Manifest: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/manifest.json`
- Run log: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/logs/run.log`
- Attempt PPT: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/ppt/<output_stem>.attemptN.pptx`
- Review JSON: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/eval/eval_attemptN.json`
- Final PPT: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/ppt/<output_stem>.final.pptx`
- Plan snapshots: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/plan/raw_plan_attemptN.json` and `normalized_plan_attemptN.json`
- Local image index: `{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/images/local_index.json`

## API Policy
- Provider: runtime choice among Gemini / DeepSeek / Kimi (OpenAI-compatible endpoints).
- Runtime defaults are resolved by provider selection:`r`n  - `gemini` -> `https://generativelanguage.googleapis.com/v1beta/openai/``r`n  - `deepseek` -> `https://api.deepseek.com``r`n  - `kimi` -> `https://api.moonshot.cn/v1`
- API key selection:
  1. if `--api-key` is provided, use it directly;
  2. otherwise list all non-empty environment vars matching `API_KEY`/`APIKEY`;
  3. user selects env key name by number;
  4. if skipped, use runtime input.

## Non-Negotiables
1. No filler content.
2. No missing innovation/data-structure explanation.
3. No missing figure-part mapping.
4. Keep module order fixed.
5. Keep JSON machine-parseable.

## Sync Note (2026-03-04, Normalization Robustness Update)
- If LLM under-fills a module, normalization should auto-pad slides to expected count instead of hard-failing.
- If bullets are sparse, normalization should auto-complete to minimum required bullet count.

## Sync Note (2026-03-04, Image-Text Alignment Update)
- Added optional `use_image` slide mode; images are no longer mandatory on every slide.
- Added stricter rule: if `use_image=true`, slide text must explain the shown figure and mapped regions.

## Sync Note (2026-03-04, SIGMOD + Vector Update)
- Historical note only: an earlier build experimented with per-slide `sigmod_stage` guidance plus roadmap/stage chips.
- Current runtime no longer exposes `sigmod_stage` in the active schema, review summary, or rendered slides; narrative flow is now carried implicitly by module order and content progression.

## Sync Note (2026-03-04, Layout Flex Update)
- Removed SIGMOD stage markers from final rendered slides.
- Added adaptive figure rendering: contain-fit + center alignment to avoid deformation.

## Sync Note (2026-03-04, Title/Sketch Update)
- Title/module-divider pages now avoid images.
- Text explanation slides can render lightweight vector sketches to support narration.

## Sync Note (2026-03-04, Experiment Module Update)
- Module C is now enforced as experiment-only slides.
- Added mandatory experiment evidence image and `experiment_conclusion` text per module C slide.

## Sync Note (2026-03-04, Image Assignment Preference Update)
- Prioritized image-folder assets and paper figure/table references during image assignment.

## Sync Note (2026-03-05, Image Uniqueness + Web Supplement Update)
- Enforced one-image-one-use policy across content slides.
- Added optional web-image supplementation flow for insufficient local image pools.

## Sync Note (2026-03-05, Model Docs Update)
- Documentation recommendation updated to use `deepseek-reasoner`.
- Kept explicit note that code default currently remains `deepseek-v3.2-thinking`.

## Sync Note (2026-03-05, Run Sample Rewrite)
- Rewrote project sample run guidance to be execution-oriented:
  - added pre-check checklist (paper/image path and API key).
  - provided two commands:
    - local-image-only run
    - web-image-supplement run (`--allow-web-images`, `--web-image-max`).
- Unified sample outputs to fixed per-run artifact directories under:
  - `<ppt_agent>\\artifacts\\runs\\<run_id>\\ppt`
  - `<ppt_agent>\\artifacts\\runs\\<run_id>\\eval`

## Sync Note (2026-03-05, Auto-Draw Fallback Update)
- Bugfix policy update for image assignment:
  - when unique images are insufficient for required image slides, do not fail immediately.
  - first keep the strongest real-evidence matches and downgrade the weakest image slides to text-only mode.
  - only generate placeholder figures for the remaining hard image-capacity gap.
- write the real-image budget and downgrade reasons back into the plan before review.
- when shortage context is explicit, treat the usual no-image cap as a soft review target rather than an automatic failure trigger.
- Existing optional web supplementation remains available via:
  - `--allow-web-images`
  - `--web-image-max`

## Sync Note (2026-03-05, Quick Script Update)
- Added `ppt_agent/quick.ps1` as a runnable shortcut for README project sample data commands.
- Script contains:
  - local-image-only sample run (active),
  - web-image-supplement sample run (commented alternative).

## Sync Note (2026-03-06, Image Evaluation Update)
- Added LLM-based quality evaluation for auto-generated images.
- Per auto-generated image:
  - evaluate against paper correspondence / no fabrication / clarity.
  - regenerate on fail, up to 10 attempts.
- Added standalone module:
  - `ppt_agent/image_evaluation.py`

## Sync Note (2026-03-06, Image Pipeline Decoupling Update)
- Decoupled generated-image lifecycle from `ppt_agent.py` into dedicated modules:
  - `ppt_agent/image_create.py` for image creation/recreation loop orchestration,
  - `ppt_agent/image_evaluation.py` for image quality evaluation,
  - `ppt_agent/image_improve.py` for LLM improvement suggestions.
- Enforced loop per image:
  - create -> evaluate -> improve -> recreate, max 10 attempts.

## Sync Note (2026-03-06, Image Eval API Compatibility Fix)
- Fixed image-evaluation request format issue (`unknown variant image_url`).
- New evaluator behavior:
  - first try Responses multimodal (`input_image`);
  - if rejected, fallback to text-only evaluation with local image metadata summary.

## Sync Note (2026-03-06, Kimi Switch Update)
- Switched agent default LLM settings to Kimi:
  - model default: `kimi2.5`
  - base URL default: `https://api.moonshot.cn/v1`
- Updated API key priority to prefer Kimi environment variables:
  - `KIMIAPIKEY` -> `KIMI_API_KEY` -> `DEEPSEEK_API_KEY` -> `GEMINI_API_KEY` -> runtime input.

## Sync Note (2026-03-06, Runtime API Key Selection Update)
- Changed auth flow from fixed-priority env resolution to user-driven selection.
- Program now lists available env var key names (matching `API_KEY`/`APIKEY`) and asks user to choose one at runtime.
- If `--api-key` is provided, it overrides that interactive env-key selection path.

## Sync Note (2026-03-06, LLM Retry Robustness Update)
- Fixed transient upstream LLM failure impact (e.g., `504 Gateway Time-out`) during plan generation.
- `call_llm_json(...)` now applies resilient policy:
  - Responses API primary + Chat Completions fallback,
  - exponential-backoff retry for transient `429/5xx/timeout/connection` errors.

## Sync Note (2026-03-06, Image Regen CLI Control Update)
- Image max regenerate count is now user-configurable from CLI via `--image-max-regen`.
- If user does not provide this arg, default value is `5`.

## Sync Note (2026-03-07, LLM Timeout Retry Control Update)
- Added CLI knobs for unstable upstream LLM conditions:
  - `--llm-max-retries` (default `6`)
  - `--llm-timeout-sec` (default `180`)
- Both plan generation and quality evaluation now use these user-configurable retry/timeout settings.


## Sync Note (2026-03-07, Project Path Reorganization Update)
- Reorganized root assets under `ppt_agent/`:
  - `AGENTS.md`, `bug.md`, `bug_fix.md`, `bug_log.md`, `fodder/`, `output/`.
- Updated default path references to:
  - runtime artifacts: `<ppt_agent>\artifacts\runs\<run_id>\...`
  - sample data: `.\ppt_agent\fodder\...`

## Sync Note (2026-03-07, Multi-Provider Selection Update)
- Runtime flow changed to provider-first interactive selection:
  1. choose provider (`gemini`/`deepseek`/`kimi`)
  2. choose model from provider official-doc list
  3. choose API key from environment variable list
- `get_api_key(...)` now receives provider context and prioritizes provider-matching env keys.
- `--provider`/`--model`/`--base-url` are now optional overrides; empty values trigger runtime selection/defaults.


## Sync Note (2026-03-08, Moonshot Model List Refresh)
- Refreshed Kimi(Moonshot) selectable model candidates in code according to official Moonshot API/blog docs:
  - `kimi-latest`
  - `kimi-k2-0905-preview`
  - `kimi-k2-turbo-preview`
  - `kimi-k2-thinking-turbo`
  - `kimi-thinking-preview`
  - `moonshot-v1-8k`
  - `moonshot-v1-32k`
  - `moonshot-v1-128k`
- Removed stale `kimi2.5` from built-in Kimi candidate list.

## Sync Note (2026-03-08, Model Access Validation Fix)
- Added runtime model-permission guard for selected provider/model.
- After API key selection, program queries `/models` and validates selected model availability.
- If unavailable for current key, user is prompted to reselect from accessible models.

## Sync Note (2026-03-08, Dynamic Model List by Key)
- Model selection now prioritizes dynamic list from provider `/models` using current API key.
- Static provider model list remains fallback when `/models` query fails.

## Sync Note (2026-03-08, Web Image Fetch Test Added)
- Added executable unit test for online image fetch flow:
  - `ppt_agent/test_web_image_fetch.py`
- Includes mocked stable test and optional live network test.

## Sync Note (2026-03-08, Kimi Alias and Timeout-Hint Fix)
- Added Kimi alias mapping (`kimi-k2.5` -> `kimi-k2-0905-preview`).
- Added clearer timeout hint for `/models` preflight to distinguish network latency from base_url config issues.

## Sync Note (2026-03-08, Kimi Dynamic Selection Alias-Precedence Fix)
- Fixed model-selection mismatch in `ensure_model_access(...)`:
  - if user-selected model is already in `/models`, keep it as selected.
  - only apply alias mapping as fallback when selected model is not available.
- Prevents silent remap cases like selecting `kimi-k2.5` but running with `kimi-k2-0905-preview`.

## Sync Note (2026-03-08, LLM Max-Retry Default = 2)
- Updated default LLM retry budget to 2 attempts.
- Applies to:
  - global default `LLM_MAX_RETRIES`
  - CLI default `--llm-max-retries`

## Sync Note (2026-03-08, LLM Image Score-Select Loop)
- Upgraded auto image generation to LLM-driven visual-spec generation per slide context.
- New image quality loop policy:
  - evaluate score after each generated image
  - regenerate when score < 80
  - max attempts per image = 3
  - keep highest-score candidate as final selected image
- `--image-max-regen` is now constrained to `1..3` (default `3`).

## Sync Note (2026-03-08, Timeout Fallback + Moonshot Responses Bypass)
- `call_llm_json(...)` now bypasses `/responses` when base URL is Moonshot.
- Added timeout-specific final fallback:
  - after retries are exhausted by timeout-like errors, perform one extra chat call with extended timeout.

## Sync Note (2026-03-08, Request-Length Control for Timeout Reduction)
- Added prompt-size compaction strategy (`compact_text_for_llm(...)`) for long payloads.
- Applied to paper context, feedback text, review summary, and image-pipeline paper context before LLM calls.
- Long inputs now preserve head+tail with explicit truncation marker to keep key evidence while reducing request size.

## Sync Note (2026-03-09, LLM Vector Drawing from PPT Content)
- Upgraded LLM image pipeline to emit vector artifacts driven by slide content:
  - vector spec (`.vector.json`)
  - SVG (`.svg`)
- Updated PPT renderer to prioritize vector-spec drawing on slide when available.
- Kept PNG compatibility path for evaluation and fallback display.

## Sync Note (2026-03-09, Kimi `thinking` User Switch)
- Added runtime/CLI control for `kimi-k2.5` thinking parameter:
  - `--kimi-thinking auto|on|off`
  - `auto` prompts user interactively.
- Thinking choice is propagated across plan generation, review, and image-related LLM calls.

## Sync Note (2026-03-09, Moonshot API Key Name Sync)
- Updated auth ranking to prioritize Moonshot env key names:
  - `MOONSHOT_API_KEY`
  - `MOONSHOTAPIKEY`
- `KIMIAPIKEY` / `KIMI_API_KEY` remain supported as fallback aliases.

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
## Sync Note (2026-03-10, Weak-Match Image Rule Alignment)
- Runtime image assignment now preserves explicit `use_image=false` slides.
- Non-C slides downgrade to text-only when the best available image match is too weak.
- This keeps slide/image alignment consistent with the documented policy of avoiding semantic mismatch.

## Sync Note (2026-03-10, Image Metadata Retrieval Upgrade)
- Runtime now enriches each image with caption, optional OCR text, figure type, source paper, source section, figure id, and keywords.
- Image assignment now uses lightweight local embeddings plus figure-type-aware constraints instead of filename token overlap only.

## Sync Note (2026-03-11, Non-Interactive Runtime Selection Hardening)
- Non-interactive runs now use `--api-key` directly when provided.
- Provider-matching env keys are kept ahead of unrelated keys during auth selection.
- If a CLI-selected model is unavailable for the current key, non-interactive runs auto-fallback to the first provider-available model.

## Sync Note (2026-03-11, Repair Classification + Repair Report)
- Runtime now separates legality repairs from content repairs during plan normalization.
- Slides touched by content repairs are marked with `auto_repaired=true`.
- Per-attempt evaluation JSON now emits a `repair_report` for native slides, rule-repaired slides, truncated fields, and high-risk auto-repair slides.

## Sync Note (2026-03-11, Repair Module Split)
- Repair/normalization logic is now maintained in `ppt_repair.py` instead of `ppt_agent.py`.
- Main flow calls `ppt_repair.normalize_plan(...)` and preserves the same `repair_report` contract.

## Sync Note (2026-03-12, Targeted High-Risk Slide Repair)
- Runtime can now selectively regenerate only `high_risk_auto_repair_slides` before image assignment.
- Targeted repairs are merged via `ppt_repair.merge_targeted_slide_repairs(...)` and tracked as `targeted_repaired_slides`.

## Sync Note (2026-03-12, Skip-Review Regression Path)
- Added `--skip-review` to allow generation/repair/render smoke runs without review latency.
- `--skip-review` outputs are now marked as unreviewed (`review_skipped=true`, `passed=false`) so downstream automation does not confuse smoke runs with review-passed runs.

## Sync Note (2026-03-12, Review Early-Stop Guards)
- Added two review-loop early-stop conditions:
  - stop after 3 consecutive rounds without score improvement;
  - stop when all previous issues remain and the issue count still increases.
- Per-attempt eval JSON now includes `early_stop_reason`.

## Sync Note (2026-03-12, RunContext + Manifest Layout)
- Runtime artifacts are now organized per run under `artifact_root/runs/<run_id>/`.
- Added `manifest.json` and per-attempt plan snapshots for reproducibility.
- `run_id` generation now includes sub-second detail and extra entropy so rapid consecutive runs do not collide.
- Explicit `--run-id` reuse is now rejected if the target run directory already exists.

## Sync Note (2026-03-12, Review Failure Persistence)
- Review-stage exceptions are now persisted instead of silently aborting the run.
- Failed review attempts still emit `eval_attemptN.json`, preserve the current attempt PPT, and mark manifest status as `review_failed`.

## Sync Note (2026-03-13, Agent1 Artifact Tree Alignment)
- Default artifact root is now `ppt_agent/artifacts`.
- Each run directory now includes `logs/run.log` and `images/local_index.json` in addition to ppt/eval/plan/image subfolders.

## Sync Note (2026-03-18, Non-Interactive Runtime Safety)
- Non-interactive runs no longer block on provider/model/thinking prompts.
- Missing provider now defaults to `kimi`; missing model now defaults to the first available/default model.
- For `provider=kimi` with `--kimi-thinking=auto`, non-interactive execution now resolves thinking mode to OFF.
- Startup reuses the first `/models` fetch result instead of issuing a duplicate availability request.

## Sync Note (2026-03-18, Image Scoring + Test Harness Cleanup)
- Image scoring now reuses per-slide query preprocessing to avoid repeated embedding/token work across candidate images.
- Wikimedia downloads now stage temporary files under the destination image directory rather than system temp.
- Default `pytest` runs now ignore archived `release/` trees and disable `cacheprovider` in this environment.
- Test temporary artifacts now also stay under `ppt_agent/artifacts/test_tmp` so both debug/test output and normal runtime artifacts follow the same artifacts-only rule.

## Sync Note (2026-03-18, PPT Quality Upgrade)
- Generation prompt now pushes for claim-oriented slide titles, takeaway-style core messages, and more varied slide framing across neighbors.
- Experiment slides are now prompted to mention metrics/baselines/trends more explicitly in captions and rationales.
- Rendering now uses divider images on module pages and adds clearer visual hierarchy with roadmap chips, stage chips, and card-based text/image regions.

## Sync Note (2026-03-18, Lightweight Post-Generation Polish Pass)
- Added a local heuristic polish stage after normalization/targeted repair and before image assignment.
- It upgrades generic titles, compresses `core_message`, removes near-duplicate bullets, and reduces adjacent-slide title repetition without adding another LLM call.

## Sync Note (2026-03-18, Paper-PDF Image Source)
- `--images-dir` is now optional.
- Runtime now first extracts image candidates directly from the input paper PDFs.
- Existing `.pptx` extraction via `--reference-ppts` is retained only as an optional extra source.
- Same-directory `.pptx` files are no longer auto-discovered; `--reference-ppts` must be passed explicitly.
- PDF-extracted assets are merged into the normal image-retrieval pool before assignment.
- Extraction now filters obvious low-value assets (small icons/logos/decorations) before they reach the retrieval pool.
- Image ranking now also uses source/quality priors so final slide images skew toward stronger figure candidates.

## Sync Note (2026-03-19, `ppt_agent.py` Render-Only)
- `ppt_pipeline.py` is now the full generation pipeline entry.
- `ppt_agent.py` is now render-only and should be used when a plan JSON already exists and only PPT rendering/layout is needed.

## Sync Note (2026-03-19, Usage Command Alignment)
- Default command examples should now point to `ppt_pipeline.py`.
- Paper-only runs with automatic PDF image extraction should be documented as the default usage path.
- `--image-dir` should be presented as optional augmentation, not as a required prerequisite.

## Sync Note (2026-03-19, Current-Paper Gating for Local Images)
- When current-paper PDF images are available, local library images must align with the active paper aliases before they remain eligible.
- This prevents unrelated images from another paper from entering the assignment pool merely because they are semantically similar.

## Sync Note (2026-03-19, Experiment-Figure Ranking Tightening)
- Experiment/table slide ranking now penalizes unlabeled local assets and candidates without `figure_id`.
- If slide text explicitly references `Figure/Table`, figure-id-less candidates are penalized further.

## Sync Note (2026-03-23, Dense-Slide Layout Tightening)
- Content slides now clamp long titles earlier and render them inside a taller title box.
- Experiment slides now use fewer bullets and tighter support-text budgets to reduce artifact-level overflow.
- Image-slide metadata chips are kept above the figure canvas.
- Figure caption / rationale / mapping boxes now use tighter vertical and character budgets to avoid text-image collisions in the exported PPT.

## Sync Note (2026-03-23, Vector-PDF Page Render Fallback)
- Paper image extraction now has a Windows-only fallback for vector-heavy PDFs.
- If `pypdf` sees no extractable bitmap on a figure/table-like page, the pipeline renders the whole PDF page to PNG and reuses it as a `paper_pdf_extract` candidate.
- This recovers experiment charts/tables from papers whose figures are drawn as page content instead of embedded image objects.

## Sync Note (2026-03-23, Canonical SIGMOD Stage Normalization)
- Historical bridge note only: transitional builds normalized internal `sigmod_stage` values before review/image assignment.
- Current runtime has removed explicit stage labels from the active schema and rendered output; this note is retained only to explain older release snapshots.

## Sync Note (2026-03-23, Localized Cover Title)
- In zh output mode, the cover slide now prefers the plan's Chinese `deck_subtitle` when the CLI title is English-only.
- This keeps render-review language consistency without changing run metadata or artifact naming.

## Sync Note (2026-03-24, Explicit Image-Mapping Repair)
- Placeholder `image_part_mapping` values are now rewritten into explicit region-to-claim mappings before review.
- Plan summaries now include assigned image asset basenames and explicit duplicate-image reporting.

## Sync Note (2026-03-24, Cropped Vector-PDF Fallback)
- The Windows PDF-render fallback no longer feeds a full rendered page directly into image assignment.
- After rendering a figure/table-like PDF page, the pipeline crops the main figure region first and only keeps the cropped asset.

## Sync Note (2026-03-24, Image-Slide Text Enrichment)
- `use_image=true` slides are now expected to contain figure-grounded bullets, not just generic slide claims.
- Repair strengthens weak image slides by deriving extra visible-text bullets from `image_caption`, `image_rationale`, and `image_part_mapping`.
- Rendered image slides now keep a larger explanation budget: up to 4 bullets on the left plus longer caption / rationale / mapping text on the right.
- Planning is now biased toward a figure-reading bullet mix: comparison, trend, and local visual-evidence bullets before a generic takeaway.

## Sync Note (2026-03-24, Remove Explicit Stage Labels)
- `sigmod_stage` is no longer part of the active slide schema or review summary.
- Stage chips / roadmap strips are no longer rendered on title, divider, or content slides.
- Narrative flow is now carried implicitly by module order, slide order, and slide content itself.

## Sync Note (2026-03-24, Text-Only Visual Variety)
- Text-only slides now keep a right-side explanatory visual by default instead of falling back to plain full-width text.
- The explanatory visual rotates across multiple deterministic layouts, so image-shortage decks feel less repetitive.

## Sync Note (2026-03-24, Multi-Crop PDF Figure Fallback)
- Vector-PDF fallback pages can now yield a few deterministic sub-region crops in addition to the main cropped figure region.
- This increases the number of real paper-derived image candidates without falling back to fake figures or arbitrary local assets.

## Sync Note (2026-04-08, Render-Only Delegation and Regression Coverage)
- `ppt_agent.py` is now a thin render-only wrapper that delegates PPT drawing to `ppt_pipeline.render_ppt(...)`.
- This removes duplicated renderer logic and keeps render-only output aligned with the main pipeline renderer.
- Regression coverage now explicitly includes normal UTF-8 Chinese fixtures, module C shortage preservation with canvas fallback, and render-only entry delegation.

## Sync Note (2026-04-08, Render-Only Output and Weak-Match Policy Trace)
- `ppt_agent.py` now reuses the full-pipeline output-name normalization, so render-only `--output deck` resolves to `deck.pptx` instead of a suffix-less file.
- The render-only entry now performs nested module/slide shape validation before rendering.
- Hard-rule placeholder leakage is counted once per slide even when both title and body contain placeholder text.
- Placeholder detection now recognizes normal UTF-8 Chinese placeholder text such as `自动补齐页`.
- `assign_images(...)` now records `image_policy_reason=weak_match` whenever a non-module-C slide is downgraded from image mode due to weak retrieval match.

## Sync Note (2026-04-08, Divider Threshold CLI Coverage)
- Regression coverage now checks invalid `--divider-reuse-quality-gap-threshold` rejection at the CLI layer.
- The configured divider reuse threshold is also asserted in `manifest.json` so runtime persistence cannot silently drift.
- Runtime numeric CLI validation now happens before provider/model selection and before any run directories or logs are created.
- `--total-slides` now uses the same early no-side-effect validation path.

## Sync Note (2026-04-08, UTF-8 Repair Helpers and Explicit Run-Id Guard)
- Active zh-CN repair helpers in `ppt_repair.py` now use normal UTF-8 visual-evidence templates instead of mojibake strings.
- Regression coverage now checks both UTF-8 zh repair-helper output and rejection of explicit duplicate `--run-id` reuse.
- `repair_report` now correctly separates `image_part_mapping_auto_filled` from `image_part_mapping_rewritten`.

## Sync Note (2026-04-08, Supply Gap vs Weak Match Separation)
- `assign_images(...)` no longer treats an empty initial image pool as a `weak_match` signal for non-module-C slides.
- Supply-gap slides remain image-eligible until canvas / LLM fallback has had a chance to provide evidence assets.
- Plan-review summaries now expose both `downgraded_for_shortage` and `downgraded_for_weak_match` at deck level.

## Sync Note (2026-04-08, Divider Image Visibility in Review)
- `image_policy_report` now also includes divider-image assignments by module.
- Plan-review summaries can therefore inspect whether each module divider received an image asset instead of inferring divider coverage indirectly.

## Sync Note (2026-04-08, Divider/Content Reuse Visibility)
- `image_policy_report` now also exposes `divider_content_duplicate_assets`.
- This keeps divider/content image reuse machine-readable for review instead of relying on textual guesswork.

## Sync Note (2026-04-08, Divider Image De-Dup Preference)
- Divider-image selection now runs after content-slide assignment and prefers the remaining unused image pool.
- Divider/content reuse is now a fallback only when no unused image candidate remains.

## Sync Note (2026-04-08, Divider Quality Compromise Visibility)
- Divider-image assignment now reports whether de-dup forced a materially weaker unused asset than the best overall divider candidate.
- This keeps the current no-collision preference observable without silently hiding divider-quality tradeoffs.

## Sync Note (2026-04-08, Quality-Gap Divider Reuse Fallback)
- Divider-image selection still prefers unused assets first.
- However, when the best unused divider candidate is materially worse than the best overall divider candidate, the divider may now reuse a content image with `reuse_reason=quality_gap`.
- When no unused divider candidate remains at all, the reuse reason is reported as `pool_exhausted`.
- The quality-gap threshold is configurable through `--divider-reuse-quality-gap-threshold`.
- Divider quality-compromise reporting now reflects the actual gap to the best overall divider asset, even when the configured reuse threshold is set higher.
- Canvas/LLM fallback images are attempt-local and must not be carried into later retry rounds.

## Sync Note (2026-04-08, Targeted Repair State Cleanup and Telemetry)
- If targeted repair changes a slide to `use_image=false`, inherited `image_path`, `vector_spec_path`, `image_retrieval_meta`, and `image_part_mapping` must be cleared instead of copied from the previous slide state.
- Plan-review summaries now count assigned image assets only when the final slide state still has `use_image=true`, so stale slide data cannot create false duplicate-image evidence.
- Targeted repair telemetry must preserve detailed `content_repairs` reason codes, then add `targeted_llm_repair_applied` as an extra marker instead of collapsing the action list to that single label.
- When targeted repair still leaves multiple merged repair actions or inherited legality repairs, keep `repair_summary["high_risk"]` and `repair_report["high_risk_auto_repair_slides"]` aligned with that repair-heavy state instead of force-clearing the risk flag.
- When a targeted-repair slide remains high-risk because of inherited legality repairs, include those legality reasons in the deck-level `high_risk_auto_repair_slides[*]["reasons"]` payload instead of emitting content-only reasons.
- Re-evaluate inherited legality reasons against the targeted edit itself; if the targeted repair explicitly fixes a prior legality problem such as a missing title, clear that legality reason instead of carrying stale risk telemetry forward.
- Apply the same legality cleanup to resolved list-shape fixes such as `image_query_not_list_replaced` and `image_part_mapping_not_list_replaced`.
- Do not keep a targeted-repair slide high-risk solely because the previous slide state had `repair_summary["high_risk"]=true`; recompute high-risk from the still-active merged legality/content reasons.
- Also filter inherited content-repair reasons that become obsolete after the targeted edit, especially `missing_image_caption_filled`, `missing_image_rationale_filled`, and mapping autofill/rewrite reasons.
- Judge that inherited content cleanup from the final merged slide state, not only from explicit field presence in the latest `slide_raw`, so later unrelated targeted edits can still clear stale inherited content telemetry.
- Apply the same final-state cleanup to inherited image-shape legality reasons when a targeted repair ends with `use_image=false`.

## Sync Note (2026-04-09, Curator Full-Flow Review Alignment)
- Treat a deck as image-budget constrained when the number of real evidence images is materially smaller than the number of content slides, even if no additional slides were explicitly downgraded in the latest assignment pass.
- Surface that state in `image_policy_report` via `total_content_slides`, `text_only_content_slides_after_policy`, and `real_image_budget_constrained`.
- During image assignment, reconcile stale `Figure N` / `Table N` references inside `image_caption` with the final assigned asset `figure_id`.
- Keep cover-slide decorative shapes fully within the slide canvas; off-canvas background shapes are now considered hard-rule rendering defects.

## Sync Note (2026-04-10, Hard-Rule Blocking Semantics and Metadata Backfill)
- Treat hard-rule `passed=false` as reserved for structural/export defects, not for every scored warning.
- Blocking hard-rule defects remain: slide-count mismatch, placeholder leakage, overflow/out-of-bounds rendering, caption-vs-retrieval `figure_id` drift, and experiment slides that omit their resolved evidence id.
- Softer warnings such as title repetition or a non-catastrophic overlap finding can still lower score, but should not fail the whole run by themselves when the rendered deck is otherwise valid.
- Count text/image overlap penalties at most once per slide so score and visible issue count stay aligned.
- When sidecar metadata is only partially filled, `build_image_asset(...)` must still backfill missing `source_paper`, `source_section`, and `caption` fields independently from paper context.
- Reject sentence-like body fragments as `source_section` candidates even if they contain alphabetic words; section fallback should prefer real headings, not arbitrary body text.
- Keep rendered PDF fallback metadata-confidence ceilings below embedded-image ceilings so page-level fallback captions do not dominate retrieval ranking.
- If rendered sub-regions exist, drop rendered main crops that still look like page fragments instead of keeping those page-like crops in the candidate pool.
- During assignment, treat high-fragment rendered main crops as unsafe inventory and generate fallback figures before later image-required slides are forced to consume those page-fragment candidates.

- Render-only output paths must now stay under `ppt_agent/artifacts`; relative `--output` values resolve into `ppt_agent/artifacts/render_only/`.
- Full-pipeline `--artifact-root` must also stay under `ppt_agent/artifacts`.
- Artifact-root validation must happen in the no-side-effect preflight path before provider selection, API key lookup, model discovery, or remote capability checks.
- Render-only path safety must use real path ancestry (`Path.relative_to(...)` semantics), not string `startswith(...)` checks, for both output and cache directories.
- Relative render-only `--image-cache-dir` values should normalize under `ppt_agent/artifacts/...` so they follow the same artifacts-only rule as relative `--output`.
- Relative full-pipeline `--artifact-root` values should be interpreted relative to `ppt_agent/artifacts`, not relative to the shell working directory.
- Render-only should finish validating both output and cache paths before creating any output directories, so invalid cache paths remain no-side-effect failures.
- When hardening artifact-path rules, preserve repo-relative paths that already target `ppt_agent/artifacts` instead of blindly re-nesting them under the artifact root.
- Keep artifact-path regressions inside `ppt_agent/artifacts/test_tmp/...`; tests must not delete or create shared non-test artifact directories.
- When a deck has enough raw images but many slides are still weak-match, treat that as a semantic-coverage gap first and attempt canvas / generated fallback imagery before downgrading those slides to text-only.
- For zh decks, run a final lightweight terminology cleanup with real UTF-8 Chinese replacements rather than placeholder `?` text, and aggressively compress Module B data-structure prose so architecture slides remain reviewable on a single page.
- Keep `canvas_draw.py` zh keyword matching and fallback labels in normal UTF-8 Chinese so generated canvas figures do not reintroduce mojibake into the deck.

## Sync Note (2026-04-14, Optional LangGraph Orchestration)
- Added `ppt_graph.py` as an optional LangGraph-based orchestration entry.
- The first LangGraph version keeps coarse nodes (`bootstrap`, `prepare_inputs`, `run_attempt`) and intentionally reuses the existing pipeline business functions instead of rewriting rendering/review/image logic.
- Artifact layout, skip-review semantics, and the three-layer pass rule remain aligned with the classic `ppt_pipeline.py` loop.

## Sync Note (2026-04-14, `ppt_pipeline.py` Main Delegation)
- `ppt_pipeline.py` remains the stable user-facing CLI entry for the full pipeline.
- Its `main()` now delegates orchestration to `ppt_graph.run_langgraph(...)` so the old entry and the LangGraph entry do not drift into two separate control flows.
- Existing patch/test expectations against `ppt_pipeline.*` are kept compatible by synchronizing function bindings before delegation.

## Sync Note (2026-04-14, Finer LangGraph Nodes)
- Split the initial coarse LangGraph attempt loop into explicit graph nodes:
  - `validate_inputs`
  - `resolve_model_auth`
  - `initialize_run`
  - `begin_attempt`
  - `build_plan`
  - `normalize_repair`
  - `assign_images`
  - `render_attempt`
  - `plan_review`
  - `render_review`
  - `hard_rule_review`
  - `finalize_attempt`
- Preserved existing `review_failed` artifact persistence semantics by routing review-node exceptions into a dedicated graph finalizer instead of dropping the eval/PPT outputs.

## Sync Note (2026-04-14, LangGraph Node Tests and Auth-State Split)
- Added focused node-level regression coverage for the LangGraph runtime:
  - skip-review route selection,
  - plan-review node exception capture,
  - `review_failed` finalizer artifact persistence,
  - review aggregation / next-step route decisions,
  - `ppt_pipeline.main()` delegation stability.
- Split provider/model/api-key resolution out of the old bootstrap blob into explicit graph state nodes:
  - `validate_inputs`
  - `resolve_model_auth`
  - `initialize_run`
- This makes the graph state progression clearer without changing artifact or review semantics.

## Sync Note (2026-04-14, Review Subgraph Cleanup)
- Split the old review/finalization tail into explicit review-subgraph nodes:
  - `aggregate_reviews`
  - `persist_eval`
  - `complete_run`
- The graph now distinguishes:
  - review result aggregation,
  - per-attempt eval JSON persistence,
  - continue-vs-finish routing,
  - final artifact copy / manifest finalization.
- This keeps the review path easier to reason about while preserving the existing pass, early-stop, and `review_failed` semantics.

## Sync Note (2026-04-15, Image-Prep Node Split And Checkpoint Resume)
- Split the old image/input preparation stage into explicit graph nodes:
  - `load_papers`
  - `collect_base_images`
  - `collect_web_images`
  - `finalize_image_pool`
- Added artifact-backed graph checkpoints under `artifacts/runs/<run_id>/checkpoints/`.
- Added `--resume-run-id <run_id>` so `ppt_graph.py` can reload `latest.json` and continue from the saved `next_node`.
- Added `--checkpoint-mode off` to disable checkpoint persistence when needed.

## Sync Note (2026-04-15, Checkpoint Serializer Script-Entry Fix)
- Fixed checkpoint serialization for the `python .\ppt_pipeline.py` script-entry path.
- Runtime dataclass objects such as `RunContext` are now serialized by dataclass structure/type-name rather than only module-local `isinstance(...)` identity checks.
- This prevents `initialize_run` from failing with `TypeError: Object of type RunContext is not JSON serializable`.

## Sync Note (2026-04-15, Checkpoint Safety And Resume CLI Fixes)
- Checkpoint persistence now redacts `api_key` instead of writing secrets into artifact JSON files.
- `PaperDoc.text` is no longer fully persisted into checkpoints; resume rehydrates paper text from source files when available.
- `--resume-run-id` no longer requires re-supplying `--paper` just to satisfy CLI parsing.
- Relative `--artifact-root` values such as `.\artifacts` now resolve correctly to the project artifact root instead of nesting into `artifacts\artifacts\...`.

## Sync Note (2026-04-15, PDF Image Candidate Reliability Refresh)
- Rendered PDF main crops and detected local regions now co-exist in the candidate pool by default instead of letting regions hard-replace the main crop.
- Extracted-image filtering now uses a hard-filter + soft-score path, reducing false negatives on black/white diagrams, tables, pipelines, and algorithm-like figures.
- Candidate dedup now combines exact SHA1 with perceptual-hash similarity and prefers stronger embedded / higher-confidence / more-complete variants.
- Local `images_dir` assets are no longer hard-dropped by default when PDF paper extracts exist; weakly aligned assets are demoted unless their metadata still matches the active paper.
- Candidate debug telemetry now writes a JSONL report under the run image-artifact directory by default.

## Sync Note (2026-04-15, ImageAsset Metadata Confidence Tightening)
- `find_best_paper_context(...)` now rejects noisy numeric section titles and returns an explicit confidence score for fallback metadata.
- Weak figure-mention snippets no longer automatically overwrite stronger sidecar/file-derived captions or sections.
- `build_image_asset(...)` now only adopts fallback caption/section when the fallback confidence clears a stricter threshold.

## Sync Note (2026-04-15, Local JSON Repair Fallback For LLM Output)
- `call_llm_json(...)` now performs a local malformed-JSON repair pass before declaring failure on tail-truncated model output.
- The repair step strips Markdown wrappers, extracts the JSON object body, closes unterminated string/bracket suffixes, and can trim a small corrupted tail before retrying `json.loads(...)`.
- Clearly non-JSON output still fails normally; the repair pass only acts as a bounded fallback for near-valid JSON.

## Sync Note (2026-04-20, Artifact Temp And LangGraph Fallback)
- Bing web-image downloads now create temporary download files inside the Bing artifact directory instead of the system temp directory.
- `ppt_graph.py` now falls back to a minimal local state-graph runner when the optional `langgraph` package is not installed, so tests can collect and graph orchestration can still run in dependency-light environments.
- `--image-max-regen` documentation is synchronized to the runtime contract: default `3`, valid range `1..3`.

## Sync Note (2026-04-20, Checkpoint Secret And Image Validation Hardening)
- Checkpoint persistence now redacts both top-level `api_key` and nested `args.api_key` before writing artifact JSON.
- Local image-folder candidates and downloaded web images must pass a loadable-image check before indexing or assignment.
- `ImageAsset.debug_info` typing is synchronized by importing `Any` in `ppt_pipeline.py`.

## Sync Note (2026-04-20, Required Test Dependency)
- `requirements.txt` now includes `pytest>=8.0.0` because the project ships `pytest.ini` and supports `python -m pytest`.
- `pytesseract>=0.3.13` is now included in `requirements.txt`.
- System Tesseract is installed at `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`, and `ppt_pipeline.py` auto-discovers it from env/user-level/Program Files/project-tools locations.

