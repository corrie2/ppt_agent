from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import fields, is_dataclass
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, TypedDict

try:
    from langgraph.graph import END, StateGraph
except ModuleNotFoundError:
    END = "__end__"

    class StateGraph:
        """Small local fallback used when langgraph is not installed."""

        def __init__(self, _state_type: Any):
            self.nodes: dict[str, Any] = {}
            self.edges: dict[str, str] = {}
            self.conditional_edges: dict[str, tuple[Any, dict[str, str]]] = {}
            self.entry_point = ""

        def add_node(self, name: str, func: Any) -> None:
            self.nodes[name] = func

        def set_entry_point(self, name: str) -> None:
            self.entry_point = name

        def add_edge(self, source: str, target: str) -> None:
            self.edges[source] = target

        def add_conditional_edges(self, source: str, route_func: Any, path_map: dict[str, str]) -> None:
            self.conditional_edges[source] = (route_func, path_map)

        def compile(self) -> Any:
            graph = self

            class _CompiledGraph:
                def invoke(self, state: dict[str, Any]) -> dict[str, Any]:
                    node_name = graph.entry_point
                    current_state = state
                    while node_name and node_name != END:
                        node = graph.nodes[node_name]
                        current_state = node(current_state)
                        if node_name in graph.conditional_edges:
                            route_func, path_map = graph.conditional_edges[node_name]
                            route_key = route_func(current_state)
                            node_name = path_map[route_key]
                        else:
                            node_name = graph.edges.get(node_name, END)
                    return current_state

            return _CompiledGraph()

import ppt_repair
import ppt_review
from ppt_pipeline import (
    LLM_IMAGE_PAPER_CONTEXT_BUDGET,
    LLM_SUMMARY_TEXT_BUDGET,
    ImageAsset,
    MODULES,
    PaperDoc,
    RunContext,
    append_run_log,
    assign_images,
    build_plan_with_llm,
    build_targeted_slide_repairs_with_llm,
    call_llm_json,
    choose_kimi_thinking_mode,
    choose_model,
    choose_provider,
    collect_candidate_images,
    compact_text_for_llm,
    derive_web_image_queries,
    discover_reference_ppts,
    distribute_counts,
    ensure_model_access,
    estimate_layout_risk,
    fetch_available_models,
    fetch_web_images_prefer_bing,
    filter_images_for_current_papers,
    get_api_key,
    is_zh_language,
    manifest_relpath,
    parse_args,
    parse_bool_flag,
    polish_plan_content,
    prepare_run_context,
    read_paper,
    render_ppt,
    target_language_name,
    truncate_text,
    ui_labels,
    validate_artifact_root_path,
    validate_run_id_value,
    validate_runtime_args,
    write_local_image_index,
    write_run_manifest,
)


class PptGraphState(TypedDict, total=False):
    args: argparse.Namespace
    total_slides: int
    max_attempts: int
    llm_max_retries: int
    llm_timeout_sec: int
    divider_reuse_quality_gap_threshold: float
    paper_paths: list[Path]
    images_dir: Path | None
    provider: str
    api_key: str
    kimi_thinking_enabled: bool
    run_context: Any
    papers: list[PaperDoc]
    paper_context: str
    reference_ppts: list[Path]
    images: list[Any]
    image_source_label: str
    web_queries: list[str]
    manifest: dict[str, Any]
    feedback: str
    score_stagnant_rounds: int
    best_score_seen: int
    prev_issue_set: set[str]
    last_eval: dict[str, Any]
    attempt: int
    final_output: Path
    stop: bool
    stop_reason: str
    raw_plan: dict[str, Any]
    plan: dict[str, Any]
    attempt_output: Path
    plan_summary: str
    render_summary: str
    plan_review: dict[str, Any]
    render_review: dict[str, Any]
    hard_rule_review: dict[str, Any]
    review_error: str
    current_issue_set: set[str]
    early_stop_reason: str
    completion_status: str
    checkpoint_path: str
    checkpoint_node: str


def _init_last_eval() -> dict[str, Any]:
    return {
        "passed": False,
        "score": 0,
        "issues": [],
        "suggestions": [],
        "summary": "",
        "plan_review": {},
        "render_review": {},
        "hard_rule_review": {},
    }


def _checkpoint_dir(run_context: Any) -> Path:
    run_dir = getattr(run_context, "run_dir", None)
    if run_dir:
        return Path(run_dir) / "checkpoints"
    manifest_path = getattr(run_context, "manifest_path", None)
    if manifest_path:
        return Path(manifest_path).resolve().parent / "checkpoints"
    eval_dir = getattr(run_context, "eval_dir", None)
    if eval_dir:
        return Path(eval_dir).resolve().parent / "checkpoints"
    raise AttributeError("run_context does not expose run_dir/manifest_path/eval_dir for checkpoint storage")


