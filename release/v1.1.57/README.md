# LLM PPT Agent (Gemini/DeepSeek/Kimi)

Generate a research PPT from paper + image assets, then run layered review (`LLM review + hard-rule inspection`) and iterative regeneration.

## Artifact Layout
- Runtime artifacts are grouped by run under `<artifact_root>/runs/<run_id>/`.
- Default artifact root is `E:\\workspace\\agentdemo\\agent1\\artifacts`.
- Legacy repository-root `E:\\workspace\\agentdemo\\artifacts` has been consolidated into `agent1\\artifacts` and is no longer used for new runs.
- `--output` is treated as the final PPT file name inside the run directory.
- New CLI controls:
  - `--artifact-root`
  - `--run-id`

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
  - each image is used at most once across content slides
  - if local images are insufficient, optional web search can download supplemental images
  - if images are still insufficient, runtime first creates deterministic project-local canvas figures, then falls back to LLM auto-draw only for any remaining gap
  - generated-image loop is decoupled from `ppt_agent.py`:
    - `canvas_draw.py`: deterministic self-drawn canvas figures from slide content
    - `image_create.py`: create image
    - `image_evaluation.py`: evaluate image quality by LLM
    - `image_improve.py`: generate improvement suggestions by LLM
  - per image: create -> evaluate -> improve -> recreate, max attempts controlled by `--image-max-regen` (default 5)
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

## Install
```bash
pip install -r requirements.txt
```

## Run (project sample data)
Run from `E:\workspace\agentdemo`.
Quick script: `powershell -ExecutionPolicy Bypass -File .\agent1\quick.ps1`

## Entry Points
- `ppt_pipeline.py`: full paper -> plan -> repair/review -> image assignment -> PPT pipeline.
- `ppt_agent.py`: render-only entry; consumes an existing normalized/assigned plan JSON, normalizes the output file name the same way as the full pipeline, validates basic nested plan shape, and delegates final drawing to `ppt_pipeline.render_ppt(...)`.

## Architecture Docs
- `agent1/logic.md`: maintained runtime logic and function-level behavior.
- `agent1/details.md`: ReAct-style framework view for reviewing `agent1` as an agent system.

Pre-check:
- ensure `.\agent1\fodder\123.pdf` or another paper file exists
- set API key (recommended):
  - PowerShell: `$env:MOONSHOT_API_KEY = "your_key"`

Recommended command (paper-only, auto-extract images from PDF):

```powershell
python .\agent1\ppt_pipeline.py `
  --title "1234" `
  --paper ".\agent1\fodder\123.pdf" `
  --output "123_3.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

If you already have a curated local image folder, add it explicitly:

```powershell
python .\agent1\ppt_pipeline.py `
  --title "1234" `
  --paper ".\agent1\fodder\123.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output "123_3.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

If auto-extracted paper images are not enough, enable web image supplement:

```powershell
python .\agent1\ppt_pipeline.py `
  --title "Curator Paper Presentation" `
  --paper ".\agent1\fodder\curator.pdf" `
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
- `--artifact-root` (root directory for per-run artifacts; default `E:\\workspace\\agentdemo\\agent1\\artifacts`)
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
- `--image-max-regen` (>= 1, default: 5)
- `--divider-reuse-quality-gap-threshold` (0..1; allow divider/content reuse when avoiding reuse would cost too much divider quality)
- `--allow-web-images` (optional; fetch supplemental images from web)
- `--web-image-max` (max supplemental web images; default: 20)
- `--footer-text`
- `--font-cn`
- `--font-en`

## Render-Only Usage
If you already have a normalized/assigned plan JSON and only want to render PPT:

```powershell
python .\agent1\ppt_agent.py `
  --plan-json ".\agent1\artifacts\runs\<run_id>\plan\normalized_plan_attempt1.json" `
  --output ".\agent1\artifacts\runs\<run_id>\ppt\render_only.pptx" `
  --title "Render Only Demo" `
  --language "zh-CN"
```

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
- `agent1/logic.md`
- `agent1/log.md`
- `agent1/history.md`
- `agent1/skill.md`
- `agent1/skill_zh.md`



## Project Layout Note (2026-03-07)
- Project runtime assets are now under `agent1/`:
  - sample data: `agent1/fodder`
  - generated artifacts: `agent1/artifacts`
  - session docs: `agent1/AGENTS.md`, `agent1/bug.md`, `agent1/bug_fix.md`, `agent1/bug_log.md`

## Artifact Root Consolidation (2026-03-19)
- The historical repository-root path `E:\workspace\agentdemo\artifacts` has been merged into `E:\workspace\agentdemo\agent1\artifacts`.
- Full pipeline runs should now read and write artifacts only under `agent1/artifacts/runs/<run_id>/`.
- Render-only examples should also point to `agent1/artifacts/runs/<run_id>/...`.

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
cd E:\workspace\agentdemo\agent1
python -m unittest test_web_image_fetch.py
```

Run live web fetch test (optional):
```powershell
cd E:\workspace\agentdemo\agent1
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
- Rendered PDF pages now go through local-region detection so only detected figure/table regions enter the candidate pool, instead of relying on coarse `top/bottom` splitting.
- If a rendered page has valid detected local regions, the original full rendered page is no longer kept in the candidate pool.
- Rendered PDF candidates now also run a text-fragment filter before indexing, so正文截图型 crops are dropped instead of entering retrieval.
- Text-heavy rendered table crops are now filtered more aggressively and also down-ranked during assignment unless the slide is explicitly discussing a table/index-cost view.
- Plan-review now receives the real-image budget and shortage-driven downgrade context, so evidence-preserving text-only fallbacks are not treated the same as arbitrary missing images.
- Image retrieval now uses local metadata embeddings plus figure-type constraints.
- Non-interactive runs now honor `--api-key` directly and auto-resolve provider-matching env keys/models.
- Each attempt JSON now includes a `repair_report` that distinguishes native slides, rule-repaired slides, truncated fields, and high-risk auto-repair slides.
- Repair/normalization logic is now split into `agent1/ppt_repair.py` and validated by a post-split end-to-end run.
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
- `test_web_image_fetch.py` currently writes temporary artifacts under `agent1/.test_tmp` because `E:\workspace\agentdemo\temp` is not writable in the current environment.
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
- Image assignment now also considers extracted-image quality, so the final PPT is less likely to use tiny/weak-looking PDF assets when better figure candidates exist.
- If PDF-extracted images for the current paper are available, unrelated local library images are filtered out before assignment to avoid cross-paper mismatches.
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
- Explicit `sigmod_stage` labels have been removed from planning schema, review summary, and slide rendering; narrative flow now stays implicit in content/module sequencing.
- In zh output mode, the cover slide now prefers the plan's Chinese `deck_subtitle` as the main title when the CLI title is English-only.
- Placeholder `image_part_mapping` text such as `please refine` is no longer allowed to survive repair; it is rewritten into explicit region-to-claim mappings before review.
- Plan-review now receives the assigned image asset names plus `duplicate_assigned_images`, so duplicate-image failures require explicit evidence instead of guesswork.
