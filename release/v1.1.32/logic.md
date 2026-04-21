# agent1 Logic Documentation

## 1. Goal
`agent1/ppt_agent.py` builds a research-presentation PPT from paper + image assets, then runs an LLM quality loop:
1. Generate slide content with LLM (Gemini/DeepSeek/Kimi, OpenAI-compatible endpoints).
2. Match slide text to image assets.
3. Render PPT.
4. Evaluate quality with LLM.
5. If not passed, regenerate with improvement feedback.
6. Stop when evaluation passes or reaches user-configured max attempts (`--max-regen`).

---

## 2. End-to-End Runtime Flow

### 2.1 Input and setup
1. `parse_args()` parses CLI arguments.
2. `main()` validates input paths (`--paper(s)`, `--image-dir(s)`).
3. `get_api_key()` gets API key:
   - list all non-empty env vars matching `API_KEY`/`APIKEY`
   - let user choose env key name by index
   - if skipped or invalid, allow runtime manual key input
   - finally fallback to `--api-key`
4. `read_paper()` loads paper text (`.pdf/.md/.txt`).
5. `collect_images()` loads image files and tokenizes names for matching.
6. Optional web supplement:
   - when `--allow-web-images` is enabled, `fetch_wikimedia_images(...)` downloads related images and extends image pool.
7. If unique images are still insufficient:
   - `image_create.py` starts generated-image pipeline to satisfy assignment capacity.
8. For each auto-generated image:
   - `image_evaluation.py` performs LLM quality evaluation;
   - `image_improve.py` produces improvement instructions;
   - `image_create.py` regenerates image by improvement prompt;
   - stop on pass or max `--image-max-regen` attempts per image (default 5).
9. Evaluation API compatibility:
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
   - enforces SIGMOD-style stage progression (`sigmod_stage`) in slide planning.
   - if this is not first attempt, injects previous improvement feedback.
2. `normalize_plan(...)`
   - validates schema and module order/counts with fault-tolerant repair.
   - auto-fills sparse bullets and auto-pads under-filled modules to expected slide counts.
   - supports per-slide `use_image` flag (true/false), so not every slide must contain a figure.
   - enforces module C as experiment-only slides (`use_image=true` + experiment conclusion text).
3. `assign_images(...)`
  - assigns best image per slide by token overlap scoring only when `use_image=true`.
  - if best match score is too weak, downgrades slide to text-only mode to avoid figure-text mismatch.
  - enforces global image-coverage cap: non-divider no-image slides must be <=3.
  - prefers using image-folder assets and figure/table-related token matches.
4. `render_ppt(...)`
   - writes `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_stem>.attemptN.pptx`.
   - uses rigid left-text/right-image safe zones to avoid text being blocked by images.
  - uses adaptive image contain-fit layout to avoid figure deformation.
  - SIGMOD stage markers are not rendered on final slides.
  - title/module-divider pages are rendered without images.
  - text-only content slides may add lightweight vector sketches to support explanations.
5. `summarize_plan_for_eval(...)`
   - creates compact text summary for quality review, including layout-risk diagnostics.
6. `evaluate_ppt_quality(...)`
   - LLM returns `passed/score/issues/suggestions/summary`.
   - includes language-consistency check against requested target language.
   - includes visual-aesthetics/layout scoring (overlap risk, spacing, readability).
7. Save per-attempt evaluation file:
   - `E:\\workspace\\agentdemo\\agent1\\output\\json\<output_stem>.eval_attemptN.json`.
8. Decision:
   - pass -> copy current attempt to final `--output`, stop.
   - max attempts reached -> copy last attempt to final `--output`, stop.
   - else -> build feedback from issues/suggestions and continue.

---

## 3. Functional Layers

### 3.1 Input/data layer
- `read_paper(path)`
- `collect_images(images_dir)`
- `fetch_wikimedia_images(queries, output_dir, max_images, timeout_sec)`
- `evaluate_generated_image_quality(...)` (from `agent1/image_evaluation.py`)
- `generate_images_with_quality_loop(...)` (from `agent1/image_create.py`)
- `suggest_image_improvements(...)` (from `agent1/image_improve.py`)
- `get_api_key(cli_key)`
- `distribute_counts(total_slides)`

