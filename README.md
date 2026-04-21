# LLM PPT Agent (Gemini/DeepSeek/Kimi)

Generate a research PPT from paper + image assets, then run layered review (`LLM review + hard-rule inspection`) and iterative regeneration.

## Artifact Layout
- Runtime artifacts are grouped by run under `<artifact_root>/runs/<run_id>/`.
- Default artifact root is `<ppt_agent>/artifacts`.
- Legacy repository-root `artifacts/` has been consolidated into `ppt_agent/artifacts` and is no longer used for new runs.
- Legacy folders such as `ppt_agent/output`, `ppt_agent/.test_tmp`, and one-off rerun directories are not the canonical layout for new output; treat `ppt_agent/artifacts` as the only active root.
- `--output` is treated as the final PPT file name inside the run directory.
- New CLI controls:
  - `--artifact-root`
  - `--run-id`
- `--run-id` and `--resume-run-id` must be single safe directory names; path traversal and nested paths are rejected so run/checkpoint IO stays under `ppt_agent/artifacts/runs/`.
- Image candidate debug reports must stay under `ppt_agent/artifacts`; `PPT_IMAGE_DEBUG_REPORT` can no longer redirect debug output to arbitrary filesystem locations.
- Regression coverage checks both invalid absolute debug-report overrides and filename-only overrides that resolve into the current run's image artifact directory.

## Features
- LLM-generated slide text from paper evidence
- Narrative flow is enforced implicitly through module order and slide ordering, without exposing explicit stage labels
- Language-consistent generation/review/render (e.g., `--language zh-CN` keeps human-facing content in Chinese)
- Optional image per slide (`use_image`): image is not mandatory on every slide
- Stricter image-text alignment: when a slide uses image, text must explain that image
- Module C is experiment-focused:
  - each slide in module C corresponds to one paper experiment
  - each module C slide must include image evidence
  - each module C slide must include explicit experiment conclusion text
  - if repair auto-fills missing Module C slides, those slides still remain image-required
- Image coverage policy:
  - text-only pages are allowed when image-text matching is weak
  - an empty initial image pool is treated as a supply gap, not as a weak-match signal; those slides stay image-eligible until canvas/LLM fallback runs
  - agent prefers image-folder assets and paper figure/table references
  - local and downloaded image candidates are verified as loadable image files before entering the candidate pool
  - each image is used at most once across content slides
  - if local images are insufficient, optional web search can download supplemental images
  - if images are still insufficient, runtime first creates deterministic project-local canvas figures, then falls back to LLM auto-draw only for any remaining gap
  - generated-image loop is decoupled from `ppt_agent.py`:
    - `canvas_draw.py`: deterministic self-drawn canvas figures from slide content
    - `image_create.py`: create image
    - `image_evaluation.py`: evaluate image quality by LLM
    - `image_improve.py`: generate improvement suggestions by LLM
  - per image: create -> evaluate -> improve -> recreate, max attempts controlled by `--image-max-regen` (default `3`, must be in `1..3`)
  - compatibility fix:
    - image evaluation now tries Responses multimodal first;
    - if endpoint/model rejects image payload, auto-fallback to text evaluation with local image metadata.
- Adaptive image layout:
  - image box uses aspect-ratio-preserving contain-fit and center alignment
  - avoids image deformation
  - keeps layout reasonable across portrait/landscape figures
- Big-title pages (title/module-divider) do not place images
- Text-only explanation slides can render lightweight sketch diagrams to assist narration
- Anti-overlap layout strategy:
  - rigid left-text/right-image safe zones
  - text length budgeting and truncation for titles/core/bullets/captions
  - reduced bullet density to keep readable spacing
- Fixed 4-module structure with divider slides
- Per-slide innovation detail + new data-structure explanation
- Figure caption + rationale + point-to-figure-part mapping
- Per-image sidecar metadata cache: caption / OCR / figure type / source paper / section / figure id / keywords
- Quality loop: generate -> evaluate -> regenerate
- Auth precedence is deterministic:
  - `--api-key` now overrides environment-key selection in both interactive and non-interactive runs
- Hard-rule inspection now covers the full exported deck:
  - title slide
  - module divider slides
  - content slides
- Hard-rule pass/fail now treats text/image overlap as blocking. Small-font and repeated-title warnings remain nonblocking until they reach explicit thresholds.

