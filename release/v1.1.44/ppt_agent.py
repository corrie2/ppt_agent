from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Dict, List

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


def parse_rgb(code: str) -> RGBColor:
    c = code.lstrip("#")
    return RGBColor(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def style_text(paragraph, font: str, size: int, color: RGBColor, bold: bool = False) -> None:
    paragraph.font.name = font
    paragraph.font.size = Pt(size)
    paragraph.font.bold = bold
    paragraph.font.color.rgb = color


def truncate_text(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 1].rstrip() + "..."


def set_shape_text(shape, text: str, font: str, size: int, color: RGBColor, bold: bool = False, align=PP_ALIGN.LEFT) -> None:
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Pt(6)
    tf.margin_right = Pt(6)
    tf.margin_top = Pt(4)
    tf.margin_bottom = Pt(4)
    tf.text = text
    for i, p in enumerate(tf.paragraphs):
        p.alignment = align
        p.space_after = Pt(3)
        p.line_spacing = 1.08
        style_text(p, font, size, color, bold if i == 0 else False)


def bullet_lines(items: List[str], max_items: int = 4, max_chars_per_item: int = 92) -> str:
    selected = [truncate_text(str(x), max_chars_per_item) for x in items[:max_items]]
    return "\n".join([f"- {x}" for x in selected if str(x).strip()])


def parse_bool_flag(value, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        v = value.strip().lower()
        if v in {"true", "1", "yes", "y"}:
            return True
        if v in {"false", "0", "no", "n"}:
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return default


def is_zh_language(language: str) -> bool:
    return language.lower().startswith("zh")


def ui_labels(language: str) -> Dict[str, str]:
    if is_zh_language(language):
        return {
            "module_prefix": "模块",
            "innovation_detail": "创新细节",
            "new_data_structure": "新数据结构",
            "figure_caption": "图注",
            "figure_rationale": "图示依据",
            "figure_part_mapping": "图像局部映射",
            "experiment_conclusion": "实验结论",
            "fallback_deck_subtitle": "LLM 生成演示文稿",
            "footer_page": "第 {page_no} 页",
        }
    return {
        "module_prefix": "Module",
        "innovation_detail": "Innovation detail",
        "new_data_structure": "New data structure",
        "figure_caption": "Figure caption",
        "figure_rationale": "Figure rationale",
        "figure_part_mapping": "Figure-part mapping",
        "experiment_conclusion": "Experiment conclusion",
        "fallback_deck_subtitle": "LLM Generated Deck",
        "footer_page": "Page {page_no}",
    }

def localized_cover_title(cli_title: str, plan: dict, language: str, fallback_title: str) -> str:
    cli_title_text = str(cli_title or "").strip()
    deck_subtitle = str(plan.get("deck_subtitle", "")).strip()
    if is_zh_language(language):
        if any("\u4e00" <= ch <= "\u9fff" for ch in cli_title_text):
            return cli_title_text
        if deck_subtitle:
            return deck_subtitle
    return cli_title_text or deck_subtitle or fallback_title


def safe_stem(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "").strip())
    return s[:80].strip("_") or "image"


def add_footer(slide, font: str, color: RGBColor, text: str, page_no: int, language: str) -> None:
    labels = ui_labels(language)
    box = slide.shapes.add_textbox(Inches(0.5), Inches(7.15), Inches(12.2), Inches(0.2))
    tf = box.text_frame
    tf.text = f"{text} | {labels['footer_page'].format(page_no=page_no)}"
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    style_text(p, font, 10, color)


def add_soft_panel(slide, left, top, width, height, fill_hex: str, line_hex: str = "", radius_shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    panel = slide.shapes.add_shape(radius_shape, left, top, width, height)
    panel.fill.solid()
    panel.fill.fore_color.rgb = parse_rgb(fill_hex)
    panel.line.color.rgb = parse_rgb(line_hex or fill_hex)
    return panel


def add_label_chip(slide, text: str, left, top, width, height, font: str, fill_hex: str, text_hex: str, bold: bool = True) -> None:
    chip = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    chip.fill.solid()
    chip.fill.fore_color.rgb = parse_rgb(fill_hex)
    chip.line.color.rgb = parse_rgb(fill_hex)
    set_shape_text(chip, text, font, 9, parse_rgb(text_hex), bold, PP_ALIGN.CENTER)


def add_picture_contain(slide, image_path: str, left, top, max_width, max_height, image_cache_dir: Path) -> bool:
    def to_ppt_compatible_path(src: Path) -> Path:
        supported_formats = {"BMP", "GIF", "JPEG", "PNG", "TIFF", "WMF"}
        detected_format = ""
        try:
            with PILImage.open(str(src)) as probe:
                detected_format = str(probe.format or "").upper()
        except Exception:
            detected_format = ""
        ext = src.suffix.lower()
        if (ext in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff", ".wmf"}) and (
            not detected_format or detected_format in supported_formats
        ):
            return src
        cache_dir = Path(image_cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        key = hashlib.md5(str(src).encode("utf-8", errors="ignore")).hexdigest()[:12]
        dst = cache_dir / f"{safe_stem(src.stem)}_{key}.png"
        if not dst.exists():
            with PILImage.open(str(src)) as img:
                img.convert("RGB").save(str(dst), format="PNG")
        return dst

    p = Path(str(image_path))
    if not p.exists():
        return False
    p = to_ppt_compatible_path(p)
    try:
        with PILImage.open(str(p)) as img:
            img_w, img_h = img.size
    except Exception:
        slide.shapes.add_picture(str(p), left, top, width=max_width)
        return True

    if img_w <= 0 or img_h <= 0:
        slide.shapes.add_picture(str(p), left, top, width=max_width)
        return True

    box_w = int(max_width)
    box_h = int(max_height)
    image_ratio = img_w / img_h
    box_ratio = box_w / box_h if box_h > 0 else image_ratio
    if image_ratio >= box_ratio:
        render_w = box_w
        render_h = max(1, int(render_w / image_ratio))
    else:
        render_h = box_h
        render_w = max(1, int(render_h * image_ratio))
    render_left = int(left) + (box_w - render_w) // 2
    render_top = int(top) + (box_h - render_h) // 2
    slide.shapes.add_picture(str(p), render_left, render_top, width=render_w, height=render_h)
    return True


def add_text_explain_sketch(slide, bullets: List[str], font: str, text_color: RGBColor, variant: int = 0) -> None:
    x0, y0, w = Inches(8.85), Inches(1.65), Inches(4.0)
    labels = [truncate_text(str(b), 24) for b in bullets[:3]]
    if len(labels) < 3:
        labels += ["Key point", "Evidence", "Takeaway"][len(labels):3]

    mode = variant % 3
    fill_colors = [parse_rgb("EAF2FD"), parse_rgb("E6F6EF"), parse_rgb("FFF4E5")]
    if mode == 0:
        node_h = Inches(0.82)
        gap = Inches(0.32)
        for idx, text in enumerate(labels):
            y = y0 + idx * (node_h + gap)
            node = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x0, y, w, node_h)
            node.fill.solid()
            node.fill.fore_color.rgb = fill_colors[idx]
            node.line.color.rgb = parse_rgb("B7CCE8")
            set_shape_text(node, text, font, 10, text_color, True, PP_ALIGN.CENTER)
            if idx < len(labels) - 1:
                arrow = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, x0 + Inches(1.62), y + node_h, Inches(0.75), gap)
                arrow.fill.solid()
                arrow.fill.fore_color.rgb = parse_rgb("9AB6D6")
                arrow.line.color.rgb = parse_rgb("9AB6D6")
    elif mode == 1:
        for idx, text in enumerate(labels):
            card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x0 + Inches(0.05), y0 + idx * Inches(1.12), Inches(3.9), Inches(0.9))
            card.fill.solid()
            card.fill.fore_color.rgb = fill_colors[idx]
            card.line.color.rgb = parse_rgb("B7CCE8")
            set_shape_text(card, text, font, 10, text_color, True)
        bracket = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, x0 + Inches(3.18), y0 + Inches(1.02), Inches(0.68), Inches(1.1))
        bracket.fill.solid()
        bracket.fill.fore_color.rgb = parse_rgb("DDE8F7")
        bracket.line.color.rgb = parse_rgb("DDE8F7")
        summary = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x0 + Inches(0.55), y0 + Inches(3.45), Inches(3.05), Inches(0.72))
        summary.fill.solid()
        summary.fill.fore_color.rgb = parse_rgb("EDF3FB")
        summary.line.color.rgb = parse_rgb("B7CCE8")
        set_shape_text(summary, "Synthesis" if not any("\u4e00" <= ch <= "\u9fff" for ch in "".join(labels)) else "综合结论", font, 10, text_color, True, PP_ALIGN.CENTER)
    else:
        panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x0 + Inches(0.02), y0, Inches(3.95), Inches(4.25))
        panel.fill.solid()
        panel.fill.fore_color.rgb = parse_rgb("F5F8FC")
        panel.line.color.rgb = parse_rgb("B7CCE8")
        bars = [0.8, 1.35, 1.9]
        for idx, text in enumerate(labels):
            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x0 + Inches(0.38), y0 + Inches(0.8) + idx * Inches(1.0), Inches(bars[idx]), Inches(0.28))
            bar.fill.solid()
            bar.fill.fore_color.rgb = fill_colors[idx]
            bar.line.color.rgb = fill_colors[idx]
            label = slide.shapes.add_textbox(x0 + Inches(0.38), y0 + Inches(0.48) + idx * Inches(1.0), Inches(3.1), Inches(0.28))
            set_shape_text(label, text, font, 9, text_color, True)
        axis = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x0 + Inches(0.28), y0 + Inches(3.55), x0 + Inches(3.55), y0 + Inches(3.55))
        axis.line.color.rgb = parse_rgb("90A7C2")


