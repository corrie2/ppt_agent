# ppt_agent Logic Documentation

## 1. Goal
`ppt_agent/ppt_pipeline.py` is the stable full-pipeline CLI entry, and its current `main()` delegates orchestration to `ppt_agent/ppt_graph.py`. `ppt_agent/ppt_graph.py` wraps the same business functions as a LangGraph state graph. The system builds a research-presentation PPT from paper + image assets, then runs a layered quality loop (`LLM review + hard-rule inspection`):
1. Generate slide content with LLM (Gemini/DeepSeek/Kimi, OpenAI-compatible endpoints).
2. Match slide text to image assets.
3. Render PPT.
4. Evaluate quality with LLM.
5. If not passed, regenerate with improvement feedback.
6. Stop when evaluation passes or reaches user-configured max attempts (`--max-regen`).

Related deep-dive:
- `ppt_agent/details.md` rewrites the active runtime as a ReAct-style framework (`Observe -> Reason -> Act -> Reflect`).

---

## 2. End-to-End Runtime Flow

### 2.1 Input and setup
1. `parse_args()` parses CLI arguments.
2. `main()` validates input paths (`--paper(s)`, `--image-dir(s)`).
3. `prepare_run_context(...)` builds a per-run artifact tree under `--artifact-root/runs/<run_id>/` and initializes `manifest.json`.
   - `run_id` generation now includes sub-second detail plus extra entropy so same-second runs do not collide.
   - explicit `--run-id` reuse is rejected when the target run directory already exists.
   - explicit `--run-id` values must be a single safe directory name; separators, traversal, and Windows-unsafe characters are rejected before any run directory is created.
4. `get_api_key()` gets API key:
   - if `--api-key` is provided, use it directly as highest-priority auth source
   - otherwise list all non-empty env vars matching `API_KEY`/`APIKEY`
   - let user choose env key name by index
   - if skipped or invalid, allow runtime manual key input
5. `read_paper()` loads paper text (`.pdf/.md/.txt`).
6. `collect_images()` loads image files and enriches per-image metadata:
   - filename tokens,
   - caption,
   - optional OCR text,
   - figure type,
   - source paper / section / figure id / keywords,
   - local embedding vector.
   - OCR text via `pytesseract`, with Tesseract auto-discovered from `TESSERACT_CMD`, user-level Windows install, `Program Files`, or `<ppt_agent>/artifacts/tools/Tesseract-OCR`.
   - unreadable or mislabelled image files are skipped before metadata extraction.
7. Optional web supplement:
   - when `--allow-web-images` is enabled, `fetch_web_images_prefer_bing(...)` derives paper-content queries, searches Bing first, and falls back to Wikimedia when Bing results are insufficient.
   - downloaded candidates are verified as real loadable image files before they are indexed.
8. If unique images are still insufficient:
   - first downgrade the weakest image slides to text-only mode, keeping the strongest real-evidence matches first;
   - then `canvas_draw.py` creates deterministic project-local canvas figures for the remaining gap;
   - only if strong-requirement slides still exceed available image capacity does `image_create.py` generate LLM fallback figures.
   - the real-image budget and shortage-driven downgrades are written back into the plan before review.
9. For each auto-generated image:
   - `image_evaluation.py` performs LLM quality evaluation;
   - `image_improve.py` produces improvement instructions;
   - `image_create.py` regenerates image by improvement prompt;
   - stop on pass or max `--image-max-regen` attempts per image (default `3`, constrained to `1..3`).
10. Evaluation API compatibility:
   - try Responses multimodal first (`input_image`);
   - if rejected by endpoint/model, fallback to text evaluation using local image metadata.

### 2.2 Generation-evaluation loop
Inside `main()`, for `attempt in 1..max_regen`:
1. `build_plan_with_llm(...)`
   - asks LLM to produce structured deck JSON:
     - modules/slides
     - bullets
     - image caption/rationale
     - image part mapping (`image_part_mapping`)
   - enforces target-language consistency (e.g., `zh-CN` -> Chinese output for all human-facing text).
   - enforces narrative progression through module order and slide ordering without an explicit stage field.
   - if this is not first attempt, injects previous improvement feedback.
2. `normalize_plan(...)`
   - validates schema and module order/counts with fault-tolerant repair.
   - auto-fills sparse bullets and auto-pads under-filled modules to expected slide counts.
   - supports per-slide `use_image` flag (true/false), so not every slide must contain a figure.
   - enforces module C as experiment-only slides (`use_image=true` + experiment conclusion text), including auto-filled missing slides.
3. `assign_images(...)`
  - assigns best image per slide with embedding retrieval plus metadata-aware constraints when `use_image=true`.
  - if best match score is too weak, downgrades slide to text-only mode to avoid figure-text mismatch.
  - preserves explicit text-only slides and type-aware matching preferences.
4. `render_ppt(...)`
   - writes `<artifact_root>/runs/<run_id>/ppt/<output_stem>.attemptN.pptx`.
   - uses rigid left-text/right-image safe zones to avoid text being blocked by images.
  - uses adaptive image contain-fit layout to avoid figure deformation.
  - no explicit stage markers are rendered on final slides.
  - title/module-divider pages are rendered without images.
  - text-only content slides may add lightweight vector sketches to support explanations.
5. `summarize_plan_for_eval(...)`
   - creates compact text summary for plan-level LLM review, including layout-risk diagnostics.
6. `evaluate_plan_review(...)`
   - runs the plan-review LLM stage on the plan summary.
7. `summarize_rendered_ppt_for_review(...)` + `evaluate_render_review(...)`
   - run the render-review LLM stage on rendered-PPT summary text.
8. `evaluate_hard_rule_review(...)`
   - checks the real rendered PPT artifact directly across the full deck, not only content slides.
   - current hard rules inspect:
     - placeholder / auto-filled text leakage on title/divider/content slides;
     - likely page/block overflow;
     - too-small rendered fonts;
     - repeated content-slide titles;
     - overlapping text/image blocks;
     - caption vs retrieved `figure_id` mismatch;
     - experiment-slide figure/table reference mismatch;
     - placeholder / auto-filled slides that still appear in the real artifact.
   - text/image overlap is a blocking hard-rule defect; small-font and repeated-title findings remain nonblocking until they reach explicit thresholds.
9. Save per-attempt evaluation file:
   - `<artifact_root>/runs/<run_id>/eval/eval_attemptN.json`.
10. Save per-attempt plan snapshots and update `manifest.json`.
11. Decision:
   - pass -> copy current attempt to final `--output`, stop.
   - early-stop -> copy current attempt to final `--output`, stop.
   - max attempts reached -> copy last attempt to final `--output`, stop.
   - else -> build feedback from issues/suggestions and continue.

---

## 3. Functional Layers

### 3.1 Input/data layer
- `read_paper(path)`
- `collect_images(images_dir)`
- `fetch_web_images_prefer_bing(queries, output_dir, max_images, timeout_sec)`
- `fetch_wikimedia_images(queries, output_dir, max_images, timeout_sec)` (fallback helper used by the Bing-first web fetch path)
- `generate_canvas_figures(...)` (from `ppt_agent/canvas_draw.py`)
- `evaluate_generated_image_quality(...)` (from `ppt_agent/image_evaluation.py`)
- `generate_images_with_quality_loop(...)` (from `ppt_agent/image_create.py`)
- `suggest_image_improvements(...)` (from `ppt_agent/image_improve.py`)
- `get_api_key(cli_key)`
- `distribute_counts(total_slides)`

### 3.2 LLM generation/review layer
- `call_llm_json(...)`
  - includes transient-failure retry with exponential backoff for 429/5xx/timeout/connection errors.
- `build_plan_with_llm(...)`
- `is_zh_language(...)` / `target_language_name(...)` / `ui_labels(...)`
- `estimate_layout_risk(slide)` (layout density/overflow risk checks)
- `summarize_plan_for_eval(plan)`
- `evaluate_plan_review(...)`
- `summarize_rendered_ppt_for_review(...)`
- `evaluate_render_review(...)`

### 3.3 Hard-rule inspection layer
- `evaluate_hard_rule_review(ppt_path, plan, language)`
  - validates the real rendered PPT artifact with deterministic checks instead of summary-only inference.
  - blocks final pass on any text/image overlap, while small-font and repeated-title findings block only after explicit thresholds.