## Install
```bash
pip install -r requirements.txt
```
- `requirements.txt` includes runtime dependencies, OCR binding (`pytesseract`), and the project test runner (`pytest`).
- System Tesseract OCR is configured from the user-level install at `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`.
- OCR command discovery order is: `TESSERACT_CMD` env var, user-level Tesseract install, `Program Files`, `Program Files (x86)`, then `<ppt_agent>/artifacts/tools/Tesseract-OCR/tesseract.exe`.

## Run (project sample data)
Run from the `ppt_agent` directory itself.
Quick script: `powershell -ExecutionPolicy Bypass -File .\quick.ps1`

## Entry Points
- `ppt_pipeline.py`: stable CLI entry for the full paper -> plan -> repair/review -> image assignment -> PPT flow; current `main()` delegates orchestration to `ppt_graph.py`.
- `ppt_graph.py`: LangGraph-based orchestration entry; preserves the same artifact/review semantics while expressing the attempt loop as a state graph with explicit nodes for:
  - input validation
  - provider/model/auth resolution
  - run initialization
  - paper loading
  - base image collection
  - optional web-image collection
  - image-pool finalization
  - planning / repair / image assignment / rendering
  - the three review layers
  - review aggregation / eval persistence / continue-vs-complete decision
  - artifact-backed checkpoint persistence between major nodes
- `ppt_agent.py`: render-only entry; consumes an existing normalized/assigned plan JSON, normalizes the output file name the same way as the full pipeline, validates basic nested plan shape, and delegates final drawing to `ppt_pipeline.render_ppt(...)`.

## Architecture Docs
- `ppt_agent/logic.md`: maintained runtime logic and function-level behavior.
- `ppt_agent/details.md`: ReAct-style framework view for reviewing `ppt_agent` as an agent system.

Pre-check:
- ensure `.\fodder\123.pdf` or another paper file exists
- set API key (recommended):
  - PowerShell: `$env:MOONSHOT_API_KEY = "your_key"`

Recommended command (paper-only, auto-extract images from PDF):

```powershell
python .\ppt_pipeline.py `
  --title "1234" `
  --paper ".\fodder\123.pdf" `
  --output "123_3.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

Optional LangGraph orchestration entry:

```powershell
python .\ppt_graph.py `
  --title "1234" `
  --paper ".\fodder\123.pdf" `
  --output "123_3.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

Resume a previous LangGraph run from the latest artifact checkpoint:

```powershell
python .\ppt_graph.py `
  --paper ".\fodder\123.pdf" `
  --resume-run-id "<run_id>" `
  --artifact-root ".\artifacts"
```

Checkpoint behavior:
- default `--checkpoint-mode artifact`: write JSON checkpoints under `artifacts/runs/<run_id>/checkpoints/`
- `--resume-run-id <run_id>`: reload `latest.json` and continue from the saved next node
- resume keeps the output name stored in the checkpoint; a fresh `--output` value is not applied mid-run because it would desynchronize attempt and final artifact paths.
- `--checkpoint-mode off`: disable checkpoint persistence for the graph runtime
- if the optional `langgraph` package is not installed in the current environment, `ppt_graph.py` falls back to a minimal local state-graph runner so imports, node tests, and the existing orchestration path still work.
- checkpoint serialization now also supports the `python .\ppt_pipeline.py` script-entry case where runtime dataclass objects come from `__main__`, so resume/checkpoint no longer fails at `initialize_run`.
- checkpoint JSON now redacts `api_key`, including `args.api_key`, instead of persisting the secret to disk.
- checkpoint persistence now slims `PaperDoc.text` out of the checkpoint payload and reconstructs paper text on resume when the source file still exists.
- `--resume-run-id` no longer depends on re-supplying `--paper` for CLI parsing.
- when passing a relative `--artifact-root`, a repo-local path such as `.\artifacts` now resolves to the real project artifact directory instead of nesting into `artifacts\artifacts\...`.
- `call_llm_json(...)` now includes a local malformed-JSON repair fallback for truncated model outputs before the retry loop gives up, reducing failures from tail-truncated JSON strings.

If you already have a curated local image folder, add it explicitly:

```powershell
python .\ppt_pipeline.py `
  --title "1234" `
  --paper ".\fodder\123.pdf" `
  --image-dir ".\fodder\image" `
  --output "123_3.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

If auto-extracted paper images are not enough, enable web image supplement:

```powershell
python .\ppt_pipeline.py `
  --title "Curator Paper Presentation" `
  --paper ".\fodder\curator.pdf" `
  --output "curator_demo_web.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --allow-web-images `
  --web-image-max 20 `
  --footer-text "Internal Use Only"
```

