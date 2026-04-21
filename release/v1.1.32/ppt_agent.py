from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import quote_plus

from openai import OpenAI
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import requests
from image_create import generate_images_with_quality_loop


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
OUTPUT_PPT_DIR = Path(r"E:\\workspace\\agentdemo\\agent1\\output\\ppt")
OUTPUT_JSON_DIR = Path(r"E:\\workspace\\agentdemo\\agent1\\output\\json")
LLM_MAX_RETRIES = 4
LLM_RETRY_BASE_SEC = 2
LLM_REQUEST_TIMEOUT_SEC = 120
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
    tf.text = text
    for i, p in enumerate(tf.paragraphs):
        p.alignment = align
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
    if len(bullets) > 4:
        risks.append("too_many_bullets_for_layout")
    if any(len(str(b)) > 92 for b in bullets[:4]):
        risks.append("bullet_too_long")
    if len(str(slide.get("image_caption", ""))) > 80:
        risks.append("caption_too_long")
    if len(str(slide.get("image_rationale", ""))) > 120:
        risks.append("rationale_too_long")
    if any(len(str(x)) > 78 for x in slide.get("image_part_mapping", [])[:3]):
        risks.append("mapping_too_long")
    return risks


def read_paper(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    raise ValueError(f"Unsupported paper type: {path}")


def collect_images(images_dir: Path) -> List[ImageAsset]:
    allowed = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
    images: List[ImageAsset] = []
    for p in sorted(images_dir.rglob("*")):
        if p.suffix.lower() not in allowed:
            continue
        tokens = [t for t in re.split(r"[^a-zA-Z0-9\u4e00-\u9fff]+", p.stem.lower()) if t]
        images.append(ImageAsset(path=p, tokens=tokens))
    return images


def safe_stem(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip())
    return s[:80].strip("_") or "query"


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
            try:
                with requests.get(url, timeout=timeout_sec, stream=True) as r:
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
        tokens = [t for t in re.split(r"[^a-zA-Z0-9\u4e00-\u9fff]+", p.stem.lower()) if t]
        assets.append(ImageAsset(path=p, tokens=tokens))
    return assets


def choose_provider(cli_provider: str = "") -> str:
    providers = ["gemini", "deepseek", "kimi"]
    normalized = str(cli_provider or "").strip().lower()
    if normalized in providers:
        print(f"[MODEL] Provider selected from CLI: {normalized}")
        return normalized

    print("[MODEL] Choose provider:")
    for i, name in enumerate(providers, start=1):
        print(f"  {i}. {name}")
    while True:
        choose = input("Select provider by number/name (default: kimi): ").strip().lower()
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
        alias_hit = MODEL_ALIASES.get(provider, {}).get(normalized)
        if alias_hit:
            print(f"[MODEL] Alias mapped: {normalized} -> {alias_hit}")
            normalized = alias_hit
        print(f"[MODEL] Model selected from CLI: {normalized}")
        return normalized

    source_text = "provider endpoint /models" if available_models else "official docs list"
    print(f"[MODEL] Available {provider} models (from {source_text}):")
    for i, name in enumerate(models, start=1):
        print(f"  {i}. {name}")
    while True:
        choose = input(f"Select {provider} model by number/name (default: {models[0]}): ").strip()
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


def ensure_model_access(provider: str, selected_model: str, api_key: str, base_url: str) -> str:
    selected_model = MODEL_ALIASES.get(provider, {}).get(selected_model, selected_model)
    available = fetch_available_models(api_key, base_url)
    if not available:
        return selected_model
    if selected_model in available:
        return selected_model

    print(f"[MODEL] Selected model is unavailable for this key: {selected_model}")
    official = PROVIDER_SPECS[provider]["models"]
    provider_available = [m for m in official if m in available]
    if not provider_available:
        provider_available = [m for m in available if provider in m.lower()] or available

    print("[MODEL] Please choose an available model for the current key:")
    for i, m in enumerate(provider_available, start=1):
        print(f"  {i}. {m}")
    while True:
        choose = input(f"Select available model by number/name (default: {provider_available[0]}): ").strip()
        if not choose:
            return provider_available[0]
        if choose.isdigit():
            idx = int(choose) - 1
            if 0 <= idx < len(provider_available):
                return provider_available[idx]
        if choose in provider_available:
            return choose
        print("[MODEL] Invalid selection. Try again.")


def get_api_key(cli_key: str, provider: str) -> str:
    preferred_order = ["KIMIAPIKEY", "KIMI_API_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"]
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
    candidates = prioritized + others
    if candidates:
        rank = {k: i for i, k in enumerate(preferred_order)}
        candidates.sort(key=lambda x: (rank.get(x[0], 10_000), x[0]))
        print("[AUTH] Available API key env vars:")
        for i, (name, _v) in enumerate(candidates, start=1):
            print(f"  {i}. {name}")
        choose = input("Select env API key by number (press Enter to skip): ").strip()
        if choose:
            if choose.isdigit():
                idx = int(choose) - 1
                if 0 <= idx < len(candidates):
                    name, value = candidates[idx]
                    print(f"[AUTH] Use API key from environment: {name}")
                    return value
            print("[AUTH] Invalid selection; continue to manual input.")

    entered = input("Please enter API Key (press Enter to use --api-key fallback): ").strip()
    if not entered:
        if cli_key.strip():
            print("[AUTH] Use API key from CLI fallback: --api-key")
            return cli_key.strip()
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
) -> dict:
    def is_retryable_error(exc: Exception) -> bool:
        status = getattr(exc, "status_code", None)
        if isinstance(status, int) and (status == 429 or 500 <= status <= 599):
            return True
        msg = str(exc).lower()
        markers = [
            "504",
            "503",
            "502",
            "429",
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

    client = OpenAI(api_key=api_key, base_url=base_url)
    retries = max(1, int(max_retries))
    request_timeout = max(30, int(timeout_sec))
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = client.responses.create(
                model=model,
                input=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                text={"format": {"type": "json_object"}},
                timeout=request_timeout,
            )
            return json.loads(response.output_text)
        except Exception as response_err:
            try:
                completion = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                    response_format={"type": "json_object"},
                    timeout=request_timeout,
                )
                content = completion.choices[0].message.content if completion.choices else ""
                if not content:
                    raise RuntimeError("LLM returned empty content.")
                return json.loads(content)
            except Exception as chat_err:
                last_error = chat_err
                if attempt >= retries:
                    break
                if not (is_retryable_error(chat_err) or is_retryable_error(response_err)):
                    raise
                sleep_sec = LLM_RETRY_BASE_SEC * (2 ** (attempt - 1))
                print(
                    f"[LLM] transient error on attempt {attempt}/{retries}; "
                    f"retry in {sleep_sec}s. error={chat_err}"
                )
                time.sleep(sleep_sec)
                continue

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
            "sigmod_stage": "SIGMOD阶段",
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
        "sigmod_stage": "SIGMOD stage",
    }


