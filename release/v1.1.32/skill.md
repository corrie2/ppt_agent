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
- `{{OUTPUT_PPT_DIR}}` (default: `E:\\workspace\\agentdemo\\agent1\\output\\ppt`)
- `{{OUTPUT_JSON_DIR}}` (default: `E:\\workspace\\agentdemo\\agent1\\output\\json`)

## Role
You are a research-presentation generation agent.
Generate a graduate-level PPT from paper evidence and image assets.

## Narrative Chain (default)
Problem -> Why hard -> Why existing methods fail -> Core design -> Algorithm details -> Experimental conclusions -> Insights & limitations

SIGMOD target flow:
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
9. Keep visual guidance subtle and avoid explicit SIGMOD stage markers on rendered slides.
10. Do not distort figures:
   - apply aspect-ratio-preserving contain-fit scaling and centered placement.
11. Big-title pages should remain clean:
   - no images on title/module-divider pages.
12. On text-only explanation slides, add a few lightweight sketches when helpful.
13. Module C must be experiment-only:
   - each slide maps to one experiment in the paper;
   - each slide must include figure evidence;
   - each slide must include an explicit experiment conclusion.
14. Image-coverage hard constraint:
   - excluding title/module-divider pages, no-image slides must be <= 3.
15. Image preference policy:
   - prioritize assets from image folder and paper figure/table references.
16. Image uniqueness policy:
   - each image should be used at most once across content slides.
17. If local image pool is insufficient:
   - allow optional web-image supplementation before assignment.

## Per-Slide Required Fields
For each content slide, output:
1. `use_image` (bool)
1. `sigmod_stage` (string)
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
2. Output review JSON:
   - `passed` (bool)
   - `score` (0-100)
   - `summary`
   - `issues` (list)
   - `suggestions` (list)
3. If failed:
   - feed `issues + suggestions` into next generation as feedback.
4. Stop when:
   - `passed == true`, or
   - `attempt == {{MAX_REGEN}}`

## Artifact Persistence
Per attempt `N`:
- Attempt PPT: `{{OUTPUT_PPT_DIR}}/<output_stem>.attemptN.pptx`
- Review JSON: `{{OUTPUT_JSON_DIR}}/<output_stem>.eval_attemptN.json`
- Final PPT: `{{OUTPUT_PPT_DIR}}/<output_name>.pptx`

## API Policy
- Provider: runtime choice among Gemini / DeepSeek / Kimi (OpenAI-compatible endpoints).
- Runtime defaults are resolved by provider selection:`r`n  - `gemini` -> `https://generativelanguage.googleapis.com/v1beta/openai/``r`n  - `deepseek` -> `https://api.deepseek.com``r`n  - `kimi` -> `https://api.moonshot.cn/v1`
- API key selection:
  1. list all non-empty environment vars matching `API_KEY`/`APIKEY`;
  2. user selects env key name by number;
  3. if skipped, use runtime input;
  4. explicit fallback argument (e.g., `--api-key`).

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
- Enforce SIGMOD presentation flow at per-slide stage granularity (`sigmod_stage`).
- Add lightweight vector elements on each slide:
  - roadmap strip for title/divider
  - stage badge for content slides.

## Sync Note (2026-03-04, Layout Flex Update)
- Removed SIGMOD stage markers from final rendered slides.
- Added adaptive figure rendering: contain-fit + center alignment to avoid deformation.

## Sync Note (2026-03-04, Title/Sketch Update)
- Title/module-divider pages now avoid images.
- Text explanation slides can render lightweight vector sketches to support narration.

## Sync Note (2026-03-04, Experiment Module Update)
- Module C is now enforced as experiment-only slides.
- Added mandatory experiment evidence image and `experiment_conclusion` text per module C slide.

## Sync Note (2026-03-04, Image Coverage Cap Update)
- Enforced hard cap: non-divider no-image slides must be <= 3.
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
- Unified sample outputs to fixed artifact directories under:
  - `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
  - `E:\\workspace\\agentdemo\\agent1\\output\\json`

## Sync Note (2026-03-05, Auto-Draw Fallback Update)
- Bugfix policy update for image assignment:
  - when unique images are insufficient for required image slides, do not fail immediately.
  - auto-generate placeholder figures to fill the capacity gap.
- Existing optional web supplementation remains available via:
  - `--allow-web-images`
  - `--web-image-max`

## Sync Note (2026-03-05, Quick Script Update)
- Added `agent1/quick.ps1` as a runnable shortcut for README project sample data commands.
- Script contains:
  - local-image-only sample run (active),
  - web-image-supplement sample run (commented alternative).

## Sync Note (2026-03-06, Image Evaluation Update)
- Added LLM-based quality evaluation for auto-generated images.
- Per auto-generated image:
  - evaluate against paper correspondence / no fabrication / clarity.
  - regenerate on fail, up to 10 attempts.
- Added standalone module:
  - `agent1/image_evaluation.py`

## Sync Note (2026-03-06, Image Pipeline Decoupling Update)
- Decoupled generated-image lifecycle from `ppt_agent.py` into dedicated modules:
  - `agent1/image_create.py` for image creation/recreation loop orchestration,
  - `agent1/image_evaluation.py` for image quality evaluation,
  - `agent1/image_improve.py` for LLM improvement suggestions.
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
  - `KIMIAPIKEY` -> `KIMI_API_KEY` -> `DEEPSEEK_API_KEY` -> `GEMINI_API_KEY` -> runtime input -> `--api-key`.

## Sync Note (2026-03-06, Runtime API Key Selection Update)
- Changed auth flow from fixed-priority env resolution to user-driven selection.
- Program now lists available env var key names (matching `API_KEY`/`APIKEY`) and asks user to choose one at runtime.
- Fallback chain remains:
  - manual runtime input,
  - then `--api-key`.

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
- Reorganized root assets under `agent1/`:
  - `AGENTS.md`, `bug.md`, `bug_fix.md`, `bug_log.md`, `fodder/`, `output/`.
- Updated default path references to:
  - output: `E:\workspace\agentdemo\agent1\output\ppt` and `...\json`
  - sample data: `.\agent1\fodder\...`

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
  - `agent1/test_web_image_fetch.py`
- Includes mocked stable test and optional live network test.

## Sync Note (2026-03-08, Kimi Alias and Timeout-Hint Fix)
- Added Kimi alias mapping (`kimi-k2.5` -> `kimi-k2-0905-preview`).
- Added clearer timeout hint for `/models` preflight to distinguish network latency from base_url config issues.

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
