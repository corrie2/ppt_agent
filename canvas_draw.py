from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Dict, List

from PIL import Image as PILImage
from PIL import ImageDraw


def safe_stem(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "").strip())
    return s[:80].strip("_") or "canvas"


def truncate_text(text: str, max_chars: int) -> str:
    value = str(text or "").strip()
    if len(value) <= max_chars:
        return value
    return value[: max_chars - 1].rstrip() + "..."


def tokenize_text(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9\u4e00-\u9fff]+", str(text or "").lower())


def is_zh_language(language: str) -> bool:
    return str(language or "").lower().startswith("zh")


def infer_canvas_figure_type(slide_ctx: Dict) -> str:
    text = " ".join(
        [
            str(slide_ctx.get("title", "")),
            str(slide_ctx.get("core_message", "")),
            " ".join(slide_ctx.get("bullets", [])),
            " ".join(slide_ctx.get("image_query", [])),
        ]
    ).lower()
    if slide_ctx.get("module_code") == "C":
        return "experiment_figure"
    if any(k in text for k in ("architecture", "framework", "pipeline", "workflow", "overview", "架构", "流程")):
        return "system_architecture"
    if any(k in text for k in ("table", "ablation", "benchmark", "accuracy", "latency", "throughput", "experiment", "result", "实验", "结果", "性能")):
        return "experiment_figure"
    return "method_diagram"


def pick_canvas_layout(slide_ctx: Dict) -> str:
    figure_type = infer_canvas_figure_type(slide_ctx)
    if figure_type == "system_architecture":
        return "system_flow"
    if figure_type == "experiment_figure":
        return "trend_panel"
    if any(k in " ".join(slide_ctx.get("bullets", [])).lower() for k in ("compare", "vs", "baseline", "对比", "优于", "基线")):
        return "comparison_grid"
    return "evidence_board"


def build_canvas_spec(slide_ctx: Dict, language: str) -> Dict:
    title = truncate_text(slide_ctx.get("title", "") or "Canvas figure", 56)
    core = truncate_text(slide_ctx.get("core_message", "") or "Visual explanation", 72)
    bullets = [truncate_text(x, 52) for x in slide_ctx.get("bullets", []) if str(x).strip()][:4]
    while len(bullets) < 3:
        bullets.append("Key evidence" if not is_zh_language(language) else "关键证据")
    image_part_mapping = [truncate_text(x, 34) for x in slide_ctx.get("image_part_mapping", []) if str(x).strip()][:3]
    while len(image_part_mapping) < 3:
        image_part_mapping.append(
            ["Input cue", "Mechanism", "Takeaway"][len(image_part_mapping)]
            if not is_zh_language(language)
            else ["输入线索", "机制变化", "结论要点"][len(image_part_mapping)]
        )
    tokens = tokenize_text(" ".join([title, core] + bullets))
    digest = hashlib.sha1(" ".join(tokens).encode("utf-8", errors="ignore")).hexdigest()
    base = 20 + (int(digest[0:2], 16) % 18)
    trend_values = [
        base + 8,
        base + 18 + (int(digest[2:4], 16) % 9),
        base + 12 + (int(digest[4:6], 16) % 11),
        base + 26 + (int(digest[6:8], 16) % 13),
    ]
    palette = ["#5A7AA1", "#2F8F6B", "#C17A2C", "#8E5FA2", "#A34D5D"]
    accent_hex = palette[int(digest[8:10], 16) % len(palette)]
    layout = pick_canvas_layout(slide_ctx)
    subtitle = truncate_text(slide_ctx.get("image_caption", "") or core, 80)
    return {
        "title": title,
        "subtitle": subtitle,
        "left_points": bullets[:4],
        "right_cards": image_part_mapping[:3],
        "trend_values": trend_values,
        "callouts": [truncate_text(x, 40) for x in slide_ctx.get("image_query", []) if str(x).strip()][:3],
        "accent_hex": accent_hex,
        "canvas_layout": layout,
        "figure_type": infer_canvas_figure_type(slide_ctx),
        "source_kind": "self_drawn_canvas",
        "source_section": str(slide_ctx.get("module_title", "")).strip(),
        "caption": subtitle,
        "keywords": tokenize_text(" ".join([title, core] + bullets + image_part_mapping))[:10],
    }


def _hex_to_rgb(code: str) -> tuple[int, int, int]:
    value = str(code or "").strip().lstrip("#")
    if len(value) != 6:
        return (90, 122, 161)
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def _draw_label(draw: ImageDraw.ImageDraw, xy, text: str, fill: tuple[int, int, int]) -> None:
    draw.text(xy, truncate_text(text, 44), fill=fill)


