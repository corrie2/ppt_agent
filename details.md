# ppt_agent Details

## 1. Current Workflow

`ppt_agent` now runs with a split architecture:
- [ppt_pipeline.py](/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py)
  - the active full workflow entry.
- [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py)
  - render-only entry.
- [ppt_repair.py](/E:/workspace/agentdemo/ppt_agent/ppt_repair.py)
  - normalization and repair.
- [ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py)
  - plan-review, render-review, and hard-rule review.

That means the real runtime workflow is:
1. Parse runtime args and resolve provider/model/API key.
2. Build run artifact directories and manifest.
3. Read paper text.
4. Build image candidate pool from:
   - paper PDF extraction,
   - optional local image dir,
   - optional explicit reference PPTs,
   - optional web-image supplement.
5. Ask the LLM to generate a structured PPT plan.
6. Normalize and repair the plan.
7. If some repaired slides are still high-risk, selectively regenerate only those slides.
8. Do a local polish pass to tighten titles, core messages, and bullets.
9. Assign images to slides.
10. If image supply is insufficient, fallback in this order:
    - real images,
    - deterministic canvas self-draw,
    - LLM-generated images.
11. Render the PPT.
12. Review the result in three layers:
    - `plan-review`
    - `render-review`
    - `hard_rule_review`
13. If passed, finalize.
14. If failed but still improvable, convert issues into feedback and loop again.
15. If max attempts / early-stop / review failure is hit, preserve the latest attempt as final output.

## 2. ReAct Interpretation

### Observe
The system collects evidence and runtime context.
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
The system turns evidence into a structured, repairable deck plan.
- `build_plan_with_llm(...)`
- `ppt_repair.normalize_plan(...)`
- `build_targeted_slide_repairs_with_llm(...)`
- `ppt_repair.merge_targeted_slide_repairs(...)`
- `polish_plan_content(...)`

### Act
The system commits the plan into slide artifacts.
- `assign_images(...)`
- fallback image generation when needed
- `render_ppt(...)`
- `write_run_manifest(...)`
- `append_run_log(...)`

### Reflect
The system judges whether the current attempt is acceptable.
- `ppt_review.summarize_plan_for_eval(...)`
- `ppt_review.evaluate_plan_review(...)`
- `ppt_review.summarize_rendered_ppt_for_review(...)`
- `ppt_review.evaluate_render_review(...)`
- `ppt_review.evaluate_hard_rule_review(...)`

## 3. Real Control Flow

### Full workflow entry
Use [ppt_pipeline.py](/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py) when you want:
- paper ingestion
- image collection
- LLM planning
- repair
- review loop
- final PPT output

### Render-only entry
Use [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py) only when:
- you already have a prepared `plan.json`
- you only need PPT drawing/layout/export

`render-only` does not do:
- paper reading
- plan generation
- plan repair
- image assignment
- review loop

## 4. Workflow Diagram

```mermaid
%%{init: {
  "themeVariables": {
    "fontSize": "12px"
  },
  "flowchart": {
    "nodeSpacing": 18,
    "rankSpacing": 24,
    "padding": 6,
    "diagramPadding": 6,
    "useMaxWidth": false
  }
}}%%
flowchart TD
    A[Start: ppt_pipeline.py] --> B[Parse args and resolve provider/model/API key]
    B --> C[Prepare RunContext and manifest]
    C --> D[Read paper text]
    D --> E[Collect image candidates]
    E --> F{allow_web_images?}
    F -- yes --> G[Fetch supplemental web images]
    F -- no --> H[Enter attempt loop]
    G --> H

    H --> I[Build plan with LLM]
    I --> J[Normalize and repair plan]
    J --> K{High-risk repaired slides?}
    K -- yes --> L[Targeted slide repair with LLM]
    K -- no --> M[Polish plan locally]
    L --> M
    M --> N[Assign images]
    N --> O{Real images sufficient?}
    O -- no --> P[Fallback: canvas self-draw then LLM image generation]
    O -- yes --> Q[Render PPT]
    P --> Q

    Q --> R[Plan review]
    R --> S[Render review]
    S --> T[Hard-rule review on real PPT]
    T --> U{All three passed?}

    U -- yes --> V[Finalize .final.pptx and write manifest]
    U -- no --> W{Early stop or max attempts?}
    W -- yes --> X[Preserve latest attempt as final output]
    W -- no --> Y[Convert issues and suggestions into feedback]
    Y --> H
```

## 5. Practical Reading Order
If you want to inspect the real workflow, read files in this order:
1. [ppt_pipeline.py](/E:/workspace/agentdemo/ppt_agent/ppt_pipeline.py)
2. [ppt_repair.py](/E:/workspace/agentdemo/ppt_agent/ppt_repair.py)
3. [ppt_review.py](/E:/workspace/agentdemo/ppt_agent/ppt_review.py)
4. [ppt_agent.py](/E:/workspace/agentdemo/ppt_agent/ppt_agent.py)
5. image fallback modules

That order matches the actual control flow.

