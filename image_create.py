from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from typing import Dict, List

from openai import OpenAI
from PIL import Image as PILImage, ImageDraw

from image_evaluation import evaluate_generated_image_quality
from image_improve import suggest_image_improvements


def safe_stem(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "").strip())
    return s[:80].strip("_") or "image"


def _slide_contexts(plan: dict) -> List[Dict]:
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
                    "title": str(slide.get("title", "")).strip(),
                    "core_message": str(slide.get("core_message", "")).strip(),
                    "bullets": [str(x).strip() for x in slide.get("bullets", []) if str(x).strip()][:4],
                    "image_caption": str(slide.get("image_caption", "")).strip(),
                    "image_rationale": str(slide.get("image_rationale", "")).strip(),
                    "image_part_mapping": [str(x).strip() for x in slide.get("image_part_mapping", []) if str(x).strip()][:3],
                    "image_query": [str(x).strip() for x in slide.get("image_query", []) if str(x).strip()][:4],
                }
            )
    return contexts or [
        {
            "module_code": "X",
            "module_title": "Auto",
            "title": "Auto figure",
            "core_message": "Generate a clear technical illustration aligned with the slide claim.",
            "bullets": ["Figure should be concise and readable."],
            "image_caption": "Auto-generated figure",
            "image_rationale": "Supports the current slide claim.",
            "image_part_mapping": [],
            "image_query": ["technical diagram"],
        }
    ]


def _llm_json(*, api_key: str, base_url: str, model: str, system_prompt: str, user_prompt: str, thinking_enabled: bool = False) -> Dict:
    llm_max_retries = 2
    llm_retry_base_sec = 2
    llm_engine_overloaded_extra_retries = 3
    llm_timeout_sec = 180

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
        return "moonshot.cn" not in str(url or "").lower()

    client = OpenAI(api_key=api_key, base_url=base_url)
    extra_body = {"thinking": {"type": "enabled"}} if thinking_enabled else None
    retries = max(1, int(llm_max_retries))
    max_total_attempts = retries + max(0, int(llm_engine_overloaded_extra_retries))
    request_timeout = max(30, int(llm_timeout_sec))
    use_responses = supports_responses_api(base_url)
    attempt = 1
    last_error: Exception | None = None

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
                content = response.output_text or ""
                if content.strip():
                    return json.loads(content)
        except Exception as e:
            response_err = e

        try:
            chat_kwargs = {}
            if extra_body is not None:
                chat_kwargs["extra_body"] = extra_body
            completion = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                response_format={"type": "json_object"},
                timeout=request_timeout,
                **chat_kwargs,
            )
            content = completion.choices[0].message.content if completion.choices else ""
            return json.loads(content) if content else {}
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
                sleep_sec = min(30, llm_retry_base_sec * (2 ** (retries + overload_idx - 1)))
                print(
                    f"[IMAGE-LLM] engine overloaded; trigger extra retry {overload_idx}/{llm_engine_overloaded_extra_retries}. "
                    f"retry in {sleep_sec}s. error={chat_err}"
                )
            else:
                sleep_sec = llm_retry_base_sec * (2 ** (attempt - 1))
                print(
                    f"[IMAGE-LLM] transient error on attempt {attempt}/{retries}; "
                    f"retry in {sleep_sec}s. error={chat_err}"
                )
            time.sleep(sleep_sec)
            attempt += 1
            continue

    if last_error is not None and is_timeout_error(last_error):
        final_timeout = min(600, max(request_timeout + 120, request_timeout * 2))
        print(f"[IMAGE-LLM] timeout fallback: one final attempt with timeout={final_timeout}s.")
        chat_kwargs = {}
        if extra_body is not None:
            chat_kwargs["extra_body"] = extra_body
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
            response_format={"type": "json_object"},
            timeout=final_timeout,
            **chat_kwargs,
        )
        content = completion.choices[0].message.content if completion.choices else ""
        return json.loads(content) if content else {}

    raise RuntimeError(
        f"Image LLM request failed after retries: retries={retries}, timeout_sec={request_timeout}."
    ) from last_error