def _serialize_graph_value(value: Any) -> Any:
    if isinstance(value, Path):
        return {"__type__": "Path", "value": str(value)}
    if isinstance(value, argparse.Namespace):
        return {
            "__type__": "Namespace",
            "value": {
                k: ({"__type__": "Secret", "value": ""} if str(k) == "api_key" else _serialize_graph_value(v))
                for k, v in vars(value).items()
            },
        }
    if isinstance(value, SimpleNamespace):
        return {
            "__type__": "SimpleNamespace",
            "value": {
                k: ({"__type__": "Secret", "value": ""} if str(k) == "api_key" else _serialize_graph_value(v))
                for k, v in vars(value).items()
            },
        }
    if is_dataclass(value) and not isinstance(value, type):
        type_name = type(value).__name__
        if type_name in {"PaperDoc", "ImageAsset", "RunContext"}:
            field_payload = {}
            for field in fields(value):
                field_value = getattr(value, field.name)
                if type_name == "PaperDoc" and field.name == "text":
                    field_value = ""
                field_payload[field.name] = _serialize_graph_value(field_value)
            return {
                "__type__": type_name,
                "value": field_payload,
            }
    if isinstance(value, PaperDoc):
        return {
            "__type__": "PaperDoc",
            "value": {
                "path": _serialize_graph_value(value.path),
                "text": "",
            },
        }
    if isinstance(value, ImageAsset):
        return {
            "__type__": "ImageAsset",
            "value": {
                "path": _serialize_graph_value(value.path),
                "tokens": list(value.tokens),
                "caption": value.caption,
                "ocr_text": value.ocr_text,
                "figure_type": value.figure_type,
                "source_paper": value.source_paper,
                "source_section": value.source_section,
                "figure_id": value.figure_id,
                "keywords": list(value.keywords),
                "embedding": list(value.embedding),
                "source_kind": value.source_kind,
                "quality_score": value.quality_score,
            },
        }
    if isinstance(value, RunContext):
        return {
            "__type__": "RunContext",
            "value": {
                "artifact_root": _serialize_graph_value(value.artifact_root),
                "run_id": value.run_id,
                "run_dir": _serialize_graph_value(value.run_dir),
                "ppt_dir": _serialize_graph_value(value.ppt_dir),
                "eval_dir": _serialize_graph_value(value.eval_dir),
                "plan_dir": _serialize_graph_value(value.plan_dir),
                "log_dir": _serialize_graph_value(value.log_dir),
                "image_dir": _serialize_graph_value(value.image_dir),
                "web_image_dir": _serialize_graph_value(value.web_image_dir),
                "canvas_image_dir": _serialize_graph_value(value.canvas_image_dir),
                "generated_image_dir": _serialize_graph_value(value.generated_image_dir),
                "image_eval_dir": _serialize_graph_value(value.image_eval_dir),
                "image_cache_dir": _serialize_graph_value(value.image_cache_dir),
                "local_index_path": _serialize_graph_value(value.local_index_path),
                "manifest_path": _serialize_graph_value(value.manifest_path),
                "log_path": _serialize_graph_value(value.log_path),
                "final_ppt_path": _serialize_graph_value(value.final_ppt_path),
            },
        }
    if isinstance(value, set):
        return {"__type__": "set", "value": [_serialize_graph_value(item) for item in sorted(value)]}
    if isinstance(value, list):
        return [_serialize_graph_value(item) for item in value]
    if isinstance(value, dict):
        serialized = {}
        for k, v in value.items():
            key = str(k)
            if key == "api_key":
                serialized[key] = {"__type__": "Secret", "value": ""}
                continue
            if key in {"checkpoint_path", "checkpoint_node", "paper_context", "plan_summary", "render_summary"}:
                continue
            serialized[key] = _serialize_graph_value(v)
        return serialized
    return value


def _deserialize_graph_value(value: Any) -> Any:
    if isinstance(value, list):
        return [_deserialize_graph_value(item) for item in value]
    if isinstance(value, dict):
        value_type = value.get("__type__")
        if value_type == "Path":
            return Path(str(value["value"]))
        if value_type == "Namespace":
            return argparse.Namespace(**{k: _deserialize_graph_value(v) for k, v in value["value"].items()})
        if value_type == "SimpleNamespace":
            return SimpleNamespace(**{k: _deserialize_graph_value(v) for k, v in value["value"].items()})
        if value_type == "Secret":
            return ""
        if value_type == "PaperDoc":
            payload = value["value"]
            return PaperDoc(path=_deserialize_graph_value(payload["path"]), text=str(payload.get("text", "")))
        if value_type == "ImageAsset":
            payload = value["value"]
            return ImageAsset(
                path=_deserialize_graph_value(payload["path"]),
                tokens=list(payload["tokens"]),
                caption=str(payload["caption"]),
                ocr_text=str(payload["ocr_text"]),
                figure_type=str(payload["figure_type"]),
                source_paper=str(payload["source_paper"]),
                source_section=str(payload["source_section"]),
                figure_id=str(payload["figure_id"]),
                keywords=list(payload["keywords"]),
                embedding=list(payload["embedding"]),
                source_kind=str(payload["source_kind"]),
                quality_score=float(payload["quality_score"]),
                metadata_confidence=float(payload.get("metadata_confidence", 0.0)),
                page_num=int(payload.get("page_num", 0) or 0),
                extraction_method=str(payload.get("extraction_method", "")),
                local_alignment_score=float(payload.get("local_alignment_score", 0.0)),
                duplicate_group_id=str(payload.get("duplicate_group_id", "")),
                debug_info=_deserialize_graph_value(payload.get("debug_info", {})) if isinstance(payload.get("debug_info", {}), (dict, list)) else {},
            )
        if value_type == "RunContext":
            payload = value["value"]
            return RunContext(
                artifact_root=_deserialize_graph_value(payload["artifact_root"]),
                run_id=str(payload["run_id"]),
                run_dir=_deserialize_graph_value(payload["run_dir"]),
                ppt_dir=_deserialize_graph_value(payload["ppt_dir"]),
                eval_dir=_deserialize_graph_value(payload["eval_dir"]),
                plan_dir=_deserialize_graph_value(payload["plan_dir"]),
                log_dir=_deserialize_graph_value(payload["log_dir"]),
                image_dir=_deserialize_graph_value(payload["image_dir"]),
                web_image_dir=_deserialize_graph_value(payload["web_image_dir"]),
                canvas_image_dir=_deserialize_graph_value(payload["canvas_image_dir"]),
                generated_image_dir=_deserialize_graph_value(payload["generated_image_dir"]),
                image_eval_dir=_deserialize_graph_value(payload["image_eval_dir"]),
                image_cache_dir=_deserialize_graph_value(payload["image_cache_dir"]),
                local_index_path=_deserialize_graph_value(payload["local_index_path"]),
                manifest_path=_deserialize_graph_value(payload["manifest_path"]),
                log_path=_deserialize_graph_value(payload["log_path"]),
                final_ppt_path=_deserialize_graph_value(payload["final_ppt_path"]),
            )
        if value_type == "set":
            return set(_deserialize_graph_value(item) for item in value["value"])
        return {k: _deserialize_graph_value(v) for k, v in value.items()}
    return value


