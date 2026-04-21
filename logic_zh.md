# ppt_agent 逻辑文档（中文版）

## 1. 目标
`ppt_agent/ppt_pipeline.py` 是当前稳定的完整 CLI 入口，其 `main()` 现在会把编排委托给 `ppt_agent/ppt_graph.py`；`ppt_agent/ppt_graph.py` 提供 LangGraph 状态图编排；`ppt_agent/ppt_agent.py` 只负责 render-only。当前系统的目标是：基于论文文本与图片资产自动生成研究汇报 PPT，并通过“LLM 评审 + 硬规则检查”的分层评审闭环持续改进质量。

主流程：
1. 使用 LLM 生成结构化演示内容（支持 Gemini / DeepSeek / Kimi，均为 OpenAI 兼容接口）。
2. 将文本页与图片资产进行匹配分配。
3. 渲染 PPT 文件。
4. 使用 LLM 进行质量评估（语言一致性、可读性、版式风险等）。
5. 若未通过，基于反馈再次生成。
6. 达到通过标准或到达 `--max-regen` 后停止。

补充阅读：
- `ppt_agent/details.md` 使用 ReAct 视角整理了当前逻辑框架：`Observe -> Reason -> Act -> Reflect`。

---

## 2. 端到端运行流程

### 2.1 输入与初始化
1. `parse_args()` 解析命令行参数。
2. `main()` 校验输入路径（论文、图片目录）。
3. `prepare_run_context(...)` 在 `--artifact-root/runs/<run_id>/` 下创建本轮产物目录，并初始化 `manifest.json`。
   - `run_id` 现在带有亚秒级时间细节和额外熵，避免同秒连续运行落到同一目录。
   - 如果显式传入的 `--run-id` 已对应现有目录，流程现在会直接拒绝，而不是把新旧 run 混在一起。
   - 显式 `--run-id` 必须是单层安全目录名；包含路径分隔符、目录穿越或 Windows 非安全字符时会在创建目录前被拒绝。
4. 选择 Provider/Model/Base URL：
   - `choose_provider(...)`
   - `choose_model(...)`
   - `ensure_model_access(...)`
5. `get_api_key(...)` 获取 API Key（若传入 `--api-key` 则直接优先使用；否则再走环境变量选择与人工输入）。
6. `read_paper(...)` 读取论文文本（`.pdf/.md/.txt`）。
7. `collect_images(...)` 收集本地图像资产并补齐元数据：
   - 文件名 token；
   - caption；
   - 可选 OCR 文本；
   - figure type；
   - source paper / section / figure id / keywords；
   - 本地 embedding 向量。
   - 通过 `pytesseract` 抽取 OCR 文本；Tesseract 会按 `TESSERACT_CMD`、用户级 Windows 安装目录、`Program Files`、`<ppt_agent>/artifacts/tools/Tesseract-OCR` 的顺序自动定位。
   - 无法被 PIL 正常打开的伪图片或损坏图片会在元数据提取前被跳过。
8. 可选 Web 补图：
   - 打开 `--allow-web-images` 时，运行时会基于论文内容构造 query，调用 `fetch_web_images_prefer_bing(...)` 先走 Bing，不足时再回退 Wikimedia。
   - 下载后的候选图会先校验为真实可读图片，再进入索引与匹配。
9. 若图片不足：
   - 先保留最强真实图，把最弱图页降级为纯文本；
   - 再由 `canvas_draw.py` 基于页面内容生成项目内 deterministic canvas 自绘图；
   - 只有仍然缺图时，才由 `image_create.py` 触发 LLM 自动补图；
   - `image_evaluation.py` + `image_improve.py` 只负责最后一层自动图的“评估-改进-重生”循环，单图最多 `--image-max-regen` 次；该参数默认 `3`，有效范围为 `1..3`。

### 2.2 生成-评估闭环
在 `main()` 中按 `attempt in 1..max_regen` 循环：
1. `build_plan_with_llm(...)`
   - 生成结构化 JSON（模块、页面、要点、图注、图示依据、图像局部映射等）。
   - 强制目标语言一致（如 `zh-CN`）。
   - 通过模块顺序和页序强制叙事推进，不再依赖显式阶段字段。
2. `normalize_plan(...)`
   - 结构修复与容错补全（模块页数、字段缺失、要点不足等）。
   - 支持 `use_image=true/false`，允许部分页面纯文本。
   - 模块 C 即使是 auto-fill 补页，也继续强制 `use_image=true`，保持实验页必须带图的约束。
