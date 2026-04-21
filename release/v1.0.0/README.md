# LLM PPT Agent (DeepSeek)

Generate research PPT from paper + images, then run LLM quality review and iterative regeneration.

## Features
- Four-module structure (A/B/C/D)
- LLM-generated slide text
- Figure caption + rationale + point-to-figure-part mapping
- Post-generation quality review by LLM
- Regeneration with feedback until pass or user-defined max retries

## Install
```bash
pip install -r requirements.txt
```

## Run (project real sample files)
From `E:\workspace\agentdemo`:

```powershell
python .\agent1\ppt_agent.py `
  --title "Curator 璁烘枃缁勪細姹囨姤" `
  --paper ".\agent1\fodder\curator.pdf" `
  --image-dir ".\agent1\fodder\image" `
  --output ".\result_final.pptx" `
  --model "deepseek-reasoner" `
  --base-url "https://api.deepseek.com" `
  --language "zh-CN" `
  --total-slides 32 `
  --max-regen 8 `
  --footer-text "Internal Use Only"
```

If `--api-key` is not provided, the program prompts for DeepSeek API key at runtime.

## Args (aligned with code)
- `--title`: deck title
- `--papers` / `--paper`: paper file(s), supports `.pdf/.txt/.md`
- `--images-dir` / `--image-dir`: image directory
- `--output`: output pptx path
- `--api-key`: DeepSeek API key (optional; prompt if omitted)
- `--model`: model name (default `deepseek-reasoner`)
- `--base-url`: API base URL (default `https://api.deepseek.com`)
- `--language`: output language (default `zh-CN`)
- `--total-slides`: total slide count (default `32`, must be `>=27`)
- `--max-regen`: max regeneration attempts (default `5`, user-defined, must be `>=1`)
- `--footer-text`: footer text
- `--font-cn`: Chinese font (default `Microsoft YaHei`)
- `--font-en`: English font (default `Calibri`)

## Quality loop
Per attempt:
1. Generate plan with LLM
2. Render attempt PPT
3. Evaluate quality with LLM
4. If failed, feed suggestions back and regenerate

Stop when:
- review passed, or
- reaching user-defined `--max-regen`

## Outputs
- Final PPT: `--output`
- Attempt PPTs: `output.attemptN.pptx`
- Review JSONs: `output.eval_attemptN.json`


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
