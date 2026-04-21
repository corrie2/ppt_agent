from __future__ import annotations

import argparse
import json
from pathlib import Path

from ppt_pipeline import DEFAULT_ARTIFACT_ROOT, normalize_output_name, render_ppt, validate_artifact_root_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render-only PPT entrypoint backed by ppt_pipeline.render_ppt")
    parser.add_argument("--plan-json", required=True, help="Normalized plan JSON to render.")
    parser.add_argument("--output", default="output.pptx", help="Target PPTX path.")
    parser.add_argument("--title", default="Auto-generated Presentation", help="Deck title used on the cover slide.")
    parser.add_argument("--language", default="zh-CN", help="Deck language, for example zh-CN or en-US.")
    parser.add_argument("--footer-text", default="Internal Use Only", help="Footer text rendered on each slide.")
    parser.add_argument("--font-cn", default="Microsoft YaHei", help="Chinese font family.")
    parser.add_argument("--font-en", default="Calibri", help="English font family.")
    parser.add_argument(
        "--image-cache-dir",
        default="",
        help="Optional cache directory used when converting unsupported images before PPT embedding.",
    )
    return parser.parse_args()


def validate_render_plan(plan: dict) -> None:
    if not isinstance(plan, dict):
        raise ValueError("Plan JSON must be a top-level object.")
    modules = plan.get("modules", [])
    if not isinstance(modules, list):
        raise ValueError("Plan JSON must contain a list field: modules.")
    for idx, module in enumerate(modules, start=1):
        if not isinstance(module, dict):
            raise ValueError(f"Plan module #{idx} must be an object.")
        slides = module.get("slides", [])
        if not isinstance(slides, list):
            raise ValueError(f"Plan module #{idx} must contain a list field: slides.")
        for slide_idx, slide in enumerate(slides, start=1):
            if not isinstance(slide, dict):
                raise ValueError(f"Plan module #{idx} slide #{slide_idx} must be an object.")


def main() -> None:
    args = parse_args()
    plan_path = Path(args.plan_json).resolve()
    if not plan_path.exists():
        raise FileNotFoundError(f"Plan JSON not found: {plan_path}")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    validate_render_plan(plan)
    artifact_root = validate_artifact_root_path(DEFAULT_ARTIFACT_ROOT)
    output_name = normalize_output_name(args.output)
    requested_output = Path(args.output)
    if requested_output.is_absolute():
        output_dir = validate_artifact_root_path(requested_output.parent)
    else:
        output_dir = artifact_root / "render_only"
    output_path = (output_dir / output_name).resolve()
    cache_dir_value = str(args.image_cache_dir or "").strip()
    if cache_dir_value:
        requested_cache_dir = Path(cache_dir_value)
        if requested_cache_dir.is_absolute():
            cache_dir = validate_artifact_root_path(requested_cache_dir)
        else:
            cache_dir = validate_artifact_root_path(artifact_root / requested_cache_dir)
        args.image_cache_dir = cache_dir
    else:
        args.image_cache_dir = output_path.parent / ".image_cache"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    args.image_cache_dir.mkdir(parents=True, exist_ok=True)
    render_ppt(args, plan, output_path)


if __name__ == "__main__":
    main()
