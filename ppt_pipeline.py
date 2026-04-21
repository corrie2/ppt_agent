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
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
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
    metadata_confidence: float = 0.0
    page_num: int = 0
    extraction_method: str = ""
    local_alignment_score: float = 0.0
    duplicate_group_id: str = ""
    debug_info: Dict[str, Any] = field(default_factory=dict)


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


def validate_run_id_value(run_id_value: str, *, allow_empty: bool = False) -> str:
    run_id = str(run_id_value or "").strip()
    if not run_id:
        if allow_empty:
            return ""
        raise ValueError("--run-id/--resume-run-id must not be empty.")
    if run_id in {".", ".."}:
        raise ValueError(f"Invalid run id: {run_id!r}")
    if Path(run_id).name != run_id or "/" in run_id or "\\" in run_id:
        raise ValueError(f"Run id must be a single directory name under artifacts/runs: {run_id!r}")
    if re.search(r"[:*?\"<>|]", run_id):
        raise ValueError(f"Run id contains characters that are unsafe on Windows: {run_id!r}")
    return run_id


def validate_artifact_root_path(artifact_root_value: str | Path) -> Path:
    requested_path = Path(artifact_root_value).expanduser()
    repo_root = AGENT_DIR.parent.resolve()
    allowed_artifact_root = DEFAULT_ARTIFACT_ROOT.resolve()
    if requested_path.is_absolute():
        artifact_root = requested_path.resolve()
    else:
        cwd_relative_candidate = (Path.cwd() / requested_path).resolve()
        repo_relative_candidate = (repo_root / requested_path).resolve()
        artifact_root = None
        for candidate in [cwd_relative_candidate, repo_relative_candidate]:
            try:
                candidate.relative_to(allowed_artifact_root)
                artifact_root = candidate
                break
            except ValueError:
                continue
        if artifact_root is None:
            if requested_path.parts and requested_path.parts[0].lower() == allowed_artifact_root.name.lower():
                artifact_root = (allowed_artifact_root.parent / requested_path).resolve()
            else:
                artifact_root = (allowed_artifact_root / requested_path).resolve()
    try:
        artifact_root.relative_to(allowed_artifact_root)
    except ValueError:
        raise ValueError(f"All outputs must stay under artifacts: {allowed_artifact_root}")
    return artifact_root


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
    artifact_root = validate_artifact_root_path(artifact_root_raw)
    explicit_run_id = validate_run_id_value(str(getattr(args, "run_id", "") or ""), allow_empty=True)
    run_id = explicit_run_id or build_run_id(args.title, provider, model)
    runs_root = (artifact_root / "runs").resolve()
    run_dir = (runs_root / run_id).resolve()
    try:
        run_dir.relative_to(runs_root)
    except ValueError:
        raise ValueError(f"Run directory must stay under artifacts/runs: {run_dir}")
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
        "metadata_confidence": asset.metadata_confidence,
        "page_num": asset.page_num,
        "extraction_method": asset.extraction_method,
        "local_alignment_score": asset.local_alignment_score,
        "duplicate_group_id": asset.duplicate_group_id,
        "debug_info": asset.debug_info,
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


def localize_terms_for_language(text: str, language: str) -> str:
    s = str(text or "")
    if not s:
        return ""
    if is_zh_language(language):
        replacements = {
            "prohibitive": "代价过高",
            "partition-based": "分区式",
            "greedy routing": "贪心路由",
            "posting list": "倒排列表",
            "bounding box": "边界框",
        }
        for src, dst in replacements.items():
            s = re.sub(rf"\b{re.escape(src)}\b", dst, s, flags=re.IGNORECASE)
    return s