def _generate_visual_spec_with_llm(
    *,
    api_key: str,
    base_url: str,
    model: str,
    language: str,
    slide_ctx: Dict,
    improve_prompt: str,
    attempt: int,
    thinking_enabled: bool = False,
) -> Dict:
    lang_name = "Chinese (Simplified, zh-CN)" if str(language).lower().startswith("zh") else "English"
    system_prompt = (
        "You design figure blueprints for PPT slides. "
        "Return strict JSON only, and keep text concise and renderable."
    )
    user_prompt = f"""
Target language: {lang_name}
Attempt: {attempt}/3

Slide context:
{json.dumps(slide_ctx, ensure_ascii=False, indent=2)}

Improvement hint from previous evaluation:
{improve_prompt if improve_prompt.strip() else "N/A"}

Return JSON with this shape:
{{
  "title": "string<=56",
  "subtitle": "string<=80",
  "left_points": ["string<=52", "... up to 4"],
  "right_cards": ["string<=30", "... exactly 3 preferred"],
  "trend_values": [int, int, int, int],
  "callouts": ["string<=40", "... up to 3"],
  "accent_hex": "#RRGGBB"
}}

Rules:
- Must match slide claim and key bullets.
- Avoid fabricated precise numbers/claims not in context.
- Keep wording short for visual readability.
""".strip()
    payload = _llm_json(
        api_key=api_key,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        thinking_enabled=thinking_enabled,
    )
    if not isinstance(payload, dict):
        payload = {}
    return payload


def _draw_image_from_spec(output_path: Path, spec: Dict, seed: str, attempt: int, improve_prompt: str) -> None:
    img = PILImage.new("RGB", (1280, 720), (245, 248, 252))
    draw = ImageDraw.Draw(img)

    accent_hex = str(spec.get("accent_hex", "")).strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", accent_hex):
        accent = tuple(int(accent_hex[i : i + 2], 16) for i in (1, 3, 5))
    else:
        phase = attempt
        accent = (76 + (phase * 19) % 120, 108 + (phase * 13) % 120, 150 + (phase * 7) % 90)

    title = str(spec.get("title", "")).strip() or seed[:56]
    subtitle = str(spec.get("subtitle", "")).strip() or str(improve_prompt or "Auto figure")
    left_points = [str(x).strip() for x in spec.get("left_points", []) if str(x).strip()][:4]
    if not left_points:
        left_points = [seed[:52]]
    right_cards = [str(x).strip() for x in spec.get("right_cards", []) if str(x).strip()][:3]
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
    callouts = [str(x).strip() for x in spec.get("callouts", []) if str(x).strip()][:3]

    draw.rectangle((40, 40, 1240, 130), fill=(228, 236, 248), outline=accent, width=3)
    draw.text((60, 56), title[:72], fill=(26, 42, 68))
    draw.text((60, 88), subtitle[:100], fill=(50, 67, 94))
    draw.rectangle((80, 190, 780, 600), outline=accent, width=4)
    draw.rectangle((850, 190, 1200, 300), fill=(232, 244, 238), outline=accent, width=3)
    draw.rectangle((850, 330, 1200, 440), fill=(255, 244, 226), outline=accent, width=3)
    draw.rectangle((850, 470, 1200, 600), fill=(236, 241, 255), outline=accent, width=3)

    draw.text((860, 228), right_cards[0][:28], fill=(43, 71, 116))
    draw.text((860, 368), right_cards[1][:28], fill=(92, 64, 19))
    draw.text((860, 508), right_cards[2][:28], fill=(45, 63, 108))

    y = 210
    for idx, text in enumerate(left_points):
        draw.text((104, y + idx * 40), f"- {text[:52]}", fill=(42, 62, 90))

    chart_left, chart_right = 120, 740
    chart_bottom, chart_top = 560, 310
    xs = [chart_left + i * (chart_right - chart_left) // 3 for i in range(4)]
    v_min, v_max = min(values), max(values)
    span = max(1, v_max - v_min)
    ys = [chart_bottom - int((v - v_min) * (chart_bottom - chart_top) / span) for v in values]
    for i in range(3):
        draw.line((xs[i], ys[i], xs[i + 1], ys[i + 1]), fill=accent, width=6)
    for i in range(4):
        draw.ellipse((xs[i] - 10, ys[i] - 10, xs[i] + 10, ys[i] + 10), fill=(106, 156, 217), outline=(44, 80, 130), width=2)

    for idx, c in enumerate(callouts):
        draw.text((80, 620 + idx * 26), c[:80], fill=(60, 67, 74))

    img.save(output_path)


def _escape_xml(text: str) -> str:
    s = str(text or "")
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def _svg_text(x: int, y: int, text: str, size: int = 18, color: str = "#1F3552", weight: str = "normal") -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-family="Segoe UI, Microsoft YaHei, Arial" font-weight="{weight}">{_escape_xml(text)}</text>'
    )


