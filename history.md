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
- Rebuilt `ppt_agent/ppt_agent.py` into a stable LLM-first pipeline.
- Added strict generation schema fields:
  - `innovation_detail`
  - `data_structure_explanation`
  - `image_part_mapping`
- Added quality loop:
  - generate -> evaluate -> regenerate with feedback
  - stop on pass or user-defined max retries (`--max-regen`).
- Added per-attempt artifacts:
  - `E:\\workspace\\agentdemo\\ppt_agent\\output\\ppt\<output_stem>.attemptN.pptx`
  - `E:\\workspace\\agentdemo\\ppt_agent\\output\\json\<output_stem>.eval_attemptN.json`
- Synced documentation to code:
  - updated `README.md`
  - added/updated `logic.md`
  - created `skill.md` and `skill_zh.md`.
- Standardized output directories:
  - PPT -> `E:\\workspace\\agentdemo\\ppt_agent\\output\\ppt`
  - Eval JSON -> `E:\\workspace\\agentdemo\\ppt_agent\\output\\json`
- Established release snapshot process:
  - created `ppt_agent/release/v1.0.0`
  - created/moved changelog to `ppt_agent/log.md`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `parse_args()`: supports `--papers/--paper`, `--images-dir/--image-dir`, `--max-regen`.
  - `build_plan_with_llm(...)`: enforces schema and prompt rules for innovation/data-structure/figure mapping.
  - `normalize_plan(...)`: validates and normalizes required fields.
  - `assign_images(...)`: text-token based image matching.
  - `summarize_plan_for_eval(...)`: summary for LLM review.
  - `evaluate_ppt_quality(...)`: LLM quality gate.
  - `main()`: iterative loop + retry control + per-attempt eval json persistence.
  - output routing:
    - attempt/final PPT files -> `E:\\workspace\\agentdemo\\ppt_agent\\output\\ppt`
    - eval JSON files -> `E:\\workspace\\agentdemo\\ppt_agent\\output\\json`
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - aligned run examples to real project inputs (`ppt_agent/fodder/curator.pdf`, `ppt_agent/fodder/image`).
  - aligned argument docs with code.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - runtime logic, class responsibilities, class diagram, sequence diagram.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - release-process changelog with historical reconstructed entries.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.0.0/*`
  - baseline snapshot files.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - direct LLM instruction pack (English).
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - direct LLM instruction pack (Chinese).

---

## DIALOG-002 (2026-03-03)

### 1) Current Goal
- Finalize output-path policy so generated artifacts are stored in fixed directories:
  - PPT -> `E:\\workspace\\agentdemo\\ppt_agent\\output\\ppt`
  - Evaluation JSON -> `E:\\workspace\\agentdemo\\ppt_agent\\output\\json`
- Sync this change across all documentation files.

### 2) Completed Key Steps
- Updated code to enforce fixed output directories for both final/attempt PPT files and eval JSON files.
- Ensured output directories are auto-created when missing.
- Rewrote/updated markdown docs to align with new output-path behavior:
  - `README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`, `history.md`.
- Created release snapshot `v1.1.0` and logged corresponding changes.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - Added output dir constants:
    - `OUTPUT_PPT_DIR`
    - `OUTPUT_JSON_DIR`
  - `main()`:
    - resolve `--output` as output file name
    - route final/attempt PPT to `output/ppt`
    - route eval JSON to `output/json`
    - ensure both directories exist
  - unchanged quality loop behavior: generate -> evaluate -> regenerate.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - rewritten; now explicitly documents fixed output directories and artifact naming.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - updated runtime flow and artifacts section to fixed output directories.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - added output directory slots and persistence targets.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synchronized Chinese template with same output directory policy.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - added `v1.1.0` entry matching this change set.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.0/*`
  - snapshot for this round of modifications.

---

## DIALOG-003 (2026-03-03)

### 1) Current Goal
- Fix language consistency bug: when `--language zh-CN` is set, generated/output PPT still appears in English.
- Sync this fix across markdown documentation files in the same round.

### 2) Completed Key Steps
- Added language helper functions in `ppt_agent.py`:
  - `is_zh_language(...)`
  - `target_language_name(...)`
  - `ui_labels(...)`
- Strengthened generation prompt constraints in `build_plan_with_llm(...)`:
  - enforce all human-facing content in target language (e.g., `zh-CN`).
- Extended quality review in `evaluate_ppt_quality(...)`:
  - added language consistency criterion and target language context.
- Localized rendering labels in `render_ppt(...)` and footer:
  - module label, innovation/detail labels, figure labels, page number label.
- Updated plan normalization fallback text to be language-aware via `normalize_plan(..., language)`.
- Synced docs: `ppt_agent/AGENTS.md`, `history.md`, `log.md`, `logic.md`, `README.md`, `skill.md`, `skill_zh.md`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - new language utility helpers
  - `build_plan_with_llm(...)`: explicit target-language constraints
  - `normalize_plan(raw, total_slides, language)`: localized fallback text
  - `evaluate_ppt_quality(..., language)`: language-consistency review criterion
  - `add_footer(..., language)` and `render_ppt(...)`: localized UI labels for zh/en
  - `main()`: pass `language` into normalize/evaluate calls
- `/E:/workspace/agentdemo/ppt_agent/AGENTS.md`
  - added permanent rule: code changes must sync related md files in same turn
- `/E:/workspace/agentdemo/ppt_agent/*.md`
  - documentation synchronized to this language-fix behavior

---

## DIALOG-004 (2026-03-03)

### 1) Current Goal
- Improve PPT rendering so text is not blocked by images.
- Make LLM scoring emphasize PPT visual aesthetics, not only content quality.

### 2) Completed Key Steps
- Implemented anti-overlap rendering strategy in `ppt_agent.py`:
  - strict left-text/right-image safe zones on content slides
  - capped text lengths and bullet density to reduce overflow risk
  - unified wrapped text rendering helper for stable text boxes.
- Added layout-risk diagnostics in evaluation summary:
  - `layout_risk` tags for long title/core/bullets/caption/rationale/mapping.
- Upgraded reviewer criteria in `evaluate_ppt_quality(...)`:
  - explicit aesthetics requirements (overlap risk, spacing, hierarchy, readability)
  - pass rule now treats layout/aesthetic critical issues as blocking.
- Synced all docs for this change: `README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added helpers:
    - `truncate_text(...)`
    - `set_shape_text(...)`
    - `bullet_lines(...)`
    - `estimate_layout_risk(...)`
  - `normalize_plan(...)`:
    - trims text lengths and limits bullets/mapping for layout safety
  - `summarize_plan_for_eval(...)`:
    - adds `layout_risk` diagnostics
  - `evaluate_ppt_quality(...)`:
    - adds visual aesthetics and overlap-risk criteria
    - pass rule includes layout aesthetics as critical gate
  - `render_ppt(...)`:
    - redesigned content page geometry to rigid two-column layout
    - text boxes constrained to left zone, figure/caption/rationale/mapping in right zone

---

## DIALOG-005 (2026-03-03)

### 1) Current Goal
- Switch agent default LLM model to `deepseek-v3.2-thinking`.

### 2) Completed Key Steps
- Updated CLI default model in code:
  - `--model` now defaults to `deepseek-v3.2-thinking`.
- Synced docs to match new default:
  - `README.md` run example and arg description
  - `logic.md` parse_args default-model note
  - `history.md` and `log.md` records

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `parse_args()`: `--model` default changed to `deepseek-v3.2-thinking`
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - sample command and args docs updated to new default model
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - function-level logic updated with default model note

---

## DIALOG-006 (2026-03-03)

### 1) Current Goal
- Improve API key resolution order for agent runtime.

### 2) Completed Key Steps
- Updated key resolution logic in `get_api_key(...)` with required priority:
  1. `DEEPSEEK_API_KEY`
  2. `GEMINI_API_KEY`
  3. runtime user input
  4. `--api-key` fallback
- Added non-sensitive auth source logs (without printing key values).
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `get_api_key(cli_key)` priority chain updated
  - `--api-key` help text updated to document fallback priority
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - API key priority section updated
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - input/setup and `get_api_key` behavior updated

---

## DIALOG-007 (2026-03-04)

### 1) Current Goal
- Fix runtime crash in plan normalization:
  - `ValueError: Module B slide count insufficient`.

### 2) Completed Key Steps
- Updated `normalize_plan(...)` to be fault-tolerant when LLM output is under-filled:
  - no longer drops a slide only because bullets are missing/insufficient;
  - auto-fills bullets to minimum required count;
  - auto-pads missing slides to module expected count.
- Kept existing truncation and layout-safe limits intact.
- Synced docs and release snapshot for this bugfix round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `normalize_plan(raw, total_slides, language)`:
    - repaired bullets normalization for sparse LLM output;
    - replaced hard-fail on `actual < expected` with deterministic auto-fill slides.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.5/*`
  - created pre-edit snapshot for this round.

---

## DIALOG-008 (2026-03-04)

### 1) Current Goal
- Improve agent quality:
  - slide-level image-text must align (text explains figure when figure is used),
  - image is optional per slide,
  - keep whole-deck logic coherent.

### 2) Completed Key Steps
- Added optional per-slide image switch in normalization (`use_image`).
- Improved image assignment:
  - only assign image when `use_image=true`;
  - if text-image token match is weak, auto-fallback to text-only slide.
  - module divider image no longer consumes content-slide image quota.
- Strengthened generation and review prompts:
  - explicit image-text alignment rule,
  - explicit deck-level logic continuity requirement,
  - explicit rule that not every slide must have an image.
- Updated rendering:
  - image slides keep left-text/right-image layout;
  - text-only slides switch to full-width text layout.
- Synced docs and release snapshot for this improvement round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `build_plan_with_llm(...)`: introduced `use_image` field and stricter image-text/logic rules.
  - `normalize_plan(...)`: normalized `use_image` and image fields for optional-image slides.
  - `assign_images(...)`: reliable-match gating; weak match downgrades to text-only.
  - `summarize_plan_for_eval(...)` / `evaluate_ppt_quality(...)`: stricter image-text + deck logic checks.
  - `render_ppt(...)`: text-only slides rendered without right-column figure block.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.6/*`
  - created snapshot for this round.

---

## DIALOG-009 (2026-03-04)

### 1) Current Goal
- Improve agent with:
  - appropriate vector graphics on each PPT page,
  - SIGMOD-style presentation flow for full-deck construction.

### 2) Completed Key Steps
- Upgraded narrative chain to explicit SIGMOD presentation flow.
- Added per-slide stage field `sigmod_stage` in generation/normalization fallback.
- Added vector rendering utilities:
  - roadmap vector strip for title and divider slides,
  - stage badge vector for content slides.
- Strengthened quality review dimensions:
  - SIGMOD flow fitness (stage continuity and deck progression),
  - vector-guidance usage quality.
- Synced docs and created release snapshot for this round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `CHAIN` updated to SIGMOD flow.
  - added SIGMOD helpers:
    - `sigmod_flow_roadmap(...)`
    - `sigmod_module_stages(...)`
    - `sigmod_stage_for_slide(...)`
  - added vector helpers:
    - `add_sigmod_roadmap_vector(...)`
    - `add_sigmod_stage_badge(...)`
  - `build_plan_with_llm(...)`: require `sigmod_stage` and SIGMOD progression constraints.
  - `normalize_plan(...)`: normalize/fallback `sigmod_stage`.
  - `render_ppt(...)`: render vector roadmap/badge on every page type.
  - `evaluate_ppt_quality(...)`: add SIGMOD-flow and vector-guidance checks.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.7/*`
  - snapshot for this round.

---

## DIALOG-010 (2026-03-04)

### 1) Current Goal
- Improve rendering behavior:
  - flexible image size and better layout,
  - no image deformation,
  - remove SIGMOD stage markers from slide visuals.

### 2) Completed Key Steps
- Added proportional image contain-fit helper in rendering:
  - compute image ratio vs target box ratio;
  - center image in box after scale;
  - fallback to width-only proportional insert when metadata read fails.
- Replaced fixed `add_picture(width,height)` calls with contain-fit insertions.
- Removed rendered SIGMOD stage marker elements from title/divider/content pages.
- Synced docs and created release snapshot for this round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `add_picture_contain(...)` for non-deforming image layout.
  - `render_ppt(...)` now uses contain-fit placement for divider/content images.
  - removed SIGMOD stage-marker rendering calls from page templates.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.8/*`
  - snapshot for this round.

---

## DIALOG-011 (2026-03-04)

### 1) Current Goal
- Improve slide composition:
  - no images on big-title pages,
  - add a few supportive sketches on text explanation slides.

### 2) Completed Key Steps
- Removed module-divider image rendering so big-title pages stay clean.
- Added text-explanation sketch renderer with lightweight vector nodes/arrows.
- Integrated sketch rendering into text-only content slides (applied moderately by slide index).
- Kept contain-fit image policy intact to avoid distortion.
- Synced docs and created release snapshot for this round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `add_text_explain_sketch(...)`.
  - `render_ppt(...)`:
    - removed divider-page image placement;
    - text-only slides can use right-side vector sketch panel.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.9/*`
  - snapshot for this round.

---

## DIALOG-012 (2026-03-04)

### 1) Current Goal
- Add a stronger experiment module:
  - include paper experiments in PPT module C,
  - every experiment slide must include an image,
  - text explanation must include experiment conclusion.

### 2) Completed Key Steps
- Added `experiment_conclusion` field into generation/normalization/rendering/evaluation flow.
- Enforced module C as experiment-only:
  - module C slides are forced to `use_image=true`;
  - module C auto-fallback text includes experiment conclusion placeholder when missing.
- Strengthened image assignment behavior for module C:
  - no weak-match downgrade to text-only for module C slides.
- Updated rendering for module C:
  - added dedicated experiment conclusion text box on each module C slide.
- Synced docs and created release snapshot for this round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `build_plan_with_llm(...)`: schema and rules include `experiment_conclusion` and module C experiment constraints.
  - `normalize_plan(...)`: enforces module C image usage and experiment conclusion.
  - `assign_images(...)`: keeps module C slide image mandatory.
  - `render_ppt(...)`: renders experiment conclusion field for module C slides.
  - `evaluate_ppt_quality(...)`: adds module C experiment quality checks.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.10/*`
  - snapshot for this round.

---

## DIALOG-013 (2026-03-04)

### 1) Current Goal
- Improve image policy:
  - except module/title pages, no-image slide count must be <= 3;
  - prioritize using image-folder and paper-related figures.

### 2) Completed Key Steps
- Added global image-coverage enforcement in assignment:
  - keeps at most 3 text-only (no-image) non-divider slides;
  - forces image usage for remaining content slides.
- Updated generation/review prompts with explicit coverage and preference policy.
- Retained module C hard constraints (experiment slide + mandatory image + experiment conclusion).
- Synced docs and created release snapshot for this round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `build_plan_with_llm(...)`: added no-image cap and figure-source preference rules.
  - `assign_images(...)`: enforces `<=3` no-image non-divider slides globally.
  - `evaluate_ppt_quality(...)`: added image-coverage policy checks.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.11/*`
  - snapshot for this round.

---

## DIALOG-014 (2026-03-05)

### 1) Current Goal
- Improve image sourcing/assignment:
  - every image in image folder should be used at most once,
  - allow online search for related supplementary images.

### 2) Completed Key Steps
- Enforced one-image-one-use policy in assignment (content slides).
- Added uniqueness-capacity check:
  - if required image slides exceed available unique images, raise clear error.
- Added optional web-image supplementation:
  - `--allow-web-images`
  - `--web-image-max`
  - fetch related images from Wikimedia Commons and merge into image pool.
- Updated generation/review prompts with uniqueness and source-preference policies.
- Synced docs and created release snapshot for this round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `fetch_wikimedia_images(...)` and helper `safe_stem(...)`.
  - `parse_args()` adds web-image flags.
  - `main()` supports optional online supplemental image download.
  - `assign_images(...)` enforces global image uniqueness across content slides.
  - generation/review prompts include uniqueness policy.
- `/E:/workspace/agentdemo/ppt_agent/requirements.txt`
  - added `requests` dependency for optional web image fetching.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.12/*`
  - snapshot for this round.

---

## DIALOG-015 (2026-03-05)

### 1) Current Goal
- Improve documentation:
  - change README model example to `deepseek-reasoner`,
  - align other docs with this model recommendation.

### 2) Completed Key Steps
- Updated README run example model to `deepseek-reasoner`.
- Updated README args/logic/skill docs to clarify:
  - docs recommended model is `deepseek-reasoner`;
  - current code default still remains `deepseek-v3.2-thinking`.
- Added synchronized doc notes and release snapshot for this docs-only round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - run example model switched to `deepseek-reasoner`;
  - args section now distinguishes recommended model vs code default.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - parse_args model note updated with recommendation/default distinction.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - model slot/API policy updated to recommended `deepseek-reasoner` with code-default note.
- `/E:/workspace/agentdemo/ppt_agent/release/v1.1.13/*`
  - snapshot for this round.

---

## DIALOG-016 (2026-03-05)

### 1) Current Goal
- Improve and align project documentation quality.
- Rewrite `README.md` section `Run (project sample data)` to be directly executable and clearer.

### 2) Completed Key Steps
- Rewrote `README.md` run section with:
  - pre-check checklist (paper/image path + API key),
  - local-image-only sample command,
  - optional web-image-supplement sample command,
  - explicit artifact output locations.
- Synced related docs with this run-guidance refresh:
  - `logic.md` added operator run sample section.
  - `skill.md` appended run-sample rewrite sync note.
  - `skill_zh.md` appended ASCII sync note for run-sample rewrite.
- Added versioned log entry for this documentation-only round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - rewrote `Run (project sample data)` with execution checklist and two run paths.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - added `Operator Run Sample (Project Data)` section with aligned commands.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for run-sample rewrite and output-path alignment.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for the same run-sample rewrite.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.14` documentation-only entry.

---

## DIALOG-017 (2026-03-05)

### 1) Current Goal
- Fix runtime failure:
  - `ValueError: Insufficient unique images: required=24, available=9`.
- Make image-shortage handling robust by using automatic fallback instead of aborting.

### 2) Completed Key Steps
- Updated `assign_images(...)` in `ppt_agent.py`:
  - when unique images are insufficient, no longer raises immediate hard error;
  - automatically generates placeholder images and appends them into image pool.
- Added new helper in `ppt_agent.py`:
  - `draw_placeholder_images(plan, output_dir, count)` using PIL drawing primitives.
- Kept optional web image flow unchanged:
  - if `--allow-web-images` is enabled, web images are still fetched first;
  - auto-draw acts as final fallback when capacity remains insufficient.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - imported `ImageDraw` from PIL.
  - added `draw_placeholder_images(...)`.
  - `assign_images(...)` now auto-fills image capacity gap before assignment continues.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - documented auto-draw fallback behavior and output folder.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - added function-level and flow-level notes for auto-draw fallback.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for image-capacity bugfix policy.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for same bugfix.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.15` release log entry.

---

## DIALOG-018 (2026-03-05)

### 1) Current Goal
- Add a quick run script under `ppt_agent` that contains commands from README section `Run (project sample data)`.

### 2) Completed Key Steps
- Created `ppt_agent/quick.ps1`.
- Added active local-image sample command and commented web-image supplement alternative.
- Synced docs to expose this entrypoint and keep records aligned.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/quick.ps1`
  - new quick-run PowerShell script aligned with README sample commands.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - added quick script invocation line in run section.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - added quick script invocation in operator sample section.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for quick script update.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for quick script update.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.16` release log entry.

---

## DIALOG-019 (2026-03-06)

### 1) Current Goal
- Improve agent with image quality control for generated images.
- Add `image_evaluation.py` and enforce per-image regenerate loop (max 10) based on LLM review.

### 2) Completed Key Steps
- Added new module `ppt_agent/image_evaluation.py`:
  - calls LLM with image + paper context + slide context;
  - returns structured JSON review (`passed/score/issues/suggestions/summary`).
- Upgraded placeholder image pipeline in `ppt_agent.py`:
  - after each auto-generated image, run LLM image evaluation;
  - if evaluation fails, regenerate image variant and re-evaluate;
  - stop on pass or max 10 attempts per image.
- Added per-image evaluation artifact persistence:
  - `E:\\workspace\\agentdemo\\ppt_agent\\output\\json\image_eval\<image_stem>.eval_attemptN.json`.
- Synced docs and release log for this behavior change.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/image_evaluation.py`
  - new image quality evaluation module using LLM multimodal request.
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - imported image evaluator and added `IMAGE_MAX_REGEN=10`.
  - `draw_placeholder_images(...)` now includes generate-evaluate-regenerate loop.
  - `assign_images(...)` now passes LLM and paper context into auto-draw + evaluation flow.
  - `main()` now builds shared `paper_context` and passes it into assignment stage.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - documented auto-generated image evaluation and new image-eval artifact path.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - synced runtime flow and artifacts with per-image quality loop.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended image evaluation sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.17` release log entry.

---

## DIALOG-020 (2026-03-06)

### 1) Current Goal
- Decouple image generation/evaluation/improvement from `ppt_agent.py`.
- Add `image_create.py` and `image_improve.py`, and keep per-image max regenerate count at 10.

### 2) Completed Key Steps
- Added `ppt_agent/image_create.py`:
  - handles generated-image orchestration loop:
    - create image -> evaluate -> improve -> recreate.
- Added `ppt_agent/image_improve.py`:
  - calls LLM to produce actionable image-improvement suggestions from evaluation feedback.
- Kept `ppt_agent/image_evaluation.py` as evaluation module and integrated with new decoupled pipeline.
- Refactored `ppt_agent/ppt_agent.py`:
  - removed in-file generated-image eval loop details;
  - now calls decoupled pipeline when unique image capacity is insufficient.
- Synced docs and release log entries for this decoupling round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/image_create.py`
  - new generated-image creation/recreation orchestration module.
- `/E:/workspace/agentdemo/ppt_agent/image_improve.py`
  - new LLM improvement suggestion module for generated images.
- `/E:/workspace/agentdemo/ppt_agent/image_evaluation.py`
  - retained as standalone quality-evaluation module used by creation pipeline.
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - assignment path now delegates generated-image lifecycle to `image_create.py`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - documented decoupled image pipeline modules.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - runtime flow updated to modular image pipeline.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended decoupling sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII decoupling sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.18` release log entry.

---

## DIALOG-021 (2026-03-06)

### 1) Current Goal
- Fix runtime bug in image evaluation:
  - `unknown variant image_url, expected text`.
- Ensure image-eval no longer hard-fails when endpoint/model does not accept multimodal chat payload format.

### 2) Completed Key Steps
- Updated `image_evaluation.py` request strategy:
  - primary path: `responses.create(...)` multimodal with `input_image`;
  - fallback path: text-only chat evaluation with local image metadata summary.
- Added local image metadata helper:
  - dimensions, mode, file size, average RGB for fallback context.
- Preserved JSON output contract and compatible fields (`passed/score/issues/suggestions/summary`).
- Synced docs and release log for this compatibility fix.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/image_evaluation.py`
  - fixed API-format compatibility and added robust fallback flow.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - documented multimodal-first + metadata-fallback behavior.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - synced evaluation compatibility behavior in runtime logic.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for API-format fix.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for same fix.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.19` release log entry.

---

## DIALOG-022 (2026-03-06)

### 1) Current Goal
- Switch agent runtime LLM to Kimi 2.5.
- Use Kimi API key from environment variable by priority.

### 2) Completed Key Steps
- Updated runtime defaults in `ppt_agent.py`:
  - `--model` default -> `kimi2.5`
  - `--base-url` default -> `https://api.moonshot.cn/v1`
- Updated API key resolution order in `get_api_key(...)`:
  1. `KIMIAPIKEY`
  2. `KIMI_API_KEY`
  3. `DEEPSEEK_API_KEY`
  4. `GEMINI_API_KEY`
  5. runtime input
  6. `--api-key` fallback
- Synced docs and run script to Kimi defaults and key policy.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - switched default model/base-url to Kimi;
  - updated auth prompt/help text and env-key priority chain.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - switched sample commands and API-key guidance to Kimi defaults.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - synced model/base-url defaults and API key priority.
- `/E:/workspace/agentdemo/ppt_agent/quick.ps1`
  - switched sample command to Kimi defaults.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended Kimi switch sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII Kimi switch sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.20` release log entry.

---

## DIALOG-023 (2026-03-06)

### 1) Current Goal
- Improve auth behavior so user can choose which environment API key to use at runtime instead of fixed priority.

### 2) Completed Key Steps
- Refactored `get_api_key(...)`:
  - discovers non-empty env vars matching `API_KEY`/`APIKEY`;
  - prints key names and asks user to select by number;
  - if not selected, asks for manual key input;
  - if still empty, falls back to `--api-key`.
- Updated CLI help text for `--api-key` to match new fallback behavior.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `get_api_key(cli_key)` changed from fixed env priority to runtime env-key selection.
  - `parse_args()` updated `--api-key` help text accordingly.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - replaced API-key priority section with runtime selection policy.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - updated input/setup and function-level auth flow description.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - updated API policy and appended sync note for runtime selection.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - added sync note for runtime env-key selection behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.21` release log entry.

---

## DIALOG-024 (2026-03-06)

### 1) Current Goal
- Fix runtime crash during plan generation caused by transient LLM upstream failure:
  - `openai.InternalServerError` with `504 Gateway Time-out`.

### 2) Completed Key Steps
- Updated `call_llm_json(...)` in `ppt_agent.py` to be resilient:
  - keeps `responses.create(...)` as primary path;
  - keeps chat-completions JSON as fallback path;
  - adds transient-error retry with exponential backoff for `429/5xx/timeout/connection` errors.
- Added request timeout configuration for LLM calls to reduce indefinite waiting.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `call_llm_json(...)`: added retry/backoff + timeout for transient upstream errors.
  - added constants:
    - `LLM_MAX_RETRIES`
    - `LLM_RETRY_BASE_SEC`
    - `LLM_REQUEST_TIMEOUT_SEC`
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - generation loop now documents transient LLM auto-retry behavior.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - function-layer and plan-generation sections synced with retry behavior.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for LLM transient-error retry update.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for the same retry update.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.22` release log entry.

---

## DIALOG-025 (2026-03-06)

### 1) Current Goal
- Improve image auto-generation control:
  - max regenerate attempts per generated image should be user-configurable;
  - if user does not provide input, default should be `5`.

### 2) Completed Key Steps
- Added new CLI argument in `ppt_agent.py`:
  - `--image-max-regen` (default `5`, must be `>=1`).
- Updated image assignment flow:
  - pass user-configured `image_max_regen` into generated-image pipeline.
- Updated generated-image module default in `image_create.py`:
  - `max_regen_per_image` default changed from `10` to `5`.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `parse_args()` adds `--image-max-regen`.
  - `main()` validates `--image-max-regen >= 1` and passes it into image assignment flow.
  - `assign_images(...)` accepts `image_max_regen` and forwards it to image generation loop.
- `/E:/workspace/agentdemo/ppt_agent/image_create.py`
  - `generate_images_with_quality_loop(...)`: default `max_regen_per_image=5`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - synced feature/args docs to user-configurable image regenerate count.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - runtime flow and function-level logic synced with new CLI control.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for image-regenerate CLI control update.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for same behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.23` release log entry.

---

## DIALOG-026 (2026-03-07)

### 1) Current Goal
- Fix timeout regression:
  - after transient retry logs, process still crashed with `openai.APITimeoutError: Request timed out`.

### 2) Completed Key Steps
- Upgraded LLM request resilience to be user-configurable from CLI:
  - `--llm-max-retries` (default `6`)
  - `--llm-timeout-sec` (default `180`)
- Extended `call_llm_json(...)`:
  - accepts per-call retry/timeout settings;
  - retries on transient timeout/server issues with exponential backoff;
  - raises clearer final error with tuning hint when retries are exhausted.
- Passed retry/timeout settings into both:
  - `build_plan_with_llm(...)`
  - `evaluate_ppt_quality(...)`
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `call_llm_json(...)`: configurable retries/timeout + clearer exhausted-retry error.
  - `parse_args()`: new args `--llm-max-retries`, `--llm-timeout-sec`.
  - `main()`: validates and passes retry/timeout settings into generation and evaluation paths.
  - `build_plan_with_llm(...)` and `evaluate_ppt_quality(...)`: accept and forward LLM retry/timeout config.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - added args docs and tuning note for unstable upstream timeout scenarios.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - runtime and function-level docs synced with configurable LLM resilience controls.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for timeout/retry CLI controls.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for same behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.24` release log entry.



---

## DIALOG-027 (2026-03-07)

### 1) Current Goal
- Reorganize project layout by moving root bug/docs/data/output assets into `ppt_agent`.
- Update markdown and code path references to the new locations.

### 2) Completed Key Steps
- Moved files into `ppt_agent`:
  - `bug.md`, `bug_fix.md`, `bug_log.md`, `AGENTS.md`.
- Moved folders into `ppt_agent`:
  - `fodder`, `output`.
- Updated path references across markdown and code:
  - output root -> `E:\workspace\agentdemo\ppt_agent\output\...`
  - sample input path -> `.\ppt_agent\fodder\...`
  - AGENTS reference -> `ppt_agent/AGENTS.md`
  - bug archive script paths -> `ppt_agent\bug*.md`.
- Synced required docs in same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `OUTPUT_PPT_DIR` and `OUTPUT_JSON_DIR` updated to `ppt_agent/output`.
- `/E:/workspace/agentdemo/archive_bug.ps1`
  - bug/fix/log file targets updated to `ppt_agent\bug.md`, `ppt_agent\bug_fix.md`, `ppt_agent\bug_log.md`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - output and sample run paths updated to `ppt_agent/output` and `ppt_agent/fodder`.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - runtime artifact and run-example paths updated to `ppt_agent/output` and `ppt_agent/fodder`.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - output path defaults updated to `ppt_agent/output` and sync note appended.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - output path defaults updated and ASCII sync note appended.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.25` reorganization log entry.

---

## DIALOG-028 (2026-03-07)

### 1) Current Goal
- Refactor runtime model/auth flow to support multi-provider selection.
- Enforce user-driven order: choose provider/model, then choose env API key.

### 2) Completed Key Steps
- Added provider registry for `gemini`, `deepseek`, `kimi` with:
  - provider default base URL,
  - built-in official-doc model list,
  - env-key hint for prioritized API-key selection.
- Added interactive runtime selectors:
  - `choose_provider(...)`
  - `choose_model(...)`
- Updated API key selector:
  - `get_api_key(cli_key, provider)` now prioritizes provider-matching env vars.
- Updated CLI behavior:
  - `--provider`, `--model`, `--base-url` are optional overrides;
  - empty value triggers runtime selection/default base URL resolution.
- Synced ppt_agent markdown docs in the same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `PROVIDER_SPECS`
  - added `choose_provider(...)` and `choose_model(...)`
  - changed `get_api_key(...)` signature to include provider context
  - updated `parse_args()` for `--provider/--model/--base-url`
  - updated `main()` selection order and provider-based base-url resolution
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended runtime multi-provider selection note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended section documenting new selection order and provider defaults.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended multi-provider sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.26` log entry.

---

## DIALOG-029 (2026-03-07)

### 1) Current Goal
- Align all active markdown documentation under `ppt_agent` with current runtime code behavior.

### 2) Completed Key Steps
- Performed root-level markdown consistency pass for:
  - `AGENTS.md`, `README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`.
- Removed/overrode stale Kimi-only default statements where they conflicted with current multi-provider runtime flow.
- Kept release snapshots (`ppt_agent/release/*`) unchanged as historical records.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - aligned title/args/run guidance with runtime provider-first selection flow.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - aligned runtime descriptions with current `choose_provider -> choose_model -> get_api_key` order.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - aligned skill template defaults from Kimi-only to multi-provider runtime selection.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync alignment note for multi-provider runtime behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.27` docs-alignment record.

---

## DIALOG-030 (2026-03-08)

### 1) Current Goal
- Check Moonshot API model docs and refresh user-selectable Kimi model list.

### 2) Completed Key Steps
- Updated Kimi provider model candidates in `PROVIDER_SPECS` to align with current official Moonshot naming seen in docs/blog releases.
- Removed stale `kimi2.5` candidate that may cause runtime model-not-found errors.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - refreshed `PROVIDER_SPECS['kimi']['models']` list.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - added explicit provider model candidate list section.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - added provider model candidates under multi-provider runtime section.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended Moonshot model-list refresh sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for same refresh.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.28` log entry.

---

## DIALOG-031 (2026-03-08)

### 1) Current Goal
- Fix runtime failure when selected model is not permitted for current API key.

### 2) Completed Key Steps
- Added model availability probe via provider `/models` endpoint after API key selection.
- Added model-permission guard:
  - if selected model is unavailable, prompt user to reselect from available models.
- Kept provider-first interactive flow intact and injected access-validation step before generation loop.
- Synced docs in same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `fetch_available_models(...)`
  - added `ensure_model_access(...)`
  - `main()` now validates chosen model against current key before first LLM request.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended model-access validation note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended model-permission guard section.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for model-access validation fix.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.29` release log entry.

---

## DIALOG-032 (2026-03-08)

### 1) Current Goal
- Make model picker use provider dynamic model list instead of static list-first behavior.

### 2) Completed Key Steps
- Reordered runtime selection flow to support key-scoped model discovery:
  - choose provider -> choose API key -> fetch `/models` -> choose model.
- Updated `choose_model(...)` to accept dynamic `available_models` input.
- Kept static provider model list as fallback when `/models` is unavailable.
- Synced docs in same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `choose_model(...)` now supports dynamic list argument.
  - `main()` now fetches `/models` with selected key before model selection.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended dynamic model-list selection note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended dynamic `/models` selection section.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.30` log entry.

---

## DIALOG-033 (2026-03-08)

### 1) Current Goal
- Add a test to verify agent web-image fetch path can run correctly.

### 2) Completed Key Steps
- Added test file `test_web_image_fetch.py` for `fetch_wikimedia_images(...)`.
- Implemented two tests:
  1. mocked unit test for Wikimedia API + image download flow
  2. optional live integration test controlled by `RUN_LIVE_WEB_IMAGE_TEST=1`
- Verified local execution:
  - `python -m unittest test_web_image_fetch.py`
  - result: 1 pass, 1 skip (live test skipped by default).
- Synced docs in same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/test_web_image_fetch.py`
  - new test module covering mocked/live web-image-fetch behavior.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - added test run instructions.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - added test coverage section for web image fetch.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended test sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.31` release log entry.

---

## DIALOG-034 (2026-03-08)

### 1) Current Goal
- Fix confusion around `base_url` when Kimi selection logs show `model=kimi-k2.5` and transient timeout appears.

### 2) Completed Key Steps
- Added Kimi alias normalization so legacy user input `kimi-k2.5` maps to official model id.
- Improved `/models` preflight timeout message:
  - timeout is likely network/upstream latency,
  - not always caused by incorrect `base_url`.
- Synced docs in same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `MODEL_ALIASES` for Kimi legacy names.
  - `choose_model(...)` now applies alias mapping for CLI/manual model input.
  - `ensure_model_access(...)` now normalizes model alias before permission check.
  - `fetch_available_models(...)` timeout branch now prints clearer base_url vs network hint.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended alias/timeout clarification section.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended implementation detail section.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.32` release log entry.

---

## DIALOG-035 (2026-03-08)

### 1) Current Goal
- Fix Kimi runtime mismatch where selected model from `/models` may be silently remapped by alias logic.

### 2) Completed Key Steps
- Updated model-access guard precedence in `ensure_model_access(...)`:
  - preserve user-selected model when it is already in fetched `/models`;
  - apply alias mapping only as fallback for unavailable selections.
- Fixed mismatch scenario:
  - selecting `kimi-k2.5` from dynamic list no longer auto-switches to `kimi-k2-0905-preview`.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `ensure_model_access(...)` now keeps dynamic-list selections unchanged.
  - alias mapping in access-check path is fallback-only.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended Kimi dynamic-selection fix section.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended alias-precedence implementation details.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note for alias-precedence fix.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note for same fix.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.33` release log entry.

---

## DIALOG-036 (2026-03-08)

### 1) Current Goal
- Reduce default LLM transient retry attempts to 2 based on current bug report.

### 2) Completed Key Steps
- Changed default retry budget to 2 in both code paths:
  - constant fallback default
  - CLI argument default.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `LLM_MAX_RETRIES` changed from `4` to `2`.
  - `--llm-max-retries` default changed from `6` to `2`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended default retry update note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended runtime default update details.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.34` release log entry.

---

## DIALOG-037 (2026-03-08)

### 1) Current Goal
- Improve auto image generation to be LLM-driven and enforce score-based regeneration/selection.

### 2) Completed Key Steps
- Reworked auto image pipeline:
  - switched from static placeholder drawing to LLM-generated visual spec per slide text context.
- Implemented scoring loop policy:
  - evaluate each generated image with LLM;
  - regenerate when score < 80;
  - cap attempts at 3;
  - keep highest-score attempt as final image.
- Tightened CLI/runtime constraint:
  - `--image-max-regen` now in `[1, 3]`, default `3`.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/image_create.py`
  - added per-slide context extraction for image generation.
  - added LLM visual-spec generation (`_generate_visual_spec_with_llm`).
  - replaced static placeholder loop with score-threshold loop (`score >= 80` pass condition).
  - added best-of-attempt selection (highest score within max 3 attempts).
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `--image-max-regen` default changed to `3`.
  - `--image-max-regen` validation changed to `[1, 3]`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended LLM image generation upgrade note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended image score-select loop details.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.35` release log entry.

---

## DIALOG-038 (2026-03-08)

### 1) Current Goal
- Fix runtime crash where `retries=2` still fails on timeout for Kimi path.

### 2) Completed Key Steps
- Added provider-endpoint behavior in `call_llm_json(...)`:
  - skip `/responses` for Moonshot endpoint and use chat completions directly.
- Added timeout-specific final fallback:
  - after retry budget is exhausted by timeout-like errors, run one extra extended-timeout chat request.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `call_llm_json(...)`:
    - added Moonshot `/responses` bypass
    - added timeout-like error detection
    - added one final extended-timeout fallback attempt before hard-fail
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended timeout robustness update note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended implementation behavior note.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.36` release log entry.

---

## DIALOG-039 (2026-03-08)

### 1) Current Goal
- Reduce timeout risk caused by oversized LLM request payloads.

### 2) Completed Key Steps
- Added unified text-compaction helper for LLM requests:
  - preserve head+tail with truncation marker.
- Applied request-length budgets to major long-input paths:
  - plan-generation paper materials
  - quality feedback injection
  - evaluation summary input
  - image pipeline paper context
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `compact_text_for_llm(...)`.
  - added length-budget constants for prompt components.
  - `build_plan_with_llm(...)`: compacts paper text, image name list, and feedback.
  - `evaluate_ppt_quality(...)`: compacts summary text.
  - `main()`: compacts image-pipeline `paper_context`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended request-length control update.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended implementation detail section.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.37` release log entry.

---

## DIALOG-040 (2026-03-09)

### 1) Current Goal
- Upgrade LLM auto drawing to vector drawing based on PPT slide content.

### 2) Completed Key Steps
- Updated image-generation pipeline to emit vector artifacts:
  - sidecar vector spec JSON
  - SVG output.
- Updated slide assignment/render path:
  - propagate vector spec path to slide payload when available;
  - render vector shapes directly in PPT from vector spec.
- Kept PNG compatibility for evaluation and fallback.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/image_create.py`
  - added SVG/vector artifact generation helpers.
  - generation loop now persists `.vector.json` and `.svg` for selected best candidate.
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `assign_images(...)` now sets `vector_spec_path` when vector sidecar exists.
  - added `add_vector_figure_from_spec(...)` for vector drawing on slides.
  - `render_ppt(...)` now prefers vector-spec drawing before raster picture fallback.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended vector drawing upgrade note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended vector rendering pipeline details.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.38` release log entry.

---

## DIALOG-041 (2026-03-09)

### 1) Current Goal
- Allow user to decide whether to enable `thinking` parameter when using `kimi-k2.5`.

### 2) Completed Key Steps
- Added Kimi thinking mode selector:
  - CLI arg `--kimi-thinking` with `auto/on/off`
  - auto mode asks user interactively.
- Scoped activation to `provider=kimi` and `model=kimi-k2.5`.
- Propagated selected flag to all major LLM call paths:
  - plan generation, deck evaluation, image generation/evaluation/improvement.
- Synced docs (`README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`).

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - added `choose_kimi_thinking_mode(...)`.
  - added `--kimi-thinking` parser arg.
  - `call_llm_json(...)` now supports optional thinking parameter passthrough.
  - main flow now resolves and propagates `kimi_thinking_enabled`.
- `/E:/workspace/agentdemo/ppt_agent/image_create.py`
  - thinking flag propagated through visual-spec generation and image loop.
- `/E:/workspace/agentdemo/ppt_agent/image_evaluation.py`
  - thinking flag passthrough for responses/chat calls.
- `/E:/workspace/agentdemo/ppt_agent/image_improve.py`
  - thinking flag passthrough for chat call.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - appended Kimi thinking switch usage note.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended runtime switch details.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.39` release log entry.

---

## DIALOG-042 (2026-03-09)

### 1) Current Goal
- Sync auth flow to new environment variable name `MOONSHOT_API_KEY`.

### 2) Completed Key Steps
- Updated env-key ranking in `get_api_key(...)`:
  - prioritize `MOONSHOT_API_KEY` / `MOONSHOTAPIKEY`.
- Kept legacy Kimi key names as fallback.
- Updated docs and run examples to recommend `MOONSHOT_API_KEY`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - `get_api_key(...)` preferred key order now starts with Moonshot key names.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - run pre-check env example switched to `MOONSHOT_API_KEY`.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - appended auth key-name sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.40` release log entry.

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
## 2026-03-10

- Aligned weak-match image assignment behavior with documentation.
- Removed the runtime rule that effectively forced most non-C slides to use images even after weaker matches or explicit `use_image=false`.
- Non-C slides now stay text-only when explicitly requested or when the best candidate image match is too weak.
- Added per-image metadata enrichment and sidecar caching: caption, optional OCR, figure type, source paper, source section, figure id, and keywords.
- Replaced filename-token-only retrieval with lightweight local embedding ranking plus type-aware constraints in `assign_images(...)`.
- Hardened non-interactive auth/model selection: `--api-key` now bypasses prompts, provider-matching env keys stay prioritized, and unavailable CLI models auto-fallback to the first provider-available model.
- Added repair classification in `normalize_plan(...)`: legality repairs vs content repairs.
- Slides with content repairs now carry `auto_repaired=true`, and each attempt JSON emits a `repair_report` listing native slides, repaired slides, truncations, and high-risk auto-repair slides.
- Split repair/normalization logic into new `ppt_repair.py` and kept `repair_report` generation working after a full end-to-end regression run.
- Added targeted high-risk-slide repair flow: only slides listed in `repair_report.high_risk_auto_repair_slides` are re-generated and merged back before image assignment.
- Added `--skip-review` and completed a targeted-repair regression run that produced PPT + eval JSON with `targeted_repaired_slides`.
- Added early-stop guards to the reviewed regen loop:
  - stop after 3 consecutive non-improving scores;
  - stop when the next round keeps all previous issues unresolved and adds more issues.
- Per-attempt eval JSON now records `early_stop_reason` for these stop cases.
- Added `RunContext`-based artifact routing under `artifacts/runs/<run_id>/`.
- Added `manifest.json` plus raw/normalized plan snapshots for each attempt.
- Added review-stage exception persistence:
  - failed review attempts now still write `eval_attemptN.json`,
  - current attempt PPT is preserved as final artifact,
  - manifest status is set to `review_failed`.
- Moved the default artifact root into `ppt_agent/artifacts`.
- Aligned per-run artifact structure to include `logs/run.log` and `images/local_index.json`.

## Sync Note (2026-03-18, Non-Interactive Defaults + Test Harness Cleanup)
- `choose_provider(...)`, `choose_model(...)`, and `choose_kimi_thinking_mode(...)` now explicitly handle non-interactive / EOF cases and auto-select safe defaults instead of blocking on `input()`.
- Runtime no longer fetches `/models` twice during startup; the model list fetched in `main()` is now reused by `ensure_model_access(...)`.
- `assign_images(...)` now reuses per-slide query embedding/token preprocessing during image scoring instead of recomputing the same query features for every candidate image.
- `fetch_wikimedia_images(...)` now writes temporary download files under the target output directory, avoiding permission failures from system temp paths in restricted environments.
- Test harness cleanup:
  - added `pytest.ini` to ignore archived `release/` test trees and disable `cacheprovider` warnings in this environment;
  - `test_web_image_fetch.py` currently writes temporary artifacts under `ppt_agent/.test_tmp` because `E:\workspace\agentdemo\temp` is not writable in the current environment.

## Sync Note (2026-03-18, PPT Quality Upgrade)
- Improved generation prompts so titles/core messages are more claim-oriented and adjacent slides are less repetitive in framing.
- Divider slides now render the already-selected divider image instead of dropping it on the floor.
- PPT rendering now adds stronger visual hierarchy:
  - title-page roadmap chips,
  - module-divider stage list + image panel,
  - content-slide cards for text/image regions,
  - per-slide SIGMOD-stage chip,
  - image metadata chip on figure pages.
- Text rendering now uses tighter margins and line spacing controls for better readability.

## Sync Note (2026-03-18, Lightweight Post-Generation Polish Pass)
- Added `polish_plan_content(...)` after normalization/targeted-repair and before image assignment.
- The polish pass is deterministic/local and does not add another LLM round trip.
- It now:
  - rewrites overly generic slide titles from `core_message` / bullets;
  - compresses `core_message` into a clearer takeaway sentence;
  - deduplicates / tightens bullets while preserving slide count expectations;
  - reduces adjacent-title repetition across nearby slides.

## Sync Note (2026-03-18, Auto Image Extraction from Paper PDF)
- `--images-dir/--image-dir` is now optional instead of mandatory.
- Runtime now first extracts candidate images directly from the input paper PDFs.
- Added `--reference-ppts/--reference-ppt` only as an optional secondary source for extra `.pptx` image extraction.
- New image-source flow:
  - extract embedded images from paper PDFs;
  - load local image directory if provided;
  - optionally extract `/ppt/media/*` images from reference PPTX files;
  - merge all sources into the image-retrieval pool.
- When no local/PDF/PPTX images exist, runtime no longer hard-fails immediately; it can still rely on web-image fallback or auto-drawn figures where required.
- Added extraction-time filtering for obvious non-figure assets:
  - reject very small files,
  - reject tiny dimensions / tiny area,
  - reject extremely skinny aspect ratios,
  - reject small near-solid-color assets that are more likely logos/icons than paper figures.
- Added image-source quality modeling:
  - each `ImageAsset` now carries `source_kind` and `quality_score`;
  - image assignment uses these signals to prefer stronger, more presentation-worthy figures during final PPT generation.

## Sync Note (2026-03-19, Decouple `ppt_agent.py` to Render-Only)
- Split the end-to-end generation pipeline out to new entry `ppt_pipeline.py`.
- `ppt_agent.py` now only keeps PPT rendering responsibilities:
  - render helpers,
  - `render_ppt(...)`,
  - a render-only CLI that consumes `--plan-json`.
- Pipeline-only responsibilities (paper reading, image extraction, LLM planning, repair, review, assignment, run artifacts) remain in `ppt_pipeline.py`.

## Sync Note (2026-03-19, Usage Commands Updated)
- Updated user-facing command examples to use `ppt_pipeline.py` as the default full pipeline entry.
- Default quick-start examples now assume paper-only input with automatic PDF image extraction.
- Local image folder usage is now shown as an optional add-on, not a mandatory prerequisite.
- Render-only usage remains documented separately via `ppt_agent.py --plan-json ...`.

## Sync Note (2026-03-19, Prevent Cross-Paper Local Image Pollution)
- When the current run successfully extracts images from the input paper PDF, local library images are no longer blindly mixed in.
- Added filtering so `local_dir` images that do not align with the current paper aliases (`source_paper`, file stem, caption) are dropped before assignment.
- This prevents unrelated images from another paper from being selected just because they are semantically similar.

## Sync Note (2026-03-19, Stricter Experiment-Figure Preference)
- Tightened image scoring for experiment/table slides:
  - local library images with empty `source_paper` now receive an explicit penalty;
  - experiment/table candidates without `figure_id` are penalized;
  - if the slide query explicitly mentions `Figure/Table`, candidates without `figure_id` are penalized further.
- This makes module C and figure-number-aware slides favor current-paper, figure-labeled assets more reliably.

## Sync Note (2026-03-19, Artifact Path Unified)
- Historical runs under repository-root `E:\workspace\agentdemo\artifacts\runs` were migrated into `E:\workspace\agentdemo\ppt_agent\artifacts\runs`.
- Repository-root `artifacts/` was removed.
- Output lookup is now unified to `ppt_agent/artifacts` only.

## Sync Note (2026-03-23, Layered Review With Artifact-Grounded Hard Rules)
- Review is now layered into:
  - `plan-review` LLM review,
  - `render-review` LLM review,
  - `hard_rule_review` on the real rendered PPT artifact.
- Hard-rule inspection no longer relies on summary text and instead checks the exported PPT directly.
- Current deterministic checks include:
  - out-of-bounds / likely overflow,
  - too-small font size,
  - repeated content-slide titles,
  - overlapping text/image blocks,
  - caption vs retrieved `figure_id` mismatch,
  - experiment-slide evidence reference mismatch,
  - placeholder / auto-filled slide leakage into the exported deck.
- Final pass now requires all active review layers to pass.
- Hard-rule overlap detection now only treats text-vs-image collisions as failures; text-text adjacency no longer triggers false positives.
- Experiment-slide hard checks only require explicit figure/table citation when a concrete `figure_id` is actually resolved.
- Rendered SIGMOD stage chips are localized for the target language and should not expose internal stage tokens such as `problem_formulation` or `algorithm_design`.
- Same-directory reference `.pptx` files are no longer auto-discovered; PPT extraction is opt-in via explicit `--reference-ppts`.
- `reference_ppt_extract` assets are now ranked below current-paper PDF extracts by default to reduce cross-paper visual pollution.
- Image-shortage fallback is now staged: keep the strongest real-evidence matches first, downgrade the weakest image slides to text-only, and only auto-draw for the remaining hard-capacity gap.
- Image-shortage policy now writes real-image budget and downgrade reasons back into the plan so plan-review can distinguish evidence-preserving fallbacks from arbitrary missing images.
- Plan-review now treats the normal no-image cap as a soft target when the plan explicitly reports constrained real-image budget plus shortage-driven downgrades.
- Dense-slide rendering was tightened after artifact-grounded regression failures:
  - content-slide titles truncate earlier and use a taller title box;
  - experiment slides render fewer bullets and shorter support text;
  - image metadata chips stay above the figure canvas;
  - caption / rationale / mapping boxes use tighter budgets.
- Verified by DeepSeek end-to-end run `20260323_192155_123_DeepSeek_Review_Chec_deepseek_deepseek_reasone_9d0163fd`, which passed all three review layers with `hard-rule review: score=100; overflow=0; overlap=0`.
- Added a Windows PDF page-render fallback for vector-heavy papers:
  - normal embedded-image extraction via `pypdf` remains first;
  - figure/table-like pages with no extractable bitmap can now be rendered to PNG and reused as `paper_pdf_extract` assets.
- Verified on `DRFANNS.pdf`: run `20260323_200946_DRFANNS_Review_Check_deepseek_deepseek_reasone_8c13f0f2` built a 4-image paper pool including rendered experiment pages 10/11/12, and Module C used those rendered pages in the final plan.
- Added canonical internal `sigmod_stage` normalization so zh/en mixed stage labels do not break plan-review after repairs.
- Added localized cover-title selection for zh output mode so English-only CLI titles do not trigger render-review language-consistency failures.
- Verified by `DRFANNS.pdf` run `20260323_221717_DRFANNS_Review_Check_deepseek_deepseek_reasone_9b5bcce0`: `render_passed=True`, `hard_rule_passed=True`, and all rendered slide text stayed in Simplified Chinese.
- Added repair-time rewriting for placeholder `image_part_mapping` entries so `please refine`-style text cannot survive into plan-review.
- Added explicit assigned-image and duplicate-image reporting in the plan summary used for review.
- Verified by `DRFANNS.pdf` run `20260324_110947_DRFANNS_Review_Check_deepseek_deepseek_reasone_f2cae1a8`: `plan_passed=True`, `render_passed=True`, `hard_rule_passed=True`.
- Refined the Windows vector-PDF fallback so rendered figure/table pages are cropped to the main figure region before entering the candidate pool.
- Verified by `DRFANNS.pdf` run `20260324_115546_DRFANNS_Review_Check_deepseek_deepseek_reasone_09ff83d8`: cropped experiment candidates from pages 10/11/12 were used and all three review layers passed.
- Strengthened image-slide text policy:
  - planning now asks `use_image=true` slides to include at least two figure-grounded bullets;
  - planning now also prefers comparison / trend / local-evidence bullet patterns before a generic takeaway;
  - repair derives extra bullets from caption / rationale / mapping when image slides are too generic;
  - rendering now keeps more visible explanatory text on image slides instead of collapsing them to minimal bullets plus a short caption.
- Removed explicit `sigmod_stage` usage from the active pipeline:
  - no more stage field in the active slide schema,
  - no more stage text in plan-review summaries,
  - no more roadmap/stage chips rendered into PPT pages.
- Narrative structure is now carried implicitly by module order, slide order, and content progression.
- Added richer fallback visuals for text-only slides:
  - text-only slides now keep a right-side explanatory visual by default,
  - the visual rotates across multiple deterministic layouts to reduce monotony when real images are scarce.
- Expanded vector-PDF fallback image supply:
  - a rendered experiment/table page can now yield the main cropped region plus a few deterministic sub-region crops,
  - increasing the number of real paper-derived image candidates under image shortage.
- Added project-local canvas self-draw fallback:
  - image shortage now falls back in three layers: real images -> deterministic canvas figures -> LLM auto-draw;
  - new `canvas_draw.py` emits PNG + `.vector.json` + `.svg` + `.asset.json` sidecars under `images/canvas/`;
  - canvas figures are slide-grounded and traceable without requiring extra global tools or installations.
- Tightened rendered-PDF figure cropping:
  - rendered page fallback now trims text-like edge bands before saving the crop;
  - sub-crops are re-cropped after splitting, reducing cases where正文 blocks leak into extracted figure assets.
- Replaced coarse rendered-page splitting with local-region detection:
  - rendered PDF fallback pages now detect 1-3 local figure/table regions directly;
  - when valid local regions exist, the original full rendered page is dropped from the candidate pool.
- Added rendered text-fragment filtering:
  - rendered PDF candidates now measure text-fragment dominance before indexing;
  -正文截图型 crops are rejected before they can enter the retrieval pool.
- Tightened rendered-page retention:
  - once local-region detection succeeds, the original full rendered page is removed instead of being retained alongside local regions.
- Tightened rendered table/text handling:
  - text-heavy rendered table crops now use stricter filtering thresholds;
  - assignment also down-ranks these crops unless the slide explicitly calls for a table/index-cost artifact.

---

## DIALOG-043 (2026-04-07)

### 1) Current Goal
- Review `ppt_agent` and add a dedicated `details.md` that explains the real logic framework in ReAct form.

### 2) Completed Key Steps
- Reviewed the active runtime modules:
  - `ppt_pipeline.py`
  - `ppt_repair.py`
  - `ppt_review.py`
  - `ppt_agent.py`
- Confirmed the active architecture split:
  - `ppt_pipeline.py` is the full entry,
  - `ppt_agent.py` is render-only.
- Added `ppt_agent/details.md` to express the runtime as:
  - `Observe -> Reason -> Act -> Reflect`.
- Synced maintained docs so the new review document is discoverable.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/details.md`
  - new ReAct-oriented framework document for agent review.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - corrected active entry wording and linked the ReAct view.
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
  - added aligned Chinese note for the active entry split and new details doc.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - added architecture-doc pointers.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - added architecture-review reference.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - added aligned Chinese reference.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended release-log entry for this documentation review round.

---

## DIALOG-044 (2026-04-07)

### 1) Current Goal
- Clarify the current `ppt_agent` workflow in `details.md` and add an explicit workflow diagram.

### 2) Completed Key Steps
- Rewrote `ppt_agent/details.md` around the real active workflow rather than a short review note.
- Made the working split explicit:
  - `ppt_pipeline.py` = full pipeline
  - `ppt_agent.py` = render-only
- Added a concrete step-by-step workflow section.
- Added a ReAct mapping:
  - `Observe -> Reason -> Act -> Reflect`
- Added a Mermaid workflow diagram covering:
  - setup
  - image collection
  - attempt loop
  - targeted repair
  - image fallback
  - three-layer review
  - finalize / retry / early-stop branches

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/details.md`
  - rewritten to explain the current workflow clearly and include the workflow diagram.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
  - appended this session record.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.42` release log entry for the documentation clarification round.

---

## DIALOG-045 (2026-04-07)

### 1) Current Goal
- Fix four review findings in `ppt_agent`:
  - module C auto-fill violating image-required experiment policy,
  - corrupted Chinese fallback strings,
  - non-deterministic interactive `--api-key` precedence,
  - hard-rule review blind spots on non-content slides.

### 2) Completed Key Steps
- Repaired `ppt_repair.py` Chinese fallback/mapping text and removed mojibake in active repair paths.
- Updated normalization so auto-filled module C slides still keep `use_image=true` and carry fallback image evidence fields.
- Updated `get_api_key(...)` so `--api-key` is always the highest-priority auth source.
- Expanded hard-rule review to inspect the full rendered deck:
  - title slide
  - divider slides
  - content slides
- Strengthened placeholder detection so it scans rendered text content instead of relying only on title heuristics.
- Added regression tests for:
  - module C auto-fill image requirement
  - CLI API key precedence
  - placeholder detection on cover slides
- Verified with `pytest ppt_agent/test_agent_logic.py ppt_agent/test_web_image_fetch.py -q`:
  - `8 passed, 1 skipped`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - fixed Chinese fallback strings and module C auto-fill image behavior.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `get_api_key(...)` now gives `--api-key` strict priority.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - hard-rule review now inspects full-deck placeholder/overflow/font issues.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for the repaired behaviors.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.43` release log entry.
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - recorded the hard-rule placeholder-detection lesson.

---

## DIALOG-046 (2026-04-08)

### 1) Current Goal
- Fix the next review round findings in `ppt_agent`:
  - module C could still be downgraded to text-only under image shortage,
  - `ppt_agent.py` render-only had drifted from the main renderer and still contained mojibake,
  - regression tests used corrupted Chinese fixtures and missed render-only coverage,
  - docs still had minor entrypoint drift.

### 2) Completed Key Steps
- Updated `assign_images(...)` so module C is never downgraded during shortage handling and instead falls through to canvas/LLM fallback.
- Rebuilt `ppt_agent.py` as a thin render-only wrapper over `ppt_pipeline.render_ppt(...)`.
- Replaced mojibake-based test fixtures with normal UTF-8 Chinese text.
- Added regression coverage for:
  - module C shortage handling with canvas fallback,
  - render-only entry delegation,
  - existing API-key and placeholder checks.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_agent.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - shortage policy now preserves module C image-required slides through fallback generation.
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - simplified into a render-only wrapper that delegates to `ppt_pipeline.render_ppt(...)`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - switched fixtures to proper UTF-8 Chinese and added module C shortage / render-only regression tests.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - clarified that `ppt_agent.py` delegates rendering to the shared pipeline renderer.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - corrected the current active entrypoint wording and documented the render-only delegation rule.
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
  - clarified that render-only now reuses `ppt_pipeline.render_ppt(...)`.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the new render-only delegation and test coverage expectations.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.44` release log entry.
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - recorded the renderer-drift / test-fixture lesson.

---

## DIALOG-047 (2026-04-08)

### 1) Current Goal
- Apply the next optimization round after code review:
  - keep render-only output semantics aligned with the full pipeline,
  - make weak-match image downgrades visible to later review stages,
  - close the remaining test gaps around render-only output and invalid plan input.

### 2) Completed Key Steps
- Updated `ppt_agent.py` so render-only reuses `normalize_output_name(...)` and validates the top-level plan shape before rendering.
- Updated `assign_images(...)` so weak-match downgrades explicitly record `image_policy_downgraded=True` and `image_policy_reason=weak_match`.
- Added regression coverage for:
  - weak-match downgrade reason recording,
  - render-only output suffix normalization with a real PPT write,
  - invalid render-only plan shape rejection.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_agent.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - render-only now shares output-name normalization with the full pipeline and rejects invalid top-level plan shapes early.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - weak-match image downgrades now leave explicit policy traces for downstream review.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added real render-only smoke coverage and weak-match policy-reason regression.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the new render-only/output/policy-trace behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.45` release log entry.
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - recorded the entrypoint consistency lesson.

---

## DIALOG-048 (2026-04-08)

### 1) Current Goal
- Resolve the next review findings around image-policy visibility:
  - stop treating an empty initial image pool as `weak_match`,
  - expose weak-match downgrades at deck level so plan-review sees the real reason for text-only slides.

### 2) Completed Key Steps
- Updated `assign_images(...)` so non-module-C slides are not weak-match downgraded during the pre-pass when the image pool is empty.
- Kept those slides image-eligible until canvas / LLM fallback can provide candidate figures.
- Extended `image_policy_report` with `downgraded_for_weak_match`.
- Updated plan-review summary and prompt wording so review can distinguish shortage-driven fallback from conservative weak-match fallback.
- Added regression coverage for:
  - empty-pool non-C slide surviving until canvas fallback,
  - deck-level `downgraded_for_weak_match` summary output.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - separated supply-gap handling from true weak-match downgrades.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - plan summary and review prompt now include deck-level weak-match downgrade context.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added supply-gap/canvas-fallback and weak-match summary regressions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the updated image-policy semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.46` release log entry.

---

## DIALOG-049 (2026-04-08)

### 1) Current Goal
- Extend image-policy visibility one step further by exposing divider-image assignment to review.

### 2) Completed Key Steps
- Extended `image_policy_report` with per-module divider-image assignment records.
- Updated `summarize_plan_for_eval(...)` to include divider-image assignment context in the plan summary.
- Added regression coverage for:
  - divider-image assignment being written into `image_policy_report`,
  - divider-image assignment being exposed in the plan summary.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - records divider-image assignments inside `image_policy_report`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - includes divider-image assignments in plan-review summary text.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added divider-image summary regressions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the divider-image visibility update.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.47` release log entry.

---

## DIALOG-050 (2026-04-08)

### 1) Current Goal
- Make divider/content image reuse visible in the review summary instead of leaving it implicit.

### 2) Completed Key Steps
- Extended `image_policy_report` with `divider_content_duplicate_assets`.
- Updated plan-review summary and prompt wording so divider/content reuse is read from explicit machine-readable fields rather than guessed from text.
- Added regression coverage for:
  - divider-only assignment with no overlap,
  - divider/content overlap reporting.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - now reports divider/content duplicate image assets in `image_policy_report`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - plan summary now exposes divider/content overlap directly.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added divider/content overlap regressions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the divider/content reuse visibility update.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.48` release log entry.

---

## DIALOG-051 (2026-04-08)

### 1) Current Goal
- Move divider-image handling from passive reporting to active de-dup preference against content-slide images.

### 2) Completed Key Steps
- Reordered image assignment so content slides consume the unique image pool first.
- Updated divider-image selection to prefer remaining unused images and only reuse a content image when no unused candidate remains.
- Kept explicit divider/content overlap reporting for the unavoidable-reuse case.
- Added regression coverage for:
  - avoiding divider/content reuse when two assets are available,
  - explicit overlap reporting when only one shared asset exists.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - divider-image selection now prefers unused assets after content-slide assignment.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - continues to expose divider/content overlap in summary.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added de-dup preference and unavoidable-overlap regressions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the active divider de-dup policy.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.49` release log entry.

---

## DIALOG-053 (2026-04-08)

### 1) Current Goal
- Turn divider-quality compromise visibility into an active policy fallback when the de-dup quality penalty becomes too large.

### 2) Completed Key Steps
- Added `DIVIDER_REUSE_QUALITY_GAP_THRESHOLD` and updated divider-image selection to allow content-image reuse when the best unused divider candidate is materially weaker than the best overall divider candidate.
- Extended divider assignment metadata with `reuse_reason=quality_gap` and `reuse_reason=pool_exhausted`.
- Updated review summary wording so quality-gap-driven divider reuse is treated as an allowed fallback instead of an automatic issue.
- Added regression coverage for:
  - quality-gap-driven divider/content reuse,
  - explicit `reuse_reason` and divider-quality metadata exposure.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - divider-image selection now allows quality-gap-driven reuse fallback and explicitly labels pool-exhausted reuse.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - summary and prompt now recognize `reuse_reason=quality_gap`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added quality-gap divider-reuse regressions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the new quality-gap reuse rule.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.51` release log entry.

---

## DIALOG-052 (2026-04-08)

### 1) Current Goal
- Make the divider-quality tradeoff observable after switching divider-image selection to active de-dup preference.

### 2) Completed Key Steps
- Extended divider-image assignment records with:
  - `selected_score`
  - `best_unused_score`
  - `best_overall_score`
  - `quality_compromised_to_avoid_reuse`
- Updated plan-review summary so divider-quality compromises are visible to review.
- Added regression coverage for:
  - quality-compromise fields appearing in divider assignment records,
  - summary exposure of divider-quality compromise context.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - divider assignment now reports quality-compromise metadata.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - summary now exposes divider-quality compromise fields.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added divider-quality-compromise regressions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the divider-quality visibility update.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.50` release log entry.

---

## DIALOG-054 (2026-04-08)

### 1) Current Goal
- Make the divider/content reuse quality-gap threshold configurable instead of hard-coded.

### 2) Completed Key Steps
- Added CLI/config plumbing for `--divider-reuse-quality-gap-threshold`.
- Validated the threshold in `[0, 1]` and recorded it in the run manifest/runtime context.
- Threaded the configured threshold through `assign_images(...)` so divider reuse, quality-compromise detection, and `reuse_reason` decisions all share the same runtime value.
- Added regression coverage for:
  - threshold override disabling quality-gap-driven divider reuse,
  - unchanged `quality_gap` / `pool_exhausted` reporting semantics.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added `--divider-reuse-quality-gap-threshold`, validated it, stored it in runtime metadata, and passed it into `assign_images(...)`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added threshold-override regression coverage for divider reuse.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the new configurable-threshold behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - expanded the `v1.1.51` release entry with the configurable-threshold note.

---

## DIALOG-055 (2026-04-08)

### 1) Current Goal
- Fix retry-state leakage in image assignment and decouple divider quality-compromise reporting from the configurable reuse threshold.

### 2) Completed Key Steps
- Kept canvas / LLM fallback images inside an attempt-local working pool so failed attempts no longer mutate the shared candidate image list reused by later retries.
- Changed divider `quality_compromised_to_avoid_reuse` to reflect the actual score gap to the best overall divider asset rather than the current `--divider-reuse-quality-gap-threshold`.
- Added regression coverage for:
  - fallback assets not mutating the caller image pool,
  - threshold-disabled divider reuse still exposing a real quality compromise.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py ppt_agent/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `assign_images(...)` now uses an attempt-local working image pool and reports divider quality compromise from the actual score gap.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for non-mutating fallback pools and threshold-independent quality-compromise visibility.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the retry-isolation and quality-compromise semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.52` release entry.

---

## DIALOG-056 (2026-04-08)

### 1) Current Goal
- Fix skip-review result semantics, deduplicate hard-rule placeholder penalties per slide, and tighten render-only input validation.

### 2) Completed Key Steps
- Changed `--skip-review` persistence so generated artifacts are marked as unreviewed (`review_skipped=true`, `passed=false`) instead of being reported as review-passed.
- Updated hard-rule placeholder detection to count one placeholder issue per slide even when both title and body text match placeholder patterns.
- Added nested module/slide validation to the render-only entry before `render_ppt(...)`.
- Added regression coverage for:
  - skip-review manifest/eval semantics,
  - placeholder single-slide single-penalty counting,
  - render-only nested plan-shape rejection.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py ppt_agent/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `--skip-review` runs now persist `review_skipped=true` and `passed=false`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - hard-rule placeholder leakage is now counted once per slide.
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - render-only entry now validates nested `modules[].slides[]` structure.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for all three behaviors.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the new semantics and validation notes.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.53` release log entry.

---

## DIALOG-057 (2026-04-08)

### 1) Current Goal
- Fix remaining mojibake-based placeholder detection and add missing CLI-level regression coverage for divider threshold handling.

### 2) Completed Key Steps
- Replaced the hard-rule Chinese placeholder literal with normal UTF-8 `自动补齐页`.
- Rewrote placeholder regressions to use normal UTF-8 Chinese text and added a pure-Chinese placeholder test without English helper words.
- Added CLI-level regression coverage for:
  - invalid `--divider-reuse-quality-gap-threshold` rejection,
  - manifest persistence of `divider_reuse_quality_gap_threshold`.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py ppt_agent/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - placeholder detection now matches normal UTF-8 Chinese `自动补齐页`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - placeholder tests now use UTF-8 Chinese fixtures and cover Chinese-only placeholder detection plus divider-threshold CLI persistence/validation.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the UTF-8 placeholder and CLI-threshold coverage notes.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.54` release log entry.

---

## DIALOG-058 (2026-04-08)

### 1) Current Goal
- Fix run-id collisions for rapid consecutive runs and move numeric CLI validation ahead of any runtime side effects.

### 2) Completed Key Steps
- Updated `build_run_id(...)` to include sub-second timestamp detail plus extra entropy so same-second runs no longer collide.
- Added `validate_runtime_args(...)` and moved numeric CLI checks ahead of provider/model selection, run-dir creation, paper reading, and image collection.
- Added regression coverage for:
  - rapid consecutive `build_run_id(...)` uniqueness,
  - invalid divider-threshold CLI rejection without creating a `runs/` directory.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py ppt_agent/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `build_run_id(...)` now uses sub-second detail and extra entropy; numeric runtime arg validation now runs before side-effectful setup.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for rapid run-id uniqueness and side-effect-free invalid threshold rejection.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the run-id and early-validation behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.55` release log entry.

---

## DIALOG-059 (2026-04-08)

### 1) Current Goal
- Remove the remaining active zh repair mojibake and prevent explicit `--run-id` reuse from silently merging runs.

### 2) Completed Key Steps
- Replaced the active zh-CN `ppt_repair.py` visual-evidence templates and markers with normal UTF-8 Chinese text.
- Added an explicit collision guard so `--run-id` now raises when the target run directory already exists.
- Added regression coverage for:
  - UTF-8 zh repair-helper output,
  - explicit duplicate `--run-id` rejection.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py ppt_agent/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - active zh repair helpers now emit normal UTF-8 visual-evidence text.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `prepare_run_context(...)` now rejects explicit `--run-id` reuse when the target run directory already exists.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for UTF-8 zh repair-helper output and duplicate run-id rejection.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the UTF-8 repair-helper and explicit run-id guard behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.56` release log entry.

---

## DIALOG-060 (2026-04-08)

### 1) Current Goal
- Fix repair-report mapping labels and move invalid `--total-slides` failure into the early no-side-effect CLI validation stage.

### 2) Completed Key Steps
- Changed `ppt_repair.normalize_plan(...)` so `repair_report` now labels empty original mappings as `image_part_mapping_auto_filled` and non-empty repaired mappings as `image_part_mapping_rewritten`.
- Extended `validate_runtime_args(...)` so `--total-slides` is rejected before provider/model selection, run-dir creation, or other side effects.
- Added regression coverage for:
  - correct `repair_report` mapping label semantics,
  - invalid `--total-slides` rejection without creating a `runs/` directory.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic ppt_agent.test_web_image_fetch`
  - `python -m py_compile ppt_agent/ppt_pipeline.py ppt_agent/ppt_review.py ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py ppt_agent/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - fixed `repair_report` labeling for auto-filled vs rewritten image-part mappings.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - moved `--total-slides` validation into the early no-side-effect runtime preflight.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for both behaviors.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the repaired semantics and early validation note.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.57` release log entry.

---

## DIALOG-061 (2026-04-08)

### 1) Current Goal
- Fix targeted-repair state merge so text-only repaired slides cannot keep stale assigned-image artifacts, and keep targeted repair telemetry as detailed as normal repair telemetry.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` so `use_image=false` clears inherited `image_path`, `vector_spec_path`, `image_retrieval_meta`, and `image_part_mapping`.
- Changed targeted repair telemetry to merge detailed reason codes such as mapping autofill/rewrite, fallback caption/rationale fill, and image-grounded bullet strengthening into both slide-level `repair_summary` and top-level `repair_report`.
- Changed `ppt_review.summarize_plan_for_eval(...)` so assigned-image accounting ignores stale `image_path` values on `use_image=false` slides.
- Added regressions for:
  - targeted image slide -> text-only slide transitions,
  - targeted repair detailed `content_repairs` preservation.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_stale_image_artifacts_when_switching_to_text_only ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_preserves_detailed_content_repair_actions`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/ppt_review.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted repair now drops stale image-assignment artifacts on text-only merges and preserves detailed content-repair reason codes.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - plan summary only counts assigned image assets for slides that still have `use_image=true`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for stale-image cleanup and detailed targeted-repair telemetry.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the targeted-repair cleanup and telemetry semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.58` release log entry.

---

## DIALOG-062 (2026-04-09)

### 1) Current Goal
- Fix targeted-repair risk reporting so detailed targeted repairs are not silently downgraded to low-risk in `repair_summary` and `repair_report`.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` to recompute targeted-repair `high_risk` from the merged legality/content repair reasons instead of hard-coding `False`.
- Restored `repair_report["high_risk_auto_repair_slides"]` tracking for targeted repairs when the merged repair reasons still indicate repair-heavy state.
- Extended the targeted-repair regression to assert both slide-level `repair_summary["high_risk"]` and deck-level `high_risk_auto_repair_slides`.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_preserves_detailed_content_repair_actions ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_stale_image_artifacts_when_switching_to_text_only`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted repair now preserves high-risk classification when merged repair reasons remain substantial.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - targeted-repair telemetry regression now checks high-risk state and `high_risk_auto_repair_slides`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the targeted-repair high-risk semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.59` release log entry.

---

## DIALOG-063 (2026-04-09)

### 1) Current Goal
- Fix targeted-repair deck-level high-risk telemetry so inherited legality repairs remain visible in `high_risk_auto_repair_slides`.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` so deck-level high-risk `reasons` now include inherited legality repairs in addition to merged content-repair actions.
- Added a regression covering a targeted repair that inherits prior legality repairs and verifies those legality reasons remain visible in `high_risk_auto_repair_slides`.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_preserves_detailed_content_repair_actions ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_high_risk_report_keeps_inherited_legality_reasons`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted repair now carries inherited legality reasons into deck-level high-risk telemetry.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added inherited-legality regression coverage for targeted high-risk reporting.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the targeted high-risk reason semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.60` release log entry.

---

## DIALOG-064 (2026-04-09)

### 1) Current Goal
- Fix targeted-repair legality telemetry so resolved legality reasons are cleared while unresolved inherited legality reasons still remain visible in high-risk reporting.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` so inherited legality reasons are recalculated per targeted edit instead of being copied blindly.
- `missing_title_filled` is now cleared only when the targeted repair explicitly supplies a real replacement title; otherwise it remains in legality/high-risk telemetry.
- Added regressions for both sides:
  - unresolved inherited legality reasons remain visible in `high_risk_auto_repair_slides`,
  - resolved legality reasons are cleared and no longer keep the slide high-risk.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_high_risk_report_keeps_inherited_legality_reasons ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_resolved_legality_reason_and_high_risk`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted repair now recalculates inherited legality reasons instead of preserving stale legality telemetry.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression coverage for legality reason preservation vs clearance after targeted repair.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced targeted legality-resolution semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.61` release log entry.

---

## DIALOG-065 (2026-04-09)

### 1) Current Goal
- Finish targeted-repair legality/high-risk cleanup so non-title legality reasons can be cleared and preexisting high-risk state can drop when the underlying reasons are resolved.

### 2) Completed Key Steps
- Extended targeted legality cleanup beyond `missing_title_filled` to also clear resolved list-shape legality reasons such as `image_query_not_list_replaced` and `image_part_mapping_not_list_replaced`.
- Removed the unconditional carry-forward of prior `repair_summary["high_risk"]` in targeted repair, so high-risk state is now recomputed from the still-active legality/content reasons.
- Added regressions for:
  - clearing resolved list-shape legality reasons,
  - lowering a previously high-risk slide back to low-risk once targeted repair resolves the reasons.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_resolved_list_legality_reasons ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_can_reduce_preexisting_high_risk_when_reasons_are_resolved ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_resolved_legality_reason_and_high_risk`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted legality cleanup now handles additional resolved legality reasons and no longer treats previous high-risk state as sticky by itself.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for list-shape legality cleanup and high-risk de-escalation after targeted repair.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the new targeted legality/high-risk downgrade semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.62` release log entry.

---

## DIALOG-066 (2026-04-09)

### 1) Current Goal
- Clear stale inherited content-repair telemetry during targeted repair so resolved caption/rationale/mapping autofill reasons do not keep slides artificially high-risk.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` so inherited content-repair actions are filtered against the current targeted edit before being merged back into `repair_summary` and `repair_report`.
- Resolved inherited content reasons such as `missing_image_caption_filled`, `missing_image_rationale_filled`, and `image_part_mapping_auto_filled`/`image_part_mapping_rewritten` are now cleared when targeted repair explicitly supplies those fields.
- Added regressions for:
  - clearing resolved inherited content-repair reasons,
  - lowering a previously high-risk slide once stale inherited content-repair reasons are resolved.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_resolved_inherited_content_repair_reasons ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_can_reduce_high_risk_after_resolved_inherited_content_reasons`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted repair now filters stale inherited content-repair reasons before recomputing telemetry and risk.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for inherited content-repair cleanup and resulting high-risk downgrade.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced targeted content-repair cleanup semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.63` release log entry.

---

## DIALOG-067 (2026-04-09)

### 1) Current Goal
- Finish targeted inherited content-repair cleanup so stale caption/rationale/mapping reasons are dropped based on the final merged slide state, not only on explicit field overrides in the latest targeted edit.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` so inherited content-repair cleanup now evaluates the final merged image-caption / rationale / mapping state instead of only checking whether the latest `slide_raw` explicitly provided those fields.
- Added regressions for:
  - clearing stale inherited content-repair reasons when the current slide state is already fixed before a later unrelated targeted edit,
  - allowing high-risk to de-escalate in that same current-state cleanup scenario.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_clears_stale_inherited_content_reasons_from_current_slide_state ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_can_reduce_high_risk_from_stale_content_reasons_without_new_field_override`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted inherited content-repair cleanup now uses the final merged slide state.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for current-state stale-content cleanup and resulting risk downgrade.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the current-state targeted content-cleanup semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.64` release log entry.

---

## DIALOG-068 (2026-04-09)

### 1) Current Goal
- Clear stale inherited image-shape legality reasons when targeted repair intentionally converts a slide to text-only mode.

### 2) Completed Key Steps
- Changed `ppt_repair.merge_targeted_slide_repairs(...)` so targeted legality cleanup now takes the final `use_image` state into account.
- If a slide is repaired to `use_image=false`, inherited `image_query_not_list_replaced` and `image_part_mapping_not_list_replaced` are now cleared instead of surviving as stale legality/high-risk telemetry.
- Added a regression covering the text-only transition case and verifying legality/high-risk cleanup.
- Verified with:
  - `python -m unittest ppt_agent.test_agent_logic.AgentLogicTests.test_targeted_repair_text_only_transition_clears_image_shape_legality_reasons`
  - `python -m py_compile ppt_agent/ppt_repair.py ppt_agent/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_repair.py`
  - targeted legality cleanup now uses the final `use_image` state when clearing inherited image-shape legality reasons.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression for text-only transition legality/high-risk cleanup.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced text-only targeted legality cleanup semantics.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.65` release log entry.

---

## DIALOG-069 (2026-04-09)

### 1) Current Goal
- Fix the `curator.pdf` end-to-end full-flow failures:
  - false plan-review failure on constrained real-image budget,
  - cover-slide hard-rule overflow from decorative shapes,
  - figure-id mismatch between resolved image metadata and stale slide caption text.

### 2) Completed Key Steps
- Added explicit deck-level image-budget telemetry:
  - `total_content_slides`
  - `text_only_content_slides_after_policy`
  - `real_image_budget_constrained`
- Updated plan-review summary/prompt semantics so constrained real-image budget can soften the normal `<=3` no-image heuristic even when `downgraded_for_shortage=[]`.
- Added caption/metadata reconciliation during image assignment so stale `Figure N` references in `image_caption` are rewritten to the actually assigned asset `figure_id`.
- Moved cover decorative ovals fully inside the slide canvas so hard-rule review no longer flags the title slide for out-of-bounds shapes.
- Added regressions for:
  - cover-slide decorations staying inside slide bounds,
  - constrained real-image-budget reporting,
  - summary propagation of that budget signal,
  - caption figure-id reconciliation during assignment.
- Re-ran the full `curator.pdf` pipeline and verified pass on attempt 1:
  - `plan-review`: `passed=true`, `score=88`
  - `render-review`: `passed=true`, `score=92`
  - `hard-rule review`: `passed=true`, `score=100`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added figure-id extraction/reconciliation helpers.
  - `assign_images(...)` now aligns caption figure ids to the assigned asset metadata and emits constrained real-image-budget telemetry.
  - `render_ppt(...)` keeps cover decoration shapes within slide bounds.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - `summarize_plan_for_eval(...)` now emits constrained real-image-budget fields.
  - plan-review prompt now treats `real_image_budget_constrained=true` as shortage-mode evidence.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for cover bounds, budget telemetry, summary propagation, and caption/id alignment.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced curator full-flow repair semantics and verification outcome.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.66` release log entry.

---

## DIALOG-070 (2026-04-10)

### 1) Current Goal
- Fix three review-time regressions:
  - hard-rule review was treating every warning as a blocking failure,
  - hard-rule overlap penalties could be applied multiple times on the same slide,
  - image metadata backfill stopped repairing missing `source_paper` / `source_section` when a sidecar already had a caption.

### 2) Completed Key Steps
- Changed `ppt_review.evaluate_hard_rule_review(...)` so only structural/export defects remain blocking; soft warnings still lower score but no longer force `passed=false` by themselves.
- Limited hard-rule text/image overlap penalties to at most one per slide so score and issue text stay aligned.
- Repaired `build_image_asset(...)` metadata enrichment so missing `source_paper`, `source_section`, and `caption` are backfilled independently from paper context.
- Added regressions for:
  - soft-warning hard-rule pass behavior,
  - single-slide overlap de-duplication,
  - partial sidecar metadata backfill.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - added blocking-vs-warning hard-rule pass semantics.
  - deduplicates overlap penalties at one count per slide.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `build_image_asset(...)` now backfills missing metadata fields independently.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for hard-rule soft warnings, overlap de-duplication, and partial metadata backfill.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the hard-rule blocking semantics and metadata backfill behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended `v1.1.67` release log entry.

---

## DIALOG-071 (2026-04-10)

### 1) Current Goal
- Unify all `ppt_agent` outputs so both tests and normal usage stay under `artifacts`, and promote that rule into `AGENTS.md`.

### 2) Completed Key Steps
- Moved test temporary roots from `.test_tmp` to `ppt_agent/artifacts/test_tmp`.
- Constrained render-only output so relative `--output` now resolves into `ppt_agent/artifacts/render_only/`, while absolute paths are allowed only when they already stay inside `ppt_agent/artifacts`.
- Constrained full-pipeline `--artifact-root` so runs outside `ppt_agent/artifacts` are rejected before run-directory creation.
- Synced repository `AGENTS.md` and `ppt_agent/AGENTS.md` so artifacts-only output is now a standing rule.
- Added regressions for:
  - render-only rejection outside `artifacts`,
  - full-pipeline rejection for `--artifact-root` outside `artifacts`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - render-only output now stays under `ppt_agent/artifacts`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `prepare_run_context(...)` now rejects `--artifact-root` outside `ppt_agent/artifacts`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
- `/E:/workspace/agentdemo/ppt_agent/test_web_image_fetch.py`
  - test temporary artifacts now live under `ppt_agent/artifacts/test_tmp`.
  - added regressions for artifacts-only output enforcement.
- `/E:/workspace/agentdemo/AGENTS.md`
- `/E:/workspace/agentdemo/ppt_agent/AGENTS.md`
  - promoted the artifacts-only output rule into standing repo guidance.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - synced docs to the new artifacts-only rule.

---

## DIALOG-072 (2026-04-10)

### 1) Current Goal
- Fix the remaining artifacts-path regressions after the artifacts-only output rule landed:
  - full-pipeline `--artifact-root` should fail before provider/model/API setup,
  - render-only path containment must reject prefix-collision siblings such as `artifacts_bad`,
  - relative render-only `--image-cache-dir` should normalize inside `ppt_agent/artifacts`.

### 2) Completed Key Steps
- Added shared `validate_artifact_root_path(...)` and moved full-pipeline artifact-root validation into the early no-side-effect preflight path in `main()`.
- Replaced render-only string-prefix containment checks with real path-ancestry validation for both output and cache directories.
- Normalized relative render-only `--image-cache-dir` values into `ppt_agent/artifacts/...` instead of resolving them from the current working directory.
- Normalized relative full-pipeline `--artifact-root` values into `ppt_agent/artifacts/...` instead of treating them as repository-root-relative paths.
- Preserved repo-relative paths that already point inside `ppt_agent/artifacts`, preventing double nesting such as `ppt_agent/artifacts/ppt_agent/artifacts/...`.
- Delayed render-only output-directory creation until cache-path validation passes, keeping invalid cache paths side-effect free.
- Moved the new artifact-path regressions fully under `ppt_agent/artifacts/test_tmp/...` so tests no longer create or delete shared non-test artifact directories.
- Added regressions for:
  - early artifact-root rejection before provider selection,
  - render-only prefix-collision path rejection,
  - relative render-only cache-dir normalization under artifacts,
  - invalid render-only cache-dir rejection without output-directory side effects,
  - repo-relative full-pipeline artifact-root normalization under artifacts.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added `validate_artifact_root_path(...)` and preflight artifact-root validation in `main()`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_agent.py`
  - render-only output/cache paths now use real artifacts ancestry checks and relative cache paths normalize into `ppt_agent/artifacts`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regressions for early rejection, prefix-collision rejection, and relative cache normalization.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the artifact-path validation hardening behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - recorded the reusable path-validation regression pattern and release note.

---

## DIALOG-073 (2026-04-11)

### 1) Current Goal
- Patch the code after the full `curator.pdf` run exposed plan-review failures without rerunning the workflow yet:
  - too many non-Module-C slides were downgraded to text-only under weak-match conditions,
  - Module B `data_structure_explanation` fields remained too long for stable single-slide review,
  - zh output still leaked a small number of English technical terms such as `prohibitive`.

### 2) Completed Key Steps
- Changed `assign_images(...)` so non-Module-C weak-match slides are first counted as fallback-image candidates instead of being immediately downgraded to text-only in the real-image prepass.
- Expanded fallback allocation so canvas / LLM fallback generation also covers weak-match semantic gaps, not only hard image-count shortages.
- Added lightweight zh terminology cleanup in `polish_plan_content(...)` and compressed Module B `data_structure_explanation` fields more aggressively, including trimming long parenthetical detail and implementation-field lists.
- Added regressions for:
  - weak-match slides receiving canvas fallback before downgrade,
  - forced weak-match downgrade when no fallback asset is produced,
  - zh term localization plus Module B data-structure compression.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - weak-match slides now receive fallback-image attempts before final downgrade.
  - added zh term localization and Module B data-structure compression in `polish_plan_content(...)`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added/updated regressions for weak-match fallback behavior and Module B text cleanup.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced the curator-driven weak-match and text-cleanup behavior changes.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - recorded the reusable weak-match-vs-shortage and long-Module-B-prose lessons.

---

## DIALOG-074 (2026-04-13)

### 1) Current Goal
- Fix three review findings in the latest `ppt_agent` branch state:
  - zh terminology cleanup was emitting literal `????` placeholders,
  - `canvas_draw.py` zh fallback text had regressed to mojibake,
  - the newly introduced runtime/test files needed to be treated as first-class tracked project files.

### 2) Completed Key Steps
- Replaced the temporary zh term-localization placeholders in `polish_plan_content(...)` with real UTF-8 Chinese terminology.
- Repaired `canvas_draw.py` zh keyword matching and fallback labels so canvas self-draw figures no longer render mojibake text or depend on garbled Chinese triggers.
- Strengthened regressions:
  - terminology-cleanup test now checks concrete zh replacements and rejects `?` placeholders,
  - added a canvas-spec regression that verifies UTF-8 zh fallback labels.
- Synced markdown docs and `.learnings/ERRORS.md` to reflect the corrected zh-output semantics and canvas-fallback UTF-8 requirement.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `localize_terms_for_language(...)`: now maps the targeted English technical terms to real Chinese wording instead of `?` placeholders.
- `/E:/workspace/agentdemo/ppt_agent/canvas_draw.py`
  - repaired zh keyword triggers and default fallback labels (`关键证据`, `输入线索`, `机制变化`, `结论要点`) to normal UTF-8 Chinese.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - strengthened the zh localization regression and added UTF-8 canvas-label coverage.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - synced the repaired zh-output/canvas-fallback semantics and recorded the regression pattern.

---

## DIALOG-075 (2026-04-14)

### 1) Current Goal
- Organize `ppt_agent` so current-facing docs and fixtures no longer advertise legacy `output/` paths that conflict with the enforced `ppt_agent/artifacts` policy.

### 2) Completed Key Steps
- Normalized current prompt/template docs to describe per-run artifact output under `ppt_agent/artifacts/runs/<run_id>/...`.
- Updated the main README to distinguish canonical artifact layout from leftover legacy/manual directories still present in the tree.
- Replaced the remaining stale `ppt_agent/output/...` fixture paths in tests with `ppt_agent/artifacts/test_tmp/...` examples.
- Left historical changelog/session entries intact instead of rewriting past version facts.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - current template defaults now point to per-run artifact directories under `ppt_agent/artifacts`.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - current execution-path description now uses `<artifact_root>/runs/<run_id>/...` instead of legacy `ppt_agent/output/...`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - clarified that legacy folders such as `ppt_agent/output` and `.test_tmp` are not canonical for new outputs.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - stale example paths now use `ppt_agent/artifacts/test_tmp/...`.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended cleanup changelog entry.

---

## DIALOG-076 (2026-04-14)

### 1) Current Goal
- Make `ppt_agent` operationally portable so the whole folder can run outside the `agentdemo` parent directory without depending on that parent path in scripts or current-facing docs.

### 2) Completed Key Steps
- Updated `quick.ps1` to switch into its own script directory before launching Python, so it no longer assumes execution from repository root.
- Rewrote current-facing run examples and artifact-root descriptions to use the `ppt_agent` directory itself as the working root.
- Replaced hardcoded `E:\workspace\agentdemo\...` examples in current docs and local instructions with `<ppt_agent>/...` style portable paths.
- Kept runtime behavior unchanged: code already anchors the artifact root to `Path(__file__).resolve().parent / "artifacts"`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/quick.ps1`
  - now changes into the script directory and uses `.\ppt_pipeline.py` / `.\fodder\...` paths.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/AGENTS.md`
  - current-facing path guidance now treats `<ppt_agent>` as the portable project root instead of relying on `E:\workspace\agentdemo`.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended standalone-portability changelog entry.

---

## DIALOG-077 (2026-04-14)

### 1) Current Goal
- Rename the whole `agent1` project to `ppt_agent` so the repository layout, docs, and active maintenance rules all use the new project name consistently.

### 2) Completed Key Steps
- Renamed the top-level directory from `agent1/` to `ppt_agent/`.
- Updated active repository references and current-facing docs/scripts from `agent1` to `ppt_agent`, including root bootstrap instructions and local project rules.
- Retargeted current artifact, sample-data, and code-path references to the new `ppt_agent/...` layout.
- Left historical release snapshots and runtime artifact payloads as-is instead of bulk rewriting archived/generated content.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/AGENTS.md`
  - bootstrap and sync instructions now target `ppt_agent/...`.
- `/E:/workspace/agentdemo/ppt_agent/AGENTS.md`
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/quick.ps1`
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - active project paths now refer to `ppt_agent`.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended project-rename changelog entry.

---

## DIALOG-078 (2026-04-14)

### 1) Current Goal
- Repair current-facing markdown docs so they match the active `ppt_agent` runtime and no longer describe stale entrypoints, stale review flow, or mojibake `_zh` content.

### 2) Completed Key Steps
- Corrected active docs to reflect the real entrypoint split:
  - `ppt_pipeline.py` is the full pipeline;
  - `ppt_agent.py` is render-only.
- Corrected review-flow docs to match the active three-layer gate:
  - `plan-review`
  - `render-review`
  - `hard-rule review`
- Corrected render-only path docs so relative `--output` is documented as resolving under `ppt_agent/artifacts/render_only/`.
- Corrected web-image docs to match active behavior:
  - Bing first
  - Wikimedia fallback
- Rewrote current `_zh` mojibake sections in `logic_zh.md` and `skill_zh.md`.
- Marked remaining `sigmod_stage` notes in prompt/skill docs as historical-only context rather than active runtime requirements.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - fixed render-only `--output` example and added the actual relative-path rule.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
  - replaced stale single-review wording with the active three-layer review flow;
  - corrected Bing-first web-image wording;
  - fixed sequence diagram and full-pipeline sample commands.
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
  - synced web-image wording with runtime;
  - replaced mojibake sections with normal Chinese artifact/path rules.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
  - clarified that legacy `sigmod_stage` notes are historical only.
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced `--skip-review` wording with the active skip-all-review behavior;
  - repaired mojibake lines and added doc-consistency notes.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended changelog entry for this documentation consistency repair.

---

## DIALOG-079 (2026-04-14)

### 1) Current Goal
- Tighten the standing maintenance rule so garbled Chinese in Chinese markdown docs must be auto-repaired by the agent without waiting for a separate request.

### 2) Completed Key Steps
- Updated `AGENTS.md` to make automatic same-turn repair of garbled Chinese in Chinese markdown docs an explicit standing rule.
- Synced the maintenance-rule update into `history.md` and `log.md`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/AGENTS.md`
  - added explicit auto-repair rule for garbled Chinese in Chinese markdown docs.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
  - recorded the new standing maintenance rule.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - appended changelog entry for the rule update.

---

## DIALOG-080 (2026-04-14)

### 1) Current Goal
- Add an initial LangGraph orchestration path for `ppt_agent` without rewriting the existing PPT business logic.

### 2) Completed Key Steps
- Added `langgraph` dependency to `requirements.txt`.
- Added `ppt_graph.py` as an optional LangGraph-based orchestration entry.
- Kept the first graph intentionally coarse-grained:
  - `bootstrap`
  - `prepare_inputs`
  - `run_attempt`
- Reused the existing pipeline functions for planning, repair, image assignment, rendering, and three-layer review instead of rewriting internals.
- Preserved the current runtime semantics:
  - artifacts stay under `ppt_agent/artifacts/...`;
  - `--skip-review` still marks runs as unreviewed;
  - final pass still requires `plan-review`, `render-review`, and `hard-rule review`.
- Verified the new entrypoint passes local Python syntax compilation.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/requirements.txt`
  - added `langgraph` dependency.
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - new LangGraph orchestration entrypoint wrapping the existing pipeline functions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - documented the optional LangGraph entry and sample command.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
  - documented the LangGraph orchestration layer as an optional entry.
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced prompt/maintenance docs to the new optional orchestration path.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the LangGraph integration round.

---

## DIALOG-081 (2026-04-14)

### 1) Current Goal
- Finish the LangGraph migration by routing the old `ppt_pipeline.py` main entry through the new graph runtime without breaking existing tests and CLI behavior.

### 2) Completed Key Steps
- Switched `ppt_pipeline.py` `main()` from the legacy hand-written loop to delegation through `ppt_graph.run_langgraph(...)`.
- Added a compatibility binding-sync step before delegation so existing tests that patch `ppt_pipeline.*` still affect the LangGraph runtime.
- Added regression coverage for `ppt_pipeline.main()` -> LangGraph delegation.
- Re-ran focused tests:
  - `test_ppt_pipeline_main_delegates_to_langgraph_runner`
  - `test_main_skip_review_marks_run_as_unreviewed`
- Verified local syntax compilation after the entrypoint switch.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `main()` now delegates orchestration to `ppt_graph.run_langgraph(...)`;
  - syncs current `ppt_pipeline.*` bindings into `ppt_graph` before delegation for patch/test compatibility.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added delegation regression coverage for `ppt_pipeline.main()`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - updated docs to describe `ppt_pipeline.py` as the stable CLI wrapper delegating into the LangGraph runtime.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the delegation round and verification.

---

## DIALOG-082 (2026-04-14)

### 1) Current Goal
- Refine the LangGraph runtime so the coarse attempt loop becomes a more standard explicit graph while preserving legacy runtime semantics.

### 2) Completed Key Steps
- Replaced the coarse `run_attempt` LangGraph node with finer nodes:
  - `begin_attempt`
  - `build_plan`
  - `normalize_repair`
  - `assign_images`
  - `render_attempt`
  - `plan_review`
  - `render_review`
  - `hard_rule_review`
  - `finalize_attempt`
- Preserved `review_failed` behavior by routing review-node exceptions into a dedicated finalizer that still:
  - writes failed `eval_attemptN.json`,
  - copies the current PPT to final output,
  - marks the run as `review_failed`.
- Re-ran focused syntax/test verification after the graph split.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - split the coarse attempt loop into explicit LangGraph nodes and added review-failure finalization routing.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - updated node-structure docs to reflect the finer LangGraph graph.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the LangGraph node-splitting round.

---

## DIALOG-083 (2026-04-14)

### 1) Current Goal
- Add node-level LangGraph regression coverage, then split provider/model/auth handling into clearer state nodes.

### 2) Completed Key Steps
- Added focused LangGraph regression tests for:
  - `skip_review` route selection,
  - plan-review node exception capture,
  - `review_failed` artifact persistence,
  - `ppt_pipeline.main()` delegation.
- Reworked the early graph setup into explicit state nodes:
  - `validate_inputs`
  - `resolve_model_auth`
  - `initialize_run`
- Kept the rest of the graph semantics unchanged:
  - same artifact layout,
  - same three-layer review pass rule,
  - same `review_failed` and `skip_review` persistence behavior.
- Re-ran focused local tests after the refactor.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added LangGraph node-level regression tests.
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - split provider/model/auth setup into explicit graph nodes and kept review-failure finalization intact.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - updated docs to reflect the new setup nodes and test coverage.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the node-test and auth-state split round.

---

## DIALOG-084 (2026-04-14)

### 1) Current Goal
- Finish the review-side LangGraph cleanup so the review tail becomes a clearer subflow instead of a single mixed finalization node.

### 2) Completed Key Steps
- Split the old review tail into explicit nodes:
  - `aggregate_reviews`
  - `persist_eval`
  - `complete_run`
- Kept `review_failed_finalize` as the dedicated error sink for review-node exceptions.
- Added focused regression coverage for:
  - review aggregation early-stop inference,
  - complete-run routing decision.
- Re-ran focused local tests after the review-subgraph refactor.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - replaced the old mixed `finalize_attempt` behavior with explicit review aggregation, eval persistence, and completion nodes.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression coverage for review aggregation and next-step route decisions.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the cleaned review subgraph structure.
- `/E:/workspace/agentdemo/ppt_agent/history.md`
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the review-subgraph cleanup round.

---

## DIALOG-085 (2026-04-15)

### 1) Current Goal
- Continue the LangGraph migration by doing both of the next queued tasks:
  - split the image-related preparation flow into finer graph nodes;
  - add checkpoint/resume support without breaking existing artifact semantics.

### 2) Completed Key Steps
- Split the old `prepare_inputs` stage into explicit nodes:
  - `load_papers`
  - `collect_base_images`
  - `collect_web_images`
  - `finalize_image_pool`
- Added artifact-backed checkpoint persistence after major graph nodes under:
  - `ppt_agent/artifacts/runs/<run_id>/checkpoints/`
- Added resume support:
  - new CLI flag `--resume-run-id <run_id>`
  - new CLI flag `--checkpoint-mode {artifact,off}`
  - `ppt_graph.run_langgraph(...)` now reloads `latest.json`, rebuilds the graph from the saved `next_node`, and continues execution.
- Added regression coverage for:
  - web-image route selection,
  - web-image node asset append behavior,
  - checkpoint save/load roundtrip,
  - resume dispatch into the saved graph entry node.
- Re-ran focused syntax and unit verification after the changes.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - added graph-state checkpoint serialization/deserialization helpers;
  - added `save_graph_checkpoint(...)` / `load_latest_graph_checkpoint(...)`;
  - split input/image preparation into explicit nodes and resume-safe edges;
  - updated `run_langgraph(...)` to support `--resume-run-id`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `parse_args()` now accepts `--resume-run-id` and `--checkpoint-mode`.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for image-node routing, checkpoint roundtrip, and resume entry-point dispatch.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the finer image-prep graph and checkpoint/resume behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.82` synchronization entry.

---

## DIALOG-086 (2026-04-15)

### 1) Current Goal
- Fix the real runtime bug discovered during a normal `python .\ppt_pipeline.py ...` run:
  - LangGraph checkpoint persistence crashed at `initialize_run`
  - error: `TypeError: Object of type RunContext is not JSON serializable`

### 2) Completed Key Steps
- Identified the root cause as a script-entry module-identity mismatch:
  - `python .\ppt_pipeline.py` runs the file as `__main__`
  - runtime dataclass objects such as `RunContext` can therefore come from `__main__`
  - checkpoint serialization previously relied on module-local `isinstance(...)` checks against the imported `ppt_pipeline.RunContext`
  - this caused serialization fallback to raw object values and JSON failure.
- Fixed checkpoint serialization to recognize supported runtime dataclasses by dataclass structure + type name instead of only module identity.
- Kept checkpoint/resume behavior unchanged otherwise.
- Added regression coverage for a script-shape `RunContext` dataclass instance.
- Re-ran focused syntax/unit verification after the fix.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - `_serialize_graph_value(...)` now handles supported dataclasses via `dataclasses.is_dataclass(...)` + type-name matching.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression coverage for checkpoint serialization of a locally defined `RunContext` dataclass matching the script-entry shape.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the checkpoint serializer fix.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.83` bugfix entry.

---

## DIALOG-087 (2026-04-15)

### 1) Current Goal
- Review the current LangGraph-based agent runtime for remaining bugs and fix the highest-risk issues found in:
  - checkpoint safety,
  - resume CLI behavior,
  - artifact-root path handling,
  - checkpoint payload size.

### 2) Completed Key Steps
- Fixed checkpoint secret leakage:
  - `api_key` is now redacted in checkpoint JSON instead of being written to disk.
- Fixed resume CLI over-constraint:
  - `--resume-run-id` no longer requires re-supplying `--paper` purely for argument parsing.
- Fixed relative artifact-root resolution:
  - repo-local values such as `.\\artifacts` now resolve to the actual project artifact root rather than accidentally nesting into `artifacts\\artifacts\\...`.
- Reduced checkpoint payload size:
  - `PaperDoc.text` is no longer persisted in full;
  - resume rehydrates paper text from source files when they still exist;
  - transient fields such as `paper_context`, `plan_summary`, `render_summary`, and checkpoint self-metadata are excluded from checkpoint persistence.
- Added focused regression coverage for:
  - checkpoint secret redaction,
  - slimmed paper persistence,
  - resume without paper args,
  - repo-local artifact-root resolution,
  - resume-time API key restoration after redaction.
- Re-ran focused syntax/unit verification after the fixes.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - redacted `api_key` during checkpoint serialization;
  - excluded transient/heavy fields from checkpoint payloads;
  - rehydrated paper text/context on resume when source files exist;
  - restored API key on resume via `get_api_key(...)` when the checkpoint intentionally stores a redacted secret.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - relaxed CLI parsing so `--resume-run-id` is not blocked by `--paper` being absent;
  - fixed repo-local relative `--artifact-root` resolution.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for secret redaction, slim checkpoint content, resume-without-paper, API-key restoration, and relative artifact-root handling.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the checkpoint safety and resume CLI fixes.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.84` synchronization entry.

---

## DIALOG-088 (2026-04-15)

### 1) Current Goal
- Improve the paper-PDF image extraction and candidate-pool logic in `ppt_pipeline.py`, with emphasis on:
  - missing vector-heavy figures,
  - false-negative filtering of valid figures/tables/diagrams,
  - rendered-main vs region candidate priority,
  - approximate duplicate handling,
  - local-image over-filtering,
  - metadata/debug reliability.

### 2) Completed Key Steps
- Refreshed rendered PDF fallback behavior:
  - kept rendered main crops and detected local regions in the candidate pool together by default;
  - stopped treating detected regions as automatic replacements for the rendered main crop;
  - allowed dominant single-region cases to win later via ranking/dedup rather than a hard pre-drop rule.
- Reworked extracted-image filtering:
  - moved from mostly hard filtering to hard-filter + soft-scoring;
  - preserved black/white pipelines, tables, and diagram-like assets more often;
  - continued dropping truly tiny/fragment-like candidates.
- Improved fallback triggering for vector-heavy PDF pages:
  - now also considers page drawing/path complexity and caption-style hints in addition to embedded-image count and `/Form` XObjects.
- Added candidate-pool dedup/ranking upgrades:
  - exact SHA1 dedup retained;
  - perceptual-hash near-duplicate grouping added;
  - duplicate resolution now uses source priority, quality, metadata confidence, local alignment, and completeness heuristics.
- Relaxed local-image gating:
  - local assets are no longer blanket-dropped when current-paper PDF extracts exist;
  - weakly aligned local assets are demoted instead, and only clearly off-paper assets are filtered.
- Added default candidate-debug reporting:
  - JSONL written under the run image-artifact directory unless overridden via `PPT_IMAGE_DEBUG_REPORT`.
- Added focused regression coverage for the new extraction/dup/filter behavior.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - extended `ImageAsset` with metadata confidence, extraction-method, alignment, duplicate, and debug fields;
  - added image candidate analysis, perceptual hashing, duplicate resolution, candidate ranking, and debug-report helpers;
  - updated PDF fallback triggering, rendered-page handling, local-image filtering, and candidate collection logic.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for vector-page fallback, black/white pipeline retention, softened local-image gating, and embedded-vs-rendered near-duplicate preference.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the refreshed PDF image candidate behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.85` synchronization entry.

---

## DIALOG-089 (2026-04-15)

### 1) Current Goal
- Continue refining the paper-image pipeline by fixing `ImageAsset` metadata reliability problems discovered after the PDF candidate refresh:
  - `source_section` occasionally receiving numeric/noisy values;
  - fallback metadata confidence being too optimistic;
  - weak figure-mention snippets overriding better metadata sources.

### 2) Completed Key Steps
- Tightened section-title validation:
  - added explicit rejection for numeric/noisy section titles;
  - prevented weak/non-semantic headings from flowing into `source_section`.
- Improved figure-mention fallback handling:
  - cleaned mention snippets before using them as fallback captions;
  - added an explicit fallback confidence score.
- Tightened `build_image_asset(...)` adoption rules:
  - fallback caption/section is now only adopted when confidence passes a stricter threshold;
  - weak fallback evidence no longer inflates `metadata_confidence`.
- Added focused regression coverage for:
  - numeric `source_section` rejection,
  - meaningful-section preference in fallback context selection,
  - preserved existing metadata backfill behavior where confidence is strong enough.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added section-title sanitization/validation helpers;
  - updated `detect_figure_mentions(...)`, `pick_best_section(...)`, `find_best_paper_context(...)`, and `build_image_asset(...)` to use explicit fallback confidence.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for numeric-section rejection and meaningful fallback-section preference.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the tighter `ImageAsset` metadata inference behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.86` synchronization entry.

---

## DIALOG-090 (2026-04-15)

### 1) Current Goal
- Improve robustness of the LLM planning path after repeated DeepSeek failures caused by malformed tail-truncated JSON responses.

### 2) Completed Key Steps
- Added a bounded local JSON repair fallback inside `call_llm_json(...)`.
- The new repair path now:
  - strips Markdown fences,
  - extracts the main JSON object body,
  - closes unterminated string/bracket suffixes,
  - optionally trims a short corrupted tail before retrying `json.loads(...)`.
- Kept clearly non-JSON content on the normal failure path instead of over-repairing.
- Added focused regression coverage for:
  - truncated JSON successfully repaired;
  - clearly non-JSON output still raising failure.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `call_llm_json(...)` now performs a local malformed-JSON repair attempt before giving up on near-valid output.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for truncated JSON repair and non-JSON failure behavior.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the new local JSON-repair fallback.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.87` synchronization entry.

---

## DIALOG-091 (2026-04-15)

### 1) Current Goal
- Continue refining `ImageAsset` metadata reliability after the successful `curator.pdf` rerun:
  - block sentence-like body fragments from being misused as `source_section`;
  - lower rendered PDF fallback metadata-confidence ceilings so rendered/page-level crops do not outrank better embedded/local assets too easily.

### 2) Completed Key Steps
- Tightened section-title validation again:
  - still rejects numeric/noisy titles;
  - now also rejects sentence-like body fragments with heavy stopword/punctuation patterns.
- Added explicit metadata-confidence caps by source/extraction type:
  - embedded paper figures can still reach the highest confidence ceiling;
  - `rendered_main_crop` / `rendered_region` now keep lower ceilings even when sidecar/page-level metadata exists.
- Added focused regression coverage for:
  - rejecting body-fragment section titles;
  - capping rendered fallback metadata confidence.
- Re-ran focused syntax and unit verification after the change.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `is_meaningful_section_title(...)` now rejects sentence-like body fragments;
  - added `metadata_confidence_cap(...)`;
  - `build_image_asset(...)` now applies source/extraction-specific confidence ceilings.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression tests for body-fragment section rejection and rendered metadata-confidence capping.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the stricter section-title and rendered-metadata behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.88` synchronization entry.

---

## DIALOG-092 (2026-04-15)

### 1) Current Goal
- Fix the remaining PDF image-extraction failure mode reported after the metadata cleanup:
  - too many rendered candidates were still paper/page fragments instead of clean extracted figures;
  - real PDF figures were still being crowded out by page-like rendered main crops.

### 2) Completed Key Steps
- Added explicit rendered-fragment risk scoring for rendered PDF fallback candidates.
- Added a rendered-main-crop skip rule:
  - when stable rendered sub-regions exist and the rendered main crop still looks like a page fragment, the main crop is removed before candidate ranking.
- Propagated the new fragment-risk signal into candidate quality/ranking and debug reporting.
- Re-ran focused unit tests and repeated `curator.pdf` reruns.
- Verified the stricter filter materially reduced page-like rendered candidates:
  - candidate pool dropped from `14` to `9`;
  - `rendered_main_crop` candidates dropped from `7` to `2`;
  - remaining rendered mains were pages without detected local regions.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added `rendered_fragment_risk_score(...)` and `should_skip_rendered_main_crop(...)`;
  - `extract_images_from_papers(...)` now skips rendered main crops that still look like page fragments when usable regions already exist;
  - candidate quality/ranking/debug output now includes fragment-risk penalties.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression coverage for skipping page-fragment-like rendered mains while still keeping mains when no regions exist.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the stricter rendered-fragment filtering behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.89` synchronization entry.

---

## DIALOG-093 (2026-04-15)

### 1) Current Goal
- Inspect the real assigned images in the final PPT after the stricter rendered-fragment filter and remove remaining bad assignments caused by unique-image pressure.

### 2) Completed Key Steps
- Inspected the actual assigned image paths from the normalized plan of the latest `curator.pdf` reruns.
- Confirmed the remaining issue was no longer broad candidate-pool pollution:
  - the problem had narrowed to later module-C slides consuming leftover high-fragment rendered main crops because cleaner regions were already used earlier.
- Updated assignment behavior so high-fragment rendered main crops are treated as unsafe inventory/capacity.
- The runtime now proactively generates fallback figures when the remaining unique pool is numerically sufficient but visually too reliant on page-like rendered mains.
- Re-ran focused tests and another real `curator.pdf` assignment rerun.
- Verified the final assigned image set improved further:
  - the previously bad `slide 19` assignment switched away from the `page 9` rendered main crop to a rendered region;
  - only one high-fragment rendered main crop remained assigned in the final deck.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added `is_high_fragment_risk_asset(...)`;
  - `assign_images(...)` now accounts for high-fragment rendered mains when deciding whether to generate fallback figures.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression coverage ensuring assignment triggers canvas fallback when only high-fragment rendered main crops are available.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synced docs to the new assignment-stage unsafe-capacity behavior.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.90` synchronization entry.

---

## DIALOG-094 (2026-04-20)

### 1) Current Goal
- Fix the two code-review findings:
  - keep Bing web-image temporary files under `ppt_agent/artifacts`;
  - synchronize `--image-max-regen` docs with runtime default/range.
- Resolve the current environment issue where missing `langgraph` caused pytest collection to fail.

### 2) Completed Key Steps
- Updated Bing web-image download temp-file creation to use the Bing artifact directory.
- Added a minimal local `StateGraph` fallback in `ppt_graph.py` for environments without the optional `langgraph` package.
- Updated docs so `--image-max-regen` is consistently documented as default `3` and valid range `1..3`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - `fetch_bing_images(...)`: `NamedTemporaryFile(...)` now uses `dir=str(output_dir)` and the chosen image suffix, keeping temp downloads in artifacts.
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - module import now catches missing `langgraph` and provides a local fallback supporting `add_node`, `add_edge`, `add_conditional_edges`, `set_entry_point`, `compile()`, and `invoke(...)`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synchronized artifact-temp, fallback-runner, and `--image-max-regen` documentation.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.91` synchronization entry.

---

## DIALOG-095 (2026-04-20)

### 1) Current Goal
- Resolve three code-review findings:
  - prevent checkpoint JSON from persisting nested `args.api_key`;
  - skip unreadable or mislabelled local/web image candidates before render-time use;
  - fix the missing `Any` import used by `ImageAsset.debug_info`.

### 2) Completed Key Steps
- Hardened graph checkpoint serialization so `argparse.Namespace` and `SimpleNamespace` values redact `api_key` fields.
- Added a loadable-image validation helper and applied it to local image collection plus Bing/Wikimedia downloaded assets.
- Initialized Bing download temp-path cleanup per URL and kept failed invalid downloads from entering the candidate list.
- Added regression tests for nested checkpoint secret redaction, invalid Wikimedia downloads, and invalid local image files.
- Ran the combined unittest suites successfully.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - `_serialize_graph_value(...)`: redacts `api_key` inside `argparse.Namespace` and `SimpleNamespace`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - imports `Any`;
  - added `is_loadable_image_file(...)`;
  - `collect_images(...)`, `fetch_wikimedia_images(...)`, and `fetch_bing_images(...)` skip invalid image payloads before indexing.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - expanded checkpoint secret regression coverage to include `args.api_key`.
- `/E:/workspace/agentdemo/ppt_agent/test_web_image_fetch.py`
  - added invalid local/downloaded image regression coverage.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synchronized checkpoint-secret and image-validation documentation.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.92` synchronization entry.

---

## DIALOG-096 (2026-04-20)

### 1) Current Goal
- Supplement project dependencies so a fresh environment can run the configured test harness.

### 2) Completed Key Steps
- Reviewed current imports and `requirements.txt`.
- Identified `pytest` as a required project dependency because the repo ships `pytest.ini` and docs reference default pytest behavior.
- Kept `pytesseract` out of required dependencies because OCR is opportunistic and gracefully skipped when unavailable.
- Synchronized dependency docs.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/requirements.txt`
  - added `pytest>=8.0.0`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
  - clarified that requirements include runtime dependencies plus the pytest runner, while OCR via `pytesseract` is optional.
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synchronized dependency and optional OCR notes.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.93` synchronization entry.

---

## DIALOG-097 (2026-04-20)

### 1) Current Goal
- Install and configure OCR support with Python `pytesseract` and the system Tesseract binary.

### 2) Completed Key Steps
- Installed `pytesseract==0.3.13` into the project virtual environment.
- Verified the existing user-level Tesseract install:
  - `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`
  - version `5.4.0.20240606`
  - `chi_sim` and `eng` are available among the installed language packs.
- Added automatic Tesseract command discovery to the OCR path.
- Verified OCR end-to-end with a generated test image under `artifacts/test_tmp`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/requirements.txt`
  - added `pytesseract>=0.3.13`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added `configure_pytesseract_command(...)`;
  - `extract_image_ocr_text(...)` now configures `pytesseract.pytesseract.tesseract_cmd` before OCR.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added regression coverage for `TESSERACT_CMD` env override.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - documented Python OCR dependency, system binary path, and auto-discovery order.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.94` synchronization entry.

---

## DIALOG-098 (2026-04-21)

### 1) Current Goal
- Resolve code-review findings and open questions around artifact containment, resume behavior, and hard-rule pass/fail semantics.

### 2) Completed Key Steps
- Added safe single-directory-name validation for both new run ids and resume run ids.
- Added resolved-path containment checks so run directories and checkpoint loads stay under `artifacts/runs`.
- Constrained `PPT_IMAGE_DEBUG_REPORT` so image candidate debug output cannot be redirected outside `ppt_agent/artifacts`.
- Removed mid-run resume `--output` override to keep attempt and final output names consistent with the checkpoint state.
- Updated hard-rule blocking semantics:
  - any rendered text/image overlap is blocking;
  - small-font and repeated-title findings remain threshold-based warnings until their explicit limits are reached.
- Added regression tests for run-id traversal rejection, unsafe debug-report rejection, resume output preservation, and overlap blocking.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py`
  - added `validate_run_id_value(...)`;
  - `prepare_run_context(...)` now validates explicit run ids and verifies run-dir containment;
  - `collect_candidate_images(...)` now constrains `PPT_IMAGE_DEBUG_REPORT`.
- `/E:/workspace/agentdemo/ppt_agent/ppt_graph.py`
  - `load_latest_graph_checkpoint(...)` validates resume run ids and checkpoint containment;
  - `run_langgraph(...)` no longer applies a fresh `--output` override while resuming.
- `/E:/workspace/agentdemo/ppt_agent/ppt_review.py`
  - `_is_hard_rule_blocking(...)` now blocks on any overlap and threshold-blocks small-font/title-repeat issues.
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added focused regression coverage for the new guardrails.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - synchronized artifact-containment, resume-output, and hard-rule semantics documentation.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.95` synchronization entry.

---

## DIALOG-099 (2026-04-21)

### 1) Current Goal
- Add the follow-up smoke-style regression for filename-only `PPT_IMAGE_DEBUG_REPORT` behavior.

### 2) Completed Key Steps
- Added a focused test proving `PPT_IMAGE_DEBUG_REPORT=debug.jsonl` writes to the current run image artifact directory.
- Kept the test robust when a developer already has `debug.jsonl` in the working directory.
- Synchronized documentation to mention both unsafe absolute-path rejection and filename-only placement coverage.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/ppt_agent/test_agent_logic.py`
  - added `test_collect_candidate_images_writes_filename_only_debug_report_under_artifacts`.
- `/E:/workspace/agentdemo/ppt_agent/README.md`
- `/E:/workspace/agentdemo/ppt_agent/logic.md`
- `/E:/workspace/agentdemo/ppt_agent/logic_zh.md`
- `/E:/workspace/agentdemo/ppt_agent/skill.md`
- `/E:/workspace/agentdemo/ppt_agent/skill_zh.md`
  - documented the new filename-only debug-report regression coverage.
- `/E:/workspace/agentdemo/ppt_agent/log.md`
  - recorded the `v1.1.96` synchronization entry.