def _draw_canvas_png(output_path: Path, spec: Dict) -> None:
    img = PILImage.new("RGB", (1280, 720), (245, 248, 252))
    draw = ImageDraw.Draw(img)
    accent = _hex_to_rgb(spec.get("accent_hex", "#5A7AA1"))
    dark = (24, 37, 58)
    muted = (88, 105, 128)
    soft_blocks = [(232, 240, 251), (233, 246, 238), (255, 244, 227)]

    draw.rounded_rectangle((36, 26, 1244, 686), radius=24, fill=(245, 248, 252), outline=accent, width=3)
    draw.rounded_rectangle((58, 48, 1220, 118), radius=18, fill=(229, 237, 248), outline=accent, width=2)
    _draw_label(draw, (84, 72), spec.get("title", "Canvas figure"), dark)
    _draw_label(draw, (84, 96), spec.get("subtitle", ""), muted)

    layout = str(spec.get("canvas_layout", "evidence_board"))
    left_points = spec.get("left_points", [])[:4]
    right_cards = spec.get("right_cards", [])[:3]
    values = spec.get("trend_values", [28, 44, 39, 58])[:4]

    if layout == "system_flow":
        x_positions = [90, 380, 670, 960]
        for idx, text in enumerate(left_points[:4]):
            draw.rounded_rectangle((x_positions[idx], 210, x_positions[idx] + 220, 312), radius=18, fill=soft_blocks[idx % 3], outline=accent, width=2)
            _draw_label(draw, (x_positions[idx] + 18, 246), text, dark)
            if idx < 3:
                draw.line((x_positions[idx] + 220, 261, x_positions[idx + 1] - 12, 261), fill=accent, width=5)
                draw.polygon([(x_positions[idx + 1] - 16, 252), (x_positions[idx + 1] - 16, 270), (x_positions[idx + 1] - 2, 261)], fill=accent)
        draw.rounded_rectangle((150, 420, 1110, 590), radius=22, fill=(237, 243, 251), outline=accent, width=2)
        for idx, text in enumerate(right_cards):
            draw.rounded_rectangle((195 + idx * 300, 464, 425 + idx * 300, 532), radius=16, fill=soft_blocks[idx], outline=accent, width=2)
            _draw_label(draw, (214 + idx * 300, 490), text, dark)
    elif layout == "comparison_grid":
        for row in range(2):
            for col in range(2):
                idx = row * 2 + col
                draw.rounded_rectangle((86 + col * 556, 176 + row * 188, 598 + col * 556, 332 + row * 188), radius=18, fill=soft_blocks[idx % 3], outline=accent, width=2)
                source = left_points[idx] if idx < len(left_points) else right_cards[idx % 3]
                _draw_label(draw, (114 + col * 556, 238 + row * 188), source, dark)
        draw.rounded_rectangle((204, 592, 1078, 640), radius=18, fill=(230, 236, 246), outline=accent, width=2)
        _draw_label(draw, (238, 608), spec.get("subtitle", ""), dark)
    elif layout == "trend_panel":
        draw.rounded_rectangle((88, 174, 834, 612), radius=20, fill=(240, 245, 252), outline=accent, width=2)
        draw.line((148, 560, 770, 560), fill=(144, 162, 185), width=3)
        draw.line((148, 560, 148, 230), fill=(144, 162, 185), width=3)
        points = []
        min_v, max_v = min(values), max(values)
        span = max(1, max_v - min_v)
        for idx, value in enumerate(values):
            x = 180 + idx * 180
            y = 530 - int((value - min_v) / span * 220)
            points.append((x, y))
            draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=accent, outline=(43, 71, 116))
            _draw_label(draw, (x - 16, 575), f"P{idx + 1}", muted)
        for idx in range(len(points) - 1):
            draw.line((points[idx][0], points[idx][1], points[idx + 1][0], points[idx + 1][1]), fill=accent, width=6)
        for idx, text in enumerate(right_cards):
            draw.rounded_rectangle((892, 200 + idx * 120, 1182, 288 + idx * 120), radius=18, fill=soft_blocks[idx], outline=accent, width=2)
            _draw_label(draw, (920, 236 + idx * 120), text, dark)
        for idx, text in enumerate(left_points[:2]):
            _draw_label(draw, (180, 208 + idx * 24), text, muted)
    else:
        draw.rounded_rectangle((94, 170, 540, 604), radius=20, fill=(240, 245, 252), outline=accent, width=2)
        for idx, text in enumerate(left_points[:4]):
            draw.rounded_rectangle((132, 208 + idx * 86, 498, 270 + idx * 86), radius=16, fill=soft_blocks[idx % 3], outline=accent, width=2)
            _draw_label(draw, (154, 232 + idx * 86), text, dark)
        draw.rounded_rectangle((624, 170, 1180, 604), radius=20, fill=(237, 243, 251), outline=accent, width=2)
        for idx, text in enumerate(right_cards):
            draw.rounded_rectangle((680, 220 + idx * 108, 1128, 296 + idx * 108), radius=18, fill=soft_blocks[idx], outline=accent, width=2)
            _draw_label(draw, (708, 250 + idx * 108), text, dark)
        if spec.get("callouts"):
            _draw_label(draw, (684, 548), " | ".join(spec.get("callouts", [])[:3]), muted)

    img.save(str(output_path), format="PNG")


