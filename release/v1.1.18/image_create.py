from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

from PIL import Image as PILImage, ImageDraw

from image_evaluation import evaluate_generated_image_quality
from image_improve import suggest_image_improvements


def safe_stem(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "").strip())
    return s[:80].strip("_") or "image"


def _candidate_seeds(plan: dict) -> List[str]:
    seeds: List[str] = []
    for mod in plan.get("modules", []):
        for slide in mod.get("slides", []):
            if not bool(slide.get("use_image", True)):
                continue
            text = " ".join(
                [
                    str(slide.get("title", "")).strip(),
                    str(slide.get("core_message", "")).strip(),
                ]
                + [str(x).strip() for x in slide.get("image_query", []) if str(x).strip()]
            ).strip()
            if text:
                seeds.append(text)
    return seeds or ["auto placeholder image"]


def _draw_image(output_path: Path, seed: str, attempt: int, improve_prompt: str) -> None:
    img = PILImage.new("RGB", (1280, 720), (245, 248, 252))
    draw = ImageDraw.Draw(img)
    phase = attempt
    accent = (76 + (phase * 19) % 120, 108 + (phase * 13) % 120, 150 + (phase * 7) % 90)
    draw.rectangle((40, 40, 1240, 130), fill=(228, 236, 248), outline=accent, width=3)
    draw.text((60, 72), seed[:72], fill=(26, 42, 68))
    draw.rectangle((80, 190, 780, 600), outline=accent, width=4)
    draw.rectangle((850, 190, 1200, 300), fill=(232, 244, 238), outline=accent, width=3)
    draw.rectangle((850, 330, 1200, 440), fill=(255, 244, 226), outline=accent, width=3)
    draw.rectangle((850, 470, 1200, 600), fill=(236, 241, 255), outline=accent, width=3)
    draw.line((120, 540, 740, max(240, 280 - attempt * 3)), fill=accent, width=6)
    draw.ellipse((220, 460, 290, 530), fill=(106, 156, 217), outline=(44, 80, 130), width=2)
    draw.ellipse((420, 390, 490, 460), fill=(106, 156, 217), outline=(44, 80, 130), width=2)
    draw.ellipse((620, 310, 690, 380), fill=(106, 156, 217), outline=(44, 80, 130), width=2)
    draw.text((860, 228), f"Auto Figure A (v{attempt})", fill=(43, 71, 116))
    draw.text((860, 368), f"Auto Figure B (v{attempt})", fill=(92, 64, 19))
    draw.text((860, 508), f"Auto Figure C (v{attempt})", fill=(45, 63, 108))
    if improve_prompt.strip():
        draw.text((80, 620), improve_prompt[:120], fill=(60, 67, 74))
    img.save(output_path)


def generate_images_with_quality_loop(
    *,
    plan: dict,
    count: int,
    output_dir: Path,
    eval_dir: Path,
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    paper_context: str,
    max_regen_per_image: int = 10,
) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)
    if count <= 0:
        return []

    seeds = _candidate_seeds(plan)
    results: List[Path] = []

    for idx in range(count):
        seed = seeds[idx % len(seeds)]
        stem = safe_stem(f"autodraw_{idx + 1}_{seed[:42]}")
        dst = output_dir / f"{stem}.png"
        suffix = 1
        while dst.exists():
            dst = output_dir / f"{stem}_{suffix}.png"
            suffix += 1

        improve_prompt = ""
        last_eval: Dict = {"passed": False, "score": 0, "summary": "", "issues": [], "suggestions": []}
        for attempt in range(1, max(1, int(max_regen_per_image)) + 1):
            _draw_image(dst, seed=seed, attempt=attempt, improve_prompt=improve_prompt)

            slide_context = f"Generated placeholder for slide concept: {seed}. Improvement hint: {improve_prompt}"
            last_eval = evaluate_generated_image_quality(
                api_key=api_key,
                base_url=base_url,
                model=model,
                image_path=dst,
                paper_context=paper_context,
                slide_context=slide_context,
                language=language,
            )
            eval_payload = {
                "image_file": str(dst),
                "attempt": attempt,
                "max_attempts_per_image": max_regen_per_image,
                "passed": last_eval.get("passed", False),
                "score": last_eval.get("score", 0),
                "summary": last_eval.get("summary", ""),
                "issues": last_eval.get("issues", []),
                "suggestions": last_eval.get("suggestions", []),
                "improvement_prompt_used": improve_prompt,
            }
            eval_path = eval_dir / f"{dst.stem}.eval_attempt{attempt}.json"
            eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(
                f"[IMAGE-EVAL] file={dst.name}, attempt={attempt}/{max_regen_per_image}, "
                f"passed={last_eval.get('passed', False)}, score={last_eval.get('score', 0)}"
            )
            if last_eval.get("passed", False):
                break

            improve_result = suggest_image_improvements(
                api_key=api_key,
                base_url=base_url,
                model=model,
                paper_context=paper_context,
                slide_context=slide_context,
                evaluation_result=last_eval,
                language=language,
            )
            improve_prompt = str(improve_result.get("improvement_prompt", "")).strip()

        if not last_eval.get("passed", False):
            print(f"[IMAGE-EVAL] Max attempts reached for {dst.name}; using latest generated image.")
        results.append(dst)

    return results
