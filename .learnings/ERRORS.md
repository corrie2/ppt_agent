# Errors

## Purpose

Use this file to record non-obvious failures, regressions, incorrect assumptions, and repeated mistakes observed in this repository as part of the project-local self-improvement workflow.

If the same class of error could be prevented by a standing rule, summarize that rule in `AGENTS.md`.

## Entry Template

```md
## ERR-YYYYMMDD-001
- Logged: YYYY-MM-DD
- Priority: low | medium | high
- Status: open | in_progress | resolved | prevented
- Area: <module, workflow, or topic>
- Summary: <one-line description of the failure>
- Error: <actual error message, wrong behavior, or incorrect assumption>
- Context: <how it happened, trigger, scope, and impact>
- Suggested Fix: <repair or prevention step>
- Metadata:
  - Reproducible: yes | no | partial
  - Related Files: <path1>, <path2>
  - See Also: <LRN-... / FEAT-... / ERR-...>
- Resolution:
```

## Entries

Add new entries below this line.

## ERR-20260407-001
- Logged: 2026-04-07
- Priority: medium
- Status: resolved
- Area: release workflow
- Summary: Release version chosen from `release/` folders alone can collide with an existing version already recorded in `agent1/log.md`
- Error: A new documentation snapshot was first created as `agent1/release/v1.1.33`, then verification showed `agent1/log.md` already had an older `v1.1.33` entry.
- Context: The release directory list is not a complete source of truth for historical version numbers in this repo, so using folder names alone can produce duplicate release IDs and inconsistent changelog history.
- Suggested Fix: Before creating a new `agent1/release/v*` snapshot, check both `agent1/release/` and `agent1/log.md`, then pick the next unused version across both.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/log.md`, `agent1/release/`, `.learnings/ERRORS.md`
  - See Also:
- Resolution: Renamed the new snapshot to `agent1/release/v1.1.41` and updated the appended log entry to `v1.1.41`.

## ERR-20260407-002
- Logged: 2026-04-07
- Priority: medium
- Status: resolved
- Area: review pipeline
- Summary: Hard-rule placeholder detection missed non-content slides because it depended too narrowly on title heuristics
- Error: A placeholder cover slide could pass hard-rule review when the placeholder text was present but the text box did not satisfy the title-extraction heuristic.
- Context: `evaluate_hard_rule_review(...)` originally ran placeholder checks only on content-slide titles. This left title/divider slides outside the placeholder check path and made detection sensitive to font/position heuristics instead of the rendered text content itself.
- Suggested Fix: Run baseline placeholder/overflow/font checks across every slide in the exported PPT, and detect placeholder leakage from rendered text content rather than only from derived title candidates.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_review.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also:
- Resolution: Expanded hard-rule review to scan the whole deck and added a regression test for placeholder detection on a cover slide.

## ERR-20260408-001
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: render-only maintenance
- Summary: A duplicated render-only renderer drifted from the main pipeline renderer while tests still passed because fixtures and coverage were too weak
- Error: `agent1/ppt_agent.py` kept its own copy of rendering/layout code, including stale mojibake strings, while regression tests used corrupted Chinese fixtures and had no render-only entry coverage.
- Context: Once `ppt_pipeline.py` became the active full entry, keeping a second renderer in `ppt_agent.py` created ongoing output drift risk. Weak tests masked the issue because they did not validate normal UTF-8 Chinese paths or the render-only entrypoint.
- Suggested Fix: Keep `ppt_agent.py` as a thin wrapper over `ppt_pipeline.render_ppt(...)`, use normal UTF-8 fixtures in tests, and add explicit regression coverage for render-only delegation plus image-shortage behavior.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_agent.py`, `agent1/ppt_pipeline.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260407-002`
- Resolution: Replaced `ppt_agent.py` with a thin render-only wrapper, rewrote the affected tests with UTF-8 Chinese fixtures, and added render-only + shortage regressions.