def compress_data_structure_text(text: str, module_code: str, language: str) -> str:
    cleaned = clean_sentence_fragment(localize_terms_for_language(text, language))
    if not cleaned:
        return ""
    max_chars = 130 if str(module_code or "").upper() == "B" else 180
    cleaned = re.sub(r"[\uFF08\u0028][^\uFF09\u0029]{36,}[\uFF09\u0029]", "", cleaned)
    replacement = "\u5173\u952e\u5b57\u6bb5\u89c1\u5b9e\u73b0\u7ec6\u8282\u3002" if is_zh_language(language) else "Key fields are omitted on-slide for brevity."
    cleaned = re.sub(r"(?:\u5173\u952e\u5b57\u6bb5\u5305\u62ec|\u5b57\u6bb5\u5305\u62ec)[:\uFF1A].*", replacement, cleaned)
    cleaned = re.sub(r"(?:split_dim|split_val|left_child|right_child|label_bitmap|posting_lists).*", replacement, cleaned, flags=re.IGNORECASE)
    return truncate_text(cleaned, max_chars)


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
        module_code = str(mod.get("module_code", "")).upper()
        for slide in mod.get("slides", []):
            use_image = parse_bool_flag(slide.get("use_image", True), default=True)
            bullets = slide.get("bullets", []) if isinstance(slide.get("bullets", []), list) else []
            bullets = [localize_terms_for_language(str(item), language) for item in bullets]
            core_message = compress_core_message(localize_terms_for_language(str(slide.get("core_message", "")), language))
            innovation = truncate_text(clean_sentence_fragment(localize_terms_for_language(str(slide.get("innovation_detail", "")), language)), 190)
            experiment_conclusion = truncate_text(clean_sentence_fragment(localize_terms_for_language(str(slide.get("experiment_conclusion", "")), language)), 160)
            polished_bullets = polish_bullets(bullets, core_message, innovation, experiment_conclusion, use_image)
            if polished_bullets:
                slide["bullets"] = polished_bullets
                if not core_message:
                    core_message = polished_bullets[0]
            title = derive_better_title(
                localize_terms_for_language(str(slide.get("title", "")), language),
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
            slide["core_message"] = core_message or truncate_text(clean_sentence_fragment(localize_terms_for_language(str(slide.get("core_message", "")), language)), 92)
            slide["innovation_detail"] = innovation
            slide["experiment_conclusion"] = experiment_conclusion
            slide["data_structure_explanation"] = compress_data_structure_text(
                str(slide.get("data_structure_explanation", "")),
                module_code,
                language,
            )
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


def extract_figure_ids(text: str) -> List[str]:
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


def display_figure_id(figure_id: str) -> str:
    normalized = guess_figure_id(figure_id)
    if not normalized:
        return str(figure_id or "").strip()
    prefix, _, idx = normalized.partition(" ")
    return f"{prefix.title()} {idx}"


def reconcile_caption_figure_id(caption: str, figure_id: str) -> str:
    caption_text = str(caption or "").strip()
    normalized_id = guess_figure_id(figure_id)
    if not caption_text or not normalized_id:
        return caption_text
    caption_ids = extract_figure_ids(caption_text)
    if not caption_ids or normalized_id in caption_ids:
        return caption_text
    replacement = display_figure_id(normalized_id)
    return re.sub(
        r"\b(fig(?:ure)?|table|tab)[\s._-]*([0-9]{1,3}[a-z]?)\b",
        replacement,
        caption_text,
        flags=re.IGNORECASE,
    )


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
            and is_meaningful_section_title(heading_match.group(1).strip())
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
            current_title = sanitize_section_title(heading_match.group(1).strip()) or current_title
            continue
        buffer.append(line)
    if buffer:
        sections.append((current_title, "\n".join(buffer).strip()))
    if not sections:
        sections.append(("paper_overview", str(text or "").strip()))
    return sections


def is_meaningful_section_title(title: str) -> bool:
    title_s = str(title or "").strip()
    if not title_s:
        return False
    if len(title_s) > 80:
        return False
    if len(re.findall(r"[.!?,:;]", title_s)) >= 2:
        return False
    if re.fullmatch(r"[\d.\-_/ ]+", title_s):
        return False
    alpha_or_zh = len(re.findall(r"[A-Za-z\u4e00-\u9fff]", title_s))
    digit_count = len(re.findall(r"\d", title_s))
    if alpha_or_zh <= 0:
        return False
    if digit_count > alpha_or_zh * 2 + 2:
        return False
    lowered = title_s.lower()
    if lowered in {"figure", "table", "page", "ppt", "none"}:
        return False
    english_tokens = re.findall(r"[A-Za-z]+", title_s)
    zh_chars = re.findall(r"[\u4e00-\u9fff]", title_s)
    if len(english_tokens) >= 8:
        lowered_tokens = [tok.lower() for tok in english_tokens]
        stopword_hits = sum(
            1
            for tok in lowered_tokens
            if tok in {
                "the", "a", "an", "for", "to", "of", "and", "or", "is", "are", "was", "were",
                "be", "been", "being", "that", "this", "these", "those", "must", "should",
                "can", "could", "would", "will", "with", "without", "from", "into", "by",
                "our", "their", "its", "than", "then",
            }
        )
        lowercase_initial_ratio = sum(1 for tok in english_tokens if tok[:1].islower()) / max(1, len(english_tokens))
        if stopword_hits >= max(3, len(english_tokens) // 3) and lowercase_initial_ratio >= 0.7:
            return False
    if len(zh_chars) >= 18 and not re.search(r"[：:·\-]", title_s):
        return False
    return True


def sanitize_section_title(title: str) -> str:
    title_s = re.sub(r"\s+", " ", str(title or "").strip())
    return title_s if is_meaningful_section_title(title_s) else ""


def metadata_confidence_cap(source_kind: str, extraction_method: str, cached_caption: bool, source_section: str) -> float:
    source_lower = str(source_kind or "").strip().lower()
    extraction_lower = str(extraction_method or "").strip().lower()
    if source_lower == "paper_pdf_extract":
        if extraction_lower == "embedded":
            return 0.9 if cached_caption else (0.78 if source_section else 0.68)
        if extraction_lower == "rendered_main_crop":
            return 0.74 if source_section else 0.64
        if extraction_lower == "rendered_region":
            return 0.68 if source_section else 0.58
        return 0.72 if source_section else 0.62
    if source_lower == "local_dir":
        return 0.84 if cached_caption else (0.72 if source_section else 0.62)
    if source_lower == "reference_ppt_extract":
        return 0.8 if cached_caption else 0.66
    return 0.82 if cached_caption else (0.7 if source_section else 0.6)


def clean_figure_mention_caption(snippet: str, figure_id: str) -> Tuple[str, float]:
    snippet_s = re.sub(r"\s+", " ", str(snippet or "").strip())
    if not snippet_s:
        return "", 0.0
    normalized_id = guess_figure_id(figure_id)
    if normalized_id:
        pattern = re.compile(
            rf"[^.!?;\n]{{0,100}}(?:{re.escape(display_figure_id(normalized_id))}|{re.escape(normalized_id)}|fig(?:ure)?\s*\.?\s*{re.escape(normalized_id.split(' ', 1)[1])}|table\s*\.?\s*{re.escape(normalized_id.split(' ', 1)[1])})[^.!?;\n]{{0,140}}",
            flags=re.IGNORECASE,
        )
        match = pattern.search(snippet_s)
        if match:
            snippet_s = match.group(0).strip(" ,;:-")
    snippet_s = re.sub(r"^(see|shown in|as shown in|refer to)\s+", "", snippet_s, flags=re.IGNORECASE)
    snippet_s = truncate_text(snippet_s, 180)
    confidence = 0.0
    if normalized_id and normalized_id.lower() in snippet_s.lower():
        confidence += 0.28
    if any(k in snippet_s.lower() for k in ("shows", "illustrates", "compares", "reports", "demonstrates", "depicts", "表明", "展示", "对比", "给出", "显示")):
        confidence += 0.26
    if len(tokenize_text(snippet_s)) >= 6:
        confidence += 0.18
    if len(snippet_s) >= 30:
        confidence += 0.14
    if re.search(r"\b\d+(?:\.\d+)?\b", snippet_s):
        confidence += 0.08
    return snippet_s, min(0.9, confidence)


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
        cleaned_caption, confidence = clean_figure_mention_caption(snippet, figure_id)
        if figure_id not in mentions or confidence > float(mentions[figure_id].get("confidence", 0.0)) or len(cleaned_caption) > len(mentions[figure_id].get("caption", "")):
            mentions[figure_id] = {"caption": cleaned_caption, "confidence": confidence}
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


def configure_pytesseract_command(pytesseract_module) -> bool:
    candidates = []
    env_cmd = str(os.getenv("TESSERACT_CMD", "") or "").strip()
    if env_cmd:
        candidates.append(Path(env_cmd).expanduser())
    candidates.extend(
        [
            Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR" / "tesseract.exe",
            Path(os.getenv("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
            Path(os.getenv("ProgramFiles", r"C:\Program Files")) / "Tesseract-OCR" / "tesseract.exe",
            Path(os.getenv("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Tesseract-OCR" / "tesseract.exe",
            DEFAULT_ARTIFACT_ROOT / "tools" / "Tesseract-OCR" / "tesseract.exe",
        ]
    )
    for candidate in candidates:
        if candidate and candidate.exists():
            pytesseract_module.pytesseract.tesseract_cmd = str(candidate)
            return True
    return False


def extract_image_ocr_text(path: Path, max_chars: int = IMAGE_OCR_BUDGET) -> str:
    try:
        import pytesseract  # type: ignore
    except Exception:
        return ""
    configure_pytesseract_command(pytesseract)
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


def infer_extraction_method(path: Path, source_kind: str, cached: Optional[dict] = None) -> str:
    if cached and str(cached.get("extraction_method", "")).strip():
        return str(cached.get("extraction_method", "")).strip()
    lower = str(path).replace("\\", "/").lower()
    if source_kind == "paper_pdf_extract":
        if "/rendered_pages/" in lower and "_region" in path.stem.lower():
            return "rendered_region"
        if "/rendered_pages/" in lower:
            return "rendered_main_crop"
        return "embedded"
    if source_kind == "reference_ppt_extract":
        return "reference_ppt"
    if source_kind == "local_dir":
        return "local_dir"
    if source_kind == "web":
        return "web"
    if source_kind == "self_drawn_canvas":
        return "canvas"
    if source_kind == "generated":
        return "generated"
    return source_kind or "unknown"


def average_hash_bits(path: Path, size: int = 8) -> str:
    try:
        with PILImage.open(str(path)) as img:
            gray = img.convert("L").resize((size, size))
            pixels = list(gray.getdata())
        avg = sum(pixels) / max(1, len(pixels))
        return "".join("1" if px >= avg else "0" for px in pixels)
    except Exception:
        return ""


def difference_hash_bits(path: Path, size: int = 8) -> str:
    try:
        with PILImage.open(str(path)) as img:
            gray = img.convert("L").resize((size + 1, size))
            bits: List[str] = []
            for y in range(size):
                for x in range(size):
                    left = gray.getpixel((x, y))
                    right = gray.getpixel((x + 1, y))
                    bits.append("1" if left >= right else "0")
        return "".join(bits)
    except Exception:
        return ""


def hash_hamming_distance(a: str, b: str) -> int:
    if not a or not b or len(a) != len(b):
        return 9999
    return sum(1 for x, y in zip(a, b) if x != y)


def image_visual_stats(path: Path) -> dict:
    try:
        with PILImage.open(str(path)) as img:
            rgb = img.convert("RGB")
            gray = img.convert("L")
            width, height = rgb.size
            area = width * height
            aspect_ratio = max(width / max(1, height), height / max(1, width))
            colors = rgb.getcolors(maxcolors=512)
            color_count = 512 if colors is None else len(colors)
            unique_gray = gray.getcolors(maxcolors=64)
            gray_count = 64 if unique_gray is None else len(unique_gray)
            bin_img = gray.point(lambda px: 255 if px < 232 else 0)
            row_dark_ratios: List[float] = []
            col_dark_ratios: List[float] = []
            for y in range(height):
                dark = 0
                for x in range(width):
                    if bin_img.getpixel((x, y)):
                        dark += 1
                row_dark_ratios.append(dark / max(1, width))
            for x in range(width):
                dark = 0
                for y in range(height):
                    if bin_img.getpixel((x, y)):
                        dark += 1
                col_dark_ratios.append(dark / max(1, height))
            text_like_rows = sum(1 for ratio in row_dark_ratios if 0.015 <= ratio <= 0.22)
            text_like_cols = sum(1 for ratio in col_dark_ratios if 0.015 <= ratio <= 0.24)
            dense_rows = sum(1 for ratio in row_dark_ratios if ratio >= 0.42)
            dense_cols = sum(1 for ratio in col_dark_ratios if ratio >= 0.42)
            horizontal_runs = sum(1 for idx in range(1, len(row_dark_ratios)) if abs(row_dark_ratios[idx] - row_dark_ratios[idx - 1]) <= 0.02)
            vertical_runs = sum(1 for idx in range(1, len(col_dark_ratios)) if abs(col_dark_ratios[idx] - col_dark_ratios[idx - 1]) <= 0.02)
            text_fragment_score = rendered_crop_text_fragment_score(path)
            table_like_score = min(
                1.0,
                0.48 * (dense_rows / max(1, height)) +
                0.32 * (dense_cols / max(1, width)) +
                0.20 * (text_like_rows / max(1, height)),
            )
            diagram_like_score = min(
                1.0,
                0.34 * (gray_count / 24.0) +
                0.24 * (vertical_runs / max(1, width)) +
                0.24 * (horizontal_runs / max(1, height)) +
                0.18 * (1.0 - min(1.0, text_fragment_score)),
            )
            paragraph_like_score = min(
                1.0,
                0.52 * (text_like_rows / max(1, height)) +
                0.24 * (horizontal_runs / max(1, height)) +
                0.24 * (1.0 - min(1.0, dense_cols / max(1, width))),
            )
            return {
                "width": width,
                "height": height,
                "area": area,
                "aspect_ratio": aspect_ratio,
                "color_count": color_count,
                "gray_count": gray_count,
                "text_fragment_score": round(float(text_fragment_score), 4),
                "table_like_score": round(float(table_like_score), 4),
                "diagram_like_score": round(float(diagram_like_score), 4),
                "paragraph_like_score": round(float(paragraph_like_score), 4),
                "ahash": average_hash_bits(path),
                "dhash": difference_hash_bits(path),
            }
    except Exception:
        return {
            "width": 0,
            "height": 0,
            "area": 0,
            "aspect_ratio": 0.0,
            "color_count": 0,
            "gray_count": 0,
            "text_fragment_score": 0.0,
            "table_like_score": 0.0,
            "diagram_like_score": 0.0,
            "paragraph_like_score": 0.0,
            "ahash": "",
            "dhash": "",
        }


def analyze_image_candidate(path: Path, figure_type_hint: str = "", source_kind_hint: str = "") -> dict:
    stats = image_visual_stats(path)
    width = int(stats.get("width", 0))
    height = int(stats.get("height", 0))
    area = int(stats.get("area", 0))
    aspect_ratio = float(stats.get("aspect_ratio", 0.0))
    color_count = int(stats.get("color_count", 0))
    text_fragment_score = float(stats.get("text_fragment_score", 0.0))
    table_like_score = float(stats.get("table_like_score", 0.0))
    diagram_like_score = float(stats.get("diagram_like_score", 0.0))
    paragraph_like_score = float(stats.get("paragraph_like_score", 0.0))
    figure_type_lower = str(figure_type_hint or "").lower()
    source_kind_lower = str(source_kind_hint or "").lower()
    hard_drop_reason = ""
    soft_penalty = 0.0
    soft_flags: List[str] = []

    try:
        if path.stat().st_size < 250:
            hard_drop_reason = "file_too_small"
    except Exception:
        hard_drop_reason = "stat_failed"
    if not hard_drop_reason and (width < 90 or height < 90):
        hard_drop_reason = "dimension_too_small"
    if not hard_drop_reason and area < 30_000:
        hard_drop_reason = "area_too_small"
    if not hard_drop_reason and aspect_ratio > 14.0 and area < 120_000:
        hard_drop_reason = "aspect_ratio_too_extreme"
    if not hard_drop_reason and color_count <= 2 and area < 120_000 and diagram_like_score < 0.22 and table_like_score < 0.20:
        hard_drop_reason = "tiny_low_information_asset"
    if not hard_drop_reason and source_kind_lower == "paper_pdf_extract" and is_rendered_pdf_candidate(path):
        if text_fragment_score >= 0.62 and table_like_score < 0.42 and diagram_like_score < 0.36 and paragraph_like_score >= 0.55:
            hard_drop_reason = "paragraph_fragment_like"

    if color_count <= 3 and area < 320_000 and diagram_like_score < 0.45 and table_like_score < 0.35:
        soft_penalty += 0.05
        soft_flags.append("low_color_complexity")
    if aspect_ratio > 6.0 and diagram_like_score < 0.48 and figure_type_lower not in {"system_architecture", "method_diagram"}:
        soft_penalty += 0.04
        soft_flags.append("elongated_shape")
    if area < 110_000 and table_like_score < 0.42 and diagram_like_score < 0.36:
        soft_penalty += 0.05
        soft_flags.append("small_area_candidate")
    if text_fragment_score >= 0.40 and table_like_score < 0.48 and diagram_like_score < 0.40:
        soft_penalty += 0.08
        soft_flags.append("text_fragment_risk")
    if table_like_score >= 0.42 or diagram_like_score >= 0.42:
        soft_penalty = max(0.0, soft_penalty - 0.05)

    decision = "drop" if hard_drop_reason else "keep"
    reason = hard_drop_reason or ("soft_penalty:" + ",".join(soft_flags) if soft_flags else "accepted")
    return {
        **stats,
        "hard_drop_reason": hard_drop_reason,
        "soft_penalty": round(float(max(0.0, min(0.22, soft_penalty))), 4),
        "soft_flags": soft_flags,
        "decision": decision,
        "reason": reason,
    }


def rendered_fragment_risk_score(
    analysis: dict,
    extraction_method: str = "",
    coverage_ratio: float = 1.0,
    region_count: int = 0,
) -> float:
    text_fragment_score = float(analysis.get("text_fragment_score", 0.0) or 0.0)
    paragraph_like_score = float(analysis.get("paragraph_like_score", 0.0) or 0.0)
    table_like_score = float(analysis.get("table_like_score", 0.0) or 0.0)
    diagram_like_score = float(analysis.get("diagram_like_score", 0.0) or 0.0)
    aspect_ratio = float(analysis.get("aspect_ratio", 0.0) or 0.0)
    method = str(extraction_method or "").lower()

    risk = 0.42 * text_fragment_score + 0.30 * paragraph_like_score
    if method == "rendered_main_crop":
        if coverage_ratio >= 0.85:
            risk += 0.14
        if aspect_ratio >= 1.65:
            risk += 0.12
        if aspect_ratio >= 2.25:
            risk += 0.08
        if region_count >= 1:
            risk += 0.1
    elif method == "rendered_region":
        if coverage_ratio <= 0.7:
            risk -= 0.08
    if table_like_score >= 0.24:
        risk -= 0.06
    if diagram_like_score >= 0.75:
        risk -= 0.05
    return max(0.0, min(1.0, risk))


def should_skip_rendered_main_crop(analysis: dict, coverage_ratio: float, region_count: int) -> bool:
    if region_count <= 0:
        return False
    risk = rendered_fragment_risk_score(
        analysis,
        extraction_method="rendered_main_crop",
        coverage_ratio=coverage_ratio,
        region_count=region_count,
    )
    text_fragment_score = float(analysis.get("text_fragment_score", 0.0) or 0.0)
    paragraph_like_score = float(analysis.get("paragraph_like_score", 0.0) or 0.0)
    aspect_ratio = float(analysis.get("aspect_ratio", 0.0) or 0.0)
    table_like_score = float(analysis.get("table_like_score", 0.0) or 0.0)
    if risk >= 0.5 and coverage_ratio >= 0.82 and aspect_ratio >= 1.55:
        return True
    if risk >= 0.54 and text_fragment_score >= 0.12 and paragraph_like_score >= 0.5 and table_like_score < 0.3:
        return True
    return False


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


def pick_best_section(sections: List[Tuple[str, str]], query_tokens: List[str]) -> Tuple[str, float]:
    best_title = ""
    best_score = -1.0
    for title, body in sections:
        clean_title = sanitize_section_title(title)
        if not clean_title:
            continue
        title_tokens = set(tokenize_text(clean_title))
        body_tokens = set(tokenize_text(body[:900]))
        title_hits = sum(1 for tok in query_tokens if tok in title_tokens)
        body_hits = sum(1 for tok in query_tokens if tok in body_tokens)
        score = 1.6 * title_hits + 0.45 * body_hits
        lowered = clean_title.lower()
        if any(k in lowered for k in ("experiment", "evaluation", "result", "analysis", "method", "architecture", "实验", "结果", "分析", "方法", "架构")):
            score += 0.12
        if score > best_score:
            best_score = score
            best_title = clean_title
    confidence = 0.0
    if best_title:
        confidence = min(0.85, 0.22 + max(0.0, best_score) * 0.18)
    return best_title, confidence


def find_best_paper_context(path: Path, tokens: List[str], figure_id: str, papers_index: List[dict]) -> Tuple[str, str, str, float]:
    best_paper = ""
    best_section = ""
    best_caption = ""
    best_confidence = 0.0
    best_score = -1.0
    query_tokens = normalize_keywords(tokens + tokenize_text(figure_id))
    for paper in papers_index:
        score = 0.0
        mention = paper["figure_mentions"].get(figure_id.lower()) if figure_id else None
        if mention:
            score += 1.2 + float(mention.get("confidence", 0.0))
        paper_tokens = set(tokenize_text(paper["paper_stem"]))
        stem_hits = sum(1 for tok in tokens if tok in paper_tokens)
        score += 0.25 * stem_hits
        section_title, section_confidence = pick_best_section(paper["sections"], query_tokens)
        score += section_confidence
        caption_text = str((mention or {}).get("caption", "")).strip()
        caption_confidence = float((mention or {}).get("confidence", 0.0) or 0.0)
        if guess_figure_id(figure_id) and caption_text and guess_figure_id(figure_id) not in caption_text.lower():
            caption_confidence *= 0.75
        confidence = min(0.95, 0.18 + 0.2 * stem_hits + 0.42 * caption_confidence + 0.32 * section_confidence)
        if score > best_score:
            best_score = score
            best_paper = paper["paper_name"]
            best_section = section_title
            best_caption = caption_text
            best_confidence = confidence
    return best_paper, best_section, best_caption, best_confidence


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
        "metadata_confidence": asset.metadata_confidence,
        "page_num": asset.page_num,
        "extraction_method": asset.extraction_method,
        "local_alignment_score": asset.local_alignment_score,
        "duplicate_group_id": asset.duplicate_group_id,
        "debug_info": asset.debug_info,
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
    metadata_confidence = 0.25
    page_num = 0
    extraction_method = infer_extraction_method(path, source_kind, cached)
    local_alignment_score = 0.0
    duplicate_group_id = ""
    debug_info = analyze_image_candidate(path, "", source_kind)
    cached_caption_present = False
    if cached:
        caption = str(cached.get("caption", "")).strip()
        cached_caption_present = bool(caption)
        ocr_text = str(cached.get("ocr_text", "")).strip()
        figure_type = str(cached.get("figure_type", "unknown")).strip() or "unknown"
        source_paper = str(cached.get("source_paper", "")).strip()
        source_section = str(cached.get("source_section", "")).strip()
        figure_id = str(cached.get("figure_id", figure_id)).strip() or figure_id
        keywords = [str(x).strip() for x in cached.get("keywords", []) if str(x).strip()]
        source_kind = str(cached.get("source_kind", source_kind)).strip() or source_kind
        metadata_confidence = float(cached.get("metadata_confidence", metadata_confidence) or metadata_confidence)
        page_num = int(cached.get("page_num", 0) or 0)
        extraction_method = infer_extraction_method(path, source_kind, cached)
        local_alignment_score = float(cached.get("local_alignment_score", 0.0) or 0.0)
        duplicate_group_id = str(cached.get("duplicate_group_id", "") or "").strip()
        cached_debug = cached.get("debug_info", {}) if isinstance(cached.get("debug_info", {}), dict) else {}
        debug_info = {**debug_info, **cached_debug}
        try:
            quality_score = float(cached.get("quality_score", quality_score))
        except Exception:
            quality_score = estimate_image_quality_score(path)
    if not source_paper or not caption or not source_section:
        fallback_paper, fallback_section, fallback_caption, fallback_confidence = find_best_paper_context(path, tokens, figure_id, papers_index)
        if not source_paper:
            source_paper = fallback_paper
        if not source_section and fallback_confidence >= 0.45 and sanitize_section_title(fallback_section):
            source_section = fallback_section
        if not caption and fallback_confidence >= 0.5:
            caption = fallback_caption
        if fallback_paper or fallback_section or fallback_caption:
            metadata_confidence = max(metadata_confidence, min(0.78, fallback_confidence))
    if not caption:
        caption = prettify_stem(path.stem)
        metadata_confidence = max(metadata_confidence, 0.35)
    if not ocr_text:
        ocr_text = extract_image_ocr_text(path)
    elif ocr_text:
        metadata_confidence = max(metadata_confidence, 0.5)
    if not keywords:
        keywords = normalize_keywords(tokens + tokenize_text(caption) + tokenize_text(ocr_text) + tokenize_text(source_section))
    figure_type = infer_figure_type(path.stem, caption, ocr_text, " ".join(keywords), source_section, figure_type)
    if caption and cached and str(cached.get("caption", "")).strip():
        metadata_confidence = max(metadata_confidence, 0.9)
    elif caption and figure_id:
        metadata_confidence = max(metadata_confidence, 0.72 if source_section else 0.64)
    elif caption:
        metadata_confidence = max(metadata_confidence, 0.52 if source_section else 0.42)
    if source_section and not sanitize_section_title(source_section):
        source_section = ""
        metadata_confidence = min(metadata_confidence, 0.5)
    if source_paper and not source_section and not caption:
        metadata_confidence = min(metadata_confidence, 0.42)
    metadata_confidence = min(
        metadata_confidence,
        metadata_confidence_cap(
            source_kind=source_kind,
            extraction_method=extraction_method,
            cached_caption=cached_caption_present,
            source_section=source_section,
        ),
    )
    quality_score = max(0.0, min(0.95, quality_score - float(debug_info.get("soft_penalty", 0.0))))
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
        metadata_confidence=metadata_confidence,
        page_num=page_num,
        extraction_method=extraction_method,
        local_alignment_score=local_alignment_score,
        duplicate_group_id=duplicate_group_id,
        debug_info=debug_info,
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


def is_loadable_image_file(path: Path) -> bool:
    try:
        with PILImage.open(str(path)) as img:
            img.verify()
        return True
    except Exception:
        return False


def collect_images(images_dir: Path, papers: List[PaperDoc]) -> List[ImageAsset]:
    allowed = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
    images: List[ImageAsset] = []
    papers_index = prepare_paper_index(papers)
    for p in sorted(images_dir.rglob("*")):
        if p.suffix.lower() not in allowed:
            continue
        if not is_loadable_image_file(p):
            print(f"[IMAGE-FILTER] Skip unreadable image file: {p}")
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
    return str(analyze_image_candidate(path, figure_type_hint, infer_image_source_kind(path)).get("hard_drop_reason", "") or "")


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


def estimate_pdf_page_visual_complexity(page) -> dict:
    try:
        contents = page.get_contents()
        if not contents:
            return {"draw_ops": 0, "path_ops": 0, "byte_len": 0, "complexity": 0.0}
        if isinstance(contents, list):
            raw = b"".join((item.get_data() if hasattr(item, "get_data") else b"") for item in contents)
        else:
            raw = contents.get_data() if hasattr(contents, "get_data") else b""
        text = raw.decode("latin-1", errors="ignore")
        draw_ops = len(re.findall(r"(?<!\S)(?:Do|re|m|l|c|v|y|S|s|f|B|b)(?!\S)", text))
        path_ops = len(re.findall(r"(?<!\S)(?:re|m|l|c|v|y)(?!\S)", text))
        complexity = min(1.0, 0.015 * draw_ops + 0.006 * path_ops + min(len(raw), 50_000) / 120_000.0)
        return {"draw_ops": draw_ops, "path_ops": path_ops, "byte_len": len(raw), "complexity": round(float(complexity), 4)}
    except Exception:
        return {"draw_ops": 0, "path_ops": 0, "byte_len": 0, "complexity": 0.0}


def should_render_pdf_page_fallback(page_text: str, embedded_image_count: int, form_xobject_count: int, visual_stats: Optional[dict] = None) -> bool:
    text_lower = str(page_text or "").lower()
    hint_hits = sum(1 for hint in PDF_RENDER_FIGURE_HINTS if hint in text_lower)
    has_table_marker = bool(re.search(r"\btable\s+\d+\b", text_lower))
    has_figure_marker = bool(re.search(r"\bfig(?:ure)?\s*\.?\s*\d+\b", text_lower))
    visual_stats = visual_stats or {}
    draw_ops = int(visual_stats.get("draw_ops", 0))
    path_ops = int(visual_stats.get("path_ops", 0))
    complexity = float(visual_stats.get("complexity", 0.0))
    visual_hint = complexity >= 0.52 or draw_ops >= 18 or path_ops >= 10
    mention_hint = has_figure_marker or has_table_marker or hint_hits >= 2
    if embedded_image_count == 0 and form_xobject_count >= 8:
        return True
    if embedded_image_count == 0 and has_table_marker:
        return True
    if embedded_image_count == 0 and has_figure_marker and form_xobject_count >= 2 and hint_hits >= 1:
        return True
    if embedded_image_count == 0 and mention_hint and visual_hint:
        return True
    if embedded_image_count == 0 and form_xobject_count >= 2 and visual_hint:
        return True
    if embedded_image_count <= 1 and form_xobject_count >= 20:
        return True
    if embedded_image_count == 0 and complexity >= 0.72:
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
            visual_stats = estimate_pdf_page_visual_complexity(page)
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
                quality_score = max(0.0, estimate_image_quality_score(dst) - float(analyze_image_candidate(dst, "", "paper_pdf_extract").get("soft_penalty", 0.0)))
                sidecar_payload = {
                    "caption": "",
                    "ocr_text": "",
                    "figure_type": "unknown",
                    "source_paper": paper_path.name,
                    "source_section": "",
                    "figure_id": "",
                    "keywords": [],
                    "source_kind": "paper_pdf_extract",
                    "quality_score": quality_score,
                    "metadata_confidence": 0.42,
                    "page_num": page_idx,
                    "extraction_method": "embedded",
                    "debug_info": {
                        **analyze_image_candidate(dst, "", "paper_pdf_extract"),
                        "source": "paper_pdf_extract",
                        "page_num": page_idx,
                        "extraction_method": "embedded",
                        "keep": True,
                        "drop_reason": "",
                    },
                }
                image_sidecar_path(dst).write_text(json.dumps(sidecar_payload, ensure_ascii=False, indent=2), encoding="utf-8")
                extracted.append(dst)
                copied += 1
                if copied >= max_images_per_paper:
                    break
            if should_render_pdf_page_fallback(page_text, len(images), form_xobject_count, visual_stats):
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
                    "metadata_confidence": 0.72 if figure_id else 0.58,
                    "page_num": page_no,
                    "extraction_method": "rendered_main_crop",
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
                        base_area = max(1, base_width * base_height)
                    filtered_regions: List[Path] = []
                    dominant_region = False
                    if region_paths:
                        for region_path in region_paths:
                            try:
                                with PILImage.open(str(region_path)) as region_img:
                                    region_width, region_height = region_img.size
                                region_area = max(1, region_width * region_height)
                            except Exception:
                                region_area = 0
                            region_analysis = analyze_image_candidate(region_path, figure_type, "paper_pdf_extract")
                            if region_analysis.get("hard_drop_reason"):
                                region_path.unlink(missing_ok=True)
                                continue
                            coverage_ratio = region_area / max(1, base_area)
                            if coverage_ratio < 0.10 and region_analysis.get("table_like_score", 0.0) < 0.48 and region_analysis.get("diagram_like_score", 0.0) < 0.48:
                                region_path.unlink(missing_ok=True)
                                continue
                            if coverage_ratio >= 0.60 and len(region_paths) == 1:
                                dominant_region = True
                            filtered_regions.append(region_path)
                        region_paths = filtered_regions
                    if region_paths:
                        candidate_paths = [page_png] + region_paths
                    elif base_height >= int(base_width * 1.9):
                        candidate_paths = []
                    else:
                        candidate_paths = [page_png]
                except Exception:
                    candidate_paths = [page_png] + region_paths if region_paths else [page_png]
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
                    extraction_method = "rendered_main_crop"
                    for key, label in variant_captions.items():
                        if stem_lower.endswith(f"_{key}"):
                            sidecar_variant["caption"] = f"{label} from page {page_no}" if page_no else f"{label} from {paper_path.stem}"
                            extraction_method = "rendered_region"
                            break
                    quality_score = estimate_image_quality_score(candidate_path)
                    candidate_analysis = analyze_image_candidate(candidate_path, figure_type, "paper_pdf_extract")
                    try:
                        with PILImage.open(str(candidate_path)) as candidate_img:
                            coverage_ratio = round((candidate_img.size[0] * candidate_img.size[1]) / max(1, base_area), 4)
                    except Exception:
                        coverage_ratio = 0.0
                    fragment_risk = rendered_fragment_risk_score(
                        candidate_analysis,
                        extraction_method=extraction_method,
                        coverage_ratio=coverage_ratio,
                        region_count=len(region_paths),
                    )
                    if extraction_method == "rendered_main_crop" and should_skip_rendered_main_crop(
                        candidate_analysis,
                        coverage_ratio=coverage_ratio,
                        region_count=len(region_paths),
                    ):
                        candidate_path.unlink(missing_ok=True)
                        continue
                    quality_score = max(0.0, quality_score - float(candidate_analysis.get("soft_penalty", 0.0)))
                    quality_score = max(0.0, quality_score - 0.14 * fragment_risk)
                    try:
                        with PILImage.open(str(candidate_path)) as candidate_img:
                            width, height = candidate_img.size
                        if extraction_method == "rendered_main_crop" and height >= int(width * 2.1):
                            quality_score = max(0.0, quality_score - 0.08)
                    except Exception:
                        pass
                    sidecar_variant["quality_score"] = quality_score
                    sidecar_variant["extraction_method"] = extraction_method
                    sidecar_variant["metadata_confidence"] = 0.78 if figure_id else (0.62 if extraction_method == "rendered_main_crop" else 0.48)
                    sidecar_variant["debug_info"] = {
                        **candidate_analysis,
                        "source": "paper_pdf_extract",
                        "page_num": page_no,
                        "extraction_method": extraction_method,
                        "keep": True,
                        "drop_reason": "",
                        "coverage_ratio": coverage_ratio,
                        "fragment_risk": round(float(fragment_risk), 4),
                        "dominant_region_candidate": bool(extraction_method == "rendered_region" and len(region_paths) == 1 and dominant_region),
                    }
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


def source_priority_score(asset: ImageAsset) -> float:
    method = str(asset.extraction_method or "").lower()
    source_kind = str(asset.source_kind or "").lower()
    if method == "embedded":
        return 0.9
    if method == "local_dir":
        return 0.82
    if method == "rendered_main_crop":
        return 0.72
    if method == "rendered_region":
        return 0.56
    if method == "reference_ppt":
        return 0.44
    if source_kind == "local_dir":
        return 0.8
    if source_kind == "paper_pdf_extract":
        return 0.7
    if source_kind == "reference_ppt_extract":
        return 0.42
    if source_kind == "web":
        return 0.38
    if source_kind == "self_drawn_canvas":
        return 0.3
    if source_kind == "generated":
        return 0.24
    return 0.2


def duplicate_preference_score(asset: ImageAsset) -> float:
    debug = asset.debug_info or {}
    rendered_penalty = 0.0
    if asset.extraction_method == "rendered_region":
        rendered_penalty = 0.08
    elif asset.extraction_method == "rendered_main_crop":
        rendered_penalty = 0.03
    return (
        0.42 * source_priority_score(asset) +
        0.28 * float(asset.quality_score) +
        0.18 * float(asset.metadata_confidence) +
        0.08 * float(asset.local_alignment_score) +
        0.04 * float(debug.get("diagram_like_score", 0.0) + debug.get("table_like_score", 0.0)) -
        rendered_penalty
    )


def should_prefer_rendered_duplicate(candidate: ImageAsset, incumbent: ImageAsset) -> bool:
    candidate_method = str(candidate.extraction_method or "")
    incumbent_method = str(incumbent.extraction_method or "")
    if not candidate_method.startswith("rendered") or incumbent_method != "embedded":
        return False
    cand_debug = candidate.debug_info or {}
    inc_debug = incumbent.debug_info or {}
    candidate_area = max(1, int(cand_debug.get("area", 0) or 0))
    incumbent_area = max(1, int(inc_debug.get("area", 0) or 0))
    return (
        candidate_area >= int(incumbent_area * 1.35) and
        float(candidate.quality_score) >= float(incumbent.quality_score) - 0.03 and
        float(cand_debug.get("text_fragment_score", 0.0)) <= float(inc_debug.get("text_fragment_score", 0.0)) + 0.08
    )


def write_image_debug_report(report_path: Path, records: List[dict]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def dedupe_candidate_images(images: List[ImageAsset]) -> Tuple[List[ImageAsset], List[dict]]:
    deduped: List[ImageAsset] = []
    debug_records: List[dict] = []
    seen_sha1: set[str] = set()
    duplicate_group_index = 0
    for asset in images:
        debug = asset.debug_info or {}
        sha1 = ""
        try:
            sha1 = hashlib.sha1(asset.path.read_bytes()).hexdigest()
        except Exception:
            sha1 = ""
        ahash = str(debug.get("ahash", "") or "")
        dhash = str(debug.get("dhash", "") or "")
        if sha1 and sha1 in seen_sha1:
            duplicate_group_index += 1
            asset.duplicate_group_id = f"dup-{duplicate_group_index}"
            debug_records.append({"path": str(asset.path), "keep": False, "reason": "duplicate_sha1", "duplicate_group_id": asset.duplicate_group_id})
            continue
        duplicate_idx = -1
        for idx, incumbent in enumerate(deduped):
            inc_debug = incumbent.debug_info or {}
            same_visual = hash_hamming_distance(ahash, str(inc_debug.get("ahash", "") or "")) <= 6 and hash_hamming_distance(dhash, str(inc_debug.get("dhash", "") or "")) <= 8
            if not same_visual:
                continue
            duplicate_idx = idx
            break
        if duplicate_idx < 0:
            if sha1:
                seen_sha1.add(sha1)
            deduped.append(asset)
            continue
        incumbent = deduped[duplicate_idx]
        duplicate_group_index += 1
        group_id = incumbent.duplicate_group_id or asset.duplicate_group_id or f"dup-{duplicate_group_index}"
        incumbent.duplicate_group_id = group_id
        asset.duplicate_group_id = group_id
        keep_candidate = False
        if should_prefer_rendered_duplicate(asset, incumbent):
            keep_candidate = True
        elif should_prefer_rendered_duplicate(incumbent, asset):
            keep_candidate = False
        else:
            keep_candidate = duplicate_preference_score(asset) > duplicate_preference_score(incumbent)
        dropped = incumbent if keep_candidate else asset
        kept = asset if keep_candidate else incumbent
        kept.duplicate_group_id = group_id
        dropped.duplicate_group_id = group_id
        if keep_candidate:
            deduped[duplicate_idx] = asset
        debug_records.append(
            {
                "path": str(dropped.path),
                "keep": False,
                "reason": f"duplicate_visual_keep_{Path(kept.path).name}",
                "duplicate_group_id": group_id,
            }
        )
    return deduped, debug_records


def candidate_rank_score(asset: ImageAsset) -> float:
    debug = asset.debug_info or {}
    relevance_hint = float(debug.get("diagram_like_score", 0.0)) + float(debug.get("table_like_score", 0.0))
    fragment_penalty = 0.18 * float(debug.get("fragment_risk", 0.0) or 0.0)
    rendered_penalty = 0.06 if asset.extraction_method == "rendered_region" else (0.02 if asset.extraction_method == "rendered_main_crop" else 0.0)
    duplicate_penalty = 0.04 if asset.duplicate_group_id else 0.0
    return (
        0.28 * source_priority_score(asset) +
        0.26 * float(asset.quality_score) +
        0.2 * float(asset.metadata_confidence) +
        0.18 * float(max(asset.local_alignment_score, 0.0)) +
        0.08 * relevance_hint -
        fragment_penalty -
        rendered_penalty -
        duplicate_penalty
    )


def is_high_fragment_risk_asset(asset: ImageAsset) -> bool:
    debug = asset.debug_info or {}
    fragment_risk = float(debug.get("fragment_risk", 0.0) or 0.0)
    text_fragment_score = float(debug.get("text_fragment_score", 0.0) or 0.0)
    return (
        str(asset.extraction_method or "").lower() == "rendered_main_crop" and
        (fragment_risk >= 0.4 or (fragment_risk >= 0.32 and text_fragment_score >= 0.16))
    )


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
    deduped_by_path: List[ImageAsset] = []
    seen_paths: set[str] = set()
    for asset in images:
        key = str(asset.path.resolve()).lower()
        if key in seen_paths:
            continue
        seen_paths.add(key)
        deduped_by_path.append(asset)
    deduped, duplicate_debug = dedupe_candidate_images(deduped_by_path)
    deduped.sort(key=candidate_rank_score, reverse=True)
    debug_report_override = str(os.environ.get("PPT_IMAGE_DEBUG_REPORT", "") or "").strip()
    if debug_report_override:
        requested_report_path = Path(debug_report_override).expanduser()
        if requested_report_path.name != str(requested_report_path):
            report_path = validate_artifact_root_path(requested_report_path)
        else:
            report_path = extracted_dir.parent / requested_report_path.name
    else:
        report_path = extracted_dir.parent / "image_candidates_debug.jsonl"
    debug_records: List[dict] = []
    for asset in deduped:
        debug = asset.debug_info or {}
        debug_records.append(
            {
                "path": str(asset.path),
                "source": asset.source_kind,
                "page_num": asset.page_num,
                "extraction_method": asset.extraction_method,
                "width": debug.get("width", 0),
                "height": debug.get("height", 0),
                "area_ratio": debug.get("coverage_ratio", 0.0),
                "aspect_ratio": debug.get("aspect_ratio", 0.0),
                "color_count": debug.get("color_count", 0),
                "text_fragment_score": debug.get("text_fragment_score", 0.0),
                "table_like_score": debug.get("table_like_score", 0.0),
                "diagram_like_score": debug.get("diagram_like_score", 0.0),
                "fragment_risk": debug.get("fragment_risk", 0.0),
                "quality_score": asset.quality_score,
                "metadata_confidence": asset.metadata_confidence,
                "local_alignment_score": asset.local_alignment_score,
                "duplicate_group_id": asset.duplicate_group_id,
                "keep": True,
                "reason": "candidate_pool",
            }
        )
    debug_records.extend(duplicate_debug)
    write_image_debug_report(report_path, debug_records)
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


def assess_local_asset_alignment(asset: ImageAsset, paper_aliases: set[str]) -> Tuple[float, str]:
    if asset.source_kind != "local_dir":
        return 1.0, "non_local"
    haystacks = [
        str(asset.source_paper or "").strip().lower(),
        str(asset.path.stem or "").strip().lower(),
        str(asset.caption or "").strip().lower(),
        str(asset.ocr_text or "").strip().lower(),
        " ".join(str(x).strip().lower() for x in asset.keywords),
    ]
    strong_hits = 0
    for alias in paper_aliases:
        if not alias:
            continue
        if any(alias in text for text in haystacks if text):
            strong_hits += 1
    if strong_hits >= 2:
        return 1.0, "strong_alias_match"
    if strong_hits == 1:
        return 0.45, "weak_alias_match"
    if str(asset.source_paper or "").strip():
        return -0.35, "explicit_other_paper_hint"
    return -0.08, "unlabeled_local_asset"


def filter_images_for_current_papers(images: List[ImageAsset], papers: List[PaperDoc]) -> Tuple[List[ImageAsset], int]:
    paper_aliases = build_current_paper_aliases(papers)
    has_pdf_images = any(img.source_kind == "paper_pdf_extract" for img in images)
    if not has_pdf_images:
        adjusted: List[ImageAsset] = []
        for asset in images:
            if asset.source_kind == "local_dir":
                alignment_score, _ = assess_local_asset_alignment(asset, paper_aliases)
                asset.local_alignment_score = alignment_score
                if alignment_score < 0:
                    asset.quality_score = max(0.0, asset.quality_score + alignment_score * 0.08)
            adjusted.append(asset)
        return adjusted, 0
    kept: List[ImageAsset] = []
    dropped = 0
    for asset in images:
        if asset.source_kind != "local_dir":
            kept.append(asset)
            continue
        alignment_score, alignment_reason = assess_local_asset_alignment(asset, paper_aliases)
        asset.local_alignment_score = alignment_score
        debug = dict(asset.debug_info or {})
        debug["local_alignment_reason"] = alignment_reason
        asset.debug_info = debug
        if alignment_score <= -0.32 and str(asset.source_paper or "").strip():
            dropped += 1
            continue
        if alignment_score < 0:
            asset.quality_score = max(0.0, asset.quality_score + alignment_score * 0.08)
        else:
            asset.quality_score = min(0.95, asset.quality_score + alignment_score * 0.03)
        kept.append(asset)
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
                if is_loadable_image_file(dst):
                    downloaded.append(dst)
                else:
                    dst.unlink(missing_ok=True)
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
                if not is_loadable_image_file(dst):
                    dst.unlink(missing_ok=True)
                    continue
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
                if is_loadable_image_file(dst):
                    downloaded.append(dst)
                else:
                    dst.unlink(missing_ok=True)
                continue
            temp_path: Path | None = None
            try:
                with requests.get(url, timeout=timeout_sec, stream=True, headers=headers) as r:
                    r.raise_for_status()
                    with tempfile.NamedTemporaryFile(delete=False, dir=str(output_dir), suffix=ext) as tmp:
                        for chunk in r.iter_content(chunk_size=8192):
                            if chunk:
                                tmp.write(chunk)
                        temp_path = Path(tmp.name)
                shutil.move(str(temp_path), str(dst))
                if not is_loadable_image_file(dst):
                    dst.unlink(missing_ok=True)
                    continue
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

    def extract_json_object_text(raw_text: str) -> str:
        text = str(raw_text or "").strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)
        first_obj = text.find("{")
        if first_obj < 0:
            return text
        last_obj = text.rfind("}")
        if last_obj >= first_obj:
            return text[first_obj:last_obj + 1]
        return text[first_obj:]

    def close_json_suffix(text: str) -> str:
        stack: List[str] = []
        in_string = False
        escape = False
        out: List[str] = []
        for ch in text:
            out.append(ch)
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                stack.append("}")
            elif ch == "[":
                stack.append("]")
            elif ch in {"}", "]"} and stack:
                if stack[-1] == ch:
                    stack.pop()
        repaired = "".join(out).rstrip()
        if in_string:
            if repaired.endswith("\\"):
                repaired = repaired[:-1]
            repaired += '"'
        repaired = re.sub(r",(\s*[}\]])", r"\1", repaired)
        repaired = re.sub(r":\s*$", ':""', repaired)
        repaired += "".join(reversed(stack))
        return repaired

    def parse_json_with_repair(content: str) -> dict:
        try:
            return json.loads(content)
        except json.JSONDecodeError as original_error:
            extracted = extract_json_object_text(content)
            trimmed = extracted.rstrip()
            max_trim = min(600, max(0, len(trimmed) - 2))
            for trim in range(0, max_trim + 1):
                candidate_base = trimmed[:-trim].rstrip() if trim else trimmed
                if not candidate_base or "{" not in candidate_base:
                    break
                candidate = close_json_suffix(candidate_base)
                try:
                    parsed = json.loads(candidate)
                    if trim > 0 or candidate != content:
                        print(f"[LLM] repaired malformed JSON locally (trim={trim}).")
                    return parsed
                except json.JSONDecodeError:
                    continue
            raise original_error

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
                return parse_json_with_repair(response.output_text)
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
            return parse_json_with_repair(content)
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
                return parse_json_with_repair(content)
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
    metadata_bonus = min(0.18, max(0.0, float(asset.metadata_confidence)) * 0.18)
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
    source_bonus = (source_priority_score(asset) - 0.55) * 0.18
    if asset.source_kind == "paper_pdf_extract" and asset.figure_type == "unknown":
        source_bonus -= 0.03
    if asset.source_kind == "local_dir":
        source_bonus += float(asset.local_alignment_score) * 0.06
    if desired_types and desired_types[0] in {"experiment_figure", "table_screenshot"} and not asset.figure_id:
        source_bonus -= 0.06
    if has_explicit_query_figure and not asset.figure_id:
        source_bonus -= 0.08
    if is_rendered_pdf_candidate(asset.path):
        debug = asset.debug_info or {}
        fragment_score = float(debug.get("text_fragment_score", rendered_crop_text_fragment_score(asset.path)))
        table_like_score = float(debug.get("table_like_score", 0.0))
        diagram_like_score = float(debug.get("diagram_like_score", 0.0))
        source_bonus -= min(0.12, fragment_score * 0.14)
        if asset.figure_type == "table_screenshot" and not has_explicit_table_query:
            source_bonus -= 0.08
        if asset.extraction_method == "rendered_region":
            source_bonus -= 0.04
        if fragment_score >= 0.42 and table_like_score < 0.5 and diagram_like_score < 0.45:
            source_bonus -= 0.08
    return sim + overlap_bonus + quality_bonus + metadata_bonus + type_bonus + figure_id_bonus + caption_bonus + source_bonus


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
    total_content_slides = sum(len(mod.get("slides", [])) for mod in plan.get("modules", []))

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
    weak_match_candidate_refs: List[str] = []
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
                slide_ref = slide_ref_text(slide)
                if slide_ref not in weak_match_candidate_refs:
                    weak_match_candidate_refs.append(slide_ref)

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
    safe_unique_images = [img for img in working_images if not is_high_fragment_risk_asset(img)]
    risky_fragment_candidates = [img for img in working_images if is_high_fragment_risk_asset(img)]
    risky_fragment_gap = max(required_image_slides - len(safe_unique_images), 0)
    fallback_targets = max(required_image_slides - len(working_images), 0) + len(weak_match_candidate_refs) + risky_fragment_gap
    if fallback_targets > 0:
        print(
            f"[CANVAS-DRAW] Preparing fallback figures: "
            f"required={required_image_slides}, available={len(working_images)}, weak_match_candidates={len(weak_match_candidate_refs)}, "
            f"high_fragment_candidates={len(risky_fragment_candidates)}. "
            f"Generating {fallback_targets} deterministic canvas figures in {run_context.canvas_image_dir}."
        )
        canvas_paths = generate_canvas_figures(
            plan=plan,
            count=fallback_targets,
            output_dir=run_context.canvas_image_dir,
            language=language,
        )
        for p in canvas_paths:
            working_images.append(build_image_asset(p, []))
    if required_image_slides > len(working_images) or weak_match_candidate_refs:
        missing = max(required_image_slides - len(working_images), 0) + len(weak_match_candidate_refs)
        if missing > 0:
            print(
                f"[AUTO-DRAW] Canvas/real images still left unresolved slide-image gaps: "
                f"required={required_image_slides}, available={len(working_images)}, weak_match_candidates={len(weak_match_candidate_refs)}. "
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
            slide["image_caption"] = reconcile_caption_figure_id(slide.get("image_caption", ""), image.figure_id)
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
        "total_content_slides": total_content_slides,
        "required_image_slides_after_policy": sum(
            1
            for mod in plan.get("modules", [])
            for slide in mod.get("slides", [])
            if parse_bool_flag(slide.get("use_image", True), default=True)
        ),
        "text_only_content_slides_after_policy": sum(
            1
            for mod in plan.get("modules", [])
            for slide in mod.get("slides", [])
            if not parse_bool_flag(slide.get("use_image", True), default=True)
        ),
        "real_image_budget_constrained": bool(real_images_available < total_content_slides),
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
    left_glow = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.15), Inches(5.25), Inches(3.0), Inches(1.85))
    left_glow.fill.solid()
    left_glow.fill.fore_color.rgb = parse_rgb("E5EEF9")
    left_glow.line.color.rgb = parse_rgb("E5EEF9")
    right_glow = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(10.15), Inches(0.55), Inches(2.9), Inches(1.65))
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
    parser.add_argument("--papers", "--paper", nargs="+", default=[])
    parser.add_argument("--images-dir", "--image-dir", default="", help="Optional local image directory. If omitted, runtime first auto-extracts images from the input paper PDFs.")
    parser.add_argument("--reference-ppts", "--reference-ppt", nargs="*", default=[], help="Optional reference PPTX files for extra image extraction. Only used when explicitly provided.")
    parser.add_argument("--output", default="output.pptx")
    parser.add_argument("--artifact-root", default=str(DEFAULT_ARTIFACT_ROOT), help="Root directory for per-run artifacts.")
    parser.add_argument("--run-id", default="", help="Optional run id. Auto-generated if omitted.")
    parser.add_argument("--resume-run-id", default="", help="Resume a previous LangGraph run from the latest artifact checkpoint for the given run id.")
    parser.add_argument("--checkpoint-mode", choices=["artifact", "off"], default="artifact", help="Checkpoint persistence mode for LangGraph orchestration.")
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
    import ppt_graph

    args = parse_args()
    sync_names = [
        "MODULES",
        "PaperDoc",
        "LLM_IMAGE_PAPER_CONTEXT_BUDGET",
        "LLM_SUMMARY_TEXT_BUDGET",
        "append_run_log",
        "build_plan_with_llm",
        "build_targeted_slide_repairs_with_llm",
        "call_llm_json",
        "choose_kimi_thinking_mode",
        "choose_model",
        "choose_provider",
        "collect_candidate_images",
        "compact_text_for_llm",
        "derive_web_image_queries",
        "discover_reference_ppts",
        "distribute_counts",
        "ensure_model_access",
        "estimate_layout_risk",
        "fetch_available_models",
        "fetch_web_images_prefer_bing",
        "filter_images_for_current_papers",
        "get_api_key",
        "is_zh_language",
        "manifest_relpath",
        "parse_bool_flag",
        "polish_plan_content",
        "prepare_run_context",
        "read_paper",
        "render_ppt",
        "target_language_name",
        "truncate_text",
        "ui_labels",
        "validate_artifact_root_path",
        "validate_run_id_value",
        "validate_runtime_args",
        "write_local_image_index",
        "write_run_manifest",
        "assign_images",
    ]
    for name in sync_names:
        setattr(ppt_graph, name, globals()[name])
    ppt_graph.run_langgraph(args)


if __name__ == "__main__":
    main()