def add_vector_figure_from_spec(slide, spec_path: str, left, top, max_width, max_height, font: str) -> bool:
    p = Path(str(spec_path))
    if not p.exists():
        return False
    try:
        spec = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return False
    if not isinstance(spec, dict):
        return False

    accent_hex = str(spec.get("accent_hex", "")).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent_hex):
        accent_hex = "#5A7AA1"
    accent = parse_rgb(accent_hex)
    title = truncate_text(str(spec.get("title", "")).strip() or "Auto vector figure", 60)
    subtitle = truncate_text(str(spec.get("subtitle", "")).strip(), 90)
    left_points = [truncate_text(str(x), 38) for x in spec.get("left_points", []) if str(x).strip()][:4]
    right_cards = [truncate_text(str(x), 24) for x in spec.get("right_cards", []) if str(x).strip()][:3]
    while len(right_cards) < 3:
        right_cards.append(f"Key block {len(right_cards) + 1}")
    trend_values = spec.get("trend_values", [])
    values: List[int] = []
    if isinstance(trend_values, list):
        for v in trend_values[:4]:
            try:
                values.append(int(v))
            except Exception:
                continue
    if len(values) < 4:
        values = [20, 35, 50, 66]

    panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, max_width, max_height)
    panel.fill.solid()
    panel.fill.fore_color.rgb = parse_rgb("F5F8FC")
    panel.line.color.rgb = accent
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left + Inches(0.12), top + Inches(0.08), max_width - Inches(0.24), Inches(0.58))
    header.fill.solid()
    header.fill.fore_color.rgb = parse_rgb("E4ECF8")
    header.line.color.rgb = accent
    set_shape_text(header, title, font, 11, parse_rgb("1A2A44"), True)
    if subtitle:
        sub = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.72), max_width - Inches(0.4), Inches(0.3))
        set_shape_text(sub, subtitle, font, 9, parse_rgb("32435E"))
    points_box = slide.shapes.add_textbox(left + Inches(0.22), top + Inches(1.0), max_width * 0.58, max_height - Inches(1.18))
    set_shape_text(points_box, bullet_lines(left_points, max_items=4, max_chars_per_item=38), font, 9, parse_rgb("2A3E5A"))

    card_x = int(left + int(max_width * 0.64))
    card_w = int(max_width * 0.32)
    card_h = Inches(0.52)
    card_gap = Inches(0.16)
    card_fills = ["E8F4EE", "FFF4E2", "ECF1FF"]
    for i, text in enumerate(right_cards[:3]):
        cy = top + Inches(1.0) + i * (card_h + card_gap)
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, card_x, cy, card_w, card_h)
        card.fill.solid()
        card.fill.fore_color.rgb = parse_rgb(card_fills[i])
        card.line.color.rgb = accent
        set_shape_text(card, text, font, 9, parse_rgb("2B4774"), True, PP_ALIGN.CENTER)

    chart_left = left + Inches(0.25)
    chart_top = top + max_height - Inches(1.25)
    chart_w = int(max_width * 0.56)
    chart_h = Inches(0.95)
    v_min, v_max = min(values), max(values)
    span = max(1, v_max - v_min)
    xs = [chart_left + int(i * chart_w / 3) for i in range(4)]
    ys = [chart_top + int(chart_h - (v - v_min) * chart_h / span) for v in values]
    for i in range(3):
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, xs[i], ys[i], xs[i + 1], ys[i + 1])
        line.line.color.rgb = accent
        line.line.width = Pt(2.2)
    for i in range(4):
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, xs[i] - Inches(0.05), ys[i] - Inches(0.05), Inches(0.1), Inches(0.1))
        dot.fill.solid()
        dot.fill.fore_color.rgb = parse_rgb("6A9CD9")
        dot.line.color.rgb = parse_rgb("2C5082")
    return True


