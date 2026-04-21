from typing import Callable, Dict, List, Tuple


PLACEHOLDER_MAPPING_MARKERS = (
    "please refine",
    "corresponding figure region",
    "tbd",
    "todo",
)


def mapping_needs_rewrite(mapping: List[str]) -> bool:
    cleaned = [str(x).strip() for x in mapping if str(x).strip()]
    if not cleaned:
        return True
    lower_items = [x.lower() for x in cleaned]
    return any(any(marker in item for marker in PLACEHOLDER_MAPPING_MARKERS) for item in lower_items)


def build_specific_image_mapping(bullets: List[str], is_zh: bool, truncate_text_func: Callable[[str, int], str]) -> List[str]:
    cleaned = [str(x).strip() for x in bullets if str(x).strip()]
    if not cleaned:
        cleaned = ["Key evidence", "Main comparison", "Final takeaway"] if not is_zh else ["关键证据", "主要对比", "最终结论"]
    cleaned = cleaned[:3]
    while len(cleaned) < 3:
        cleaned.append(cleaned[-1])
    if is_zh:
        templates = [
            "图中左侧主要对比区域 -> {detail}",
            "图中中部关键曲线/柱状区域 -> {detail}",
            "图中右侧标注或结论区域 -> {detail}",
        ]
    else:
        templates = [
            "Left comparison region in the figure -> {detail}",
            "Central curve/bar region in the figure -> {detail}",
            "Right annotation/takeaway region in the figure -> {detail}",
        ]
    return [truncate_text_func(tpl.format(detail=truncate_text_func(item, 52)), 78) for tpl, item in zip(templates, cleaned)]


def _split_mapping_detail(mapping_item: str) -> str:
    text = str(mapping_item).strip()
    if "->" in text:
        return text.split("->", 1)[1].strip()
    return text


def bullet_mentions_visual_evidence(text: str) -> bool:
    lowered = str(text).lower()
    markers = (
        "figure",
        "fig.",
        "table",
        "chart",
        "plot",
        "curve",
        "bar",
        "axis",
        "legend",
        "shown",
        "visible",
        "图",
        "表",
        "曲线",
        "柱",
        "坐标",
        "图例",
        "可见",
        "显示",
    )
    return any(marker in lowered for marker in markers)


def strengthen_image_slide_text(
    bullets: List[str],
    image_caption: str,
    image_rationale: str,
    mapping: List[str],
    is_zh: bool,
    truncate_text_func: Callable[[str, int], str],
) -> Tuple[List[str], bool]:
    cleaned = [str(x).strip() for x in bullets if str(x).strip()]
    derived_candidates: List[str] = []

    if image_caption.strip():
        derived_candidates.append(
            f"图中展示的核心证据是：{image_caption.strip()}" if is_zh else f"The figure directly shows: {image_caption.strip()}"
        )
    if image_rationale.strip():
        derived_candidates.append(
            f"这张图支持本页结论，因为{image_rationale.strip()}" if is_zh else f"This slide is supported because {image_rationale.strip()}"
        )
    for item in mapping[:3]:
        detail = _split_mapping_detail(item)
        if not detail:
            continue
        derived_candidates.append(
            f"对应图中局部证据：{detail}" if is_zh else f"Mapped visual evidence: {detail}"
        )

    visual_count = sum(1 for item in cleaned if bullet_mentions_visual_evidence(item))
    changed = False
    for candidate in derived_candidates:
        if visual_count >= 2 and len(cleaned) >= 4:
            break
        candidate = truncate_text_func(candidate, 92)
        if not candidate or candidate in cleaned:
            continue
        cleaned.append(candidate)
        if bullet_mentions_visual_evidence(candidate):
            visual_count += 1
        changed = True

    deduped: List[str] = []
    seen = set()
    for item in cleaned:
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)

    if deduped:
        trimmed = deduped[:5]
        return trimmed, changed or trimmed != bullets
    return bullets, changed