3. `assign_images(...)`
   - 对 `use_image=true` 页做 embedding 检索，并结合 figure type / figure id / keywords / caption / OCR 元数据做约束匹配。
   - 若页面显式声明 `use_image=false`，运行时保持无图，不再被后续步骤强制改回。
   - 非 C 模块页面在最佳匹配分数过低时自动降级为纯文本页，避免图文错配。
   - 当图片总量不足时，先保留真实匹配分最高的页面，把最弱的图片页降级为纯文本；只有仍存在硬缺口时才补自动图。
   - 真实图片预算和因图片不足触发的降级结果会回写到计划中，供后续 plan-review 显式判断。
4. `render_ppt(...)`
   - 渲染到 `<artifact_root>/runs/<run_id>/ppt/<name>.attemptN.pptx`。
   - 采用左文右图安全区、图片等比 contain、必要时矢量示意图。
5. `summarize_plan_for_eval(...)`
   - 生成供规划层 LLM 评审使用的摘要（含版式风险项）。
6. `evaluate_plan_review(...)`
   - 执行 plan-review 的 LLM 评审。
7. `summarize_rendered_ppt_for_review(...)` + `evaluate_render_review(...)`
   - 执行 render-review 的 LLM 评审。
8. `evaluate_hard_rule_review(...)`
   - 直接检查真实导出的 PPT 产物，而不是只看摘要文本。
   - 检查范围覆盖整套 deck，不只内容页。
   - 当前硬规则包括：
     - 标题页 / 分隔页 / 内容页中的 placeholder 泄漏；
     - 页面或块越界 / 疑似溢出；
     - 字号过小；
     - 标题重复率过高；
     - 图文块重叠；
     - 图注与 figure id 不一致；
     - 实验页未真正引用到对应 figure/table；
     - 最终产物里仍出现“自动补齐页”这类 placeholder 页面。
   - 图文重叠属于阻断型 hard-rule 缺陷；字号过小和标题重复在达到明确阈值前仍作为非阻断警告处理。
9. 保存评估 JSON 到 `<artifact_root>/runs/<run_id>/eval/`。
10. 保存计划快照与 manifest。
11. 决策：
   - 通过：复制本轮到最终 `--output`，结束；
   - 触发提前停止：复制本轮到最终 `--output`，结束；
   - 到上限：复制最后一轮到最终 `--output`，结束；
   - 否则：提炼反馈进入下一轮。

---

## 3. 分层设计

### 3.1 输入与数据层
- `read_paper(path)`
- `collect_images(images_dir, papers)`
- `fetch_web_images_prefer_bing(...)`
- `fetch_wikimedia_images(...)`（作为 Bing-first 路径的回退抓取辅助函数）
- `generate_canvas_figures(...)`
- `generate_images_with_quality_loop(...)`（来自 `image_create.py`）
- `evaluate_generated_image_quality(...)`（来自 `image_evaluation.py`）
- `suggest_image_improvements(...)`（来自 `image_improve.py`）

### 3.2 LLM 生成与评审层
- `call_llm_json(...)`
- `build_plan_with_llm(...)`
- `summarize_plan_for_eval(...)`
- `evaluate_plan_review(...)`
- `summarize_rendered_ppt_for_review(...)`
- `evaluate_render_review(...)`
- `ui_labels(...)`、`target_language_name(...)`

### 3.3 硬规则检查层
- `evaluate_hard_rule_review(ppt_path, plan, language)`
  - 对真实 PPT 产物做确定性规则校验，而不是对摘要做推断。
  - 任意图文重叠都会阻断最终通过；字号过小与标题重复只有达到明确阈值后才阻断。

### 3.4 校验与匹配层
- `normalize_plan(...)`
- `assign_images(...)`
  - 缺图兜底顺序现在是：真实图 -> canvas 自绘图 -> LLM 自动图。
  - PDF 渲染抽图在进入候选池前会额外裁掉正文样式的边缘文本带，减少把正文一起抽成图片。
  - rendered 页现在会做局部区域检测，额外提取 1-3 个图表/表格局部框，而不是继续依赖 `top/bottom` 粗裁。
  - detected region 默认不再直接替代 rendered 主图；主图和 region 会一起进入候选池，后续再由排序和近似去重决定是否保留 dominant region。
  - rendered 页在进入索引前会走“硬过滤 + 软评分”的正文片段判定，尽量减少正文截图误入，同时避免误杀表格、算法框和流程图。
  - 候选排序现在也会综合 `quality_score`、`metadata_confidence`、local 对齐度和近似重复惩罚，而不是只看来源硬优先级。
- `match_score(...)`
- `score_image_asset(...)`
- `estimate_layout_risk(...)`