Output locations:
- manifest: `<artifact_root>/runs/<run_id>/manifest.json`
- run log: `<artifact_root>/runs/<run_id>/logs/run.log`
- final PPT: `<artifact_root>/runs/<run_id>/ppt/<output_stem>.final.pptx`
- attempt PPT: `<artifact_root>/runs/<run_id>/ppt/<output_stem>.attemptN.pptx`
- eval JSON: `<artifact_root>/runs/<run_id>/eval/eval_attemptN.json`
- raw/normalized plans: `<artifact_root>/runs/<run_id>/plan/`
- local image index: `<artifact_root>/runs/<run_id>/images/local_index.json`
- supplemental/generated/image-eval assets: `<artifact_root>/runs/<run_id>/images/{web,generated,image_eval}/`

Runtime model/key selection policy:
1. if `--api-key` is provided, use it directly
2. otherwise program lists non-empty environment variables whose names match `API_KEY`/`APIKEY`
3. user selects one key name by number at runtime
4. if skipped, user can input key manually

## Args
- `--title`
- `--papers` / `--paper`
- `--images-dir` / `--image-dir` (optional local image folder)
- `--reference-ppts` / `--reference-ppt` (optional extra PPTX image source; used only when explicitly passed)
- `--output` (final PPT file name inside the run directory)
- `--artifact-root` (root directory for per-run artifacts; default `<ppt_agent>/artifacts`)
- `--run-id` (optional run id; auto-generated if omitted)
- `--api-key` (highest-priority explicit auth input)
- `--model` (empty means runtime selection from provider official-doc list)
- `--base-url` (empty means provider default base URL)
- `--language`
  - controls both generation language and rendered label language
  - `zh-CN` uses Chinese labels/content; non-zh defaults to English labels/content
- `--total-slides` (>= 27)
- `--max-regen` (>= 1)
- `--llm-max-retries` (>= 1, default: 6)
- `--llm-timeout-sec` (>= 30, default: 180)
- `--image-max-regen` (`1..3`, default: `3`)
- `--divider-reuse-quality-gap-threshold` (0..1; allow divider/content reuse when avoiding reuse would cost too much divider quality)
- `--allow-web-images` (optional; fetch supplemental images from web)
- `--web-image-max` (max supplemental web images; default: 20)
- `--footer-text`
- `--font-cn`
- `--font-en`

## Render-Only Usage
If you already have a normalized/assigned plan JSON and only want to render PPT:

```powershell
python .\ppt_agent.py `
  --plan-json ".\artifacts\runs\<run_id>\plan\normalized_plan_attempt1.json" `
  --output "render_only.pptx" `
  --title "Render Only Demo" `
  --language "zh-CN"
```

Notes:
- Relative `--output` values in render-only mode resolve under `ppt_agent/artifacts/render_only/`.
- If you need a custom absolute output path, it must already stay under `ppt_agent/artifacts`.

## Generation-Evaluation Loop
Per attempt:
1. Generate plan with LLM
   - transient LLM failures (e.g. 502/503/504, timeout, 429, connection issue) are auto-retried with exponential backoff
2. Normalize and image-match (auto-repair sparse bullets and under-filled module slide counts)
   - if image match is weak, slide automatically falls back to text-only mode to avoid wrong figure-text pairing
3. Render attempt PPT
4. Evaluate with three coordinated layers:
   - LLM review for logic, evidence quality, and rendered readability
   - hard-rule inspection on the real PPT artifact
     - page/block overflow
     - too-small rendered fonts
     - title repetition rate
     - overlapping text/image blocks
     - caption vs figure-id mismatch
     - experiment-slide figure/table reference mismatch
     - placeholder / auto-filled slides that still leak into the final artifact
5. If failed, feed suggestions into next attempt