def normalize_plan(
    raw: dict,
    total_slides: int,
    language: str,
    modules_spec: List[Tuple[str, str]],
    distribute_counts_func: Callable[[int], Dict[str, int]],
    ui_labels_func: Callable[[str], dict],
    is_zh_language_func: Callable[[str], bool],
    parse_bool_flag_func: Callable[[object, bool], bool],
    truncate_text_func: Callable[[str, int], str],
) -> dict:
    counts = distribute_counts_func(total_slides)
    labels = ui_labels_func(language)
    auto_title_prefix = "自动补齐页" if is_zh_language_func(language) else "Auto-fill slide"
    auto_core = (
        "该页用于结构补齐，请在后续迭代中替换为论文证据驱动的内容。"
        if is_zh_language_func(language)
        else "This slide is auto-filled for structure completeness; replace with evidence-driven content in later iterations."
    )
    auto_bullets = (
        [
            "补充该模块的关键技术点或实验发现。",
            "加入至少一个可量化指标或复杂度结论。",
            "说明与基线方法的核心差异。",
            "指出该点在整体叙事链中的作用。",
        ]
        if is_zh_language_func(language)
        else [
            "Add one key technical point or experiment finding for this module.",
            "Include at least one quantitative metric or complexity statement.",
            "Clarify the core difference versus baseline methods.",
            "State how this point supports the overall narrative chain.",
        ]
    )
    modules_raw = raw.get("modules", []) if isinstance(raw, dict) else []
    by_code: Dict[str, dict] = {}
    repair_report = {
        "native_generated_slides": [],
        "rule_repaired_slides": [],
        "truncated_fields": [],
        "high_risk_auto_repair_slides": [],
        "legal_repairs": [],
        "content_repairs": [],
    }

    def slide_ref(module_code: str, slide_idx: int) -> str:
        return f"{module_code}-{slide_idx}"

    def tracked_truncate(ref: str, field: str, value: str, max_chars: int) -> str:
        text = str(value or "").strip()
        if len(text) > max_chars:
            repair_report["truncated_fields"].append(
                {
                    "slide": ref,
                    "field": field,
                    "original_length": len(text),
                    "max_chars": max_chars,
                }
            )
        return truncate_text_func(text, max_chars)

    def finalize_slide(ref: str, payload: dict, legality_repairs: List[str], content_repairs: List[str], from_llm: bool) -> dict:
        high_risk = bool(
            not from_llm
            or "auto_generated_slide" in content_repairs
            or "missing_module_auto_created" in legality_repairs
            or len(content_repairs) >= 2
        )
        payload["auto_repaired"] = bool(content_repairs)
        payload["repair_origin"] = "llm_native" if from_llm and not legality_repairs and not content_repairs else "rule_repaired"
        payload["repair_summary"] = {
            "legality": legality_repairs,
            "content": content_repairs,
            "high_risk": high_risk,
        }
        if payload["repair_origin"] == "llm_native":
            repair_report["native_generated_slides"].append(ref)
        else:
            repair_report["rule_repaired_slides"].append(ref)
        if legality_repairs:
            repair_report["legal_repairs"].append({"slide": ref, "actions": legality_repairs})
        if content_repairs:
            repair_report["content_repairs"].append({"slide": ref, "actions": content_repairs})
        if high_risk:
            repair_report["high_risk_auto_repair_slides"].append(
                {
                    "slide": ref,
                    "reasons": sorted(set(legality_repairs + content_repairs)),
                }
            )
        return payload

    for mod in modules_raw if isinstance(modules_raw, list) else []:
        if not isinstance(mod, dict):
            continue
        code = str(mod.get("module_code", "")).upper().strip()
        if code in {"A", "B", "C", "D"}:
            by_code[code] = mod

    modules: List[dict] = []
    for code, default_title in modules_spec:
        mod = by_code.get(code)
        module_legality_repairs: List[str] = []
        if not mod:
            mod = {
                "module_code": code,
                "module_title": default_title,
                "divider_message": f"Module {code}: {default_title}",
                "slides": [],
            }
            module_legality_repairs.append("missing_module_auto_created")
        slides_raw = mod.get("slides", [])
        if not isinstance(slides_raw, list):
            module_legality_repairs.append("slides_not_list_replaced_with_empty_list")
            slides_raw = []

        slides: List[dict] = []
        for s in slides_raw:
            ref = slide_ref(code, len(slides) + 1)
            legality_repairs = list(module_legality_repairs)
            content_repairs: List[str] = []
            if not isinstance(s, dict):
                legality_repairs.append("non_object_slide_dropped")
                continue
            bullets_raw = s.get("bullets", [])
            bullets = bullets_raw if isinstance(bullets_raw, list) else []
            if not isinstance(bullets_raw, list):
                legality_repairs.append("bullets_not_list_replaced")
            bullets = [str(x).strip() for x in bullets if str(x).strip()]
            raw_core_message = str(s.get("core_message", "")).strip()
            if not raw_core_message and bullets:
                raw_core_message = bullets[0]
                content_repairs.append("missing_core_message_filled_from_bullets")
            core_message = tracked_truncate(ref, "core_message", raw_core_message, 92)
            if not bullets and core_message:
                bullets.append(core_message)
                content_repairs.append("missing_bullets_seeded_from_core_message")
            while len(bullets) < 4:
                bullets.append(auto_bullets[len(bullets) % len(auto_bullets)])
                if "bullets_auto_completed" not in content_repairs:
                    content_repairs.append("bullets_auto_completed")

            mapping = s.get("image_part_mapping", [])
            if not isinstance(mapping, list):
                legality_repairs.append("image_part_mapping_not_list_replaced")
                mapping = []
            mapping = [str(x).strip() for x in mapping if str(x).strip()]
            use_image = parse_bool_flag_func(s.get("use_image", True), default=True)
            if code == "C":
                if not use_image:
                    content_repairs.append("module_c_forced_use_image")
                use_image = True
            if use_image and mapping_needs_rewrite(mapping):
                mapping_missing_before_repair = not mapping
                mapping = build_specific_image_mapping(bullets, is_zh_language_func(language), truncate_text_func)
                content_repairs.append("image_part_mapping_auto_filled" if mapping_missing_before_repair else "image_part_mapping_rewritten")
            if not use_image:
                mapping = []

            title_raw = str(s.get("title", "")).strip() or f"{auto_title_prefix} {ref}"
            if not str(s.get("title", "")).strip():
                legality_repairs.append("missing_title_filled")
            experiment_conclusion_raw = str(s.get("experiment_conclusion", "")).strip()
            if code == "C" and not experiment_conclusion_raw:
                experiment_conclusion_raw = labels["fallback_experiment_conclusion"]
                content_repairs.append("missing_experiment_conclusion_filled")
            innovation_detail_raw = str(s.get("innovation_detail", "")).strip()
            if not innovation_detail_raw:
                innovation_detail_raw = labels["fallback_innovation"]
                content_repairs.append("missing_innovation_detail_filled")
            data_structure_raw = str(s.get("data_structure_explanation", "")).strip()
            if not data_structure_raw:
                data_structure_raw = labels["fallback_data_structure"]
                content_repairs.append("missing_data_structure_explanation_filled")
            image_query_raw = s.get("image_query", [])
            if not isinstance(image_query_raw, list):
                legality_repairs.append("image_query_not_list_replaced")
                image_query_raw = []
            image_caption_raw = str(s.get("image_caption", "")).strip()
            image_rationale_raw = str(s.get("image_rationale", "")).strip()
            if use_image and not image_caption_raw:
                image_caption_raw = labels["fallback_figure_caption"]
                content_repairs.append("missing_image_caption_filled")
            if use_image and not image_rationale_raw:
                image_rationale_raw = labels["fallback_figure_rationale"]
                content_repairs.append("missing_image_rationale_filled")
            if use_image:
                bullets, strengthened = strengthen_image_slide_text(
                    bullets,
                    image_caption_raw,
                    image_rationale_raw,
                    mapping,
                    is_zh_language_func(language),
                    truncate_text_func,
                )
                if strengthened:
                    content_repairs.append("image_grounded_bullets_strengthened")

            slides.append(
                finalize_slide(
                    ref=ref,
                    payload={
                        "use_image": use_image,
                        "title": tracked_truncate(ref, "title", title_raw, 58),
                        "core_message": core_message or tracked_truncate(ref, "core_message", auto_core, 92),
                        "experiment_conclusion": tracked_truncate(ref, "experiment_conclusion", experiment_conclusion_raw, 160),
                        "innovation_detail": tracked_truncate(ref, "innovation_detail", innovation_detail_raw, 190),
                        "data_structure_explanation": tracked_truncate(ref, "data_structure_explanation", data_structure_raw, 180),
                        "bullets": [tracked_truncate(ref, f"bullets[{i}]", b, 92) for i, b in enumerate(bullets[:5])],
                        "image_query": image_query_raw if use_image else [],
                        "image_caption": tracked_truncate(ref, "image_caption", image_caption_raw, 80) if use_image else "",
                        "image_rationale": tracked_truncate(ref, "image_rationale", image_rationale_raw, 120) if use_image else "",
                        "image_part_mapping": [tracked_truncate(ref, f"image_part_mapping[{i}]", x, 78) for i, x in enumerate(mapping[:3])],
                        "speaker_notes": str(s.get("speaker_notes", "")).strip(),
                    },
                    legality_repairs=sorted(set(legality_repairs)),
                    content_repairs=sorted(set(content_repairs)),
                    from_llm=True,
                )
            )

        expected = counts[code]
        if len(slides) < expected:
            for idx in range(len(slides) + 1, expected + 1):
                ref = slide_ref(code, idx)
                auto_use_image = code == "C"
                slides.append(
                    finalize_slide(
                        ref=ref,
                        payload={
                            "use_image": auto_use_image,
                            "title": tracked_truncate(ref, "title", f"{auto_title_prefix} {code}-{idx}", 58),
                            "core_message": tracked_truncate(ref, "core_message", auto_core, 92),
                            "experiment_conclusion": tracked_truncate(ref, "experiment_conclusion", labels["fallback_experiment_conclusion"] if code == "C" else "", 160),
                            "innovation_detail": tracked_truncate(ref, "innovation_detail", labels["fallback_innovation"], 190),
                            "data_structure_explanation": tracked_truncate(ref, "data_structure_explanation", labels["fallback_data_structure"], 180),
                            "bullets": [tracked_truncate(ref, f"bullets[{i}]", x, 92) for i, x in enumerate(auto_bullets[:4])],
                            "image_query": [tracked_truncate(ref, "image_query[0]", f"{default_title} evidence", 80)] if auto_use_image else [],
                            "image_caption": tracked_truncate(ref, "image_caption", labels["fallback_figure_caption"], 80) if auto_use_image else "",
                            "image_rationale": tracked_truncate(ref, "image_rationale", labels["fallback_figure_rationale"], 120) if auto_use_image else "",
                            "image_part_mapping": build_specific_image_mapping(auto_bullets[:3], is_zh_language_func(language), truncate_text_func) if auto_use_image else [],
                            "speaker_notes": "",
                        },
                        legality_repairs=sorted(set(module_legality_repairs)),
                        content_repairs=["auto_generated_slide", "missing_slide_auto_added"] + (["module_c_forced_use_image"] if auto_use_image else []),
                        from_llm=False,
                    )
                )
        elif len(slides) > expected:
            repair_report["legal_repairs"].append(
                {
                    "module": code,
                    "actions": [f"extra_slides_trimmed_from_{len(slides)}_to_{expected}"],
                }
            )
        modules.append(
            {
                "module_code": code,
                "module_title": str(mod.get("module_title", default_title)).strip() or default_title,
                "divider_message": str(mod.get("divider_message", f"Module {code}: {default_title}")).strip(),
                "slides": slides[:expected],
            }
        )

    return {
        "deck_subtitle": str(raw.get("deck_subtitle", labels["fallback_deck_subtitle"])).strip(),
        "modules": modules,
        "repair_report": repair_report,
    }