### 3.5 渲染输出层
- `render_ppt(...)`
- `add_picture_contain(...)`
- `add_text_explain_sketch(...)`
- `add_vector_figure_from_spec(...)`
- `add_footer(...)`、`set_shape_text(...)`、`bullet_lines(...)`

### 3.6 编排层
- `main()`
- `ppt_graph.py`
  - 提供 LangGraph 编排路径，当前采用显式节点：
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
  - 目标是把尝试循环表达成状态图，同时保持现有 artifacts、重试、`review_failed` 落盘语义、三层评审语义不变。
  - `ppt_pipeline.py` 当前作为兼容 CLI 包装层，负责把旧入口调用转发到该图运行时。
  - 如果当前 Python 环境没有安装可选的 `langgraph` 包，`ppt_graph.py` 会使用一个最小本地状态图 fallback，保持本项目使用到的 node / edge / conditional-edge 语义，使导入和编排测试不会在收集阶段失败。
  - 主要节点现在还会把 checkpoint 写到 `artifacts/runs/<run_id>/checkpoints/`；传入 `--resume-run-id <run_id>` 时，会加载最新 checkpoint 并从记录的 `next_node` 继续执行。
  - checkpoint 序列化现在也兼容 `python .\ppt_pipeline.py` 这种脚本入口场景；即使运行时 dataclass 实例来自 `__main__`，也不会再在 `initialize_run` 阶段因 JSON 序列化失败而中断。
  - checkpoint 落盘时现在会同时对顶层 `api_key` 和 `args.api_key` 做脱敏，不再把密钥明文写入 JSON；`PaperDoc.text` 也不再整段持久化，恢复时会在源文件仍存在时按需重新读取。
  - `--resume-run-id` 现在不再要求恢复时重复传入 `--paper`；相对 `--artifact-root`（如 `.\artifacts`）也会正确解析到项目真实 artifact 根，而不是错误嵌套成 `artifacts\artifacts\...`。
  - `--resume-run-id` 与 `--run-id` 使用同一套单层目录名校验，checkpoint 加载不能穿越到 `artifacts/runs` 之外。
  - 恢复运行时保留 checkpoint 中保存的输出文件名；新的 CLI `--output` 不会在半途中覆盖，避免 attempt 文件名和 final 文件名不一致。
  - 当前已补的节点级回归测试覆盖：
    - `--skip-review` 路由，
    - plan-review 节点异常捕获，
    - `review_failed` 产物落盘，
    - review 聚合与下一步分流，
    - `ppt_pipeline.main()` -> LangGraph 委托。

---

## 4. 关键数据结构

### 4.1 `PaperDoc`
- 字段：`path`, `text`
- 用途：承载论文原文，作为 LLM 规划上下文。

### 4.2 `ImageAsset`
- 字段：`path`, `tokens`, `caption`, `ocr_text`, `figure_type`, `source_paper`, `source_section`, `figure_id`, `keywords`, `embedding`
- 用途：承载图片路径、结构化元数据与 embedding 检索向量，用于类型约束和语义对齐评分。

### 4.3 `argparse.Namespace`
- 用途：统一运行时配置（provider/model/language/retry 等）。
- 关键约束：
  - `total_slides >= 27`
  - `max_regen >= 1`
  - `image_max_regen` 在 `1..3` 范围内，默认 `3`
  - `llm_max_retries >= 1`
  - `llm_timeout_sec >= 30`

### 4.4 `RunContext`
- 字段：
  - `run_dir`, `ppt_dir`, `eval_dir`, `plan_dir`, `log_dir`, `image_dir`, `web_image_dir`, `generated_image_dir`, `image_eval_dir`, `local_index_path`, `manifest_path`, `log_path`, `final_ppt_path`
- 用途：
  - 统一管理单次运行的所有产物路径，避免散落硬编码目录。

---

## 5. LLM 调用与重试策略

`call_llm_json(...)` 的策略：
1. 优先尝试 Responses API（若端点支持）。
2. 回退 Chat Completions。
3. Transient 错误自动指数退避重试（429/5xx/timeout/connection 等）。
4. Timeout 场景触发一次加长超时兜底尝试。
5. Kimi 默认启用流式输出（`stream=True`），边接收边打印并累积完整 JSON。
6. 当命中引擎过载错误（如 `engine_overloaded_error` / `The engine is currently overloaded`）时，触发额外重试窗口（在基础重试后继续尝试），并使用更长退避时间。
7. 如果模型返回的是“格式损坏但仍可修复”的 JSON（例如尾部字符串/括号被截断），运行时现在会先做一次本地 JSON 修复，再决定是否进入重试失败路径。

---

## 6. 图片策略（本地优先 + 自动补齐）

