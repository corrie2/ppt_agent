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
- `{{OUTPUT_PPT_DIR}}`：默认 `{{ARTIFACT_ROOT}}\\runs\\{{RUN_ID}}\\ppt`
- `{{OUTPUT_JSON_DIR}}`：默认 `{{ARTIFACT_ROOT}}\\runs\\{{RUN_ID}}\\eval`
- `{{ARTIFACT_ROOT}}`：默认 `<ppt_agent>/artifacts`
- `{{RUN_ID}}`：可选；不传时自动生成

Artifact 根目录说明：
- 历史上的仓库根目录 `artifacts/` 已并入 `ppt_agent/artifacts`。
- 新运行产生的 manifest、plan、log、PPT 等产物都应统一写入 `ppt_agent\\artifacts\\runs\\<run_id>`。
- `{{RUN_ID}}` / 恢复运行 id 必须是单层安全目录名；目录穿越或嵌套路径无效。
- 图片调试报告必须留在 `ppt_agent\\artifacts` 下；`PPT_IMAGE_DEBUG_REPORT` 不得把输出重定向到 artifact 根目录之外。
- 测试应覆盖非法绝对调试报告路径，以及 filename-only override 写入当前 run 图片产物目录。
- 架构审查说明：
  - `ppt_agent/details.md` 现在作为 ReAct 视角的精简设计参考。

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
22. hard-rule 通过/失败语义：
   - 任意渲染后的图文重叠都属于阻断项；
   - 字号过小与标题重复在达到明确阈值前是警告项；
   - 页数不一致、越界/溢出、placeholder 泄漏、figure-id 不一致、实验证据引用不一致都属于阻断项。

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
- 新增 `--skip-review`，用于跳过 plan-review / render-review / hard-rule review，只做生成、repair、配图和渲染的回归验证。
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

## 同步记录（2026-03-13，ppt_agent 内 artifacts 目录树对齐）
- 默认 `artifact_root` 改为 `ppt_agent/artifacts`。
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
- 测试临时产物现在统一写入 `ppt_agent/artifacts/test_tmp`，保持与正常运行产物一致的 artifacts-only 约束。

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
- 这是过渡版本说明：当时会先把内部 `sigmod_stage` 统一成 canonical token，再进入评审和配图。
- 当前有效运行时已经移除显式 `sigmod_stage` 字段与页面阶段标签；这里保留该段只是为了说明旧版本演进轨迹。

## 同步记录（2026-03-23，封面主标题本地化）
- 中文输出模式下，如果 CLI `--title` 是纯英文，而计划里已有中文 `deck_subtitle`，则封面主标题优先显示中文 `deck_subtitle`。
- 这样可以避免英文 CLI 标题直接泄漏到中文成品第一页。

## 同步记录（2026-03-24，图像映射显式修复）
- `image_part_mapping` 中的占位文本现在会在 repair 阶段被改写成具体的“图中区域 -> 论点”表述。
- plan summary 现在也会显式输出已分配图片文件名和 `duplicate_assigned_images`，减少评审器的误判空间。
- `source_section` 的 fallback 不允许接受明显像正文残句的文本；即使包含英文字母，也应优先匹配真实章节标题。
- rendered PDF fallback 候选的 `metadata_confidence` 上限应低于 embedded 图，避免页级 caption fallback 抢过更可靠的真实图元数据。
- 如果 rendered 子区域已经存在，而 rendered 主图仍明显像论文页截图，就不要继续保留这个主图候选；应优先让局部 region 进入后续排序。
- 配图阶段应把高风险 rendered 主图当作“不可靠库存”；如果后续图页可能被迫吃这些页片段，应先补 canvas / LLM fallback 图，再做最终分配。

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

