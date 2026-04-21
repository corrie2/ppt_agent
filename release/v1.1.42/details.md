# agent1 Details

## Review Summary
- Current full-pipeline entry is `agent1/ppt_pipeline.py`.
- `agent1/ppt_agent.py` is render-only.
- The active runtime already follows a layered ReAct-style loop, but that logic is distributed across pipeline, repair, review, render, and image modules.

## ReAct Framework View

### Agent Role Split
- `ppt_pipeline.py`
  - owns observation, planning, repair, assignment, review, stop conditions, and artifact persistence.
- `ppt_repair.py`
  - owns normalization, rule repair, and targeted slide merge.
- `ppt_review.py`
  - owns plan-review, render-review, and hard-rule inspection.
- `ppt_agent.py`
  - owns final PPT rendering only.
- `canvas_draw.py`, `image_create.py`, `image_evaluation.py`, `image_improve.py`
  - own image fallback generation and image-quality loops.

### Observe
The agent first collects runtime context and evidence.
- `parse_args()`
- `choose_provider(...)`
- `fetch_available_models(...)`
- `choose_model(...)`
- `ensure_model_access(...)`
- `get_api_key(...)`
- `prepare_run_context(...)`
- `read_paper(...)`
- `collect_candidate_images(...)`
- `filter_images_for_current_papers(...)`
- optional `fetch_web_images_prefer_bing(...)`

### Reason
The agent turns evidence into a repairable deck plan.
- `build_plan_with_llm(...)`
- `ppt_repair.normalize_plan(...)`
- `build_targeted_slide_repairs_with_llm(...)`
- `ppt_repair.merge_targeted_slide_repairs(...)`
- `polish_plan_content(...)`

### Act
The agent commits the current plan into artifacts.
- `assign_images(...)`
- fallback image order:
  - real images
  - deterministic canvas self-draw
  - LLM-generated images
- plan snapshots are persisted under the run artifact tree
- `render_ppt(...)` exports the PPT

### Reflect
The agent reviews both the plan and the rendered output.
- `ppt_review.summarize_plan_for_eval(...)`
- `ppt_review.evaluate_plan_review(...)`
- `ppt_review.summarize_rendered_ppt_for_review(...)`
- `ppt_review.evaluate_render_review(...)`
- `ppt_review.evaluate_hard_rule_review(...)`

### Decision
The next action depends on review results.
- pass:
  - finalize current attempt as `.final.pptx`
- fail but improvable:
  - synthesize `issues + suggestions` into next-round `feedback`
- stop:
  - max attempts reached, or
  - score not improved for 3 rounds, or
  - issues were not resolved and increased, or
  - review stage failed

## Main ReAct Loop

```text
Observe:
  runtime setup + papers + image pool + run context
Reason:
  build plan -> normalize -> targeted repair -> polish
Act:
  assign images -> render PPT -> persist artifacts
Reflect:
  plan review + render review + hard-rule review
Decision:
  finalize or feed review output into the next attempt
```

## Concrete Function Mapping

### Observe Layer
- `read_paper(...)`
- `extract_images_from_papers(...)`
- `extract_images_from_ppts(...)`
- `write_local_image_index(...)`

### Reason Layer
- `build_plan_with_llm(...)`
- `ppt_repair.normalize_plan(...)`
- `build_targeted_slide_repairs_with_llm(...)`
- `ppt_repair.merge_targeted_slide_repairs(...)`
- `polish_plan_content(...)`

### Act Layer
- `assign_images(...)`
- `render_ppt(...)`
- `write_run_manifest(...)`
- `append_run_log(...)`

### Reflect Layer
- `ppt_review.summarize_plan_for_eval(...)`
- `ppt_review.evaluate_plan_review(...)`
- `ppt_review.summarize_rendered_ppt_for_review(...)`
- `ppt_review.evaluate_render_review(...)`
- `ppt_review.evaluate_hard_rule_review(...)`

## Artifact Traceability
Each run writes to `agent1/artifacts/runs/<run_id>/`.
- `manifest.json`
- `logs/run.log`
- `plan/raw_plan_attemptN.json`
- `plan/normalized_plan_attemptN.json`
- `ppt/*.attemptN.pptx`
- `ppt/*.final.pptx`
- `eval/eval_attemptN.json`
- `images/local_index.json`

## Practical Review Order
If the goal is to audit the real runtime, read in this order:
1. `ppt_pipeline.py`
2. `ppt_repair.py`
3. `ppt_review.py`
4. `ppt_agent.py`
5. image fallback modules

That order matches the actual control flow better than starting from `ppt_agent.py`.