### 3.4 Validation and matching layer
- `normalize_plan(raw, total_slides, language)`
- `assign_images(plan, images, ..., image_max_regen)`
  - shortage fallback order is now: real images -> deterministic canvas self-draw -> LLM auto-draw.
  - local-directory and web-downloaded candidates must pass a loadability check before entering assignment, preventing bad `.jpg/.png` payloads from failing the PPT renderer later.
  - rendered PDF fallback crops now trim text-like edge bands before entering the candidate pool, reducing正文 leakage from figure pages.
  - rendered PDF pages now use local-region detection to derive 1-3 figure/table regions in addition to the rendered main crop instead of coarse `top/bottom` splitting.
  - valid local regions no longer hard-replace the rendered main figure by default; the main crop and regions co-exist and later ranking/dedup decides whether a dominant region should win.
  - rendered-page candidates now use a hard-filter + soft-score path for text-fragment risk, reducing paper-body snippets without over-killing tables / algorithms / diagrams.
  - text-heavy rendered table crops are filtered more aggressively and down-ranked at assignment time unless the slide explicitly calls for a table-style artifact.
- `match_score(text, tokens)`

### 3.5 Rendering/output layer
- `render_ppt(args, plan, output_path)`
- `add_footer(..., language)`
- `add_picture_contain(...)`
- `add_text_explain_sketch(...)`
- `style_text(...)`
- `truncate_text(...)` / `set_shape_text(...)` / `bullet_lines(...)`

### 3.6 Orchestration layer
- `main()`
- `ppt_graph.py`
  - provides a LangGraph-based orchestration path with explicit nodes:
    - `validate_inputs`
    - `resolve_model_auth`
    - `initialize_run`
    - `load_papers`
    - `collect_base_images`
    - `collect_web_images`
    - `finalize_image_pool`
    - `begin_attempt`
    - `build_plan`
    - `normalize_repair`
    - `assign_images`
    - `render_attempt`
    - `plan_review`
    - `render_review`
    - `hard_rule_review`
    - `aggregate_reviews`
    - `persist_eval`
    - `complete_run`
  - keeps the same artifact paths, retry semantics, `review_failed` persistence semantics, and three-layer review gate as the classic `ppt_pipeline.py` main loop.
  - `ppt_pipeline.py` now acts as the compatibility CLI wrapper that forwards into this graph runtime.
  - if the optional `langgraph` package is unavailable in the active Python environment, `ppt_graph.py` uses a minimal local state-graph fallback with the same node/edge/conditional-edge contract used by this project, so imports and orchestration tests do not fail during collection.
  - major graph nodes now persist artifact checkpoints under `artifacts/runs/<run_id>/checkpoints/`; `--resume-run-id <run_id>` reloads the latest checkpoint and continues from the saved `next_node`.
  - checkpoint serialization is now resilient to the script-entry pattern (`python .\ppt_pipeline.py`), where runtime dataclass instances may come from `__main__` instead of the imported module namespace.
  - checkpoint persistence now redacts `api_key` at both top-level state and `args.api_key`, and slims `PaperDoc.text` out of the checkpoint payload; paper text is reloaded from disk during resume when needed.
  - `--resume-run-id` can be used without re-supplying `--paper`, and relative `--artifact-root` values such as `.\artifacts` now resolve to the real project artifact root instead of creating nested `artifacts\artifacts\...` paths.
  - `--resume-run-id` is validated with the same single-directory-name rule as `--run-id`, so checkpoint loading cannot traverse outside `artifacts/runs`.
  - resume keeps the checkpoint's stored output name; a fresh CLI `--output` is not applied mid-run because it would desynchronize attempt and final artifact paths.
  - node-level regression tests now cover:
    - skip-review routing,
    - plan-review error capture,
    - review-failed artifact persistence,
    - review aggregation / next-step routing,
    - `ppt_pipeline.main()` delegation.
- `prepare_run_context(args, provider, model)`
- `validate_run_id_value(run_id_value, allow_empty=False)`
- `write_run_manifest(ctx, manifest)`

### 3.7 ReAct interpretation
- Observe:
  - runtime selection, paper loading, image-source collection, and candidate indexing.
- Reason:
  - LLM planning, normalization, targeted slide repair, and local wording polish.
- Act:
  - image assignment, fallback image generation, PPT rendering, artifact persistence.
- Reflect:
  - plan-review, render-review, hard-rule inspection, and feedback synthesis for the next attempt.

---

## 4. Class Diagram

```mermaid
classDiagram
    class Namespace {
      <<argparse>>
      +str title
      +List~str~ papers
      +str images_dir
      +str output
      +str api_key
      +str provider
      +str model
      +str base_url
      +str language
      +int total_slides
      +int max_regen
      +int image_max_regen
      +int llm_max_retries
      +int llm_timeout_sec
      +bool allow_web_images
      +int web_image_max
      +str footer_text
      +str font_cn
      +str font_en
    }

    class PaperDoc {
      +Path path
      +str text
    }

    class ImageAsset {
      +Path path
      +List~str~ tokens
    }

    class _FakeResponse {
      +status_code: int
      +_json_data: dict
      +text: str
      +raise_for_status()
      +json()
      +iter_content(chunk_size)
      +__enter__()
      +__exit__()
    }

    class WebImageFetchTests {
      <<unittest.TestCase>>
      +setUp()
      +test_fetch_wikimedia_images_success()
      +test_fetch_wikimedia_images_partial_failures()
      +test_fetch_wikimedia_images_empty_queries()
    }

    Namespace --> PaperDoc : read_paper()
    Namespace --> ImageAsset : collect_images()
    WebImageFetchTests --> _FakeResponse : mock requests.get
    WebImageFetchTests --> ImageAsset : assert fetched assets
```

Coverage note:
- This class diagram covers all classes in current `ppt_agent/*.py`.
- Release snapshot folders under `ppt_agent/release/**` reuse the same core dataclasses (`PaperDoc`, `ImageAsset`) across versions and are omitted from the main diagram to avoid duplication.

---

## 5. Class Responsibilities

### 5.1 `PaperDoc`
- Responsibility:
  - holds one paper's source path and extracted text.
- Why it exists:
  - gives `build_plan_with_llm()` stable structured paper input.
- Fields:
  - `path`: absolute/normalized source file path.
  - `text`: extracted plain text from pdf/md/txt.
- Produced by:
  - `main()` -> `read_paper()` -> `PaperDoc(...)`.
- Consumed by:
  - `build_plan_with_llm()` to build prompt context.
- Validation expectations:
  - text should not be empty; if source parse fails, generation quality drops sharply.

### 5.2 `ImageAsset`
- Responsibility:
  - holds image path + structured metadata + embedding vector.
- Why it exists:
  - enables metadata-aware semantic retrieval in `assign_images()`.
- Fields:
  - `path`: image file path.
  - `tokens`: tokenized file stem.
  - `caption`: inferred figure caption or filename-derived fallback caption.
  - `ocr_text`: optional OCR extracted from the image when `pytesseract` is available.
  - `figure_type`: normalized type such as `experiment_figure`, `method_diagram`, `system_architecture`, `table_screenshot`.
  - `source_paper` / `source_section` / `figure_id` / `keywords`: traceability metadata stored per image.
  - `embedding`: lightweight local text embedding built from image metadata.
- Produced by:
  - `collect_images()`.
- Consumed by:
  - `build_plan_with_llm()` (image name candidate list in prompt),
  - `assign_images()` (final slide-image assignment).
- Matching behavior:
  - each slide is scored against all available image embeddings plus metadata overlap/type constraints;
  - assigned images are tracked to reduce repeated use.

### 5.3 `argparse.Namespace` (runtime config object)
- Responsibility:
  - central runtime config container (CLI args).
- Key fields:
  - input: `papers`, `images_dir`, `api_key`
  - generation control: `model`, `base_url`, `language`, `total_slides`, `max_regen`, `image_max_regen`, `llm_max_retries`, `llm_timeout_sec`
  - output style: `output`, `footer_text`, `font_cn`, `font_en`
- Lifecycle:
  - created once in `parse_args()`, passed implicitly to most workflow via `main()`.
- Important constraints:
  - `total_slides >= 27`,
  - `max_regen` is user-defined and must be `>=1`.
  - `image_max_regen` is user-defined and must be in `1..3` (default `3`).
  - `llm_max_retries >= 1`, `llm_timeout_sec >= 30`.

---