## ERR-20260408-002
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: entrypoint consistency
- Summary: Render-only kept drifting on small but user-visible semantics because it reused the renderer but not the surrounding entrypoint rules
- Error: `ppt_agent.py` initially delegated drawing to `ppt_pipeline.render_ppt(...)` but still skipped output-name normalization and top-level plan-shape validation, while weak-match downgrades in `assign_images(...)` also failed to leave a policy reason for review.
- Context: Sharing the core renderer alone was not enough; the wrapper still needs to preserve the same CLI/output semantics and expose policy decisions to downstream review. Otherwise users see inconsistent filenames and reviewers lose the downgrade rationale.
- Suggested Fix: Keep render-only aligned with full-pipeline output normalization and minimal input validation, and require image-policy downgrades to leave explicit machine-readable reasons.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_agent.py`, `agent1/ppt_pipeline.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-001`
- Resolution: Reused `normalize_output_name(...)` in `ppt_agent.py`, added top-level plan validation, recorded `image_policy_reason=weak_match`, and added regression tests for all three behaviors.

## ERR-20260408-003
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: retry-state isolation
- Summary: Attempt-local fallback assets were mutating the shared candidate image pool and contaminating later retries
- Error: `assign_images(...)` appended canvas / LLM fallback images directly into the shared `images` list even though the outer retry loop reused that same list across attempts.
- Context: A failed attempt could change the next attempt's image budget, weak-match decisions, and review summary by leaking generated fallback assets into later rounds. This broke retry independence and made behavior harder to reproduce.
- Suggested Fix: Treat fallback-generated assets as attempt-local working state unless the workflow explicitly intends cross-attempt persistence, and add regressions that assert caller-owned candidate pools are not mutated.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_pipeline.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-002`
- Resolution: `assign_images(...)` now uses a local working image pool for fallback assets, and regression coverage now checks that caller-owned candidate lists remain unchanged after fallback generation.

## ERR-20260408-004
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: review semantics
- Summary: Skip-review and placeholder hard-rule paths can mislead downstream automation when state semantics are overloaded or counted twice
- Error: `--skip-review` runs were persisted as `passed=true`, and hard-rule placeholder detection could charge the same slide twice when both title and body matched placeholder text.
- Context: Smoke runs are not quality passes, and per-slide placeholder leakage should not receive double penalty because of duplicated detection paths. Both behaviors distort downstream gating and make review scores harder to interpret.
- Suggested Fix: Keep an explicit unreviewed marker for skip-review runs, and deduplicate placeholder penalties at the slide level before applying score impact.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_pipeline.py`, `agent1/ppt_review.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260407-002`
- Resolution: Skip-review persistence now emits `review_skipped=true` with `passed=false`, hard-rule placeholder leakage is counted once per slide, and regressions cover both semantics.

## ERR-20260408-005
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: encoding-aware review rules
- Summary: Placeholder detection and tests can still drift if they rely on mojibake literals instead of real UTF-8 text
- Error: Hard-rule placeholder detection still matched a garbled Chinese literal, and placeholder regressions used the same corrupted string, so normal UTF-8 Chinese placeholder slides were not actually covered.
- Context: This masked a real detection gap because tests passed on corrupted fixtures rather than the strings users would really see in exported decks.
- Suggested Fix: Keep review wordlists and regressions in normal UTF-8 for user-visible text, especially for placeholder and language-consistency checks.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_review.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-001`
- Resolution: Replaced the placeholder wordlist entry with UTF-8 `自动补齐页`, rewrote the regressions to use normal Chinese fixtures, and added a Chinese-only placeholder detection test.

## ERR-20260408-006
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: runtime isolation
- Summary: Same-second runs and late CLI validation can still corrupt artifact isolation and leave side-effect directories behind
- Error: `build_run_id(...)` could return the same value for rapid consecutive runs with identical inputs, and invalid numeric CLI arguments were only rejected after provider/model setup and run-dir creation had already started.
- Context: This made artifact trees collide under load and allowed invalid invocations to leave behind misleading `runs/<run_id>/` directories or logs.
- Suggested Fix: Add sub-second entropy to run-id generation and keep numeric CLI validation in a pure preflight stage before any side effects.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_pipeline.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260407-001`, `ERR-20260408-003`
- Resolution: `build_run_id(...)` now includes sub-second detail and extra entropy, numeric CLI validation was moved into an early pure preflight step, and regressions now cover both behaviors.

## ERR-20260408-007
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: repair text + run isolation
- Summary: Active zh repair helpers and explicit run-id reuse can still reintroduce mojibake or silently merge runs
- Error: `ppt_repair.py` still contained active mojibake Chinese templates used during image-mapping and visual-evidence strengthening, and explicit `--run-id` reuse silently wrote into an existing run directory.
- Context: Even after placeholder cleanup, the zh repair path could still inject garbled bullets/mapping into normalized plans. Separately, explicit run-id reuse had no resume semantics and could mix artifacts from distinct executions.
- Suggested Fix: Keep active repair helper text in normal UTF-8 and reject explicit duplicate `--run-id` values unless a true resume mode is implemented.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/ppt_pipeline.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-005`, `ERR-20260408-006`
- Resolution: Replaced the active zh repair helper strings with UTF-8 Chinese text, added duplicate `--run-id` rejection in `prepare_run_context(...)`, and added regressions for both behaviors.