## 同步记录（2026-04-08，targeted repair 状态清理与细粒度留痕）
- 如果 targeted repair 把页面改成 `use_image=false`，就必须清空继承下来的 `image_path`、`vector_spec_path`、`image_retrieval_meta` 和 `image_part_mapping`，不能把旧图页状态残留到新页面。
- `plan summary` 现在只会为最终仍然 `use_image=true` 的页面统计 `assigned_image_assets` / `duplicate_assigned_images`，避免旧 `image_path` 污染评审摘要。
- targeted repair 的 `repair_report["content_repairs"]` 现在会保留细粒度原因码，再额外附加 `targeted_llm_repair_applied`，不再把真实修复动作折叠成单一标签。
- 如果 targeted repair 合并后的修复动作仍然很多，或页面本身已有 legality repair / high-risk 状态，就必须继续保持 `repair_summary["high_risk"]` 和 `high_risk_auto_repair_slides`，不能在 targeted merge 时被无条件清空。
- 如果页面之所以仍然 high-risk 是因为继承了旧的 legality repair，那么 `high_risk_auto_repair_slides[*]["reasons"]` 里也必须保留这些 legality 原因，不能只剩 content repair 标签。
- 但 inherited legality 原因也必须结合 targeted edit 重新判断；如果 targeted repair 明确修好了旧的 legality 问题（例如补上正式标题），就要把对应 legality reason 清掉，不能继续作为 stale high-risk 留痕保留。
- 这种 legality 清理同样适用于列表类型修复，例如 `image_query_not_list_replaced`、`image_part_mapping_not_list_replaced`。
- 另外，旧页面上的 `repair_summary["high_risk"]=true` 不能单独作为继续保留 high-risk 的理由；targeted repair 之后必须根据当前仍然存在的 legality/content reasons 重新计算。
- 同样也要清理后来已失效的 inherited content-repair 原因，尤其是 `missing_image_caption_filled`、`missing_image_rationale_filled`、`image_part_mapping_auto_filled` / `image_part_mapping_rewritten` 这类 fallback/autofill 留痕。
- 这种 inherited content 清理必须基于“最终合并后的页面状态”判断，不能只看最新一次 `slide_raw` 有没有显式重传这些字段；否则后续无关 targeted edit 也会把 stale telemetry 一直带下去。
- 同样，当 targeted repair 最终把页面切成 `use_image=false` 时，继承下来的图片字段形状类 legality 原因也要一起清掉，因为这些字段已经不属于最终页面状态。

## 同步记录（2026-04-09，Curator 全流程评审对齐）
- 当真实可用证据图数量远小于内容页数量时，即使本轮没有新的 `downgraded_for_shortage`，也要把 deck 标记为 `real_image_budget_constrained=true`，避免 plan-review 误把“保留稀缺真实图证据”的方案判成硬失败。
- `image_policy_report` 现在会额外暴露 `total_content_slides`、`text_only_content_slides_after_policy`、`real_image_budget_constrained`。
- 图片分配完成后，如果 `image_caption` 里还残留旧的 `Figure N` / `Table N` 编号，需要按最终分配到的 `image_retrieval_meta.figure_id` 自动对齐，避免 hard-rule 再报 caption / metadata 不一致。
- 封面装饰图形也必须完全落在 slide canvas 内，不能再依赖“纯装饰越界不算问题”这种隐含假设。

## ASCII Update Note (2026-04-10)
- Hard-rule blocking semantics were updated earlier in this session.
- Artifacts-only output rule: render-only output must stay under `ppt_agent/artifacts`, relative `--output` resolves under `ppt_agent/artifacts/render_only/`, full-pipeline `--artifact-root` must stay under `ppt_agent/artifacts`, and test temporary files now stay under `ppt_agent/artifacts/test_tmp`.

## ASCII Update Note (2026-04-10, Artifact Path Validation Hardening)
- Full-pipeline `--artifact-root` validation now happens before provider/model/API setup, so invalid roots fail without extra side effects.
- Render-only absolute output/cache paths now use real path ancestry checks instead of string-prefix checks.
- Relative render-only `--image-cache-dir` now resolves under `ppt_agent/artifacts/...`.

## ASCII Update Note (2026-04-10, Relative Artifact Root and No-Side-Effect Validation)
- Relative full-pipeline `--artifact-root` now resolves under `ppt_agent/artifacts/...`.
- Render-only now validates `--image-cache-dir` before creating output directories.

## ASCII Update Note (2026-04-10, Repo-Relative Artifact Paths and Test Isolation)
- Repo-relative `ppt_agent/artifacts/...` paths now stay stable and are not re-nested.
- Artifact-path regressions now write only under `ppt_agent/artifacts/test_tmp/...`.

## ASCII Update Note (2026-04-11, Curator Weak-Match and Module-B Text Cleanup)
- Weak-match non-Module-C slides now get canvas / LLM fallback-image attempts before final text-only downgrade.
- zh plan polishing now localizes stray English technical terms into normal UTF-8 Chinese instead of `????` placeholders, and compresses Module B `data_structure_explanation` fields more aggressively.
- `canvas_draw.py` zh keywords and fallback labels now stay in normal UTF-8 Chinese so canvas fallback figures do not render mojibake text.

