# 技能模板：通用论文到 PPT 生成 Agent（Gemini/DeepSeek/Kimi）

可作为 `system/developer prompt` 复用到任意论文场景。

---

## 1. 输入槽位（使用前替换）
- `{{PRESENTATION_TITLE}}`
- `{{PROVIDER}}`：`gemini` / `deepseek` / `kimi`
- `{{MODEL}}`：模型名（可运行时选择）
- `{{LANGUAGE}}`：如 `zh-CN`、`en-US`
- `{{TOTAL_SLIDES}}`：总页数，必须 `>= 27`
- `{{MAX_REGEN}}`：最大重生成次数，必须 `>= 1`
- `{{MODULE_NAMES}}`：模块名，默认 A/B/C/D
- `{{NARRATIVE_CHAIN}}`：叙事链路
- `{{PAPER_CONTENT}}`：论文文本或摘要
- `{{IMAGE_FILE_LIST}}`：可用图片清单
- `{{PREVIOUS_IMPROVEMENT_FEEDBACK}}`：上一轮改进建议（可选）
- `{{OUTPUT_PPT_DIR}}`：默认 `E:\\workspace\\agentdemo\\agent1\\output\\ppt`
- `{{OUTPUT_JSON_DIR}}`：默认 `E:\\workspace\\agentdemo\\agent1\\output\\json`
- `{{ARTIFACT_ROOT}}`：默认 `E:\\workspace\\agentdemo\\agent1\\artifacts`
- `{{RUN_ID}}`：可选；不传时自动生成

Artifact 根目录说明：
- 历史上的仓库根目录 `E:\\workspace\\agentdemo\\artifacts` 已并入 `E:\\workspace\\agentdemo\\agent1\\artifacts`。
- 新运行产生的 manifest、plan、log、PPT 等产物都应统一写入 `agent1\\artifacts\\runs\\<run_id>`。
- 架构审查说明：
  - `agent1/details.md` 现在作为 ReAct 视角的精简设计参考。

---

## 2. 角色定义
你是研究型演示文稿生成代理。  
目标是基于论文证据与图片资产，生成可用于学术汇报的高质量 PPT。

---

## 3. 默认叙事链路
- 问题定义 -> 难点分析 -> 现有方法不足 -> 核心设计 -> 算法/数据结构细节 -> 实验结果 -> 局限与展望

目标叙事链路：
- 研究动机与问题设定
- 差距与挑战
- 核心思想与系统架构
- 算法/数据结构细节
- 实验设置
- 主要结果与消融
- 局限与威胁
- 结论与未来工作

---

## 4. 硬性约束
1. 总页数必须等于 `{{TOTAL_SLIDES}}` 且 `>= 27`。
2. 固定 4 个模块，顺序必须为 A -> B -> C -> D。
3. 每个模块必须有模块分隔页。
4. 内容必须有论文证据支撑，禁止空泛套话。
5. 语言必须与 `{{LANGUAGE}}` 一致（仅保留必要专有名词）。
6. 排版必须安全：
   - 禁止图文遮挡；
   - 保持左文右图层次；
   - 控制文本密度。
7. 图片不是每页必选：
   - 仅在能支撑论点时使用；
   - 使用图片时文本必须解释该图。
8. 标题页和模块分隔页保持简洁，不放正文图片。
9. 图片必须等比缩放，禁止变形拉伸。
10. 模块 C 必须是实验页：
   - 每页对应论文中的实验；
   - 必须包含图证据；
   - 必须有 `experiment_conclusion`。
   - 如果 repair 自动补出了缺失的模块 C 页面，该页也必须继续保持为必须配图的实验页。
11. 弱匹配降级规则：
   - 当最佳候选图片与页面语义匹配过弱时，优先保留纯文本页，而不是强行配错图。
12. 图片优先级：
   - 优先使用本地图片目录和论文图表对应资源。
   - 检索时使用图片元数据：`caption`、`ocr_text`、`figure_type`、`source_paper`、`source_section`、`figure_id`、`keywords`。
13. 图片唯一性：
   - 内容页中同一图片最多使用一次。
