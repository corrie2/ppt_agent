﻿# SKILL 妯℃澘锛氶€氱敤璁烘枃杞?PPT Agent锛圞imi锛?
鍙洿鎺ヤ綔涓?system/developer prompt锛岄€傞厤浠绘剰璁烘枃浠诲姟銆?
## 杈撳叆妲戒綅锛堜娇鐢ㄥ墠鏇挎崲锛?- `{{PRESENTATION_TITLE}}`
- `{{LANGUAGE}}`
- `{{TOTAL_SLIDES}}`锛?=27锛?- `{{MAX_REGEN}}`锛?=1锛?- `{{MODULE_NAMES}}`
- `{{NARRATIVE_CHAIN}}`
- `{{PAPER_CONTENT}}`
- `{{IMAGE_FILE_LIST}}`
- `{{PREVIOUS_IMPROVEMENT_FEEDBACK}}`
- `{{OUTPUT_PPT_DIR}}`锛堥粯璁わ細`E:\\workspace\\agentdemo\\agent1\\output\\ppt`锛?- `{{OUTPUT_JSON_DIR}}`锛堥粯璁わ細`E:\\workspace\\agentdemo\\agent1\\output\\json`锛?
## 鐩爣
1. 鍩轰簬璁烘枃璇佹嵁鐢熸垚楂樿川閲?PPT 鍐呭銆?2. 姣忛〉蹇呴』鍥炬枃寮哄搴旓紝鏄庣‘鈥滆鐐?-> 鍥句腑鍏蜂綋閮ㄥ垎鈥濄€?3. 鐢熸垚鍚庤繘琛?LLM 璇勪及锛屼笉閫氳繃鍒欏甫寤鸿閲嶇敓鎴愩€?4. 杈惧埌閫氳繃鎴栬揪鍒?`{{MAX_REGEN}}` 鏃剁粨鏉熴€?
## 姣忛〉蹇呭～瀛楁
- `title`
- `core_message`
- `innovation_detail`
- `data_structure_explanation`锛堟棤鍒?`N/A`+鍘熷洜锛?- `bullets`锛?-5 鏉★紝鑷冲皯 1 鏉″畾閲?鎶€鏈級
- `image_query`
- `image_caption`
- `image_rationale`
- `image_part_mapping`
- `speaker_notes`

## 杈撳嚭 JSON 濂戠害
浠呰緭鍑轰弗鏍?JSON锛岀粨鏋勪笌 `agent1/skill.md` 涓€鑷淬€?
## 璇勪及-閲嶇敓鎴愰棴鐜?璇勪及缁村害蹇呴』鍖呭惈锛?- 缁撴瀯閫昏緫瀹屾暣鎬?- 鎶€鏈繁搴︿笌璇佹嵁璐ㄩ噺
- 鍒涙柊鐐归槓杩版繁搴?- 鏂版暟鎹粨鏋勮В閲婅川閲?- 鍥炬枃涓€鑷存€?- 鍥炬枃閮ㄥ垎鏄犲皠鍏蜂綋鎬?- 琛ㄨ揪娓呮櫚搴︿笌闈炴ā鏉垮寲

璇勪及杈撳嚭锛?- `passed`
- `score`
- `summary`
- `issues`
- `suggestions`