def sigmod_flow_roadmap(language: str) -> List[str]:
    if is_zh_language(language):
        return ["动机与问题", "挑战与缺口", "方法与架构", "实验与消融", "结论与展望"]
    return ["Motivation", "Gap", "Method", "Evaluation", "Takeaways"]


def sigmod_module_stages(module_code: str, language: str) -> List[str]:
    zh = {
        "A": ["问题动机", "任务定义", "技术挑战", "现有方法缺口"],
        "B": ["核心思想", "系统架构", "关键数据结构", "核心算法", "复杂度与可扩展性"],
        "C": ["实验设置", "主结果", "消融研究", "误差分析", "效率分析"],
        "D": ["局限性", "有效性威胁", "关键结论", "未来工作"],
    }
    en = {
        "A": ["Motivation", "Problem formulation", "Technical challenge", "Gap to prior work"],
        "B": ["Core idea", "System architecture", "Key data structure", "Core algorithm", "Complexity and scalability"],
        "C": ["Experimental setup", "Main results", "Ablation study", "Error analysis", "Efficiency analysis"],
        "D": ["Limitations", "Threats to validity", "Key takeaways", "Future work"],
    }
    table = zh if is_zh_language(language) else en
    return table.get(module_code, table["A"])


def sigmod_stage_for_slide(module_code: str, slide_idx: int, module_total: int, language: str) -> str:
    stages = sigmod_module_stages(module_code, language)
    if not stages:
        return ""
    if module_total <= 1:
        return stages[0]
    stage_idx = int(round((slide_idx - 1) * (len(stages) - 1) / max(1, module_total - 1)))
    stage_idx = max(0, min(stage_idx, len(stages) - 1))
    return stages[stage_idx]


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
) -> dict:
    counts = distribute_counts(total_slides)
    paper_text = "\n\n".join(f"## {p.path.name}\n{p.text[:3500]}" for p in papers)
    image_names = [x.path.name for x in images]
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
{image_names}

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
          "sigmod_stage": "string",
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
5) data_structure_explanation must explain any new data structure clearly:
   - design motivation
   - fields/layout
   - operations and complexity
   - why it is better than baseline
   If no new data structure exists on that slide, explicitly write "N/A" with reason.