1. 优先使用用户图片目录资产。
2. 可选接入网页补图（`--allow-web-images`，优先 Bing，不足时回退 Wikimedia）。
3. 仍不足时走自动生图流程。
4. 生图结果进入质量评估，不通过则按改进建议重生，直到通过或达到上限。
5. 匹配阶段优先保证“图文语义一致”，不强行每页都放图。
6. 弱匹配配图规则：当页面最佳候选图的 embedding + metadata 综合分数过低时，优先保留纯文本页，而不是为了满足配图比例强行塞图。

---

## 7. 渲染与版式约束

1. 标题页/模块分隔页不放正文图。
2. 正文页默认左文右图，减小遮挡与拥挤风险。
3. 图片使用 contain-fit 防拉伸。
4. 文本页可自动加入轻量矢量示意图增强表达。
5. 支持中英文字体分流与统一页脚。

---

## 8. 输出与产物

- PPT 尝试文件：
  - `<artifact_root>/runs/<run_id>/ppt/<output_stem>.attemptN.pptx`
- 评估结果：
  - `<artifact_root>/runs/<run_id>/eval/eval_attemptN.json`
- 最终输出：
  - `<artifact_root>/runs/<run_id>/ppt/<output_stem>.final.pptx`
- 运行日志：
  - `<artifact_root>/runs/<run_id>/logs/run.log`
- 图片候选调试报告：
  - 默认写入当前 run 的图片产物目录；
  - `PPT_IMAGE_DEBUG_REPORT` 只能解析到 `<ppt_agent>/artifacts` 内，或作为单个文件名写入当前图片产物目录。
  - 回归测试同时覆盖了非法绝对路径拒绝，以及 filename-only override 写入当前 run 图片产物目录。
- 计划快照：
  - `<artifact_root>/runs/<run_id>/plan/raw_plan_attemptN.json`
  - `<artifact_root>/runs/<run_id>/plan/normalized_plan_attemptN.json`
- 本地图片索引：
  - `<artifact_root>/runs/<run_id>/images/local_index.json`
- 本轮总索引：
  - `<artifact_root>/runs/<run_id>/manifest.json`
- 每轮评估 JSON 额外包含：
  - `early_stop_reason`
    - `score_not_improved_for_3_rounds`
    - `issues_not_resolved_and_increased`

---

## 9. 常用参数说明

- 模型路由：
  - `--provider` / `--model` / `--base-url`
- 质量与稳定性：
  - `--max-regen`
  - `--llm-max-retries`
  - `--llm-timeout-sec`
  - `--kimi-thinking`（`auto|on|off`）
- 图片相关：
  - `--image-max-regen`（`1..3`，默认 `3`）
  - `--allow-web-images`
  - `--web-image-max`
- 其他：
  - `--language` / `--total-slides` / `--footer-text` / `--font-cn` / `--font-en`
  - `--artifact-root` / `--run-id`

---

## 9.1 提前停止规则

- 满足以下任一条件时，评审闭环会提前停止，并直接落盘当前尝试版 PPT：
  - 得分连续 3 轮没有提升；
  - 新一轮没有解决任何上一轮 issues，并且 issues 总数还增加了。
- 对应原因会写入每轮评估 JSON 的 `early_stop_reason` 字段。
- 若 `plan-review` 或 `render-review` 调用异常，运行时也会写出失败态 `eval_attemptN.json`，并把 `manifest.json` 标记为 `review_failed`。

---

## 10. 当前运行时能力（正文维护）

- 当前逻辑文档以正文结构直接维护，不再通过尾部“同步记录附录”追加变更说明。
- `logic_zh.md` 与 `logic.md` 共同作为当前运行逻辑的正式说明文档。
- `README.md` 负责面向使用者的运行方式与参数说明；本文件负责面向实现的流程、约束与结构说明。
- `suggest.md` 不再作为当前运行时设计事实来源。

## 11. 多 Provider 与模型选择

- 运行时统一支持 `gemini` / `deepseek` / `kimi`。
- 模型选择支持：
  - provider 默认 base URL；
  - `/models` 动态拉取可用模型；
  - 静态候选列表兜底；
  - 不可用模型自动回退到当前 key 可访问的模型。
- Kimi 相关补充规则：
  - 默认支持流式输出；
  - `kimi-k2.5` 及相关别名会映射到兼容模型；
  - `--kimi-thinking` 支持 `auto|on|off`；
  - 在非交互环境中，`auto` 会解析为关闭 thinking。
- 认证相关补充规则：
  - 显式传入 `--api-key` 时，非交互运行直接使用；
  - 环境变量选择会优先 provider 匹配项；
  - `MOONSHOT_API_KEY` 作为 Kimi/Moonshot 的一等匹配键处理。

