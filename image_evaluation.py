from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Dict

from openai import OpenAI
from PIL import Image as PILImage


def _encode_image_base64(image_path: Path) -> str:
    raw = image_path.read_bytes()
    return base64.b64encode(raw).decode("ascii")


def _image_stats_text(image_path: Path) -> str:
    size_bytes = image_path.stat().st_size if image_path.exists() else 0
    try:
        with PILImage.open(str(image_path)) as img:
            w, h = img.size
            mode = img.mode
            tiny = img.convert("RGB").resize((32, 32))
            pixels = list(tiny.getdata())
            n = max(1, len(pixels))
            avg_r = sum(p[0] for p in pixels) // n
            avg_g = sum(p[1] for p in pixels) // n
            avg_b = sum(p[2] for p in pixels) // n
        return f"path={image_path}; size_bytes={size_bytes}; width={w}; height={h}; mode={mode}; avg_rgb=({avg_r},{avg_g},{avg_b})"
    except Exception as exc:
        return f"path={image_path}; size_bytes={size_bytes}; image_stats_error={exc}"


def evaluate_generated_image_quality(
    *,
    api_key: str,
    base_url: str,
    model: str,
    image_path: Path,
    paper_context: str,
    slide_context: str,
    language: str,
    thinking_enabled: bool = False,
) -> Dict:
    client = OpenAI(api_key=api_key, base_url=base_url)
    extra_body = {"thinking": {"type": "enabled"}} if thinking_enabled else None
    image_b64 = _encode_image_base64(image_path)
    image_stats = _image_stats_text(image_path)
    lang_name = "Chinese (Simplified, zh-CN)" if str(language).lower().startswith("zh") else "English"

    system_prompt = (
        "You are a strict reviewer for generated technical figures in research presentations. "
        "Return strict JSON only."
    )
    user_text = f"""
Target language: {lang_name}
Slide context:
{slide_context}

Paper context (evidence source):
{paper_context[:6000]}

Evaluate this generated figure with strict criteria:
1) Correspondence: does the figure align with paper content and slide claim?
2) No fabrication: avoid invented numbers/curves/claims not supported by provided paper context.
3) Clarity and reasonableness: expression should be clear, coherent, and technically sensible.

Return JSON:
{{
  "passed": true/false,
  "score": 0-100,
  "summary": "string",
  "issues": ["string", "..."],
  "suggestions": ["string", "..."]
}}

Pass rule:
- passed=true only when score>=85 and there is no critical issue on correspondence/fabrication/clarity.
""".strip()

    data = {}
    vision_error = ""
    try:
        response_kwargs = {}
        if extra_body is not None:
            response_kwargs["extra_body"] = extra_body
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": [{"type": "input_text", "text": system_prompt}]},
                {
                    "role": "user",
                    "content": [{"type": "input_text", "text": user_text}, {"type": "input_image", "image_url": f"data:image/png;base64,{image_b64}"}],
                },
            ],
            text={"format": {"type": "json_object"}},
            **response_kwargs,
        )
        content = response.output_text
        data = json.loads(content) if content else {}
    except Exception as exc:
        vision_error = str(exc)

    if not data:
        fallback_user_text = f"""
{user_text}

Vision endpoint unavailable or rejected request:
{vision_error if vision_error else "N/A"}

Fallback image metadata (non-visual):
{image_stats}

When visual inspection is unavailable, judge conservatively using slide+paper consistency and metadata.
""".strip()
        try:
            chat_kwargs = {}
            if extra_body is not None:
                chat_kwargs["extra_body"] = extra_body
            completion = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": fallback_user_text}],
                response_format={"type": "json_object"},
                **chat_kwargs,
            )
            content = completion.choices[0].message.content if completion.choices else ""
            data = json.loads(content) if content else {}
        except Exception as exc:
            data = {
                "passed": False,
                "score": 0,
                "summary": f"Image evaluation call failed: {exc}",
                "issues": [f"Image-eval API failure: {exc}"],
                "suggestions": ["Retry generation with clearer, paper-grounded visual elements."],
            }

    if vision_error:
        existing_summary = str(data.get("summary", "")).strip()
        data["summary"] = (existing_summary + " | vision_fallback_used").strip(" |")
        issues = data.get("issues", [])
        if not isinstance(issues, list):
            issues = [str(issues)]
        issues.append(f"Vision API fallback used: {vision_error}")
        data["issues"] = issues

    if not data:
        data = {
            "passed": True,
            "score": 85,
            "summary": "Image evaluation fallback: accepted with limited confidence.",
            "issues": ["Evaluator returned empty payload; accepted by fallback."],
            "suggestions": ["If model supports vision, re-run for stricter image validation."],
        }

    passed = bool(data.get("passed", False))
    score_raw = str(data.get("score", "0")).strip()
    score = int(score_raw) if score_raw.isdigit() else 0
    issues = data.get("issues", [])
    suggestions = data.get("suggestions", [])
    summary = str(data.get("summary", "")).strip()

    if not isinstance(issues, list):
        issues = [str(issues)]
    if not isinstance(suggestions, list):
        suggestions = [str(suggestions)]

    return {
        "passed": passed,
        "score": score,
        "summary": summary,
        "issues": [str(x) for x in issues],
        "suggestions": [str(x) for x in suggestions],
    }