6) image_caption explains what the figure shows.
7) image_rationale explains why the figure supports this slide.
8) image_part_mapping must map key points to specific image parts.
9) Non-divider slides without images must be <= 3 for the whole deck.
10) If use_image=true:
   - title/core_message/bullets must explain what is visible in the selected figure;
   - avoid claims that cannot be grounded in the shown figure.
11) If use_image=false:
   - keep image_query/image_caption/image_rationale/image_part_mapping empty.
11.1) Prefer figures from provided image folder and paper figure/table references (e.g., Fig. X / Table Y) whenever possible.
12) Across the whole deck, keep strong narrative logic and smooth transitions along this chain:
    {CHAIN}
13) speaker_notes should be 3-6 sentences and include one transition sentence to next slide.
14) Each slide must explicitly belong to one SIGMOD stage (`sigmod_stage`) and progression should be coherent within module.
15) Module C is an experiment module:
   - every slide in module C must describe one experiment from the paper;
   - every module C slide must include image evidence (use_image=true);
   - every module C slide must provide `experiment_conclusion` with concrete result and implication.
16) Image assignment preference:
   - each image should be used at most once across content slides;
   - prioritize image-folder assets, and use supplemental web images only when local images are insufficient.
""".strip()

    if improvement_feedback.strip():
        user_prompt += f"\n\nPrevious quality-review feedback (must fix this round):\n{improvement_feedback.strip()}\n"

    return call_llm_json(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_retries=llm_max_retries,
        timeout_sec=llm_timeout_sec,
    )


def normalize_plan(raw: dict, total_slides: int, language: str) -> dict:
    counts = distribute_counts(total_slides)
    labels = ui_labels(language)
    auto_title_prefix = "自动补齐页" if is_zh_language(language) else "Auto-fill slide"
    auto_core = "该页为结构补齐，请在后续迭代中替换为论文证据内容。" if is_zh_language(language) else "This slide is auto-filled for structure completeness; replace with evidence-driven content in later iterations."
    auto_bullets = (
        [
            "补充该模块的关键技术点或实验发现。",
            "加入至少一个可量化指标或复杂度结论。",
            "说明与基线方法的核心差异。",
            "指出该点在整体叙事链中的作用。",
        ]
        if is_zh_language(language)
        else [
            "Add one key technical point or experiment finding for this module.",
            "Include at least one quantitative metric or complexity statement.",
            "Clarify the core difference versus baseline methods.",
            "State how this point supports the overall narrative chain.",
        ]
    )
    modules_raw = raw.get("modules", []) if isinstance(raw, dict) else []
    by_code: Dict[str, dict] = {}
    for mod in modules_raw if isinstance(modules_raw, list) else []:
        if not isinstance(mod, dict):
            continue
        code = str(mod.get("module_code", "")).upper().strip()
        if code in {"A", "B", "C", "D"}:
            by_code[code] = mod

    modules: List[dict] = []
    for code, default_title in MODULES:
        mod = by_code.get(code)
        if not mod:
            raise ValueError(f"LLM output missing module {code}")
        slides_raw = mod.get("slides", [])
        if not isinstance(slides_raw, list):
            raise ValueError(f"Module {code} slides must be a list")

        slides: List[dict] = []
        for s in slides_raw:
            if not isinstance(s, dict):
                continue
            bullets_raw = s.get("bullets", [])
            bullets = bullets_raw if isinstance(bullets_raw, list) else []
            bullets = [str(x).strip() for x in bullets if str(x).strip()]
            core_message = truncate_text(str(s.get("core_message", "")).strip(), 92)
            if not bullets and core_message:
                bullets.append(core_message)
            while len(bullets) < 4:
                bullets.append(auto_bullets[len(bullets) % len(auto_bullets)])

            mapping = s.get("image_part_mapping", [])
            if not isinstance(mapping, list):
                mapping = []
            mapping = [str(x).strip() for x in mapping if str(x).strip()]
            use_image = parse_bool_flag(s.get("use_image", True), default=True)
            if code == "C":
                use_image = True
            if use_image and not mapping:
                mapping = [f"Point{i+1} -> corresponding figure region (please refine)" for i in range(min(3, len(bullets)))]
            if not use_image:
                mapping = []

            slides.append(
                {
                    "use_image": use_image,
                    "sigmod_stage": truncate_text(
                        str(s.get("sigmod_stage", "")).strip()
                        or sigmod_stage_for_slide(code, len(slides) + 1, counts[code], language),
                        54,
                    ),
                    "title": truncate_text(str(s.get("title", "Untitled")).strip() or "Untitled", 58),
                    "core_message": core_message,
                    "experiment_conclusion": truncate_text(
                        str(s.get("experiment_conclusion", "")).strip()
                        or (labels["fallback_experiment_conclusion"] if code == "C" else ""),
                        160,
                    ),
                    "innovation_detail": str(s.get("innovation_detail", "")).strip()
                    or labels["fallback_innovation"],
                    "data_structure_explanation": str(s.get("data_structure_explanation", "")).strip()
                    or labels["fallback_data_structure"],
                    "bullets": [truncate_text(b, 92) for b in bullets[:4]],
                    "image_query": (s.get("image_query", []) if isinstance(s.get("image_query", []), list) else []) if use_image else [],
                    "image_caption": truncate_text(str(s.get("image_caption", labels["fallback_figure_caption"])).strip(), 80)
                    if use_image
                    else "",
                    "image_rationale": truncate_text(str(s.get("image_rationale", labels["fallback_figure_rationale"])).strip(), 120)
                    if use_image
                    else "",
                    "image_part_mapping": [truncate_text(x, 78) for x in mapping[:3]],
                    "speaker_notes": str(s.get("speaker_notes", "")).strip(),
                }
            )

        expected = counts[code]
        if len(slides) < expected:
            for idx in range(len(slides) + 1, expected + 1):
                slides.append(
                    {
                        "use_image": False,
                        "sigmod_stage": truncate_text(sigmod_stage_for_slide(code, idx, expected, language), 54),
                        "title": truncate_text(f"{auto_title_prefix} {code}-{idx}", 58),
                        "core_message": truncate_text(auto_core, 92),
                        "experiment_conclusion": labels["fallback_experiment_conclusion"] if code == "C" else "",
                        "innovation_detail": labels["fallback_innovation"],
                        "data_structure_explanation": labels["fallback_data_structure"],
                        "bullets": [truncate_text(x, 92) for x in auto_bullets[:4]],
                        "image_query": [],
                        "image_caption": labels["fallback_figure_caption"],
                        "image_rationale": labels["fallback_figure_rationale"],
                        "image_part_mapping": [
                            truncate_text("Point1 -> corresponding figure region (please refine)", 78),
                            truncate_text("Point2 -> corresponding figure region (please refine)", 78),
                            truncate_text("Point3 -> corresponding figure region (please refine)", 78),
                        ],
                        "speaker_notes": "",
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

    return {"deck_subtitle": str(raw.get("deck_subtitle", labels["fallback_deck_subtitle"])).strip(), "modules": modules}


def match_score(text: str, tokens: List[str]) -> int:
    lower = text.lower()
    return sum(1 for t in tokens if t and t in lower)


def assign_images(
    plan: dict,
    images: List[ImageAsset],
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    paper_context: str,
    image_max_regen: int,
) -> None:
    if not images:
        raise ValueError("Image directory is empty.")

    def slide_key(slide: dict) -> str:
        return " ".join(
            [str(slide.get("title", "")), str(slide.get("core_message", ""))]
            + [str(k) for k in slide.get("image_query", [])]
        )

    def best_affinity_score(slide: dict) -> int:
        key = slide_key(slide)
        return max((match_score(key, img.tokens) for img in images), default=0)

    # Enforce: non-divider slides without images <= 3.
    non_c_slides: List[dict] = []
    requested_no_image: List[dict] = []
    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).upper()
        for slide in mod.get("slides", []):
            if module_code == "C":
                slide["use_image"] = True
                continue
            non_c_slides.append(slide)
            if not parse_bool_flag(slide.get("use_image", True), default=True):
                requested_no_image.append(slide)

    requested_no_image_sorted = sorted(requested_no_image, key=lambda s: (best_affinity_score(s), len(slide_key(s))))
    keep_no_image_ids = {id(s) for s in requested_no_image_sorted[:3]}
    for slide in non_c_slides:
        if id(slide) in keep_no_image_ids:
            slide["use_image"] = False
        else:
            slide["use_image"] = True

    required_image_slides = 0
    for mod in plan.get("modules", []):
        for slide in mod.get("slides", []):
            if parse_bool_flag(slide.get("use_image", True), default=True):
                required_image_slides += 1
    if required_image_slides > len(images):
        missing = required_image_slides - len(images)
        auto_dir = OUTPUT_PPT_DIR.parent / "auto_drawn_images"
        eval_dir = OUTPUT_JSON_DIR / "image_eval"
        print(
            f"[AUTO-DRAW] Insufficient unique images: required={required_image_slides}, available={len(images)}. "
            f"Generating {missing} placeholder images in {auto_dir}."
        )
        generated_paths = generate_images_with_quality_loop(
            plan=plan,
            count=missing,
            output_dir=auto_dir,
            eval_dir=eval_dir,
            api_key=api_key,
            base_url=base_url,
            model=model,
            language=language,
            paper_context=paper_context,
            max_regen_per_image=image_max_regen,
        )
        for p in generated_paths:
            tokens = [t for t in re.split(r"[^a-zA-Z0-9\u4e00-\u9fff]+", p.stem.lower()) if t]
            images.append(ImageAsset(path=p, tokens=tokens))
    if required_image_slides > len(images):
        raise ValueError(
            f"Insufficient unique images after auto-draw fallback: required={required_image_slides}, available={len(images)}."
        )

    used: List[ImageAsset] = []
    for mod in plan.get("modules", []):
        module_code = str(mod.get("module_code", "")).upper()
        candidates = [x for x in images if x not in used]
        key = f"{mod.get('module_title','')} {mod.get('divider_message','')}"
        if candidates:
            image = max(candidates, key=lambda x: match_score(key, x.tokens))
            mod["divider_image_path"] = str(image.path)
        else:
            mod["divider_image_path"] = ""

        for slide in mod.get("slides", []):
            if not parse_bool_flag(slide.get("use_image", True), default=True):
                slide["image_path"] = ""
                slide["image_query"] = []
                slide["image_caption"] = ""
                slide["image_rationale"] = ""
                slide["image_part_mapping"] = []
                continue
            candidates = [x for x in images if x not in used]
            if not candidates:
                raise ValueError("No unused images left for slides requiring images.")
            key = slide_key(slide)
            scored = [(x, match_score(key, x.tokens)) for x in candidates]
            image, _best_score = max(scored, key=lambda pair: pair[1])
            # Keep image usage for all slides selected to use image;
            # this guarantees no-image slides do not exceed the global limit.
            slide["image_path"] = str(image.path)
            used.append(image)


def summarize_plan_for_eval(plan: dict) -> str:
    lines: List[str] = [f"deck_subtitle={plan.get('deck_subtitle','')}"]
    for mod in plan.get("modules", []):
        lines.append(f"[Module {mod.get('module_code','')}] {mod.get('module_title','')}")
        for idx, slide in enumerate(mod.get("slides", []), start=1):
            bullets = slide.get("bullets", [])[:3]
            mapping = slide.get("image_part_mapping", [])[:3]
            layout_risk = estimate_layout_risk(slide)
            use_image = parse_bool_flag(slide.get("use_image", True), default=True)
            lines.append(
                f"- Slide{idx}: title={slide.get('title','')}; core={slide.get('core_message','')}; "
                f"use_image={use_image}; "
                f"sigmod_stage={slide.get('sigmod_stage','')}; "
                f"experiment_conclusion={slide.get('experiment_conclusion','')}; "
                f"innovation={slide.get('innovation_detail','')}; data_struct={slide.get('data_structure_explanation','')}; "
                f"caption={slide.get('image_caption','')}; rationale={slide.get('image_rationale','')}; "
                f"bullets={bullets}; mapping={mapping}; layout_risk={layout_risk if layout_risk else ['none']}"
            )
    return "\n".join(lines)


def evaluate_ppt_quality(
    api_key: str,
    base_url: str,
    model: str,
    summary_text: str,
    attempt: int,
    max_attempts: int,
    language: str,
    llm_max_retries: int,
    llm_timeout_sec: int,
) -> dict:
    lang_name = target_language_name(language)
    system_prompt = (
        "You are a strict PPT quality reviewer for graduate research presentations. "
        "Return strict JSON only."
    )
    user_prompt = f"""