### 5.4 `RunContext`
- Responsibility:
  - centralize all per-run artifact paths and remove scattered hardcoded output directories.
- Key fields:
  - `run_dir`, `ppt_dir`, `eval_dir`, `plan_dir`, `log_dir`, `web_image_dir`, `generated_image_dir`, `image_eval_dir`, `local_index_path`, `manifest_path`, `log_path`, `final_ppt_path`

### 5.5 `_FakeResponse` (test helper)
- Responsibility:
  - simulate `requests` response behaviors for web-image fetching tests.
- Why it exists:
  - allows deterministic test coverage without external network dependency.
- Used by:
  - `ppt_agent/test_web_image_fetch.py` via monkeypatching `requests.get`.

### 5.6 `WebImageFetchTests` (test suite)
- Responsibility:
  - validates the Wikimedia fallback fetch helper under success/failure/empty-input cases.
- Why it exists:
  - protects web-image fetch pipeline against regressions in parsing/downloading logic.
- Scope:
  - verifies generated `ImageAsset` outputs and error-tolerant handling path.

---

## 5.7 Function-Level Logic (Detailed)

### A. Input and preprocessing
- `parse_args()`
  - defines CLI contract and aliases:
    - `--papers/--paper`
    - `--images-dir/--image-dir`
    - `--artifact-root`
    - `--run-id`
  - model note:
    - `--model` may be provided by CLI; otherwise selected interactively at runtime from provider list
    - `--base-url` may be provided by CLI; otherwise resolved from selected provider default
  - defines quality-loop control: `--max-regen` and `--image-max-regen`.
  - defines LLM request robustness control: `--llm-max-retries`, `--llm-timeout-sec`.
- `get_api_key(cli_key)`
  - selection flow:
    - if `--api-key` is provided, use it directly;
    - otherwise discover env keys by name pattern `API_KEY`/`APIKEY`;
    - user selects one key name;
    - fallback to runtime input.
  - fails fast if all are empty.
- `read_paper(path)`
  - supports `.pdf` via `pypdf`, `.md/.txt` via text read.
- `collect_images(images_dir, papers)`
  - recursively discovers image assets;
  - builds metadata sidecars for each image and computes lightweight retrieval embeddings.
- `prepare_run_context(args, provider, model)`
  - builds `artifact_root/runs/<run_id>/...`;
  - pre-creates `ppt`, `eval`, `plan`, `logs`, `images/web`, `images/generated`, `images/image_eval`;
  - computes final PPT path, `manifest.json`, `logs/run.log`, and `images/local_index.json`.

### B. Plan generation
- `distribute_counts(total_slides)`
  - computes module slide counts under minimum constraints.
- `build_plan_with_llm(...)`
  - creates generation prompt with:
    - chain constraints,
    - per-module counts,
    - required fields (`image_caption`, `image_rationale`, `image_part_mapping`),
    - strict target-language requirement for all human-facing text,
    - optional `improvement_feedback` from previous failed attempts.
- `call_llm_json(...)`
  - tries Responses API first; falls back to Chat Completions JSON mode.
  - for transient upstream errors (429/502/503/504/timeout/connection), auto-retries with exponential backoff.
  - if the model returns malformed but still repairable JSON (for example a tail-truncated string/object), runtime now attempts a local repair pass before the retry loop gives up.
  - retry/timeout are CLI-configurable via `--llm-max-retries` and `--llm-timeout-sec`.

### C. Validation and enrichment
- `normalize_plan(raw, total_slides, language)`
  - enforces module presence/order and minimum bullet quality;
  - auto-completes sparse bullets to minimum count;
  - auto-pads missing slides when LLM under-generates a module;
  - normalizes optional `use_image` per slide.
  - enforces experiment constraints for module C (`experiment_conclusion`, mandatory figure usage).
  - validates/normalizes `image_part_mapping`;
  - for `use_image=true` slides, derives extra figure-grounded bullets from caption / rationale / mapping when the original bullets do not explain the selected image clearly enough;
  - applies language-aware fallback text (zh/en) for missing fields;
  - truncates long fields to reduce layout overflow risk.
  - trims over-generated slides to exact module counts.
- `assign_images(plan, images, ..., image_max_regen)`
  - computes embedding similarity and metadata/type-aware bonuses;
  - assigns divider image + content images;
  - downgrades weak non-C matches to text-only;
  - does not treat an empty initial image pool as `weak_match`; those slides stay image-eligible until fallback supply is generated;
  - enforces global uniqueness: each image is used at most once across content slides.
  - when unique image pool is insufficient, calls decoupled image pipeline modules for generation/evaluation/improvement.
  - each generated image can be regenerated up to `--image-max-regen` attempts (default `3`, constrained to `1..3`).
  - divider-image assignment does not consume the content-slide image pool.
  - for module C slides, keeps image usage mandatory and always assigns the best available figure.
  - records deck-level downgrade traces for both `image_shortage` and `weak_match` so downstream review sees why a slide became text-only.
  - records divider-image assignments at deck level so review can inspect module-divider image coverage too.
  - records divider/content image overlap explicitly instead of leaving review to infer reuse indirectly.
  - divider-image selection now prefers the remaining unused image pool after content-slide assignment, but it may reuse a content image when the divider-quality gap to the best unused candidate exceeds a threshold.
  - that divider reuse threshold is configurable via `--divider-reuse-quality-gap-threshold` instead of being locked to a hard-coded value.
  - fallback canvas / LLM images are kept attempt-local, so failed attempts do not mutate the shared real-image pool for later retries.
  - records whether divider de-dup caused a measurable quality compromise based on the actual score gap to the best overall divider asset, and whether any divider/content reuse was triggered by `quality_gap` or `pool_exhausted`.

### D. Rendering
- `render_ppt(args, plan, output_path)`
  - creates 16:9 deck;
  - renders title, module divider, content pages;
  - localizes rendering labels (module/innovation/data-structure/figure/page) based on language;
  - uses strict two-column geometry and fixed box heights to avoid text-image overlap;
  - text-only slides now default to a right-side explanatory visual instead of plain full-width text;
  - those visuals rotate across multiple deterministic layouts so shortage-heavy decks look less repetitive.
  - fits images proportionally inside target boxes (`contain-fit + center`) to prevent distortion.
  - renders dedicated experiment-conclusion text box on module C slides.
  - limits bullet count and line length to keep visual balance.
  - image slides now preserve a larger visible text budget:
    - up to 4 rendered bullets on the left,
    - longer caption / rationale text below the figure,
    - up to 3 mapping lines that point viewers to specific figure regions.
  - writes:
    - bullets,
    - figure caption,
    - figure rationale,
    - image-part mapping block,
    - speaker notes.
- `add_footer(...)` / `style_text(...)`
  - visual consistency helpers.

### E. Quality loop
- `summarize_plan_for_eval(plan)`
  - compacts plan to evaluation-friendly text.
- `evaluate_plan_review(...)`
  - runs LLM review on plan summary for structure, evidence quality, language consistency, image policy, and deck-level narrative continuity.
- `summarize_rendered_ppt_for_review(...)` + `evaluate_render_review(...)`
  - run LLM review on rendered-deck summary for layout quality, readability, and rendered language consistency.
- `evaluate_hard_rule_review(...)`
  - inspects the exported PPT directly for deterministic blocking/warning conditions such as overflow, placeholder leakage, overlap, caption/figure-id drift, and experiment-reference mismatches.
- `main()`
  - orchestrates the full loop:
    1) generate plan
    2) persist raw plan snapshot
    3) normalize + match
    4) persist normalized plan snapshot
    5) render attempt PPT
    6) run `plan-review` + `render-review` + `hard-rule review`
    7) persist eval JSON + update manifest
    8) either stop or regenerate with feedback

---

## 5.7 Error and Termination Semantics

- Hard-fail errors:
  - missing input files/dirs,
  - empty api key,
  - invalid slide count constraints.
- Soft iterative behavior:
  - low-quality generation does not immediately fail;
  - review issues are converted into next-round prompt feedback.
- Review-failure behavior:
  - if plan-review or render-review raises an exception, runtime still writes a failed `eval_attemptN.json`,
  - copies the current attempt PPT to final output,
  - and marks manifest status as `review_failed`.
- Skip-review behavior:
  - `--skip-review` still writes `eval_attemptN.json` and final artifacts,
  - but marks the run as unreviewed (`review_skipped=true`, `passed=false`) instead of treating it as a quality pass.