## ERR-20260408-008
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: repair semantics + CLI preflight
- Summary: Repair-report labels and `--total-slides` validation can drift if they are derived too late from post-repair state
- Error: `repair_report` labeled empty image mappings as rewritten because it checked the repaired mapping instead of the original input, and invalid `--total-slides` was only rejected deep inside the planning path.
- Context: This made repair telemetry misleading and allowed a structurally invalid CLI invocation to survive until after expensive setup work had already begun.
- Suggested Fix: Derive repair labels from the pre-repair state and keep all numeric runtime guards in the early no-side-effect preflight.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/ppt_pipeline.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-006`
- Resolution: `repair_report` now preserves the original mapping-empty vs rewritten distinction, `--total-slides` is validated in the early runtime preflight, and regressions cover both behaviors.

## ERR-20260408-009
- Logged: 2026-04-08
- Priority: medium
- Status: resolved
- Area: targeted repair state merge
- Summary: Targeted repair could keep stale image-assignment state and lose detailed repair telemetry when a slide changed modes
- Error: `merge_targeted_slide_repairs(...)` copied `image_path` / retrieval metadata from the previous slide even when the repaired slide ended with `use_image=false`, and top-level `repair_report["content_repairs"]` collapsed the merge to only `targeted_llm_repair_applied`.
- Context: This made review summaries count text-only slides as if they still had assigned images and made targeted repair audits much less informative than normal normalize-path repair telemetry.
- Suggested Fix: Treat targeted repair as a full state transition: clear inherited image fields when `use_image=false`, count assigned image assets only for final image slides, and preserve detailed targeted-repair reason codes alongside the targeted marker.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/ppt_review.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-008`
- Resolution: Targeted merge now clears stale image artifacts on text-only output, plan summary ignores `image_path` on non-image slides, and regressions cover both stale-image cleanup and detailed targeted-repair telemetry.

## ERR-20260409-001
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair risk reporting
- Summary: Targeted repair telemetry could preserve detailed actions but still silently clear the slide's high-risk classification
- Error: `merge_targeted_slide_repairs(...)` merged detailed `content_repairs` correctly, but still hard-coded `repair_summary["high_risk"]=false` and always removed the slide from `repair_report["high_risk_auto_repair_slides"]`.
- Context: This made repair-heavy targeted fixes look low-risk in audit output even when they auto-filled multiple fields or inherited prior legality/high-risk state.
- Suggested Fix: Recompute targeted-repair high-risk state from the merged legality/content repair reasons and mirror that state back into both slide-level and deck-level telemetry.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-009`
- Resolution: Targeted merge now recomputes high-risk state from merged repair reasons, re-adds qualifying slides to `high_risk_auto_repair_slides`, and regressions assert both slide-level and deck-level high-risk telemetry.

## ERR-20260409-002
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair deck-level telemetry
- Summary: Targeted high-risk reporting could preserve the risk flag but still omit inherited legality reasons from deck-level `reasons`
- Error: `merge_targeted_slide_repairs(...)` restored `high_risk_auto_repair_slides`, but its emitted `reasons` payload only contained merged content-repair actions even when the high-risk status came from inherited legality repairs.
- Context: This made deck-level audit output incomplete: the slide still appeared as high-risk, but the reported reason list no longer explained the inherited structural repairs that kept it high-risk.
- Suggested Fix: Build targeted deck-level high-risk reasons from inherited legality repairs plus merged content-repair actions, and add a regression that starts from a slide with pre-existing legality repairs.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260409-001`
- Resolution: Targeted deck-level high-risk reporting now includes inherited legality reasons, and regression coverage verifies the inherited-legality case explicitly.

