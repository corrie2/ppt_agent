from __future__ import annotations

import json
from typing import Dict

from openai import OpenAI


def suggest_image_improvements(
    *,
    api_key: str,
    base_url: str,
    model: str,
    paper_context: str,
    slide_context: str,
    evaluation_result: Dict,
    language: str,
    thinking_enabled: bool = False,
) -> Dict:
    client = OpenAI(api_key=api_key, base_url=base_url)
    extra_body = {"thinking": {"type": "enabled"}} if thinking_enabled else None
    lang_name = "Chinese (Simplified, zh-CN)" if str(language).lower().startswith("zh") else "English"
    eval_json = json.dumps(evaluation_result, ensure_ascii=False, indent=2)

    system_prompt = (
        "You are an assistant that improves generated technical figures based on quality-review feedback. "
        "Return strict JSON only."
    )
    user_prompt = f"""
Target language: {lang_name}
Slide context:
{slide_context}

Paper context (evidence source):
{paper_context[:6000]}

Previous image evaluation result:
{eval_json}

Provide concise, actionable image-improvement instructions.
Focus on:
1) stronger correspondence with paper evidence,
2) remove any potentially fabricated numeric/claim implication,
3) clearer and more reasonable visual expression.

Return JSON:
{{
  "improvement_prompt": "string",
  "checklist": ["string", "..."]
}}
""".strip()

    try:
        chat_kwargs = {}
        if extra_body is not None:
            chat_kwargs["extra_body"] = extra_body
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            **chat_kwargs,
        )
        content = completion.choices[0].message.content if completion.choices else ""
        payload = json.loads(content) if content else {}
    except Exception:
        payload = {}

    prompt = str(payload.get("improvement_prompt", "")).strip()
    checklist = payload.get("checklist", [])
    if not isinstance(checklist, list):
        checklist = [str(checklist)]

    if not prompt:
        issues = evaluation_result.get("issues", []) if isinstance(evaluation_result, dict) else []
        suggestions = evaluation_result.get("suggestions", []) if isinstance(evaluation_result, dict) else []
        prompt = " ; ".join([str(x) for x in (issues + suggestions) if str(x).strip()][:6]).strip()
        if not prompt:
            prompt = "Improve paper correspondence, avoid fabricated implications, and increase visual clarity."
    if not checklist:
        checklist = [
            "Align labels and structure with paper evidence.",
            "Avoid unsupported numeric implications.",
            "Improve readability and logical layout.",
        ]

    return {"improvement_prompt": prompt, "checklist": [str(x) for x in checklist]}