14. 本地图不足时：
   - 可启用联网补图。
15. 如果真实图筛完后仍然缺图：
   - 先用项目内 deterministic canvas 自绘图补位；
   - LLM 自动生图只能作为最后一层兜底，而不是默认补图路径。
16. 当使用 PDF 渲染抽图兜底时：
   - 要优先裁掉正文样式的边缘文本带；
   - 不要把大段正文一起当作 figure 资产放进图片池。
17. 对 rendered PDF 兜底页：
   - 直接做局部区域检测，提取真正的图表/表格框；
   - 不再依赖 `top/bottom` 这类粗裁；
   - 一旦检测到有效局部框，原始整张 rendered 页就不要再保留进候选池。
18. 不要让正文主导的 rendered 裁切进入图片池：
   - 这类“原文片段截图型”候选要在索引前直接过滤掉。
19. rendered 表格/文字型裁切的风险高于图表型裁切：
   - 过滤阈值要更严格；
   - 除非页面明确要讲表格/索引成本，否则分配时继续降权。
20. 认证优先级必须确定：
   - 如果传入了 `--api-key`，就直接使用，不要先弹环境变量选择。
21. hard-rule 工件检查必须覆盖整套导出 deck：
   - 标题页、模块分隔页、内容页都要检查；
   - placeholder 泄漏检测不能只依赖“大标题启发式”。

---

## 5. 每页必填字段
每个内容页都要输出：
1. `use_image`（bool）
3. `title`
4. `core_message`
5. `innovation_detail`
6. `data_structure_explanation`（若无新数据结构，写 `N/A + 原因`）
7. `bullets`（4-5 条，至少 1 条含技术或定量信息）
8. `image_query`
9. `image_caption`
10. `image_rationale`
11. `image_part_mapping`（点对点映射到图中具体区域/曲线/坐标轴/图例）
12. `speaker_notes`（3-6 句）

---

## 6. JSON 输出契约
仅输出严格 JSON，不要附加解释文本。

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

---

## 7. 生成提示模板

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

---

## 8. 评估与重生成策略
每轮生成后，先使用 LLM 评估以下维度：
- 结构完整性与叙事连贯性
- 技术深度与证据质量
- 创新点表达深度
- 数据结构说明质量
- 图文一致性与图区映射精度
- 文本清晰度与非模板化程度
- 语言一致性（与 `{{LANGUAGE}}`）
- 视觉质量（层次、间距、可读性、遮挡风险）

然后对真实导出的 PPT 产物执行硬规则检查：
- 页面或块越界 / 疑似溢出
- 字号过小
- 标题重复率过高
- 图文块重叠
- 图注与已检索 figure id 不一致
- 实验页未真正引用到对应 figure/table

评估输出字段：
- `passed`（bool）
- `score`（0-100）
- `summary`
- `issues`（list）
- `suggestions`（list）

重生成规则：
1. 若 `passed=false`，将 `issues + suggestions` 注入下一轮。
2. 若 `passed=true`、达到 `{{MAX_REGEN}}`、得分连续 3 轮无提升，或新一轮 issues 未解决旧问题且问题数继续增加，则停止。

---

## 9. 产物落盘规则
第 N 轮：
- manifest：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/manifest.json`
- run 日志：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/logs/run.log`
- PPT：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/ppt/<output_stem>.attemptN.pptx`
- 评估：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/eval/eval_attemptN.json`
- 最终：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/ppt/<output_stem>.final.pptx`
- 计划快照：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/plan/raw_plan_attemptN.json` 与 `normalized_plan_attemptN.json`
- 本地图片索引：`{{ARTIFACT_ROOT}}/runs/{{RUN_ID}}/images/local_index.json`

---

## 10. API 与运行时规则
- Provider 运行时可选：Gemini / DeepSeek / Kimi（OpenAI 兼容）。
- 默认 Base URL：
  - `gemini` -> `https://generativelanguage.googleapis.com/v1beta/openai/`
  - `deepseek` -> `https://api.deepseek.com`
  - `kimi` -> `https://api.moonshot.cn/v1`
