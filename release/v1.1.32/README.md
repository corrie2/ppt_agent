# LLM PPT Agent (Gemini/DeepSeek/Kimi)

Generate a research PPT from paper + image assets, then run LLM quality review and iterative regeneration.

## Fixed Output Directories
- PPT outputs:
  - `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
- Evaluation JSON outputs:
  - `E:\\workspace\\agentdemo\\agent1\\output\\json`

Notes:
- `--output` is treated as output file name.  
  Example: `--output result_final.pptx` -> final file becomes  
  `E:\\workspace\\agentdemo\\agent1\\output\\ppt\result_final.pptx`

## Features
- LLM-generated slide text from paper evidence
- SIGMOD-style narrative flow enforced in generation and review
- Language-consistent generation/review/render (e.g., `--language zh-CN` keeps human-facing content in Chinese)
- Optional image per slide (`use_image`): image is not mandatory on every slide
- Stricter image-text alignment: when a slide uses image, text must explain that image
- Module C is experiment-focused:
  - each slide in module C corresponds to one paper experiment
  - each module C slide must include image evidence
  - each module C slide must include explicit experiment conclusion text
- Image coverage policy:
  - excluding title/module-divider pages, no-image pages are capped at 3
  - agent prefers image-folder assets and paper figure/table references
  - each image is used at most once across content slides
  - if local images are insufficient, optional web search can download supplemental images
  - if images are still insufficient, agent auto-generates placeholder figures to avoid runtime failure
  - generated-image loop is decoupled from `ppt_agent.py`:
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
- Quality loop: generate -> evaluate -> regenerate

## Install
```bash
pip install -r requirements.txt
```

## Run (project sample data)
Run from `E:\workspace\agentdemo`.
Quick script: `powershell -ExecutionPolicy Bypass -File .\agent1\quick.ps1`

Pre-check:
- ensure `.\agent1\fodder\curator.pdf` exists
- ensure `.\agent1\fodder\image` exists and contains enough images
- set API key (recommended):
  - PowerShell: `$env:KIMIAPIKEY = "your_key"`

Recommended command (local images only):

```powershell
python .\agent1\ppt_agent.py `
  --title "1234" `
  --paper ".\agent1\fodder\123.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output "123_3.pptx" `
    --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

If local images are not enough, enable web image supplement:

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

Output locations:
- final PPT: `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_name>.pptx`
- attempt PPT: `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_stem>.attemptN.pptx`
- eval JSON: `E:\\workspace\\agentdemo\\agent1\\output\\json\<output_stem>.eval_attemptN.json`
- auto-drawn fallback images (when unique images are insufficient):
  - `E:\\workspace\\agentdemo\\agent1\\output\\auto_drawn_images`
- auto-drawn image evaluation JSON:
  - `E:\\workspace\\agentdemo\\agent1\\output\\json\image_eval\<image_stem>.eval_attemptN.json`

Runtime model/key selection policy:
1. program lists non-empty environment variables whose names match `API_KEY`/`APIKEY`
2. user selects one key name by number at runtime
3. if skipped, user can input key manually
4. if still empty, fallback to `--api-key`

## Args
- `--title`
- `--papers` / `--paper`
- `--images-dir` / `--image-dir`
- `--output` (file name or file path; final storage still goes to fixed PPT directory)
- `--api-key` (fallback when env selection and manual input are both skipped)
- `--model` (empty means runtime selection from provider official-doc list)
- `--base-url` (empty means provider default base URL)`r`n- `--language`
  - controls both generation language and rendered label language
  - `zh-CN` uses Chinese labels/content; non-zh defaults to English labels/content
- `--total-slides` (>= 27)
- `--max-regen` (>= 1)
- `--llm-max-retries` (>= 1, default: 6)
- `--llm-timeout-sec` (>= 30, default: 180)
- `--image-max-regen` (>= 1, default: 5)
- `--allow-web-images` (optional; fetch supplemental images from web)
- `--web-image-max` (max supplemental web images; default: 20)
- `--footer-text`
- `--font-cn`
- `--font-en`

## Generation-Evaluation Loop
Per attempt:
1. Generate plan with LLM
   - transient LLM failures (e.g. 502/503/504, timeout, 429, connection issue) are auto-retried with exponential backoff
2. Normalize and image-match (auto-repair sparse bullets and under-filled module slide counts)
   - if image match is weak, slide automatically falls back to text-only mode to avoid wrong figure-text pairing
3. Render attempt PPT
4. Evaluate with LLM
5. If failed, feed suggestions into next attempt

Language consistency is part of review criteria, so off-language outputs are less likely to pass.
Visual aesthetics and layout risks are also part of review criteria, including overlap risk, spacing balance, and text density.
SIGMOD flow fitness is also reviewed (stage continuity and deck-level progression).
SIGMOD stage markers are no longer rendered on slides.
Experiment-module quality is reviewed as a hard criterion.
Image-coverage cap (<=3 no-image non-divider slides) is also reviewed.
Image-uniqueness policy (one image at most once) is also reviewed.

Stop when:
- evaluation passed, or
- attempt reaches user-defined `--max-regen`

If LLM upstream is unstable (timeout/5xx), you can raise:
- `--llm-max-retries`
- `--llm-timeout-sec`

## Artifacts
- Final PPT:  
  `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_name>.pptx`
- Attempt PPTs:  
  `E:\\workspace\\agentdemo\\agent1\\output\\ppt\<output_stem>.attemptN.pptx`
- Evaluation JSON:  
  `E:\\workspace\\agentdemo\\agent1\\output\\json\<output_stem>.eval_attemptN.json`

## Related Docs
- `agent1/logic.md`
- `agent1/log.md`
- `agent1/history.md`
- `agent1/skill.md`
- `agent1/skill_zh.md`



## Project Layout Note (2026-03-07)
- Project runtime assets are now under `agent1/`:
  - sample data: `agent1/fodder`
  - generated artifacts: `agent1/output`
  - session docs: `agent1/AGENTS.md`, `agent1/bug.md`, `agent1/bug_fix.md`, `agent1/bug_log.md`

## Runtime Provider/Model Selection Update (2026-03-07)
This section supersedes earlier Kimi-only default notes.

Current runtime order:
1. Choose provider: `gemini` / `deepseek` / `kimi`
2. Choose model from built-in official-doc model list of that provider
3. Choose API key from environment variables (`API_KEY`/`APIKEY`, provider-matching names shown first)
4. If skipped, allow manual input
5. If still empty, fallback to `--api-key`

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