Language consistency is part of review criteria, so off-language outputs are less likely to pass.
Visual aesthetics and layout risks are also part of review criteria, including overlap risk, spacing balance, and text density.
Deck-level flow fitness is also reviewed through module continuity and slide progression.
Explicit `sigmod_stage` labels are no longer part of the rendered PPT or required slide schema.
Experiment-module quality is reviewed as a hard criterion.
Image-coverage cap (normally <=3 no-image non-divider slides) is also reviewed, but it becomes a soft target when the plan explicitly reports a constrained real-image budget and shortage-driven downgrades.
Weak-match downgrades are also surfaced in the plan summary so review can distinguish conservative no-image fallback from arbitrary missing evidence.
Divider-image assignment is also surfaced in the plan summary so review can see whether each module divider actually received an image asset.
If a module divider and a content slide reuse the same image asset, that overlap is now surfaced explicitly in the plan summary too.
Divider-image selection now prefers assets not already used by content slides, but it may reuse a content image when the quality gap to the best unused divider candidate is too large.
Divider de-dup quality compromises and divider reuse reasons (`quality_gap` / `pool_exhausted`) are both surfaced in the plan summary.
Divider quality-compromise reporting now reflects the actual score gap to the best overall divider asset instead of depending on the current reuse threshold.
The divider reuse threshold is configurable via `--divider-reuse-quality-gap-threshold`.
Fallback canvas/LLM images are now scoped to the current attempt and do not leak into later retry rounds.
Image-uniqueness policy (one image at most once) is also reviewed.
Hard-rule inspection now checks the exported PPT directly instead of relying only on review summaries.

Stop when:
- evaluation passed, or
- attempt reaches user-defined `--max-regen`
- review score has not improved for 3 consecutive rounds, or
- the new round keeps all previous issues unresolved and introduces additional issues

Per-attempt eval JSON now also includes:
- `early_stop_reason`
  - `score_not_improved_for_3_rounds`
  - `issues_not_resolved_and_increased`

If LLM upstream is unstable (timeout/5xx), you can raise:
- `--llm-max-retries`
- `--llm-timeout-sec`

## Artifacts
- Manifest:  
  `<artifact_root>/runs/<run_id>/manifest.json`
- Run log:  
  `<artifact_root>/runs/<run_id>/logs/run.log`
- Final PPT:  
  `<artifact_root>/runs/<run_id>/ppt/<output_stem>.final.pptx`
- Attempt PPTs:  
  `<artifact_root>/runs/<run_id>/ppt/<output_stem>.attemptN.pptx`
- Evaluation JSON:  
  `<artifact_root>/runs/<run_id>/eval/eval_attemptN.json`
- Plan snapshots:  
  `<artifact_root>/runs/<run_id>/plan/raw_plan_attemptN.json` and `normalized_plan_attemptN.json`
- Local image index:  
  `<artifact_root>/runs/<run_id>/images/local_index.json`

## Related Docs
- `ppt_agent/logic.md`
- `ppt_agent/log.md`
- `ppt_agent/history.md`
- `ppt_agent/skill.md`
- `ppt_agent/skill_zh.md`



## Project Layout Note (2026-03-07)
- Project runtime assets are now under `ppt_agent/`:
  - sample data: `ppt_agent/fodder`
  - generated artifacts: `artifacts`
  - session docs: `ppt_agent/AGENTS.md`, `ppt_agent/bug.md`, `ppt_agent/bug_fix.md`, `ppt_agent/bug_log.md`

## Artifact Root Consolidation (2026-03-19)
- The historical repository-root path `artifacts/` has been merged into `ppt_agent/artifacts`.
- Full pipeline runs should now read and write artifacts only under `ppt_agent/artifacts/runs/<run_id>/`.
- Render-only examples should also point to `ppt_agent/artifacts/runs/<run_id>/...`.

## Runtime Provider/Model Selection Update (2026-03-07)
This section supersedes earlier Kimi-only default notes.

Current runtime order:
1. Choose provider: `gemini` / `deepseek` / `kimi`
2. Choose model from built-in official-doc model list of that provider
3. If `--api-key` is provided, use it directly
4. Otherwise choose API key from environment variables (`API_KEY`/`APIKEY`, provider-matching names shown first)
5. If skipped, allow manual input

Provider default base URLs:
- `kimi` -> `https://api.moonshot.cn/v1`
- `deepseek` -> `https://api.deepseek.com`
- `gemini` -> `https://generativelanguage.googleapis.com/v1beta/openai/`

Current built-in model candidates:
- `kimi`:
  - `kimi-latest`
  - `kimi-k2-0905-preview`
  - `kimi-k2-turbo-preview`
  - `kimi-k2-thinking-turbo`
  - `kimi-thinking-preview`
  - `moonshot-v1-8k`
  - `moonshot-v1-32k`
  - `moonshot-v1-128k`
- `deepseek`:
  - `deepseek-chat`
  - `deepseek-reasoner`
  - `deepseek-v3.2-thinking`