## 12. 评审与重生成闭环

- 当前评审拆分为两阶段：
  - `plan-review`：基于 plan summary 审查结构、逻辑、语言一致性；
  - `render-review`：基于导出的 PPT 审查最终渲染质量。
- 此外新增一层硬规则检查：
  - 直接读取真实导出的 PPT；
  - 不依赖 summary；
  - 用于拦截明显的版式与证据引用错误。
- 总体通过要求：
  - `plan-review.passed=true`
  - `render-review.passed=true`
  - `hard_rule_review.passed=true`
- 对 `plan-review` 而言，正常情况下仍以“无图正文页 <= 3”作为目标；但当计划明确写出真实图片预算不足和 shortage 降级列表时，这条会按软目标处理，而不是单独构成致命失败。
- 若任一评审调用异常：
  - 仍会写出失败态 `eval_attemptN.json`；
  - 当前尝试版 PPT 会复制为最终产物；
  - `manifest.json` 会标记 `status=review_failed`。
- 为控制成本与时延，支持 `--skip-review` 路径，仅执行：
  - 生成；
  - repair；
  - 配图；
  - 渲染。
- 该路径现在会明确把运行标记为“未评审”（`review_skipped=true`, `passed=false`），而不是把 smoke run 误写成已通过评审。
- `--max-regen`、`--llm-max-retries`、`--llm-timeout-sec`、`--image-max-regen`、`--divider-reuse-quality-gap-threshold` 等数值参数现在会在 provider/model 选择和 run 目录创建之前先完成校验，避免无效 CLI 调用留下副作用目录。
- `--total-slides` 现在也在同一个无副作用预检阶段完成校验。

## 13. 停止条件与失败处理

- 正常停止条件：
  - 评审通过；
  - 达到 `--max-regen`。
- 提前停止条件：
  - 得分连续 3 轮无提升；
  - 新一轮没有解决旧问题，且问题数量进一步增加。
- 每轮评估 JSON 会记录：
  - `issues`
  - `suggestions`
  - `early_stop_reason`
- 运行日志与 `manifest.json` 会持续更新，保证中途中断时也能追踪状态。

## 14. Repair、定向修复与质量保底

- `normalize_plan(...)` 现在区分：
  - 合法性修复：schema、类型、缺字段；
  - 内容性修复：补 bullets、补页、补图注、补结论。
- 对 `use_image=true` 的页面，如果 bullets 太泛或没有真正解释图片，repair 会再基于：
  - `image_caption`
  - `image_rationale`
  - `image_part_mapping`
  自动补强出更“看图说话”的 bullets。
- 内容性修复会记录：
  - `auto_repaired`
  - `repair_origin`
  - `repair_summary`
- 每轮会输出 `repair_report`，用于追踪：
  - 模型原生页；
  - 规则补页；
  - 被截断字段；
  - 高风险自动修复页。
- 高风险页会进入定向修复阶段：
  - 仅重写高风险 slide；
  - 通过 `ppt_repair.merge_targeted_slide_repairs(...)` 合并回计划；
  - 标记为 `targeted_llm_repair`。

## 15. 配图、图像来源与检索策略

- 页面级 `use_image=true/false` 会被严格遵守。
- 非 C 模块页面在最佳匹配过弱时，会自动降级为纯文本页，避免图文错配。
- 图片检索不再只依赖文件名 token，而是综合：
  - embedding；
  - caption；
  - OCR；
  - figure type；
  - source paper；
  - section；
  - figure id；
- 同目录 `.pptx` 不再自动加入候选池；只有显式传入 `--reference-ppts` / `--reference-ppt` 才会抽图。
  - keywords。
- 本地图像目录和网页下载图像进入检索前必须通过可读图片校验，避免伪装成 `.jpg/.png` 的坏文件在 PPT 渲染阶段触发失败。
- 当前运行时会识别并利用的图片类型包括：
  - `experiment_figure`
  - `method_diagram`
  - `system_architecture`
  - `table_screenshot`
- 对实验/表格类页面，检索会更保守：
  - 无 `figure_id` 候选会降权；
  - 无 `source_paper` 的本地图库候选会降权；
  - 若 slide 文本明确提到 `Figure/Table`，缺 `figure_id` 的候选会进一步降权。

## 16. 图片补齐与网页搜图

- 本地图像不足时，运行时可选接入网页补图。
- 搜图源优先级：
  - 先 Bing；
  - 不足时回退 Wikimedia。