Attempt: {attempt}/{max_attempts}
Review this generated PPT summary.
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
9) Visual aesthetics and layout quality:
   - no text-image overlap risk
   - balanced visual hierarchy and spacing
   - concise text density and readable blocks

10) Deck-level logic:
   - progression across slides must be coherent and follow the chain end-to-end.
11) SIGMOD presentation flow fitness:
   - each slide should map to a clear stage (`sigmod_stage`);
   - module-level and deck-level stage transitions should be natural.
12) Vector-graphic usage:
   - each slide should include lightweight vector guidance elements (e.g., stage/flow hints) without visual clutter.
13) Experiment module quality (Module C):
   - each slide must be an experiment from paper evidence;
   - each slide must include image evidence and clear figure explanation;
   - each slide must include explicit experiment conclusion.
14) Image coverage policy:
   - excluding divider/title pages, slides without images must be <= 3;
   - prefer provided image-folder assets and paper figure/table references.
15) Image uniqueness policy:
   - avoid reusing the same image across multiple content slides.

PPT summary:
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
- passed=true only when score>=85 and there is no critical issue in innovation detail, data-structure explanation, image mapping, logic chain, or layout aesthetics/overlap risk.
""".strip()
    result = call_llm_json(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        max_retries=llm_max_retries,
        timeout_sec=llm_timeout_sec,
    )
    passed = bool(result.get("passed", False))
    score_raw = str(result.get("score", "0"))
    score = int(score_raw) if score_raw.isdigit() else 0
    issues = result.get("issues", []) if isinstance(result.get("issues", []), list) else []
    suggestions = result.get("suggestions", []) if isinstance(result.get("suggestions", []), list) else []
    summary = str(result.get("summary", "")).strip()
    return {"passed": passed, "score": score, "issues": issues, "suggestions": suggestions, "summary": summary}


def add_footer(slide, font: str, color: RGBColor, text: str, page_no: int, language: str) -> None:
    labels = ui_labels(language)
    box = slide.shapes.add_textbox(Inches(0.5), Inches(7.15), Inches(12.2), Inches(0.2))
    tf = box.text_frame
    tf.text = f"{text} | {labels['footer_page'].format(page_no=page_no)}"
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    style_text(p, font, 10, color)


def add_picture_contain(slide, image_path: str, left, top, max_width, max_height) -> bool:
    p = Path(str(image_path))
    if not p.exists():
        return False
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


def add_text_explain_sketch(slide, bullets: List[str], font: str, text_color: RGBColor) -> None:
    # Lightweight vector sketch for text-only explanation slides.
    x0, y0, w = Inches(8.85), Inches(1.65), Inches(4.0)
    node_h = Inches(0.82)
    gap = Inches(0.32)
    labels = [truncate_text(str(b), 24) for b in bullets[:3]]
    if len(labels) < 3:
        labels += ["Key point", "Evidence", "Takeaway"][len(labels):3]

    fill_colors = [parse_rgb("EAF2FD"), parse_rgb("E6F6EF"), parse_rgb("FFF4E5")]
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


def render_ppt(args: argparse.Namespace, plan: dict, output_path: Path) -> None:
    labels = ui_labels(args.language)
    font = args.font_cn if is_zh_language(args.language) else args.font_en
    title_color = parse_rgb("0B2E59")
    text_color = parse_rgb("202124")
    bg_color = parse_rgb("F6F8FB")
    footer_color = parse_rgb("6C757D")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Title slide
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = bg_color
    t = slide.shapes.add_textbox(Inches(0.8), Inches(1.9), Inches(11.8), Inches(1.3))
    t.text_frame.text = args.title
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
        h = slide.shapes.add_textbox(Inches(0.7), Inches(1.7), Inches(7.4), Inches(1.5))
        h.text_frame.text = f"{labels['module_prefix']} {mod.get('module_code','')} | {mod.get('module_title','')}"
        style_text(h.text_frame.paragraphs[0], font, 40, title_color, True)
        add_footer(slide, font, footer_color, args.footer_text, page_no, args.language)
        page_no += 1

        for slide_idx, sp in enumerate(mod.get("slides", []), start=1):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = bg_color
            use_image = parse_bool_flag(sp.get("use_image", True), default=True) and bool(sp.get("image_path")) and Path(str(sp.get("image_path"))).exists()
            use_sketch = (not use_image) and (slide_idx % 2 == 1)
            left_x = Inches(0.55)
            left_w = Inches(6.15) if use_image else (Inches(8.1) if use_sketch else Inches(12.2))
            right_x, right_w = Inches(7.05), Inches(5.75)

            title_box = slide.shapes.add_textbox(left_x, Inches(0.45), left_w, Inches(0.72))
            set_shape_text(title_box, truncate_text(str(sp.get("title", "Untitled")), 58), font, 26, title_color, True)

            msg = slide.shapes.add_textbox(left_x, Inches(1.15), left_w, Inches(0.58))
            set_shape_text(msg, truncate_text(str(sp.get("core_message", "")), 92), font, 13, text_color)

            module_code = str(mod.get("module_code", "")).upper()
            is_experiment_slide = module_code == "C"

            innovation_box = slide.shapes.add_textbox(left_x, Inches(1.75), left_w, Inches(0.54))
            set_shape_text(
                innovation_box,
                f"{labels['innovation_detail']}: {truncate_text(str(sp.get('innovation_detail','')), 190)}",
                font,
                10,
                text_color,
                True,
            )

            ds_box = slide.shapes.add_textbox(left_x, Inches(2.31), left_w, Inches(0.52))
            set_shape_text(
                ds_box,
                f"{labels['new_data_structure']}: {truncate_text(str(sp.get('data_structure_explanation','')), 180)}",
                font,
                10,
                text_color,
            )

            bullets_top = Inches(2.86)
            bullets_height = Inches(3.52)
            if is_experiment_slide:
                exp_box = slide.shapes.add_textbox(left_x, Inches(2.86), left_w, Inches(0.36))
                set_shape_text(
                    exp_box,
                    f"{labels['experiment_conclusion']}: {truncate_text(str(sp.get('experiment_conclusion','')), 160)}",
                    font,
                    9,
                    text_color,
                    True,
                )
                bullets_top = Inches(3.24)
                bullets_height = Inches(3.14)

            left = slide.shapes.add_textbox(left_x, bullets_top, left_w, bullets_height)
            set_shape_text(left, bullet_lines(sp.get("bullets", []), max_items=4, max_chars_per_item=92), font, 14, text_color)

            if use_image:
                add_picture_contain(slide, str(sp["image_path"]), right_x, Inches(1.15), right_w, Inches(4.15))
                cap = slide.shapes.add_textbox(right_x, Inches(5.34), right_w, Inches(0.37))
                set_shape_text(
                    cap,
                    f"{labels['figure_caption']}: {truncate_text(str(sp.get('image_caption','')), 80)}",
                    font,
                    10,
                    text_color,
                    True,
                )

                rationale = slide.shapes.add_textbox(right_x, Inches(5.72), right_w, Inches(0.44))
                set_shape_text(
                    rationale,
                    f"{labels['figure_rationale']}: {truncate_text(str(sp.get('image_rationale','')), 120)}",
                    font,
                    9,
                    text_color,
                )

                mapping_lines = [f"- {truncate_text(str(x), 78)}" for x in sp.get("image_part_mapping", [])[:3]]
                mapping = slide.shapes.add_textbox(right_x, Inches(6.18), right_w, Inches(0.74))
                set_shape_text(
                    mapping,
                    f"{labels['figure_part_mapping']}:\n" + ("\n".join(mapping_lines) if mapping_lines else "- N/A"),
                    font,
                    9,
                    text_color,
                )
            elif use_sketch:
                add_text_explain_sketch(slide, sp.get("bullets", []), font, text_color)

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
    parser.add_argument("--images-dir", "--image-dir", required=True)
    parser.add_argument("--output", default="output.pptx")
    parser.add_argument(
        "--api-key",
        default="",
        help="Fallback API key (used if no env key is selected and manual input is empty).",
    )
    parser.add_argument("--provider", default="", help="LLM provider: gemini | deepseek | kimi (empty means runtime selection).")
    parser.add_argument("--model", default="", help="Model id (empty means runtime selection from official list).")
    parser.add_argument("--base-url", default="", help="Override provider base URL (empty means provider default).")
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--total-slides", type=int, default=32)
    parser.add_argument("--max-regen", type=int, default=5, help="Max regeneration attempts (must be >=1).")
    parser.add_argument("--llm-max-retries", type=int, default=6, help="Max retry attempts for transient LLM request errors (must be >=1).")
    parser.add_argument("--llm-timeout-sec", type=int, default=180, help="Per-request timeout in seconds for LLM calls (must be >=30).")
    parser.add_argument(
        "--image-max-regen",
        type=int,
        default=5,
        help="Max regeneration attempts per auto-generated image (must be >=1).",
    )
    parser.add_argument("--allow-web-images", action="store_true", help="Enable web search to fetch related supplementary images.")
    parser.add_argument("--web-image-max", type=int, default=20, help="Max number of supplemental web images to download when enabled.")
    parser.add_argument("--footer-text", default="Internal Use Only")
    parser.add_argument("--font-cn", default="Microsoft YaHei")
    parser.add_argument("--font-en", default="Calibri")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paper_paths = [Path(p).resolve() for p in args.papers]
    for p in paper_paths:
        if not p.exists():
            raise FileNotFoundError(f"Paper not found: {p}")
    images_dir = Path(args.images_dir).resolve()
    if not images_dir.exists():
        raise FileNotFoundError(f"Image directory not found: {images_dir}")

    provider = choose_provider(args.provider)
    args.base_url = str(args.base_url or PROVIDER_SPECS[provider]["base_url"]).strip()
    api_key = get_api_key(args.api_key, provider)
    available_models = fetch_available_models(api_key, args.base_url)
    args.model = choose_model(provider, args.model, available_models=available_models if available_models else None)
    args.model = ensure_model_access(provider, args.model, api_key, args.base_url)
    print(f"[MODEL] Use provider={provider}, model={args.model}, base_url={args.base_url}")
    papers = [PaperDoc(path=p, text=read_paper(p)) for p in paper_paths]
    paper_context = "\n\n".join(f"[{p.path.name}]\n{p.text[:4500]}" for p in papers)
    images = collect_images(images_dir)
    if args.allow_web_images:
        web_queries = [args.title] + [p.path.stem for p in papers]
        web_dir = OUTPUT_PPT_DIR.parent / "web_images" / safe_stem(args.title)
        web_assets = fetch_wikimedia_images(web_queries, web_dir, max_images=max(0, int(args.web_image_max)))
        if web_assets:
            print(f"[WEB-IMAGE] Downloaded {len(web_assets)} supplemental images to: {web_dir}")
            images.extend(web_assets)
        else:
            print("[WEB-IMAGE] No supplemental web images downloaded.")

    max_attempts = int(args.max_regen)
    if max_attempts < 1:
        raise ValueError("--max-regen must be >= 1")
    llm_max_retries = int(args.llm_max_retries)
    if llm_max_retries < 1:
        raise ValueError("--llm-max-retries must be >= 1")
    llm_timeout_sec = int(args.llm_timeout_sec)
    if llm_timeout_sec < 30:
        raise ValueError("--llm-timeout-sec must be >= 30")
    image_max_regen = int(args.image_max_regen)
    if image_max_regen < 1:
        raise ValueError("--image-max-regen must be >= 1")
    output_name = Path(args.output).name
    if not output_name.lower().endswith(".pptx"):
        output_name = f"{output_name}.pptx"
    final_output = OUTPUT_PPT_DIR / output_name
    OUTPUT_PPT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON_DIR.mkdir(parents=True, exist_ok=True)
    feedback = ""
    last_eval = {"passed": False, "score": 0, "issues": [], "suggestions": [], "summary": ""}

    for attempt in range(1, max_attempts + 1):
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
        )
        plan = normalize_plan(raw, args.total_slides, args.language)
        assign_images(
            plan=plan,
            images=images,
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            language=args.language,
            paper_context=paper_context,
            image_max_regen=image_max_regen,
        )

        attempt_output = final_output.with_name(f"{final_output.stem}.attempt{attempt}{final_output.suffix}")
        render_ppt(args, plan, attempt_output)

        summary = summarize_plan_for_eval(plan)
        last_eval = evaluate_ppt_quality(
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            summary_text=summary,
            attempt=attempt,
            max_attempts=max_attempts,
            language=args.language,
            llm_max_retries=llm_max_retries,
            llm_timeout_sec=llm_timeout_sec,
        )

        eval_path = OUTPUT_JSON_DIR / f"{final_output.stem}.eval_attempt{attempt}.json"
        eval_payload = {
            "attempt": attempt,
            "max_attempts": max_attempts,
            "passed": last_eval.get("passed", False),
            "score": last_eval.get("score", 0),
            "summary": last_eval.get("summary", ""),
            "issues": last_eval.get("issues", []),
            "suggestions": last_eval.get("suggestions", []),
            "feedback_used_for_this_attempt": feedback,
            "ppt_file": str(attempt_output),
        }
        eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")

        print(f"[EVAL] attempt={attempt}/{max_attempts}, passed={last_eval['passed']}, score={last_eval['score']}")
        if last_eval.get("summary"):
            print(f"[EVAL] summary: {last_eval['summary']}")

        if last_eval["passed"] or attempt == max_attempts:
            shutil.copyfile(attempt_output, final_output)
            print(f"[FINAL] Use file: {final_output}")
            if not last_eval["passed"]:
                print("[FINAL] Reached max attempts; latest suggestions:")
                for s in last_eval.get("suggestions", []):
                    print(f"- {s}")
            break

        issues = last_eval.get("issues", [])
        suggestions = last_eval.get("suggestions", [])
        feedback = "\n".join([f"Issue: {x}" for x in issues] + [f"Suggestion: {x}" for x in suggestions]).strip()


if __name__ == "__main__":
    main()