## ERR-20260409-003
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair legality resolution
- Summary: Targeted repair could preserve inherited legality reasons even after the targeted edit explicitly fixed them
- Error: `merge_targeted_slide_repairs(...)` carried inherited legality reasons such as `missing_title_filled` into the merged slide and deck-level high-risk report even when the targeted repair supplied a real replacement title.
- Context: This kept slides falsely high-risk with stale legality telemetry and made targeted-repair audit output drift from the actual repaired slide state.
- Suggested Fix: Recompute inherited legality reasons against the targeted edit itself and clear any legality reason that the targeted repair explicitly resolves; add regressions for both unresolved and resolved legality cases.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260409-002`
- Resolution: Targeted repair now clears `missing_title_filled` only when the targeted edit explicitly provides a replacement title, keeps unresolved legality reasons visible, and regressions cover both behaviors.

## ERR-20260409-004
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair legality/high-risk recomputation
- Summary: Targeted repair legality cleanup was too narrow and prior high-risk state could stay sticky after the underlying reasons were resolved
- Error: `merge_targeted_slide_repairs(...)` only cleared `missing_title_filled`, leaving other resolved legality reasons such as `image_query_not_list_replaced` and `image_part_mapping_not_list_replaced` stale, and it also treated prior `repair_summary["high_risk"]` as sufficient to keep the slide high-risk.
- Context: This made targeted-repair telemetry drift from the actual repaired slide state: legality reasons could remain after being fixed, and slides could stay high-risk even when no active legality/content reason still justified that status.
- Suggested Fix: Expand legality cleanup to all currently inherited reason types that a targeted edit can explicitly resolve, and recompute `high_risk` only from still-active legality/content reasons instead of inheriting the previous risk flag blindly.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260409-003`
- Resolution: Targeted repair now clears resolved list-shape legality reasons, no longer keeps `high_risk` sticky from prior state alone, and regressions cover both legality cleanup and risk de-escalation.

## ERR-20260409-005
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair content telemetry cleanup
- Summary: Targeted repair could still preserve stale inherited content-repair reasons after later edits explicitly fixed the underlying fields
- Error: `merge_targeted_slide_repairs(...)` kept unioning previous content-repair actions like `missing_image_caption_filled`, `missing_image_rationale_filled`, and `image_part_mapping_auto_filled`, so those reasons remained in telemetry even after a later targeted repair supplied real caption/rationale/mapping values.
- Context: This inflated `repair_summary["content"]`, could keep `len(content_repairs) >= 2`, and prevented valid high-risk downgrades even though the actual repaired slide no longer needed those fallback/autofill repairs.
- Suggested Fix: Re-evaluate inherited content-repair reasons against the targeted edit, clear any reason made obsolete by explicit replacement values, and add regressions for both telemetry cleanup and resulting risk downgrade.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260409-004`
- Resolution: Targeted repair now filters stale inherited content-repair reasons before merging telemetry, and regressions verify both action-list cleanup and high-risk de-escalation.

## ERR-20260409-006
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair current-state reconciliation
- Summary: Targeted inherited content cleanup could still miss stale reasons when the latest edit touched unrelated fields but the current slide state was already fixed
- Error: `merge_targeted_slide_repairs(...)` originally cleared stale inherited caption/rationale/mapping reasons only when the latest `slide_raw` explicitly resupplied those fields, so later unrelated targeted edits could keep obsolete inherited content-repair telemetry alive.
- Context: This made content-repair lists and high-risk status depend too much on whether the latest targeted patch repeated already-correct fields, instead of on the actual final merged slide state.
- Suggested Fix: Reconcile inherited content-repair cleanup against the final merged slide state, and add regressions for later unrelated targeted edits where the current slide state is already fixed.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260409-005`
- Resolution: Targeted inherited content cleanup now evaluates the final merged slide state and regressions cover both current-state cleanup and the resulting risk downgrade.

## ERR-20260409-007
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: targeted repair text-only legality cleanup
- Summary: Text-only targeted repairs could still preserve stale inherited image-shape legality reasons
- Error: `merge_targeted_slide_repairs(...)` originally cleared inherited `image_query_not_list_replaced` / `image_part_mapping_not_list_replaced` only when the latest targeted edit explicitly resupplied those fields as lists, so converting a slide to `use_image=false` could still leave stale image-shape legality telemetry behind.
- Context: This kept slides falsely high-risk after a legitimate image-to-text transition even though the final merged slide state no longer contained those image fields at all.
- Suggested Fix: Reconcile inherited image-shape legality cleanup against the final `use_image` state, and add a regression for the text-only transition case.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_repair.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260409-006`
- Resolution: Targeted legality cleanup now clears inherited image-shape legality reasons when the final merged slide is text-only, and a regression verifies the resulting legality/high-risk cleanup.

## ERR-20260409-008
- Logged: 2026-04-09
- Priority: medium
- Status: resolved
- Area: full-flow review alignment
- Summary: End-to-end review could fail a valid deck when constrained real-image budget and stale caption figure ids were not reconciled into machine-readable summary state
- Error: A full `curator.pdf` run stopped early with plan-review failing the normal no-image cap despite only 8 real paper images for 27 content slides, while hard-rule review also flagged the cover slide's decorative off-canvas shapes and a stale caption `figure_id` left behind after image reassignment.
- Context: Review logic depended too narrowly on `downgraded_for_shortage`, not on the broader real-image budget constraint, and image assignment preserved old caption numbering even when the selected asset metadata changed. Decorative off-canvas shapes also counted as rendered overflow.
- Suggested Fix: Emit explicit constrained-budget telemetry (`total_content_slides`, `text_only_content_slides_after_policy`, `real_image_budget_constrained`), reconcile caption figure ids against the final assigned asset, keep decorative shapes inside the canvas, and add regressions plus a real end-to-end rerun.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_pipeline.py`, `agent1/ppt_review.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-004`
- Resolution: Added constrained-budget image-policy telemetry, aligned caption ids to final retrieval metadata, moved cover decorations inside bounds, added regressions, and verified the rerun passed on attempt 1 with `hard-rule review: score=100`.