- 搜图 query 现在基于论文内容构造，而不只依赖标题或文件名：
  - 提取高频关键词；
  - 结合 paper stem；
  - 运行前打印 query 列表以便追踪。
- 若网页图片仍不足，则继续进入自动生图闭环。

## 17. 自动生图与稳定性增强

- 自动生图链路已经从主流程拆出为独立模块：
  - `image_create.py`
  - `image_evaluation.py`
  - `image_improve.py`
- 当前生图闭环支持：
  - 生成；
  - 评估；
  - 改进；
  - 重生。
- LLM 调用稳定性增强包括：
  - transient 错误重试；
  - `engine_overloaded_error` 额外重试；
  - timeout 兜底重试；
  - JSON 解析失败、WinError 10054、ReadError 等纳入可重试集合。
- 渲染阶段遇到不受支持或伪装的 WEBP 图像时，会先转为 PNG 缓存后再写入 PPT。

## 18. 产物目录、归档与 manifest

- 当前运行统一采用：
  - `artifact_root/runs/<run_id>/`
- 默认 `artifact_root` 为：
  - `ppt_agent/artifacts`
- 每个 run 目录稳定包含：
  - `manifest.json`
  - `logs/run.log`
  - `ppt/`
  - `eval/`
  - `plan/`
  - `images/local_index.json`
  - `images/web/`
  - `images/generated/`
  - `images/image_eval/`
- 每轮会额外保存：
  - `raw_plan_attemptN.json`
  - `normalized_plan_attemptN.json`
- 历史上位于仓库根目录 `artifacts/` 的运行产物已并入 `ppt_agent/artifacts/`。

## 19. 渲染质量与演示层表达

- 当前渲染层已强化以下视觉约束：
  - 标题页与模块分隔页不放正文图；
  - 正文页采用左文右图安全区；
  - 图片使用 contain-fit；
  - 文本框使用 margin 和段落间距控制；
  - 模块页支持 divider image；
  - 页面可绘制轻量矢量草图辅助解释。
- Prompt 与后处理还会强化：
  - 更明确的 claim-oriented 标题；
  - takeaway 风格 `core_message`；
  - 相邻页标题去重复；
  - bullets 压缩与去重；
  - 更强调指标、趋势、baseline 的实验表达。

## 20. 输入来源扩展与责任拆分

- `--image-dir` 不再是强制输入。
- 当前图像来源优先级扩展为：
  - 论文 PDF 内嵌图片；
  - 本地图像目录；
  - 可选参考 PPTX；
  - 网页补图；
  - 自动生图。
- 为避免跨论文误配图，运行时会在存在当前论文提取图时，对本地图像计算对齐度；默认先降权，不再一刀切丢弃，只有明显属于其他论文/主题的素材才会过滤。
- `ImageAsset` 元数据 fallback 现在更保守：
  - 弱 figure-mention / OCR 片段不会再自动覆盖更可靠的 sidecar 或文件名推断；
  - 纯数字或噪声型 section title 会被拒绝，不再写进 `source_section`；
  - 带有明显正文句式特征的碎片文本也会被拒绝，避免把正文残句误当章节标题。
- rendered PDF fallback 候选的 `metadata_confidence` 现在低于 embedded 图的上限：
  - `rendered_main_crop` / `rendered_region` 仍可继承页级 `figure_id` 和章节线索；
  - 但不会再因为页级 caption fallback 就轻易压过更干净的 embedded 图或用户显式提供的高质量本地图。
- 职责拆分现状：
  - `ppt_pipeline.py` 负责 orchestration；
  - `ppt_agent.py` 负责 render-only 路径，并直接委托 `ppt_pipeline.render_ppt(...)` 完成实际绘制，避免双份渲染逻辑漂移。
  - render-only 入口也应复用主流程的输出文件名规范，并在入口先做最小但完整的 plan 嵌套结构校验。
  - hard-rule 里的 placeholder 检测现在按“每张 slide 只计一次”收口，避免标题和正文同时命中时被重复扣分。
  - placeholder 检测词表也应匹配正常 UTF-8 中文，例如 `自动补齐页`，而不是依赖乱码字面量。
  - `ppt_repair.py` 中活跃的中文图证据模板也应保持正常 UTF-8，避免 repair 阶段重新引入乱码 bullets 或 mapping。
  - `repair_report` 现在也会正确区分“原始 mapping 为空后自动补齐”和“原始 mapping 非空但被重写”两种情况。
  - 初始图片池为空时，不应直接把非 C 页判成 `weak_match`；这类页面要先保留为可配图页，等待 canvas / LLM fallback 补图。
  - `image_policy_report` 现在同时暴露 `downgraded_for_shortage` 和 `downgraded_for_weak_match`，便于评审区分“供给不足”与“避免错配”。
  - `image_policy_report` 也会暴露 divider-image 分配结果，便于评审模块分隔页是否真正拿到了图片资产。
  - 如果 divider 与内容页复用了同一图片资产，`image_policy_report` 现在也会显式暴露该重叠，而不是让评审器靠猜。
  - divider 图现在会优先从“内容页尚未使用”的候选池中选择，但当最优未用候选和最优总体候选之间的质量差距过大时，允许回退为 divider / 内容页复用。
  - 这个 divider 复用质量阈值现在可通过 `--divider-reuse-quality-gap-threshold` 配置，而不是写死在代码里。
  - canvas / LLM fallback 图现在只在当前 attempt 内生效，不会污染后续重试轮次的共享真实图片池。
  - `image_policy_report` 会显式暴露这类“为了质量而复用”“因为无剩余候选而复用（`pool_exhausted`）”与“为了不复用而妥协质量”的几种情况，其中“质量妥协”按实际分数差记录，而不是绑定当前阈值。