### 3.2 LLM generation/review layer
- `call_llm_json(...)`
  - includes transient-failure retry with exponential backoff for 429/5xx/timeout/connection errors.
- `build_plan_with_llm(...)`
- `is_zh_language(...)` / `target_language_name(...)` / `ui_labels(...)`
- `sigmod_flow_roadmap(...)` / `sigmod_module_stages(...)` / `sigmod_stage_for_slide(...)`
- `estimate_layout_risk(slide)` (layout density/overflow risk checks)
- `summarize_plan_for_eval(plan)`
- `evaluate_ppt_quality(...)`

### 3.3 Validation and matching layer
- `normalize_plan(raw, total_slides, language)`
- `assign_images(plan, images, ..., image_max_regen)`
- `match_score(text, tokens)`

### 3.4 Rendering/output layer
- `render_ppt(args, plan, output_path)`
- `add_footer(..., language)`
- `add_picture_contain(...)`
- `add_text_explain_sketch(...)`
- `style_text(...)`
- `truncate_text(...)` / `set_shape_text(...)` / `bullet_lines(...)`

### 3.5 Orchestration layer
- `main()`

---

## 4. Class Diagram

```mermaid
classDiagram
    class PaperDoc {
      +Path path
      +str text
    }

    class ImageAsset {
      +Path path
      +List~str~ tokens
    }

    class Namespace {
      <<argparse>>
      +str title
      +List~str~ papers
      +str images_dir
      +str output
      +str api_key
      +str model
      +str base_url
      +str language
      +int total_slides
      +int max_regen
      +int image_max_regen
      +int llm_max_retries
      +int llm_timeout_sec
      +str footer_text
      +str font_cn
      +str font_en
    }

    Namespace --> PaperDoc : read_paper()
    Namespace --> ImageAsset : collect_images()
```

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
  - holds image path + filename tokens.
- Why it exists:
  - enables deterministic text-image matching in `assign_images()`.
- Fields:
  - `path`: image file path.
  - `tokens`: tokenized file stem (used for overlap scoring).
- Produced by:
  - `collect_images()`.
- Consumed by:
  - `build_plan_with_llm()` (image name candidate list in prompt),
  - `assign_images()` (final slide-image assignment).
- Matching behavior:
  - each slide is scored against all available image tokens;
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
  - `image_max_regen` is user-defined and must be `>=1` (default 5).
  - `llm_max_retries >= 1`, `llm_timeout_sec >= 30`.

---

## 5.4 Function-Level Logic (Detailed)

### A. Input and preprocessing
- `parse_args()`
  - defines CLI contract and aliases:
    - `--papers/--paper`
    - `--images-dir/--image-dir`
  - model note:
    - `--model` may be provided by CLI; otherwise selected interactively at runtime from provider list
    - `--base-url` may be provided by CLI; otherwise resolved from selected provider default
  - defines quality-loop control: `--max-regen` and `--image-max-regen`.
  - defines LLM request robustness control: `--llm-max-retries`, `--llm-timeout-sec`.
- `get_api_key(cli_key)`
  - selection flow:
    - discover env keys by name pattern `API_KEY`/`APIKEY`;
    - user selects one key name;
    - fallback to runtime input;
    - fallback to `--api-key`.
  - fails fast if all are empty.
- `read_paper(path)`
  - supports `.pdf` via `pypdf`, `.md/.txt` via text read.
- `collect_images(images_dir)`
  - recursively discovers image assets;
  - builds token list for each filename.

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
  - retry/timeout are CLI-configurable via `--llm-max-retries` and `--llm-timeout-sec`.

### C. Validation and enrichment
- `normalize_plan(raw, total_slides, language)`
  - enforces module presence/order and minimum bullet quality;
  - auto-completes sparse bullets to minimum count;
  - auto-pads missing slides when LLM under-generates a module;
  - normalizes optional `use_image` per slide.
  - enforces experiment constraints for module C (`experiment_conclusion`, mandatory figure usage).
  - normalizes `sigmod_stage` per slide (fallback from module-position mapping).
  - validates/normalizes `image_part_mapping`;
  - applies language-aware fallback text (zh/en) for missing fields;
  - truncates long fields to reduce layout overflow risk.
  - trims over-generated slides to exact module counts.
