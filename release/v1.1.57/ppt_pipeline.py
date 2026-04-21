from __future__ import annotations

import argparse
import html
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote_plus

from openai import OpenAI
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import requests
from canvas_draw import generate_canvas_figures
from image_create import generate_images_with_quality_loop
import ppt_review
import ppt_repair


MODULES: List[Tuple[str, str]] = [
    ("A", "Background"),
    ("B", "Method"),
    ("C", "Analysis & Experiments"),
    ("D", "Conclusion"),
]

CHAIN = (
    "SIGMOD Flow: Motivation & Problem Setup -> Why It Is Hard / Gap Analysis -> Core Idea & System Architecture -> "
    "Algorithm & Data-Structure Details -> Experimental Setup -> Main Results & Ablation -> "
    "Limitations / Threats to Validity -> Conclusion & Future Work"
)
AGENT_DIR = Path(__file__).resolve().parent
DEFAULT_ARTIFACT_ROOT = AGENT_DIR / "artifacts"
LLM_MAX_RETRIES = 2
LLM_RETRY_BASE_SEC = 2
LLM_ENGINE_OVERLOADED_EXTRA_RETRIES = 3
LLM_REQUEST_TIMEOUT_SEC = 120
LLM_PAPER_TEXT_BUDGET = 9000
LLM_SUMMARY_TEXT_BUDGET = 12000
LLM_FEEDBACK_TEXT_BUDGET = 2500
LLM_IMAGE_NAME_BUDGET = 2200
LLM_IMAGE_PAPER_CONTEXT_BUDGET = 10000
IMAGE_EMBED_DIM = 96
IMAGE_OCR_BUDGET = 320
IMAGE_KEYWORD_MAX = 10
IMAGE_WEAK_MATCH_THRESHOLD = 0.18
DIVIDER_REUSE_QUALITY_GAP_THRESHOLD = 0.12
PROVIDER_SPECS = {
    "kimi": {
        "base_url": "https://api.moonshot.cn/v1",
        # Based on Moonshot official API model names from public docs/blog releases.
        "models": [
            "kimi-latest",
            "kimi-k2-0905-preview",
            "kimi-k2-turbo-preview",
            "kimi-k2-thinking-turbo",
            "kimi-thinking-preview",
            "moonshot-v1-8k",
            "moonshot-v1-32k",
            "moonshot-v1-128k",
        ],
        "env_hint": ["KIMI", "MOONSHOT", "OPENAI"],
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        # Based on DeepSeek official API model names.
        "models": [
            "deepseek-chat",
            "deepseek-reasoner",
            "deepseek-v3.2-thinking",
        ],
        "env_hint": ["DEEPSEEK", "OPENAI"],
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        # Based on Gemini official OpenAI-compatible model names.
        "models": [
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-2.0-flash",
        ],
        "env_hint": ["GEMINI", "GOOGLE", "OPENAI"],
    },
}
MODEL_ALIASES = {
    "kimi": {
        "kimi-k2.5": "kimi-k2-0905-preview",
        "kimi-k2.5-thinking": "kimi-k2-thinking-turbo",
        "kimi2.5": "kimi-latest",
    },
}


@dataclass
class PaperDoc:
    path: Path
    text: str


@dataclass
class ImageAsset:
    path: Path
    tokens: List[str]
    caption: str
    ocr_text: str
    figure_type: str
    source_paper: str
    source_section: str
    figure_id: str
    keywords: List[str]
    embedding: List[float]
    source_kind: str
    quality_score: float


@dataclass
class RunContext:
    artifact_root: Path
    run_id: str
    run_dir: Path
    ppt_dir: Path
    eval_dir: Path
    plan_dir: Path
    log_dir: Path
    image_dir: Path
    web_image_dir: Path
    canvas_image_dir: Path
    generated_image_dir: Path
    image_eval_dir: Path
    image_cache_dir: Path
    local_index_path: Path
    manifest_path: Path
    log_path: Path
    final_ppt_path: Path


def slugify(text: str, max_len: int = 24) -> str:
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "_", str(text or "").strip()).strip("_")
    return slug[:max_len] or "run"


def build_run_id(title: str, provider: str, model: str) -> str:
    now = datetime.now()
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    millis = f"{int(now.microsecond / 1000):03d}"
    title_slug = slugify(title, max_len=24)
    provider_slug = slugify(provider or "auto", max_len=12)
    model_slug = slugify(model or "auto", max_len=16)
    entropy = hashlib.sha1(f"{title}|{provider}|{model}|{timestamp}|{now.microsecond}|{os.urandom(8).hex()}".encode("utf-8")).hexdigest()[:8]
    return f"{timestamp}{millis}_{title_slug}_{provider_slug}_{model_slug}_{entropy}"


def normalize_output_name(output_value: str) -> str:
    output_name = Path(str(output_value or "output.pptx")).name
    if not output_name.lower().endswith(".pptx"):
        output_name = f"{output_name}.pptx"
    return output_name


def validate_runtime_args(args: argparse.Namespace) -> tuple[int, int, int, int, float]:
    max_attempts = int(args.max_regen)
    if max_attempts < 1:
        raise ValueError("--max-regen must be >= 1")
    total_slides = int(args.total_slides)
    if total_slides < 27:
        raise ValueError("--total-slides must be >= 27")
    llm_max_retries = int(args.llm_max_retries)
    if llm_max_retries < 1:
        raise ValueError("--llm-max-retries must be >= 1")
    llm_timeout_sec = int(args.llm_timeout_sec)
    if llm_timeout_sec < 30:
        raise ValueError("--llm-timeout-sec must be >= 30")
    image_max_regen = int(args.image_max_regen)
    if image_max_regen < 1 or image_max_regen > 3:
        raise ValueError("--image-max-regen must be in [1, 3]")
    divider_reuse_quality_gap_threshold = float(args.divider_reuse_quality_gap_threshold)
    if divider_reuse_quality_gap_threshold < 0.0 or divider_reuse_quality_gap_threshold > 1.0:
        raise ValueError("--divider-reuse-quality-gap-threshold must be in [0, 1]")
    return total_slides, max_attempts, llm_max_retries, llm_timeout_sec, divider_reuse_quality_gap_threshold


def prepare_run_context(args: argparse.Namespace, provider: str, model: str) -> RunContext:
    artifact_root_raw = str(getattr(args, "artifact_root", str(DEFAULT_ARTIFACT_ROOT)) or str(DEFAULT_ARTIFACT_ROOT))
    artifact_root = Path(artifact_root_raw).expanduser().resolve()
    explicit_run_id = str(getattr(args, "run_id", "") or "").strip()
    run_id = explicit_run_id or build_run_id(args.title, provider, model)
    run_dir = artifact_root / "runs" / run_id
    if explicit_run_id and run_dir.exists():
        raise FileExistsError(f"Run directory already exists for --run-id {explicit_run_id}: {run_dir}")
    output_name = normalize_output_name(args.output)
    ctx = RunContext(
        artifact_root=artifact_root,
        run_id=run_id,
        run_dir=run_dir,
        ppt_dir=run_dir / "ppt",
        eval_dir=run_dir / "eval",
        plan_dir=run_dir / "plan",
        log_dir=run_dir / "logs",
        image_dir=run_dir / "images",
        web_image_dir=run_dir / "images" / "web",
        canvas_image_dir=run_dir / "images" / "canvas",
        generated_image_dir=run_dir / "images" / "generated",
        image_eval_dir=run_dir / "images" / "image_eval",
        image_cache_dir=run_dir / "images" / "generated",
        local_index_path=run_dir / "images" / "local_index.json",
        manifest_path=run_dir / "manifest.json",
        log_path=run_dir / "logs" / "run.log",
        final_ppt_path=run_dir / "ppt" / f"{Path(output_name).stem}.final.pptx",
    )
    for directory in [
        ctx.run_dir,
        ctx.ppt_dir,
        ctx.eval_dir,
        ctx.plan_dir,
        ctx.log_dir,
        ctx.image_dir,
        ctx.web_image_dir,
        ctx.canvas_image_dir,
        ctx.generated_image_dir,
        ctx.image_eval_dir,
        ctx.image_cache_dir,
    ]:
        directory.mkdir(parents=True, exist_ok=True)
    return ctx


def manifest_relpath(ctx: RunContext, path: Path | str) -> str:
    candidate = Path(path)
    try:
        return str(candidate.resolve().relative_to(ctx.run_dir.resolve())).replace("\\", "/")
    except Exception:
        return str(candidate)


def write_run_manifest(ctx: RunContext, manifest: dict) -> None:
    ctx.manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def append_run_log(ctx: RunContext, message: str) -> None:
    timestamp = datetime.now().isoformat(timespec="seconds")
    with ctx.log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"[{timestamp}] {message}\n")


def image_asset_index_entry(asset: ImageAsset) -> dict:
    return {
        "path": str(asset.path),
        "caption": asset.caption,
        "ocr_text": asset.ocr_text,
        "figure_type": asset.figure_type,
        "source_paper": asset.source_paper,
        "source_section": asset.source_section,
        "figure_id": asset.figure_id,
        "keywords": asset.keywords,
        "source_kind": asset.source_kind,
        "quality_score": asset.quality_score,
    }


def write_local_image_index(ctx: RunContext, source_dir: Path | str, images: List[ImageAsset]) -> None:
    payload = {
        "source_dir": str(source_dir),
        "count": len(images),
        "images": [image_asset_index_entry(asset) for asset in images],
    }
    ctx.local_index_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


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


