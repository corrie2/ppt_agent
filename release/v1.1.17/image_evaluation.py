from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Dict

from openai import OpenAI


def _encode_image_base64(image_path: Path) -> str:
    raw = image_path.read_bytes()
    return base64.b64encode(raw).decode("ascii")


def evaluate_generated_image_quality(
    *,
    api_key: str,
    base_url: str,
    model: str,
    image_path: Path,
    paper_context: str,
    slide_context: str,
    language: str,
) -> Dict:
    client = OpenAI(api_key=api_key, base_url=base_url)
    image_b64 = _encode_image_base64(image_path)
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

    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                        },
                    ],
                },
            ],
            response_format={"type": "json_object"},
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