## 21. 测试与文档维护规则

- 默认 `pytest` 行为已经对当前环境做了对齐：
  - 跳过 `release/` 归档树；
  - 关闭 `cacheprovider` 相关环境警告。
- `requirements.txt` 现在显式包含 `pytest>=8.0.0`，新环境安装依赖后可以直接运行 `python -m pytest` 和现有 unittest 测试。
- 测试与调试临时文件现在统一写到 `ppt_agent/artifacts/test_tmp`，不再落到 artifacts 之外的临时目录。
- `requirements.txt` 现在显式包含 `pytesseract>=0.3.13`；本机系统 OCR 二进制使用 `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`。
- 后续更新 `logic.md` / `logic_zh.md` 时，应直接改写对应正文段落或新增正常章节，不再追加尾部“同步记录附录”。

## 22. 密集页面版式收口

- 当前正文页会更积极地截断超长标题，并给标题框留出更高的版面余量，避免真实导出的 PPT 出现标题溢出。
- Module C / 实验页默认采用更紧的文本预算：
  - bullets 数量更少；
  - 单条 bullet 字数上限更低；
  - `core_message`、`innovation_detail`、`data_structure_explanation`、`experiment_conclusion` 会更早截断。
- 图页右上角的检索元信息 chip 现在固定放在图片区上方，不再压进图片画布。
- 图注、图示依据、局部映射三个右栏文本块的高度和字数预算已收紧，用于降低真实产物中的 overflow / overlap 风险。
- 但图页不再只保留极少量文字：
  - 有图页左栏现在最多渲染 4 条 bullets；
  - 图注与图示依据允许更长文本；
  - 局部映射最多显示 3 条，便于正文真正解释“图中哪一块支撑本页论点”。

## 23. 矢量 PDF 整页渲染兜底

- `extract_images_from_papers(...)` 仍然优先使用 `pypdf` 提取真正的嵌入位图。
- 但在 Windows 环境下，如果某一页：
  - 没有可抽出的 bitmap；
  - 却明显像图表/表格页，
  例如包含大量 `/Form` XObject、显式 `Table N`、显式 `Figure N` 且伴随实验指标词，或页面绘图/路径复杂度明显偏高，
  则流程会调用系统内置 PDF 渲染能力，把整页渲染成 PNG 候选图。
- 渲染之后不会直接把整页图塞进候选池，而是会继续自动裁出主图/主表区域，再把裁切结果作为候选图。
- 对于较宽或较高的实验页，流程还会稳定地产出少量子区域裁切，从而让一页真实论文图提供多个候选图。
- 现在 rendered 主图默认会和这些子区域候选同时保留；只有单个 region 足够 dominant 时，后续近似去重/排序才可能让 region 替代主图。
- 如果已经检测到稳定的局部 region，而 rendered 主图仍明显像论文页片段（文本/段落风险高、纵向过长、覆盖接近整页），运行时会在候选池排序前直接移除这类主图，避免继续把论文截图当配图。
- 这个兜底主要用于修复矢量图论文：虽然 `page.images` 为空，但实验图实际上存在于 PDF 页面绘制内容里，同时尽量避免直接使用整页截图。
- 配图分配阶段现在也会把高风险 rendered 主图视为“不可靠容量”：
  - 即使候选数量表面上足够，只要剩余候选里高风险页片段过多，流程也会提前补 canvas / LLM fallback 图，
  - 而不是等到真正图片数量短缺后，才被迫把这些论文截图分配给后面的图页。

## 24. 隐式叙事流

