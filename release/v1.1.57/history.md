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
  - `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_stem>.attemptN.pptx`
  - `E:\\workspace\\agentdemo\\agent1\\output\\json\<output_stem>.eval_attemptN.json`
- Synced documentation to code:
  - updated `README.md`
  - added/updated `logic.md`
  - created `skill.md` and `skill_zh.md`.
- Standardized output directories:
  - PPT -> `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
  - Eval JSON -> `E:\\workspace\\agentdemo\\agent1\\output\\json`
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
  - output routing:
    - attempt/final PPT files -> `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
    - eval JSON files -> `E:\\workspace\\agentdemo\\agent1\\output\\json`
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

---

## DIALOG-002 (2026-03-03)

### 1) Current Goal
- Finalize output-path policy so generated artifacts are stored in fixed directories:
  - PPT -> `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
  - Evaluation JSON -> `E:\\workspace\\agentdemo\\agent1\\output\\json`
- Sync this change across all documentation files.

### 2) Completed Key Steps
- Updated code to enforce fixed output directories for both final/attempt PPT files and eval JSON files.
- Ensured output directories are auto-created when missing.
- Rewrote/updated markdown docs to align with new output-path behavior:
  - `README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `log.md`, `history.md`.
- Created release snapshot `v1.1.0` and logged corresponding changes.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - Added output dir constants:
    - `OUTPUT_PPT_DIR`
    - `OUTPUT_JSON_DIR`
  - `main()`:
    - resolve `--output` as output file name
    - route final/attempt PPT to `output/ppt`
    - route eval JSON to `output/json`
    - ensure both directories exist
  - unchanged quality loop behavior: generate -> evaluate -> regenerate.
- `/E:/workspace/agentdemo/agent1/README.md`
  - rewritten; now explicitly documents fixed output directories and artifact naming.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - updated runtime flow and artifacts section to fixed output directories.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - added output directory slots and persistence targets.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synchronized Chinese template with same output directory policy.
- `/E:/workspace/agentdemo/agent1/log.md`
  - added `v1.1.0` entry matching this change set.
- `/E:/workspace/agentdemo/agent1/release/v1.1.0/*`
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
- Synced docs: `agent1/AGENTS.md`, `history.md`, `log.md`, `logic.md`, `README.md`, `skill.md`, `skill_zh.md`.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - new language utility helpers
  - `build_plan_with_llm(...)`: explicit target-language constraints
  - `normalize_plan(raw, total_slides, language)`: localized fallback text
  - `evaluate_ppt_quality(..., language)`: language-consistency review criterion
  - `add_footer(..., language)` and `render_ppt(...)`: localized UI labels for zh/en
  - `main()`: pass `language` into normalize/evaluate calls
- `/E:/workspace/agentdemo/agent1/AGENTS.md`
  - added permanent rule: code changes must sync related md files in same turn
- `/E:/workspace/agentdemo/agent1/*.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `parse_args()`: `--model` default changed to `deepseek-v3.2-thinking`
- `/E:/workspace/agentdemo/agent1/README.md`
  - sample command and args docs updated to new default model
- `/E:/workspace/agentdemo/agent1/logic.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `get_api_key(cli_key)` priority chain updated
  - `--api-key` help text updated to document fallback priority
- `/E:/workspace/agentdemo/agent1/README.md`
  - API key priority section updated
- `/E:/workspace/agentdemo/agent1/logic.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `normalize_plan(raw, total_slides, language)`:
    - repaired bullets normalization for sparse LLM output;
    - replaced hard-fail on `actual < expected` with deterministic auto-fill slides.
- `/E:/workspace/agentdemo/agent1/release/v1.1.5/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `build_plan_with_llm(...)`: introduced `use_image` field and stricter image-text/logic rules.
  - `normalize_plan(...)`: normalized `use_image` and image fields for optional-image slides.
  - `assign_images(...)`: reliable-match gating; weak match downgrades to text-only.
  - `summarize_plan_for_eval(...)` / `evaluate_ppt_quality(...)`: stricter image-text + deck logic checks.
  - `render_ppt(...)`: text-only slides rendered without right-column figure block.