def _build_svg(spec: Dict) -> str:
    accent = str(spec.get("accent_hex", "#5A7AA1"))
    title = truncate_text(spec.get("title", ""), 56)
    subtitle = truncate_text(spec.get("subtitle", ""), 80)
    bullets = [truncate_text(x, 42) for x in spec.get("left_points", [])][:4]
    cards = [truncate_text(x, 26) for x in spec.get("right_cards", [])][:3]
    values = spec.get("trend_values", [28, 44, 39, 58])[:4]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
  <rect x="36" y="26" width="1208" height="660" rx="24" fill="#F5F8FC" stroke="{accent}" stroke-width="3"/>
  <rect x="58" y="48" width="1162" height="70" rx="18" fill="#E5EDF8" stroke="{accent}" stroke-width="2"/>
  <text x="84" y="80" font-size="22" fill="#18253A">{title}</text>
  <text x="84" y="104" font-size="14" fill="#586980">{subtitle}</text>
  <text x="100" y="190" font-size="14" fill="#18253A">{bullets[0] if bullets else ""}</text>
  <text x="100" y="220" font-size="14" fill="#18253A">{bullets[1] if len(bullets) > 1 else ""}</text>
  <text x="100" y="250" font-size="14" fill="#18253A">{bullets[2] if len(bullets) > 2 else ""}</text>
  <text x="910" y="210" font-size="14" fill="#18253A">{cards[0] if cards else ""}</text>
  <text x="910" y="330" font-size="14" fill="#18253A">{cards[1] if len(cards) > 1 else ""}</text>
  <text x="910" y="450" font-size="14" fill="#18253A">{cards[2] if len(cards) > 2 else ""}</text>
  <polyline points="180,{560 - values[0] * 3} 360,{560 - values[1] * 3} 540,{560 - values[2] * 3} 720,{560 - values[3] * 3}" fill="none" stroke="{accent}" stroke-width="6"/>
</svg>"""


def _write_sidecars(base_path: Path, spec: Dict, slide_ctx: Dict) -> None:
    payload = {
        "caption": str(spec.get("caption", "")).strip() or str(slide_ctx.get("core_message", "")).strip(),
        "ocr_text": "",
        "figure_type": str(spec.get("figure_type", "method_diagram")).strip(),
        "source_paper": "",
        "source_section": str(spec.get("source_section", "")).strip(),
        "figure_id": "",
        "keywords": spec.get("keywords", []),
        "source_kind": "self_drawn_canvas",
        "quality_score": 0.16,
    }
    base_path.with_suffix(".png.asset.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    base_path.with_suffix(".vector.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    base_path.with_suffix(".svg").write_text(_build_svg(spec), encoding="utf-8")


def _slide_contexts(plan: Dict) -> List[Dict]:
    contexts: List[Dict] = []
    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).strip()
        module_title = str(mod.get("module_title", "")).strip()
        for slide in mod.get("slides", []):
            if not bool(slide.get("use_image", True)):
                continue
            contexts.append(
                {
                    "module_code": module_code,
                    "module_title": module_title,
                    "slide_ref": str(slide.get("slide_ref", "")).strip(),
                    "title": str(slide.get("title", "")).strip(),
                    "core_message": str(slide.get("core_message", "")).strip(),
                    "bullets": [str(x).strip() for x in slide.get("bullets", []) if str(x).strip()][:4],
                    "image_caption": str(slide.get("image_caption", "")).strip(),
                    "image_part_mapping": [str(x).strip() for x in slide.get("image_part_mapping", []) if str(x).strip()][:3],
                    "image_query": [str(x).strip() for x in slide.get("image_query", []) if str(x).strip()][:4],
                }
            )
    contexts.sort(key=lambda item: (0 if item.get("module_code") == "C" else 1, item.get("slide_ref", item.get("title", ""))))
    return contexts


def generate_canvas_figures(plan: Dict, count: int, output_dir: Path, language: str) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    contexts = _slide_contexts(plan)
    if not contexts or count <= 0:
        return []
    generated: List[Path] = []
    for idx in range(count):
        slide_ctx = contexts[idx % len(contexts)]
        seed = safe_stem(
            f"{slide_ctx.get('module_code', 'X')}_{slide_ctx.get('slide_ref', '')}_{slide_ctx.get('title', 'canvas')}"
        )
        base_path = output_dir / f"{seed}_canvas_{idx + 1:02d}"
        png_path = base_path.with_suffix(".png")
        spec = build_canvas_spec(slide_ctx, language)
        _draw_canvas_png(png_path, spec)
        _write_sidecars(base_path, spec, slide_ctx)
        generated.append(png_path)
    return generated