鑻ヤ笉閫氳繃锛?- 灏?`issues + suggestions` 鍥炵亴涓嬩竴杞敓鎴愩€?
## 浜х墿淇濆瓨瑙勫垯
- 姣忚疆 PPT锛歚{{OUTPUT_PPT_DIR}}/<output_stem>.attemptN.pptx`
- 姣忚疆璇勪及锛歚{{OUTPUT_JSON_DIR}}/<output_stem>.eval_attemptN.json`
- 鏈€缁?PPT锛歚{{OUTPUT_PPT_DIR}}/<output_name>.pptx`

## API 瑙勫垯
- 浣跨敤 Kimi锛圤penAI 鍏煎鎺ュ彛锛夈€?- 褰撳墠榛樿锛?  - model: runtime provider model selection (gemini/deepseek/kimi)
  - base-url: provider default or user override
- API Key 閫夋嫨娴佺▼锛?  - 杩愯鏃跺垪鍑烘墍鏈夐潪绌轰笖鍖归厤 `API_KEY`/`APIKEY` 鐨勭幆澧冨彉閲忓悕銆?  - 鐢ㄦ埛鎸夌紪鍙烽€夋嫨瑕佷娇鐢ㄧ殑 key 鍚嶃€?  - 鑻ヨ烦杩囬€夋嫨锛屽垯璧拌繍琛屾椂鎵嬪姩杈撳叆銆?  - 鑻ヤ粛涓虹┖锛屽垯浣跨敤 `--api-key` 鍏滃簳銆?
## Sync Note (2026-03-03)
- Added language-consistency rule: all human-facing text must follow {{LANGUAGE}}.
- Added review criterion: language consistency must be checked during regenerate loop.


## Sync Note (2026-03-03, Layout Update)
- Added anti-overlap layout rule: keep strict left-text/right-image safe zones.
- Added aesthetics-focused review rule: score should emphasize spacing, readability, hierarchy, and overlap risk.


## Sync Note (2026-03-03, Model Update)
- Default model updated to deepseek-v3.2-thinking.
- Keep model slot configurable for override in template usage.


## Sync Note (2026-03-03, API Key Priority Update)
- API key priority updated to: DEEPSEEK_API_KEY -> GEMINI_API_KEY -> runtime input -> --api-key fallback.
- Added non-sensitive auth-source logging policy (do not print key values).

## Sync Note (2026-03-04, ASCII Update)
- Normalization robustness update synced:
  - under-filled module slides are auto-padded to expected count instead of raising ValueError;
  - sparse bullets are auto-completed to minimum required bullet count.

## Sync Note (2026-03-04, ASCII Update 2)
- Image-text alignment update synced:
  - added optional `use_image` field, so image is not mandatory on every slide;
  - if `use_image=true`, slide text should directly explain the shown figure/regions;
  - weak text-image match should fallback to text-only mode for correctness.

## Sync Note (2026-03-04, ASCII Update 3)
- SIGMOD flow + vector update synced:
  - enforce SIGMOD presentation flow with per-slide `sigmod_stage`;
  - add lightweight vector graphics on every slide type:
    - roadmap strip on title/divider
    - stage badge on content slides.

## Sync Note (2026-03-04, ASCII Update 4)
- Layout flex update synced:
  - adaptive image contain-fit + center alignment to avoid deformation;
  - removed SIGMOD stage marker rendering from slides.

## Sync Note (2026-03-04, ASCII Update 5)
- Big-title page update:
  - remove images from title/module-divider pages.
- Text explanation update:
  - allow lightweight vector sketches on text-only slides to support narration.

## Sync Note (2026-03-04, ASCII Update 6)
- Experiment module update:
  - module C is experiment-only;
  - each module C slide must include image evidence;
  - each module C slide must include `experiment_conclusion` text.

## Sync Note (2026-03-04, ASCII Update 7)
- Image coverage cap update:
  - excluding title/module-divider pages, no-image slides must be <= 3.
- Image preference update:
  - prioritize image-folder assets and paper figure/table references.

## Sync Note (2026-03-05, ASCII Update 8)
- Image uniqueness update:
  - each image is used at most once across content slides.
- Optional web-image supplement:
  - add `--allow-web-images` and `--web-image-max` to fetch related images when local pool is insufficient.

## Sync Note (2026-03-05, ASCII Update 9)
- Documentation model recommendation updated to `deepseek-reasoner`.
- Added explicit note that current code default still remains `deepseek-v3.2-thinking`.

## Sync Note (2026-03-05, ASCII Update 10)
- Documentation run-section rewrite synced.
- Added executable project sample guidance:
  - pre-check input paths and API key setup
  - local-only image run command
  - optional web-image supplement run command
- Kept artifact output paths aligned with:
  - `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
  - `E:\\workspace\\agentdemo\\agent1\\output\\json`

## Sync Note (2026-03-05, ASCII Update 11)
- Bugfix sync for image-capacity failure:
  - if unique local/web images are still insufficient, agent auto-draws placeholder figures.
  - avoids crash on `Insufficient unique images` and continues assignment/rendering.

## Sync Note (2026-03-05, ASCII Update 12)
- Added quick run script:
  - `agent1/quick.ps1`
- Script sync target:
  - mirrors README `Run (project sample data)` commands.

## Sync Note (2026-03-06, ASCII Update 13)
- Added image evaluation flow for generated images:
  - call LLM to evaluate correspondence/no-fabrication/clarity.
  - if failed, regenerate the image.
  - max retries per generated image: 10.
- Added module:
  - `agent1/image_evaluation.py`

## Sync Note (2026-03-06, ASCII Update 14)
- Decoupled image generation/evaluation from `ppt_agent.py`.
- Added modules:
  - `agent1/image_create.py` (create/regenerate loop)
  - `agent1/image_improve.py` (LLM improvement suggestions)
- Per-image loop remains:
  - create -> evaluate -> improve -> recreate (max 10 attempts).

## Sync Note (2026-03-06, ASCII Update 15)
- Fixed image evaluation API format compatibility issue.
- Evaluator now:
  - tries Responses multimodal first (`input_image`);
  - falls back to text-only evaluation with local image metadata if vision payload is rejected.

## Sync Note (2026-03-06, ASCII Update 16)
- Switched default LLM runtime to Kimi:
  - model default: `kimi2.5`
  - base-url default: `https://api.moonshot.cn/v1`
- Updated API key priority to prefer Kimi env vars:
  - `KIMIAPIKEY` -> `KIMI_API_KEY` -> `DEEPSEEK_API_KEY` -> `GEMINI_API_KEY` -> runtime input -> `--api-key`.