- `gemini`:
  - `gemini-2.5-pro`
  - `gemini-2.5-flash`
  - `gemini-2.0-flash`

CLI notes:
- `--provider` optional: empty means runtime selection
- `--model` optional: empty means runtime selection from provider list
- `--base-url` optional: empty means provider default


## Model Access Validation Update (2026-03-08)
- After API key selection, runtime now queries provider `/models` to validate model access.
- If selected model is not available for current key, user is prompted to reselect from available models.
- This avoids immediate 404 failures like `Not found the model ... or Permission denied`.

## Dynamic Model List Update (2026-03-08)
- Runtime now prefers model list fetched from provider `/models` using selected API key.
- Model selection prompt uses this dynamic list first; static built-in list is fallback only.

## Test Web Image Fetch
Run mocked unit test (no internet dependency):
```powershell
cd <ppt_agent>
python -m unittest test_web_image_fetch.py
```

Run live web fetch test (optional):
```powershell
cd <ppt_agent>
$env:RUN_LIVE_WEB_IMAGE_TEST = "1"
python -m unittest test_web_image_fetch.py
```

## Kimi Alias/Timeout Clarification (2026-03-08)
- Added Kimi alias mapping in runtime model selection:
  - `kimi-k2.5` -> `kimi-k2-0905-preview`
  - `kimi-k2.5-thinking` -> `kimi-k2-thinking-turbo`
  - `kimi2.5` -> `kimi-latest`
- If `/models` preflight times out, runtime now prints explicit hint:
  - likely network/upstream latency,
  - not necessarily `base_url` misconfiguration.

## Kimi Dynamic Selection Fix (2026-03-08)
- When model list comes from provider `/models`, the selected model is now preserved exactly.
- Alias mapping is only used as a fallback when the selected model is not in the available list.
- This fixes the mismatch where selecting `kimi-k2.5` could be silently changed to `kimi-k2-0905-preview`.

## LLM Retry Default Update (2026-03-08)
- Default `--llm-max-retries` is now `2`.
- You can still override it explicitly via CLI when needed.

## LLM Image Generation Upgrade (2026-03-08)
- Auto-generated fallback images are now created from LLM-generated visual specs (not static placeholder drawing).
- Generation quality loop policy:
  - score by LLM after each generated image
  - if score < 80, regenerate
  - max regeneration attempts per image: 3
  - final selection uses the highest-score candidate image
- `--image-max-regen` is now constrained to `1..3` (default `3`).

## Timeout Robustness Update (2026-03-08)
- For Moonshot base URL, runtime now skips unsupported `/responses` first-call path and directly uses chat completions.
- If retries are exhausted due to timeout-like errors, runtime performs one final fallback attempt with extended timeout before failing.

## Request-Length Control Update (2026-03-08)
- Added prompt-size control to reduce timeout risk from oversized request content.
- Runtime now compacts long text blocks before LLM calls:
  - paper materials
  - review feedback
  - PPT summary for evaluation
  - image-generation paper context
- Long content keeps head+tail with truncation marker, preserving key signals while shrinking payload.

## Vector Drawing Upgrade (2026-03-09)
- Auto-generated LLM figures now produce vector artifacts from slide content:
  - sidecar vector spec: `.vector.json`
  - sidecar SVG: `.svg`
- PPT rendering now prefers vector spec and draws vector shapes directly on slide when available.
- Raster `.png` is still retained for compatibility and evaluation fallback.

## Kimi Thinking Switch for `kimi-k2.5` (2026-03-09)
- Added `--kimi-thinking` with choices:
  - `auto` (default): ask user at runtime whether to enable thinking
  - `on`: force enable thinking parameter
  - `off`: force disable thinking parameter
- This switch is only effective when provider/model is `kimi` + `kimi-k2.5`.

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
## Update Notes