def merge_targeted_slide_repairs(
    plan: dict,
    repairs: List[dict],
    language: str,
    ui_labels_func: Callable[[str], dict],
    parse_bool_flag_func: Callable[[object, bool], bool],
    truncate_text_func: Callable[[str, int], str],
) -> dict:
    labels = ui_labels_func(language)
    repair_report = plan.setdefault("repair_report", {})
    repair_report.setdefault("native_generated_slides", [])
    repair_report.setdefault("rule_repaired_slides", [])
    repair_report.setdefault("targeted_repaired_slides", [])
    repair_report.setdefault("truncated_fields", [])
    repair_report.setdefault("high_risk_auto_repair_slides", [])
    repair_report.setdefault("legal_repairs", [])
    repair_report.setdefault("content_repairs", [])

    modules_by_code = {str(m.get("module_code", "")).upper(): m for m in plan.get("modules", []) if isinstance(m, dict)}

    def tracked_truncate(ref: str, field: str, value: str, max_chars: int) -> str:
        text = str(value or "").strip()
        if len(text) > max_chars:
            repair_report["truncated_fields"].append(
                {"slide": ref, "field": field, "original_length": len(text), "max_chars": max_chars}
            )
        return truncate_text_func(text, max_chars)

    def targeted_inherited_content_repairs(
        ref: str,
        current: dict,
        use_image: bool,
        image_caption_value: str,
        image_rationale_value: str,
        mapping: List[str],
    ) -> List[str]:
        inherited: List[str] = []
        for entry in repair_report.get("content_repairs", []):
            if isinstance(entry, dict) and entry.get("slide") == ref:
                inherited.extend([str(x).strip() for x in entry.get("actions", []) if str(x).strip()])
        inherited.extend([str(x).strip() for x in current.get("repair_summary", {}).get("content", []) if str(x).strip()])

        remaining: List[str] = []
        has_real_caption = use_image and bool(str(image_caption_value or "").strip())
        has_real_rationale = use_image and bool(str(image_rationale_value or "").strip())
        has_real_mapping = use_image and bool(mapping) and not mapping_needs_rewrite(mapping)
        for action in inherited:
            if not action or action == "targeted_llm_repair_applied":
                continue
            if action == "missing_image_caption_filled" and (not use_image or has_real_caption):
                continue
            if action == "missing_image_rationale_filled" and (not use_image or has_real_rationale):
                continue
            if action in {"image_part_mapping_auto_filled", "image_part_mapping_rewritten"} and (not use_image or has_real_mapping):
                continue
            remaining.append(action)
        return sorted(set(remaining))

    def merge_content_repair_actions(ref: str, inherited_actions: List[str], new_actions: List[str]) -> List[str]:
        merged_actions = sorted(set(inherited_actions + [str(x).strip() for x in new_actions if str(x).strip()] + ["targeted_llm_repair_applied"]))
        repair_report["content_repairs"] = [
            entry
            for entry in repair_report.get("content_repairs", [])
            if not (isinstance(entry, dict) and entry.get("slide") == ref)
        ]
        repair_report["content_repairs"].append({"slide": ref, "actions": merged_actions})
        return merged_actions

    def targeted_legality_repairs(current: dict, slide_raw: dict, use_image: bool) -> List[str]:
        current_summary = current.get("repair_summary", {}) if isinstance(current.get("repair_summary", {}), dict) else {}
        inherited = [str(x).strip() for x in current_summary.get("legality", []) if str(x).strip()]
        remaining: List[str] = []
        for reason in inherited:
            if reason == "missing_title_filled":
                if "title" in slide_raw and str(slide_raw.get("title", "")).strip():
                    continue
            if reason == "image_query_not_list_replaced":
                if not use_image:
                    continue
                if "image_query" in slide_raw and isinstance(slide_raw.get("image_query"), list):
                    continue
            if reason == "image_part_mapping_not_list_replaced":
                if not use_image:
                    continue
                if "image_part_mapping" in slide_raw and isinstance(slide_raw.get("image_part_mapping"), list):
                    continue
            remaining.append(reason)
        return sorted(set(remaining))

    def targeted_repair_is_high_risk(legality_repairs: List[str], current: dict, merged_content_repairs: List[str]) -> bool:
        content_repairs = [
            action
            for action in merged_content_repairs
            if action and action != "targeted_llm_repair_applied"
        ]
        return bool(
            legality_repairs
            or "auto_generated_slide" in content_repairs
            or "missing_module_auto_created" in legality_repairs
            or len(content_repairs) >= 2
        )

    def targeted_high_risk_reasons(legality_repairs: List[str], merged_content_repairs: List[str]) -> List[str]:
        return sorted(set(legality_repairs + [action for action in merged_content_repairs if action]))

    for item in repairs:
        if not isinstance(item, dict):
            continue
        module_code = str(item.get("module_code", "")).upper().strip()
        slide_index_raw = item.get("slide_index", 0)
        slide_raw = item.get("slide", {})
        if module_code not in modules_by_code or not isinstance(slide_raw, dict):
            continue
        if not isinstance(slide_index_raw, int) or slide_index_raw < 1:
            continue
        slides = modules_by_code[module_code].get("slides", [])
        if slide_index_raw > len(slides):
            continue
        ref = f"{module_code}-{slide_index_raw}"
        current = slides[slide_index_raw - 1]
        bullets_raw = slide_raw.get("bullets", current.get("bullets", []))
        bullets = bullets_raw if isinstance(bullets_raw, list) else current.get("bullets", [])
        bullets = [str(x).strip() for x in bullets if str(x).strip()]
        while len(bullets) < 4:
            bullets.append(current.get("bullets", [""])[len(bullets) % max(1, len(current.get("bullets", [""])))] or "")
        content_repairs: List[str] = []
        mapping_raw = slide_raw.get("image_part_mapping", current.get("image_part_mapping", []))
        mapping = mapping_raw if isinstance(mapping_raw, list) else current.get("image_part_mapping", [])
        mapping = [str(x).strip() for x in mapping if str(x).strip()]
        use_image = parse_bool_flag_func(slide_raw.get("use_image", current.get("use_image", True)), default=True)
        if module_code == "C":
            if not use_image:
                content_repairs.append("module_c_forced_use_image")
            use_image = True
        if use_image and mapping_needs_rewrite(mapping):
            mapping_missing_before_repair = not mapping
            current_mapping = current.get("image_part_mapping", [])
            if mapping_needs_rewrite(current_mapping):
                mapping = build_specific_image_mapping(bullets, "zh" in language.lower(), truncate_text_func)
            else:
                mapping = [str(x).strip() for x in current_mapping if str(x).strip()]
            content_repairs.append("image_part_mapping_auto_filled" if mapping_missing_before_repair else "image_part_mapping_rewritten")
        if not use_image:
            mapping = []
        image_caption_value = slide_raw.get("image_caption", current.get("image_caption", labels["fallback_figure_caption"]))
        image_rationale_value = slide_raw.get("image_rationale", current.get("image_rationale", labels["fallback_figure_rationale"]))
        if use_image and not str(image_caption_value or "").strip():
            image_caption_value = labels["fallback_figure_caption"]
            content_repairs.append("missing_image_caption_filled")
        if use_image and not str(image_rationale_value or "").strip():
            image_rationale_value = labels["fallback_figure_rationale"]
            content_repairs.append("missing_image_rationale_filled")
        if use_image:
            bullets, strengthened = strengthen_image_slide_text(
                bullets,
                str(image_caption_value),
                str(image_rationale_value),
                mapping,
                "zh" in language.lower(),
                truncate_text_func,
            )
            if strengthened:
                content_repairs.append("image_grounded_bullets_strengthened")

        inherited_content_repairs = targeted_inherited_content_repairs(
            ref,
            current,
            use_image,
            str(image_caption_value),
            str(image_rationale_value),
            mapping,
        )
        merged_content_repairs = merge_content_repair_actions(ref, inherited_content_repairs, content_repairs)
        legality_repairs = targeted_legality_repairs(current, slide_raw, use_image)
        high_risk = targeted_repair_is_high_risk(legality_repairs, current, merged_content_repairs)
        high_risk_reasons = targeted_high_risk_reasons(legality_repairs, merged_content_repairs)

        new_slide = {
            "use_image": use_image,
            "title": tracked_truncate(ref, "title", slide_raw.get("title", current.get("title", "")), 58),
            "core_message": tracked_truncate(ref, "core_message", slide_raw.get("core_message", current.get("core_message", "")), 92),
            "experiment_conclusion": tracked_truncate(ref, "experiment_conclusion", slide_raw.get("experiment_conclusion", current.get("experiment_conclusion", "")), 160),
            "innovation_detail": tracked_truncate(ref, "innovation_detail", slide_raw.get("innovation_detail", current.get("innovation_detail", labels["fallback_innovation"])), 190),
            "data_structure_explanation": tracked_truncate(ref, "data_structure_explanation", slide_raw.get("data_structure_explanation", current.get("data_structure_explanation", labels["fallback_data_structure"])), 180),
            "bullets": [tracked_truncate(ref, f"bullets[{i}]", b, 92) for i, b in enumerate(bullets[:5])],
            "image_query": slide_raw.get("image_query", current.get("image_query", [])) if use_image else [],
            "image_caption": tracked_truncate(ref, "image_caption", image_caption_value, 80) if use_image else "",
            "image_rationale": tracked_truncate(ref, "image_rationale", image_rationale_value, 120) if use_image else "",
            "image_part_mapping": [tracked_truncate(ref, f"image_part_mapping[{i}]", x, 78) for i, x in enumerate(mapping[:3])],
            "speaker_notes": str(slide_raw.get("speaker_notes", current.get("speaker_notes", ""))).strip(),
            "auto_repaired": True,
            "repair_origin": "targeted_llm_repair",
            "repair_summary": {
                "legality": legality_repairs,
                "content": merged_content_repairs,
                "high_risk": high_risk,
            },
        }
        for key in ("image_path", "vector_spec_path", "image_retrieval_meta"):
            if use_image and key in current:
                new_slide[key] = current[key]
        slides[slide_index_raw - 1] = new_slide
        if ref not in repair_report["targeted_repaired_slides"]:
            repair_report["targeted_repaired_slides"].append(ref)
        repair_report["high_risk_auto_repair_slides"] = [
            x for x in repair_report["high_risk_auto_repair_slides"] if x.get("slide") != ref
        ]
        if high_risk:
            repair_report["high_risk_auto_repair_slides"].append(
                {
                    "slide": ref,
                    "reasons": high_risk_reasons,
                }
            )

    return plan

