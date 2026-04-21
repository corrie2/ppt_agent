from __future__ import annotations

import argparse
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from openai import OpenAI
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


MODULES: List[Tuple[str, str]] = [
    ("A", "Background"),
    ("B", "Method"),
    ("C", "Analysis & Experiments"),
    ("D", "Conclusion"),
]

CHAIN = "Problem -> Why hard -> Why existing methods fail -> Curator core design -> Algorithm details -> Experimental conclusions -> Insights & limitations"
OUTPUT_PPT_DIR = Path(r"E:\\workspace\\agentdemo\\agent1\\output\\ppt")
OUTPUT_JSON_DIR = Path(r"E:\\workspace\\agentdemo\\agent1\\output\\json")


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


def get_api_key(cli_key: str) -> str:
    if cli_key.strip():
        return cli_key.strip()
    entered = input("Please enter DeepSeek API Key: ").strip()
    if not entered:
        raise ValueError("API key is required. Provide --api-key or input at prompt.")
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


def call_llm_json(api_key: str, base_url: str, model: str, system_prompt: str, user_prompt: str) -> dict:
    client = OpenAI(api_key=api_key, base_url=base_url)
    try:
        response = client.responses.create(
            model=model,
            input=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            text={"format": {"type": "json_object"}},
        )
        return json.loads(response.output_text)
    except Exception:
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            response_format={"type": "json_object"},
        )
        content = completion.choices[0].message.content if completion.choices else ""
        if not content:
            raise RuntimeError("LLM returned empty content.")
        return json.loads(content)


def build_plan_with_llm(
    title: str,
    papers: List[PaperDoc],
    images: List[ImageAsset],
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    total_slides: int,
    improvement_feedback: str = "",
) -> dict:
    counts = distribute_counts(total_slides)
    paper_text = "\n\n".join(f"## {p.path.name}\n{p.text[:3500]}" for p in papers)
    image_names = [x.path.name for x in images]

    system_prompt = (
        "You are an expert research-presentation writer. "
        "Generate high-quality slide content grounded in paper evidence. "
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
          "title": "string",
          "core_message": "string",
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
9) speaker_notes should be 3-6 sentences.
""".strip()

    if improvement_feedback.strip():
        user_prompt += f"\n\nPrevious quality-review feedback (must fix this round):\n{improvement_feedback.strip()}\n"

    return call_llm_json(api_key, base_url, model, system_prompt, user_prompt)


def normalize_plan(raw: dict, total_slides: int) -> dict:
    counts = distribute_counts(total_slides)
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
            bullets = s.get("bullets", [])
            if not isinstance(bullets, list):
                continue
            bullets = [str(x).strip() for x in bullets if str(x).strip()]
            if len(bullets) < 4:
                continue

            mapping = s.get("image_part_mapping", [])
            if not isinstance(mapping, list):
                mapping = []
            mapping = [str(x).strip() for x in mapping if str(x).strip()]
            if not mapping:
                mapping = [f"Point{i+1} -> corresponding figure region (please refine)" for i in range(min(3, len(bullets)))]

            slides.append(
                {
                    "title": str(s.get("title", "Untitled")).strip() or "Untitled",
                    "core_message": str(s.get("core_message", "")).strip(),
                    "innovation_detail": str(s.get("innovation_detail", "")).strip()
                    or "Missing innovation detail: explain novelty mechanism and gain.",
                    "data_structure_explanation": str(s.get("data_structure_explanation", "")).strip()
                    or "N/A: this slide does not involve a new data structure.",
                    "bullets": bullets[:5],
                    "image_query": s.get("image_query", []) if isinstance(s.get("image_query", []), list) else [],
                    "image_caption": str(s.get("image_caption", "Related figure")).strip(),
                    "image_rationale": str(s.get("image_rationale", "This figure supports the slide claim.")).strip(),
                    "image_part_mapping": mapping[:5],
                    "speaker_notes": str(s.get("speaker_notes", "")).strip(),
                }
            )

        expected = counts[code]
        if len(slides) < expected:
            raise ValueError(f"Module {code} slide count insufficient: expected={expected}, actual={len(slides)}")
        modules.append(
            {
                "module_code": code,
                "module_title": str(mod.get("module_title", default_title)).strip() or default_title,
                "divider_message": str(mod.get("divider_message", f"Module {code}: {default_title}")).strip(),
                "slides": slides[:expected],
            }
        )

    return {"deck_subtitle": str(raw.get("deck_subtitle", "LLM Generated Deck")).strip(), "modules": modules}


def match_score(text: str, tokens: List[str]) -> int:
    lower = text.lower()
    return sum(1 for t in tokens if t and t in lower)


def assign_images(plan: dict, images: List[ImageAsset]) -> None:
    if not images:
        raise ValueError("Image directory is empty.")
    used: List[ImageAsset] = []
    for mod in plan.get("modules", []):
        candidates = [x for x in images if x not in used] or images
        key = f"{mod.get('module_title','')} {mod.get('divider_message','')}"
        image = max(candidates, key=lambda x: match_score(key, x.tokens))
        mod["divider_image_path"] = str(image.path)
        if image not in used:
            used.append(image)

        for slide in mod.get("slides", []):
            candidates = [x for x in images if x not in used] or images
            key = " ".join([str(slide.get("title", "")), str(slide.get("core_message", ""))] + [str(k) for k in slide.get("image_query", [])])
            image = max(candidates, key=lambda x: match_score(key, x.tokens))
            slide["image_path"] = str(image.path)
            if image not in used:
                used.append(image)


def summarize_plan_for_eval(plan: dict) -> str:
    lines: List[str] = [f"deck_subtitle={plan.get('deck_subtitle','')}"]
    for mod in plan.get("modules", []):
        lines.append(f"[Module {mod.get('module_code','')}] {mod.get('module_title','')}")
        for idx, slide in enumerate(mod.get("slides", []), start=1):
            bullets = slide.get("bullets", [])[:3]
            mapping = slide.get("image_part_mapping", [])[:3]
            lines.append(
                f"- Slide{idx}: title={slide.get('title','')}; core={slide.get('core_message','')}; "
                f"innovation={slide.get('innovation_detail','')}; data_struct={slide.get('data_structure_explanation','')}; "
                f"caption={slide.get('image_caption','')}; rationale={slide.get('image_rationale','')}; "
                f"bullets={bullets}; mapping={mapping}"
            )
    return "\n".join(lines)


def evaluate_ppt_quality(
    api_key: str,
    base_url: str,
    model: str,
    summary_text: str,
    attempt: int,
    max_attempts: int,
) -> dict:
    system_prompt = "You are a strict PPT quality reviewer for graduate research presentations. Return strict JSON only."
    user_prompt = f"""