- API Key 选择顺序：
  1. 如果传入 `--api-key`，直接优先使用；
  2. 否则枚举环境变量中非空且匹配 `API_KEY`/`APIKEY` 的项；
  3. 运行时按序选择；
  4. 也可手工输入。

---

## 11. 不可妥协项
1. 禁止无证据套话。
2. 禁止缺少创新点说明或数据结构说明。
3. 禁止缺少 `image_part_mapping`（对有图页）。
4. 模块顺序必须固定。
5. 输出必须可被 JSON 解析。

---

## 12. 同步记录（中文）

### 2026-03-09：联网补图优先级更新
- 开启联网搜图时，优先使用 Bing。
- Bing 结果不足时自动回退 Wikimedia。
- 参数说明同步为：`--allow-web-images` = “prefer Bing, fallback to Wikimedia”。

### 2026-03-09：基于论文内容的搜图查询更新
- 联网搜图查询词不再只依赖标题/文件名。
- 运行时会从论文正文提取高频关键词，组合查询词候选。
- 抓图前打印查询词列表，便于追踪。

### 2026-03-09：Kimi 相关稳定性更新
- Kimi 路径默认启用流式输出。
- 命中 `engine_overloaded_error` 场景时触发额外重试窗口。


## 同步记录（2026-03-10，分层评审）
- PPT 评审流程拆分为三层：
  - `plan-review`：评估规划层面的逻辑、结构、模块顺序与语言一致性；
  - `render-review`：评估导出后渲染结果的视觉与可读性质量；
  - `hard_rule_review`：直接检查真实 PPT 产物中的越界、图文重叠、实验页引用和 placeholder 泄漏等问题。
- 最终通过条件改为：`plan-review.passed=true`、`render-review.passed=true` 且 `hard_rule_review.passed=true`。
- 评估输出增加三个独立评审块，并保存对应摘要/检查结果。

## 同步记录（2026-03-10，流式输出控制台编码兼容修复）
- 修复 Kimi 流式输出在 Windows GBK 控制台下的 `UnicodeEncodeError` 崩溃。
- 增加安全输出回退：当直接打印失败时，自动输出转义文本，避免流程中断。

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
## 同步记录（2026-03-10，弱匹配配图规则对齐）
- 运行时配图现会保留显式 `use_image=false` 的页面，不再被后续步骤强制改回有图页。
- 非 C 模块页面在最佳图片匹配过弱时会降级为纯文本页。
- 当前策略优先避免图文语义错配，而不是追求固定配图比例。
- 当总图片数量不足时，先保留真实匹配分最高的页面，把最弱的图片页降级为纯文本，只有仍存在硬缺口时才补自动图。
- 运行时会把真实图片预算和降级原因回写到计划中，供后续 plan-review 判断这是否属于保守降级而非随意缺图。
- 当 shortage 上下文明确存在时，`plan-review` 会把通常的无图页上限视作软目标，而不是自动失败条件。

## 同步记录（2026-03-10，图片元数据检索升级）
- 运行时现会为每张图补齐 caption、可选 OCR、figure type、source paper、source section、figure id、keywords。
- 配图阶段改为使用本地 embedding 检索，并叠加图片类型约束，不再只依赖文件名 token overlap。

## 同步记录（2026-03-11，非交互运行选择加固）
- 非交互运行时如果传入 `--api-key`，将直接使用该值。
- 认证阶段会优先保留 provider 匹配的环境变量 key，避免选错供应商 key。
- CLI 指定模型若对当前 key 不可用，非交互运行会自动回退到第一个 provider 可用模型。

## 同步记录（2026-03-11，修复分类与 repair report）
- 计划规范化阶段现会区分“合法性修复”和“内容性修复”。
- 发生内容性修复的 slide 会标记 `auto_repaired=true`。
- 每轮输出 JSON 现包含 `repair_report`，可追踪哪些页是模型原生生成、哪些页是规则补出、哪些字段被截断，以及哪些页属于高风险自动修复页。