def save_graph_checkpoint(state: PptGraphState, *, node_name: str, next_node: str) -> str:
    run_context = state.get("run_context")
    if run_context is None:
        return ""
    args = state.get("args")
    if args is not None and str(getattr(args, "checkpoint_mode", "artifact") or "artifact").lower() == "off":
        return ""
    checkpoint_dir = _checkpoint_dir(run_context)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    attempt = int(state.get("attempt", 0))
    checkpoint_path = checkpoint_dir / f"attempt{attempt:02d}_{node_name}.json"
    payload = {
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "node": node_name,
        "next_node": next_node,
        "state": _serialize_graph_value(state),
    }
    checkpoint_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (checkpoint_dir / "latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(checkpoint_path)


def load_latest_graph_checkpoint(artifact_root: Path, run_id: str) -> dict[str, Any]:
    safe_run_id = validate_run_id_value(run_id)
    runs_root = (Path(artifact_root) / "runs").resolve()
    latest_path = (runs_root / safe_run_id / "checkpoints" / "latest.json").resolve()
    try:
        latest_path.relative_to(runs_root)
    except ValueError:
        raise ValueError(f"Checkpoint path must stay under artifacts/runs: {latest_path}")
    if not latest_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: {latest_path}")
    payload = json.loads(latest_path.read_text(encoding="utf-8"))
    return {
        "path": str(latest_path),
        "node": str(payload.get("node", "")).strip(),
        "next_node": str(payload.get("next_node", "")).strip(),
        "state": _rehydrate_checkpoint_state(_deserialize_graph_value(payload.get("state", {}))),
    }


def _checkpointed_state(state: PptGraphState, updates: dict[str, Any], *, node_name: str, next_node: str) -> PptGraphState:
    next_state = {**state, **updates}
    checkpoint_path = save_graph_checkpoint(next_state, node_name=node_name, next_node=next_node)
    if checkpoint_path:
        next_state["checkpoint_path"] = checkpoint_path
        next_state["checkpoint_node"] = node_name
    return next_state


def _rehydrate_checkpoint_state(state: PptGraphState) -> PptGraphState:
    rehydrated = dict(state)
    papers = list(rehydrated.get("papers", []) or [])
    if papers:
        refreshed_papers = []
        for paper in papers:
            if isinstance(paper, PaperDoc) and not str(paper.text or "").strip():
                if Path(paper.path).exists():
                    refreshed_papers.append(PaperDoc(path=paper.path, text=read_paper(paper.path)))
                else:
                    refreshed_papers.append(paper)
            else:
                refreshed_papers.append(paper)
        rehydrated["papers"] = refreshed_papers
        if not str(rehydrated.get("paper_context", "") or "").strip() and all(str(paper.text or "").strip() for paper in refreshed_papers):
            rehydrated["paper_context"] = compact_text_for_llm(
                "\n\n".join(f"[{paper.path.name}]\n{paper.text[:4500]}" for paper in refreshed_papers),
                LLM_IMAGE_PAPER_CONTEXT_BUDGET,
            )
    return rehydrated


def _finish_run(state: PptGraphState, *, status: str, passed: bool, final_score: int, early_stop_reason: str = "", review_skipped: bool = False) -> None:
    manifest = state["manifest"]
    manifest["finished_at"] = datetime.now().isoformat(timespec="seconds")
    manifest["status"] = status
    manifest["result"] = {
        "passed": passed,
        "final_score": final_score,
        "attempt_count": int(state["attempt"]),
        "early_stop_reason": early_stop_reason,
        **({"review_skipped": True} if review_skipped else {}),
    }
    write_run_manifest(state["run_context"], manifest)
    append_run_log(state["run_context"], f"run_finished status={status} attempt={state['attempt']}")


def validate_inputs_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    total_slides, max_attempts, llm_max_retries, llm_timeout_sec, divider_gap = validate_runtime_args(args)
    args.total_slides = total_slides
    args.artifact_root = str(validate_artifact_root_path(getattr(args, "artifact_root", "") or ""))
    raw_papers = list(getattr(args, "papers", []) or [])
    if not raw_papers and not str(getattr(args, "resume_run_id", "") or "").strip():
        raise ValueError("--paper/--papers is required unless --resume-run-id is used.")
    paper_paths = [Path(p).resolve() for p in raw_papers]
    for paper_path in paper_paths:
        if not paper_path.exists():
            raise FileNotFoundError(f"Paper not found: {paper_path}")
    images_dir = None
    if str(args.images_dir or "").strip():
        images_dir = Path(args.images_dir).resolve()
        if not images_dir.exists():
            raise FileNotFoundError(f"Image directory not found: {images_dir}")
    return {
        **state,
        "args": args,
        "total_slides": total_slides,
        "max_attempts": max_attempts,
        "llm_max_retries": llm_max_retries,
        "llm_timeout_sec": llm_timeout_sec,
        "divider_reuse_quality_gap_threshold": divider_gap,
        "paper_paths": paper_paths,
        "images_dir": images_dir,
        "feedback": "",
        "score_stagnant_rounds": 0,
        "best_score_seen": -1,
        "prev_issue_set": set(),
        "last_eval": _init_last_eval(),
        "attempt": 0,
        "stop": False,
        "stop_reason": "",
    }


def resolve_model_auth_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    provider = choose_provider(args.provider)
    if provider == "kimi" and not str(args.model or "").strip():
        args.model = "kimi-k2.5"
        print("[MODEL] Prefer Kimi test model by default: kimi-k2.5")
    provider_base_urls = {
        "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "deepseek": "https://api.deepseek.com",
        "kimi": "https://api.moonshot.cn/v1",
    }
    args.base_url = str(args.base_url or provider_base_urls[provider]).strip()
    api_key = get_api_key(args.api_key, provider)
    available_models = fetch_available_models(api_key, args.base_url)
    args.model = choose_model(provider, args.model, available_models=available_models if available_models else None)
    args.model = ensure_model_access(provider, args.model, api_key, args.base_url, available_models=available_models)
    kimi_thinking_enabled = choose_kimi_thinking_mode(provider, args.model, args.kimi_thinking)
    return {
        **state,
        "provider": provider,
        "api_key": api_key,
        "kimi_thinking_enabled": kimi_thinking_enabled,
    }


def initialize_run_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    provider = state["provider"]
    run_context = prepare_run_context(args, provider, args.model)
    args.image_cache_dir = run_context.image_cache_dir
    print(f"[MODEL] Use provider={provider}, model={args.model}, base_url={args.base_url}")
    print(f"[RUN] artifact_root={run_context.artifact_root}, run_id={run_context.run_id}")
    append_run_log(run_context, f"run_started provider={provider} model={args.model} base_url={args.base_url}")
    if provider == "kimi" and args.model == "kimi-k2.5":
        print(f"[MODEL] kimi-k2.5 thinking enabled: {state['kimi_thinking_enabled']}")

    final_output = run_context.final_ppt_path
    output_name = Path(args.output).name if str(args.output).lower().endswith(".pptx") else f"{Path(args.output).name}.pptx"
    manifest = {
        "run_id": run_context.run_id,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "finished_at": "",
        "status": "running",
        "inputs": {
            "title": args.title,
            "papers": [str(p) for p in state["paper_paths"]],
            "images_dir": str(state["images_dir"]) if state["images_dir"] is not None else "",
            "reference_ppts": [],
            "output_name": output_name,
        },
        "runtime": {
            "provider": provider,
            "model": args.model,
            "base_url": args.base_url,
            "language": args.language,
            "total_slides": int(args.total_slides),
            "max_regen": state["max_attempts"],
            "llm_max_retries": state["llm_max_retries"],
            "llm_timeout_sec": state["llm_timeout_sec"],
            "image_max_regen": int(args.image_max_regen),
            "divider_reuse_quality_gap_threshold": state["divider_reuse_quality_gap_threshold"],
            "allow_web_images": bool(args.allow_web_images),
            "web_image_max": int(args.web_image_max),
            "skip_review": bool(args.skip_review),
            "artifact_root": str(run_context.artifact_root),
            "orchestrator": "langgraph",
        },
        "artifacts": {
            "manifest": manifest_relpath(run_context, run_context.manifest_path),
            "run_log": manifest_relpath(run_context, run_context.log_path),
            "final_ppt": manifest_relpath(run_context, final_output),
            "attempt_ppts": [],
            "eval_jsons": [],
            "plan_jsons": [],
            "checkpoint_dir": manifest_relpath(run_context, _checkpoint_dir(run_context)),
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
    return _checkpointed_state(state, {
        "run_context": run_context,
        "manifest": manifest,
        "final_output": final_output,
    }, node_name="initialize_run", next_node="load_papers")


def load_papers_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    paper_paths = state["paper_paths"]
    papers = [PaperDoc(path=p, text=read_paper(p)) for p in paper_paths]
    paper_context = compact_text_for_llm(
        "\n\n".join(f"[{paper.path.name}]\n{paper.text[:4500]}" for paper in papers),
        LLM_IMAGE_PAPER_CONTEXT_BUDGET,
    )
    reference_ppts = discover_reference_ppts(list(getattr(args, "reference_ppts", []) or []), paper_paths)
    return _checkpointed_state(
        state,
        {
            "papers": papers,
            "paper_context": paper_context,
            "reference_ppts": reference_ppts,
        },
        node_name="load_papers",
        next_node="collect_base_images",
    )


def collect_base_images_node(state: PptGraphState) -> PptGraphState:
    run_context = state["run_context"]
    reference_ppts = state.get("reference_ppts", [])
    if reference_ppts:
        print(f"[PPT-IMAGE] Reference PPTs explicitly provided for extraction: {[str(p) for p in reference_ppts]}")
        append_run_log(run_context, f"reference_ppts_detected count={len(reference_ppts)}")
    images, image_source_label = collect_candidate_images(
        images_dir=state["images_dir"],
        paper_paths=state["paper_paths"],
        reference_ppts=reference_ppts,
        extracted_dir=run_context.image_dir / "ppt_extracted",
        papers=state["papers"],
    )
    images, dropped_unaligned_local = filter_images_for_current_papers(images, state["papers"])
    if dropped_unaligned_local > 0:
        print(
            f"[IMAGE-FILTER] Dropped {dropped_unaligned_local} local library images not aligned with the current paper "
            "because PDF-extracted paper images are available."
        )
        append_run_log(run_context, f"image_filter_dropped_unaligned_local count={dropped_unaligned_local}")
    if not images:
        print("[PPT-IMAGE] No local/reference PPT images found. Runtime will rely on web-image fallback or auto-drawn figures where needed.")
    next_node = "collect_web_images" if state["args"].allow_web_images else "finalize_image_pool"
    return _checkpointed_state(
        state,
        {
            "images": images,
            "image_source_label": image_source_label,
        },
        node_name="collect_base_images",
        next_node=next_node,
    )


def web_or_finalize_images_route(state: PptGraphState) -> str:
    return "collect_web_images" if state["args"].allow_web_images else "finalize_image_pool"


def collect_web_images_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    run_context = state["run_context"]
    web_queries = derive_web_image_queries(args.title, state["papers"], max_queries=12)
    print(f"[WEB-IMAGE] Query list from paper content: {web_queries}")
    append_run_log(run_context, f"web_image_query_started queries={web_queries}")
    images = list(state["images"])
    web_assets = fetch_web_images_prefer_bing(web_queries, run_context.web_image_dir, max_images=max(0, int(args.web_image_max)))
    if web_assets:
        bing_count = sum(1 for asset in web_assets if "\\bing\\" in str(asset.path).lower() or "/bing/" in str(asset.path).lower())
        wiki_count = len(web_assets) - bing_count
        print(f"[WEB-IMAGE] Downloaded {len(web_assets)} supplemental images to: {run_context.web_image_dir} (bing={bing_count}, wikimedia={wiki_count})")
        append_run_log(run_context, f"web_images_downloaded count={len(web_assets)} bing={bing_count} wikimedia={wiki_count}")
        images.extend(web_assets)
    else:
        print("[WEB-IMAGE] No supplemental web images downloaded.")
        append_run_log(run_context, "web_images_downloaded count=0")
    return _checkpointed_state(
        state,
        {
            "images": images,
            "web_queries": web_queries,
        },
        node_name="collect_web_images",
        next_node="finalize_image_pool",
    )


def finalize_image_pool_node(state: PptGraphState) -> PptGraphState:
    run_context = state["run_context"]
    reference_ppts = state.get("reference_ppts", [])
    state["manifest"]["inputs"]["reference_ppts"] = [str(p) for p in reference_ppts]
    write_local_image_index(run_context, state.get("image_source_label", "local"), state["images"])
    write_run_manifest(run_context, state["manifest"])
    append_run_log(run_context, f"local_images_indexed count={len(state['images'])} local_index={state['manifest']['artifacts']['local_index']}")
    return _checkpointed_state(state, {}, node_name="finalize_image_pool", next_node="begin_attempt")


def begin_attempt_node(state: PptGraphState) -> PptGraphState:
    attempt = int(state["attempt"]) + 1
    append_run_log(state["run_context"], f"attempt_started attempt={attempt}/{state['max_attempts']}")
    return _checkpointed_state(state, {
        "attempt": attempt,
        "raw_plan": {},
        "plan": {},
        "attempt_output": Path(),
        "plan_summary": "",
        "render_summary": "",
        "plan_review": {},
        "render_review": {},
        "hard_rule_review": {},
        "review_error": "",
        "current_issue_set": set(),
        "early_stop_reason": "",
        "completion_status": "",
    }, node_name="begin_attempt", next_node="build_plan")


def build_plan_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    raw_plan = build_plan_with_llm(
        title=args.title,
        papers=state["papers"],
        images=state["images"],
        api_key=state["api_key"],
        base_url=args.base_url,
        model=args.model,
        language=args.language,
        total_slides=args.total_slides,
        llm_max_retries=state["llm_max_retries"],
        llm_timeout_sec=state["llm_timeout_sec"],
        improvement_feedback=state["feedback"],
        thinking_enabled=state["kimi_thinking_enabled"],
    )
    raw_plan_path = state["run_context"].plan_dir / f"raw_plan_attempt{state['attempt']}.json"
    raw_plan_path.write_text(json.dumps(raw_plan, ensure_ascii=False, indent=2), encoding="utf-8")
    state["manifest"]["artifacts"]["plan_jsons"].append(manifest_relpath(state["run_context"], raw_plan_path))
    return _checkpointed_state(state, {"raw_plan": raw_plan}, node_name="build_plan", next_node="normalize_repair")


def normalize_repair_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    plan = ppt_repair.normalize_plan(
        raw=state["raw_plan"],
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
        if 1 <= slide_idx <= len(slides):
            high_risk_targets.append({"slide_ref": slide_ref, "reasons": item.get("reasons", []), "slide": slides[slide_idx - 1]})
    if high_risk_targets:
        targeted_repairs = build_targeted_slide_repairs_with_llm(
            plan=plan,
            papers=state["papers"],
            images=state["images"],
            target_slides=high_risk_targets,
            api_key=state["api_key"],
            base_url=args.base_url,
            model=args.model,
            language=args.language,
            llm_max_retries=state["llm_max_retries"],
            llm_timeout_sec=state["llm_timeout_sec"],
            improvement_feedback=state["feedback"],
            thinking_enabled=state["kimi_thinking_enabled"],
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
    return _checkpointed_state(state, {"plan": plan}, node_name="normalize_repair", next_node="assign_images")


def assign_images_node(state: PptGraphState) -> PptGraphState:
    args = state["args"]
    assign_images(
        plan=state["plan"],
        images=state["images"],
        run_context=state["run_context"],
        api_key=state["api_key"],
        base_url=args.base_url,
        model=args.model,
        language=args.language,
        paper_context=state["paper_context"],
        image_max_regen=int(args.image_max_regen),
        divider_reuse_quality_gap_threshold=state["divider_reuse_quality_gap_threshold"],
        thinking_enabled=state["kimi_thinking_enabled"],
    )
    normalized_plan_path = state["run_context"].plan_dir / f"normalized_plan_attempt{state['attempt']}.json"
    normalized_plan_path.write_text(json.dumps(state["plan"], ensure_ascii=False, indent=2), encoding="utf-8")
    state["manifest"]["artifacts"]["plan_jsons"].append(manifest_relpath(state["run_context"], normalized_plan_path))
    return _checkpointed_state(state, {}, node_name="assign_images", next_node="render_attempt")


def render_attempt_node(state: PptGraphState) -> PptGraphState:
    attempt_output = state["run_context"].ppt_dir / f"{Path(state['args'].output).stem}.attempt{state['attempt']}.pptx"
    render_ppt(state["args"], state["plan"], attempt_output)
    state["manifest"]["artifacts"]["attempt_ppts"].append(manifest_relpath(state["run_context"], attempt_output))
    append_run_log(state["run_context"], f"attempt_rendered attempt={state['attempt']} ppt={manifest_relpath(state['run_context'], attempt_output)}")
    next_node = "skip_review_finalize" if state["args"].skip_review else "plan_review"
    return _checkpointed_state(state, {"attempt_output": attempt_output}, node_name="render_attempt", next_node=next_node)


def skip_or_plan_review_route(state: PptGraphState) -> str:
    if state["args"].skip_review:
        return "skip_review_finalize"
    return "plan_review"


def skip_review_finalize_node(state: PptGraphState) -> PptGraphState:
    eval_path = state["run_context"].eval_dir / f"eval_attempt{state['attempt']}.json"
    eval_payload = {
        "attempt": state["attempt"],
        "max_attempts": state["max_attempts"],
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
        "repair_report": state["plan"].get("repair_report", {}),
        "feedback_used_for_this_attempt": state["feedback"],
        "ppt_file": str(state["attempt_output"]),
        "run_id": state["run_context"].run_id,
    }
    eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    state["manifest"]["artifacts"]["eval_jsons"].append(manifest_relpath(state["run_context"], eval_path))
    shutil.copyfile(state["attempt_output"], state["final_output"])
    _finish_run(state, status="completed_skip_review", passed=False, final_score=0, review_skipped=True)
    print("[EVAL] skipped by --skip-review")
    print(f"[FINAL] Use file: {state['final_output']}")
    return _checkpointed_state(state, {"stop": True, "stop_reason": "skip_review"}, node_name="skip_review_finalize", next_node="END")


def plan_review_node(state: PptGraphState) -> PptGraphState:
    try:
        summary = ppt_review.summarize_plan_for_eval(
            plan=state["plan"],
            estimate_layout_risk_func=estimate_layout_risk,
            parse_bool_flag_func=parse_bool_flag,
        )
        payload = ppt_review.evaluate_plan_review(
            api_key=state["api_key"],
            base_url=state["args"].base_url,
            model=state["args"].model,
            summary_text=summary,
            attempt=state["attempt"],
            max_attempts=state["max_attempts"],
            language=state["args"].language,
            llm_max_retries=state["llm_max_retries"],
            llm_timeout_sec=state["llm_timeout_sec"],
            thinking_enabled=state["kimi_thinking_enabled"],
            llm_summary_budget=LLM_SUMMARY_TEXT_BUDGET,
            target_language_name_func=target_language_name,
            compact_text_for_llm_func=compact_text_for_llm,
            call_llm_json_func=call_llm_json,
        )
        return _checkpointed_state(
            state,
            {"plan_summary": summary, "plan_review": payload, "review_error": ""},
            node_name="plan_review",
            next_node="render_review",
        )
    except Exception as exc:
        return _checkpointed_state(
            state,
            {"review_error": str(exc).strip() or repr(exc)},
            node_name="plan_review",
            next_node="review_failed_finalize",
        )


def render_review_node(state: PptGraphState) -> PptGraphState:
    try:
        summary = ppt_review.summarize_rendered_ppt_for_review(state["attempt_output"])
        payload = ppt_review.evaluate_render_review(
            api_key=state["api_key"],
            base_url=state["args"].base_url,
            model=state["args"].model,
            render_summary_text=summary,
            attempt=state["attempt"],
            max_attempts=state["max_attempts"],
            language=state["args"].language,
            llm_max_retries=state["llm_max_retries"],
            llm_timeout_sec=state["llm_timeout_sec"],
            thinking_enabled=state["kimi_thinking_enabled"],
            llm_summary_budget=LLM_SUMMARY_TEXT_BUDGET,
            target_language_name_func=target_language_name,
            compact_text_for_llm_func=compact_text_for_llm,
            call_llm_json_func=call_llm_json,
        )
        return _checkpointed_state(
            state,
            {"render_summary": summary, "render_review": payload, "review_error": ""},
            node_name="render_review",
            next_node="hard_rule_review",
        )
    except Exception as exc:
        return _checkpointed_state(
            state,
            {"review_error": str(exc).strip() or repr(exc)},
            node_name="render_review",
            next_node="review_failed_finalize",
        )


def hard_rule_review_node(state: PptGraphState) -> PptGraphState:
    try:
        payload = ppt_review.evaluate_hard_rule_review(
            ppt_path=state["attempt_output"],
            plan=state["plan"],
            language=state["args"].language,
        )
        return _checkpointed_state(
            state,
            {"hard_rule_review": payload, "review_error": ""},
            node_name="hard_rule_review",
            next_node="aggregate_reviews",
        )
    except Exception as exc:
        return _checkpointed_state(
            state,
            {"review_error": str(exc).strip() or repr(exc)},
            node_name="hard_rule_review",
            next_node="review_failed_finalize",
        )


def review_failed_finalize_node(state: PptGraphState) -> PptGraphState:
    review_error = state["review_error"]
    eval_path = state["run_context"].eval_dir / f"eval_attempt{state['attempt']}.json"
    eval_payload = {
        "attempt": state["attempt"],
        "max_attempts": state["max_attempts"],
        "passed": False,
        "score": 0,
        "summary": f"Review stage failed: {review_error}",
        "issues": [f"review_stage_error: {review_error}"],
        "suggestions": [
            "Retry the run or re-run with --skip-review for smoke validation.",
            "Inspect provider/model availability and upstream timeout stability for review calls.",
        ],
        "plan_review": state["plan_review"],
        "render_review": state["render_review"],
        "hard_rule_review": state["hard_rule_review"],
        "plan_review_summary_input": state["plan_summary"],
        "render_review_summary_input": state["render_summary"],
        "repair_report": state["plan"].get("repair_report", {}),
        "early_stop_reason": "review_failed",
        "review_error": review_error,
        "feedback_used_for_this_attempt": state["feedback"],
        "ppt_file": str(state["attempt_output"]),
        "run_id": state["run_context"].run_id,
    }
    eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    state["manifest"]["artifacts"]["eval_jsons"].append(manifest_relpath(state["run_context"], eval_path))
    shutil.copyfile(state["attempt_output"], state["final_output"])
    _finish_run(state, status="review_failed", passed=False, final_score=0, early_stop_reason="review_failed")
    print(f"[EVAL] review stage failed: {review_error}")
    print(f"[FINAL] Use file: {state['final_output']}")
    print("[FINAL] Early stop reason: review_failed")
    return _checkpointed_state(state, {"stop": True, "stop_reason": "review_failed"}, node_name="review_failed_finalize", next_node="END")


def aggregate_reviews_node(state: PptGraphState) -> PptGraphState:
    merged_issues = [f"[plan-review] {x}" for x in state["plan_review"].get("issues", [])] + [
        f"[render-review] {x}" for x in state["render_review"].get("issues", [])
    ] + [f"[hard-rule] {x}" for x in state["hard_rule_review"].get("issues", [])]
    merged_suggestions = [f"[plan-review] {x}" for x in state["plan_review"].get("suggestions", [])] + [
        f"[render-review] {x}" for x in state["render_review"].get("suggestions", [])
    ] + [f"[hard-rule] {x}" for x in state["hard_rule_review"].get("suggestions", [])]
    last_eval = {
        "passed": bool(state["plan_review"].get("passed", False)) and bool(state["render_review"].get("passed", False)) and bool(state["hard_rule_review"].get("passed", False)),
        "score": min(int(state["plan_review"].get("score", 0)), int(state["render_review"].get("score", 0)), int(state["hard_rule_review"].get("score", 0))),
        "issues": merged_issues,
        "suggestions": merged_suggestions,
        "summary": (
            f"plan-review: {state['plan_review'].get('summary','')}; "
            f"render-review: {state['render_review'].get('summary','')}; "
            f"hard-rule: {state['hard_rule_review'].get('summary','')}"
        ).strip(),
        "plan_review": state["plan_review"],
        "render_review": state["render_review"],
        "hard_rule_review": state["hard_rule_review"],
    }
    current_score = int(last_eval["score"])
    best_score_seen = int(state["best_score_seen"])
    score_stagnant_rounds = int(state["score_stagnant_rounds"])
    if current_score > best_score_seen:
        best_score_seen = current_score
        score_stagnant_rounds = 0
    else:
        score_stagnant_rounds += 1
    current_issue_set = set(str(x).strip() for x in last_eval["issues"] if str(x).strip())
    prev_issue_set = state["prev_issue_set"]
    early_stop_reason = ""
    if score_stagnant_rounds >= 3:
        early_stop_reason = "score_not_improved_for_3_rounds"
    elif prev_issue_set and prev_issue_set.issubset(current_issue_set) and len(current_issue_set) > len(prev_issue_set):
        early_stop_reason = "issues_not_resolved_and_increased"
    return _checkpointed_state(state, {
        "last_eval": last_eval,
        "best_score_seen": best_score_seen,
        "score_stagnant_rounds": score_stagnant_rounds,
        "current_issue_set": current_issue_set,
        "early_stop_reason": early_stop_reason,
    }, node_name="aggregate_reviews", next_node="persist_eval")


def persist_eval_node(state: PptGraphState) -> PptGraphState:
    eval_path = state["run_context"].eval_dir / f"eval_attempt{state['attempt']}.json"
    eval_payload = {
        "attempt": state["attempt"],
        "max_attempts": state["max_attempts"],
        "passed": state["last_eval"]["passed"],
        "score": state["last_eval"]["score"],
        "summary": state["last_eval"]["summary"],
        "issues": state["last_eval"]["issues"],
        "suggestions": state["last_eval"]["suggestions"],
        "plan_review": state["plan_review"],
        "render_review": state["render_review"],
        "hard_rule_review": state["hard_rule_review"],
        "plan_review_summary_input": state["plan_summary"],
        "render_review_summary_input": state["render_summary"],
        "repair_report": state["plan"].get("repair_report", {}),
        "early_stop_reason": state["early_stop_reason"],
        "feedback_used_for_this_attempt": state["feedback"],
        "ppt_file": str(state["attempt_output"]),
        "run_id": state["run_context"].run_id,
    }
    eval_path.write_text(json.dumps(eval_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    state["manifest"]["artifacts"]["eval_jsons"].append(manifest_relpath(state["run_context"], eval_path))
    state["manifest"]["result"] = {
        "passed": bool(state["last_eval"]["passed"]),
        "final_score": int(state["last_eval"]["score"]),
        "attempt_count": state["attempt"],
        "early_stop_reason": state["early_stop_reason"],
    }
    state["manifest"]["status"] = "passed" if state["last_eval"]["passed"] else "running"
    write_run_manifest(state["run_context"], state["manifest"])
    append_run_log(
        state["run_context"],
        f"attempt_evaluated attempt={state['attempt']} passed={state['last_eval']['passed']} score={state['last_eval']['score']} early_stop={state['early_stop_reason'] or 'none'}",
    )
    print(
        f"[EVAL] attempt={state['attempt']}/{state['max_attempts']}, passed={state['last_eval']['passed']}, score={state['last_eval']['score']}, "
        f"plan_passed={state['plan_review'].get('passed', False)}, render_passed={state['render_review'].get('passed', False)}, "
        f"hard_rule_passed={state['hard_rule_review'].get('passed', False)}"
    )
    if state["last_eval"]["summary"]:
        print(f"[EVAL] summary: {state['last_eval']['summary']}")
    if state["early_stop_reason"]:
        print(f"[EVAL] early stop triggered: {state['early_stop_reason']}")
    next_feedback = "\n".join([f"Issue: {x}" for x in state["last_eval"]["issues"]] + [f"Suggestion: {x}" for x in state["last_eval"]["suggestions"]]).strip()
    next_state = {**state, "feedback": next_feedback, "prev_issue_set": state["current_issue_set"]}
    next_node = decide_next_step_route(next_state)
    return _checkpointed_state(
        state,
        {"feedback": next_feedback, "prev_issue_set": state["current_issue_set"]},
        node_name="persist_eval",
        next_node=next_node,
    )


def decide_next_step_route(state: PptGraphState) -> str:
    if bool(state["last_eval"]["passed"]) or state["attempt"] == state["max_attempts"] or bool(state["early_stop_reason"]):
        return "complete_run"
    return "begin_attempt"


def complete_run_node(state: PptGraphState) -> PptGraphState:
    shutil.copyfile(state["attempt_output"], state["final_output"])
    status = "passed" if state["last_eval"]["passed"] else ("stopped_early" if state["early_stop_reason"] else "max_attempts_reached")
    _finish_run(
        state,
        status=status,
        passed=bool(state["last_eval"]["passed"]),
        final_score=int(state["last_eval"]["score"]),
        early_stop_reason=state["early_stop_reason"],
    )
    print(f"[FINAL] Use file: {state['final_output']}")
    if state["early_stop_reason"]:
        print(f"[FINAL] Early stop reason: {state['early_stop_reason']}")
    if not state["last_eval"]["passed"]:
        print("[FINAL] Reached max attempts; latest suggestions:")
        for suggestion in state["last_eval"]["suggestions"]:
            print(f"- {suggestion}")
    return _checkpointed_state(state, {
        "stop": True,
        "stop_reason": state["early_stop_reason"] or status,
        "completion_status": status,
    }, node_name="complete_run", next_node="END")


def after_review_node_route(state: PptGraphState) -> str:
    return "review_failed_finalize" if state.get("review_error", "") else "ok"


def build_graph(entry_point: str = "validate_inputs"):
    graph = StateGraph(PptGraphState)
    graph.add_node("validate_inputs", validate_inputs_node)
    graph.add_node("resolve_model_auth", resolve_model_auth_node)
    graph.add_node("initialize_run", initialize_run_node)
    graph.add_node("load_papers", load_papers_node)
    graph.add_node("collect_base_images", collect_base_images_node)
    graph.add_node("collect_web_images", collect_web_images_node)
    graph.add_node("finalize_image_pool", finalize_image_pool_node)
    graph.add_node("begin_attempt", begin_attempt_node)
    graph.add_node("build_plan", build_plan_node)
    graph.add_node("normalize_repair", normalize_repair_node)
    graph.add_node("assign_images", assign_images_node)
    graph.add_node("render_attempt", render_attempt_node)
    graph.add_node("skip_review_finalize", skip_review_finalize_node)
    graph.add_node("plan_review", plan_review_node)
    graph.add_node("render_review", render_review_node)
    graph.add_node("hard_rule_review", hard_rule_review_node)
    graph.add_node("review_failed_finalize", review_failed_finalize_node)
    graph.add_node("aggregate_reviews", aggregate_reviews_node)
    graph.add_node("persist_eval", persist_eval_node)
    graph.add_node("complete_run", complete_run_node)
    graph.set_entry_point(entry_point)
    graph.add_edge("validate_inputs", "resolve_model_auth")
    graph.add_edge("resolve_model_auth", "initialize_run")
    graph.add_edge("initialize_run", "load_papers")
    graph.add_edge("load_papers", "collect_base_images")
    graph.add_conditional_edges(
        "collect_base_images",
        web_or_finalize_images_route,
        {"collect_web_images": "collect_web_images", "finalize_image_pool": "finalize_image_pool"},
    )
    graph.add_edge("collect_web_images", "finalize_image_pool")
    graph.add_edge("finalize_image_pool", "begin_attempt")
    graph.add_edge("begin_attempt", "build_plan")
    graph.add_edge("build_plan", "normalize_repair")
    graph.add_edge("normalize_repair", "assign_images")
    graph.add_edge("assign_images", "render_attempt")
    graph.add_conditional_edges(
        "render_attempt",
        skip_or_plan_review_route,
        {"skip_review_finalize": "skip_review_finalize", "plan_review": "plan_review"},
    )
    graph.add_conditional_edges("plan_review", after_review_node_route, {"review_failed_finalize": "review_failed_finalize", "ok": "render_review"})
    graph.add_conditional_edges("render_review", after_review_node_route, {"review_failed_finalize": "review_failed_finalize", "ok": "hard_rule_review"})
    graph.add_conditional_edges("hard_rule_review", after_review_node_route, {"review_failed_finalize": "review_failed_finalize", "ok": "aggregate_reviews"})
    graph.add_edge("aggregate_reviews", "persist_eval")
    graph.add_conditional_edges("persist_eval", decide_next_step_route, {"begin_attempt": "begin_attempt", "complete_run": "complete_run"})
    graph.add_edge("skip_review_finalize", END)
    graph.add_edge("review_failed_finalize", END)
    graph.add_edge("complete_run", END)
    return graph.compile()


def run_langgraph(args: argparse.Namespace) -> PptGraphState:
    resume_run_id = validate_run_id_value(str(getattr(args, "resume_run_id", "") or ""), allow_empty=True)
    if resume_run_id:
        artifact_root = validate_artifact_root_path(getattr(args, "artifact_root", "") or "")
        checkpoint = load_latest_graph_checkpoint(Path(artifact_root), resume_run_id)
        checkpoint_state = checkpoint["state"]
        checkpoint_args = checkpoint_state.get("args")
        if checkpoint_args is not None:
            checkpoint_args.resume_run_id = resume_run_id
            checkpoint_args.artifact_root = str(artifact_root)
            checkpoint_args.checkpoint_mode = str(getattr(args, "checkpoint_mode", getattr(checkpoint_args, "checkpoint_mode", "artifact")) or "artifact")
        provider = str(checkpoint_state.get("provider", "") or "").strip()
        if provider and not str(checkpoint_state.get("api_key", "") or "").strip():
            resume_api_key = str(getattr(args, "api_key", "") or "")
            checkpoint_state["api_key"] = get_api_key(resume_api_key, provider)
        if checkpoint["next_node"] == "END":
            return checkpoint_state
        if "run_context" in checkpoint_state:
            append_run_log(checkpoint_state["run_context"], f"graph_resumed from={checkpoint['path']} next_node={checkpoint['next_node']}")
        print(f"[CHECKPOINT] Resume run_id={resume_run_id} from {checkpoint['next_node']}")
        graph = build_graph(entry_point=checkpoint["next_node"])
        return graph.invoke(checkpoint_state)
    graph = build_graph()
    return graph.invoke({"args": args})


def main() -> None:
    args = parse_args()
    run_langgraph(args)


if __name__ == "__main__":
    main()