- `assign_images(plan, images, ..., image_max_regen)`
  - computes text-token overlap;
  - assigns divider image + content images;
  - enforces `<=3` no-image slides (excluding title/divider pages);
  - keeps remaining slides in image mode even when match score is weak (pick best available).
  - enforces global uniqueness: each image is used at most once across content slides.
  - when unique image pool is insufficient, calls decoupled image pipeline modules for generation/evaluation/improvement.
  - each generated image can be regenerated up to `--image-max-regen` attempts (default 5).
  - divider-image assignment does not consume the content-slide image pool.
  - for module C slides, keeps image usage mandatory and always assigns the best available figure.

### D. Rendering
- `render_ppt(args, plan, output_path)`
  - creates 16:9 deck;
  - renders title, module divider, content pages;
  - localizes rendering labels (module/innovation/data-structure/figure/page) based on language;
  - uses strict two-column geometry and fixed box heights to avoid text-image overlap;
  - auto-switches to full-width text layout when a slide is text-only (`use_image=false` or no matched image);
  - for some text-only slides, allocates right-side area to vector sketches that summarize bullet flow.
  - fits images proportionally inside target boxes (`contain-fit + center`) to prevent distortion.
  - renders dedicated experiment-conclusion text box on module C slides.
  - limits bullet count and line length to keep visual balance.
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
- `evaluate_ppt_quality(...)`
  - reviewer prompt returns:
    - `passed`,
    - `score`,
    - `issues`,
    - `suggestions`.
  - checks language consistency as an explicit review criterion.
  - treats layout aesthetics and overlap risk as pass/fail-critical dimensions.
  - checks deck-level logic continuity and stricter image-text consistency.
  - checks SIGMOD flow fitness and vector-guidance usage quality.
  - checks module C experiment quality (image evidence + explicit conclusion).
  - checks image-coverage policy (`<=3` no-image non-divider slides).
  - checks image uniqueness (avoid same figure repeated on multiple content slides).
- `main()`
  - orchestrates the full loop:
    1) generate plan
    2) normalize + match
    3) render attempt PPT
    4) evaluate
    5) persist eval JSON
    6) either stop or regenerate with feedback

---

## 5.5 Error and Termination Semantics

- Hard-fail errors:
  - missing input files/dirs,
  - empty api key,
  - invalid slide count constraints.
- Soft iterative behavior:
  - low-quality generation does not immediately fail;
  - review issues are converted into next-round prompt feedback.
- Finalization:
  - pass: current attempt copied to final output.
  - max attempts reached: last attempt copied to final output.

---

## 6. Stop Conditions
- `passed == true` from `evaluate_ppt_quality()`, OR
- `attempt == max_regen` (user-configured in CLI).

---

## 7. Artifacts
- Final output: `--output`
- Final output path: `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_name>.pptx`
- Intermediate PPTs: `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_stem>.attemptN.pptx`
- Per-attempt review JSON: `E:\\workspace\\agentdemo\\agent1\\output\\json\<output_stem>.eval_attemptN.json`
- Per-auto-image evaluation JSON: `E:\\workspace\\agentdemo\\agent1\\output\\json\image_eval\<image_stem>.eval_attemptN.json`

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
    participant E as evaluate_ppt_quality()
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
        P->>F: write E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_stem>.attemptN.pptx
        M->>S: Build eval summary
        S-->>M: summary text
        M->>E: LLM quality evaluation
        E-->>M: passed/score/issues/suggestions
        M->>F: write E:\\workspace\\agentdemo\\agent1\\output\\json\<output_stem>.eval_attemptN.json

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

Run from `E:\workspace\agentdemo`:
Quick script:
`powershell -ExecutionPolicy Bypass -File .\agent1\quick.ps1`