## 同步记录（2026-03-11，repair 模块拆分）
- repair / normalize 逻辑现已从 `ppt_agent.py` 拆分到独立文件 `ppt_repair.py`。
- 主流程通过 `ppt_repair.normalize_plan(...)` 保持原有 repair report 输出契约不变。

## 同步记录（2026-03-12，高风险页定向修复）
- 运行时现可在配图前仅重写 `high_risk_auto_repair_slides`，不再强制整轮重写整套 PPT。
- 定向修复页通过 `ppt_repair.merge_targeted_slide_repairs(...)` 合并，并在 `repair_report` 中记录为 `targeted_repaired_slides`。

## 同步记录（2026-03-12，skip-review 回归路径）
- 新增 `--skip-review`，用于跳过 plan-review / render-review，只做生成、repair、配图和渲染的回归验证。
- 该路径产物现在会明确标记为“未评审”（`review_skipped=true`, `passed=false`），避免把 smoke run 误判为评审通过。

## 同步记录（2026-03-12，评审提前停止规则）
- 评审闭环新增两条提前停止条件：
  - 得分连续 3 轮无提升；
  - 新一轮 issues 没有解决任何上一轮问题且 issues 数量继续增加。
- 每轮评估 JSON 现会写出 `early_stop_reason`。

## 同步记录（2026-03-12，RunContext 与 manifest 布局）
- 运行产物现按单次 run 组织到 `artifact_root/runs/<run_id>/`。
- 新增 `manifest.json` 和每轮计划快照，便于追踪输入、参数、产物和最终结果。
- `run_id` 现在带有亚秒级时间细节和额外熵，避免高频连续运行时目录碰撞。
- 如果显式传入的 `--run-id` 已存在，流程现在会拒绝继续运行，避免把新旧产物混到同一目录。

## 同步记录（2026-03-12，评审失败持久化）
- 评审阶段异常不再直接中断且无产物。
- 失败的评审轮次现在也会写出 `eval_attemptN.json`，保留当前 PPT，并将 `manifest.json` 标记为 `review_failed`。

## 同步记录（2026-03-13，agent1 内 artifacts 目录树对齐）
- 默认 `artifact_root` 改为 `agent1/artifacts`。
- 每个 run 目录现在补齐 `logs/run.log` 和 `images/local_index.json`，并遵循固定的 `runs/<run_id>/...` 结构。

## 同步记录（2026-03-18，非交互运行兜底）
- 非交互运行不再因为 provider / model / thinking 选择而阻塞在 `input()`。
- 未传 `--provider` 时，非交互模式默认使用 `kimi`。
- 未传 `--model` 时，非交互模式默认选择第一个可用/默认模型。
- 当 `provider=kimi` 且 `--kimi-thinking=auto` 时，非交互模式默认关闭 thinking。
- 启动阶段会复用第一次 `/models` 查询结果，不再重复请求一次模型列表。

## 同步记录（2026-03-18，配图打分与测试环境清理）
- 配图打分阶段现会复用每页的 query embedding / token 预处理结果，减少对候选图片重复计算。
- Wikimedia 下载临时文件改为落在目标图片目录内，不再依赖系统 temp。
- 默认 `pytest` 运行现跳过 `release/` 归档测试目录，并关闭 `cacheprovider` 以消除当前环境下的缓存告警。
- 由于当前环境无法写入 `E:\workspace\agentdemo\temp`，`test_web_image_fetch.py` 的临时测试产物暂时回退到 `agent1/.test_tmp`。

## 同步记录（2026-03-18，PPT 成品质量增强）
- 生成提示词进一步强调：
  - 标题要有明确结论/观点，而不是泛泛主题词；
  - `core_message` 要表达单一清晰 takeaway；
  - 相邻页面尽量避免重复句式和重复 framing。
- 实验页提示词现在更强调在 caption / rationale 中明确写出 metric、baseline、trend 或 ablation factor。
- 渲染层增强了视觉层次：
  - 标题页增加路线图 chip；
  - 模块分隔页开始渲染已选中的 divider image；
  - 正文页增加文本/图片卡片容器与 SIGMOD stage chip。