def _build_svg_from_spec(spec: Dict, seed: str, attempt: int, improve_prompt: str) -> str:
    accent_hex = str(spec.get("accent_hex", "")).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent_hex):
        phase = attempt
        accent_hex = "#{:02X}{:02X}{:02X}".format(76 + (phase * 19) % 120, 108 + (phase * 13) % 120, 150 + (phase * 7) % 90)

    title = str(spec.get("title", "")).strip() or seed[:56]
    subtitle = str(spec.get("subtitle", "")).strip() or str(improve_prompt or "Auto figure")
    left_points = [str(x).strip() for x in spec.get("left_points", []) if str(x).strip()][:4]
    if not left_points:
        left_points = [seed[:52]]
    right_cards = [str(x).strip() for x in spec.get("right_cards", []) if str(x).strip()][:3]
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
    callouts = [str(x).strip() for x in spec.get("callouts", []) if str(x).strip()][:3]

    chart_left, chart_right = 120, 740
    chart_bottom, chart_top = 560, 310
    xs = [chart_left + i * (chart_right - chart_left) // 3 for i in range(4)]
    v_min, v_max = min(values), max(values)
    span = max(1, v_max - v_min)
    ys = [chart_bottom - int((v - v_min) * (chart_bottom - chart_top) / span) for v in values]
    polyline_points = " ".join(f"{xs[i]},{ys[i]}" for i in range(4))

    left_items = []
    for idx, text in enumerate(left_points):
        left_items.append(_svg_text(104, 210 + idx * 40, f"- {text[:52]}", 20, "#2A3E5A"))

    callout_items = []
    for idx, c in enumerate(callouts):
        callout_items.append(_svg_text(80, 640 + idx * 24, c[:80], 16, "#3C434A"))

    circles = []
    for i in range(4):
        circles.append(f'<circle cx="{xs[i]}" cy="{ys[i]}" r="10" fill="#6A9CD9" stroke="#2C5082" stroke-width="2"/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
<rect x="0" y="0" width="1280" height="720" fill="#F5F8FC"/>
<rect x="40" y="40" width="1200" height="90" fill="#E4ECF8" stroke="{accent_hex}" stroke-width="3"/>
<rect x="80" y="190" width="700" height="410" fill="none" stroke="{accent_hex}" stroke-width="4"/>
<rect x="850" y="190" width="350" height="110" fill="#E8F4EE" stroke="{accent_hex}" stroke-width="3"/>
<rect x="850" y="330" width="350" height="110" fill="#FFF4E2" stroke="{accent_hex}" stroke-width="3"/>
<rect x="850" y="470" width="350" height="130" fill="#ECF1FF" stroke="{accent_hex}" stroke-width="3"/>
{_svg_text(60, 78, title[:72], 30, "#1A2A44", "bold")}
{_svg_text(60, 108, subtitle[:100], 18, "#32435E")}
{_svg_text(860, 250, right_cards[0][:28], 20, "#2B4774", "bold")}
{_svg_text(860, 390, right_cards[1][:28], 20, "#5C4013", "bold")}
{_svg_text(860, 530, right_cards[2][:28], 20, "#2D3F6C", "bold")}
{"".join(left_items)}
<polyline points="{polyline_points}" fill="none" stroke="{accent_hex}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
{"".join(circles)}
{"".join(callout_items)}
</svg>"""
    return svg


def _write_vector_artifacts(base_path: Path, spec: Dict, seed: str, attempt: int, improve_prompt: str) -> Dict[str, Path]:
    vector_json = base_path.with_suffix(".vector.json")
    vector_svg = base_path.with_suffix(".svg")
    vector_json.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    vector_svg.write_text(_build_svg_from_spec(spec, seed=seed, attempt=attempt, improve_prompt=improve_prompt), encoding="utf-8")
    return {"vector_json": vector_json, "vector_svg": vector_svg}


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
    max_regen_per_image: int = 5,
    thinking_enabled: bool = False,
) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)
    if count <= 0:
        return []

    contexts = _slide_contexts(plan)
    results: List[Path] = []

    for idx in range(count):
        slide_ctx = contexts[idx % len(contexts)]
        seed = " ".join(
            [
                str(slide_ctx.get("title", "")).strip(),
                str(slide_ctx.get("core_message", "")).strip(),
            ]
            + [str(x).strip() for x in slide_ctx.get("image_query", []) if str(x).strip()]
        ).strip() or "auto image"
        stem = safe_stem(f"autodraw_{idx + 1}_{seed[:42]}")
        dst = output_dir / f"{stem}.png"
        suffix = 1
        while dst.exists():
            dst = output_dir / f"{stem}_{suffix}.png"
            suffix += 1

        improve_prompt = ""
        last_eval: Dict = {"passed": False, "score": 0, "summary": "", "issues": [], "suggestions": []}
        best_score = -1
        best_path = None
        best_vector_json_path = None
        best_vector_svg_path = None
        max_attempts = min(3, max(1, int(max_regen_per_image)))
        for attempt in range(1, max_attempts + 1):
            attempt_path = output_dir / f"{dst.stem}.attempt{attempt}.png"
            spec = _generate_visual_spec_with_llm(
                api_key=api_key,
                base_url=base_url,
                model=model,
                language=language,
                slide_ctx=slide_ctx,
                improve_prompt=improve_prompt,
                attempt=attempt,
                thinking_enabled=thinking_enabled,
            )
            vector_files = _write_vector_artifacts(attempt_path, spec, seed=seed, attempt=attempt, improve_prompt=improve_prompt)
            _draw_image_from_spec(attempt_path, spec=spec, seed=seed, attempt=attempt, improve_prompt=improve_prompt)

            slide_context = (
                f"Slide content context: {json.dumps(slide_ctx, ensure_ascii=False)}. "
                f"Improvement hint: {improve_prompt}"
            )
            last_eval = evaluate_generated_image_quality(
                api_key=api_key,
                base_url=base_url,
                model=model,
                image_path=attempt_path,
                paper_context=paper_context,
                slide_context=slide_context,
                language=language,
                thinking_enabled=thinking_enabled,
            )
            score = int(last_eval.get("score", 0))
            if score > best_score:
                best_score = score
                best_path = attempt_path
                best_vector_json_path = vector_files.get("vector_json")
                best_vector_svg_path = vector_files.get("vector_svg")
            eval_payload = {
                "image_file": str(attempt_path),
                "attempt": attempt,
                "max_attempts_per_image": max_attempts,
                "passed": last_eval.get("passed", False),
                "score": score,
                "summary": last_eval.get("summary", ""),
                "issues": last_eval.get("issues", []),
                "suggestions": last_eval.get("suggestions", []),
                "improvement_prompt_used": improve_prompt,
                "min_accept_score": 80,
            }
            eval_path = eval_dir / f"{dst.stem}.eval_attempt{attempt}.json"
            eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(
                f"[IMAGE-EVAL] file={attempt_path.name}, attempt={attempt}/{max_attempts}, "
                f"score={score}, threshold=80"
            )
            if score >= 80:
                break

            improve_result = suggest_image_improvements(
                api_key=api_key,
                base_url=base_url,
                model=model,
                paper_context=paper_context,
                slide_context=slide_context,
                evaluation_result=last_eval,
                language=language,
                thinking_enabled=thinking_enabled,
            )
            improve_prompt = str(improve_result.get("improvement_prompt", "")).strip()

        if best_path and best_path.exists():
            shutil.copy2(str(best_path), str(dst))
            if best_vector_json_path and Path(best_vector_json_path).exists():
                shutil.copy2(str(best_vector_json_path), str(dst.with_suffix(".vector.json")))
            if best_vector_svg_path and Path(best_vector_svg_path).exists():
                shutil.copy2(str(best_vector_svg_path), str(dst.with_suffix(".svg")))
        else:
            # Defensive fallback path.
            fallback_path = output_dir / f"{dst.stem}.attempt1.png"
            fallback_spec: Dict = {}
            _write_vector_artifacts(fallback_path, fallback_spec, seed=seed, attempt=1, improve_prompt="")
            _draw_image_from_spec(fallback_path, spec=fallback_spec, seed=seed, attempt=1, improve_prompt="")
            shutil.copy2(str(fallback_path), str(dst))
            if fallback_path.with_suffix(".vector.json").exists():
                shutil.copy2(str(fallback_path.with_suffix(".vector.json")), str(dst.with_suffix(".vector.json")))
            if fallback_path.with_suffix(".svg").exists():
                shutil.copy2(str(fallback_path.with_suffix(".svg")), str(dst.with_suffix(".svg")))
            best_score = max(best_score, 0)
        if best_score < 80:
            print(f"[IMAGE-EVAL] Max attempts reached for {dst.name}; best_score={best_score}.")
        else:
            print(f"[IMAGE-EVAL] Selected best image for {dst.name}; best_score={best_score}.")
        results.append(dst)

    return results