def compact_text_for_llm(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if len(s) <= max_chars:
        return s
    if max_chars <= 120:
        return truncate_text(s, max_chars)
    keep_head = int(max_chars * 0.7)
    keep_tail = max_chars - keep_head - 24
    if keep_tail < 0:
        keep_tail = 0
    head = s[:keep_head].rstrip()
    tail = s[-keep_tail:].lstrip() if keep_tail > 0 else ""
    if tail:
        return f"{head}\n...[truncated for timeout control]...\n{tail}"
    return f"{head}\n...[truncated for timeout control]..."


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
    selected = [truncate_text(x, max_chars_per_item) for x in items[:max_items]]
    return "\n".join([f"- {x}" for x in selected if x.strip()])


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


def is_interactive_session() -> bool:
    try:
        return bool(sys.stdin) and sys.stdin.isatty()
    except Exception:
        return False


def estimate_layout_risk(slide: dict) -> List[str]:
    risks: List[str] = []
    if len(str(slide.get("title", ""))) > 58:
        risks.append("title_too_long")
    if len(str(slide.get("core_message", ""))) > 92:
        risks.append("core_message_too_long")
    if len(str(slide.get("innovation_detail", ""))) > 190:
        risks.append("innovation_too_long")
    if len(str(slide.get("data_structure_explanation", ""))) > 180:
        risks.append("data_structure_too_long")
    bullets = slide.get("bullets", [])
    if len(bullets) > 5:
        risks.append("too_many_bullets_for_layout")
    if any(len(str(b)) > 92 for b in bullets[:5]):
        risks.append("bullet_too_long")
    if len(str(slide.get("image_caption", ""))) > 80:
        risks.append("caption_too_long")
    if len(str(slide.get("image_rationale", ""))) > 120:
        risks.append("rationale_too_long")
    if any(len(str(x)) > 78 for x in slide.get("image_part_mapping", [])[:3]):
        risks.append("mapping_too_long")
    return risks


def clean_sentence_fragment(text: str) -> str:
    s = re.sub(r"\s+", " ", str(text or "")).strip(" ;,.:-")
    s = re.sub(
        r"^(this slide|we (show|present|discuss|illustrate)|the slide|here we (show|present|discuss)|本页|这一页|这里我们)(\s+|[:：,-])+",
        "",
        s,
        flags=re.IGNORECASE,
    ).strip(" ;,.:-")
    return s


def looks_generic_title(text: str) -> bool:
    s = str(text or "").strip().lower()
    if not s:
        return True
    generic_exact = {
        "background",
        "method",
        "analysis",
        "experiments",
        "evaluation",
        "results",
        "conclusion",
        "future work",
        "overview",
        "motivation",
        "problem formulation",
        "experimental setup",
        "main results",
        "ablation study",
        "问题动机",
        "方法概述",
        "实验设置",
        "实验结果",
        "结论与展望",
        "系统架构",
        "核心算法",
    }
    generic_markers = [
        "overview",
        "introduction",
        "background",
        "method",
        "approach",
        "experiment",
        "analysis",
        "conclusion",
        "future work",
        "相关工作",
        "背景",
        "方法",
        "实验",
        "分析",
        "结论",
        "展望",
    ]
    return s in generic_exact or (len(s) <= 18 and any(marker in s for marker in generic_markers))


def compress_core_message(text: str) -> str:
    raw = clean_sentence_fragment(text)
    if not raw:
        return ""
    parts = re.split(r"(?<=[.!?。！？；;])\s+", raw)
    candidate = parts[0].strip() if parts else raw
    candidate = re.sub(r"^(that|which)\s+", "", candidate, flags=re.IGNORECASE).strip(" ;,.:-")
    return truncate_text(candidate, 92)


def derive_better_title(title: str, core_message: str, bullets: List[str], language: str) -> str:
    current = truncate_text(clean_sentence_fragment(title), 58)
    if current and not looks_generic_title(current):
        return current
    candidates = [compress_core_message(core_message)] + [clean_sentence_fragment(x) for x in bullets[:3]]
    for cand in candidates:
        cand = truncate_text(cand, 58)
        if len(cand) >= 12 and not looks_generic_title(cand):
            return cand
    fallback = current or truncate_text(clean_sentence_fragment(core_message), 58)
    if fallback:
        return fallback
    return "自动总结要点" if is_zh_language(language) else "Key takeaway"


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


def polish_bullets(
    bullets: List[str],
    core_message: str,
    innovation: str,
    experiment_conclusion: str,
    use_image: bool = False,
) -> List[str]:
    seed_items = bullets + [innovation, experiment_conclusion]
    polished: List[str] = []
    seen_signatures: List[set[str]] = []
    core_tokens = set(tokenize_text(core_message))
    max_items = 5 if use_image else 4
    for item in seed_items:
        text = truncate_text(clean_sentence_fragment(item), 92)
        if not text:
            continue
        tokens = set(tokenize_text(text))
        if not tokens:
            continue
        if core_tokens and len(tokens.intersection(core_tokens)) / max(1, len(tokens)) > 0.8:
            continue
        if any(len(tokens.intersection(prev)) / max(1, min(len(tokens), len(prev))) > 0.7 for prev in seen_signatures):
            continue
        polished.append(text)
        seen_signatures.append(tokens)
        if len(polished) >= max_items:
            break
    for item in bullets:
        if len(polished) >= max_items:
            break
        text = truncate_text(clean_sentence_fragment(item), 92)
        if not text or text in polished:
            continue
        polished.append(text)
    if use_image and polished and sum(1 for item in polished if bullet_mentions_visual_evidence(item)) < 2:
        visual_items = [text for text in bullets if bullet_mentions_visual_evidence(text)]
        for item in visual_items:
            text = truncate_text(clean_sentence_fragment(item), 92)
            if not text or text in polished:
                continue
            polished.append(text)
            if sum(1 for current in polished if bullet_mentions_visual_evidence(current)) >= 2:
                break
    return polished[:max_items]


def polish_plan_content(plan: dict, language: str) -> dict:
    previous_titles: List[set[str]] = []
    for mod in plan.get("modules", []):
        for slide in mod.get("slides", []):
            use_image = parse_bool_flag(slide.get("use_image", True), default=True)
            bullets = slide.get("bullets", []) if isinstance(slide.get("bullets", []), list) else []
            core_message = compress_core_message(str(slide.get("core_message", "")))
            innovation = truncate_text(clean_sentence_fragment(str(slide.get("innovation_detail", ""))), 190)
            experiment_conclusion = truncate_text(clean_sentence_fragment(str(slide.get("experiment_conclusion", ""))), 160)
            polished_bullets = polish_bullets(bullets, core_message, innovation, experiment_conclusion, use_image)
            if polished_bullets:
                slide["bullets"] = polished_bullets
                if not core_message:
                    core_message = polished_bullets[0]
            title = derive_better_title(
                str(slide.get("title", "")),
                core_message,
                slide.get("bullets", []),
                language,
            )
            title_tokens = set(tokenize_text(title))
            if previous_titles and title_tokens and len(title_tokens.intersection(previous_titles[-1])) / max(1, len(title_tokens)) > 0.75:
                alt_title = derive_better_title("", slide.get("bullets", [""])[0], slide.get("bullets", [])[1:], language)
                if alt_title:
                    title = alt_title
                    title_tokens = set(tokenize_text(title))
            slide["title"] = title
            slide["core_message"] = core_message or truncate_text(clean_sentence_fragment(str(slide.get("core_message", ""))), 92)
            slide["innovation_detail"] = innovation
            slide["experiment_conclusion"] = experiment_conclusion
            previous_titles.append(title_tokens)
            if len(previous_titles) > 2:
                previous_titles = previous_titles[-2:]
    return plan


def read_paper(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    raise ValueError(f"Unsupported paper type: {path}")


def tokenize_text(text: str) -> List[str]:
    return [t for t in re.split(r"[^a-zA-Z0-9\u4e00-\u9fff]+", str(text or "").lower()) if t]


def guess_figure_id(text: str) -> str:
    s = str(text or "").lower()
    match = re.search(r"\b(fig(?:ure)?|table|tab)[_\-\s\.]*([0-9]{1,3}[a-z]?)\b", s)
    if not match:
        return ""
    prefix = match.group(1)
    idx = match.group(2)
    if prefix.startswith("tab"):
        prefix = "table"
    elif prefix.startswith("fig"):
        prefix = "figure"
    return f"{prefix} {idx}"


def parse_paper_sections(text: str) -> List[Tuple[str, str]]:
    sections: List[Tuple[str, str]] = []
    current_title = "paper_overview"
    buffer: List[str] = []
    heading_re = re.compile(r"^\s*(?:#+\s*)?(?:\d+(?:\.\d+)*\s+)?([A-Za-z][A-Za-z0-9 \-/&:,()]{2,80}|[\u4e00-\u9fffA-Za-z0-9 \-/&:,()]{2,40})\s*$")
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line:
            if buffer:
                buffer.append("")
            continue
        heading_match = heading_re.match(line)
        is_heading = bool(
            heading_match
            and len(line) <= 80
            and (
                line.startswith("#")
                or re.match(r"^\d", line)
                or line.isupper()
                or any(k in line.lower() for k in ("abstract", "introduction", "method", "approach", "experiment", "evaluation", "conclusion", "related work", "system", "architecture"))
                or any(k in line for k in ("摘要", "引言", "方法", "实验", "结果", "结论", "系统", "架构", "相关工作"))
            )
        )
        if is_heading:
            if buffer:
                sections.append((current_title, "\n".join(buffer).strip()))
                buffer = []
            current_title = heading_match.group(1).strip()
            continue
        buffer.append(line)
    if buffer:
        sections.append((current_title, "\n".join(buffer).strip()))
    if not sections:
        sections.append(("paper_overview", str(text or "").strip()))
    return sections


def detect_figure_mentions(text: str) -> Dict[str, Dict[str, str]]:
    mentions: Dict[str, Dict[str, str]] = {}
    text_s = str(text or "")
    pattern = re.compile(r"(?i)\b(fig(?:ure)?|table|tab)\s*\.?\s*([0-9]{1,3}[a-z]?)\b")
    for match in pattern.finditer(text_s):
        prefix = match.group(1).lower()
        if prefix.startswith("tab"):
            prefix = "table"
        elif prefix.startswith("fig"):
            prefix = "figure"
        figure_id = f"{prefix} {match.group(2).lower()}"
        start = max(0, match.start() - 220)
        end = min(len(text_s), match.end() + 260)
        snippet = re.sub(r"\s+", " ", text_s[start:end]).strip()
        if figure_id not in mentions or len(snippet) > len(mentions[figure_id].get("caption", "")):
            mentions[figure_id] = {"caption": snippet}
    return mentions


def prepare_paper_index(papers: List[PaperDoc]) -> List[dict]:
    indexed: List[dict] = []
    for paper in papers:
        sections = parse_paper_sections(paper.text)
        figure_mentions = detect_figure_mentions(paper.text)
        indexed.append(
            {
                "paper_name": paper.path.name,
                "paper_stem": paper.path.stem,
                "sections": sections,
                "figure_mentions": figure_mentions,
                "text": paper.text,
            }
        )
    return indexed


def normalize_keywords(tokens: List[str], max_items: int = IMAGE_KEYWORD_MAX) -> List[str]:
    stop = {
        "the", "and", "for", "with", "from", "that", "this", "into", "using", "based", "paper", "figure",
        "table", "image", "result", "results", "method", "system", "data", "overview", "local", "web", "auto",
        "图", "表", "结果", "方法", "系统", "数据", "实验", "论文", "模块", "页面",
    }
    uniq: List[str] = []
    seen = set()
    for tok in tokens:
        if not tok or tok in stop or tok in seen:
            continue
        seen.add(tok)
        uniq.append(tok)
        if len(uniq) >= max_items:
            break
    return uniq


def prettify_stem(stem: str) -> str:
    return re.sub(r"[_\-]+", " ", str(stem or "")).strip()


def extract_image_ocr_text(path: Path, max_chars: int = IMAGE_OCR_BUDGET) -> str:
    try:
        import pytesseract  # type: ignore
    except Exception:
        return ""
    try:
        with PILImage.open(str(path)) as img:
            img = img.convert("L")
            if min(img.size) < 900:
                scale = max(1, int(900 / max(1, min(img.size))))
                img = img.resize((img.size[0] * scale, img.size[1] * scale))
            text = pytesseract.image_to_string(img)
    except Exception:
        return ""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return truncate_text(text, max_chars)


def infer_figure_type(*parts: str) -> str:
    text = " ".join([str(x or "") for x in parts]).lower()
    if any(k in text for k in ("table", "tab.", "tab ", "row", "column", "spreadsheet", "ablation table", "table screenshot", "表格", "列表")):
        return "table_screenshot"
    if any(k in text for k in ("architecture", "framework", "workflow", "pipeline", "overview", "deployment", "system design", "系统架构", "架构图", "流程图")):
        return "system_architecture"
    if any(k in text for k in ("method", "algorithm", "module", "encoder", "decoder", "training", "inference", "loss", "backbone", "block diagram", "方法", "算法", "模块")):
        return "method_diagram"
    if any(k in text for k in ("experiment", "evaluation", "result", "results", "accuracy", "latency", "throughput", "curve", "plot", "chart", "bar", "scatter", "benchmark", "auc", "f1", "bleu", "实验", "结果", "性能", "消融")):
        return "experiment_figure"
    return "unknown"


def text_to_embedding(text: str, dim: int = IMAGE_EMBED_DIM) -> List[float]:
    vec = [0.0] * dim
    base_tokens = tokenize_text(text)
    text_s = re.sub(r"\s+", " ", str(text or "").lower())
    chargrams = [text_s[i:i + 3] for i in range(max(0, len(text_s) - 2))]
    features = base_tokens + chargrams[:400]
    if not features:
        return vec
    for feat in features:
        digest = hashlib.sha1(feat.encode("utf-8", errors="ignore")).digest()
        idx = int.from_bytes(digest[:2], "big") % dim
        sign = 1.0 if (digest[2] % 2 == 0) else -1.0
        vec[idx] += sign
    norm = sum(v * v for v in vec) ** 0.5
    if norm <= 0:
        return vec
    return [v / norm for v in vec]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def image_sidecar_path(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".asset.json")


def pick_best_section(sections: List[Tuple[str, str]], query_tokens: List[str]) -> str:
    best_title = ""
    best_score = -1
    for title, body in sections:
        section_tokens = set(tokenize_text(title) + tokenize_text(body[:1200]))
        score = sum(1 for tok in query_tokens if tok in section_tokens)
        if score > best_score:
            best_score = score
            best_title = title
    return best_title


def find_best_paper_context(path: Path, tokens: List[str], figure_id: str, papers_index: List[dict]) -> Tuple[str, str, str]:
    best_paper = ""
    best_section = ""
    best_caption = ""
    best_score = -1
    query_tokens = normalize_keywords(tokens + tokenize_text(figure_id))
    for paper in papers_index:
        score = 0
        mention = paper["figure_mentions"].get(figure_id.lower()) if figure_id else None
        if mention:
            score += 5
        paper_tokens = set(tokenize_text(paper["paper_stem"]))
        score += sum(1 for tok in tokens if tok in paper_tokens)
        section_title = pick_best_section(paper["sections"], query_tokens)
        score += len(tokenize_text(section_title))
        if score > best_score:
            best_score = score
            best_paper = paper["paper_name"]
            best_section = section_title
            best_caption = (mention or {}).get("caption", "")
    return best_paper, best_section, best_caption


def load_image_asset_sidecar(path: Path) -> Optional[dict]:
    sidecar = image_sidecar_path(path)
    if not sidecar.exists():
        return None
    try:
        return json.loads(sidecar.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_image_asset_sidecar(asset: ImageAsset) -> None:
    payload = {
        "path": str(asset.path),
        "tokens": asset.tokens,
        "caption": asset.caption,
        "ocr_text": asset.ocr_text,
        "figure_type": asset.figure_type,
        "source_paper": asset.source_paper,
        "source_section": asset.source_section,
        "figure_id": asset.figure_id,
        "keywords": asset.keywords,
        "source_kind": asset.source_kind,
        "quality_score": asset.quality_score,
    }
    image_sidecar_path(asset.path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_image_asset(path: Path, papers_index: List[dict]) -> ImageAsset:
    cached = load_image_asset_sidecar(path)
    tokens = tokenize_text(path.stem)
    figure_id = guess_figure_id(path.stem)
    caption = ""
    ocr_text = ""
    figure_type = "unknown"
    source_paper = ""
    source_section = ""
    keywords: List[str] = []
    source_kind = infer_image_source_kind(path)
    quality_score = estimate_image_quality_score(path)
    if cached:
        caption = str(cached.get("caption", "")).strip()
        ocr_text = str(cached.get("ocr_text", "")).strip()
        figure_type = str(cached.get("figure_type", "unknown")).strip() or "unknown"
        source_paper = str(cached.get("source_paper", "")).strip()
        source_section = str(cached.get("source_section", "")).strip()
        figure_id = str(cached.get("figure_id", figure_id)).strip() or figure_id
        keywords = [str(x).strip() for x in cached.get("keywords", []) if str(x).strip()]
        source_kind = str(cached.get("source_kind", source_kind)).strip() or source_kind
        try:
            quality_score = float(cached.get("quality_score", quality_score))
        except Exception:
            quality_score = estimate_image_quality_score(path)
    if not source_paper and not caption:
        source_paper, source_section, caption = find_best_paper_context(path, tokens, figure_id, papers_index)
    if not caption:
        caption = prettify_stem(path.stem)
    if not ocr_text:
        ocr_text = extract_image_ocr_text(path)
    if not keywords:
        keywords = normalize_keywords(tokens + tokenize_text(caption) + tokenize_text(ocr_text) + tokenize_text(source_section))
    figure_type = infer_figure_type(path.stem, caption, ocr_text, " ".join(keywords), source_section, figure_type)
    embedding_text = " | ".join(
        [
            path.name,
            caption,
            ocr_text,
            figure_type,
            source_paper,
            source_section,
            figure_id,
            " ".join(keywords),
        ]
    )
    asset = ImageAsset(
        path=path,
        tokens=tokens,
        caption=truncate_text(caption, 160),
        ocr_text=truncate_text(ocr_text, IMAGE_OCR_BUDGET),
        figure_type=figure_type,
        source_paper=source_paper,
        source_section=source_section,
        figure_id=figure_id,
        keywords=keywords,
        embedding=text_to_embedding(embedding_text),
        source_kind=source_kind,
        quality_score=quality_score,
    )
    save_image_asset_sidecar(asset)
    return asset


def summarize_image_assets(images: List[ImageAsset], max_items: int = 48) -> str:
    lines: List[str] = []
    for img in images[:max_items]:
        parts = [
            img.path.name,
            f"src={img.source_kind}",
            f"q={img.quality_score:.2f}",
            f"type={img.figure_type}",
            f"fig_id={img.figure_id or 'n/a'}",
            f"paper={img.source_paper or 'n/a'}",
            f"section={truncate_text(img.source_section, 42) or 'n/a'}",
            f"keywords={','.join(img.keywords[:6]) or 'n/a'}",
            f"caption={truncate_text(img.caption, 72) or 'n/a'}",
        ]
        if img.ocr_text:
            parts.append(f"ocr={truncate_text(img.ocr_text, 48)}")
        lines.append(" | ".join(parts))
    return compact_text_for_llm("\n".join(lines), LLM_IMAGE_NAME_BUDGET)


def collect_images(images_dir: Path, papers: List[PaperDoc]) -> List[ImageAsset]:
    allowed = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
    images: List[ImageAsset] = []
    papers_index = prepare_paper_index(papers)
    for p in sorted(images_dir.rglob("*")):
        if p.suffix.lower() not in allowed:
            continue
        images.append(build_image_asset(p, papers_index))
    return images


def rendered_crop_text_fragment_score(path: Path) -> float:
    try:
        with PILImage.open(str(path)) as img:
            gray = img.convert("L")
            width, height = gray.size
            if width < 220 or height < 220:
                return 0.0
            step = max(2, height // 120)
            sampled_rows = 0
            text_like_rows = 0
            strong_graphic_rows = 0
            for y in range(0, height, step):
                sampled_rows += 1
                dark = 0
                longest_run = 0
                current_run = 0
                for x in range(width):
                    if gray.getpixel((x, y)) < 232:
                        dark += 1
                        current_run += 1
                        if current_run > longest_run:
                            longest_run = current_run
                    else:
                        current_run = 0
                dark_ratio = dark / max(1, width)
                longest_ratio = longest_run / max(1, width)
                if 0.015 <= dark_ratio <= 0.24 and longest_ratio <= 0.22:
                    text_like_rows += 1
                if dark_ratio >= 0.26 or longest_ratio >= 0.45:
                    strong_graphic_rows += 1
            if sampled_rows <= 0:
                return 0.0
            return max(0.0, (text_like_rows / sampled_rows) - 0.6 * (strong_graphic_rows / sampled_rows))
    except Exception:
        return 0.0


def is_rendered_pdf_candidate(path: Path) -> bool:
    lower_path = str(path).replace("\\", "/").lower()
    return "/rendered_pages/" in lower_path


def extracted_image_filter_reason(path: Path, figure_type_hint: str = "") -> str:
    try:
        if path.stat().st_size < 2500:
            return "file_too_small"
    except Exception:
        return "stat_failed"
    try:
        with PILImage.open(str(path)) as img:
            width, height = img.size
            if width < 140 or height < 140:
                return "dimension_too_small"
            if width * height < 90_000:
                return "area_too_small"
            ratio = max(width / max(1, height), height / max(1, width))
            if ratio > 8.0:
                return "aspect_ratio_too_extreme"
            probe = img.convert("RGB")
            colors = probe.getcolors(maxcolors=24)
            if colors is not None and len(colors) <= 3 and width * height < 350_000:
                return "too_few_colors_for_small_asset"
    except Exception:
        return "image_open_failed"
    if is_rendered_pdf_candidate(path):
        fragment_score = rendered_crop_text_fragment_score(path)
        figure_type_lower = str(figure_type_hint or "").lower()
        threshold = 0.44 if figure_type_lower == "table_screenshot" else 0.40
        if fragment_score >= threshold:
            return "text_fragment_like"
    return ""


PDF_RENDER_FIGURE_HINTS = (
    "qps",
    "recall",
    "latency",
    "throughput",
    "benchmark",
    "ablation",
    "scalability",
    "index cost",
    "memory",
    "speedup",
    "accuracy",
    "auc",
    "f1",
)


def count_form_xobjects(page) -> int:
    count = 0
    try:
        resources = page.get("/Resources")
        xobjects = resources.get("/XObject") if resources else None
        if not xobjects:
            return 0
        for _, value in xobjects.items():
            try:
                obj = value.get_object() if hasattr(value, "get_object") else value
                if str(obj.get("/Subtype", "")) == "/Form":
                    count += 1
            except Exception:
                continue
    except Exception:
        return 0
    return count


def should_render_pdf_page_fallback(page_text: str, embedded_image_count: int, form_xobject_count: int) -> bool:
    text_lower = str(page_text or "").lower()
    hint_hits = sum(1 for hint in PDF_RENDER_FIGURE_HINTS if hint in text_lower)
    has_table_marker = bool(re.search(r"\btable\s+\d+\b", text_lower))
    has_figure_marker = bool(re.search(r"\bfig(?:ure)?\s*\.?\s*\d+\b", text_lower))
    if embedded_image_count == 0 and form_xobject_count >= 8:
        return True
    if embedded_image_count == 0 and has_table_marker:
        return True
    if embedded_image_count == 0 and has_figure_marker and form_xobject_count >= 2 and hint_hits >= 1:
        return True
    if embedded_image_count <= 1 and form_xobject_count >= 20:
        return True
    return False


def render_pdf_pages_with_powershell(pdf_path: Path, page_numbers_1based: List[int], output_dir: Path) -> List[Path]:
    if not page_numbers_1based:
        return []
    output_dir.mkdir(parents=True, exist_ok=True)
    quoted_pdf = str(pdf_path).replace("'", "''")
    quoted_out = str(output_dir).replace("'", "''")
    page_arg = ",".join(str(x) for x in page_numbers_1based)
    script = r"""
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
function Await([object]$WinRtTask, [Type]$ResultType) {
  $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
      $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
      $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
  $netTask = $asTask.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
  [void]$netTask.Wait(-1)
  return $netTask.Result
}
function AwaitAction([object]$WinRtTask) {
  $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and -not $_.IsGenericMethod } |
    Select-Object -First 1
  $netTask = $asTask.Invoke($null, @($WinRtTask))
  [void]$netTask.Wait(-1)
}
$pdfPath = '__PDF_PATH__'
$outDir = '__OUT_DIR__'
$pageNumbers = '__PAGE_ARG__' -split ',' | Where-Object { $_ -match '^\d+$' } | ForEach-Object { [int]$_ }
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdfPath)) ([Windows.Storage.StorageFile])
$doc = Await ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
foreach ($pageNo in $pageNumbers) {
  if ($pageNo -lt 1 -or $pageNo -gt $doc.PageCount) { continue }
  $page = $doc.GetPage($pageNo - 1)
  $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  AwaitAction ($page.RenderToStreamAsync($stream))
  $stream.Seek(0)
  $reader = New-Object Windows.Storage.Streams.DataReader($stream)
  [void](Await ($reader.LoadAsync([uint32]$stream.Size)) ([uint32]))
  $bytes = New-Object byte[] ([int]$stream.Size)
  $reader.ReadBytes($bytes)
  $name = [System.IO.Path]::GetFileNameWithoutExtension($pdfPath)
  $dst = Join-Path $outDir ($name + '_page' + $pageNo + '_render.png')
  [System.IO.File]::WriteAllBytes($dst, $bytes)
  Write-Output $dst
}
"""
    script = script.replace("__PDF_PATH__", quoted_pdf).replace("__OUT_DIR__", quoted_out).replace("__PAGE_ARG__", page_arg)
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    except Exception as exc:
        print(f"[PDF-IMAGE] PowerShell page-render fallback unavailable for {pdf_path}: {exc}")
        return []
    if result.returncode != 0:
        stderr = truncate_text((result.stderr or "").strip(), 240)
        print(f"[PDF-IMAGE] Page-render fallback failed for {pdf_path}: {stderr}")
        return []
    rendered: List[Path] = []
    for line in (result.stdout or "").splitlines():
        candidate = Path(line.strip())
        if candidate.exists():
            rendered.append(candidate)
    return rendered


def _active_runs(counts: List[int], threshold: int, max_gap: int) -> List[Tuple[int, int]]:
    runs: List[Tuple[int, int]] = []
    start = -1
    last_active = -1
    for idx, value in enumerate(counts):
        if value >= threshold:
            if start < 0:
                start = idx
            last_active = idx
        elif start >= 0 and idx - last_active > max_gap:
            runs.append((start, last_active + 1))
            start = -1
            last_active = -1
    if start >= 0 and last_active >= start:
        runs.append((start, last_active + 1))
    return runs


def _row_dark_stats(mask, left: int, right: int, y: int) -> Tuple[int, int]:
    dark = 0
    longest_run = 0
    current_run = 0
    for x in range(left, right):
        if mask.getpixel((x, y)):
            dark += 1
            current_run += 1
            if current_run > longest_run:
                longest_run = current_run
        else:
            current_run = 0
    return dark, longest_run


def _col_dark_stats(mask, top: int, bottom: int, x: int) -> Tuple[int, int]:
    dark = 0
    longest_run = 0
    current_run = 0
    for y in range(top, bottom):
        if mask.getpixel((x, y)):
            dark += 1
            current_run += 1
            if current_run > longest_run:
                longest_run = current_run
        else:
            current_run = 0
    return dark, longest_run


def _is_text_like_row(mask, left: int, right: int, y: int) -> bool:
    width = max(1, right - left)
    dark, longest_run = _row_dark_stats(mask, left, right, y)
    dark_ratio = dark / width
    longest_ratio = longest_run / width
    return 0.015 <= dark_ratio <= 0.24 and longest_ratio <= 0.22


def _is_text_like_col(mask, top: int, bottom: int, x: int) -> bool:
    height = max(1, bottom - top)
    dark, longest_run = _col_dark_stats(mask, top, bottom, x)
    dark_ratio = dark / height
    longest_ratio = longest_run / height
    return 0.02 <= dark_ratio <= 0.28 and longest_ratio <= 0.3


def _trim_text_bands(mask, left: int, top: int, right: int, bottom: int) -> Tuple[int, int, int, int]:
    width = max(1, right - left)
    height = max(1, bottom - top)
    min_trim_rows = max(4, int(height * 0.015))
    max_trim_rows = max(min_trim_rows, int(height * 0.18))
    min_trim_cols = max(3, int(width * 0.012))
    max_trim_cols = max(min_trim_cols, int(width * 0.1))

    top_cursor = top
    streak = 0
    while top_cursor < bottom and top_cursor - top < max_trim_rows:
        if _is_text_like_row(mask, left, right, top_cursor):
            streak += 1
            top_cursor += 1
            continue
        if streak >= min_trim_rows:
            break
        streak = 0
        break
    if streak >= min_trim_rows:
        top = min(bottom - 1, top_cursor)

    bottom_cursor = bottom - 1
    streak = 0
    while bottom_cursor >= top and bottom - 1 - bottom_cursor < max_trim_rows:
        if _is_text_like_row(mask, left, right, bottom_cursor):
            streak += 1
            bottom_cursor -= 1
            continue
        if streak >= min_trim_rows:
            break
        streak = 0
        break
    if streak >= min_trim_rows:
        bottom = max(top + 1, bottom_cursor + 1)

    left_cursor = left
    streak = 0
    while left_cursor < right and left_cursor - left < max_trim_cols:
        if _is_text_like_col(mask, top, bottom, left_cursor):
            streak += 1
            left_cursor += 1
            continue
        if streak >= min_trim_cols:
            break
        streak = 0
        break
    if streak >= min_trim_cols:
        left = min(right - 1, left_cursor)

    right_cursor = right - 1
    streak = 0
    while right_cursor >= left and right - 1 - right_cursor < max_trim_cols:
        if _is_text_like_col(mask, top, bottom, right_cursor):
            streak += 1
            right_cursor -= 1
            continue
        if streak >= min_trim_cols:
            break
        streak = 0
        break
    if streak >= min_trim_cols:
        right = max(left + 1, right_cursor + 1)

    return left, top, right, bottom


def crop_rendered_pdf_page_to_main_figure(path: Path) -> bool:
    try:
        with PILImage.open(str(path)) as img:
            gray = img.convert("L")
            mask = gray.point(lambda px: 255 if px < 245 else 0)
            full_bbox = mask.getbbox()
            if not full_bbox:
                return False
            left, top, right, bottom = full_bbox
            crop_w = max(1, right - left)
            crop_h = max(1, bottom - top)
            row_counts = []
            for y in range(top, bottom):
                dark = 0
                for x in range(left, right):
                    if mask.getpixel((x, y)):
                        dark += 1
                row_counts.append(dark)
            row_threshold = max(16, int(crop_w * 0.035))
            row_runs = _active_runs(row_counts, row_threshold, max(6, crop_h // 100))
            chosen_top = top
            chosen_bottom = bottom
            if row_runs:
                best_run = max(
                    row_runs,
                    key=lambda run: (run[1] - run[0]) * sum(row_counts[run[0]:run[1]]),
                )
                run_h = best_run[1] - best_run[0]
                if run_h >= int(crop_h * 0.18):
                    chosen_top = top + best_run[0]
                    chosen_bottom = top + best_run[1]
            col_counts = []
            for x in range(left, right):
                dark = 0
                for y in range(chosen_top, chosen_bottom):
                    if mask.getpixel((x, y)):
                        dark += 1
                col_counts.append(dark)
            sel_h = max(1, chosen_bottom - chosen_top)
            col_threshold = max(16, int(sel_h * 0.03))
            col_runs = _active_runs(col_counts, col_threshold, max(6, crop_w // 100))
            chosen_left = left
            chosen_right = right
            if col_runs:
                best_col_run = max(
                    col_runs,
                    key=lambda run: (run[1] - run[0]) * sum(col_counts[run[0]:run[1]]),
                )
                run_w = best_col_run[1] - best_col_run[0]
                if run_w >= int(crop_w * 0.18):
                    chosen_left = left + best_col_run[0]
                    chosen_right = left + best_col_run[1]
            pad_x = max(8, int((chosen_right - chosen_left) * 0.03))
            pad_y = max(8, int((chosen_bottom - chosen_top) * 0.04))
            chosen_left = max(0, chosen_left - pad_x)
            chosen_top = max(0, chosen_top - pad_y)
            chosen_right = min(img.width, chosen_right + pad_x)
            chosen_bottom = min(img.height, chosen_bottom + pad_y)
            chosen_left, chosen_top, chosen_right, chosen_bottom = _trim_text_bands(
                mask,
                chosen_left,
                chosen_top,
                chosen_right,
                chosen_bottom,
            )
            new_w = max(1, chosen_right - chosen_left)
            new_h = max(1, chosen_bottom - chosen_top)
            old_area = crop_w * crop_h
            new_area = new_w * new_h
            if new_area >= old_area * 0.95:
                return False
            if new_w < 180 or new_h < 180:
                return False
            cropped = img.crop((chosen_left, chosen_top, chosen_right, chosen_bottom))
            cropped.save(str(path))
            return True
    except Exception:
        return False
    return False


def detect_rendered_pdf_local_regions(path: Path, max_variants: int = 3) -> List[Path]:
    variants: List[Path] = []
    try:
        with PILImage.open(str(path)) as img:
            width, height = img.size
            if width < 340 or height < 340:
                return variants
            gray = img.convert("L")
            mask = gray.point(lambda px: 255 if px < 238 else 0)
            cell = max(10, min(18, max(width, height) // 70))
            cols = max(1, width // cell)
            rows = max(1, height // cell)
            active = [[False for _ in range(cols)] for _ in range(rows)]
            for row in range(rows):
                for col in range(cols):
                    left = col * cell
                    top = row * cell
                    right = min(width, left + cell)
                    bottom = min(height, top + cell)
                    dark = 0
                    for y in range(top, bottom):
                        for x in range(left, right):
                            if mask.getpixel((x, y)):
                                dark += 1
                    area = max(1, (right - left) * (bottom - top))
                    if dark / area >= 0.08:
                        active[row][col] = True
            visited = [[False for _ in range(cols)] for _ in range(rows)]
            components: List[Tuple[int, int, int, int, int]] = []
            for row in range(rows):
                for col in range(cols):
                    if not active[row][col] or visited[row][col]:
                        continue
                    stack = [(row, col)]
                    visited[row][col] = True
                    min_r = max_r = row
                    min_c = max_c = col
                    count = 0
                    while stack:
                        cur_r, cur_c = stack.pop()
                        count += 1
                        min_r = min(min_r, cur_r)
                        max_r = max(max_r, cur_r)
                        min_c = min(min_c, cur_c)
                        max_c = max(max_c, cur_c)
                        for next_r, next_c in (
                            (cur_r - 1, cur_c),
                            (cur_r + 1, cur_c),
                            (cur_r, cur_c - 1),
                            (cur_r, cur_c + 1),
                        ):
                            if 0 <= next_r < rows and 0 <= next_c < cols and active[next_r][next_c] and not visited[next_r][next_c]:
                                visited[next_r][next_c] = True
                                stack.append((next_r, next_c))
                    components.append((min_r, min_c, max_r, max_c, count))

            scored_boxes: List[Tuple[float, Tuple[int, int, int, int]]] = []
            for min_r, min_c, max_r, max_c, count in components:
                left = max(0, min_c * cell - cell)
                top = max(0, min_r * cell - cell)
                right = min(width, (max_c + 1) * cell + cell)
                bottom = min(height, (max_r + 1) * cell + cell)
                box_w = max(1, right - left)
                box_h = max(1, bottom - top)
                if box_w < 220 or box_h < 220:
                    continue
                box_area = box_w * box_h
                if box_area < 110_000:
                    continue
                if box_area > int(width * height * 0.88):
                    continue
                density = count / max(1, (max_r - min_r + 1) * (max_c - min_c + 1))
                score = box_area * (0.7 + 0.3 * density)
                scored_boxes.append((score, (left, top, right, bottom)))

            scored_boxes.sort(key=lambda item: item[0], reverse=True)
            kept_boxes: List[Tuple[int, int, int, int]] = []
            for _, box in scored_boxes:
                left, top, right, bottom = box
                overlap = False
                for prev_left, prev_top, prev_right, prev_bottom in kept_boxes:
                    inter_left = max(left, prev_left)
                    inter_top = max(top, prev_top)
                    inter_right = min(right, prev_right)
                    inter_bottom = min(bottom, prev_bottom)
                    inter_w = max(0, inter_right - inter_left)
                    inter_h = max(0, inter_bottom - inter_top)
                    inter_area = inter_w * inter_h
                    if inter_area >= 0.6 * min((right - left) * (bottom - top), (prev_right - prev_left) * (prev_bottom - prev_top)):
                        overlap = True
                        break
                if overlap:
                    continue
                kept_boxes.append(box)
                if len(kept_boxes) >= max_variants:
                    break

            for idx, (left, top, right, bottom) in enumerate(kept_boxes, start=1):
                dst = path.with_name(f"{path.stem}_region{idx}{path.suffix}")
                img.crop((left, top, right, bottom)).save(str(dst))
                crop_rendered_pdf_page_to_main_figure(dst)
                variants.append(dst)
    except Exception:
        return []
    return variants


def infer_image_source_kind(path: Path) -> str:
    lower = str(path).replace("\\", "/").lower()
    if "/images/ppt_extracted/papers/" in lower:
        return "paper_pdf_extract"
    if "/images/ppt_extracted/" in lower:
        return "reference_ppt_extract"
    if "/images/web/" in lower:
        return "web"
    if "/images/canvas/" in lower:
        return "self_drawn_canvas"
    if "/images/generated/" in lower:
        return "generated"
    return "local_dir"


def estimate_image_quality_score(path: Path) -> float:
    score = 0.0
    try:
        size_bytes = path.stat().st_size
    except Exception:
        size_bytes = 0
    if size_bytes >= 20_000:
        score += 0.08
    if size_bytes >= 80_000:
        score += 0.08
    try:
        with PILImage.open(str(path)) as img:
            width, height = img.size
            area = width * height
            if width >= 320 and height >= 220:
                score += 0.08
            if area >= 220_000:
                score += 0.08
            if area >= 700_000:
                score += 0.08
            ratio = max(width / max(1, height), height / max(1, width))
            if ratio <= 3.2:
                score += 0.05
            colors = img.convert("RGB").getcolors(maxcolors=128)
            if colors is None:
                score += 0.08
            elif len(colors) >= 8:
                score += 0.05
    except Exception:
        pass
    return min(0.35, score)


def extract_images_from_papers(paper_paths: List[Path], output_dir: Path, max_images_per_paper: int = 80) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    extracted: List[Path] = []
    seen_hashes: set[str] = set()
    try:
        from pypdf import PdfReader
    except Exception as exc:
        print(f"[PDF-IMAGE] pypdf unavailable, skip paper-image extraction: {exc}")
        return extracted

    for paper_path in paper_paths:
        if paper_path.suffix.lower() != ".pdf":
            continue
        copied = 0
        render_fallback_pages: List[int] = []
        render_page_text: Dict[int, str] = {}
        try:
            reader = PdfReader(str(paper_path))
        except Exception as exc:
            print(f"[PDF-IMAGE] Failed to open paper for image extraction: {paper_path} error={exc}")
            continue
        for page_idx, page in enumerate(reader.pages, start=1):
            images = getattr(page, "images", None) or []
            page_text = ""
            try:
                page_text = str(page.extract_text() or "")
            except Exception:
                page_text = ""
            form_xobject_count = count_form_xobjects(page)
            for img_idx, image_file in enumerate(images, start=1):
                payload = getattr(image_file, "data", b"") or b""
                name = str(getattr(image_file, "name", "") or f"img_{page_idx}_{img_idx}.bin")
                suffix = Path(name).suffix.lower() or ".png"
                if suffix not in {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}:
                    suffix = ".png"
                if not payload:
                    continue
                digest = hashlib.sha1(payload).hexdigest()
                if digest in seen_hashes:
                    continue
                seen_hashes.add(digest)
                stem = safe_stem(f"{paper_path.stem}_p{page_idx}_{Path(name).stem}")
                dst = output_dir / f"{stem}_{digest[:10]}{suffix}"
                dst.write_bytes(payload)
                reject_reason = extracted_image_filter_reason(dst)
                if reject_reason:
                    dst.unlink(missing_ok=True)
                    continue
                extracted.append(dst)
                copied += 1
                if copied >= max_images_per_paper:
                    break
            if should_render_pdf_page_fallback(page_text, len(images), form_xobject_count):
                render_fallback_pages.append(page_idx)
                render_page_text[page_idx] = page_text
            if copied >= max_images_per_paper:
                break
        if copied < max_images_per_paper and render_fallback_pages:
            budget = max_images_per_paper - copied
            render_output_dir = output_dir / "rendered_pages"
            rendered_pages = render_pdf_pages_with_powershell(paper_path, render_fallback_pages[:budget], render_output_dir)
            for page_png in rendered_pages:
                crop_rendered_pdf_page_to_main_figure(page_png)
                page_match = re.search(r"_page(\d+)_render$", page_png.stem, flags=re.IGNORECASE)
                page_no = int(page_match.group(1)) if page_match else 0
                page_text = render_page_text.get(page_no, "")
                lower_text = page_text.lower()
                figure_id = ""
                figure_match = re.search(r"\b(fig(?:ure)?|table|tab)\s*\.?\s*([0-9]{1,3}[a-z]?)\b", lower_text)
                if figure_match:
                    prefix = figure_match.group(1).lower()
                    prefix = "table" if prefix.startswith("tab") else "figure"
                    figure_id = f"{prefix} {figure_match.group(2).lower()}"
                figure_type = "table_screenshot" if "table " in lower_text else "experiment_figure"
                keywords = normalize_keywords(tokenize_text(page_text))
                sidecar_payload = {
                    "caption": f"Rendered figure region from page {page_no}" if page_no else f"Rendered figure region from {paper_path.stem}",
                    "ocr_text": "",
                    "figure_type": figure_type,
                    "source_paper": paper_path.name,
                    "source_section": "Experiments" if any(k in lower_text for k in ("experiment", "evaluation", "result", "benchmark", "ablation", "qps", "recall", "latency")) else "",
                    "figure_id": figure_id,
                    "keywords": keywords,
                    "source_kind": "paper_pdf_extract",
                    "quality_score": 0.0,
                }
                region_paths: List[Path] = []
                if copied + 1 < max_images_per_paper:
                    region_paths = detect_rendered_pdf_local_regions(
                        page_png,
                        max_variants=min(3, max_images_per_paper - copied - 1),
                    )
                candidate_paths = [page_png]
                try:
                    with PILImage.open(str(page_png)) as base_img:
                        base_width, base_height = base_img.size
                    if region_paths:
                        candidate_paths = region_paths
                    elif base_height >= int(base_width * 1.9):
                        candidate_paths = []
                    else:
                        candidate_paths = [page_png]
                except Exception:
                    candidate_paths = region_paths or [page_png]
                variant_captions = {
                    "region1": "Detected figure region 1",
                    "region2": "Detected figure region 2",
                    "region3": "Detected figure region 3",
                }
                for candidate_path in candidate_paths:
                    reject_reason = extracted_image_filter_reason(candidate_path, figure_type)
                    if reject_reason:
                        candidate_path.unlink(missing_ok=True)
                        continue
                    digest = hashlib.sha1(candidate_path.read_bytes()).hexdigest()
                    if digest in seen_hashes:
                        candidate_path.unlink(missing_ok=True)
                        continue
                    seen_hashes.add(digest)
                    sidecar_variant = dict(sidecar_payload)
                    stem_lower = candidate_path.stem.lower()
                    for key, label in variant_captions.items():
                        if stem_lower.endswith(f"_{key}"):
                            sidecar_variant["caption"] = f"{label} from page {page_no}" if page_no else f"{label} from {paper_path.stem}"
                            break
                    quality_score = estimate_image_quality_score(candidate_path)
                    try:
                        with PILImage.open(str(candidate_path)) as candidate_img:
                            width, height = candidate_img.size
                        if candidate_path == page_png and height >= int(width * 2.1):
                            quality_score = max(0.0, quality_score - 0.08)
                    except Exception:
                        pass
                    sidecar_variant["quality_score"] = quality_score
                    image_sidecar_path(candidate_path).write_text(
                        json.dumps(sidecar_variant, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    extracted.append(candidate_path)
                    copied += 1
                    if copied >= max_images_per_paper:
                        break
                if copied >= max_images_per_paper:
                    break
    return extracted


def discover_reference_ppts(cli_ppts: List[str], paper_paths: List[Path]) -> List[Path]:
    discovered: List[Path] = []
    if cli_ppts:
        for item in cli_ppts:
            p = Path(item).expanduser().resolve()
            if not p.exists():
                raise FileNotFoundError(f"Reference PPT not found: {p}")
            if p.suffix.lower() != ".pptx":
                raise ValueError(f"Only .pptx is supported for reference PPT extraction: {p}")
            discovered.append(p)
        return discovered
    return discovered


def extract_images_from_ppts(ppt_paths: List[Path], output_dir: Path, max_images_per_ppt: int = 80) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    allowed = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}
    extracted: List[Path] = []
    seen_hashes: set[str] = set()
    for ppt_path in ppt_paths:
        copied = 0
        try:
            with zipfile.ZipFile(str(ppt_path), "r") as zf:
                for member in [n for n in zf.namelist() if n.startswith("ppt/media/")]:
                    suffix = Path(member).suffix.lower()
                    if suffix not in allowed:
                        continue
                    payload = zf.read(member)
                    if not payload:
                        continue
                    digest = hashlib.sha1(payload).hexdigest()
                    if digest in seen_hashes:
                        continue
                    seen_hashes.add(digest)
                    stem = safe_stem(f"{ppt_path.stem}_{Path(member).stem}")
                    dst = output_dir / f"{stem}_{digest[:10]}{suffix}"
                    dst.write_bytes(payload)
                    reject_reason = extracted_image_filter_reason(dst)
                    if reject_reason:
                        dst.unlink(missing_ok=True)
                        continue
                    extracted.append(dst)
                    copied += 1
                    if copied >= max_images_per_ppt:
                        break
        except zipfile.BadZipFile:
            print(f"[PPT-IMAGE] Skip invalid pptx zip container: {ppt_path}")
        except Exception as exc:
            print(f"[PPT-IMAGE] Failed to extract images from {ppt_path}: {exc}")
    return extracted


def collect_candidate_images(
    images_dir: Optional[Path],
    paper_paths: List[Path],
    reference_ppts: List[Path],
    extracted_dir: Path,
    papers: List[PaperDoc],
) -> Tuple[List[ImageAsset], str]:
    images: List[ImageAsset] = []
    sources: List[str] = []
    paper_image_paths = extract_images_from_papers(paper_paths, extracted_dir / "papers")
    if paper_image_paths:
        papers_index = prepare_paper_index(papers)
        images.extend(build_image_asset(p, papers_index) for p in paper_image_paths)
        sources.append(f"paper_pdfs={len(paper_paths)}")
    if images_dir is not None and images_dir.exists():
        local_images = collect_images(images_dir, papers)
        if local_images:
            images.extend(local_images)
            sources.append(f"images_dir={images_dir}")
    if reference_ppts:
        extracted_paths = extract_images_from_ppts(reference_ppts, extracted_dir)
        if extracted_paths:
            papers_index = prepare_paper_index(papers)
            images.extend(build_image_asset(p, papers_index) for p in extracted_paths)
            sources.append(f"reference_ppts={len(reference_ppts)}")
    deduped: List[ImageAsset] = []
    seen_paths: set[str] = set()
    for asset in images:
        key = str(asset.path.resolve()).lower()
        if key in seen_paths:
            continue
        seen_paths.add(key)
        deduped.append(asset)
    return deduped, "; ".join(sources) if sources else "none"


def build_current_paper_aliases(papers: List[PaperDoc]) -> set[str]:
    aliases: set[str] = set()
    for paper in papers:
        name = str(paper.path.name).strip().lower()
        stem = str(paper.path.stem).strip().lower()
        if name:
            aliases.add(name)
        if stem:
            aliases.add(stem)
        for tok in tokenize_text(stem):
            if len(tok) >= 4:
                aliases.add(tok)
    return aliases


def asset_is_current_paper_aligned(asset: ImageAsset, paper_aliases: set[str]) -> bool:
    if asset.source_kind != "local_dir":
        return True
    haystacks = [
        str(asset.source_paper or "").strip().lower(),
        str(asset.path.stem or "").strip().lower(),
        str(asset.caption or "").strip().lower(),
    ]
    for alias in paper_aliases:
        if not alias:
            continue
        if any(text == alias or alias in text for text in haystacks if text):
            return True
    return False


def filter_images_for_current_papers(images: List[ImageAsset], papers: List[PaperDoc]) -> Tuple[List[ImageAsset], int]:
    paper_aliases = build_current_paper_aliases(papers)
    has_pdf_images = any(img.source_kind == "paper_pdf_extract" for img in images)
    if not has_pdf_images:
        return images, 0
    kept: List[ImageAsset] = []
    dropped = 0
    for asset in images:
        if asset_is_current_paper_aligned(asset, paper_aliases):
            kept.append(asset)
        else:
            dropped += 1
    return kept, dropped


def safe_stem(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip())
    return s[:80].strip("_") or "query"


def derive_web_image_queries(title: str, papers: List[PaperDoc], max_queries: int = 12) -> List[str]:
    en_stop = {
        "the", "and", "for", "with", "from", "that", "this", "into", "using", "based", "towards", "over",
        "under", "between", "paper", "approach", "method", "methods", "results", "result", "evaluation",
        "experiment", "experiments", "analysis", "system", "model", "models", "data", "table", "figure",
        "proposed", "our", "their", "its", "are", "is", "was", "were", "be", "to", "of", "in", "on", "by",
        "a", "an", "as", "at", "or", "it", "we", "can", "may", "also", "than", "such",
    }
    zh_stop = {
        "我们", "本文", "方法", "系统", "模型", "实验", "结果", "分析", "研究", "一种", "进行", "可以",
        "以及", "相关", "通过", "对于", "基于", "问题", "性能", "算法", "数据", "表示", "使用", "比较",
        "提出", "工作", "具有", "不同", "模块", "结构", "实现", "如图",
    }

    seed_queries: List[str] = []
    if str(title).strip():
        seed_queries.append(str(title).strip())
    for p in papers:
        stem = str(p.path.stem).strip()
        if stem:
            seed_queries.append(stem)

    text_pool = " ".join([(p.text or "")[:20000] for p in papers])
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}|[\u4e00-\u9fff]{2,8}", text_pool)
    normalized: List[str] = []
    for t in tokens:
        tok = t.strip().lower()
        if not tok:
            continue
        if re.fullmatch(r"\d+", tok):
            continue
        if tok in en_stop or tok in zh_stop:
            continue
        normalized.append(tok)

    top_terms = [w for w, _ in Counter(normalized).most_common(24)]
    queries = list(seed_queries)
    for term in top_terms:
        queries.append(term)
        if papers:
            queries.append(f"{papers[0].path.stem} {term}")

    # de-duplicate while preserving order
    deduped: List[str] = []
    seen = set()
    for q in queries:
        s = str(q).strip()
        if not s:
            continue
        key = s.lower()
        if key in seen:
            continue
        seen.add(key)
        deduped.append(s)
        if len(deduped) >= max_queries:
            break
    return deduped


def fetch_wikimedia_images(queries: List[str], output_dir: Path, max_images: int = 24, timeout_sec: int = 12) -> List[ImageAsset]:
    output_dir.mkdir(parents=True, exist_ok=True)
    allowed = {".png", ".jpg", ".jpeg", ".webp"}
    downloaded: List[Path] = []
    seen_urls = set()

    for q in [x.strip() for x in queries if str(x).strip()]:
        if len(downloaded) >= max_images:
            break
        api = (
            "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search"
            f"&gsrsearch={quote_plus(q)}&gsrlimit=10&gsrnamespace=6&prop=imageinfo&iiprop=url"
        )
        try:
            res = requests.get(api, timeout=timeout_sec)
            res.raise_for_status()
            data = res.json()
        except Exception:
            continue

        pages = (data.get("query") or {}).get("pages") or {}
        for page in pages.values():
            if len(downloaded) >= max_images:
                break
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            url = str(infos[0].get("url", "")).strip()
            if not url or url in seen_urls:
                continue
            ext = Path(url.split("?")[0]).suffix.lower()
            if ext not in allowed:
                continue
            seen_urls.add(url)
            stem = safe_stem(f"{q}_{page.get('title','image')}")
            dst = output_dir / f"{stem}{ext}"
            if dst.exists():
                downloaded.append(dst)
                continue
            temp_path: Path | None = None
            try:
                with requests.get(url, timeout=timeout_sec, stream=True) as r:
                    r.raise_for_status()
                    with tempfile.NamedTemporaryFile(delete=False, dir=str(output_dir), suffix=ext) as tmp:
                        for chunk in r.iter_content(chunk_size=8192):
                            if chunk:
                                tmp.write(chunk)
                        temp_path = Path(tmp.name)
                shutil.move(str(temp_path), str(dst))
                downloaded.append(dst)
            except Exception:
                try:
                    if temp_path and temp_path.exists():
                        temp_path.unlink(missing_ok=True)
                except Exception:
                    pass

    assets: List[ImageAsset] = []
    for p in downloaded:
        assets.append(build_image_asset(p, []))
    return assets


def fetch_bing_images(queries: List[str], output_dir: Path, max_images: int = 24, timeout_sec: int = 12) -> List[ImageAsset]:
    output_dir.mkdir(parents=True, exist_ok=True)
    downloaded: List[Path] = []
    seen_urls = set()
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0.0.0 Safari/537.36"
        )
    }
    url_patterns = [
        r'"murl":"(https?://[^"]+)"',
        r"murl\\u0022:\\u0022(https?:\\/\\/[^\\]+)",
        r"murl&quot;:&quot;(https?://[^&]+)",
    ]

    for q in [x.strip() for x in queries if str(x).strip()]:
        if len(downloaded) >= max_images:
            break
        search_url = f"https://www.bing.com/images/search?q={quote_plus(q)}&form=HDRSC2&first=1"
        try:
            res = requests.get(search_url, timeout=timeout_sec, headers=headers)
            res.raise_for_status()
            body = str(res.text or "")
        except Exception:
            continue

        candidates: List[str] = []
        for pattern in url_patterns:
            candidates.extend(re.findall(pattern, body, flags=re.IGNORECASE))
        cleaned_urls: List[str] = []
        for raw in candidates:
            u = html.unescape(str(raw).replace("\\/", "/").strip())
            if u.startswith("http://") or u.startswith("https://"):
                cleaned_urls.append(u)

        for url in cleaned_urls:
            if len(downloaded) >= max_images:
                break
            if url in seen_urls:
                continue
            seen_urls.add(url)

            ext = Path(url.split("?")[0]).suffix.lower()
            if ext not in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}:
                ext = ".jpg"
            stem = safe_stem(f"bing_{q}_{len(downloaded) + 1}")
            dst = output_dir / f"{stem}{ext}"
            if dst.exists():
                downloaded.append(dst)
                continue
            try:
                with requests.get(url, timeout=timeout_sec, stream=True, headers=headers) as r:
                    r.raise_for_status()
                    with tempfile.NamedTemporaryFile(delete=False) as tmp:
                        for chunk in r.iter_content(chunk_size=8192):
                            if chunk:
                                tmp.write(chunk)
                        temp_path = Path(tmp.name)
                shutil.move(str(temp_path), str(dst))
                downloaded.append(dst)
            except Exception:
                try:
                    if "temp_path" in locals() and Path(temp_path).exists():
                        Path(temp_path).unlink(missing_ok=True)
                except Exception:
                    pass

    assets: List[ImageAsset] = []
    for p in downloaded:
        assets.append(build_image_asset(p, []))
    return assets


def fetch_web_images_prefer_bing(queries: List[str], output_dir: Path, max_images: int = 24, timeout_sec: int = 12) -> List[ImageAsset]:
    if max_images <= 0:
        return []
    bing_dir = output_dir / "bing"
    wikimedia_dir = output_dir / "wikimedia"
    bing_assets = fetch_bing_images(queries, bing_dir, max_images=max_images, timeout_sec=timeout_sec)
    if len(bing_assets) >= max_images:
        return bing_assets
    remain = max_images - len(bing_assets)
    wiki_assets = fetch_wikimedia_images(queries, wikimedia_dir, max_images=remain, timeout_sec=timeout_sec)
    return bing_assets + wiki_assets


def choose_provider(cli_provider: str = "") -> str:
    providers = ["gemini", "deepseek", "kimi"]
    normalized = str(cli_provider or "").strip().lower()
    if normalized in providers:
        print(f"[MODEL] Provider selected from CLI: {normalized}")
        return normalized
    if not is_interactive_session():
        print("[MODEL] Non-interactive mode: default provider kimi")
        return "kimi"

    print("[MODEL] Choose provider:")
    for i, name in enumerate(providers, start=1):
        print(f"  {i}. {name}")
    while True:
        try:
            choose = input("Select provider by number/name (default: kimi): ").strip().lower()
        except EOFError:
            print("[MODEL] EOF on input; default provider kimi")
            return "kimi"
        if not choose:
            return "kimi"
        if choose.isdigit():
            idx = int(choose) - 1
            if 0 <= idx < len(providers):
                return providers[idx]
        if choose in providers:
            return choose
        print("[MODEL] Invalid selection. Try again.")


def choose_model(provider: str, cli_model: str = "", available_models: List[str] | None = None) -> str:
    models = available_models if available_models else PROVIDER_SPECS[provider]["models"]
    normalized = str(cli_model or "").strip()
    if normalized:
        print(f"[MODEL] Model selected from CLI: {normalized}")
        return normalized
    if not is_interactive_session():
        print(f"[MODEL] Non-interactive mode: auto-select model {models[0]}")
        return models[0]

    source_text = "provider endpoint /models" if available_models else "official docs list"
    print(f"[MODEL] Available {provider} models (from {source_text}):")
    for i, name in enumerate(models, start=1):
        print(f"  {i}. {name}")
    while True:
        try:
            choose = input(f"Select {provider} model by number/name (default: {models[0]}): ").strip()
        except EOFError:
            print(f"[MODEL] EOF on input; auto-select model {models[0]}")
            return models[0]
        if not choose:
            return models[0]
        if choose.isdigit():
            idx = int(choose) - 1
            if 0 <= idx < len(models):
                return models[idx]
        if choose in models:
            return choose
        alias_hit = MODEL_ALIASES.get(provider, {}).get(choose)
        if alias_hit:
            print(f"[MODEL] Alias mapped: {choose} -> {alias_hit}")
            return alias_hit
        print("[MODEL] Invalid model selection. Try again.")


def fetch_available_models(api_key: str, base_url: str) -> List[str]:
    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        models = client.models.list()
        ids = sorted({m.id for m in models.data if getattr(m, "id", None)})
        return ids
    except Exception as e:
        msg = str(e).lower()
        if "timed out" in msg or "timeout" in msg:
            print(
                "[MODEL] Could not fetch /models due to timeout. "
                "This is usually network/upstream latency, not necessarily base_url misconfiguration."
            )
        else:
            print(f"[MODEL] Could not fetch available models from provider endpoint: {e}")
        return []


def ensure_model_access(
    provider: str,
    selected_model: str,
    api_key: str,
    base_url: str,
    available_models: List[str] | None = None,
) -> str:
    available = available_models if available_models is not None else fetch_available_models(api_key, base_url)
    if not available:
        return MODEL_ALIASES.get(provider, {}).get(selected_model, selected_model)
    # If user already picked a model returned by /models, keep it as-is.
    if selected_model in available:
        return selected_model
    # If user entered a legacy alias, try mapping to an available official model.
    alias_mapped = MODEL_ALIASES.get(provider, {}).get(selected_model, selected_model)
    if alias_mapped in available:
        if alias_mapped != selected_model:
            print(f"[MODEL] Alias mapped for availability check: {selected_model} -> {alias_mapped}")
        return alias_mapped

    print(f"[MODEL] Selected model is unavailable for this key: {selected_model}")
    official = PROVIDER_SPECS[provider]["models"]
    provider_available = [m for m in official if m in available]
    if not provider_available:
        provider_available = [m for m in available if provider in m.lower()] or available

    print("[MODEL] Please choose an available model for the current key:")
    for i, m in enumerate(provider_available, start=1):
        print(f"  {i}. {m}")
    if not is_interactive_session():
        print(f"[MODEL] Non-interactive mode: auto-select available model {provider_available[0]}")
        return provider_available[0]
    while True:
        try:
            choose = input(f"Select available model by number/name (default: {provider_available[0]}): ").strip()
        except EOFError:
            print(f"[MODEL] EOF on input; auto-select available model {provider_available[0]}")
            return provider_available[0]
        if not choose:
            return provider_available[0]
        if choose.isdigit():
            idx = int(choose) - 1
            if 0 <= idx < len(provider_available):
                return provider_available[idx]
        if choose in provider_available:
            return choose
        print("[MODEL] Invalid selection. Try again.")


def choose_kimi_thinking_mode(provider: str, model: str, cli_mode: str = "auto") -> bool:
    normalized = str(cli_mode or "auto").strip().lower()
    if provider != "kimi" or str(model).strip() != "kimi-k2.5":
        return False
    if normalized == "on":
        print("[MODEL] Kimi thinking mode forced ON by CLI.")
        return True
    if normalized == "off":
        print("[MODEL] Kimi thinking mode forced OFF by CLI.")
        return False
    if not is_interactive_session():
        print("[MODEL] Non-interactive mode: Kimi thinking OFF")
        return False

    while True:
        try:
            choose = input("Enable thinking for kimi-k2.5? [y/N]: ").strip().lower()
        except EOFError:
            print("[MODEL] EOF on input; Kimi thinking OFF")
            return False
        if not choose or choose in {"n", "no"}:
            return False
        if choose in {"y", "yes"}:
            return True
        print("[MODEL] Invalid selection. Please input y or n.")


def get_api_key(cli_key: str, provider: str) -> str:
    cli_key = str(cli_key or "").strip()
    if cli_key:
        print("[AUTH] Use API key from CLI: --api-key")
        return cli_key

    preferred_order = [
        "MOONSHOT_API_KEY",
        "MOONSHOTAPIKEY",
        "KIMIAPIKEY",
        "KIMI_API_KEY",
        "DEEPSEEK_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "OPENAI_API_KEY",
    ]
    candidates: List[Tuple[str, str]] = []
    env_hint = PROVIDER_SPECS.get(provider, {}).get("env_hint", [])
    for name, value in os.environ.items():
        v = str(value or "").strip()
        if not v:
            continue
        if re.search(r"API[_-]?KEY", name, flags=re.IGNORECASE):
            candidates.append((name, v))
    prioritized: List[Tuple[str, str]] = []
    others: List[Tuple[str, str]] = []
    for item in candidates:
        upper = item[0].upper()
        if any(h in upper for h in env_hint):
            prioritized.append(item)
        else:
            others.append(item)
    rank = {k: i for i, k in enumerate(preferred_order)}
    prioritized.sort(key=lambda x: (rank.get(x[0].upper(), 10_000), x[0]))
    others.sort(key=lambda x: (rank.get(x[0].upper(), 10_000), x[0]))
    candidates = prioritized + others
    if candidates:
        if len(prioritized) == 1:
            name, value = prioritized[0]
            print(f"[AUTH] Auto-select provider-matching API key from environment: {name}")
            return value
        print("[AUTH] Available API key env vars:")
        for i, (name, _v) in enumerate(candidates, start=1):
            print(f"  {i}. {name}")
        if not is_interactive_session():
            name, value = candidates[0]
            print(f"[AUTH] Non-interactive mode: auto-select environment API key {name}")
            return value
        try:
            choose = input("Select env API key by number (press Enter to skip): ").strip()
        except EOFError:
            name, value = candidates[0]
            print(f"[AUTH] EOF on input; auto-select environment API key {name}")
            return value
        if choose:
            if choose.isdigit():
                idx = int(choose) - 1
                if 0 <= idx < len(candidates):
                    name, value = candidates[idx]
                    print(f"[AUTH] Use API key from environment: {name}")
                    return value
            print("[AUTH] Invalid selection; continue to manual input.")

    entered = input("Please enter API Key (press Enter to use --api-key fallback): ").strip() if is_interactive_session() else ""
    if not entered:
        if cli_key:
            print("[AUTH] Use API key from CLI fallback: --api-key")
            return cli_key
        raise ValueError(
            "API key is required. Choose one from environment list, or input manually, or pass --api-key."
        )
    return entered


def distribute_counts(total_slides: int) -> Dict[str, int]:
    if total_slides < 27:
        raise ValueError("--total-slides must be >= 27")
    content = total_slides - 1 - len(MODULES)
    base = {"A": 4, "B": 7, "C": 7, "D": 4}
    extra = content - sum(base.values())
    if extra < 0:
        raise ValueError("Total slides are insufficient for required module minimums.")
    cycle = ["B", "C", "A", "D"]
    idx = 0
    while extra > 0:
        base[cycle[idx % len(cycle)]] += 1
        idx += 1
        extra -= 1
    return base


def call_llm_json(
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    max_retries: int = LLM_MAX_RETRIES,
    timeout_sec: int = LLM_REQUEST_TIMEOUT_SEC,
    thinking_enabled: bool = False,
) -> dict:
    def emit_stream_piece(text: str) -> None:
        try:
            print(text, end="", flush=True)
        except UnicodeEncodeError:
            # Windows GBK consoles may fail on some Unicode symbols from streaming output.
            safe_text = str(text).encode("unicode_escape").decode("ascii")
            print(safe_text, end="", flush=True)

    def is_kimi_endpoint(url: str) -> bool:
        return "moonshot.cn" in str(url or "").lower()

    def is_retryable_error(exc: Exception) -> bool:
        if isinstance(exc, json.JSONDecodeError):
            return True
        status = getattr(exc, "status_code", None)
        if isinstance(status, int) and (status == 429 or 500 <= status <= 599):
            return True
        msg = str(exc).lower()
        markers = [
            "504",
            "503",
            "502",
            "429",
            "10054",
            "readerror",
            "forcibly closed",
            "远程主机强迫关闭",
            "jsondecodeerror",
            "unterminated string",
            "expecting value",
            "gateway time-out",
            "gateway timeout",
            "timeout",
            "timed out",
            "rate limit",
            "connection",
            "temporarily unavailable",
            "internal server error",
        ]
        return any(m in msg for m in markers)

    def is_timeout_error(exc: Exception) -> bool:
        msg = str(exc).lower()
        return ("timeout" in msg) or ("timed out" in msg)

    def is_engine_overloaded_error(exc: Exception) -> bool:
        msg = str(exc).lower()
        markers = [
            "engine_overloaded_error",
            "engine is currently overloaded",
            "currently overloaded",
        ]
        return any(m in msg for m in markers)

    def supports_responses_api(url: str) -> bool:
        lower = str(url or "").lower()
        # Moonshot OpenAI-compatible endpoint currently does not expose /v1/responses.
        if "moonshot.cn" in lower:
            return False
        return True

    client = OpenAI(api_key=api_key, base_url=base_url)
    retries = max(1, int(max_retries))
    request_timeout = max(30, int(timeout_sec))
    last_error: Exception | None = None
    use_responses = supports_responses_api(base_url)
    stream_for_kimi = is_kimi_endpoint(base_url)
    extra_body = {"thinking": {"type": "enabled"}} if thinking_enabled else None
    max_total_attempts = retries + max(0, int(LLM_ENGINE_OVERLOADED_EXTRA_RETRIES))
    attempt = 1
    while attempt <= max_total_attempts:
        response_err: Exception | None = None
        try:
            if use_responses:
                response_kwargs = {}
                if extra_body is not None:
                    response_kwargs["extra_body"] = extra_body
                response = client.responses.create(
                    model=model,
                    input=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                    text={"format": {"type": "json_object"}},
                    timeout=request_timeout,
                    **response_kwargs,
                )
                return json.loads(response.output_text)
        except Exception as e:
            response_err = e
        try:
            chat_kwargs = {}
            if extra_body is not None:
                chat_kwargs["extra_body"] = extra_body
            if stream_for_kimi:
                stream = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                    response_format={"type": "json_object"},
                    timeout=request_timeout,
                    stream=True,
                    **chat_kwargs,
                )
                chunks: List[str] = []
                printed_stream = False
                for chunk in stream:
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta
                    piece = getattr(delta, "content", None)
                    if piece:
                        chunks.append(piece)
                        emit_stream_piece(piece)
                        printed_stream = True
                if printed_stream:
                    print()
                content = "".join(chunks).strip()
            else:
                completion = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                    response_format={"type": "json_object"},
                    timeout=request_timeout,
                    **chat_kwargs,
                )
                content = completion.choices[0].message.content if completion.choices else ""
            if not content:
                raise RuntimeError("LLM returned empty content.")
            return json.loads(content)
        except Exception as chat_err:
            last_error = chat_err
            retryable = is_retryable_error(chat_err) or (response_err is not None and is_retryable_error(response_err))
            overloaded = is_engine_overloaded_error(chat_err) or (
                response_err is not None and is_engine_overloaded_error(response_err)
            )
            can_retry_base = attempt < retries
            can_retry_overload = overloaded and attempt < max_total_attempts

            if not retryable:
                raise
            if not (can_retry_base or can_retry_overload):
                break

            if overloaded and not can_retry_base:
                overload_idx = attempt - retries + 1
                sleep_sec = min(30, LLM_RETRY_BASE_SEC * (2 ** (retries + overload_idx - 1)))
                print(
                    f"[LLM] engine overloaded; trigger extra retry {overload_idx}/{LLM_ENGINE_OVERLOADED_EXTRA_RETRIES}. "
                    f"retry in {sleep_sec}s. error={chat_err}"
                )
            else:
                sleep_sec = LLM_RETRY_BASE_SEC * (2 ** (attempt - 1))
                print(
                    f"[LLM] transient error on attempt {attempt}/{retries}; "
                    f"retry in {sleep_sec}s. error={chat_err}"
                )
            time.sleep(sleep_sec)
            attempt += 1
            continue

    # Timeout-specific fallback: one final try with extended timeout before failing hard.
    if last_error is not None and is_timeout_error(last_error):
        final_timeout = min(600, max(request_timeout + 120, request_timeout * 2))
        print(f"[LLM] timeout fallback: one final attempt with timeout={final_timeout}s.")
        try:
            try:
                final_chat_kwargs = {}
                if extra_body is not None:
                    final_chat_kwargs["extra_body"] = extra_body
                if stream_for_kimi:
                    stream = client.chat.completions.create(
                        model=model,
                        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                        response_format={"type": "json_object"},
                        timeout=final_timeout,
                        stream=True,
                        **final_chat_kwargs,
                    )
                    chunks: List[str] = []
                    printed_stream = False
                    for chunk in stream:
                        if not chunk.choices:
                            continue
                        delta = chunk.choices[0].delta
                        piece = getattr(delta, "content", None)
                        if piece:
                            chunks.append(piece)
                            emit_stream_piece(piece)
                            printed_stream = True
                    if printed_stream:
                        print()
                    content = "".join(chunks).strip()
                else:
                    completion = client.chat.completions.create(
                        model=model,
                        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                        response_format={"type": "json_object"},
                        timeout=final_timeout,
                        **final_chat_kwargs,
                    )
                    content = completion.choices[0].message.content if completion.choices else ""
                if not content:
                    raise RuntimeError("LLM returned empty content.")
                return json.loads(content)
            except Exception as final_chat_err:
                last_error = final_chat_err
        except Exception:
            pass

    raise RuntimeError(
        f"LLM request failed after retries: retries={retries}, timeout_sec={request_timeout}. "
        "Try increasing --llm-max-retries or --llm-timeout-sec."
    ) from last_error


def is_zh_language(language: str) -> bool:
    return language.lower().startswith("zh")


def target_language_name(language: str) -> str:
    return "Chinese (Simplified, zh-CN)" if is_zh_language(language) else "English"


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
            "fallback_figure_caption": "相关图示",
            "fallback_figure_rationale": "该图支持本页核心论点。",
            "fallback_experiment_conclusion": "实验结论待补充：请给出关键结果及其意义。",
            "fallback_innovation": "缺少创新细节：请解释创新机制与收益。",
            "fallback_data_structure": "N/A：本页不涉及新数据结构。",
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
        "fallback_figure_caption": "Related figure",
        "fallback_figure_rationale": "This figure supports the slide claim.",
        "fallback_experiment_conclusion": "Experiment conclusion missing: summarize key findings and implications.",
        "fallback_innovation": "Missing innovation detail: explain novelty mechanism and gain.",
        "fallback_data_structure": "N/A: this slide does not involve a new data structure.",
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



def build_plan_with_llm(
    title: str,
    papers: List[PaperDoc],
    images: List[ImageAsset],
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    total_slides: int,
    llm_max_retries: int,
    llm_timeout_sec: int,
    improvement_feedback: str = "",
    thinking_enabled: bool = False,
) -> dict:
    counts = distribute_counts(total_slides)
    paper_text = compact_text_for_llm(
        "\n\n".join(f"## {p.path.name}\n{p.text[:3500]}" for p in papers),
        LLM_PAPER_TEXT_BUDGET,
    )
    image_names_text = summarize_image_assets(images, max_items=48)
    lang_name = target_language_name(language)
    labels = ui_labels(language)

    system_prompt = (
        "You are an expert research-presentation writer. "
        "Generate high-quality slide content grounded in paper evidence. "
        f"All human-facing content must be written in {lang_name}. "
        "Do not switch language unless quoting fixed terms from the source paper. "
        "Return strict JSON only."
    )

    user_prompt = f"""
Language: {language}
Deck title: {title}
Audience: graduate seminar
Required chain: {CHAIN}
Total slides: {total_slides} (includes 1 title + 4 module-divider slides)
Module content counts: A={counts['A']}, B={counts['B']}, C={counts['C']}, D={counts['D']}

Paper materials:
{paper_text}

Available images:
{image_names_text}

Return JSON:
{{
  "deck_subtitle": "string",
  "modules": [
    {{
      "module_code": "A|B|C|D",
      "module_title": "string",
      "divider_message": "string",
      "slides": [
        {{
          "use_image": true,
          "title": "string",
          "core_message": "string",
          "experiment_conclusion": "string",
          "innovation_detail": "string",
          "data_structure_explanation": "string",
          "bullets": ["string","string","string","string"],
          "image_query": ["k1","k2"],
          "image_caption": "string",
          "image_rationale": "string",
          "image_part_mapping": [
            "Point1 -> exact figure region/sub-figure/curve/axis element",
            "Point2 -> exact figure region/sub-figure/bar cluster/legend",
            "Point3 -> exact figure region/error bar/annotation block"
          ],
          "speaker_notes": "string"
        }}
      ]
    }}
  ]
}}

Rules:
1) Strict module order A->B->C->D with exact counts.
2) All text must come from paper content; avoid generic filler.
2.1) Language consistency is mandatory:
   - Every human-facing field must be in {lang_name}.
   - Keep technical proper nouns as in source if needed, but explanations must remain in {lang_name}.
3) Each slide needs 4-5 concrete bullets; include at least one quantitative or technical bullet.
4) innovation_detail must explain novelty mechanism and practical gain in depth.
4.1) title and core_message must be presentation-ready:
   - title should be specific, not generic;
   - core_message should state one clear takeaway, not a topic label.
5) data_structure_explanation must explain any new data structure clearly:
   - design motivation
   - fields/layout
   - operations and complexity
   - why it is better than baseline
   If no new data structure exists on that slide, explicitly write "N/A" with reason.
6) image_caption explains what the figure shows.
7) image_rationale explains why the figure supports this slide.
8) image_part_mapping must map key points to specific image parts.
9) If use_image=true:
   - title/core_message/bullets must explain what is visible in the selected figure;
   - include at least two bullets that explicitly describe visible trends, sub-figures, axes, legends, baselines, or mapped regions;
   - prefer this bullet mix:
     * comparison bullet: who is compared against whom, and which side is better/worse;
     * trend bullet: what goes up/down/stays flat, and under what x-axis or setting change;
     * local-evidence bullet: which exact sub-figure/curve/bar/column/legend/axis region supports the claim;
   - do not spend all bullets on generic conclusions; at least half of the bullets should be figure-reading bullets.
   - avoid claims that cannot be grounded in the shown figure.
10) If use_image=false:
   - keep image_query/image_caption/image_rationale/image_part_mapping empty.
10.1) Prefer figures from provided image folder and paper figure/table references (e.g., Fig. X / Table Y) whenever possible.
10.2) Use available image metadata when planning:
   - prefer images whose `type`, `figure_id`, `section`, `caption`, or OCR content match the slide intent.
11) Across the whole deck, keep strong narrative logic and smooth transitions along this chain:
    {CHAIN}
12) speaker_notes should be 3-6 sentences and include one transition sentence to next slide.
13) Slide variety:
   - avoid repeating the same sentence pattern, bullet verbs, or title template across adjacent slides;
   - alternate between claim-first, evidence-first, and comparison-first framing where appropriate.
14) Module C is an experiment module:
   - every slide in module C must describe one experiment from the paper;
   - every module C slide must include image evidence (use_image=true);
   - every module C slide must provide `experiment_conclusion` with concrete result and implication.
14.1) For experiment slides, prefer captions/rationales that mention metric names, baselines, trends, or ablation factors explicitly.
14.2) For experiment slides, bullets should usually follow this order:
   - setup/comparison context,
   - main quantitative trend,
   - figure-reading evidence from a specific visual region,
   - implication or takeaway.
15) Image assignment preference:
   - if the best available image match is weak, prefer `use_image=false` rather than forcing a mismatched figure;
   - each image should be used at most once across content slides;
   - prioritize image-folder assets, and use supplemental web images only when local images are insufficient.
""".strip()

    if improvement_feedback.strip():
        feedback_text = compact_text_for_llm(improvement_feedback.strip(), LLM_FEEDBACK_TEXT_BUDGET)
        user_prompt += f"\n\nPrevious quality-review feedback (must fix this round):\n{feedback_text}\n"

    return call_llm_json(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_retries=llm_max_retries,
        timeout_sec=llm_timeout_sec,
        thinking_enabled=thinking_enabled,
    )


def build_targeted_slide_repairs_with_llm(
    plan: dict,
    papers: List[PaperDoc],
    images: List[ImageAsset],
    target_slides: List[dict],
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    llm_max_retries: int,
    llm_timeout_sec: int,
    improvement_feedback: str = "",
    thinking_enabled: bool = False,
) -> List[dict]:
    if not target_slides:
        return []
    paper_text = compact_text_for_llm(
        "\n\n".join(f"## {p.path.name}\n{p.text[:2600]}" for p in papers),
        LLM_PAPER_TEXT_BUDGET,
    )
    image_names_text = summarize_image_assets(images, max_items=32)
    lang_name = target_language_name(language)
    deck_snapshot_lines: List[str] = []
    for mod in plan.get("modules", []):
        deck_snapshot_lines.append(f"[{mod.get('module_code','')}] {mod.get('module_title','')}")
        for idx, slide in enumerate(mod.get("slides", []), start=1):
            deck_snapshot_lines.append(
                f"- {mod.get('module_code','')}-{idx}: title={slide.get('title','')}; core={slide.get('core_message','')}; "
                f"auto_repaired={slide.get('auto_repaired', False)}"
            )
    deck_snapshot = compact_text_for_llm("\n".join(deck_snapshot_lines), 3200)
    target_lines: List[str] = []
    for item in target_slides:
        slide = item.get("slide", {})
        target_lines.append(
            f"[Target {item.get('slide_ref')}] reasons={item.get('reasons', [])}; "
            f"title={slide.get('title','')}; core={slide.get('core_message','')}; bullets={slide.get('bullets', [])}; "
            f"innovation={slide.get('innovation_detail','')}; conclusion={slide.get('experiment_conclusion','')}; "
            f"mapping={slide.get('image_part_mapping', [])}"
        )
    target_text = compact_text_for_llm("\n".join(target_lines), 3600)
    system_prompt = (
        "You are a strict slide-repair writer for research presentations. "
        f"Repair only the requested slides. Keep all human-facing text in {lang_name}. "
        "Return strict JSON only."
    )
    user_prompt = f"""
Language: {language}
Task: repair only high-risk slides; do not rewrite unaffected slides.

Paper materials:
{paper_text}

Available images:
{image_names_text}

Current deck snapshot:
{deck_snapshot}

Target slides to repair:
{target_text}

Rules:
1) Only repair the requested slide refs.
2) For each repaired slide, provide complete fields:
   - use_image, title, core_message, experiment_conclusion, innovation_detail,
     data_structure_explanation, bullets, image_query, image_caption, image_rationale, image_part_mapping, speaker_notes.
3) Focus on replacing placeholders/auto-filled content with evidence-driven text.
3.1) Improve presentation quality, not just legality:
   - title must be specific and claim-oriented;
   - core_message must state a crisp takeaway;
   - bullets should be diverse, non-redundant, and grounded in evidence.
4) If the slide is in module C, experiment_conclusion must be concrete.
5) If use_image=true, image_part_mapping must map to exact visual parts.
5.1) If use_image=true, prefer bullet patterns that read the figure explicitly:
   - one comparison bullet,
   - one trend bullet,
   - one local visual-evidence bullet tied to a specific sub-figure/curve/bar/axis/legend/table region.
5.2) Do not repair an image slide into generic prose that could fit any figure.
6) Keep slide count unchanged; no new slide refs.

Return JSON:
{{
  "repairs": [
    {{
      "module_code": "A|B|C|D",
      "slide_index": 1,
      "slide": {{
        "use_image": true,
        "title": "string",
        "core_message": "string",
        "experiment_conclusion": "string",
        "innovation_detail": "string",
        "data_structure_explanation": "string",
        "bullets": ["string","string","string","string"],
        "image_query": ["k1","k2"],
        "image_caption": "string",
        "image_rationale": "string",
        "image_part_mapping": ["string","string","string"],
        "speaker_notes": "string"
      }}
    }}
  ]
}}
""".strip()
    if improvement_feedback.strip():
        feedback_text = compact_text_for_llm(improvement_feedback.strip(), LLM_FEEDBACK_TEXT_BUDGET)
        user_prompt += f"\n\nAdditional feedback to honor:\n{feedback_text}\n"
    result = call_llm_json(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_retries=llm_max_retries,
        timeout_sec=llm_timeout_sec,
        thinking_enabled=thinking_enabled,
    )
    repairs = result.get("repairs", []) if isinstance(result, dict) else []
    return repairs if isinstance(repairs, list) else []


def match_score(text: str, tokens: List[str]) -> int:
    lower = text.lower()
    return sum(1 for t in tokens if t and t in lower)


def infer_desired_figure_types(slide: dict, module_code: str) -> List[str]:
    query = " ".join(
        [
            str(slide.get("title", "")),
            str(slide.get("core_message", "")),
            str(slide.get("experiment_conclusion", "")),
            " ".join([str(x) for x in slide.get("bullets", [])]),
            " ".join([str(x) for x in slide.get("image_query", [])]),
        ]
    ).lower()
    if module_code == "C":
        return ["experiment_figure", "table_screenshot"]
    if any(k in query for k in ("table", "tab.", "ablation", "benchmark table", "表格", "列表")):
        return ["table_screenshot", "experiment_figure"]
    if any(k in query for k in ("architecture", "framework", "pipeline", "workflow", "overview", "system", "架构", "流程")):
        return ["system_architecture", "method_diagram"]
    if any(k in query for k in ("method", "algorithm", "module", "training", "inference", "encoder", "decoder", "方法", "算法", "模块")):
        return ["method_diagram", "system_architecture"]
    return ["unknown", "system_architecture", "method_diagram", "experiment_figure", "table_screenshot"]


def build_slide_retrieval_text(slide: dict, module_code: str) -> str:
    return " | ".join(
        [
            module_code,
            str(slide.get("title", "")),
            str(slide.get("core_message", "")),
            str(slide.get("experiment_conclusion", "")),
            " ".join([str(x) for x in slide.get("bullets", [])]),
            " ".join([str(x) for x in slide.get("image_query", [])]),
        ]
    )


def score_image_asset(
    query_embedding: List[float],
    query_tokens: set[str],
    query_text_lower: str,
    desired_types: List[str],
    asset: ImageAsset,
) -> float:
    sim = cosine_similarity(query_embedding, asset.embedding)
    keyword_overlap = len(query_tokens.intersection(set(asset.keywords + asset.tokens)))
    overlap_bonus = min(0.12, 0.03 * keyword_overlap)
    quality_bonus = asset.quality_score
    type_bonus = 0.0
    if desired_types and asset.figure_type in desired_types:
        rank = desired_types.index(asset.figure_type)
        type_bonus = 0.18 if rank == 0 else 0.12
    elif desired_types and desired_types[0] != "unknown" and asset.figure_type != "unknown":
        type_bonus = -0.08
    figure_id_bonus = 0.12 if asset.figure_id and asset.figure_id.lower() in query_text_lower else 0.0
    caption_bonus = 0.05 if asset.caption and any(tok in asset.caption.lower() for tok in list(query_tokens)[:6]) else 0.0
    has_explicit_query_figure = any(marker in query_text_lower for marker in ("figure ", "fig ", "table ", "tab "))
    has_explicit_table_query = any(marker in query_text_lower for marker in ("table ", "tab ", "表", "表格", "列表", "索引成本"))
    source_bonus = 0.0
    if asset.source_kind == "local_dir":
        source_bonus = 0.05
    elif asset.source_kind == "paper_pdf_extract":
        source_bonus = 0.03
    elif asset.source_kind == "reference_ppt_extract":
        source_bonus = -0.08
    elif asset.source_kind == "self_drawn_canvas":
        source_bonus = -0.01
    elif asset.source_kind == "generated":
        source_bonus = -0.02
    if asset.source_kind == "paper_pdf_extract" and asset.figure_type == "unknown":
        source_bonus -= 0.03
    if asset.source_kind == "local_dir" and not str(asset.source_paper or "").strip():
        source_bonus -= 0.08
    if desired_types and desired_types[0] in {"experiment_figure", "table_screenshot"} and not asset.figure_id:
        source_bonus -= 0.06
    if has_explicit_query_figure and not asset.figure_id:
        source_bonus -= 0.08
    if is_rendered_pdf_candidate(asset.path):
        fragment_score = rendered_crop_text_fragment_score(asset.path)
        source_bonus -= min(0.18, fragment_score * 0.18)
        if asset.figure_type == "table_screenshot" and not has_explicit_table_query:
            source_bonus -= 0.16
        if asset.figure_type == "table_screenshot" and asset.path.stem.lower().endswith(("_top", "_bottom")):
            source_bonus -= 0.05
    return sim + overlap_bonus + quality_bonus + type_bonus + figure_id_bonus + caption_bonus + source_bonus


def assign_images(
    plan: dict,
    images: List[ImageAsset],
    run_context: RunContext,
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    paper_context: str,
    image_max_regen: int,
    divider_reuse_quality_gap_threshold: float,
    thinking_enabled: bool = False,
) -> None:
    real_images_available = len(images)
    working_images = list(images)
    downgraded_slide_refs: List[str] = []
    weak_match_downgraded_refs: List[str] = []
    divider_image_assignments: List[dict] = []

    def clear_slide_image_fields(slide: dict) -> None:
        slide["image_path"] = ""
        slide["vector_spec_path"] = ""
        slide["image_retrieval_meta"] = {}
        slide["image_query"] = []
        slide["image_caption"] = ""
        slide["image_rationale"] = ""
        slide["image_part_mapping"] = []

    def slide_ref_text(slide: dict) -> str:
        return str(slide.get("slide_ref", "")).strip() or truncate_text(str(slide.get("title", "slide")), 40)

    slide_best_scores: dict[int, float] = {}
    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).upper()
        for slide in mod.get("slides", []):
            if not parse_bool_flag(slide.get("use_image", True), default=True):
                slide_best_scores[id(slide)] = 0.0
                slide["use_image"] = False
                continue
            query_text = build_slide_retrieval_text(slide, module_code)
            desired_types = infer_desired_figure_types(slide, module_code)
            query_embedding = text_to_embedding(query_text)
            query_tokens = set(tokenize_text(query_text))
            query_text_lower = query_text.lower()
            best_score = max(
                (score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, img) for img in working_images),
                default=0.0,
            )
            slide_best_scores[id(slide)] = best_score
            if module_code != "C" and working_images and best_score < IMAGE_WEAK_MATCH_THRESHOLD:
                slide["use_image"] = False
                slide["image_policy_downgraded"] = True
                slide["image_policy_reason"] = "weak_match"
                clear_slide_image_fields(slide)
                slide_ref = slide_ref_text(slide)
                if slide_ref not in weak_match_downgraded_refs:
                    weak_match_downgraded_refs.append(slide_ref)

    required_image_slides = 0
    shortage_downgrade_candidates: List[tuple[int, float, str, dict]] = []
    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).upper()
        for slide in mod.get("slides", []):
            if parse_bool_flag(slide.get("use_image", True), default=True):
                required_image_slides += 1
                slide_ref = slide_ref_text(slide)
                priority = 1 if module_code == "C" else 0
                shortage_downgrade_candidates.append((priority, slide_best_scores.get(id(slide), 0.0), slide_ref, slide))
    if required_image_slides > len(working_images) and working_images:
        shortage = required_image_slides - len(working_images)
        shortage_downgrade_candidates.sort(key=lambda item: (item[0], item[1]))
        downgraded = 0
        for priority, best_score, slide_ref, slide in shortage_downgrade_candidates:
            if shortage <= 0:
                break
            if priority == 1:
                continue
            slide["use_image"] = False
            clear_slide_image_fields(slide)
            slide["image_policy_downgraded"] = True
            slide["image_policy_reason"] = "image_shortage"
            shortage -= 1
            downgraded += 1
            downgraded_slide_refs.append(slide_ref)
            print(
                f"[IMAGE-POLICY] Downgraded {slide_ref} to text-only due to image shortage "
                f"(priority={'module_c' if priority == 1 else 'non_c'}, best_score={best_score:.3f})."
            )
        if downgraded:
            required_image_slides = sum(
                1
                for mod in plan.get("modules", [])
                for slide in mod.get("slides", [])
                if parse_bool_flag(slide.get("use_image", True), default=True)
            )
    if required_image_slides > len(working_images):
        missing = required_image_slides - len(working_images)
        print(
            f"[CANVAS-DRAW] Insufficient unique real images after text-only downgrades: "
            f"required={required_image_slides}, available={len(working_images)}. "
            f"Generating {missing} deterministic canvas figures in {run_context.canvas_image_dir}."
        )
        canvas_paths = generate_canvas_figures(
            plan=plan,
            count=missing,
            output_dir=run_context.canvas_image_dir,
            language=language,
        )
        for p in canvas_paths:
            working_images.append(build_image_asset(p, []))
    if required_image_slides > len(working_images):
        missing = required_image_slides - len(working_images)
        print(
            f"[AUTO-DRAW] Canvas self-draw still left a gap: "
            f"required={required_image_slides}, available={len(working_images)}. "
            f"Generating {missing} LLM fallback figures in {run_context.generated_image_dir}."
        )
        generated_paths = generate_images_with_quality_loop(
            plan=plan,
            count=missing,
            output_dir=run_context.generated_image_dir,
            eval_dir=run_context.image_eval_dir,
            api_key=api_key,
            base_url=base_url,
            model=model,
            language=language,
            paper_context=paper_context,
            max_regen_per_image=image_max_regen,
            thinking_enabled=thinking_enabled,
        )
        for p in generated_paths:
            working_images.append(build_image_asset(p, []))
    if required_image_slides > len(working_images):
        raise ValueError(
            f"Insufficient unique images after auto-draw fallback: required={required_image_slides}, available={len(working_images)}."
        )

    used: List[ImageAsset] = []
    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).upper()
        for slide in mod.get("slides", []):
            if not parse_bool_flag(slide.get("use_image", True), default=True):
                clear_slide_image_fields(slide)
                continue
            slide["image_policy_downgraded"] = False
            slide["image_policy_reason"] = ""
            candidates = [x for x in working_images if x not in used]
            if not candidates:
                raise ValueError("No unused images left for slides requiring images.")
            key = build_slide_retrieval_text(slide, module_code)
            desired_types = infer_desired_figure_types(slide, module_code)
            query_embedding = text_to_embedding(key)
            query_tokens = set(tokenize_text(key))
            query_text_lower = key.lower()
            scored = [
                (x, score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, x))
                for x in candidates
            ]
            image, best_score = max(scored, key=lambda pair: pair[1])
            if module_code != "C" and best_score < IMAGE_WEAK_MATCH_THRESHOLD:
                slide["use_image"] = False
                slide["image_policy_downgraded"] = True
                slide["image_policy_reason"] = "weak_match"
                clear_slide_image_fields(slide)
                slide_ref = slide_ref_text(slide)
                if slide_ref not in weak_match_downgraded_refs:
                    weak_match_downgraded_refs.append(slide_ref)
                continue
            slide["image_path"] = str(image.path)
            slide["image_retrieval_meta"] = {
                "figure_type": image.figure_type,
                "source_paper": image.source_paper,
                "source_section": image.source_section,
                "figure_id": image.figure_id,
                "keywords": image.keywords[:6],
                "caption": image.caption,
                "source_kind": image.source_kind,
                "quality_score": image.quality_score,
            }
            vector_spec = Path(str(image.path)).with_suffix(".vector.json")
            slide["vector_spec_path"] = str(vector_spec) if vector_spec.exists() else ""
            used.append(image)

    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).upper()
        divider_stub = {
            "title": str(mod.get("module_title", "")),
            "core_message": str(mod.get("divider_message", "")),
            "bullets": [],
            "image_query": [],
        }
        key = build_slide_retrieval_text(divider_stub, module_code)
        desired_types = infer_desired_figure_types(divider_stub, module_code)
        query_embedding = text_to_embedding(key)
        query_tokens = set(tokenize_text(key))
        query_text_lower = key.lower()

        unique_candidates = [x for x in working_images if x not in used]
        all_candidates = list(working_images)
        best_overall_score = 0.0
        if all_candidates:
            best_overall_score = max(
                score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, x)
                for x in all_candidates
            )
        best_unused_score = 0.0
        if unique_candidates:
            best_unused_score = max(
                score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, x)
                for x in unique_candidates
            )
        reuse_due_to_quality_gap = bool(unique_candidates) and (best_overall_score - best_unused_score) >= divider_reuse_quality_gap_threshold
        divider_candidates = unique_candidates if unique_candidates and not reuse_due_to_quality_gap else all_candidates
        if divider_candidates:
            image, selected_score = max(
                (
                    (x, score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, x))
                    for x in divider_candidates
                ),
                key=lambda pair: pair[1],
            )
            mod["divider_image_path"] = str(image.path)
        else:
            mod["divider_image_path"] = ""
            selected_score = 0.0
        divider_path = str(mod.get("divider_image_path", "")).strip()
        divider_image_assignments.append(
            {
                "module_code": module_code,
                "module_title": str(mod.get("module_title", "")),
                "divider_image_asset": Path(divider_path).name if divider_path else "",
                "has_divider_image": bool(divider_path),
                "reused_from_content": False,
                "selected_score": round(float(selected_score), 4),
                "best_unused_score": round(float(best_unused_score), 4),
                "best_overall_score": round(float(best_overall_score), 4),
                "quality_compromised_to_avoid_reuse": bool(divider_path)
                and bool(unique_candidates)
                and not reuse_due_to_quality_gap
                and (best_overall_score - selected_score) > 1e-9,
                "reuse_reason": "",
            }
        )

    content_image_assets = {
        Path(str(slide.get("image_path", ""))).name
        for mod in plan.get("modules", [])
        for slide in mod.get("slides", [])
        if str(slide.get("image_path", "")).strip()
    }
    divider_content_duplicate_assets = sorted(
        {
            str(item.get("divider_image_asset", "")).strip()
            for item in divider_image_assignments
            if str(item.get("divider_image_asset", "")).strip() in content_image_assets
        }
    )
    for item in divider_image_assignments:
        divider_asset = str(item.get("divider_image_asset", "")).strip()
        if divider_asset and divider_asset in content_image_assets:
            item["reused_from_content"] = True
            if float(item.get("best_unused_score", 0.0) or 0.0) <= 0.0:
                item["reuse_reason"] = "pool_exhausted"
            elif bool(item.get("best_overall_score", 0.0)) and (
                float(item.get("best_overall_score", 0.0) or 0.0) - float(item.get("best_unused_score", 0.0) or 0.0)
            ) >= divider_reuse_quality_gap_threshold:
                item["reuse_reason"] = "quality_gap"

    plan["image_policy_report"] = {
        "real_images_available": real_images_available,
        "required_image_slides_after_policy": sum(
            1
            for mod in plan.get("modules", [])
            for slide in mod.get("slides", [])
            if parse_bool_flag(slide.get("use_image", True), default=True)
        ),
        "downgraded_for_shortage": downgraded_slide_refs,
        "downgraded_for_weak_match": weak_match_downgraded_refs,
        "divider_image_assignments": divider_image_assignments,
        "divider_content_duplicate_assets": divider_content_duplicate_assets,
    }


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
        # Fallback: keep ratio by setting only width when metadata read fails.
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
    # Lightweight vector visuals for text-only explanation slides.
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
            card = slide.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE,
                x0 + Inches(0.05),
                y0 + idx * Inches(1.12),
                Inches(3.9),
                Inches(0.9),
            )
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
            bar = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                x0 + Inches(0.38),
                y0 + Inches(0.8) + idx * Inches(1.0),
                Inches(bars[idx]),
                Inches(0.28),
            )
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
    if not isinstance(trend_values, list):
        trend_values = []
    values: List[int] = []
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

    # Title slide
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
        # Module divider
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = bg_color
        add_soft_panel(slide, Inches(0.55), Inches(0.7), Inches(6.35), Inches(5.85), "F8FBFF", "D8E5F4")
        add_soft_panel(slide, Inches(7.1), Inches(0.7), Inches(5.65), Inches(5.85), "F8FBFF", "D8E5F4")
        add_label_chip(
            slide,
            f"{labels['module_prefix']} {mod.get('module_code','')}",
            Inches(0.82),
            Inches(1.08),
            Inches(1.55),
            Inches(0.4),
            font,
            "E5EEF9",
            "29466F",
        )
        h = slide.shapes.add_textbox(Inches(0.72), Inches(1.55), Inches(5.6), Inches(1.5))
        h.text_frame.text = f"{labels['module_prefix']} {mod.get('module_code','')} | {mod.get('module_title','')}"
        style_text(h.text_frame.paragraphs[0], font, 40, title_color, True)
        divider_message = slide.shapes.add_textbox(Inches(0.78), Inches(3.02), Inches(5.5), Inches(1.25))
        set_shape_text(divider_message, truncate_text(str(mod.get("divider_message", "")), 140), font, 16, text_color)
        divider_img = str(mod.get("divider_image_path", "")).strip()
        divider_img_ok = bool(divider_img) and Path(divider_img).exists()
        if divider_img_ok:
            add_picture_contain(slide, divider_img, Inches(7.38), Inches(1.05), Inches(5.08), Inches(4.45), args.image_cache_dir)
            divider_cap = slide.shapes.add_textbox(Inches(7.45), Inches(5.7), Inches(4.95), Inches(0.55))
            set_shape_text(divider_cap, truncate_text(Path(divider_img).stem.replace("_", " "), 74), font, 11, parse_rgb("425A78"), True)
        else:
            sketch_points = [
                truncate_text(str(mod.get("divider_message", "")), 28),
                truncate_text(str(mod.get("module_title", "")), 28),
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
            left_w = Inches(6.35) if use_image else (Inches(8.1) if use_sketch else Inches(12.2))
            right_x, right_w = Inches(6.88), Inches(5.9)
            module_code = str(mod.get("module_code", "")).upper()
            is_experiment_slide = module_code == "C"
            left_panel_height = Inches(5.55) if is_experiment_slide else Inches(5.35)
            add_soft_panel(slide, Inches(0.42), Inches(0.34), Inches(12.45), Inches(6.38), "FFFFFF", "DFE7F2")
            add_soft_panel(slide, left_x - Inches(0.08), Inches(0.95), left_w + Inches(0.14), left_panel_height, "FCFDFE", "E4EBF5")
            if use_image or use_sketch:
                add_soft_panel(slide, right_x - Inches(0.08), Inches(0.95), right_w + Inches(0.14), left_panel_height, "FCFDFE", "E4EBF5")

            title_limit = 46 if use_image else (50 if is_experiment_slide else 54)
            title_box = slide.shapes.add_textbox(left_x, Inches(0.45), left_w, Inches(0.86))
            set_shape_text(title_box, truncate_text(str(sp.get("title", "Untitled")), title_limit), font, 26, title_color, True)

            core_limit = 88 if use_image else (80 if is_experiment_slide else 92)
            innovation_limit = 150 if is_experiment_slide else 190
            data_struct_limit = 130 if is_experiment_slide else 180
            experiment_limit = 130 if is_experiment_slide else 160
            bullets_max_items = 4 if use_image else (3 if is_experiment_slide else 4)
            bullets_max_chars = 74 if use_image else (78 if is_experiment_slide else 92)
            bullets_font_size = 12 if use_image else (13 if is_experiment_slide else 14)

            msg = slide.shapes.add_textbox(left_x, Inches(1.38), left_w, Inches(0.58))
            set_shape_text(msg, truncate_text(str(sp.get("core_message", "")), core_limit), font, 13, text_color)

            innovation_box = slide.shapes.add_textbox(left_x, Inches(1.92), left_w, Inches(0.5))
            set_shape_text(
                innovation_box,
                f"{labels['innovation_detail']}: {truncate_text(str(sp.get('innovation_detail','')), innovation_limit)}",
                font,
                10,
                text_color,
                True,
            )

            ds_box = slide.shapes.add_textbox(left_x, Inches(2.46), left_w, Inches(0.48))
            set_shape_text(
                ds_box,
                f"{labels['new_data_structure']}: {truncate_text(str(sp.get('data_structure_explanation','')), data_struct_limit)}",
                font,
                10,
                text_color,
            )

            bullets_top = Inches(3.02)
            bullets_height = Inches(3.3)
            if is_experiment_slide:
                exp_box = slide.shapes.add_textbox(left_x, Inches(2.98), left_w, Inches(0.38))
                set_shape_text(
                    exp_box,
                    f"{labels['experiment_conclusion']}: {truncate_text(str(sp.get('experiment_conclusion','')), experiment_limit)}",
                    font,
                    9,
                    text_color,
                    True,
                )
                bullets_top = Inches(3.34)
                bullets_height = Inches(3.0)

            left = slide.shapes.add_textbox(left_x, bullets_top, left_w, bullets_height)
            set_shape_text(
                left,
                bullet_lines(sp.get("bullets", []), max_items=bullets_max_items, max_chars_per_item=bullets_max_chars),
                font,
                bullets_font_size,
                text_color,
            )

            if use_image:
                vector_drawn = False
                vector_spec_path = str(sp.get("vector_spec_path", "")).strip()
                if vector_spec_path:
                    vector_drawn = add_vector_figure_from_spec(slide, vector_spec_path, right_x, Inches(1.32), right_w, Inches(3.18), font)
                if not vector_drawn:
                    add_picture_contain(slide, str(sp["image_path"]), right_x, Inches(1.32), right_w, Inches(3.18), args.image_cache_dir)
                retrieval_meta = sp.get("image_retrieval_meta", {}) if isinstance(sp.get("image_retrieval_meta", {}), dict) else {}
                meta_chunks = []
                if retrieval_meta.get("figure_type"):
                    meta_chunks.append(str(retrieval_meta.get("figure_type")))
                if retrieval_meta.get("figure_id"):
                    meta_chunks.append(str(retrieval_meta.get("figure_id")))
                if retrieval_meta.get("source_section"):
                    meta_chunks.append(truncate_text(str(retrieval_meta.get("source_section")), 28))
                if meta_chunks:
                    add_label_chip(
                        slide,
                        " | ".join(meta_chunks[:3]),
                        right_x,
                        Inches(1.0),
                        Inches(4.95),
                        Inches(0.24),
                        font,
                        "EEF5EE",
                        "2F5A41",
                        False,
                    )
                cap = slide.shapes.add_textbox(right_x, Inches(4.62), right_w, Inches(0.44))
                set_shape_text(
                    cap,
                    f"{labels['figure_caption']}: {truncate_text(str(sp.get('image_caption','')), 92)}",
                    font,
                    10,
                    text_color,
                    True,
                )

                rationale = slide.shapes.add_textbox(right_x, Inches(5.08), right_w, Inches(0.5))
                set_shape_text(
                    rationale,
                    f"{labels['figure_rationale']}: {truncate_text(str(sp.get('image_rationale','')), 120)}",
                    font,
                    9,
                    text_color,
                )

                mapping_lines = [f"- {truncate_text(str(x), 68)}" for x in sp.get("image_part_mapping", [])[:3]]
                mapping = slide.shapes.add_textbox(right_x, Inches(5.58), right_w, Inches(0.68))
                set_shape_text(
                    mapping,
                    f"{labels['figure_part_mapping']}:\n" + ("\n".join(mapping_lines) if mapping_lines else "- N/A"),
                    font,
                    9,
                    text_color,
                )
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
    parser = argparse.ArgumentParser(description="LLM PPT Agent (Gemini/DeepSeek/Kimi)")
    parser.add_argument("--title", default="Auto-generated Presentation")
    parser.add_argument("--papers", "--paper", nargs="+", required=True)
    parser.add_argument("--images-dir", "--image-dir", default="", help="Optional local image directory. If omitted, runtime first auto-extracts images from the input paper PDFs.")
    parser.add_argument("--reference-ppts", "--reference-ppt", nargs="*", default=[], help="Optional reference PPTX files for extra image extraction. Only used when explicitly provided.")
    parser.add_argument("--output", default="output.pptx")
    parser.add_argument("--artifact-root", default=str(DEFAULT_ARTIFACT_ROOT), help="Root directory for per-run artifacts.")
    parser.add_argument("--run-id", default="", help="Optional run id. Auto-generated if omitted.")
    parser.add_argument(
        "--api-key",
        default="",
        help="Fallback API key (used if no env key is selected and manual input is empty).",
    )
    parser.add_argument("--provider", default="", help="LLM provider: gemini | deepseek | kimi (empty means runtime selection).")
    parser.add_argument("--model", default="", help="Model id (empty means runtime selection from official list).")
    parser.add_argument("--base-url", default="", help="Override provider base URL (empty means provider default).")
    parser.add_argument("--kimi-thinking", choices=["auto", "on", "off"], default="auto", help="Thinking mode for kimi-k2.5: auto asks user, on forces enabled, off disables.")
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--total-slides", type=int, default=32)
    parser.add_argument("--max-regen", type=int, default=5, help="Max regeneration attempts (must be >=1).")
    parser.add_argument("--llm-max-retries", type=int, default=2, help="Max retry attempts for transient LLM request errors (must be >=1).")
    parser.add_argument("--llm-timeout-sec", type=int, default=180, help="Per-request timeout in seconds for LLM calls (must be >=30).")
    parser.add_argument(
        "--image-max-regen",
        type=int,
        default=3,
        help="Max regeneration attempts per auto-generated image (must be 1..3).",
    )
    parser.add_argument(
        "--divider-reuse-quality-gap-threshold",
        type=float,
        default=DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
        help="Reuse a content image for a divider when the divider-quality gap to the best unused asset exceeds this threshold (must be 0..1).",
    )
    parser.add_argument("--allow-web-images", action="store_true", help="Enable web image search (prefer Bing, fallback to Wikimedia).")
    parser.add_argument("--web-image-max", type=int, default=20, help="Max number of supplemental web images to download when enabled.")
    parser.add_argument("--skip-review", action="store_true", help="Skip plan/render review and only run generation + repair + image assignment + rendering.")
    parser.add_argument("--footer-text", default="Internal Use Only")
    parser.add_argument("--font-cn", default="Microsoft YaHei")
    parser.add_argument("--font-en", default="Calibri")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    total_slides, max_attempts, llm_max_retries, llm_timeout_sec, divider_reuse_quality_gap_threshold = validate_runtime_args(args)
    args.total_slides = total_slides
    paper_paths = [Path(p).resolve() for p in args.papers]
    for p in paper_paths:
        if not p.exists():
            raise FileNotFoundError(f"Paper not found: {p}")
    images_dir: Optional[Path] = None
    if str(args.images_dir or "").strip():
        images_dir = Path(args.images_dir).resolve()
        if not images_dir.exists():
            raise FileNotFoundError(f"Image directory not found: {images_dir}")

    provider = choose_provider(args.provider)
    if provider == "kimi" and not str(args.model or "").strip():
        args.model = "kimi-k2.5"
        print("[MODEL] Prefer Kimi test model by default: kimi-k2.5")
    args.base_url = str(args.base_url or PROVIDER_SPECS[provider]["base_url"]).strip()
    api_key = get_api_key(args.api_key, provider)
    available_models = fetch_available_models(api_key, args.base_url)
    args.model = choose_model(provider, args.model, available_models=available_models if available_models else None)
    args.model = ensure_model_access(
        provider,
        args.model,
        api_key,
        args.base_url,
        available_models=available_models,
    )
    kimi_thinking_enabled = choose_kimi_thinking_mode(provider, args.model, args.kimi_thinking)
    run_context = prepare_run_context(args, provider, args.model)
    args.image_cache_dir = run_context.image_cache_dir
    print(f"[MODEL] Use provider={provider}, model={args.model}, base_url={args.base_url}")
    print(f"[RUN] artifact_root={run_context.artifact_root}, run_id={run_context.run_id}")
    append_run_log(run_context, f"run_started provider={provider} model={args.model} base_url={args.base_url}")
    if provider == "kimi" and args.model == "kimi-k2.5":
        print(f"[MODEL] kimi-k2.5 thinking enabled: {kimi_thinking_enabled}")
    papers = [PaperDoc(path=p, text=read_paper(p)) for p in paper_paths]
    paper_context = compact_text_for_llm(
        "\n\n".join(f"[{p.path.name}]\n{p.text[:4500]}" for p in papers),
        LLM_IMAGE_PAPER_CONTEXT_BUDGET,
    )
    reference_ppts = discover_reference_ppts(list(getattr(args, "reference_ppts", []) or []), paper_paths)
    if reference_ppts:
        print(f"[PPT-IMAGE] Reference PPTs explicitly provided for extraction: {[str(p) for p in reference_ppts]}")
        append_run_log(run_context, f"reference_ppts_detected count={len(reference_ppts)}")
    images, image_source_label = collect_candidate_images(
        images_dir=images_dir,
        paper_paths=paper_paths,
        reference_ppts=reference_ppts,
        extracted_dir=run_context.image_dir / "ppt_extracted",
        papers=papers,
    )
    images, dropped_unaligned_local = filter_images_for_current_papers(images, papers)
    if dropped_unaligned_local > 0:
        print(
            f"[IMAGE-FILTER] Dropped {dropped_unaligned_local} local library images not aligned with the current paper "
            "because PDF-extracted paper images are available."
        )
        append_run_log(run_context, f"image_filter_dropped_unaligned_local count={dropped_unaligned_local}")
    if not images:
        print("[PPT-IMAGE] No local/reference PPT images found. Runtime will rely on web-image fallback or auto-drawn figures where needed.")
    write_local_image_index(run_context, image_source_label, images)
    if args.allow_web_images:
        web_queries = derive_web_image_queries(args.title, papers, max_queries=12)
        print(f"[WEB-IMAGE] Query list from paper content: {web_queries}")
        append_run_log(run_context, f"web_image_query_started queries={web_queries}")
        web_assets = fetch_web_images_prefer_bing(
            web_queries,
            run_context.web_image_dir,
            max_images=max(0, int(args.web_image_max)),
        )
        if web_assets:
            bing_count = sum(1 for a in web_assets if "\\bing\\" in str(a.path).lower() or "/bing/" in str(a.path).lower())
            wiki_count = len(web_assets) - bing_count
            print(
                f"[WEB-IMAGE] Downloaded {len(web_assets)} supplemental images to: {run_context.web_image_dir} "
                f"(bing={bing_count}, wikimedia={wiki_count})"
            )
            append_run_log(run_context, f"web_images_downloaded count={len(web_assets)} bing={bing_count} wikimedia={wiki_count}")
            images.extend(web_assets)
        else:
            print("[WEB-IMAGE] No supplemental web images downloaded.")
            append_run_log(run_context, "web_images_downloaded count=0")

    image_max_regen = int(args.image_max_regen)
    final_output = run_context.final_ppt_path
    manifest = {
        "run_id": run_context.run_id,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "finished_at": "",
        "status": "running",
        "inputs": {
            "title": args.title,
            "papers": [str(p) for p in paper_paths],
            "images_dir": str(images_dir) if images_dir is not None else "",
            "reference_ppts": [str(p) for p in reference_ppts],
            "output_name": normalize_output_name(args.output),
        },
        "runtime": {
            "provider": provider,
            "model": args.model,
            "base_url": args.base_url,
            "language": args.language,
            "total_slides": int(args.total_slides),
            "max_regen": max_attempts,
            "llm_max_retries": llm_max_retries,
            "llm_timeout_sec": llm_timeout_sec,
            "image_max_regen": image_max_regen,
            "divider_reuse_quality_gap_threshold": divider_reuse_quality_gap_threshold,
            "allow_web_images": bool(args.allow_web_images),
            "web_image_max": int(args.web_image_max),
            "skip_review": bool(args.skip_review),
            "artifact_root": str(run_context.artifact_root),
        },
        "artifacts": {
            "manifest": manifest_relpath(run_context, run_context.manifest_path),
            "run_log": manifest_relpath(run_context, run_context.log_path),
            "final_ppt": manifest_relpath(run_context, final_output),
            "attempt_ppts": [],
            "eval_jsons": [],
            "plan_jsons": [],
            "local_index": manifest_relpath(run_context, run_context.local_index_path),
            "web_image_dir": manifest_relpath(run_context, run_context.web_image_dir),
            "generated_image_dir": manifest_relpath(run_context, run_context.generated_image_dir),
            "image_eval_dir": manifest_relpath(run_context, run_context.image_eval_dir),
        },
        "result": {
            "passed": False,
            "final_score": 0,
            "attempt_count": 0,
            "early_stop_reason": "",
        },
    }
    write_run_manifest(run_context, manifest)
    append_run_log(run_context, f"local_images_indexed count={len(images)} local_index={manifest['artifacts']['local_index']}")
    feedback = ""
    score_stagnant_rounds = 0
    best_score_seen = -1
    prev_issue_set: set[str] = set()
    last_eval = {
        "passed": False,
        "score": 0,
        "issues": [],
        "suggestions": [],
        "summary": "",
        "plan_review": {},
        "render_review": {},
        "hard_rule_review": {},
    }

    for attempt in range(1, max_attempts + 1):
        append_run_log(run_context, f"attempt_started attempt={attempt}/{max_attempts}")
        raw = build_plan_with_llm(
            title=args.title,
            papers=papers,
            images=images,
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            language=args.language,
            total_slides=args.total_slides,
            llm_max_retries=llm_max_retries,
            llm_timeout_sec=llm_timeout_sec,
            improvement_feedback=feedback,
            thinking_enabled=kimi_thinking_enabled,
        )
        raw_plan_path = run_context.plan_dir / f"raw_plan_attempt{attempt}.json"
        raw_plan_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["artifacts"]["plan_jsons"].append(manifest_relpath(run_context, raw_plan_path))
        plan = ppt_repair.normalize_plan(
            raw=raw,
            total_slides=args.total_slides,
            language=args.language,
            modules_spec=MODULES,
            distribute_counts_func=distribute_counts,
            ui_labels_func=ui_labels,
            is_zh_language_func=is_zh_language,
            parse_bool_flag_func=parse_bool_flag,
            truncate_text_func=truncate_text,
        )
        high_risk_targets = []
        for item in plan.get("repair_report", {}).get("high_risk_auto_repair_slides", [])[:3]:
            slide_ref = str(item.get("slide", "")).strip()
            if "-" not in slide_ref:
                continue
            module_code, slide_idx_text = slide_ref.split("-", 1)
            if not slide_idx_text.isdigit():
                continue
            slide_idx = int(slide_idx_text)
            module = next((m for m in plan.get("modules", []) if str(m.get("module_code", "")).upper() == module_code.upper()), None)
            if not module:
                continue
            slides = module.get("slides", [])
            if slide_idx < 1 or slide_idx > len(slides):
                continue
            high_risk_targets.append(
                {
                    "slide_ref": slide_ref,
                    "reasons": item.get("reasons", []),
                    "slide": slides[slide_idx - 1],
                }
            )
        if high_risk_targets:
            targeted_repairs = build_targeted_slide_repairs_with_llm(
                plan=plan,
                papers=papers,
                images=images,
                target_slides=high_risk_targets,
                api_key=api_key,
                base_url=args.base_url,
                model=args.model,
                language=args.language,
                llm_max_retries=llm_max_retries,
                llm_timeout_sec=llm_timeout_sec,
                improvement_feedback=feedback,
                thinking_enabled=kimi_thinking_enabled,
                )
            if targeted_repairs:
                plan = ppt_repair.merge_targeted_slide_repairs(
                    plan=plan,
                    repairs=targeted_repairs,
                    language=args.language,
                    ui_labels_func=ui_labels,
                    parse_bool_flag_func=parse_bool_flag,
                    truncate_text_func=truncate_text,
                )
        plan = polish_plan_content(plan, args.language)
        assign_images(
            plan=plan,
            images=images,
            run_context=run_context,
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            language=args.language,
            paper_context=paper_context,
            image_max_regen=image_max_regen,
            divider_reuse_quality_gap_threshold=divider_reuse_quality_gap_threshold,
            thinking_enabled=kimi_thinking_enabled,
        )
        normalized_plan_path = run_context.plan_dir / f"normalized_plan_attempt{attempt}.json"
        normalized_plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["artifacts"]["plan_jsons"].append(manifest_relpath(run_context, normalized_plan_path))

        attempt_output = run_context.ppt_dir / f"{Path(args.output).stem}.attempt{attempt}.pptx"
        render_ppt(args, plan, attempt_output)
        manifest["artifacts"]["attempt_ppts"].append(manifest_relpath(run_context, attempt_output))
        append_run_log(run_context, f"attempt_rendered attempt={attempt} ppt={manifest_relpath(run_context, attempt_output)}")

        if args.skip_review:
            eval_path = run_context.eval_dir / f"eval_attempt{attempt}.json"
            eval_payload = {
                "attempt": attempt,
                "max_attempts": max_attempts,
                "passed": False,
                "review_skipped": True,
                "score": 0,
                "summary": "Review skipped by --skip-review.",
                "issues": [],
                "suggestions": [],
                "plan_review": {"skipped": True},
                "render_review": {"skipped": True},
                "hard_rule_review": {"skipped": True},
                "plan_review_summary_input": "",
                "render_review_summary_input": "",
                "repair_report": plan.get("repair_report", {}),
                "feedback_used_for_this_attempt": feedback,
                "ppt_file": str(attempt_output),
                "run_id": run_context.run_id,
            }
            eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            manifest["artifacts"]["eval_jsons"].append(manifest_relpath(run_context, eval_path))
            shutil.copyfile(attempt_output, final_output)
            manifest["finished_at"] = datetime.now().isoformat(timespec="seconds")
            manifest["status"] = "completed_skip_review"
            manifest["result"] = {
                "passed": False,
                "final_score": 0,
                "attempt_count": attempt,
                "early_stop_reason": "",
                "review_skipped": True,
            }
            write_run_manifest(run_context, manifest)
            append_run_log(run_context, f"run_finished status=completed_skip_review attempt={attempt}")
            print("[EVAL] skipped by --skip-review")
            print(f"[FINAL] Use file: {final_output}")
            break

        plan_summary = ""
        render_summary = ""
        plan_review: dict = {}
        render_review: dict = {}
        hard_rule_review: dict = {}
        try:
            plan_summary = ppt_review.summarize_plan_for_eval(
                plan=plan,
                estimate_layout_risk_func=estimate_layout_risk,
                parse_bool_flag_func=parse_bool_flag,
            )
            plan_review = ppt_review.evaluate_plan_review(
                api_key=api_key,
                base_url=args.base_url,
                model=args.model,
                summary_text=plan_summary,
                attempt=attempt,
                max_attempts=max_attempts,
                language=args.language,
                llm_max_retries=llm_max_retries,
                llm_timeout_sec=llm_timeout_sec,
                thinking_enabled=kimi_thinking_enabled,
                llm_summary_budget=LLM_SUMMARY_TEXT_BUDGET,
                target_language_name_func=target_language_name,
                compact_text_for_llm_func=compact_text_for_llm,
                call_llm_json_func=call_llm_json,
            )
            render_summary = ppt_review.summarize_rendered_ppt_for_review(attempt_output)
            render_review = ppt_review.evaluate_render_review(
                api_key=api_key,
                base_url=args.base_url,
                model=args.model,
                render_summary_text=render_summary,
                attempt=attempt,
                max_attempts=max_attempts,
                language=args.language,
                llm_max_retries=llm_max_retries,
                llm_timeout_sec=llm_timeout_sec,
                thinking_enabled=kimi_thinking_enabled,
                llm_summary_budget=LLM_SUMMARY_TEXT_BUDGET,
                target_language_name_func=target_language_name,
                compact_text_for_llm_func=compact_text_for_llm,
                call_llm_json_func=call_llm_json,
            )
            hard_rule_review = ppt_review.evaluate_hard_rule_review(
                ppt_path=attempt_output,
                plan=plan,
                language=args.language,
            )
        except Exception as exc:
            review_error = str(exc).strip() or repr(exc)
            eval_path = run_context.eval_dir / f"eval_attempt{attempt}.json"
            eval_payload = {
                "attempt": attempt,
                "max_attempts": max_attempts,
                "passed": False,
                "score": 0,
                "summary": f"Review stage failed: {review_error}",
                "issues": [f"review_stage_error: {review_error}"],
                "suggestions": [
                    "Retry the run or re-run with --skip-review for smoke validation.",
                    "Inspect provider/model availability and upstream timeout stability for review calls.",
                ],
                "plan_review": plan_review,
                "render_review": render_review,
                "hard_rule_review": hard_rule_review,
                "plan_review_summary_input": plan_summary,
                "render_review_summary_input": render_summary,
                "repair_report": plan.get("repair_report", {}),
                "early_stop_reason": "review_failed",
                "review_error": review_error,
                "feedback_used_for_this_attempt": feedback,
                "ppt_file": str(attempt_output),
                "run_id": run_context.run_id,
            }
            eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            manifest["artifacts"]["eval_jsons"].append(manifest_relpath(run_context, eval_path))
            shutil.copyfile(attempt_output, final_output)
            manifest["finished_at"] = datetime.now().isoformat(timespec="seconds")
            manifest["status"] = "review_failed"
            manifest["result"] = {
                "passed": False,
                "final_score": 0,
                "attempt_count": attempt,
                "early_stop_reason": "review_failed",
            }
            write_run_manifest(run_context, manifest)
            append_run_log(run_context, f"run_finished status=review_failed attempt={attempt} error={review_error}")
            print(f"[EVAL] review stage failed: {review_error}")
            print(f"[FINAL] Use file: {final_output}")
            print("[FINAL] Early stop reason: review_failed")
            break
        merged_issues = [f"[plan-review] {x}" for x in plan_review.get("issues", [])] + [
            f"[render-review] {x}" for x in render_review.get("issues", [])
        ] + [
            f"[hard-rule] {x}" for x in hard_rule_review.get("issues", [])
        ]
        merged_suggestions = [f"[plan-review] {x}" for x in plan_review.get("suggestions", [])] + [
            f"[render-review] {x}" for x in render_review.get("suggestions", [])
        ] + [
            f"[hard-rule] {x}" for x in hard_rule_review.get("suggestions", [])
        ]
        last_eval = {
            "passed": bool(plan_review.get("passed", False)) and bool(render_review.get("passed", False)) and bool(hard_rule_review.get("passed", False)),
            "score": min(int(plan_review.get("score", 0)), int(render_review.get("score", 0)), int(hard_rule_review.get("score", 0))),
            "issues": merged_issues,
            "suggestions": merged_suggestions,
            "summary": (
                f"plan-review: {plan_review.get('summary','')}; "
                f"render-review: {render_review.get('summary','')}; "
                f"hard-rule: {hard_rule_review.get('summary','')}"
            ).strip(),
            "plan_review": plan_review,
            "render_review": render_review,
            "hard_rule_review": hard_rule_review,
        }
        current_score = int(last_eval.get("score", 0))
        if current_score > best_score_seen:
            best_score_seen = current_score
            score_stagnant_rounds = 0
        else:
            score_stagnant_rounds += 1
        current_issue_set = set(str(x).strip() for x in last_eval.get("issues", []) if str(x).strip())
        early_stop_reason = ""
        if score_stagnant_rounds >= 3:
            early_stop_reason = "score_not_improved_for_3_rounds"
        elif prev_issue_set and prev_issue_set.issubset(current_issue_set) and len(current_issue_set) > len(prev_issue_set):
            early_stop_reason = "issues_not_resolved_and_increased"

        eval_path = run_context.eval_dir / f"eval_attempt{attempt}.json"
        eval_payload = {
            "attempt": attempt,
            "max_attempts": max_attempts,
            "passed": last_eval.get("passed", False),
            "score": last_eval.get("score", 0),
            "summary": last_eval.get("summary", ""),
            "issues": last_eval.get("issues", []),
            "suggestions": last_eval.get("suggestions", []),
            "plan_review": plan_review,
            "render_review": render_review,
            "hard_rule_review": hard_rule_review,
            "plan_review_summary_input": plan_summary,
            "render_review_summary_input": render_summary,
            "repair_report": plan.get("repair_report", {}),
            "early_stop_reason": early_stop_reason,
            "feedback_used_for_this_attempt": feedback,
            "ppt_file": str(attempt_output),
            "run_id": run_context.run_id,
        }
        eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["artifacts"]["eval_jsons"].append(manifest_relpath(run_context, eval_path))
        manifest["result"] = {
            "passed": bool(last_eval.get("passed", False)),
            "final_score": int(last_eval.get("score", 0)),
            "attempt_count": attempt,
            "early_stop_reason": early_stop_reason,
        }
        manifest["status"] = "passed" if last_eval.get("passed", False) else "running"
        write_run_manifest(run_context, manifest)
        append_run_log(
            run_context,
            f"attempt_evaluated attempt={attempt} passed={last_eval.get('passed', False)} score={last_eval.get('score', 0)} early_stop={early_stop_reason or 'none'}",
        )

        print(
            f"[EVAL] attempt={attempt}/{max_attempts}, passed={last_eval['passed']}, score={last_eval['score']}, "
            f"plan_passed={plan_review.get('passed', False)}, render_passed={render_review.get('passed', False)}, "
            f"hard_rule_passed={hard_rule_review.get('passed', False)}"
        )
        if last_eval.get("summary"):
            print(f"[EVAL] summary: {last_eval['summary']}")
        if early_stop_reason:
            print(f"[EVAL] early stop triggered: {early_stop_reason}")

        if last_eval["passed"] or attempt == max_attempts or bool(early_stop_reason):
            shutil.copyfile(attempt_output, final_output)
            manifest["finished_at"] = datetime.now().isoformat(timespec="seconds")
            manifest["status"] = (
                "passed"
                if last_eval["passed"]
                else ("stopped_early" if early_stop_reason else "max_attempts_reached")
            )
            manifest["result"] = {
                "passed": bool(last_eval.get("passed", False)),
                "final_score": int(last_eval.get("score", 0)),
                "attempt_count": attempt,
                "early_stop_reason": early_stop_reason,
            }
            write_run_manifest(run_context, manifest)
            append_run_log(run_context, f"run_finished status={manifest['status']} attempt={attempt}")
            print(f"[FINAL] Use file: {final_output}")
            if early_stop_reason:
                print(f"[FINAL] Early stop reason: {early_stop_reason}")
            if not last_eval["passed"]:
                print("[FINAL] Reached max attempts; latest suggestions:")
                for s in last_eval.get("suggestions", []):
                    print(f"- {s}")
            break

        issues = last_eval.get("issues", [])
        suggestions = last_eval.get("suggestions", [])
        feedback = "\n".join([f"Issue: {x}" for x in issues] + [f"Suggestion: {x}" for x in suggestions]).strip()
        prev_issue_set = current_issue_set


if __name__ == "__main__":
    main()