## Sync Note (2026-03-06, ASCII Update 17)
- Fixed transient upstream LLM failure impact (example: `504 Gateway Time-out`) in plan generation.
- Updated `call_llm_json(...)` robustness:
  - Responses API primary + Chat Completions fallback,
  - exponential-backoff retries for transient `429/5xx/timeout/connection` errors.

## Sync Note (2026-03-06, ASCII Update 18)
- Image max regenerate count is now configurable by user input via CLI arg `--image-max-regen`.
- If user does not set this arg, default image max regenerate count is `5`.

## Sync Note (2026-03-07, ASCII Update 19)
- Added CLI controls for transient LLM timeout/server instability:
  - `--llm-max-retries` (default `6`)
  - `--llm-timeout-sec` (default `180`)
- Both plan generation and quality evaluation now follow these user-configurable retry/timeout settings.



## Sync Note (2026-03-07, ASCII Update 20)
- Project path reorganization synced.
- Moved assets under `agent1/`:
  - `AGENTS.md`, `bug.md`, `bug_fix.md`, `bug_log.md`, `fodder/`, `output/`.
- Updated references:
  - output root -> `E:\workspace\agentdemo\agent1\output\...`
  - sample data root -> `.\agent1\fodder\...`

## Sync Note (2026-03-07, ASCII Update 21)
- Runtime auth/model flow switched to multi-provider selection:
  1. choose provider: `gemini` / `deepseek` / `kimi`
  2. choose model from provider official-doc list
  3. choose API key from env var list
- Provider default base URLs are auto-applied when `--base-url` is empty.


## Sync Note (2026-03-08, ASCII Update 22)
- Refreshed Moonshot(Kimi) model candidate list in code/docs.
- Removed stale `kimi2.5` candidate.
- Current Kimi candidates include:
  - `kimi-latest`
  - `kimi-k2-0905-preview`
  - `kimi-k2-turbo-preview`
  - `kimi-k2-thinking-turbo`
  - `kimi-thinking-preview`
  - `moonshot-v1-8k/32k/128k`

## Sync Note (2026-03-08, ASCII Update 23)
- Added model-access validation after API key selection.
- Program now checks `/models` with current key and asks user to reselect if model is unavailable.
- This reduces first-call 404 failures (`model not found / permission denied`).

## Sync Note (2026-03-08, ASCII Update 24)
- Model picker now uses dynamic `/models` list fetched with selected API key.
- Built-in provider list is fallback only.

## Sync Note (2026-03-08, ASCII Update 25)
- Added web-image fetch test file:
  - `agent1/test_web_image_fetch.py`
- Test includes:
  - mocked deterministic path
  - optional live network path (`RUN_LIVE_WEB_IMAGE_TEST=1`)

## Sync Note (2026-03-08, ASCII Update 26)
- Added Kimi alias mapping:
  - `kimi-k2.5` -> `kimi-k2-0905-preview`
- Added clearer `/models` timeout hint:
  - timeout may be network/upstream latency, not always base_url config issue.

## Sync Note (2026-03-09, Web Image Search Source Priority Update)
- When web image search is enabled, runtime now prefers Bing image search first.
- If Bing images are insufficient/unavailable, runtime automatically falls back to Wikimedia.
- CLI help is synced: `--allow-web-images` now states "prefer Bing, fallback to Wikimedia".

## Sync Note (2026-03-09, Paper-Content-Driven Web Image Query Update)
- Web image search queries are now derived from paper content, not only title/file name.
- Runtime extracts high-frequency paper keywords and combines them with paper stem to build query candidates.
- Query list is printed at runtime for traceability before fetching images.
- Bing remains the preferred source; Wikimedia is fallback when Bing results are insufficient.

## 同步记录（2026-03-10，评审模块拆分）
- 将评审功能从 `ppt_agent.py` 拆分到新文件 `ppt_review.py`。
- `ppt_agent.py` 现通过 `ppt_review` 调用：
  - 计划摘要生成，
  - 渲染摘要生成，
  - `plan-review` 评审，
  - `render-review` 评审。
- 主流程行为保持不变，评审逻辑集中到 `ppt_review.py` 统一维护。

## 同步记录（2026-03-10，端到端稳定性增强）
- `image_create.py` 的 LLM 调用已加入：瞬时错误重试、`engine_overloaded_error` 额外重试、超时兜底重试。
- `ppt_agent.py` 渲染插图前会自动识别真实图片格式；遇到不受支持或伪装 WEBP 的图片会转为 PNG 缓存后再写入 PPT。
- `call_llm_json(...)` 的可重试错误已扩展包含 WinError 10054/ReadError 与 JSON 解析失败。
- 端到端流程已完整执行（生成 + 渲染 + plan-review + render-review）。

## 同步记录（2026-03-10，Kimi 测试模型优先级）
- 当 `provider=kimi` 且未显式传入 `--model` 时，运行时默认优先使用 `kimi-k2.5` 进行测试。
- 继续复用现有别名映射（`kimi-k2.5` -> `kimi-k2-0905-preview`）以保证兼容性。