- Weak image matches no longer get force-assigned to most non-C slides.
- Slides explicitly marked `use_image=false` remain text-only at runtime.
- Image assignment now prefers semantic consistency over filling a target image quota.
- When images are insufficient, runtime first keeps the strongest real-evidence matches and downgrades the weakest image slides to text-only mode, then creates deterministic canvas figures under `images/canvas/`, and only then falls back to LLM auto-drawn figures.
- Canvas self-draw artifacts are project-local and traceable: each figure writes `.png`, `.vector.json`, `.svg`, and `.asset.json` sidecars so retrieval and PPT rendering can reuse the same metadata path.
- PDF rendered-page extraction now strips surrounding body-text bands more aggressively so figure candidates do not carry large正文 blocks into the image pool.
- Rendered PDF pages now go through local-region detection in addition to the main rendered crop, instead of relying on coarse `top/bottom` splitting.
- Detected local regions are now secondary candidates by default rather than hard replacements for the rendered main figure; only dominant single-region cases can effectively replace the main crop later through duplicate ranking.
- Rendered PDF candidates now use a hard-filter + soft-score path instead of a single hard text-fragment kill switch, reducing false negatives on tables, algorithms, and diagram-heavy figures.
- Text-heavy rendered table crops are now filtered more aggressively and also down-ranked during assignment unless the slide is explicitly discussing a table/index-cost view.
- Plan-review now receives the real-image budget and shortage-driven downgrade context, so evidence-preserving text-only fallbacks are not treated the same as arbitrary missing images.
- Image retrieval now uses local metadata embeddings plus figure-type constraints.
- Non-interactive runs now honor `--api-key` directly and auto-resolve provider-matching env keys/models.
- Each attempt JSON now includes a `repair_report` that distinguishes native slides, rule-repaired slides, truncated fields, and high-risk auto-repair slides.
- Repair/normalization logic is now split into `ppt_agent/ppt_repair.py` and validated by a post-split end-to-end run.
- High-risk auto-repair slides can now be selectively rewritten before image assignment instead of forcing a whole-deck regeneration.
- `--skip-review` is available for smoke/regression runs when review latency is too high.
- `--skip-review` now marks the run as unreviewed (`review_skipped=true`) instead of pretending the artifact passed review.
- Hard-rule placeholder detection now counts each placeholder slide once even if both the title and body text match placeholder patterns.
- Hard-rule placeholder detection now also recognizes normal UTF-8 Chinese placeholder text such as `自动补齐页`, not just English hints.
- CLI regression coverage now checks both invalid `--divider-reuse-quality-gap-threshold` rejection and manifest persistence of the configured threshold.
- Runtime artifacts are now organized per run under `--artifact-root/runs/<run_id>/`.
- `run_id` generation now includes sub-second timestamp detail and extra entropy so rapid consecutive runs do not collide into the same artifact directory.
- Explicit `--run-id` reuse is now rejected if the target run directory already exists, instead of silently mixing artifacts into an older run.
- Runtime numeric CLI validation now fails before provider/model selection, run-dir creation, or paper/image side effects.
- Active zh-CN repair helpers in `ppt_repair.py` now emit normal UTF-8 visual-evidence text instead of mojibake placeholders.
- `repair_report` now correctly distinguishes `image_part_mapping_auto_filled` from `image_part_mapping_rewritten` based on whether the original mapping was empty.
- Invalid `--total-slides` values are now rejected in the early no-side-effect CLI validation stage.
- Each run now emits `manifest.json` and per-attempt raw/normalized plan snapshots for traceability.
- Review-stage exceptions now still emit a failed `eval_attemptN.json`, copy the current attempt PPT as final artifact, and mark `manifest.json` with `status=review_failed`.
- Non-interactive runs no longer block on provider/model/thinking prompts; missing values now resolve to safe defaults.
- Startup now reuses the first `/models` fetch result instead of calling the provider model-list endpoint twice.
- Image assignment now reuses per-slide query preprocessing during scoring, reducing repeated embedding/token work.
- Wikimedia downloads now stage temporary files inside the destination image directory instead of system temp.
- Default `pytest` runs now skip archived `release/` trees and disable `cacheprovider` warnings for this environment.
- Test temporary artifacts now also stay under `ppt_agent/artifacts/test_tmp` so debug/test output follows the same artifact-root rule as normal runtime output.
- PPT visual quality was upgraded:
  - module divider pages can render the selected divider image;
  - content slides now use clearer text/image cards;
  - narrative flow is carried by content sequencing rather than visible stage chips.
- Prompt rules were tightened so titles/core messages are more claim-oriented and experiment slides mention metrics/trends more explicitly.
- Added a lightweight post-generation polish pass:
  - generic titles are rewritten from the slide takeaway;
  - verbose `core_message` text is compressed;
  - near-duplicate bullets are removed before rendering.
- Local image input is now optional:
  - runtime will first auto-extract images from the input paper PDFs;
  - you can still pass `--image-dir` to add your own image pool;
  - `--reference-ppts` remains optional for extra `.pptx` image extraction only.