## 同步记录（2026-04-14，文档一致性修复）
- 当前 render-only 示例应把相对 `--output` 视为“文件名”，实际会落到 `ppt_agent/artifacts/render_only/`，而不是任意相对目录。
- 当前网页补图路径应描述为“先 Bing，后 Wikimedia 回退”；`fetch_wikimedia_images(...)` 是回退辅助函数，不再是对外主描述。
- 当前有效运行时已经明确移除显式 `sigmod_stage` 字段；任何保留该字段的段落都只用于解释历史版本，不应再作为活跃 prompt/schema 约束。

## 同步记录（2026-04-14，可选 LangGraph 编排入口）
- 新增 `ppt_graph.py` 作为可选的 LangGraph 编排入口。
- 第一版 LangGraph 仅把 orchestration 收口为较粗粒度节点（`bootstrap`、`prepare_inputs`、`run_attempt`），刻意复用现有业务函数，不重写渲染、配图与评审内部实现。
- 该入口保持与经典 `ppt_pipeline.py` 一致的 artifacts 布局、`--skip-review` 语义，以及 `plan-review + render-review + hard-rule review` 三层通过规则。

## 同步记录（2026-04-14，`ppt_pipeline.py` 主入口委托）
- `ppt_pipeline.py` 继续作为完整流程的稳定 CLI 入口保留。
- 其 `main()` 现在会委托给 `ppt_graph.run_langgraph(...)`，避免旧入口和 LangGraph 入口长期形成两套编排。
- 为兼容现有 patch / 回归测试，委托前会把 `ppt_pipeline.*` 的当前函数绑定同步到 `ppt_graph`，确保测试替身和运行时行为一致。

## 同步记录（2026-04-14，LangGraph 节点细化）
- 初版较粗的 `run_attempt` 已拆成更标准的显式节点：
  - `validate_inputs`
  - `resolve_model_auth`
  - `initialize_run`
  - `begin_attempt`
  - `build_plan`
  - `normalize_repair`
  - `assign_images`
  - `render_attempt`
  - `plan_review`
  - `render_review`
  - `hard_rule_review`
  - `finalize_attempt`
- review 节点异常现在会路由到专门的 `review_failed` 收口节点，继续保留原有的失败态 `eval_attemptN.json` 落盘与最终 PPT 复制语义，不会因为图节点拆分而丢失产物。

## 同步记录（2026-04-14，LangGraph 节点测试与认证状态拆分）
- 新增针对 LangGraph 的节点级回归测试，覆盖：
  - `--skip-review` 路由；
  - plan-review 节点异常捕获；
  - `review_failed` 收口节点的产物落盘；
  - review 聚合与下一步分流；
  - `ppt_pipeline.main()` 的委托稳定性。
- 同时把 provider/model/api-key 选择从原先偏大的 bootstrap 逻辑拆成独立状态节点：
  - `validate_inputs`
  - `resolve_model_auth`
  - `initialize_run`
- 这样图状态推进更清楚，但不改变当前 artifacts、评审和失败收口语义。

## 同步记录（2026-04-14，Review 子图收口）
- review 尾部现在进一步拆成显式节点：
  - `aggregate_reviews`
  - `persist_eval`
  - `complete_run`
- 图里现在会明确区分：
  - 三层评审结果聚合；
  - 每轮 `eval_attemptN.json` 持久化；
  - 下一步是继续下一轮还是结束；
  - 最终 PPT 复制与 manifest 收尾。
- 这样 review 路径更接近标准 LangGraph 子图写法，同时保持现有 pass、early-stop 和 `review_failed` 语义不变。

## 同步记录（2026-04-15，图片准备节点拆分与 Checkpoint 恢复）
- 原来的图片/输入准备阶段已经拆成显式节点：
  - `load_papers`
  - `collect_base_images`
  - `collect_web_images`
  - `finalize_image_pool`
- 运行时现在会把图状态 checkpoint 写到 `artifacts/runs/<run_id>/checkpoints/`。
- 新增 `--resume-run-id <run_id>`，可从 `latest.json` 记录的 `next_node` 继续执行。
- 新增 `--checkpoint-mode off`，用于关闭 checkpoint 持久化。