- 文本框增加边距、段后间距和行距控制，提升密集页面的可读性。

## 同步记录（2026-03-18，轻量文案 polish pass）
- 在 `normalize_plan(...)` / 定向修复之后、`assign_images(...)` 之前新增了本地 heuristic 的 `polish_plan_content(...)`。
- 该阶段不新增 LLM 请求，主要做：
  - 把过于泛化的标题改写成更像结论的标题；
  - 将冗长的 `core_message` 压缩成更清晰的单句 takeaway；
  - 去掉重复 bullet，并尽量保留 4 条适合当前版式的要点；
  - 降低相邻页面标题的重复感。

## 同步记录（2026-03-18，支持从论文 PDF 自动抽图）
- `--images-dir` / `--image-dir` 现在变为可选，不再强制要求用户额外准备图片目录。
- 运行时会优先从输入论文 PDF 中自动提取嵌入图片作为候选配图。
- `--reference-ppts` / `--reference-ppt` 仅保留为可选的补充图片源，不再是默认假设。
- 同目录下的 `.pptx` 不再自动发现；只有显式传入 `--reference-ppts` / `--reference-ppt` 才会参与抽图。
- 抽取到的 PDF 图片会与本地图目录图片，以及可选的 PPTX 抽图结果，一起合并进入同一个检索池。
- 如果本地、PDF 抽图和可选 PPTX 抽图都为空，流程也不会在图片加载阶段直接失败，而是继续走 web-image / auto-draw 兜底。
- 抽图阶段新增过滤，尽量剔除明显的 logo、图标、小装饰图和极端长条小图，减少错误配图候选。
- 配图排序现在还会综合 `source_kind` 和 `quality_score`，让最终 PPT 更倾向选择更完整、更适合展示的大图候选。

## 同步记录（2026-03-19，`ppt_agent.py` 收缩为纯渲染模块）
- 完整的生成流水线入口已迁移到 `ppt_pipeline.py`。
- `ppt_agent.py` 现在只保留制作 PPT 的职责：
  - 版式/绘制辅助函数；
  - `render_ppt(...)`；
  - 基于 `--plan-json` 的 render-only CLI。
- 论文读取、抽图、规划、修复、评审、配图、manifest 等流水线职责现在保留在 `ppt_pipeline.py`。

## 同步记录（2026-03-19，使用命令文档对齐）
- 使用文档中的默认命令现统一指向 `ppt_pipeline.py`。
- 默认示例改为“只给论文，自动从 PDF 抽图”的使用方式。
- `--image-dir` 现在在文档中被明确标成可选增强输入，不再作为默认前提。
- `ppt_agent.py` 的命令示例只保留 render-only 场景，并通过 `--plan-json` 调用。

## 同步记录（2026-03-19，限制跨论文素材污染）
- 当当前 run 已经从目标论文 PDF 中抽到图片时，素材库中的 `local_dir` 图片不再无条件参与配图。
- 新增按当前论文别名进行过滤的逻辑：若本地图与当前论文的 `source_paper`、文件名 stem、caption 都对不上，就会在配图前被剔除。
- 这样可以避免“另一篇论文的素材图虽然语义接近，但仍被错误塞进当前 PPT”。

## 同步记录（2026-03-19，实验页更偏向图号明确的候选）
- 实验页 / 表格页的配图排序进一步收紧：
  - `source_paper` 为空的素材库图片会被额外降权；
  - 没有 `figure_id` 的 experiment/table 候选会被降权；
  - 如果页面文本显式提到 `Figure/Table`，没有 `figure_id` 的候选会再降一档。
- 这样可以减少“看起来像实验图，但其实不是论文中对应 Figure/Table”的误配。

## 同步记录（2026-03-23，密集页面版式收口）
- 正文页超长标题会更早截断，并放入更高的标题框。
- 实验页现在默认渲染更少的 bullet，且说明性文本字段会更早截断，以减少真实导出中的溢出。
- 图页右上角的检索元信息 chip 固定放在图片区上方。
- 图注 / 图示依据 / 局部映射文本框现在使用更紧的高度和字数预算，降低图文重叠风险。