- Auto-extracted PDF/PPTX images are filtered before retrieval to reduce logo/icon/noise candidates.
- Image assignment now also considers extracted-image quality, metadata confidence, local-paper alignment, and duplicate penalties, so the final PPT is less likely to use tiny/weak-looking PDF assets when better figure candidates exist.
- If PDF-extracted images for the current paper are available, local library images are no longer hard-dropped by default; weakly aligned local assets are demoted unless filename / OCR / sidecar metadata still matches the active paper context.
- For experiment/table slides, unlabeled local images and candidates without `figure_id` are now penalized so the deck more reliably uses current-paper figure-labeled assets.
- Dense content slides now clamp long titles earlier and give the title box more headroom before export.
- Experiment slides now render fewer/shorter bullets and tighter support-text fields to reduce real-artifact overflow risk.
- Image-slide metadata chips now stay above the figure canvas, and caption/rationale/mapping boxes use tighter budgets to avoid text-image collisions.
- Image slides now keep a larger visible text budget:
  - planning explicitly asks for at least two figure-grounded bullets when `use_image=true`;
  - planning now also prefers a fixed mix of comparison bullet + trend bullet + local visual-evidence bullet, especially on experiment slides;
  - repair rewrites sparse image slides by deriving extra bullets from caption / rationale / mapping;
  - rendering shows up to 4 bullets plus a longer caption / rationale / mapping block so the slide text actually explains the figure instead of only naming it.
- Text-only slides are no longer mostly plain text:
  - the right-side explanatory visual is now shown by default on text-only content slides;
  - the visual alternates across multiple deterministic styles instead of a single repeated sketch;
  - this increases perceived visual richness without introducing fake paper figures.
- Paper image extraction now has a Windows fallback for vector-heavy PDFs:
  - keep normal embedded-image extraction via `pypdf`;
  - when a PDF page has no extractable bitmap but looks like a figure/table page, render the page with the built-in Windows PDF renderer, crop the main figure/table region, and then optionally derive a small number of stable sub-region crops as additional paper-image candidates.
  - fallback triggering now also considers caption markers plus page drawing/path complexity, so vector-only figure pages are less likely to be missed.
  - candidate dedup now uses both raw SHA1 and perceptual hashes; embedded images are usually preferred over near-duplicate rendered crops unless the rendered crop is clearly more complete.
  - runtime writes a candidate debug JSONL report under `artifacts/runs/<run_id>/images/image_candidates_debug.jsonl` by default; `PPT_IMAGE_DEBUG_REPORT` may only point inside `ppt_agent/artifacts`, or provide a filename-only override for the current run image artifact directory.
  - `ImageAsset` metadata inference is now more conservative: weak OCR / mention snippets no longer automatically override better sidecar data, numeric/noisy section titles are rejected instead of being written into `source_section`, and sentence-like body fragments are also blocked from becoming section titles.
  - rendered PDF fallback assets now keep a lower metadata-confidence ceiling than embedded figures, so rendered/page-level crops do not outrank cleaner embedded or explicitly curated local assets just because they inherited a page-level caption.
  - when rendered local regions exist, the runtime now drops rendered main crops that still look like page fragments or paper snippets, instead of keeping those main crops in the candidate pool by default.
  - image assignment now also treats high-fragment rendered main crops as unsafe capacity: if too many remaining candidates are page-like main crops, the runtime proactively adds canvas/LLM fallback figures instead of waiting for a hard image-count shortage.