```powershell
python .\agent1\ppt_agent.py `
  --title "Curator Paper Presentation" `
  --paper ".\agent1\fodder\curator.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output "curator_demo.pptx" `
    --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

Optional supplement when local image pool is not enough:

```powershell
python .\agent1\ppt_agent.py `
  --title "Curator Paper Presentation" `
  --paper ".\agent1\fodder\curator.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output "curator_demo_web.pptx" `
    --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --allow-web-images `
  --web-image-max 20 `
  --footer-text "Internal Use Only"
```




## 10. Path Migration Note (2026-03-07)
- Runtime artifact root moved to:
  - `E:\workspace\agentdemo\agent1\output`
- Project sample input root moved to:
  - `E:\workspace\agentdemo\agent1\fodder`
- Bug/session docs moved to:
  - `E:\workspace\agentdemo\agent1\bug.md`
  - `E:\workspace\agentdemo\agent1\bug_fix.md`
  - `E:\workspace\agentdemo\agent1\bug_log.md`
  - `E:\workspace\agentdemo\agent1\AGENTS.md`

## 11. Multi-Provider Runtime Selection (2026-03-07)
This section supersedes earlier Kimi-only runtime assumptions.

`main()` selection order:
1. `choose_provider(args.provider)`:
   - user selects `gemini` / `deepseek` / `kimi` (or CLI value)
2. `choose_model(provider, args.model)`:
   - user selects one model from built-in official-doc list of chosen provider (or CLI value)
3. `get_api_key(args.api_key, provider)`:
   - scans env keys matching `API_KEY`/`APIKEY`
   - provider-related key names are ranked first
   - user picks env key, else manual input, else `--api-key` fallback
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

## 12. Current Agent1 Execution Logic

This chapter summarizes the current end-to-end runtime behavior of `agent1/ppt_agent.py`.

### 12.1 Startup and Input Validation
1. Parse CLI args (`parse_args()`).
2. Validate paper paths (`--paper/--papers`) and image directory (`--image-dir/--images-dir`).
3. Validate numeric controls:
   - `--max-regen >= 1`
   - `--llm-max-retries >= 1`
   - `--llm-timeout-sec >= 30`
   - `--image-max-regen >= 1`

### 12.2 Provider, Model, and API Key Selection
1. Provider selection:
   - user chooses `gemini` / `deepseek` / `kimi` (`choose_provider(...)`), unless `--provider` is provided.
2. Model selection:
   - user chooses model from built-in provider model list (`choose_model(...)`), unless `--model` is provided.
3. Base URL selection:
   - if `--base-url` is empty, code uses provider default from `PROVIDER_SPECS`.
4. API key selection:
   - `get_api_key(..., provider)` lists env vars matching `API_KEY`/`APIKEY`;
   - provider-related env keys are ranked first;
   - user picks env key by index;
   - fallback: manual input -> `--api-key`.

### 12.3 Data Preparation
1. Read papers into `PaperDoc` objects (`read_paper(...)`).
2. Build `paper_context` for image generation/evaluation helpers.
3. Collect local image assets (`collect_images(...)`).
4. Optional web image supplement:
   - if `--allow-web-images`, download from Wikimedia (`fetch_wikimedia_images(...)`) and merge into image pool.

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
   - `E:\\workspace\\agentdemo\\agent1\\output\\ppt\\<output_stem>.attemptN.pptx`
5. Summarize and evaluate quality (`summarize_plan_for_eval(...)`, `evaluate_ppt_quality(...)`).
6. Persist attempt evaluation JSON:
   - `E:\\workspace\\agentdemo\\agent1\\output\\json\\<output_stem>.eval_attemptN.json`

### 12.5 Termination and Final Output
1. If evaluation passed:
   - copy current attempt PPT to final output file.
2. If max attempts reached without pass:
   - copy last attempt PPT to final output file.
3. Otherwise:
   - convert issues/suggestions into feedback and continue next attempt.

### 12.6 Runtime Guarantees
- Output directories are fixed under `agent1/output`.
- LLM requests use retry + timeout controls.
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
- Added `test_web_image_fetch.py` for `fetch_wikimedia_images(...)`.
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