## 同步记录（2026-03-23，矢量 PDF 整页渲染兜底）
- 论文抽图现在增加了 Windows-only 的整页渲染 fallback。
- 如果 `pypdf` 在某个明显像实验图/表页的页面上抽不到 bitmap，流程会把整页 PDF 渲染成 PNG，并继续作为 `paper_pdf_extract` 候选使用。
- 这样可以补回那些不是嵌入位图、而是矢量页面绘制内容的实验图与表格。

## 同步记录（2026-03-23，SIGMOD 阶段标签规范化）
- 计划里的 `sigmod_stage` 现在会先统一成英文 canonical token，再进入评审和配图。
- 最终页面展示仍然按目标语言本地化，不影响中文输出。

## 同步记录（2026-03-23，封面主标题本地化）
- 中文输出模式下，如果 CLI `--title` 是纯英文，而计划里已有中文 `deck_subtitle`，则封面主标题优先显示中文 `deck_subtitle`。
- 这样可以避免英文 CLI 标题直接泄漏到中文成品第一页。

## 同步记录（2026-03-24，图像映射显式修复）
- `image_part_mapping` 中的占位文本现在会在 repair 阶段被改写成具体的“图中区域 -> 论点”表述。
- plan summary 现在也会显式输出已分配图片文件名和 `duplicate_assigned_images`，减少评审器的误判空间。

## 同步记录（2026-03-24，矢量 PDF 候选图先裁主图区域）
- Windows 下的 PDF 渲染 fallback 不再把整页渲染图直接送入配图候选池。
- 页面渲染完成后，会先自动裁出主图/主表区域，再把裁切结果作为 `paper_pdf_extract` 候选。

## 同步记录（2026-03-24，图页文字补强）
- `use_image=true` 的页面现在要求输出更明确的图证据 bullets，而不是只给泛化结论。
- repair 会基于 `image_caption`、`image_rationale`、`image_part_mapping` 自动补强图页文字。
- 最终渲染时，有图页会保留更多可见解释文本：左侧最多 4 条 bullet，右侧图注 / 图示依据 / 局部映射也会显示更完整。
- planning 现在会优先生成“比较型 / 趋势型 / 局部证据型”这三类图页 bullet，而不是主要靠 repair 事后补。

## 同步记录（2026-03-24，移除显式阶段标签）
- `sigmod_stage` 不再属于当前活跃 slide schema，也不再出现在评审 summary 中。
- 封面 roadmap、模块页阶段列表、正文页阶段 chip 都已移除。
- 叙事推进改为通过模块顺序、页序和页面内容本身隐式体现。

## 同步记录（2026-03-24，纯文本页视觉补强）
- 纯文本页现在默认也会带右侧解释性视觉块，而不是回退成整页纯文字。
- 这个视觉块会在多种确定性样式之间轮换，因此缺图较多时成品不会显得过于单调。

## 同步记录（2026-03-24，PDF 实验图多裁切候选）
- 对矢量 PDF fallback 渲染出来的实验页，流程现在除了主图裁切外，还会稳定地产出少量子区域裁切。
- 这样可以增加真实论文图候选数量，减少缺图页，而不需要引入假图或无关本地图。

## 同步记录（2026-04-08，render-only 复用主渲染器并补齐回归测试）
- `ppt_agent.py` 现在收缩为更薄的 render-only 包装层，直接调用 `ppt_pipeline.render_ppt(...)` 完成绘制。
- 这样可避免 render-only 路径与主流程渲染器长期分叉。
- 回归测试现已显式覆盖正常 UTF-8 中文 fixture、module C 缺图时的 canvas fallback 保底，以及 render-only 入口委托行为。

## 同步记录（2026-04-08，render-only 输出名对齐与 weak-match 策略留痕）
- render-only 入口现已复用主流程的输出文件名规范，`--output deck` 会稳定写出 `deck.pptx`。
- render-only 入口现在也会校验 module/slides 的嵌套结构，坏 plan 会在入口直接报错。
- hard-rule 的 placeholder 检测现在按每张 slide 只计一次，避免标题和正文同时命中时重复扣分。
- placeholder 检测现在也会识别正常 UTF-8 中文，如 `自动补齐页`，不再依赖乱码字面量。