- `sigmod_stage` 不再是当前活跃计划 schema、配图检索文本、plan summary 或最终页面的一部分。
- 当前叙事流改为隐式控制：
  - 固定模块顺序；
  - 模块内页序；
  - prompt 对整 deck 连贯性的约束。
- 这样可以去掉页面上的阶段标签噪声，同时保留原本的汇报结构。

## 25. 封面主标题本地化

- 在中文输出模式下，封面主标题不再无条件直接使用 CLI 传入的 `--title`。
- 如果 `--title` 是纯英文，而计划里已经有中文 `deck_subtitle`，则渲染时优先使用这个中文副标题作为封面主标题。
- 这样可以避免像 `DRFANNS Review Check` 这类英文 CLI 标题直接出现在中文成品第一页，导致 render-review 判定语言不一致。

## 26. 图像映射占位文本清理

- `ppt_repair.py` 现在不再允许 `please refine`、`corresponding figure region` 这类占位式 `image_part_mapping` 留到最终计划。
- 如果页面仍需保留图片证据，repair 会基于本页 bullets 自动重写为更具体的“图中区域 -> 论点”映射句。
- 这样可以避免 plan-review 因占位 mapping 而直接判定失败。

## 27. Plan Summary 的配图证据显式化

- `summarize_plan_for_eval(...)` 现在会把每页实际分配到的图片文件名写进 summary。
- 同时会额外输出：
  - `assigned_image_assets=[...]`
  - `duplicate_assigned_images=[...]`
- 因此 plan-review 只有在 summary 明确报告重复用图时，才应把“图片重复”当作关键问题，而不是根据文字相似性猜测。

## 28. 图页文字补强

- `use_image=true` 的规划规则现在更严格：
  - 至少要有 2 条 bullet 直接描述图中可见证据；
  - 这些 bullet 应明确提到趋势、基线、子图、坐标轴、图例或局部映射区域。
- planning prompt 现在还会优先把图页 bullets 组织成更稳定的结构：
  - 比较型 bullet；
  - 趋势型 bullet；
  - 局部证据型 bullet；
  - 若版面允许，再补结论型 bullet。
- `ppt_repair.py` 和 targeted repair 会在图页文字不足时自动补强，使图页不只是“放一张图 + 一句泛化结论”。
- 这样生成出来的 PPT 在有图页上会保留更多可见文字，并且这些文字会更直接解释图片本身。

## 29. 纯文本页视觉补强

- 图片不足不再默认意味着“整页只有文字”。
- 当前纯文本页会默认在右侧补一个解释性视觉块，用来增强节奏和版式层次。
- 这些视觉块会在多种确定性样式之间轮换，而不是始终重复同一种草图，因此在缺图较多时成品不会显得过于单调。

## 30. Artifacts 路径约束与中文本地化修复

- 所有当前产物都必须留在 `ppt_agent/artifacts` 下：
  - render-only 的相对 `--output` 统一解析到 `ppt_agent/artifacts/render_only/`；
  - full-pipeline 的 `--artifact-root` 若指向 `ppt_agent/artifacts` 之外会被直接拒绝；
  - 测试临时文件统一写到 `ppt_agent/artifacts/test_tmp/...`。
- 路径校验现在发生在 provider/model/API 选择之前，避免无效参数先创建副作用目录。
- render-only 的绝对 `--output` / `--image-cache-dir` 都使用真实路径祖先关系校验，不再依赖字符串前缀判断，因此像 `ppt_agent/artifacts_bad/...` 这类前缀碰撞路径会被正确拒绝。
- render-only 的相对 `--image-cache-dir` 与 full-pipeline 的相对 `--artifact-root` 都会归一化到 `ppt_agent/artifacts/...` 下；已经是 repo-relative `ppt_agent/artifacts/...` 的路径不会再被二次嵌套。
- 当初始图片池为空或弱匹配较多时，非 Module C 页面会先等待 canvas / LLM fallback 补充证据图，而不是立即被判死为 text-only。
- `polish_plan_content(...)` 现在会把残留英文术语替换成正常 UTF-8 中文，并进一步压缩 Module B 的 `data_structure_explanation`，避免中文 deck 因术语漂移或文本过长而触发 plan-review / render-review。
- `canvas_draw.py` 的中文关键词与兜底标签（`关键证据`、`输入线索`、`机制变化`、`结论要点`）也已改为正常 UTF-8，避免中文 fallback 图再次出现乱码。
- 当前面对外运行说明统一以 `<ppt_agent>` 作为工作根目录；`quick.ps1` 会先切换到脚本所在目录，再启动 Python，因此整体移动 `ppt_agent` 文件夹后示例命令仍可直接运行。