Attempt: {attempt}/{max_attempts}
Review this generated PPT summary.

Evaluation criteria:
1) Structure and logic completeness.
2) Technical depth and evidence quality.
3) Innovation explanation depth (novelty mechanism and benefit).
4) New data-structure explanation quality (design, operations, complexity/benefit; explicit N/A only when justified).
5) Image-text alignment.
6) image_part_mapping specificity (must map points to specific figure parts).
7) Clarity and non-generic language.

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
- passed=true only when score>=85 and there is no critical issue in innovation detail, data-structure explanation, image mapping, or logic chain.
""".strip()
    result = call_llm_json(api_key, base_url, model, system_prompt, user_prompt)
    passed = bool(result.get("passed", False))
    score_raw = str(result.get("score", "0"))
    score = int(score_raw) if score_raw.isdigit() else 0
    issues = result.get("issues", []) if isinstance(result.get("issues", []), list) else []
    suggestions = result.get("suggestions", []) if isinstance(result.get("suggestions", []), list) else []
    summary = str(result.get("summary", "")).strip()
    return {"passed": passed, "score": score, "issues": issues, "suggestions": suggestions, "summary": summary}


def add_footer(slide, font: str, color: RGBColor, text: str, page_no: int) -> None:
    box = slide.shapes.add_textbox(Inches(0.5), Inches(7.15), Inches(12.2), Inches(0.2))
    tf = box.text_frame
    tf.text = f"{text} | Page {page_no}"
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    style_text(p, font, 10, color)


def render_ppt(args: argparse.Namespace, plan: dict, output_path: Path) -> None:
    font = args.font_cn if args.language.lower().startswith("zh") else args.font_en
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
    st.text_frame.text = plan.get("deck_subtitle", "LLM Generated Deck")
    style_text(st.text_frame.paragraphs[0], font, 20, text_color)
    add_footer(slide, font, footer_color, args.footer_text, 1)

    page_no = 2
    for mod in plan.get("modules", []):
        # Module divider
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = bg_color
        h = slide.shapes.add_textbox(Inches(0.7), Inches(1.7), Inches(7.4), Inches(1.5))
        h.text_frame.text = f"Module {mod.get('module_code','')} | {mod.get('module_title','')}"
        style_text(h.text_frame.paragraphs[0], font, 40, title_color, True)
        if mod.get("divider_image_path") and Path(str(mod["divider_image_path"])).exists():
            slide.shapes.add_picture(str(mod["divider_image_path"]), Inches(7.0), Inches(1.65), width=Inches(6.0), height=Inches(4.6))
        add_footer(slide, font, footer_color, args.footer_text, page_no)
        page_no += 1

        for sp in mod.get("slides", []):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = bg_color

            title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.45), Inches(12.2), Inches(0.8))
            title_box.text_frame.text = str(sp.get("title", "Untitled"))
            style_text(title_box.text_frame.paragraphs[0], font, 30, title_color, True)

            msg = slide.shapes.add_textbox(Inches(0.5), Inches(1.1), Inches(12.2), Inches(0.5))
            msg.text_frame.text = str(sp.get("core_message", ""))
            style_text(msg.text_frame.paragraphs[0], font, 14, text_color)

            innovation_box = slide.shapes.add_textbox(Inches(0.6), Inches(1.64), Inches(6.2), Inches(0.44))
            innovation_box.text_frame.text = f"Innovation detail: {sp.get('innovation_detail','')}"
            style_text(innovation_box.text_frame.paragraphs[0], font, 10, text_color, True)

            ds_box = slide.shapes.add_textbox(Inches(0.6), Inches(2.02), Inches(6.2), Inches(0.42))
            ds_box.text_frame.text = f"New data structure: {sp.get('data_structure_explanation','')}"
            style_text(ds_box.text_frame.paragraphs[0], font, 10, text_color)

            left = slide.shapes.add_textbox(Inches(0.6), Inches(2.42), Inches(6.2), Inches(3.95))
            left.text_frame.text = "\n".join([f"- {b}" for b in sp.get("bullets", [])[:5]])
            style_text(left.text_frame.paragraphs[0], font, 15, text_color)

            if sp.get("image_path") and Path(str(sp["image_path"])).exists():
                slide.shapes.add_picture(str(sp["image_path"]), Inches(7.0), Inches(1.65), width=Inches(6.0), height=Inches(3.95))

            cap = slide.shapes.add_textbox(Inches(7.0), Inches(5.65), Inches(6.0), Inches(0.3))
            cap.text_frame.text = f"Figure caption: {sp.get('image_caption','')}"
            style_text(cap.text_frame.paragraphs[0], font, 10, text_color, True)

            rationale = slide.shapes.add_textbox(Inches(7.0), Inches(5.96), Inches(6.0), Inches(0.44))
            rationale.text_frame.text = f"Figure rationale: {sp.get('image_rationale','')}"
            style_text(rationale.text_frame.paragraphs[0], font, 9, text_color)

            mapping_lines = [f"- {x}" for x in sp.get("image_part_mapping", [])[:4]]
            mapping = slide.shapes.add_textbox(Inches(7.0), Inches(6.40), Inches(6.0), Inches(0.58))
            mapping.text_frame.text = "Figure-part mapping:\n" + ("\n".join(mapping_lines) if mapping_lines else "- N/A")
            style_text(mapping.text_frame.paragraphs[0], font, 9, text_color)

            notes_text = str(sp.get("speaker_notes", "")).strip()
            if notes_text:
                notes = slide.notes_slide.notes_text_frame
                notes.clear()
                notes.text = notes_text

            add_footer(slide, font, footer_color, args.footer_text, page_no)
            page_no += 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"PPT created: {output_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LLM PPT Agent (DeepSeek)")
    parser.add_argument("--title", default="Auto-generated Presentation")
    parser.add_argument("--papers", "--paper", nargs="+", required=True)
    parser.add_argument("--images-dir", "--image-dir", required=True)
    parser.add_argument("--output", default="output.pptx")
    parser.add_argument("--api-key", default="", help="DeepSeek API key; prompt if empty.")
    parser.add_argument("--model", default="deepseek-reasoner")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--language", default="zh-CN")
    parser.add_argument("--total-slides", type=int, default=32)
    parser.add_argument("--max-regen", type=int, default=5, help="Max regeneration attempts (must be >=1).")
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

    api_key = get_api_key(args.api_key)
    papers = [PaperDoc(path=p, text=read_paper(p)) for p in paper_paths]
    images = collect_images(images_dir)

    max_attempts = int(args.max_regen)
    if max_attempts < 1:
        raise ValueError("--max-regen must be >= 1")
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
            improvement_feedback=feedback,
        )
        plan = normalize_plan(raw, args.total_slides)
        assign_images(plan, images)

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