- `/E:/workspace/agentdemo/agent1/release/v1.1.6/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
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
- `/E:/workspace/agentdemo/agent1/release/v1.1.7/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `add_picture_contain(...)` for non-deforming image layout.
  - `render_ppt(...)` now uses contain-fit placement for divider/content images.
  - removed SIGMOD stage-marker rendering calls from page templates.
- `/E:/workspace/agentdemo/agent1/release/v1.1.8/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `add_text_explain_sketch(...)`.
  - `render_ppt(...)`:
    - removed divider-page image placement;
    - text-only slides can use right-side vector sketch panel.
- `/E:/workspace/agentdemo/agent1/release/v1.1.9/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `build_plan_with_llm(...)`: schema and rules include `experiment_conclusion` and module C experiment constraints.
  - `normalize_plan(...)`: enforces module C image usage and experiment conclusion.
  - `assign_images(...)`: keeps module C slide image mandatory.
  - `render_ppt(...)`: renders experiment conclusion field for module C slides.
  - `evaluate_ppt_quality(...)`: adds module C experiment quality checks.
- `/E:/workspace/agentdemo/agent1/release/v1.1.10/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `build_plan_with_llm(...)`: added no-image cap and figure-source preference rules.
  - `assign_images(...)`: enforces `<=3` no-image non-divider slides globally.
  - `evaluate_ppt_quality(...)`: added image-coverage policy checks.
- `/E:/workspace/agentdemo/agent1/release/v1.1.11/*`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `fetch_wikimedia_images(...)` and helper `safe_stem(...)`.
  - `parse_args()` adds web-image flags.
  - `main()` supports optional online supplemental image download.
  - `assign_images(...)` enforces global image uniqueness across content slides.
  - generation/review prompts include uniqueness policy.
- `/E:/workspace/agentdemo/agent1/requirements.txt`
  - added `requests` dependency for optional web image fetching.
- `/E:/workspace/agentdemo/agent1/release/v1.1.12/*`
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
- `/E:/workspace/agentdemo/agent1/README.md`
  - run example model switched to `deepseek-reasoner`;
  - args section now distinguishes recommended model vs code default.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - parse_args model note updated with recommendation/default distinction.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - model slot/API policy updated to recommended `deepseek-reasoner` with code-default note.
- `/E:/workspace/agentdemo/agent1/release/v1.1.13/*`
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
- `/E:/workspace/agentdemo/agent1/README.md`
  - rewrote `Run (project sample data)` with execution checklist and two run paths.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - added `Operator Run Sample (Project Data)` section with aligned commands.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for run-sample rewrite and output-path alignment.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for the same run-sample rewrite.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - imported `ImageDraw` from PIL.
  - added `draw_placeholder_images(...)`.
  - `assign_images(...)` now auto-fills image capacity gap before assignment continues.
- `/E:/workspace/agentdemo/agent1/README.md`
  - documented auto-draw fallback behavior and output folder.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - added function-level and flow-level notes for auto-draw fallback.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for image-capacity bugfix policy.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for same bugfix.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.15` release log entry.

---

## DIALOG-018 (2026-03-05)

### 1) Current Goal
- Add a quick run script under `agent1` that contains commands from README section `Run (project sample data)`.

### 2) Completed Key Steps
- Created `agent1/quick.ps1`.
- Added active local-image sample command and commented web-image supplement alternative.
- Synced docs to expose this entrypoint and keep records aligned.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/quick.ps1`
  - new quick-run PowerShell script aligned with README sample commands.
- `/E:/workspace/agentdemo/agent1/README.md`
  - added quick script invocation line in run section.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - added quick script invocation in operator sample section.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for quick script update.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for quick script update.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.16` release log entry.

---

## DIALOG-019 (2026-03-06)

### 1) Current Goal
- Improve agent with image quality control for generated images.
- Add `image_evaluation.py` and enforce per-image regenerate loop (max 10) based on LLM review.

### 2) Completed Key Steps
- Added new module `agent1/image_evaluation.py`:
  - calls LLM with image + paper context + slide context;
  - returns structured JSON review (`passed/score/issues/suggestions/summary`).
- Upgraded placeholder image pipeline in `ppt_agent.py`:
  - after each auto-generated image, run LLM image evaluation;
  - if evaluation fails, regenerate image variant and re-evaluate;
  - stop on pass or max 10 attempts per image.
- Added per-image evaluation artifact persistence:
  - `E:\\workspace\\agentdemo\\agent1\\output\\json\image_eval\<image_stem>.eval_attemptN.json`.
- Synced docs and release log for this behavior change.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/image_evaluation.py`
  - new image quality evaluation module using LLM multimodal request.
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - imported image evaluator and added `IMAGE_MAX_REGEN=10`.
  - `draw_placeholder_images(...)` now includes generate-evaluate-regenerate loop.
  - `assign_images(...)` now passes LLM and paper context into auto-draw + evaluation flow.
  - `main()` now builds shared `paper_context` and passes it into assignment stage.
- `/E:/workspace/agentdemo/agent1/README.md`
  - documented auto-generated image evaluation and new image-eval artifact path.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - synced runtime flow and artifacts with per-image quality loop.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended image evaluation sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.17` release log entry.

---

## DIALOG-020 (2026-03-06)

### 1) Current Goal
- Decouple image generation/evaluation/improvement from `ppt_agent.py`.
- Add `image_create.py` and `image_improve.py`, and keep per-image max regenerate count at 10.

### 2) Completed Key Steps
- Added `agent1/image_create.py`:
  - handles generated-image orchestration loop:
    - create image -> evaluate -> improve -> recreate.
- Added `agent1/image_improve.py`:
  - calls LLM to produce actionable image-improvement suggestions from evaluation feedback.
- Kept `agent1/image_evaluation.py` as evaluation module and integrated with new decoupled pipeline.
- Refactored `agent1/ppt_agent.py`:
  - removed in-file generated-image eval loop details;
  - now calls decoupled pipeline when unique image capacity is insufficient.
- Synced docs and release log entries for this decoupling round.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/image_create.py`
  - new generated-image creation/recreation orchestration module.
- `/E:/workspace/agentdemo/agent1/image_improve.py`
  - new LLM improvement suggestion module for generated images.
- `/E:/workspace/agentdemo/agent1/image_evaluation.py`
  - retained as standalone quality-evaluation module used by creation pipeline.
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - assignment path now delegates generated-image lifecycle to `image_create.py`.
- `/E:/workspace/agentdemo/agent1/README.md`
  - documented decoupled image pipeline modules.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - runtime flow updated to modular image pipeline.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended decoupling sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII decoupling sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/image_evaluation.py`
  - fixed API-format compatibility and added robust fallback flow.
- `/E:/workspace/agentdemo/agent1/README.md`
  - documented multimodal-first + metadata-fallback behavior.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - synced evaluation compatibility behavior in runtime logic.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for API-format fix.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for same fix.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - switched default model/base-url to Kimi;
  - updated auth prompt/help text and env-key priority chain.
- `/E:/workspace/agentdemo/agent1/README.md`
  - switched sample commands and API-key guidance to Kimi defaults.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - synced model/base-url defaults and API key priority.
- `/E:/workspace/agentdemo/agent1/quick.ps1`
  - switched sample command to Kimi defaults.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended Kimi switch sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII Kimi switch sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `get_api_key(cli_key)` changed from fixed env priority to runtime env-key selection.
  - `parse_args()` updated `--api-key` help text accordingly.
- `/E:/workspace/agentdemo/agent1/README.md`
  - replaced API-key priority section with runtime selection policy.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - updated input/setup and function-level auth flow description.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - updated API policy and appended sync note for runtime selection.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - added sync note for runtime env-key selection behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `call_llm_json(...)`: added retry/backoff + timeout for transient upstream errors.
  - added constants:
    - `LLM_MAX_RETRIES`
    - `LLM_RETRY_BASE_SEC`
    - `LLM_REQUEST_TIMEOUT_SEC`
- `/E:/workspace/agentdemo/agent1/README.md`
  - generation loop now documents transient LLM auto-retry behavior.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - function-layer and plan-generation sections synced with retry behavior.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for LLM transient-error retry update.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for the same retry update.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `parse_args()` adds `--image-max-regen`.
  - `main()` validates `--image-max-regen >= 1` and passes it into image assignment flow.
  - `assign_images(...)` accepts `image_max_regen` and forwards it to image generation loop.
- `/E:/workspace/agentdemo/agent1/image_create.py`
  - `generate_images_with_quality_loop(...)`: default `max_regen_per_image=5`.
- `/E:/workspace/agentdemo/agent1/README.md`
  - synced feature/args docs to user-configurable image regenerate count.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - runtime flow and function-level logic synced with new CLI control.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for image-regenerate CLI control update.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for same behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `call_llm_json(...)`: configurable retries/timeout + clearer exhausted-retry error.
  - `parse_args()`: new args `--llm-max-retries`, `--llm-timeout-sec`.
  - `main()`: validates and passes retry/timeout settings into generation and evaluation paths.
  - `build_plan_with_llm(...)` and `evaluate_ppt_quality(...)`: accept and forward LLM retry/timeout config.
- `/E:/workspace/agentdemo/agent1/README.md`
  - added args docs and tuning note for unstable upstream timeout scenarios.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - runtime and function-level docs synced with configurable LLM resilience controls.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for timeout/retry CLI controls.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for same behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.24` release log entry.



---

## DIALOG-027 (2026-03-07)

### 1) Current Goal
- Reorganize project layout by moving root bug/docs/data/output assets into `agent1`.
- Update markdown and code path references to the new locations.

### 2) Completed Key Steps
- Moved files into `agent1`:
  - `bug.md`, `bug_fix.md`, `bug_log.md`, `AGENTS.md`.
- Moved folders into `agent1`:
  - `fodder`, `output`.
- Updated path references across markdown and code:
  - output root -> `E:\workspace\agentdemo\agent1\output\...`
  - sample input path -> `.\agent1\fodder\...`
  - AGENTS reference -> `agent1/AGENTS.md`
  - bug archive script paths -> `agent1\bug*.md`.
- Synced required docs in same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `OUTPUT_PPT_DIR` and `OUTPUT_JSON_DIR` updated to `agent1/output`.
- `/E:/workspace/agentdemo/archive_bug.ps1`
  - bug/fix/log file targets updated to `agent1\bug.md`, `agent1\bug_fix.md`, `agent1\bug_log.md`.
- `/E:/workspace/agentdemo/agent1/README.md`
  - output and sample run paths updated to `agent1/output` and `agent1/fodder`.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - runtime artifact and run-example paths updated to `agent1/output` and `agent1/fodder`.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - output path defaults updated to `agent1/output` and sync note appended.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - output path defaults updated and ASCII sync note appended.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- Synced agent1 markdown docs in the same turn.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `PROVIDER_SPECS`
  - added `choose_provider(...)` and `choose_model(...)`
  - changed `get_api_key(...)` signature to include provider context
  - updated `parse_args()` for `--provider/--model/--base-url`
  - updated `main()` selection order and provider-based base-url resolution
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended runtime multi-provider selection note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended section documenting new selection order and provider defaults.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended multi-provider sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.26` log entry.

---

## DIALOG-029 (2026-03-07)

### 1) Current Goal
- Align all active markdown documentation under `agent1` with current runtime code behavior.

### 2) Completed Key Steps
- Performed root-level markdown consistency pass for:
  - `AGENTS.md`, `README.md`, `logic.md`, `skill.md`, `skill_zh.md`, `history.md`, `log.md`.
- Removed/overrode stale Kimi-only default statements where they conflicted with current multi-provider runtime flow.
- Kept release snapshots (`agent1/release/*`) unchanged as historical records.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/README.md`
  - aligned title/args/run guidance with runtime provider-first selection flow.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - aligned runtime descriptions with current `choose_provider -> choose_model -> get_api_key` order.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - aligned skill template defaults from Kimi-only to multi-provider runtime selection.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync alignment note for multi-provider runtime behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - refreshed `PROVIDER_SPECS['kimi']['models']` list.
- `/E:/workspace/agentdemo/agent1/README.md`
  - added explicit provider model candidate list section.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - added provider model candidates under multi-provider runtime section.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended Moonshot model-list refresh sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for same refresh.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `fetch_available_models(...)`
  - added `ensure_model_access(...)`
  - `main()` now validates chosen model against current key before first LLM request.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended model-access validation note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended model-permission guard section.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for model-access validation fix.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `choose_model(...)` now supports dynamic list argument.
  - `main()` now fetches `/models` with selected key before model selection.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended dynamic model-list selection note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended dynamic `/models` selection section.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/test_web_image_fetch.py`
  - new test module covering mocked/live web-image-fetch behavior.
- `/E:/workspace/agentdemo/agent1/README.md`
  - added test run instructions.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - added test coverage section for web image fetch.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended test sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `MODEL_ALIASES` for Kimi legacy names.
  - `choose_model(...)` now applies alias mapping for CLI/manual model input.
  - `ensure_model_access(...)` now normalizes model alias before permission check.
  - `fetch_available_models(...)` timeout branch now prints clearer base_url vs network hint.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended alias/timeout clarification section.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended implementation detail section.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `ensure_model_access(...)` now keeps dynamic-list selections unchanged.
  - alias mapping in access-check path is fallback-only.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended Kimi dynamic-selection fix section.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended alias-precedence implementation details.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note for alias-precedence fix.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note for same fix.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `LLM_MAX_RETRIES` changed from `4` to `2`.
  - `--llm-max-retries` default changed from `6` to `2`.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended default retry update note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended runtime default update details.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/image_create.py`
  - added per-slide context extraction for image generation.
  - added LLM visual-spec generation (`_generate_visual_spec_with_llm`).
  - replaced static placeholder loop with score-threshold loop (`score >= 80` pass condition).
  - added best-of-attempt selection (highest score within max 3 attempts).
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `--image-max-regen` default changed to `3`.
  - `--image-max-regen` validation changed to `[1, 3]`.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended LLM image generation upgrade note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended image score-select loop details.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `call_llm_json(...)`:
    - added Moonshot `/responses` bypass
    - added timeout-like error detection
    - added one final extended-timeout fallback attempt before hard-fail
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended timeout robustness update note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended implementation behavior note.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `compact_text_for_llm(...)`.
  - added length-budget constants for prompt components.
  - `build_plan_with_llm(...)`: compacts paper text, image name list, and feedback.
  - `evaluate_ppt_quality(...)`: compacts summary text.
  - `main()`: compacts image-pipeline `paper_context`.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended request-length control update.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended implementation detail section.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/image_create.py`
  - added SVG/vector artifact generation helpers.
  - generation loop now persists `.vector.json` and `.svg` for selected best candidate.
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `assign_images(...)` now sets `vector_spec_path` when vector sidecar exists.
  - added `add_vector_figure_from_spec(...)` for vector drawing on slides.
  - `render_ppt(...)` now prefers vector-spec drawing before raster picture fallback.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended vector drawing upgrade note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended vector rendering pipeline details.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - added `choose_kimi_thinking_mode(...)`.
  - added `--kimi-thinking` parser arg.
  - `call_llm_json(...)` now supports optional thinking parameter passthrough.
  - main flow now resolves and propagates `kimi_thinking_enabled`.
- `/E:/workspace/agentdemo/agent1/image_create.py`
  - thinking flag propagated through visual-spec generation and image loop.
- `/E:/workspace/agentdemo/agent1/image_evaluation.py`
  - thinking flag passthrough for responses/chat calls.
- `/E:/workspace/agentdemo/agent1/image_improve.py`
  - thinking flag passthrough for chat call.
- `/E:/workspace/agentdemo/agent1/README.md`
  - appended Kimi thinking switch usage note.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended runtime switch details.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - `get_api_key(...)` preferred key order now starts with Moonshot key names.
- `/E:/workspace/agentdemo/agent1/README.md`
  - run pre-check env example switched to `MOONSHOT_API_KEY`.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - appended auth key-name sync note.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - appended sync note.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - appended ASCII sync note.
- `/E:/workspace/agentdemo/agent1/log.md`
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
- Moved the default artifact root into `agent1/artifacts`.
- Aligned per-run artifact structure to include `logs/run.log` and `images/local_index.json`.

## Sync Note (2026-03-18, Non-Interactive Defaults + Test Harness Cleanup)
- `choose_provider(...)`, `choose_model(...)`, and `choose_kimi_thinking_mode(...)` now explicitly handle non-interactive / EOF cases and auto-select safe defaults instead of blocking on `input()`.
- Runtime no longer fetches `/models` twice during startup; the model list fetched in `main()` is now reused by `ensure_model_access(...)`.
- `assign_images(...)` now reuses per-slide query embedding/token preprocessing during image scoring instead of recomputing the same query features for every candidate image.
- `fetch_wikimedia_images(...)` now writes temporary download files under the target output directory, avoiding permission failures from system temp paths in restricted environments.
- Test harness cleanup:
  - added `pytest.ini` to ignore archived `release/` test trees and disable `cacheprovider` warnings in this environment;
  - `test_web_image_fetch.py` currently writes temporary artifacts under `agent1/.test_tmp` because `E:\workspace\agentdemo\temp` is not writable in the current environment.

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
- Historical runs under repository-root `E:\workspace\agentdemo\artifacts\runs` were migrated into `E:\workspace\agentdemo\agent1\artifacts\runs`.
- Repository-root `artifacts/` was removed.
- Output lookup is now unified to `agent1/artifacts` only.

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
- Review `agent1` and add a dedicated `details.md` that explains the real logic framework in ReAct form.

### 2) Completed Key Steps
- Reviewed the active runtime modules:
  - `ppt_pipeline.py`
  - `ppt_repair.py`
  - `ppt_review.py`
  - `ppt_agent.py`
- Confirmed the active architecture split:
  - `ppt_pipeline.py` is the full entry,
  - `ppt_agent.py` is render-only.
- Added `agent1/details.md` to express the runtime as:
  - `Observe -> Reason -> Act -> Reflect`.
- Synced maintained docs so the new review document is discoverable.

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/details.md`
  - new ReAct-oriented framework document for agent review.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - corrected active entry wording and linked the ReAct view.
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
  - added aligned Chinese note for the active entry split and new details doc.
- `/E:/workspace/agentdemo/agent1/README.md`
  - added architecture-doc pointers.
- `/E:/workspace/agentdemo/agent1/skill.md`
  - added architecture-review reference.
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - added aligned Chinese reference.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended release-log entry for this documentation review round.

---

## DIALOG-044 (2026-04-07)

### 1) Current Goal
- Clarify the current `agent1` workflow in `details.md` and add an explicit workflow diagram.

### 2) Completed Key Steps
- Rewrote `agent1/details.md` around the real active workflow rather than a short review note.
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
- `/E:/workspace/agentdemo/agent1/details.md`
  - rewritten to explain the current workflow clearly and include the workflow diagram.
- `/E:/workspace/agentdemo/agent1/history.md`
  - appended this session record.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.42` release log entry for the documentation clarification round.

---

## DIALOG-045 (2026-04-07)

### 1) Current Goal
- Fix four review findings in `agent1`:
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
- Verified with `pytest agent1/test_agent_logic.py agent1/test_web_image_fetch.py -q`:
  - `8 passed, 1 skipped`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_repair.py`
  - fixed Chinese fallback strings and module C auto-fill image behavior.
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - `get_api_key(...)` now gives `--api-key` strict priority.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - hard-rule review now inspects full-deck placeholder/overflow/font issues.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added regression tests for the repaired behaviors.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.43` release log entry.
- `/E:/workspace/agentdemo/.learnings/ERRORS.md`
  - recorded the hard-rule placeholder-detection lesson.

---

## DIALOG-046 (2026-04-08)

### 1) Current Goal
- Fix the next review round findings in `agent1`:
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_agent.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - shortage policy now preserves module C image-required slides through fallback generation.
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - simplified into a render-only wrapper that delegates to `ppt_pipeline.render_ppt(...)`.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - switched fixtures to proper UTF-8 Chinese and added module C shortage / render-only regression tests.
- `/E:/workspace/agentdemo/agent1/README.md`
  - clarified that `ppt_agent.py` delegates rendering to the shared pipeline renderer.
- `/E:/workspace/agentdemo/agent1/logic.md`
  - corrected the current active entrypoint wording and documented the render-only delegation rule.
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
  - clarified that render-only now reuses `ppt_pipeline.render_ppt(...)`.
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the new render-only delegation and test coverage expectations.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_agent.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - render-only now shares output-name normalization with the full pipeline and rejects invalid top-level plan shapes early.
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - weak-match image downgrades now leave explicit policy traces for downstream review.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added real render-only smoke coverage and weak-match policy-reason regression.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the new render-only/output/policy-trace behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - separated supply-gap handling from true weak-match downgrades.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - plan summary and review prompt now include deck-level weak-match downgrade context.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added supply-gap/canvas-fallback and weak-match summary regressions.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the updated image-policy semantics.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - records divider-image assignments inside `image_policy_report`.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - includes divider-image assignments in plan-review summary text.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added divider-image summary regressions.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the divider-image visibility update.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - now reports divider/content duplicate image assets in `image_policy_report`.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - plan summary now exposes divider/content overlap directly.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added divider/content overlap regressions.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the divider/content reuse visibility update.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - divider-image selection now prefers unused assets after content-slide assignment.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - continues to expose divider/content overlap in summary.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added de-dup preference and unavoidable-overlap regressions.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the active divider de-dup policy.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - divider-image selection now allows quality-gap-driven reuse fallback and explicitly labels pool-exhausted reuse.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - summary and prompt now recognize `reuse_reason=quality_gap`.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added quality-gap divider-reuse regressions.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the new quality-gap reuse rule.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - divider assignment now reports quality-compromise metadata.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - summary now exposes divider-quality compromise fields.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added divider-quality-compromise regressions.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the divider-quality visibility update.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - added `--divider-reuse-quality-gap-threshold`, validated it, stored it in runtime metadata, and passed it into `assign_images(...)`.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added threshold-override regression coverage for divider reuse.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the new configurable-threshold behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py agent1/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - `assign_images(...)` now uses an attempt-local working image pool and reports divider quality compromise from the actual score gap.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added regressions for non-mutating fallback pools and threshold-independent quality-compromise visibility.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the retry-isolation and quality-compromise semantics.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py agent1/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - `--skip-review` runs now persist `review_skipped=true` and `passed=false`.
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - hard-rule placeholder leakage is now counted once per slide.
- `/E:/workspace/agentdemo/agent1/ppt_agent.py`
  - render-only entry now validates nested `modules[].slides[]` structure.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added regressions for all three behaviors.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the new semantics and validation notes.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py agent1/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_review.py`
  - placeholder detection now matches normal UTF-8 Chinese `自动补齐页`.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - placeholder tests now use UTF-8 Chinese fixtures and cover Chinese-only placeholder detection plus divider-threshold CLI persistence/validation.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the UTF-8 placeholder and CLI-threshold coverage notes.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/test_agent_logic.py agent1/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - `build_run_id(...)` now uses sub-second detail and extra entropy; numeric runtime arg validation now runs before side-effectful setup.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added regressions for rapid run-id uniqueness and side-effect-free invalid threshold rejection.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the run-id and early-validation behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/ppt_repair.py agent1/test_agent_logic.py agent1/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_repair.py`
  - active zh repair helpers now emit normal UTF-8 visual-evidence text.
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - `prepare_run_context(...)` now rejects explicit `--run-id` reuse when the target run directory already exists.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added regressions for UTF-8 zh repair-helper output and duplicate run-id rejection.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the UTF-8 repair-helper and explicit run-id guard behavior.
- `/E:/workspace/agentdemo/agent1/log.md`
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
  - `python -m unittest agent1.test_agent_logic agent1.test_web_image_fetch`
  - `python -m py_compile agent1/ppt_pipeline.py agent1/ppt_review.py agent1/ppt_repair.py agent1/test_agent_logic.py agent1/ppt_agent.py`

### 3) Key Files and Change Points
- `/E:/workspace/agentdemo/agent1/ppt_repair.py`
  - fixed `repair_report` labeling for auto-filled vs rewritten image-part mappings.
- `/E:/workspace/agentdemo/agent1/ppt_pipeline.py`
  - moved `--total-slides` validation into the early no-side-effect runtime preflight.
- `/E:/workspace/agentdemo/agent1/test_agent_logic.py`
  - added regressions for both behaviors.
- `/E:/workspace/agentdemo/agent1/README.md`
- `/E:/workspace/agentdemo/agent1/logic.md`
- `/E:/workspace/agentdemo/agent1/logic_zh.md`
- `/E:/workspace/agentdemo/agent1/skill.md`
- `/E:/workspace/agentdemo/agent1/skill_zh.md`
  - synced the repaired semantics and early validation note.
- `/E:/workspace/agentdemo/agent1/log.md`
  - appended `v1.1.57` release log entry.