## ERR-20260410-001
- Logged: 2026-04-10
- Priority: medium
- Status: resolved
- Area: artifact-path validation ordering and containment
- Summary: Artifacts-only path enforcement regressed because validation happened after provider/model setup and render-only containment used string-prefix checks
- Error: `ppt_pipeline.main()` rejected invalid `--artifact-root` only after provider selection, API key lookup, and model discovery had already started, while `ppt_agent.py` used lowercase string `startswith(...)` checks that could falsely allow sibling paths like `agent1/artifacts_bad/...`. Relative render-only `--image-cache-dir` values were also resolved from the current working directory instead of normalizing into `agent1/artifacts`.
- Context: This broke the intended no-side-effect preflight behavior for invalid output roots and made the new artifacts-only guardrail vulnerable to prefix-collision paths and inconsistent cache-path UX.
- Suggested Fix: Validate `--artifact-root` immediately after CLI argument sanity checks, centralize artifacts containment in a real path-ancestry helper, and normalize relative render-only cache paths under `agent1/artifacts`.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_pipeline.py`, `agent1/ppt_agent.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `v1.1.68` artifacts-only output rule
- Resolution: Added `validate_artifact_root_path(...)`, moved full-pipeline artifact-root validation ahead of provider/model setup, switched render-only output/cache enforcement to real path ancestry checks, normalized relative render-only cache paths into `agent1/artifacts`, and added regressions for all three cases.
- Follow-up: after introducing an artifacts-only guardrail, also align the relative-path semantics with that guardrail; otherwise natural relative CLI values can become false-invalid.
- Follow-up: no-side-effect validation must cover auxiliary paths such as cache directories, not only the primary output root.
- Follow-up: when adding tests for filesystem guardrails, keep all temporary directories under the designated test artifact root and avoid deleting fixed shared artifact paths.
- Follow-up: when plan-review failures show many text-only slides despite an apparently sufficient raw image count, distinguish true image shortage from semantic weak-match coverage gaps and try targeted fallback imagery before downgrading those slides.
- Follow-up: long mechanism/data-structure prose in Module B should be compressed in the final polish pass, not left to prompt quality alone, because review/layout risk is sensitive to a few overlong fields.

## ERR-20260413-001
- Logged: 2026-04-13
- Priority: medium
- Status: resolved
- Area: zh localization + canvas fallback integrity
- Summary: zh cleanup and canvas fallback regressed from normal UTF-8 text into placeholder question marks and mojibake while tests still passed
- Error: `localize_terms_for_language(...)` replaced English technical terms with literal `????` placeholders, and `canvas_draw.py` reintroduced mojibake Chinese keywords/labels into zh fallback figure inference and rendered canvas text.
- Context: The earlier weak-match/text-polish patch fixed review behavior but the newly added zh wording layer was not validated for actual user-visible output quality. Existing tests only checked that certain English substrings disappeared, so they missed invalid replacement text and garbled canvas labels.
- Suggested Fix: Assert concrete UTF-8 zh replacements instead of only asserting English removal, keep canvas fallback labels/keywords in normal UTF-8 Chinese, and treat user-visible zh text quality as a regression surface in both code and tests.
- Metadata:
  - Reproducible: yes
  - Related Files: `agent1/ppt_pipeline.py`, `agent1/canvas_draw.py`, `agent1/test_agent_logic.py`, `.learnings/ERRORS.md`
  - See Also: `ERR-20260408-005`, `ERR-20260408-007`
- Resolution: Replaced placeholder `?` terminology with real zh wording, repaired `canvas_draw.py` UTF-8 Chinese keywords/labels, and added regressions that assert concrete zh output rather than just the absence of English terms.
