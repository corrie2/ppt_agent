from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Callable, List

from pptx import Presentation


PICTURE_SHAPE_TYPE = 13
EMU_PER_INCH = 914400
MIN_TEXT_FONT_PT = 9.0
TITLE_REPEAT_RATE_WARN = 0.2
OVERFLOW_MARGIN_RATIO = 1.08
SMALL_FONT_BLOCK_THRESHOLD = 3
TITLE_REPEAT_BLOCK_THRESHOLD = 3


def truncate_text(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 1].rstrip() + "..."


def summarize_plan_for_eval(
    plan: dict,
    estimate_layout_risk_func: Callable[[dict], List[str]],
    parse_bool_flag_func: Callable[[object, bool], bool],
) -> str:
    lines: List[str] = [f"deck_subtitle={plan.get('deck_subtitle', '')}"]
    image_policy = plan.get("image_policy_report", {}) if isinstance(plan.get("image_policy_report", {}), dict) else {}
    assigned_images: List[str] = []
    if image_policy:
        lines.append(
            "image_policy="
            f"real_images_available={image_policy.get('real_images_available', 0)}; "
            f"total_content_slides={image_policy.get('total_content_slides', 0)}; "
            f"required_image_slides_after_policy={image_policy.get('required_image_slides_after_policy', 0)}; "
            f"text_only_content_slides_after_policy={image_policy.get('text_only_content_slides_after_policy', 0)}; "
            f"real_image_budget_constrained={bool(image_policy.get('real_image_budget_constrained', False))}; "
            f"downgraded_for_shortage={image_policy.get('downgraded_for_shortage', [])}; "
            f"downgraded_for_weak_match={image_policy.get('downgraded_for_weak_match', [])}; "
            f"divider_content_duplicate_assets={image_policy.get('divider_content_duplicate_assets', [])}"
        )
        divider_assignments = image_policy.get("divider_image_assignments", [])
        if isinstance(divider_assignments, list) and divider_assignments:
            compact_assignments = []
            for item in divider_assignments:
                if not isinstance(item, dict):
                    continue
                compact_assignments.append(
                    {
                        "module_code": str(item.get("module_code", "")),
                        "divider_image_asset": str(item.get("divider_image_asset", "")),
                        "has_divider_image": bool(item.get("has_divider_image", False)),
                        "reused_from_content": bool(item.get("reused_from_content", False)),
                        "reuse_reason": str(item.get("reuse_reason", "")),
                        "quality_compromised_to_avoid_reuse": bool(item.get("quality_compromised_to_avoid_reuse", False)),
                        "selected_score": float(item.get("selected_score", 0.0) or 0.0),
                        "best_unused_score": float(item.get("best_unused_score", 0.0) or 0.0),
                        "best_overall_score": float(item.get("best_overall_score", 0.0) or 0.0),
                    }
                )
            lines.append(f"divider_image_assignments={compact_assignments}")
    for mod in plan.get("modules", []):
        lines.append(f"[Module {mod.get('module_code', '')}] {mod.get('module_title', '')}")
        for idx, slide in enumerate(mod.get("slides", []), start=1):
            use_image = parse_bool_flag_func(slide.get("use_image", True), default=True)
            bullets = slide.get("bullets", [])[: (4 if use_image else 3)]
            mapping = slide.get("image_part_mapping", [])[:3]
            layout_risk = estimate_layout_risk_func(slide)
            image_policy_reason = str(slide.get("image_policy_reason", "")).strip()
            image_asset = (
                Path(str(slide.get("image_path", ""))).name
                if use_image and str(slide.get("image_path", "")).strip()
                else ""
            )
            if image_asset:
                assigned_images.append(image_asset)
            lines.append(
                f"- Slide{idx}: title={slide.get('title', '')}; core={slide.get('core_message', '')}; "
                f"use_image={use_image}; "
                f"image_policy_reason={image_policy_reason}; "
                f"image_asset={image_asset}; "
                f"experiment_conclusion={slide.get('experiment_conclusion', '')}; "
                f"innovation={slide.get('innovation_detail', '')}; data_struct={slide.get('data_structure_explanation', '')}; "
                f"caption={slide.get('image_caption', '')}; rationale={slide.get('image_rationale', '')}; "
                f"bullets={bullets}; mapping={mapping}; layout_risk={layout_risk if layout_risk else ['none']}"
            )
    if assigned_images:
        counts = Counter(assigned_images)
        duplicates = sorted([name for name, count in counts.items() if count > 1])
        lines.append(f"assigned_image_assets={sorted(assigned_images)}")
        lines.append(f"duplicate_assigned_images={duplicates}")
    return "\n".join(lines)