- Runtime numeric CLI validation:
  - `--max-regen`, `--llm-max-retries`, `--llm-timeout-sec`, `--image-max-regen`, and `--divider-reuse-quality-gap-threshold` are now validated before provider/model selection and before any run directories or manifests are created.
  - `--total-slides` is also validated in the same no-side-effect preflight stage.
- Finalization:
  - pass: current attempt copied to final output.
  - early-stop: current attempt copied to final output and eval JSON stores `early_stop_reason`.
  - max attempts reached: last attempt copied to final output.

---

## 6. Stop Conditions
- `passed == true` only when `plan_review.passed`, `render_review.passed`, and `hard_rule_review.passed` are all true, OR
- `attempt == max_regen` (user-configured in CLI), OR
- review score has not improved for 3 consecutive rounds (`early_stop_reason=score_not_improved_for_3_rounds`), OR
- current round keeps all previous issues unresolved and also adds new issues (`early_stop_reason=issues_not_resolved_and_increased`).

---

## 7. Artifacts
- Artifact root: `--artifact-root` (default `<ppt_agent>/artifacts`)
- Run directory: `<artifact_root>/runs/<run_id>/`
- Run log: `<run_dir>/logs/run.log`
- Final output path: `<run_dir>/ppt/<output_stem>.final.pptx`
- Intermediate PPTs: `<run_dir>/ppt/<output_stem>.attemptN.pptx`
- Per-attempt review JSON: `<run_dir>/eval/eval_attemptN.json`
- Per-attempt plan snapshots: `<run_dir>/plan/raw_plan_attemptN.json`, `<run_dir>/plan/normalized_plan_attemptN.json`
- Image candidate debug report: defaults to the current run image artifact directory; `PPT_IMAGE_DEBUG_REPORT` must resolve under `<ppt_agent>/artifacts` unless it is a filename-only override.
- Regression coverage verifies both rejection of unsafe absolute debug-report paths and filename-only debug-report placement under the current run image artifact directory.
- Local image index: `<run_dir>/images/local_index.json`
- Per-auto-image evaluation JSON: `<run_dir>/images/image_eval/<image_stem>.eval_attemptN.json`
- Run summary manifest: `<run_dir>/manifest.json`

---

## 8. Sequence Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant M as main()
    participant K as get_api_key()
    participant R as read_paper()/collect_images()
    participant G as build_plan_with_llm()
    participant N as normalize_plan()
    participant A as assign_images()
    participant P as render_ppt()
    participant S as summarize_plan_for_eval()
    participant PR as evaluate_plan_review()
    participant RS as summarize_rendered_ppt_for_review()
    participant RR as evaluate_render_review()
    participant HR as evaluate_hard_rule_review()
    participant F as File System

    U->>M: Run CLI command
    M->>K: Resolve API key
    K-->>M: api_key
    M->>R: Load papers/images
    R-->>M: paper docs + image assets

    loop attempt = 1..max_regen (user-defined)
        M->>G: Generate plan (with improvement_feedback)
        G-->>M: raw plan JSON
        M->>N: Validate/normalize plan
        N-->>M: normalized plan
        M->>A: Match images to slides
        A-->>M: plan with image_path
        M->>P: Render attempt PPT
        P->>F: write <run_dir>/ppt/<output_stem>.attemptN.pptx
        M->>S: Build plan-review summary
        S-->>M: plan summary
        M->>PR: LLM plan-review
        PR-->>M: passed/score/issues/suggestions
        M->>RS: Build render-review summary
        RS-->>M: render summary
        M->>RR: LLM render-review
        RR-->>M: passed/score/issues/suggestions
        M->>HR: Hard-rule review on exported PPT
        HR-->>M: passed/score/issues/suggestions
        M->>F: write <run_dir>/eval/eval_attemptN.json
        M->>F: update <run_dir>/manifest.json

        alt passed == true
            M->>F: copy attemptN -> final output
            M-->>U: done (pass)
        else attempt == max_regen
            M->>F: copy last attempt -> final output
            M-->>U: done (max attempts reached)
        else not passed
            M->>M: build improvement_feedback from issues/suggestions
        end
    end
```

---

## 9. Operator Run Sample (Project Data)

Run from the `ppt_agent` directory:
Quick script:
`powershell -ExecutionPolicy Bypass -File .\quick.ps1`

```powershell
python .\ppt_pipeline.py `
  --title "Curator Paper Presentation" `
  --paper ".\fodder\curator.pdf" `
  --image-dir ".\fodder\image" `
  --output "curator_demo.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

Optional supplement when local image pool is not enough:

```powershell
python .\ppt_pipeline.py `
  --title "Curator Paper Presentation" `
  --paper ".\fodder\curator.pdf" `
  --image-dir ".\fodder\image" `
  --output "curator_demo_web.pptx" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --allow-web-images `
  --web-image-max 20 `
  --footer-text "Internal Use Only"
```




## 10. Path Migration Note (2026-03-07, superseded by artifacts policy)
- Current runtime artifact root is:
  - `<ppt_agent>\artifacts`
- Project sample input root moved to:
  - `<ppt_agent>\fodder`
- Bug/session docs moved to:
  - `<ppt_agent>\bug.md`
  - `<ppt_agent>\bug_fix.md`
  - `<ppt_agent>\bug_log.md`
  - `<ppt_agent>\AGENTS.md`

## 11. Multi-Provider Runtime Selection (2026-03-07)
This section supersedes earlier Kimi-only runtime assumptions.

`main()` selection order:
1. `choose_provider(args.provider)`:
   - user selects `gemini` / `deepseek` / `kimi` (or CLI value)
2. `choose_model(provider, args.model)`:
   - user selects one model from built-in official-doc list of chosen provider (or CLI value)
3. `get_api_key(args.api_key, provider)`:
   - if `--api-key` is provided, it is used directly
   - otherwise scans env keys matching `API_KEY`/`APIKEY`
   - provider-related key names are ranked first
   - user picks env key, else manual input
4. `args.base_url`:
   - if empty, auto-uses provider default base URL

Provider defaults in code:
- `gemini`: `https://generativelanguage.googleapis.com/v1beta/openai/`
- `deepseek`: `https://api.deepseek.com`
- `kimi`: `https://api.moonshot.cn/v1`

Provider model candidates in code (`PROVIDER_SPECS`):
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

---

## 12. Current Execution Logic

This chapter summarizes the current end-to-end runtime behavior of `ppt_agent/ppt_pipeline.py`.

### 12.1 Startup and Input Validation
1. Parse CLI args (`parse_args()`).
2. Validate paper paths (`--paper/--papers`) and image directory (`--image-dir/--images-dir`).
3. Validate numeric controls:
   - `--max-regen >= 1`
   - `--llm-max-retries >= 1`
   - `--llm-timeout-sec >= 30`
   - `--image-max-regen` in `1..3`

### 12.2 Provider, Model, and API Key Selection
1. Provider selection:
   - user chooses `gemini` / `deepseek` / `kimi` (`choose_provider(...)`), unless `--provider` is provided.
2. Model selection:
   - user chooses model from built-in provider model list (`choose_model(...)`), unless `--model` is provided.
3. Base URL selection:
   - if `--base-url` is empty, code uses provider default from `PROVIDER_SPECS`.
4. API key selection:
   - `get_api_key(..., provider)` uses `--api-key` directly when present;
   - otherwise it lists env vars matching `API_KEY`/`APIKEY`;
   - provider-related env keys are ranked first;
   - user picks env key by index or enters a key manually.

### 12.3 Data Preparation
1. Read papers into `PaperDoc` objects (`read_paper(...)`).
2. Build `paper_context` for image generation/evaluation helpers.
3. Collect local image assets (`collect_images(...)`).
4. Optional web image supplement:
   - if `--allow-web-images`, derive paper-content queries, fetch with `fetch_web_images_prefer_bing(...)`, prefer Bing results, and fall back to Wikimedia when needed.

### 12.4 Main Generate-Evaluate Loop
For each attempt `1..--max-regen`:
1. Generate plan JSON (`build_plan_with_llm(...)`).
2. Normalize/repair plan (`normalize_plan(...)`):
   - enforce 4-module structure and slide counts;
   - repair sparse bullets and under-filled modules;
   - enforce module-C experiment constraints.
3. Assign images (`assign_images(...)`):
   - text-image token matching;
   - enforce uniqueness/coverage rules;
   - auto-generate images via decoupled image pipeline if capacity is insufficient.