## 同步记录（2026-04-08，divider 阈值 CLI 回归）
- 回归测试现在会直接覆盖非法 `--divider-reuse-quality-gap-threshold` 的 CLI 拒绝。
- `manifest.json` 中记录的 `divider_reuse_quality_gap_threshold` 也已有回归约束，避免运行时持久化漂移。
- 数值型 CLI 参数的校验现在会在 provider/model 选择和 run 目录创建之前完成，避免无效调用留下副作用目录。
- `--total-slides` 现在也走同一个无副作用的前置校验路径。

## 同步记录（2026-04-08，UTF-8 repair helper 与显式 run-id 防护）
- `ppt_repair.py` 中活跃的中文图证据模板现已改为正常 UTF-8 文案，不再输出乱码 bullets 或 `image_part_mapping`。
- 回归测试现在也会覆盖 UTF-8 中文 repair helper 输出，以及显式重复 `--run-id` 的拒绝行为。
- `repair_report` 里 `image_part_mapping_auto_filled` / `image_part_mapping_rewritten` 现在也已按原始 mapping 是否为空正确区分。
- `ppt_agent.py` 在进入渲染前会先做最小 plan 顶层结构校验。
- `assign_images(...)` 在非 C 页因 weak match 从图页降级为纯文本页时，现会显式写入 `image_policy_reason=weak_match`，便于后续 review 读取真实策略原因。

## 同步记录（2026-04-08，区分供给不足与 weak-match）
- 初始图片池为空时，非 C 页不再被提前判成 `weak_match`。
- 这类页面会先继续保留为可配图页，等待 canvas / LLM fallback 先补足候选图。
- `plan summary` 现在会在 deck 级别同时暴露 `downgraded_for_shortage` 与 `downgraded_for_weak_match`，让评审器区分“没图可用”和“为了避免错配而主动不用图”。

## 同步记录（2026-04-08，divider-image 分配进入评审摘要）
- `image_policy_report` 现在会额外记录每个模块分隔页的 divider-image 分配结果。
- `plan summary` 因此可以直接暴露模块页是否拿到了图片资产，而不是让评审器靠间接推断。

## 同步记录（2026-04-08，divider / 内容页复用显式留痕）
- `image_policy_report` 现在还会显式暴露 `divider_content_duplicate_assets`。
- 这样 divider 与内容页是否复用了同一张图，会作为结构化信息进入评审摘要，而不是依赖评审器自行猜测。

## 同步记录（2026-04-08，divider 图优先避开内容页已用图）
- divider 图的选择现在会在内容页配图之后执行。
- 默认优先使用“内容页尚未占用”的图片候选；只有没有剩余候选时，才允许 divider / 内容页复用。

## 同步记录（2026-04-08，divider 去重带来的质量妥协可见）
- 如果 divider 为了避开内容页已用图而只能选到明显更弱的候选，`image_policy_report` 现在会显式暴露这种质量妥协。
- 这样后续 review 可以判断当前“不撞图优先”的策略是否值得继续保持，还是需要单独给 divider 做质量保底。

## 同步记录（2026-04-08，质量差距过大时允许 divider 复用）
- divider 仍然默认优先避开内容页已用图。
- 但如果最优未用 divider 候选和最优总体候选之间的质量差距过大，流程现在允许回退为 divider / 内容页复用，并写出 `reuse_reason=quality_gap`。
- 如果根本不存在未用 divider 候选，则会写出 `reuse_reason=pool_exhausted`。
- 这个质量差距阈值现在可以通过 `--divider-reuse-quality-gap-threshold` 配置。
- divider 的“质量妥协”记录现在反映真实分数差，不再依赖当前配置阈值是否被触发。
- canvas / LLM fallback 图现在只属于当前 attempt，不会泄漏到后续重试轮次。