- Explicit `sigmod_stage` labels have been removed from planning schema, review summary, and slide rendering; narrative flow now stays implicit in content/module sequencing.
- In zh output mode, the cover slide now prefers the plan's Chinese `deck_subtitle` as the main title when the CLI title is English-only.
- Placeholder `image_part_mapping` text such as `please refine` is no longer allowed to survive repair; it is rewritten into explicit region-to-claim mappings before review.
- Plan-review now receives the assigned image asset names plus `duplicate_assigned_images`, so duplicate-image failures require explicit evidence instead of guesswork.
- Targeted repair now clears inherited image artifacts when a slide is repaired into `use_image=false`, so review summaries do not keep counting stale `image_path` values from the previous slide state.
- Targeted repair telemetry now preserves detailed `content_repairs` reason codes in addition to `targeted_llm_repair_applied`, making targeted merges auditable against normal repair behavior.
- Targeted repair also preserves high-risk telemetry when merged repair reasons remain substantial; repair-heavy targeted slides continue to appear in `high_risk_auto_repair_slides` instead of being silently downgraded.
- Deck-level targeted high-risk reporting now also carries inherited legality-repair reasons, so `high_risk_auto_repair_slides` explains both old structural repairs and new targeted content repairs.
- If a targeted repair explicitly fixes a previously inherited legality issue, that legality reason is now cleared instead of lingering as stale high-risk telemetry.
- The same cleanup now applies to resolved list-shape legality repairs, and preexisting `high_risk` status can drop after targeted repair when the underlying legality/content reasons are actually resolved.
- Targeted repair now also clears stale inherited content-repair reasons for fallback/autofilled caption, rationale, and mapping fields when a later targeted edit explicitly supplies those values.
- That stale-content cleanup now keys off the final merged slide state, so later unrelated targeted edits also clear obsolete caption/rationale/mapping repair reasons when the slide is already fixed.
- The same final-state cleanup now applies to inherited image-query / image-mapping legality reasons when targeted repair converts a slide to text-only mode.
- Image-policy reporting now distinguishes between:
  - explicit downgrade lists such as `downgraded_for_shortage`,
  - and the broader case where the deck is simply constrained by a small real-image budget relative to total content slides (`real_image_budget_constrained=true`).
- This lets plan-review treat image coverage as a soft target instead of a false hard failure when a paper only exposes a small set of usable real figures.
- Image assignment now also reconciles stale `Figure N` / `Table N` references in `image_caption` with the final assigned asset `figure_id`, preventing hard-rule figure-id mismatch failures after asset reassignment.
- Cover-slide decorative shapes are now kept within the slide canvas so decorative background elements do not trigger hard-rule overflow issues.
- Verified end-to-end with `ppt_agent/fodder/curator.pdf`:
  - rerun artifact root: `ppt_agent/artifacts_curator_full_rerun`
  - final result passed on attempt 1
  - `plan-review=88`, `render-review=92`, `hard-rule review=100`

- Hard-rule pass/fail semantics are now blocking-only for structural/rendering defects: placeholder leakage, out-of-bounds/overflow, caption-vs-metadata figure-id drift, experiment evidence-id omission, and slide-count mismatch still fail the run, while softer warnings such as title repetition or mild density only reduce score.
- Hard-rule text/image overlap penalties now count at most once per slide, keeping the score aligned with the visible issue list.
- Image metadata enrichment now backfills missing `source_paper` / `source_section` from paper context even when a sidecar already provides a caption.

- Render-only output is now constrained to `ppt_agent/artifacts/render_only/` unless the caller explicitly provides an absolute path that is still inside `ppt_agent/artifacts`.
- Full-pipeline `--artifact-root` is now also constrained to stay under `ppt_agent/artifacts`.
- Full-pipeline `--artifact-root` validation now runs before provider/API/model selection, so invalid output roots fail before any interactive or remote setup.
- Render-only absolute output/cache paths now use real path-ancestry checks instead of string-prefix checks, so sibling paths like `ppt_agent/artifacts_bad/...` are rejected correctly.
- Relative render-only `--image-cache-dir` values now normalize under `ppt_agent/artifacts/...` instead of resolving from the current working directory.
- Relative full-pipeline `--artifact-root` values now normalize under `ppt_agent/artifacts/...` instead of resolving from the current working directory.
- Render-only now delays output-directory creation until `--image-cache-dir` has passed artifacts validation, so invalid cache paths fail without leaving output directories behind.
- Repo-relative full-pipeline artifact roots such as `ppt_agent/artifacts/...` are now recognized directly instead of being re-nested under `ppt_agent/artifacts/ppt_agent/artifacts/...`.
- Artifact-path regression tests now stay under `ppt_agent/artifacts/test_tmp/...` and no longer delete or create directories in shared non-test artifact locations.
- Non-Module-C weak-match slides now receive canvas/LLM fallback-image attempts before being downgraded to text-only, reducing unnecessary text-heavy decks when the real-image pool is semantically mismatched rather than truly exhausted.
- `polish_plan_content(...)` now localizes a small set of stray English technical terms in zh output into real UTF-8 Chinese wording instead of placeholder question marks, and compresses Module B `data_structure_explanation` fields more aggressively for single-slide readability.
- `canvas_draw.py` now keeps zh keyword matching and fallback labels in normal UTF-8 Chinese, so fallback canvas figures no longer render mojibake text in generated visuals.