4. Render attempt PPT (`render_ppt(...)`) to:
   - `<artifact_root>/runs/<run_id>/ppt/<output_stem>.attemptN.pptx`
5. Summarize/evaluate plan quality (`summarize_plan_for_eval(...)`, `evaluate_plan_review(...)`).
6. Summarize/evaluate rendered quality (`summarize_rendered_ppt_for_review(...)`, `evaluate_render_review(...)`).
7. Run deterministic exported-artifact inspection (`evaluate_hard_rule_review(...)`).
8. Persist attempt evaluation JSON:
   - `<artifact_root>/runs/<run_id>/eval/eval_attemptN.json`

### 12.5 Termination and Final Output
1. If evaluation passed:
   - copy current attempt PPT to final output file.
2. If max attempts reached without pass:
   - copy last attempt PPT to final output file.
3. Otherwise:
   - convert issues/suggestions into feedback and continue next attempt.

### 12.6 Runtime Guarantees
- Runtime outputs stay under `ppt_agent/artifacts/runs/<run_id>/`.
- LLM requests use retry + timeout controls.
- Final pass requires `plan-review`, `render-review`, and `hard-rule review` all to pass.
- Language consistency, visual layout quality, and module-C experiment quality are part of review gate.
- Execution always ends with a final PPT file (passed attempt or last attempt).


## 13. Model Permission Guard (2026-03-08)
- New behavior in `main()` after auth:
  1. choose provider/model (existing flow)
  2. choose API key
  3. call `ensure_model_access(...)`
- `ensure_model_access(...)` details:
  - calls `fetch_available_models(...)` using current `api_key + base_url`;
  - if selected model is unavailable, prompts user to choose from models accessible by that key;
  - returns validated model before generation starts.
- Effect:
  - prevents model-not-found/permission-denied runtime crash at first generation request.

## 14. Dynamic `/models` Selection (2026-03-08)
- Selection order now is:
  1. choose provider
  2. choose API key
  3. fetch provider `/models` with current key
  4. choose model from fetched list (fallback to built-in list when fetch fails)
  5. run model-access validation guard before generation

## 15. Web Image Fetch Test Coverage (2026-03-08)
- Added `test_web_image_fetch.py` for the web-image fetch helpers, including the Wikimedia fallback path.
- Coverage includes:
  1. mocked unit test for API search + image download path
  2. optional live integration test (enabled by `RUN_LIVE_WEB_IMAGE_TEST=1`)
- Default CI/local behavior runs mocked path; live test is opt-in.

## 16. Kimi Alias + BaseURL Timeout Hint (2026-03-08)
- Added model alias normalization before generation:
  - `kimi-k2.5` is normalized to `kimi-k2-0905-preview`.
- Added `/models` timeout clarification in `fetch_available_models(...)`:
  - timeout message now explicitly indicates network/upstream latency possibility,
  - avoids misdiagnosing timeout as base_url format error.

## 17. Kimi Dynamic Model Selection Alias Precedence Fix (2026-03-08)
- `ensure_model_access(...)` now uses this order:
  1. if selected model already exists in fetched `/models`, keep it unchanged
  2. else try alias mapping (`MODEL_ALIASES`) as fallback
  3. else prompt user to choose from available models
- This prevents silent model replacement when user selects a model already exposed by provider `/models` (for example `kimi-k2.5`).

## 18. LLM Retry Default Update (2026-03-08)
- `LLM_MAX_RETRIES` default was changed to `2`.
- CLI arg `--llm-max-retries` default was also changed to `2`.

## 19. LLM Image Generation + Score-Select Loop (2026-03-08)
- `image_create.generate_images_with_quality_loop(...)` now runs:
  1. build per-slide text context
  2. ask LLM for a structured visual spec
  3. render image from that spec
  4. call LLM evaluator for score
  5. if score < 80, regenerate (up to 3 attempts)
  6. select and keep the highest-score attempt as final image
- `--image-max-regen` is constrained to `[1, 3]` and defaults to `3`.

## 20. LLM Timeout Fallback + Moonshot Responses Bypass (2026-03-08)
- `call_llm_json(...)` now detects Moonshot endpoint and skips `/responses` path (chat-only for that provider endpoint).
- After normal retry budget is exhausted, if last error is timeout-like, code performs one final extended-timeout chat request before raising hard failure.

## 21. Request-Length Control for Timeout Reduction (2026-03-08)
- Added `compact_text_for_llm(...)` to enforce prompt-size budgets with head+tail retention.
- Applied to:
  1. `build_plan_with_llm(...)` paper materials
  2. `build_plan_with_llm(...)` quality-feedback injection
  3. plan-review / render-review summary text
  4. `main()` paper context for image generation/evaluation pipeline
- Purpose:
  - reduce timeout probability when input context becomes too large.

## 22. LLM Vector Figure Rendering (2026-03-09)
- `image_create.generate_images_with_quality_loop(...)` now saves vector artifacts per generated image:
  - `<stem>.vector.json`
  - `<stem>.svg`
- `assign_images(...)` now propagates optional `vector_spec_path` to slide payload when sidecar exists.
- `render_ppt(...)` now prefers `vector_spec_path` and draws vector elements on slide via shapes/connectors.
- `.png` output remains as compatibility fallback for evaluation and non-vector rendering paths.

## 23. Kimi `thinking` Runtime Switch (2026-03-09)
- Added `choose_kimi_thinking_mode(...)` in `main()` flow.
- Effective scope:
  - only when provider=`kimi` and model=`kimi-k2.5`.
- Source of decision:
  - CLI `--kimi-thinking` (`auto`/`on`/`off`), where `auto` prompts user at runtime.
- Selected flag is propagated to:
  - plan generation (`build_plan_with_llm`)
  - plan/render review LLM calls
  - image-generation/evaluation/improvement pipeline.

## 24. Moonshot API Key Name Sync (2026-03-09)
- Updated env key ranking in `get_api_key(...)` to prioritize Moonshot key names:
  - `MOONSHOT_API_KEY`
  - `MOONSHOTAPIKEY`
- Existing Kimi-compatible names remain supported as fallback.

## 25. Web Image Search Source Priority
- When web image search is enabled, runtime now prefers Bing image search first.
- If Bing images are insufficient/unavailable, runtime automatically falls back to Wikimedia.
- CLI help is synced: `--allow-web-images` now states "prefer Bing, fallback to Wikimedia".

## 26. Paper-Content-Driven Web Image Queries
- Web image search queries are now derived from paper content, not only title/file name.
- Runtime extracts high-frequency paper keywords and combines them with paper stem to build query candidates.
- Query list is printed at runtime for traceability before fetching images.
- Bing remains the preferred source; Wikimedia is fallback when Bing results are insufficient.

## 27. Two-Stage Review Split
- PPT review flow is split into two stages:
  - `plan-review`: evaluate logic, structure, module order, and language consistency on plan summary.
  - `render-review`: evaluate rendered PPT quality after export.
- Overall pass now requires `plan-review.passed=true`, `render-review.passed=true`, and `hard_rule_review.passed=true`.
- Evaluation payload now stores both review blocks and their summary inputs.
- The plan-review image-coverage cap is now shortage-aware: the normal `<=3` no-image target becomes soft when the plan explicitly reports limited real-image budget plus evidence-preserving downgrades.

## 28. Stream Unicode Console-Safe Output
- Fixed Kimi streaming output crash on Windows GBK console (`UnicodeEncodeError`).
- Added safe stream emission fallback: if direct print fails, emit escaped unicode text instead of crashing.

## 29. Review Module Split
- Split review functionality out of `ppt_agent.py` into new `ppt_review.py`.
- `ppt_agent.py` now calls `ppt_review` for:
  - plan summary generation,
  - render summary generation,
  - `plan-review` evaluation,
  - `render-review` evaluation.
- Main generation flow behavior is preserved while review logic is centralized in `ppt_review.py`.

## 30. End-to-End Reliability Hardening
- `image_create.py` LLM calls now include transient retry, engine-overloaded extra retry, and timeout fallback retry.
- `ppt_agent.py` image insertion now auto-converts unsupported/actual-WEBP images to PNG cache before pptx rendering.
- `call_llm_json(...)` retryable-error markers now include WinError 10054/ReadError and JSON decode failures.
- End-to-end run completed through generation + rendering + plan-review + render-review.