def render_ppt(args: argparse.Namespace, plan: dict, output_path: Path) -> None:
    labels = ui_labels(args.language)
    font = args.font_cn if is_zh_language(args.language) else args.font_en
    title_color = parse_rgb("0B2E59")
    text_color = parse_rgb("202124")
    bg_color = parse_rgb("F6F8FB")
    footer_color = parse_rgb("6C757D")
    accent_color = parse_rgb("5E81AC")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = bg_color
    banner = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.42))
    banner.fill.solid()
    banner.fill.fore_color.rgb = accent_color
    banner.line.color.rgb = accent_color
    left_glow = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(-0.8), Inches(5.25), Inches(3.2), Inches(2.0))
    left_glow.fill.solid()
    left_glow.fill.fore_color.rgb = parse_rgb("E5EEF9")
    left_glow.line.color.rgb = parse_rgb("E5EEF9")
    right_glow = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.6), Inches(0.55), Inches(3.0), Inches(1.7))
    right_glow.fill.solid()
    right_glow.fill.fore_color.rgb = parse_rgb("EAF5EF")
    right_glow.line.color.rgb = parse_rgb("EAF5EF")
    cover_title = localized_cover_title(args.title, plan, args.language, labels["fallback_deck_subtitle"])
    t = slide.shapes.add_textbox(Inches(0.8), Inches(1.9), Inches(11.8), Inches(1.3))
    t.text_frame.text = cover_title
    style_text(t.text_frame.paragraphs[0], font, 40, title_color, True)
    st = slide.shapes.add_textbox(Inches(0.85), Inches(3.35), Inches(11.8), Inches(1.2))
    st.text_frame.text = plan.get("deck_subtitle", labels["fallback_deck_subtitle"])
    style_text(st.text_frame.paragraphs[0], font, 20, text_color)
    add_footer(slide, font, footer_color, args.footer_text, 1, args.language)

    page_no = 2
    for mod in plan.get("modules", []):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = bg_color
        add_soft_panel(slide, Inches(0.55), Inches(0.7), Inches(6.35), Inches(5.85), "F8FBFF", "D8E5F4")
        add_soft_panel(slide, Inches(7.1), Inches(0.7), Inches(5.65), Inches(5.85), "F8FBFF", "D8E5F4")
        add_label_chip(slide, f"{labels['module_prefix']} {mod.get('module_code','')}", Inches(0.82), Inches(1.08), Inches(1.55), Inches(0.4), font, "E5EEF9", "29466F")
        h = slide.shapes.add_textbox(Inches(0.72), Inches(1.55), Inches(5.6), Inches(1.5))
        h.text_frame.text = f"{labels['module_prefix']} {mod.get('module_code','')} | {mod.get('module_title','')}"
        style_text(h.text_frame.paragraphs[0], font, 40, title_color, True)
        divider_message = slide.shapes.add_textbox(Inches(0.78), Inches(3.02), Inches(5.5), Inches(1.25))
        set_shape_text(divider_message, truncate_text(str(mod.get("divider_message", "")), 140), font, 16, text_color)
        divider_img = str(mod.get("divider_image_path", "")).strip()
        if divider_img and Path(divider_img).exists():
            add_picture_contain(slide, divider_img, Inches(7.38), Inches(1.05), Inches(5.08), Inches(4.45), args.image_cache_dir)
            divider_cap = slide.shapes.add_textbox(Inches(7.45), Inches(5.7), Inches(4.95), Inches(0.55))
            set_shape_text(divider_cap, truncate_text(Path(divider_img).stem.replace("_", " "), 74), font, 11, parse_rgb("425A78"), True)
        else:
            sketch_points = [
                truncate_text(str(mod.get("divider_message", "")), 24),
                truncate_text(str(mod.get("module_title", "")), 24),
                "Key evidence" if not is_zh_language(args.language) else "关键证据",
            ]
            add_text_explain_sketch(slide, sketch_points, font, text_color, variant=1)
        add_footer(slide, font, footer_color, args.footer_text, page_no, args.language)
        page_no += 1

        for slide_idx, sp in enumerate(mod.get("slides", []), start=1):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = bg_color
            use_image = parse_bool_flag(sp.get("use_image", True), default=True) and bool(sp.get("image_path")) and Path(str(sp.get("image_path"))).exists()
            use_sketch = not use_image
            left_x = Inches(0.55)
            left_w = Inches(6.15) if use_image else (Inches(8.1) if use_sketch else Inches(12.2))
            right_x, right_w = Inches(7.05), Inches(5.75)
            add_soft_panel(slide, Inches(0.42), Inches(0.34), Inches(12.45), Inches(6.38), "FFFFFF", "DFE7F2")
            add_soft_panel(slide, left_x - Inches(0.08), Inches(0.95), left_w + Inches(0.14), Inches(5.35), "FCFDFE", "E4EBF5")
            if use_image or use_sketch:
                add_soft_panel(slide, right_x - Inches(0.08), Inches(0.95), right_w + Inches(0.14), Inches(5.35), "FCFDFE", "E4EBF5")
            title_box = slide.shapes.add_textbox(left_x, Inches(0.45), left_w, Inches(0.72))
            set_shape_text(title_box, truncate_text(str(sp.get("title", "Untitled")), 58), font, 26, title_color, True)
            msg = slide.shapes.add_textbox(left_x, Inches(1.38), left_w, Inches(0.62))
            set_shape_text(msg, truncate_text(str(sp.get("core_message", "")), 92), font, 13, text_color)
            module_code = str(mod.get("module_code", "")).upper()
            is_experiment_slide = module_code == "C"
            innovation_box = slide.shapes.add_textbox(left_x, Inches(1.98), left_w, Inches(0.56))
            set_shape_text(innovation_box, f"{labels['innovation_detail']}: {truncate_text(str(sp.get('innovation_detail','')), 190)}", font, 10, text_color, True)
            ds_box = slide.shapes.add_textbox(left_x, Inches(2.57), left_w, Inches(0.54))
            set_shape_text(ds_box, f"{labels['new_data_structure']}: {truncate_text(str(sp.get('data_structure_explanation','')), 180)}", font, 10, text_color)
            bullets_top = Inches(3.15)
            bullets_height = Inches(3.15)
            if is_experiment_slide:
                exp_box = slide.shapes.add_textbox(left_x, Inches(3.13), left_w, Inches(0.42))
                set_shape_text(exp_box, f"{labels['experiment_conclusion']}: {truncate_text(str(sp.get('experiment_conclusion','')), 160)}", font, 9, text_color, True)
                bullets_top = Inches(3.56)
                bullets_height = Inches(2.74)
            left = slide.shapes.add_textbox(left_x, bullets_top, left_w, bullets_height)
            set_shape_text(left, bullet_lines(sp.get("bullets", []), max_items=4, max_chars_per_item=92), font, 14, text_color)

            if use_image:
                vector_spec_path = str(sp.get("vector_spec_path", "")).strip()
                vector_drawn = bool(vector_spec_path) and add_vector_figure_from_spec(slide, vector_spec_path, right_x, Inches(1.15), right_w, Inches(4.15), font)
                if not vector_drawn:
                    add_picture_contain(slide, str(sp["image_path"]), right_x, Inches(1.15), right_w, Inches(4.15), args.image_cache_dir)
                retrieval_meta = sp.get("image_retrieval_meta", {}) if isinstance(sp.get("image_retrieval_meta", {}), dict) else {}
                meta_chunks = []
                if retrieval_meta.get("figure_type"):
                    meta_chunks.append(str(retrieval_meta.get("figure_type")))
                if retrieval_meta.get("figure_id"):
                    meta_chunks.append(str(retrieval_meta.get("figure_id")))
                if retrieval_meta.get("source_section"):
                    meta_chunks.append(truncate_text(str(retrieval_meta.get("source_section")), 28))
                if meta_chunks:
                    add_label_chip(slide, " | ".join(meta_chunks[:3]), right_x, Inches(0.96), Inches(4.95), Inches(0.34), font, "EEF5EE", "2F5A41", False)
                cap = slide.shapes.add_textbox(right_x, Inches(5.34), right_w, Inches(0.37))
                set_shape_text(cap, f"{labels['figure_caption']}: {truncate_text(str(sp.get('image_caption','')), 80)}", font, 10, text_color, True)
                rationale = slide.shapes.add_textbox(right_x, Inches(5.72), right_w, Inches(0.44))
                set_shape_text(rationale, f"{labels['figure_rationale']}: {truncate_text(str(sp.get('image_rationale','')), 120)}", font, 9, text_color)
                mapping_lines = [f"- {truncate_text(str(x), 78)}" for x in sp.get("image_part_mapping", [])[:3]]
                mapping = slide.shapes.add_textbox(right_x, Inches(6.18), right_w, Inches(0.74))
                set_shape_text(mapping, f"{labels['figure_part_mapping']}:\n" + ("\n".join(mapping_lines) if mapping_lines else "- N/A"), font, 9, text_color)
            elif use_sketch:
                add_text_explain_sketch(slide, sp.get("bullets", []), font, text_color, variant=slide_idx)

            notes_text = str(sp.get("speaker_notes", "")).strip()
            if notes_text:
                notes = slide.notes_slide.notes_text_frame
                notes.clear()
                notes.text = notes_text
            add_footer(slide, font, footer_color, args.footer_text, page_no, args.language)
            page_no += 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"PPT created: {output_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PPT renderer only")
    parser.add_argument("--plan-json", required=True, help="Normalized plan JSON path with assigned image fields.")
    parser.add_argument("--output", default="output.pptx")
    parser.add_argument("--title", default="")
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--footer-text", default="Internal Use Only")
    parser.add_argument("--font-cn", default="Microsoft YaHei")
    parser.add_argument("--font-en", default="Calibri")
    parser.add_argument("--image-cache-dir", default=str(Path(__file__).resolve().parent / "artifacts" / "render_cache"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    plan_path = Path(args.plan_json).resolve()
    if not plan_path.exists():
        raise FileNotFoundError(f"Plan JSON not found: {plan_path}")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not str(args.title).strip():
        args.title = str(plan.get("deck_title", "")).strip() or "Auto-generated Presentation"
    args.image_cache_dir = Path(args.image_cache_dir).resolve()
    render_ppt(args, plan, Path(args.output).resolve())


if __name__ == "__main__":
    main()