## 同步记录（2026-04-15，Checkpoint 序列化脚本入口修复）
- 修复了 `python .\ppt_pipeline.py` 这种脚本入口下的 checkpoint 序列化问题。
- `RunContext` 等运行时 dataclass 现在按 dataclass 结构和类型名序列化，而不再只依赖模块内 `isinstance(...)` 身份判断。
- 这样 `initialize_run` 阶段不会再因为 `TypeError: Object of type RunContext is not JSON serializable` 中断。

## 同步记录（2026-04-15，Checkpoint 安全性与 Resume CLI 修复）
- checkpoint 落盘时现在会对 `api_key` 脱敏，不再把密钥明文写入 artifact JSON。
- `PaperDoc.text` 不再整段写入 checkpoint；恢复时如果源文件仍存在，会按需重新读取论文文本。
- `--resume-run-id` 不再为了通过 CLI 解析而强制要求重复传入 `--paper`。
- 相对 `--artifact-root`（如 `.\artifacts`）现在会正确解析到项目 artifact 根，不会再错误嵌套成 `artifacts\artifacts\...`。

## 同步记录（2026-04-15，PDF 候选图可靠性刷新）
- rendered 主图裁切和 detected region 现在默认会同时保留到候选池，不再让 region 直接硬替代主图。
- 抽图过滤改成“硬过滤 + 软评分”，降低黑白流程图、表格、细长 pipeline 图、算法框等有效图被误杀的概率。
- 候选去重现在同时使用 SHA1 和感知哈希，近似重复时会优先保留来源更可靠、质量更高、元数据更可信、视野更完整的版本。
- 当 PDF 抽图已存在时，`images_dir` 本地图默认不再直接丢弃；弱对齐素材先降权，只有明显属于别的论文/主题时才过滤。
- 运行时现在会默认把候选图调试信息写到 run 目录下的 JSONL 报告，便于后续排查漏图和误配图。

## 同步记录（2026-04-15，ImageAsset 元数据置信度收紧）
- `find_best_paper_context(...)` 现在会拒绝纯数字/噪声型 section title，并显式返回 fallback confidence。
- 弱 figure-mention / OCR 片段不再自动覆盖更可靠的 sidecar 或文件名元数据。
- `build_image_asset(...)` 只有在 fallback confidence 足够高时才会采用 fallback 的 caption / section。

## 同步记录（2026-04-15，LLM 输出本地 JSON 修复兜底）
- `call_llm_json(...)` 现在会在判定失败前先尝试一次本地坏 JSON 修复。
- 修复步骤会去掉 Markdown 包装、抽取 JSON 主体、补齐被截断的字符串/括号，并在必要时小范围裁掉损坏尾部后再次 `json.loads(...)`。
- 明显不是 JSON 的输出仍会正常失败；这个兜底只服务于“几乎正确但尾部损坏”的 JSON。

## 同步记录（2026-04-20，Artifact 临时文件与 LangGraph fallback）
- Bing Web 图片下载现在会把临时下载文件写入 Bing artifact 目录，而不是系统临时目录。
- 当当前环境没有安装可选的 `langgraph` 包时，`ppt_graph.py` 会回退到最小本地状态图运行器，保证测试收集和图编排在轻量依赖环境中仍可执行。
- `--image-max-regen` 文档已同步到真实运行时约束：默认 `3`，有效范围 `1..3`。

## 同步记录（2026-04-20，Checkpoint 密钥与图片校验加固）
- checkpoint 持久化现在会在写入 artifact JSON 前同时脱敏顶层 `api_key` 与嵌套的 `args.api_key`。
- 本地图片目录候选和网页下载图片进入索引/分配前必须通过可读图片校验。
- `ppt_pipeline.py` 已补齐 `Any` 导入，使 `ImageAsset.debug_info` 的类型声明与运行时代码保持一致。

## 同步记录（2026-04-20，测试必需依赖）
- `requirements.txt` 现在包含 `pytest>=8.0.0`，因为项目已提供 `pytest.ini` 并支持 `python -m pytest`。
- `requirements.txt` 现在包含 `pytesseract>=0.3.13`。
- 系统 Tesseract 已安装在 `C:\Users\22834\AppData\Local\Programs\Tesseract-OCR\tesseract.exe`，`ppt_pipeline.py` 会从环境变量、用户级安装目录、Program Files 和项目 tools 目录自动发现它。