## 31. Kimi Test Model Preference
- When provider is `kimi` and `--model` is not explicitly set, runtime now defaults to `kimi-k2.5` for tests.
- Existing alias mapping is reused (`kimi-k2.5` -> `kimi-k2-0905-preview`) to ensure compatibility.

## 32. Weak-Match Image Assignment Alignment
- Fixed a behavior/docs mismatch in `assign_images(...)` by removing the implicit cap that forced most non-C slides back to image mode.
- Slides explicitly marked with `use_image=false` now remain text-only during runtime assignment.
- For non-C modules, slides with only weak image affinity now downgrade to text-only instead of being force-matched to a semantically incorrect image.

## 33. Image Metadata Index and Embedding Retrieval
- `collect_images(...)` now enriches each image with caption, optional OCR text, figure type, source paper, source section, figure id, keywords, and a lightweight local embedding vector.
- Runtime writes image sidecar metadata files and uses them as cached inputs on later runs.
- `assign_images(...)` now ranks candidates with embedding similarity plus figure-type / figure-id / keyword constraints rather than filename token overlap alone.

## 34. Non-Interactive Auth and Model Selection Hardening
- When `--api-key` is provided in non-interactive runs, runtime now uses it directly instead of prompting for env-key selection first.
- Env-key ranking now keeps provider-matching keys ahead of unrelated keys, avoiding wrong-key selections like `MOONSHOT_API_KEY` under Gemini/DeepSeek runs.
- CLI model aliases are no longer eagerly rewritten before availability check; if the selected model is unavailable and the session is non-interactive, runtime auto-selects the first provider-available model.

## 35. Repair Classification and Per-Attempt Repair Report
- `normalize_plan(...)` now separates repairs into legality repairs (schema/type/default recovery) and content repairs (auto bullets, auto-added slides, auto-filled conclusions/details).
- Slides touched by content repairs are marked with `auto_repaired=true`, plus `repair_origin` / `repair_summary`.
- Each attempt evaluation JSON now includes `repair_report`, covering native slides, rule-repaired slides, truncated fields, and high-risk auto-repair slides.

## 36. Repair Module Split
- Moved repair/normalization logic out of `ppt_agent.py` into new `ppt_repair.py`.
- `ppt_agent.py` now delegates plan normalization and repair-report generation to `ppt_repair.normalize_plan(...)`.
- End-to-end regression completed after the split; `repair_report` is still emitted in attempt evaluation JSON.

## 37. Targeted High-Risk Slide Repair
- Added a targeted repair stage before image assignment: runtime now extracts `repair_report.high_risk_auto_repair_slides` and asks the LLM to rewrite only those slides.
- Repaired slides are merged back through `ppt_repair.merge_targeted_slide_repairs(...)` and marked with `repair_origin=targeted_llm_repair`.
- `repair_report` now tracks `targeted_repaired_slides` in addition to native/rule-repaired slides.

## 38. Skip-Review E2E Path
- Added `--skip-review` to run generation + repair + image assignment + rendering without plan/render review calls.
- This path is intended for smoke/regression runs when review latency would exceed the current execution window.

## 39. Early-Stop Guard in Review Loop
- Added two automatic early-stop conditions in the reviewed regeneration loop:
  - stop if review score shows no improvement for 3 consecutive rounds;
  - stop if the new round resolves none of the previous issues and also introduces extra issues.
- Per-attempt eval JSON now records `early_stop_reason` for traceability.

## 40. RunContext and Manifest Artifact Layout
- Added `--artifact-root` and `--run-id`.
- Runtime artifacts are now grouped per run under `artifact_root/runs/<run_id>/`.
- Added `manifest.json` and per-attempt raw/normalized plan snapshots for reproducibility.

## 41. Review Failure Persistence
- Added an outer exception guard around plan-review/render-review.
- If review fails, runtime still writes a failed `eval_attemptN.json`, copies the current attempt PPT to final output, and marks manifest status as `review_failed`.

## 41.1 Layered Review Model
- Review now combines:
  - plan-level LLM review,
  - render-level LLM review,
  - hard-rule inspection on the real rendered PPT artifact.
- Hard-rule inspection is artifact-grounded rather than summary-grounded.
- Current deterministic checks include:
  - overflow / out-of-bounds blocks,
  - too-small rendered fonts,
  - repeated content-slide titles,
  - text/image overlap,
  - caption vs retrieved `figure_id` mismatch,
  - experiment-slide figure/table reference mismatch.
- Final pass requires all active review layers to pass.

## 42. Canonical Runtime Design Reference
- Runtime design decisions that were previously discussed in ad hoc notes are now considered absorbed into maintained docs/code.
- `logic.md` and `README.md` are the canonical references for current runtime flow, artifact layout, and CLI behavior.
- `suggest.md` is no longer treated as the active source of truth for runtime design.
- Future runtime/doc updates should be merged into the relevant body sections directly instead of being appended as a trailing note appendix.

## 43. Agent1 Artifact Tree Alignment
- Default artifact root is now inside the project: `ppt_agent/artifacts`.
- Run outputs now explicitly include `logs/run.log` and `images/local_index.json`.
- The per-run directory tree follows the stable layout:
  - `manifest.json`
  - `logs/run.log`
  - `ppt/*.attemptN.pptx` and `*.final.pptx`
  - `eval/eval_attemptN.json`
  - `images/local_index.json`, `images/web`, `images/generated`, `images/image_eval`
  - `plan/raw_plan_attemptN.json`, `plan/normalized_plan_attemptN.json`

## 44. Runtime Selection and Image Scoring Efficiency
- Runtime selection path is now safe for batch/CI execution:
  - missing `--provider` defaults to `kimi` in non-interactive sessions;
  - missing `--model` auto-selects the first available/default model in non-interactive sessions;
  - `--kimi-thinking=auto` resolves to OFF in non-interactive sessions.
- Startup model discovery now avoids a duplicate `/models` fetch by reusing the first `available_models` result in `ensure_model_access(...)`.
- Image ranking keeps the same retrieval semantics but no longer recomputes the same slide query embedding/tokens for every candidate asset.
- Wikimedia download staging now uses the destination image directory instead of system temp, preventing temp-path permission failures in restricted Windows environments.

## 45. Test Harness Alignment
- Added `pytest.ini` so default `pytest` runs:
  - skip archived `release/` trees during collection;
  - disable `cacheprovider` to avoid environment-specific cache temp warnings.
- `pytest>=8.0.0` is now listed in `requirements.txt`, so a fresh install can run both `python -m pytest` and the existing unittest modules.
- Test temporary artifacts now also live under `ppt_agent/artifacts/test_tmp`, keeping test/debug output aligned with the same artifact-root rule used by normal runs.
- `pytesseract>=0.3.13` is now listed in `requirements.txt`, and the local machine uses `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe` for the system OCR binary.

## 46. Presentation Quality Layer Upgrade
- Planning prompt now explicitly enforces:
  - specific, claim-oriented slide titles;
  - takeaway-style core messages rather than topic labels;
  - less repetitive framing across adjacent slides;
  - more metric/baseline-aware experiment captions and rationales.
- Targeted repair prompt now optimizes repaired slides for presentation quality in addition to evidence/legality recovery.
- Rendering now consumes `divider_image_path` on module-divider slides and adds stronger slide-level hierarchy through panel cards without visible stage chips.
- Text rendering now applies frame margins and paragraph spacing, improving readability under dense content.

## 47. Lightweight Post-Generation Polish Pass
- Added a deterministic `polish_plan_content(...)` stage after `ppt_repair.normalize_plan(...)` / targeted repairs and before `assign_images(...)`.
- This stage improves wording without another LLM round trip:
  - generic titles are upgraded from slide takeaway text;
  - `core_message` is compressed toward a single clear claim sentence;
  - bullets are deduplicated/compressed and kept within the expected 4-item layout budget;
  - adjacent titles are checked for repetition and diversified when possible.

## 48. Paper-PDF Image Source
- Input validation logic no longer requires `--image-dir`.
- Runtime now first extracts candidate images from embedded image objects inside the input paper PDFs.
- Optional reference-PPTX path discovery is retained only as a secondary source:
  - explicit via `--reference-ppts`;
  - implicit via auto-discovery of `.pptx` files next to paper inputs when `--image-dir` is empty.