def _shape_text(sp) -> str:
    if not bool(getattr(sp, "has_text_frame", False)):
        return ""
    text_frame = getattr(sp, "text_frame", None)
    if not text_frame:
        return ""
    return str(text_frame.text or "").strip()


def _font_sizes_pt(sp) -> List[float]:
    if not bool(getattr(sp, "has_text_frame", False)):
        return []
    text_frame = getattr(sp, "text_frame", None)
    if not text_frame:
        return []
    sizes: List[float] = []
    for paragraph in text_frame.paragraphs:
        para_size = getattr(getattr(paragraph, "font", None), "size", None)
        if para_size is not None:
            try:
                sizes.append(float(para_size.pt))
            except Exception:
                pass
        for run in paragraph.runs:
            run_size = getattr(getattr(run, "font", None), "size", None)
            if run_size is not None:
                try:
                    sizes.append(float(run_size.pt))
                except Exception:
                    pass
    return [x for x in sizes if x > 0]


def _normalized_title(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def _extract_ids(text: str) -> List[str]:
    matches = re.findall(r"\b(fig(?:ure)?|table|tab)[\s._-]*([0-9]{1,3}[a-z]?)\b", str(text or ""), flags=re.IGNORECASE)
    normalized: List[str] = []
    for prefix, idx in matches:
        prefix_l = prefix.lower()
        if prefix_l.startswith("fig"):
            prefix_l = "figure"
        elif prefix_l.startswith("tab"):
            prefix_l = "table"
        normalized.append(f"{prefix_l} {idx.lower()}")
    return normalized


def _rect_intersection(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> int:
    left = max(a[0], b[0])
    top = max(a[1], b[1])
    right = min(a[2], b[2])
    bottom = min(a[3], b[3])
    if right <= left or bottom <= top:
        return 0
    return (right - left) * (bottom - top)


def _estimate_text_overflow(sp) -> bool:
    text = _shape_text(sp)
    if not text:
        return False
    sizes = _font_sizes_pt(sp)
    font_pt = min(sizes) if sizes else 12.0
    width_in = max(float(getattr(sp, "width", 0)) / EMU_PER_INCH, 0.1)
    height_in = max(float(getattr(sp, "height", 0)) / EMU_PER_INCH, 0.1)
    chars_per_line = max(8, int(width_in * 72 / max(font_pt * 0.58, 1.0)))
    raw_lines = [line for line in text.splitlines() if line.strip()] or [text]
    estimated_lines = 0
    for line in raw_lines:
        estimated_lines += max(1, math.ceil(len(line.strip()) / chars_per_line))
    estimated_height_pt = estimated_lines * font_pt * 1.2
    actual_height_pt = height_in * 72
    return estimated_height_pt > actual_height_pt * OVERFLOW_MARGIN_RATIO


def _primary_title_text(slide) -> str:
    candidates = []
    for sp in slide.shapes:
        text = _shape_text(sp)
        if not text:
            continue
        if getattr(sp, "top", 0) > int(1.4 * EMU_PER_INCH):
            continue
        sizes = _font_sizes_pt(sp)
        max_font = max(sizes) if sizes else 0
        if max_font < 18:
            continue
        candidates.append((getattr(sp, "top", 0), -max_font, text))
    if not candidates:
        return ""
    candidates.sort()
    return str(candidates[0][2]).strip()


def _content_slide_pairs(prs: Presentation, plan: dict) -> List[tuple[int, object, dict, dict]]:
    pairs: List[tuple[int, object, dict, dict]] = []
    slide_cursor = 1
    slides = list(prs.slides)
    for mod in plan.get("modules", []):
        if slide_cursor >= len(slides):
            break
        slide_cursor += 1
        for slide_plan in mod.get("slides", []):
            if slide_cursor >= len(slides):
                break
            pairs.append((slide_cursor + 1, slides[slide_cursor], mod, slide_plan))
            slide_cursor += 1
    return pairs


def _placeholder_title_detected(title: str) -> bool:
    title_text = str(title or "")
    title_lower = title_text.strip().lower()
    return (
        ("自动补齐页" in title_text)
        or ("auto-filled" in title_lower)
        or ("auto fill" in title_lower)
        or ("placeholder" in title_lower)
    )


def _placeholder_text_detected(text: str) -> bool:
    return _placeholder_title_detected(text)


def _is_hard_rule_blocking(checks: dict) -> bool:
    return bool(
        not checks.get("slide_count_matches_plan", True)
        or checks.get("overflow_issues", 0) > 0
        or checks.get("overlap_issues", 0) > 0
        or checks.get("figure_id_mismatch_issues", 0) > 0
        or checks.get("experiment_reference_issues", 0) > 0
        or checks.get("placeholder_slide_issues", 0) > 0
        or checks.get("small_font_issues", 0) >= SMALL_FONT_BLOCK_THRESHOLD
        or checks.get("title_repeat_issues", 0) >= TITLE_REPEAT_BLOCK_THRESHOLD
    )


def summarize_rendered_ppt_for_review(ppt_path: Path) -> str:
    try:
        prs = Presentation(str(ppt_path))
    except Exception as e:
        return f"render_open_error={e}"

    lines: List[str] = [f"ppt_file={ppt_path}", f"slide_count={len(prs.slides)}"]
    total_shapes = 0
    total_pictures = 0
    total_text_shapes = 0
    long_text_warnings = 0

    for idx, slide in enumerate(prs.slides, start=1):
        slide_shapes = list(slide.shapes)
        total_shapes += len(slide_shapes)
        pic_count = 0
        text_samples: List[str] = []

        for sp in slide_shapes:
            if getattr(sp, "shape_type", None) == PICTURE_SHAPE_TYPE:
                pic_count += 1
            txt = _shape_text(sp)
            if txt:
                total_text_shapes += 1
                if len(txt) > 280:
                    long_text_warnings += 1
                if len(text_samples) < 2:
                    text_samples.append(truncate_text(txt.replace("\n", " "), 80))

        total_pictures += pic_count
        lines.append(
            f"- Slide{idx}: shapes={len(slide_shapes)}; pictures={pic_count}; "
            f"text_samples={text_samples if text_samples else ['N/A']}"
        )

    lines.append(f"total_shapes={total_shapes}")
    lines.append(f"total_pictures={total_pictures}")
    lines.append(f"total_text_shapes={total_text_shapes}")
    lines.append(f"long_text_warnings={long_text_warnings}")
    return "\n".join(lines)


def normalize_review_result(result: dict) -> dict:
    passed = bool(result.get("passed", False))
    score_raw = str(result.get("score", "0"))
    score = int(score_raw) if score_raw.isdigit() else 0
    issues = result.get("issues", []) if isinstance(result.get("issues", []), list) else []
    suggestions = result.get("suggestions", []) if isinstance(result.get("suggestions", []), list) else []
    summary = str(result.get("summary", "")).strip()
    normalized = {"passed": passed, "score": score, "issues": issues, "suggestions": suggestions, "summary": summary}
    if "checks" in result:
        normalized["checks"] = result.get("checks", {})
    return normalized


def evaluate_plan_review(
    api_key: str,
    base_url: str,
    model: str,
    summary_text: str,
    attempt: int,
    max_attempts: int,
    language: str,
    llm_max_retries: int,
    llm_timeout_sec: int,
    thinking_enabled: bool,
    llm_summary_budget: int,
    target_language_name_func: Callable[[str], str],
    compact_text_for_llm_func: Callable[[str, int], str],
    call_llm_json_func: Callable[..., dict],
) -> dict:
    lang_name = target_language_name_func(language)
    summary_text = compact_text_for_llm_func(summary_text, llm_summary_budget)
    system_prompt = (
        "You are a strict plan-reviewer for graduate research presentations. "
        "Return strict JSON only."
    )
    user_prompt = f"""
Attempt: {attempt}/{max_attempts}
Review this PPT plan summary as PLAN-REVIEW only.
Target language: {lang_name}

Evaluation criteria:
1) Structure and logic completeness.
2) Technical depth and evidence quality.
3) Innovation explanation depth (novelty mechanism and benefit).
4) New data-structure explanation quality (design, operations, complexity/benefit; explicit N/A only when justified).
5) Image-text alignment.
   - If use_image=true, text must directly explain the shown figure and mapped regions.
   - If use_image=false, content should remain self-consistent without figure-dependent claims.
6) image_part_mapping specificity (must map points to specific figure parts).
7) Clarity and non-generic language.
8) Language consistency: all human-facing text should stay in {lang_name}.
9) Deck-level logic:
   - progression across slides must be coherent and follow the chain end-to-end.
10) Deck-level presentation flow fitness:
   - module-level and deck-level transitions should be natural without relying on explicit stage labels.
11) Experiment module quality (Module C):
   - each slide must be an experiment from paper evidence;
   - each slide should include image evidence and clear figure explanation when real evidence images are available;
   - if `image_policy_reason=image_shortage`, a text-only experiment slide is acceptable only when it remains self-consistent and still states an explicit experiment conclusion.
12) Image coverage policy:
   - excluding divider/title pages, slides without images should normally be <= 3;
   - if the summary explicitly reports limited real-image budget via `real_image_budget_constrained=true`, treat the fixed <=3 cap as a soft target rather than a hard failure.
   - `downgraded_for_shortage` is one sufficient signal for shortage mode, but not the only one; constrained real-image budget can also be shown by `real_image_budget_constrained=true` with `real_images_available << total_content_slides`.
   - if the summary explicitly reports `downgraded_for_weak_match`, do not fail solely because those slides are text-only; prefer conservative no-image fallback over figure-text mismatch.
   - in shortage mode, prefer keeping the strongest real-evidence matches over forcing placeholder images.
   - prefer provided image-folder assets and paper figure/table references.
13) Image uniqueness policy:
   - avoid reusing the same image across multiple content slides.
   - if the summary explicitly reports `duplicate_assigned_images=[]`, do not infer duplicates from textual similarity alone.
   - divider/content reuse should be judged from `divider_content_duplicate_assets` and `reuse_reason`; do not infer it indirectly.

PLAN summary:
{summary_text}

Return JSON:
{{
  "passed": true/false,
  "score": 0-100,
  "summary": "string",
  "issues": ["string", "..."],
  "suggestions": ["string", "..."]
}}

Pass rule:
- passed=true only when score>=85 and there is no critical issue in logic chain, module order, language consistency, innovation detail, data-structure explanation, or image mapping.
- Exceeding the normal no-image cap alone is not a critical issue when the summary explicitly shows a constrained real-image budget, including `real_image_budget_constrained=true`, even if `downgraded_for_shortage=[]`.
- Weak-match downgrades alone are not a critical issue when the summary explicitly shows the deck is avoiding figure-text mismatch.
- In shortage mode, do not fail solely because the number of text-only slides is high or because image duplication is merely suspected; duplication is critical only when the summary explicitly reports duplicated assigned image assets.
- Divider/content reuse is only a critical issue when the summary explicitly reports `divider_content_duplicate_assets` and the reuse appears avoidable; reuse with `reuse_reason=quality_gap` is an allowed fallback.
""".strip()
    result = call_llm_json_func(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_retries=llm_max_retries,
        timeout_sec=llm_timeout_sec,
        thinking_enabled=thinking_enabled,
    )
    return normalize_review_result(result)


def evaluate_render_review(
    api_key: str,
    base_url: str,
    model: str,
    render_summary_text: str,
    attempt: int,
    max_attempts: int,
    language: str,
    llm_max_retries: int,
    llm_timeout_sec: int,
    thinking_enabled: bool,
    llm_summary_budget: int,
    target_language_name_func: Callable[[str], str],
    compact_text_for_llm_func: Callable[[str, int], str],
    call_llm_json_func: Callable[..., dict],
) -> dict:
    lang_name = target_language_name_func(language)
    render_summary_text = compact_text_for_llm_func(render_summary_text, llm_summary_budget)
    system_prompt = (
        "You are a strict render-reviewer for generated research PPT files. "
        "Focus on rendering results and visual quality. Return strict JSON only."
    )
    user_prompt = f"""
Attempt: {attempt}/{max_attempts}
Review this rendered PPT summary as RENDER-REVIEW only.
Target language: {lang_name}

Evaluation criteria:
1) Rendering integrity:
   - slide count consistency; no obvious empty/broken slide.
2) Visual layout quality:
   - no overlap/clutter risk from rendered text blocks;
   - balanced hierarchy and spacing.
3) Readability:
   - text density should be reasonable;
   - long text overflow risk should be low.
4) Figure quality:
   - picture usage should be coherent with slide density;
   - no obvious image-missing symptom.
5) Language consistency on rendered text:
   - rendered human-facing text should stay in {lang_name}.

Rendered PPT summary:
{render_summary_text}

Return JSON:
{{
  "passed": true/false,
  "score": 0-100,
  "summary": "string",
  "issues": ["string", "..."],
  "suggestions": ["string", "..."]
}}

Pass rule:
- passed=true only when score>=85 and there is no critical issue in render integrity, overlap/clutter, readability, or language consistency.
""".strip()
    result = call_llm_json_func(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_retries=llm_max_retries,
        timeout_sec=llm_timeout_sec,
        thinking_enabled=thinking_enabled,
    )
    return normalize_review_result(result)


def evaluate_hard_rule_review(ppt_path: Path, plan: dict, language: str) -> dict:
    try:
        prs = Presentation(str(ppt_path))
    except Exception as exc:
        return {
            "passed": False,
            "score": 0,
            "summary": f"hard-rule open error: {exc}",
            "issues": [f"Unable to open rendered PPT for hard-rule review: {exc}"],
            "suggestions": ["Ensure the PPT artifact is fully written before hard-rule review starts."],
            "checks": {"open_error": True},
        }

    issues: List[str] = []
    suggestions: List[str] = []
    checks = {
        "slide_count_matches_plan": True,
        "overflow_issues": 0,
        "small_font_issues": 0,
        "title_repeat_issues": 0,
        "overlap_issues": 0,
        "figure_id_mismatch_issues": 0,
        "experiment_reference_issues": 0,
        "placeholder_slide_issues": 0,
    }
    total_penalty = 0
    slide_width = int(prs.slide_width)
    slide_height = int(prs.slide_height)
    pairs = _content_slide_pairs(prs, plan)
    expected_content_slides = sum(len(mod.get("slides", [])) for mod in plan.get("modules", []))
    if len(pairs) != expected_content_slides:
        checks["slide_count_matches_plan"] = False
        total_penalty += 20
        issues.append(
            f"Rendered content slide count does not match plan: expected {expected_content_slides}, got {len(pairs)}."
        )
        suggestions.append("Keep title/module-divider/content slide expansion consistent with the normalized plan.")

    title_texts: List[str] = []
    title_refs: List[tuple[int, str]] = []

    # Baseline artifact checks should cover the whole deck, not only content slides.
    for slide_no, slide in enumerate(prs.slides, start=1):
        placeholder_detected = False
        title = _primary_title_text(slide)
        if title and _placeholder_title_detected(title):
            placeholder_detected = True

        for sp in slide.shapes:
            text = _shape_text(sp)
            if text and _placeholder_text_detected(text):
                placeholder_detected = True
            if text and _estimate_text_overflow(sp):
                checks["overflow_issues"] += 1
                total_penalty += 8
                issues.append(f"Slide{slide_no} has a text box whose content likely overflows its rendered bounds.")
                suggestions.append("Reduce text density or increase the box height for the overflowing slide.")
            if text:
                small_fonts = [pt for pt in _font_sizes_pt(sp) if pt < MIN_TEXT_FONT_PT]
                if small_fonts:
                    checks["small_font_issues"] += 1
                    total_penalty += 6
                    issues.append(
                        f"Slide{slide_no} contains rendered text below {MIN_TEXT_FONT_PT:.0f}pt (min={min(small_fonts):.1f}pt)."
                    )
                    suggestions.append("Raise the minimum rendered font size or reduce content on dense slides.")

            left = int(getattr(sp, "left", 0))
            top = int(getattr(sp, "top", 0))
            width = int(getattr(sp, "width", 0))
            height = int(getattr(sp, "height", 0))
            if left < 0 or top < 0 or left + width > slide_width or top + height > slide_height:
                checks["overflow_issues"] += 1
                total_penalty += 10
                issues.append(f"Slide{slide_no} contains a rendered block outside the slide canvas bounds.")
                suggestions.append("Clamp rendered block positions to slide bounds before writing the PPT.")
        if placeholder_detected:
            checks["placeholder_slide_issues"] += 1
            total_penalty += 18
            issues.append(f"Slide{slide_no} still renders as a placeholder/auto-filled slide instead of paper-grounded content.")
            suggestions.append("Replace auto-generated placeholder slides with evidence-backed slide content before final export.")

    for slide_no, slide, mod, slide_plan in pairs:
        title = _primary_title_text(slide)
        if title:
            title_texts.append(_normalized_title(title))
            title_refs.append((slide_no, title))

        relevant_boxes = []
        slide_texts: List[str] = []

        for sp in slide.shapes:
            text = _shape_text(sp)
            is_picture = getattr(sp, "shape_type", None) == PICTURE_SHAPE_TYPE
            if text:
                slide_texts.append(text)
                relevant_boxes.append((sp, text, False))
            elif is_picture:
                relevant_boxes.append((sp, "", True))

        overlap_detected = False
        for idx in range(len(relevant_boxes)):
            sp1, _, is_picture1 = relevant_boxes[idx]
            rect1 = (
                int(getattr(sp1, "left", 0)),
                int(getattr(sp1, "top", 0)),
                int(getattr(sp1, "left", 0) + getattr(sp1, "width", 0)),
                int(getattr(sp1, "top", 0) + getattr(sp1, "height", 0)),
            )
            area1 = max(1, (rect1[2] - rect1[0]) * (rect1[3] - rect1[1]))
            for jdx in range(idx + 1, len(relevant_boxes)):
                sp2, _, is_picture2 = relevant_boxes[jdx]
                if is_picture1 == is_picture2:
                    continue
                rect2 = (
                    int(getattr(sp2, "left", 0)),
                    int(getattr(sp2, "top", 0)),
                    int(getattr(sp2, "left", 0) + getattr(sp2, "width", 0)),
                    int(getattr(sp2, "top", 0) + getattr(sp2, "height", 0)),
                )
                area2 = max(1, (rect2[2] - rect2[0]) * (rect2[3] - rect2[1]))
                inter = _rect_intersection(rect1, rect2)
                if inter <= 0:
                    continue
                overlap_ratio = inter / float(min(area1, area2))
                if overlap_ratio >= 0.15:
                    checks["overlap_issues"] += 1
                    total_penalty += 8
                    issues.append(f"Slide{slide_no} contains overlapping text/image blocks in the rendered artifact.")
                    suggestions.append("Separate overlapping blocks or reduce box sizes on the affected slide.")
                    overlap_detected = True
                    break
            if overlap_detected:
                break

        combined_text = "\n".join(slide_texts)
        combined_ids = set(_extract_ids(combined_text))
        retrieval_meta = slide_plan.get("image_retrieval_meta", {}) if isinstance(slide_plan.get("image_retrieval_meta", {}), dict) else {}
        figure_id = str(retrieval_meta.get("figure_id", "")).strip().lower()
        figure_id = figure_id.replace("fig ", "figure ").replace("tab ", "table ")
        caption_ids = set(_extract_ids(str(slide_plan.get("image_caption", ""))))
        if figure_id and caption_ids and figure_id not in caption_ids:
            checks["figure_id_mismatch_issues"] += 1
            total_penalty += 10
            issues.append(
                f"Slide{slide_no} caption references {sorted(caption_ids)} but retrieval metadata points to {figure_id}."
            )
            suggestions.append("Keep image caption figure/table numbering aligned with the actual retrieved artifact.")
        if str(mod.get("module_code", "")).upper() == "C" and bool(slide_plan.get("use_image", False)):
            if figure_id and figure_id not in combined_ids:
                checks["experiment_reference_issues"] += 1
                total_penalty += 10
                issues.append(
                    f"Slide{slide_no} is an experiment slide but the rendered slide text does not cite its resolved {figure_id}."
                )
                suggestions.append("Expose the retrieved figure/table id in rendered experiment slides so the evidence is explicitly cited.")

    if title_texts:
        title_counts = Counter([t for t in title_texts if t])
        repeated = {title: count for title, count in title_counts.items() if count > 1}
        repeated_ratio = (sum(count - 1 for count in repeated.values()) / max(1, len(title_texts)))
        if repeated_ratio > TITLE_REPEAT_RATE_WARN:
            checks["title_repeat_issues"] += len(repeated)
            total_penalty += min(15, len(repeated) * 4)
            issues.append(
                f"Rendered content-slide title repetition is too high ({repeated_ratio:.0%}); repeated titles: {sorted(repeated.keys())[:4]}."
            )
            suggestions.append("Rewrite repeated slide titles so each content slide has a distinct takeaway-oriented title.")
        for idx in range(1, len(title_refs)):
            prev_title = _normalized_title(title_refs[idx - 1][1])
            curr_title = _normalized_title(title_refs[idx][1])
            if prev_title and prev_title == curr_title:
                checks["title_repeat_issues"] += 1
                total_penalty += 5
                issues.append(
                    f"Adjacent content slides {title_refs[idx - 1][0]} and {title_refs[idx][0]} render with the same title."
                )
                suggestions.append("Avoid adjacent slides sharing the same rendered title.")

    dedup_issues = list(dict.fromkeys(issues))
    dedup_suggestions = list(dict.fromkeys(suggestions))
    score = max(0, 100 - total_penalty)
    passed = (not _is_hard_rule_blocking(checks)) and score >= 85
    summary = (
        f"hard-rule review: score={score}; "
        f"overflow={checks['overflow_issues']}; "
        f"small_font={checks['small_font_issues']}; "
        f"overlap={checks['overlap_issues']}; "
        f"title_repeat={checks['title_repeat_issues']}; "
        f"figure_id_mismatch={checks['figure_id_mismatch_issues']}; "
        f"experiment_reference={checks['experiment_reference_issues']}; "
        f"placeholder_slide={checks['placeholder_slide_issues']}"
    )
    return {
        "passed": passed,
        "score": score,
        "summary": summary,
        "issues": dedup_issues,
        "suggestions": dedup_suggestions,
        "checks": checks,
    }