- Runtime now merges PDF-extracted images with local image-directory assets, and then optionally with PPTX-extracted assets, before retrieval/ranking.
- If the merged pool is empty, the run can continue and fall back to web-image fetching or auto-generated figures instead of failing at image-loading time.
- Extraction now uses a hard-filter + soft-score path before retrieval:
  - obvious low-value assets such as tiny icons / pure fragments are still dropped;
  - black/white diagrams, tables, elongated pipelines, or text-heavy algorithm blocks are usually demoted instead of hard-killed.
- Extracted assets now also carry source/quality priors:
  - `source_kind` identifies local-dir vs paper-PDF vs optional PPTX/web/generated origins;
  - `quality_score` estimates whether the asset is likely large/usable enough for a good final slide;
  - `metadata_confidence` tracks how trustworthy caption / figure-id / section inference is.
- Retrieval/ranking now uses these priors so PPT image assignment better balances semantic match, final visual quality, and metadata reliability.
- Metadata fallback is now more conservative:
  - weak figure-mention snippets do not automatically overwrite stronger sidecar/file-derived captions;
  - invalid numeric/noisy section titles are rejected instead of being written into `source_section`;
  - sentence-like body fragments with too many stopwords / punctuation are also rejected as fake section headings.
- Rendered PDF fallback metadata is intentionally capped below embedded-image metadata:
  - `rendered_main_crop` and `rendered_region` candidates can still carry page-level `figure_id` / section hints;
  - but their `metadata_confidence` ceiling stays lower than embedded figures so page-level fallback labels do not dominate ranking unfairly.
- Candidate collection also performs approximate duplicate suppression:
  - raw-SHA1 dedup still removes exact duplicates;
  - perceptual hashes group near-duplicate embedded/rendered/local variants;
  - duplicate resolution prefers stronger source priority, better quality, richer metadata, and more complete figure coverage.

## 49. `ppt_agent.py` / `ppt_pipeline.py` Responsibility Split
- The old monolithic `ppt_agent.py` responsibilities were split:
  - `ppt_pipeline.py` now owns orchestration:
    - input validation,
    - paper/image acquisition,
    - LLM planning,
    - repair/review loop,
    - image assignment,
    - manifest/run artifacts.
  - `ppt_agent.py` now owns rendering only:
    - plan-json loading for render-only runs,
    - argument normalization for render-only runs,
    - basic plan-shape validation before rendering,
    - delegation into `ppt_pipeline.render_ppt(...)`.
- This decoupling allows render-only reuse without pulling in the planning/review pipeline.
- `ppt_agent.py` should remain a thin wrapper so render-only output cannot drift from the main renderer.
- The render-only wrapper should reject malformed nested module/slide structures before entering `render_ppt(...)`.
- Placeholder detection should match normal UTF-8 Chinese placeholder text such as `自动补齐页`, not mojibake-only literals.
- Active zh-CN repair helpers should also stay in normal UTF-8 text so `image_part_mapping` and figure-grounded bullet strengthening do not reintroduce mojibake into plans.
- `repair_report` should distinguish truly missing mappings (`image_part_mapping_auto_filled`) from non-empty mappings that were rewritten (`image_part_mapping_rewritten`).
- Render-only should also reuse the same output-name normalization rules as the full pipeline so `--output deck` resolves to `deck.pptx` in both entries.

## 50. Usage Documentation Alignment
- Usage docs now align with the new responsibility split:
  - `ppt_pipeline.py` is the default command for end-to-end generation;
  - `ppt_agent.py` is documented only for render-only usage with `--plan-json`.
- Default quick-start commands now assume paper-only input with automatic PDF image extraction.
- Optional `--image-dir` and `--reference-ppts` are documented as additive image sources rather than required inputs.
- Same-directory `.pptx` files are no longer auto-discovered; `--reference-ppts` is opt-in only.

## 51. Current-Paper Image Gating
- Added a current-paper gating stage before assignment when PDF-extracted images are available.
- The pipeline now builds aliases from the active paper names/stems and drops `local_dir` images that do not align with those aliases.
- This reduces the risk that a generic or mixed material library contributes images from a different paper into the current deck.
- `reference_ppt_extract` assets are also treated as secondary evidence and now score below current-paper PDF extracts by default.

## 52. Figure-Id-Aware Experiment Ranking
- Experiment/table slide ranking is now more conservative:
  - unlabeled local assets (`source_paper` empty) are demoted;
  - candidates without `figure_id` are demoted for experiment/table-oriented slides;
  - when slide text explicitly mentions `Figure/Table`, missing-`figure_id` candidates are demoted again.
- This improves end-to-end PPT quality by reducing “looks similar but is not the cited figure” image picks.

## 53. Artifact Root Consolidation
- Legacy run artifacts previously stored under repository-root `artifacts/` were migrated into `ppt_agent/artifacts/`.
- The effective artifact root for `ppt_agent` is now only `<ppt_agent>/artifacts`.
- Operationally, users should no longer inspect or rely on a repository-root `artifacts/` directory.

## 54. Dense-Slide Layout Tightening
- Content-slide rendering now truncates very long titles earlier and gives the title box extra height before export.
- Module C / experiment slides now use tighter text budgets:
  - fewer rendered bullets,
  - lower per-bullet character limits,
  - shorter `core_message`, `innovation_detail`, `data_structure_explanation`, and `experiment_conclusion`.
- Image-slide metadata chips are positioned above the figure region instead of overlapping the image canvas.
- Right-column caption / rationale / mapping boxes use tighter vertical and character budgets so dense image slides can pass hard-rule artifact checks cleanly.

## 55. Vector-PDF Page Render Fallback
- `extract_images_from_papers(...)` still prefers true embedded bitmap extraction via `pypdf`.
- On Windows, when a paper page has no extractable bitmap but strongly looks like a figure/table page:
  - many `/Form` XObjects, or
  - explicit `Table N`, or
  - explicit `Figure N` plus experiment-style metric cues, or
  - caption hints plus high page drawing/path complexity,
  the pipeline now renders that PDF page via the built-in Windows PDF renderer, crops the main figure/table region, and then adds the cropped PNG to the `paper_pdf_extract` pool.
- For wide/tall rendered figure pages, the pipeline can also derive a small number of deterministic sub-region crops so one paper page can supply multiple real figure candidates without inventing new imagery.
- The rendered main crop now remains in the candidate pool together with derived regions; sub-regions are secondary candidates unless later duplicate/ranking logic decides a dominant region should win.
- If derived regions exist and the rendered main crop still looks like a page fragment (high text/paragraph risk, tall page-like aspect, and near-full coverage), the main crop is now removed before candidate-pool ranking so paper snippets do not dominate slide images.
- This is specifically meant to recover experiment charts/tables from vector-heavy papers where `page.images` is empty, without pushing a whole-page screenshot directly into slide assignment.
- Assignment now also treats high-fragment rendered main crops as unreliable capacity:
  - if the remaining unique pool is numerically large enough but too many of those images are page-like rendered mains,
  - the runtime proactively generates deterministic canvas figures (and then LLM fallback figures if still needed) instead of forcing those page fragments onto later image-required slides.

## 56. Implicit Narrative Flow
- Explicit `sigmod_stage` labels are no longer part of the active plan schema, retrieval text, review summary, or rendered slides.
- Narrative flow is now enforced implicitly through:
  - fixed module order,
  - per-module slide ordering,
  - prompt constraints on coherent deck progression.
- This keeps the same overall presentation structure while removing visible stage-label noise from the final deck.

## 57. Localized Cover Title
- In zh output mode, the rendered cover slide no longer blindly uses the CLI `--title` when it is English-only.
- The renderer now prefers the plan's Chinese `deck_subtitle` as the cover main title, while still keeping the original runtime title for run metadata only.
- This prevents render-review language-consistency failures caused by English-only CLI titles such as `DRFANNS Review Check`.

## 58. Explicit Image-Mapping Repair
- `ppt_repair.py` now treats placeholder mapping text such as `please refine` / `corresponding figure region` as invalid repair output.
- When a slide still needs image evidence, repair now rewrites mapping into concrete region-to-claim statements derived from the slide bullets.
- This prevents plan-review failures caused by auto-filled but non-actionable `image_part_mapping` content.

## 59. Plan Summary Image-Evidence Reporting
- `summarize_plan_for_eval(...)` now emits:
  - per-slide `image_asset=<basename>`;
  - deck-level `assigned_image_assets=[...]`;
  - deck-level `duplicate_assigned_images=[...]`.
- Plan-review should only treat image duplication as critical when duplication is explicitly reported in that summary, not inferred from textual similarity alone.

## 60. Image-Slide Text Enrichment
- Planning guidance for `use_image=true` now explicitly requires at least two bullets that describe visible figure evidence such as trends, baselines, axes, legends, or mapped regions.
- The planning prompt now also biases image slides toward a stable bullet structure:
  - comparison bullet,
  - trend bullet,
  - local visual-evidence bullet tied to a concrete sub-figure / curve / bar / axis / legend region,
  - takeaway bullet when space allows.
- `ppt_repair.normalize_plan(...)` and targeted repair now strengthen weak image slides by synthesizing extra figure-grounded bullets from:
  - `image_caption`,
  - `image_rationale`,
  - `image_part_mapping`.
- Rendering keeps more visible explanatory text on image slides so the audience can understand why the selected figure supports the slide claim without relying only on speaker notes.

## 61. Text-Only Visual Variety
- Image shortage no longer means a plain text page by default.
- Text-only slides now render a right-side explanatory visual for balance and pacing.
- That visual rotates across multiple deterministic variants rather than repeating a single sketch, reducing monotony without fabricating paper figures.

## 62. Targeted Repair State Cleanup
- `ppt_repair.merge_targeted_slide_repairs(...)` now treats targeted repair as a state transition, not a blind overlay.
- If a repaired slide ends with `use_image=false`, inherited image-assignment fields such as `image_path`, `vector_spec_path`, `image_retrieval_meta`, and `image_part_mapping` are cleared instead of being copied from the previous slide state.
- `ppt_review.summarize_plan_for_eval(...)` now counts assigned image assets only when the final slide state still has `use_image=true`, so stale plan data cannot pollute duplicate-image reporting.

## 63. Targeted Repair Telemetry Parity
- Targeted repair no longer records only `targeted_llm_repair_applied` at the deck level.
- The merge path now preserves detailed `content_repairs` semantics alongside the targeted marker, including:
  - image-part mapping auto-fill / rewrite,
  - fallback caption / rationale fill,
  - image-grounded bullet strengthening,
  - module-C forced-image enforcement when applicable.
- This keeps targeted repair telemetry comparable to normal normalize-path repair telemetry during audit and regression review.

## 64. Targeted Repair High-Risk Semantics
- Targeted repair must not force `repair_summary["high_risk"]=false` after adding multiple merged repair actions.
- The merge path now recomputes high-risk state from the merged legality/content repair reasons and mirrors that state back into `repair_report["high_risk_auto_repair_slides"]`.
- This keeps targeted-repair audits aligned with the same repair-heavy heuristics used in the normal normalize path.
- Deck-level targeted high-risk `reasons` must include inherited legality repairs as well as merged content-repair actions; otherwise the slide can remain high-risk without an explainable deck-level cause.
- Inherited legality reasons must also be recomputed against the targeted edit itself; if a targeted repair explicitly fixes a previously auto-filled legality field such as title, that stale legality reason must be removed from both slide-level and deck-level telemetry.
- This legality recomputation also applies to list-shape legality repairs such as `image_query_not_list_replaced` and `image_part_mapping_not_list_replaced`.
- Prior `repair_summary["high_risk"]` alone is not a standing reason to keep a slide high-risk after targeted repair; the downgraded state must be derived from the still-active merged legality/content reasons.
- The same targeted cleanup must also apply to inherited content-repair reasons that can later become obsolete, especially fallback/autofill reasons for `image_caption`, `image_rationale`, and `image_part_mapping`.
- Otherwise stale inherited content reasons can keep `len(content_repairs) >= 2` and block a valid high-risk downgrade after the targeted edit actually fixes the slide.
- That cleanup must be based on the final merged slide state, not only on whether the latest targeted edit explicitly re-sends those fields; otherwise later unrelated targeted edits can keep stale inherited content reasons alive indefinitely.
- The same final-state rule also applies to inherited image-shape legality reasons: when targeted repair intentionally switches a slide to `use_image=false`, image-query / image-mapping list-shape legality issues must be cleared because those fields are no longer part of the final slide state.

## 65. Constrained Real-Image Budget and Figure-ID Reconciliation
- `assign_images(...)` now emits deck-level image-budget telemetry beyond raw assignment counts:
  - `total_content_slides`
  - `text_only_content_slides_after_policy`
  - `real_image_budget_constrained`
- This keeps plan-review from misclassifying evidence-preserving decks as policy failures when the paper simply does not provide enough real figure assets to cover most content slides.
- Plan-review still prefers image-rich decks, but the normal `<=3` text-only heuristic is now a soft target whenever `real_image_budget_constrained=true`.
- During image assignment, stale figure/table numbering inside `image_caption` is reconciled against the final assigned asset `image_retrieval_meta.figure_id`.
- This keeps hard-rule review aligned with the actual retrieved evidence and prevents caption/metadata drift after image reassignment.
- Cover-slide decorative shapes must also stay fully within slide bounds; purely decorative off-canvas shapes are no longer allowed because hard-rule review treats them as rendering defects.

## 66. Hard-Rule Blocking Semantics and Metadata Backfill
- `ppt_review.evaluate_hard_rule_review(...)` now distinguishes blocking hard-rule defects from softer warnings.
- Blocking defects are: slide-count mismatch, placeholder leakage, text/canvas overflow, any text/image overlap, caption-vs-retrieval `figure_id` mismatch, and experiment slides that fail to cite their resolved evidence id.
- Softer warnings such as title repetition or mild small-font findings still reduce score, but block only after their explicit thresholds are reached.
- Text/image overlap is now penalized at most once per slide, so the hard-rule score matches the deduplicated issue list.
- `build_image_asset(...)` now backfills missing `source_paper` / `source_section` / `caption` fields independently from paper context instead of requiring all three to be absent at once.

## 67. Artifacts-Only Output Policy
- `ppt_agent` now treats `E:\workspacegentdemogent1rtifacts` as the only valid root for generated output.
- Full-pipeline `--artifact-root` must stay within that root; paths outside it are rejected before run-directory creation.
- Render-only output follows the same rule:
  - relative `--output` values are written under `ppt_agent/artifacts/render_only/`;
  - absolute output paths are allowed only if they already stay within `ppt_agent/artifacts`.
- Test/debug temporary files also use `ppt_agent/artifacts/test_tmp` instead of non-artifact temp directories.

## 68. Artifact Path Validation Hardening
- `main()` now validates `--artifact-root` immediately after CLI numeric validation and before provider selection / API key lookup / model discovery, so invalid output roots fail without interactive or remote side effects.
- Render-only path enforcement now uses real path containment via `validate_artifact_root_path(...)` instead of string-prefix checks; sibling paths such as `ppt_agent/artifacts_bad/...` are rejected correctly for both output and cache directories.
- Relative render-only `--image-cache-dir` values now resolve under `ppt_agent/artifacts/...`, aligning cache behavior with the existing relative `--output -> ppt_agent/artifacts/render_only/` rule.
- Relative full-pipeline `--artifact-root` values now resolve under `ppt_agent/artifacts/...`, aligning pipeline behavior with the artifacts-only rule instead of the caller's current working directory.
- Render-only path validation now stays side-effect free until both output and cache paths are accepted; output directories are created only after `--image-cache-dir` also passes artifacts validation.
- `validate_artifact_root_path(...)` now first accepts repo-relative paths that already point inside `ppt_agent/artifacts`, then falls back to interpreting other relative values under `ppt_agent/artifacts/...`.
- Artifact-path regressions were moved fully under `ppt_agent/artifacts/test_tmp/...` so verification no longer mutates shared render-only or normal-run artifact locations.
- `assign_images(...)` no longer immediately downgrades non-Module-C weak-match slides during the real-image prepass; it first treats them as fallback-image candidates and allocates canvas / LLM fallback capacity before any final weak-match downgrade.
- `polish_plan_content(...)` now applies lightweight zh term localization using real UTF-8 Chinese replacements rather than placeholder `?` text, plus a tighter Module B data-structure compression pass so architecture/mechanism slides are less likely to fail plan-review on long `data_structure_explanation` fields.
- `canvas_draw.py` must keep zh keyword matching and fallback canvas labels in normal UTF-8 Chinese; otherwise zh fallback figures regress into mojibake and layout/type inference drifts.

