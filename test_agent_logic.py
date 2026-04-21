import argparse
import json
import os
import shutil
from contextlib import ExitStack
from dataclasses import dataclass
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image as PILImage
from PIL import ImageDraw
from pptx import Presentation
from pptx.util import Inches, Pt


AGENT1_DIR = Path(__file__).resolve().parent
if str(AGENT1_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT1_DIR))

import ppt_agent  # noqa: E402
import ppt_graph  # noqa: E402
import ppt_pipeline  # noqa: E402
import ppt_repair  # noqa: E402
import ppt_review  # noqa: E402


TEST_TMP_ROOT = AGENT1_DIR / "artifacts" / "test_tmp"
TEST_TMP_ROOT.mkdir(parents=True, exist_ok=True)


def _ui_labels(language: str) -> dict:
    is_zh = language.lower().startswith("zh")
    return {
        "fallback_experiment_conclusion": "实验结论待补充" if is_zh else "Experiment conclusion pending.",
        "fallback_innovation": "创新点待补充" if is_zh else "Innovation detail pending.",
        "fallback_data_structure": "若无新数据结构请明确说明原因" if is_zh else "Use N/A with reason when no new data structure exists.",
        "fallback_figure_caption": "图证据待补充" if is_zh else "Figure evidence pending.",
        "fallback_figure_rationale": "图与结论关系待补充" if is_zh else "Why this figure supports the claim is pending.",
        "fallback_deck_subtitle": "自动生成汇报" if is_zh else "Auto-generated deck",
    }


def _image_asset(path: Path) -> ppt_pipeline.ImageAsset:
    return ppt_pipeline.ImageAsset(
        path=path,
        tokens=["experiment", "result"],
        caption="实验结果图",
        ocr_text="",
        figure_type="plot",
        source_paper="paper.pdf",
        source_section="experiments",
        figure_id="Fig.1",
        keywords=["experiment"],
        embedding=[0.1, 0.2],
        source_kind="canvas",
        quality_score=0.9,
    )


class AgentLogicTests(unittest.TestCase):
    def setUp(self):
        self.out = TEST_TMP_ROOT / self._testMethodName
        self.out.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        for path in sorted(self.out.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()

    def test_normalize_plan_keeps_module_c_autofill_as_image_slide(self):
        raw = {
            "deck_subtitle": "test",
            "modules": [
                {"module_code": "A", "module_title": "A", "divider_message": "A", "slides": [{} for _ in range(4)]},
                {"module_code": "B", "module_title": "B", "divider_message": "B", "slides": [{} for _ in range(7)]},
                {"module_code": "C", "module_title": "C", "divider_message": "C", "slides": []},
                {"module_code": "D", "module_title": "D", "divider_message": "D", "slides": [{} for _ in range(4)]},
            ],
        }
        plan = ppt_repair.normalize_plan(
            raw=raw,
            total_slides=27,
            language="zh-CN",
            modules_spec=ppt_pipeline.MODULES,
            distribute_counts_func=ppt_pipeline.distribute_counts,
            ui_labels_func=_ui_labels,
            is_zh_language_func=ppt_pipeline.is_zh_language,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        module_c = next(mod for mod in plan["modules"] if mod["module_code"] == "C")
        self.assertTrue(module_c["slides"], "module C should be auto-filled when missing")
        self.assertTrue(all(slide["use_image"] for slide in module_c["slides"]))
        self.assertTrue(all(slide["image_caption"] for slide in module_c["slides"]))
        self.assertTrue(all(slide["image_part_mapping"] for slide in module_c["slides"]))

    def test_ppt_pipeline_main_delegates_to_langgraph_runner(self):
        args = SimpleNamespace(example="value")
        with patch("ppt_pipeline.parse_args", return_value=args), \
             patch("ppt_graph.run_langgraph", return_value={"ok": True}) as run_graph:
            ppt_pipeline.main()
        run_graph.assert_called_once_with(args)

    def test_langgraph_skip_route_uses_skip_finalize_when_flag_enabled(self):
        state = {"args": SimpleNamespace(skip_review=True)}
        self.assertEqual(ppt_graph.skip_or_plan_review_route(state), "skip_review_finalize")

    def test_langgraph_image_route_uses_collect_web_images_when_enabled(self):
        state = {"args": SimpleNamespace(allow_web_images=True)}
        self.assertEqual(ppt_graph.web_or_finalize_images_route(state), "collect_web_images")

    def test_langgraph_plan_review_node_captures_review_error(self):
        state = {
            "plan": {"modules": []},
            "api_key": "key",
            "args": SimpleNamespace(base_url="https://example.com", model="m", language="zh-CN"),
            "attempt": 1,
            "max_attempts": 2,
            "llm_max_retries": 1,
            "llm_timeout_sec": 30,
            "kimi_thinking_enabled": False,
        }
        with patch("ppt_review.summarize_plan_for_eval", return_value="summary"), \
             patch("ppt_review.evaluate_plan_review", side_effect=RuntimeError("boom")):
            next_state = ppt_graph.plan_review_node(state)
        self.assertEqual(next_state["review_error"], "boom")

    def test_langgraph_review_failed_finalize_persists_eval_and_final_copy(self):
        eval_dir = self.out / "eval"
        eval_dir.mkdir(parents=True, exist_ok=True)
        logs_dir = self.out / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        attempt_output = self.out / "attempt.pptx"
        attempt_output.write_bytes(b"ppt-bytes")
        final_output = self.out / "final.pptx"
        run_context = SimpleNamespace(
            eval_dir=eval_dir,
            run_id="run-1",
            manifest_path=self.out / "manifest.json",
            log_path=logs_dir / "run.log",
        )
        state = {
            "attempt": 1,
            "max_attempts": 3,
            "review_error": "review boom",
            "plan_review": {},
            "render_review": {},
            "hard_rule_review": {},
            "plan_summary": "",
            "render_summary": "",
            "plan": {"repair_report": {}},
            "feedback": "",
            "attempt_output": attempt_output,
            "final_output": final_output,
            "run_context": run_context,
            "manifest": {"artifacts": {"eval_jsons": []}},
        }
        next_state = ppt_graph.review_failed_finalize_node(state)
        eval_path = eval_dir / "eval_attempt1.json"
        self.assertTrue(eval_path.exists())
        self.assertTrue(final_output.exists())
        self.assertEqual(final_output.read_bytes(), b"ppt-bytes")
        payload = json.loads(eval_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["early_stop_reason"], "review_failed")
        self.assertEqual(next_state["stop_reason"], "review_failed")

    def test_langgraph_aggregate_reviews_sets_early_stop_when_issues_only_increase(self):
        state = {
            "plan_review": {"passed": False, "score": 88, "issues": ["a"], "suggestions": ["fix a"], "summary": "p"},
            "render_review": {"passed": False, "score": 90, "issues": ["b"], "suggestions": ["fix b"], "summary": "r"},
            "hard_rule_review": {"passed": True, "score": 100, "issues": [], "suggestions": [], "summary": "h"},
            "best_score_seen": 95,
            "score_stagnant_rounds": 0,
            "prev_issue_set": {"[plan-review] a"},
        }
        next_state = ppt_graph.aggregate_reviews_node(state)
        self.assertEqual(next_state["early_stop_reason"], "issues_not_resolved_and_increased")
        self.assertIn("[render-review] b", next_state["last_eval"]["issues"])

    def test_langgraph_decide_next_step_route_returns_complete_run_on_pass(self):
        state = {
            "last_eval": {"passed": True},
            "attempt": 1,
            "max_attempts": 3,
            "early_stop_reason": "",
        }
        self.assertEqual(ppt_graph.decide_next_step_route(state), "complete_run")

    def test_langgraph_collect_web_images_appends_assets_and_queries(self):
        web_dir = self.out / "web"
        web_dir.mkdir(parents=True, exist_ok=True)
        base_asset = _image_asset(self.out / "base.png")
        web_asset = _image_asset(web_dir / "bing" / "extra.png")
        state = {
            "args": SimpleNamespace(title="paper title", web_image_max=3, checkpoint_mode="off"),
            "papers": [ppt_pipeline.PaperDoc(path=Path("paper.pdf"), text="paper text")],
            "images": [base_asset],
            "run_context": SimpleNamespace(web_image_dir=web_dir),
        }
        with patch("ppt_graph.append_run_log"), \
             patch("ppt_graph.derive_web_image_queries", return_value=["query a", "query b"]), \
             patch("ppt_graph.fetch_web_images_prefer_bing", return_value=[web_asset]):
            next_state = ppt_graph.collect_web_images_node(state)
        self.assertEqual(next_state["web_queries"], ["query a", "query b"])
        self.assertEqual(len(next_state["images"]), 2)
        self.assertEqual(next_state["images"][1].path, web_asset.path)

    def test_langgraph_checkpoint_roundtrip_restores_args_paths_and_assets(self):
        run_dir = self.out / "runs" / "run-1"
        run_dir.mkdir(parents=True, exist_ok=True)
        run_context = ppt_pipeline.RunContext(
            artifact_root=self.out,
            run_id="run-1",
            run_dir=run_dir,
            ppt_dir=run_dir / "ppt",
            eval_dir=run_dir / "eval",
            plan_dir=run_dir / "plan",
            log_dir=run_dir / "logs",
            image_dir=run_dir / "images",
            web_image_dir=run_dir / "images" / "web",
            canvas_image_dir=run_dir / "images" / "canvas",
            generated_image_dir=run_dir / "images" / "generated",
            image_eval_dir=run_dir / "image_eval",
            image_cache_dir=run_dir / "image_cache",
            local_index_path=run_dir / "local_images.json",
            manifest_path=run_dir / "manifest.json",
            log_path=run_dir / "logs" / "run.log",
            final_ppt_path=run_dir / "ppt" / "final.pptx",
        )
        for path in [
            run_context.ppt_dir,
            run_context.eval_dir,
            run_context.plan_dir,
            run_context.log_dir,
            run_context.image_dir,
            run_context.web_image_dir,
            run_context.canvas_image_dir,
            run_context.generated_image_dir,
            run_context.image_eval_dir,
            run_context.image_cache_dir,
        ]:
            path.mkdir(parents=True, exist_ok=True)
        state = {
            "args": argparse.Namespace(output="demo.pptx", checkpoint_mode="artifact"),
            "run_context": run_context,
            "attempt": 2,
            "paper_paths": [Path("paper.pdf")],
            "papers": [ppt_pipeline.PaperDoc(path=Path("paper.pdf"), text="paper body")],
            "images": [_image_asset(self.out / "asset.png")],
            "prev_issue_set": {"issue-a"},
        }
        checkpoint_path = ppt_graph.save_graph_checkpoint(state, node_name="assign_images", next_node="render_attempt")
        payload = ppt_graph.load_latest_graph_checkpoint(self.out, "run-1")
        self.assertTrue(Path(checkpoint_path).exists())
        self.assertEqual(payload["next_node"], "render_attempt")
        self.assertEqual(payload["state"]["args"].output, "demo.pptx")
        self.assertEqual(payload["state"]["papers"][0].path, Path("paper.pdf"))
        self.assertEqual(payload["state"]["images"][0].path, self.out / "asset.png")
        self.assertEqual(payload["state"]["prev_issue_set"], {"issue-a"})

    def test_langgraph_checkpoint_redacts_api_key_and_omits_paper_text(self):
        run_dir = self.out / "runs" / "run-secret"
        run_dir.mkdir(parents=True, exist_ok=True)
        run_context = ppt_pipeline.RunContext(
            artifact_root=self.out,
            run_id="run-secret",
            run_dir=run_dir,
            ppt_dir=run_dir / "ppt",
            eval_dir=run_dir / "eval",
            plan_dir=run_dir / "plan",
            log_dir=run_dir / "logs",
            image_dir=run_dir / "images",
            web_image_dir=run_dir / "images" / "web",
            canvas_image_dir=run_dir / "images" / "canvas",
            generated_image_dir=run_dir / "images" / "generated",
            image_eval_dir=run_dir / "image_eval",
            image_cache_dir=run_dir / "image_cache",
            local_index_path=run_dir / "local_images.json",
            manifest_path=run_dir / "manifest.json",
            log_path=run_dir / "logs" / "run.log",
            final_ppt_path=run_dir / "ppt" / "final.pptx",
        )
        checkpoint_path = ppt_graph.save_graph_checkpoint(
            {
                "args": argparse.Namespace(output="demo.pptx", checkpoint_mode="artifact", api_key="SUPER_SECRET_KEY"),
                "run_context": run_context,
                "attempt": 1,
                "api_key": "SUPER_SECRET_KEY",
                "papers": [ppt_pipeline.PaperDoc(path=Path("paper.pdf"), text="very long paper body")],
            },
            node_name="initialize_run",
            next_node="load_papers",
        )
        content = Path(checkpoint_path).read_text(encoding="utf-8")
        payload = json.loads(content)
        self.assertNotIn("SUPER_SECRET_KEY", content)
        self.assertEqual(payload["state"]["api_key"]["__type__"], "Secret")
        self.assertEqual(payload["state"]["args"]["value"]["api_key"]["__type__"], "Secret")
        self.assertEqual(payload["state"]["papers"][0]["value"]["text"], "")

    def test_langgraph_checkpoint_serializes_runcontext_dataclass_from_script_module_shape(self):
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

        run_dir = self.out / "runs" / "run-script-shape"
        run_dir.mkdir(parents=True, exist_ok=True)
        run_context = RunContext(
            artifact_root=self.out,
            run_id="run-script-shape",
            run_dir=run_dir,
            ppt_dir=run_dir / "ppt",
            eval_dir=run_dir / "eval",
            plan_dir=run_dir / "plan",
            log_dir=run_dir / "logs",
            image_dir=run_dir / "images",
            web_image_dir=run_dir / "images" / "web",
            canvas_image_dir=run_dir / "images" / "canvas",
            generated_image_dir=run_dir / "images" / "generated",
            image_eval_dir=run_dir / "image_eval",
            image_cache_dir=run_dir / "image_cache",
            local_index_path=run_dir / "local_images.json",
            manifest_path=run_dir / "manifest.json",
            log_path=run_dir / "logs" / "run.log",
            final_ppt_path=run_dir / "ppt" / "final.pptx",
        )
        checkpoint_path = ppt_graph.save_graph_checkpoint(
            {"args": argparse.Namespace(output="demo.pptx", checkpoint_mode="artifact"), "run_context": run_context, "attempt": 1},
            node_name="initialize_run",
            next_node="load_papers",
        )
        payload = json.loads(Path(checkpoint_path).read_text(encoding="utf-8"))
        self.assertEqual(payload["state"]["run_context"]["__type__"], "RunContext")
        self.assertEqual(payload["state"]["run_context"]["value"]["run_id"], "run-script-shape")

    def test_run_langgraph_resume_uses_checkpoint_next_node(self):
        args = SimpleNamespace(artifact_root=str(self.out), resume_run_id="run-9")
        loaded = {"path": "p", "next_node": "begin_attempt", "state": {"attempt": 3}}
        graph = SimpleNamespace(invoke=lambda state: {"ok": state["attempt"]})
        with patch("ppt_graph.load_latest_graph_checkpoint", return_value=loaded), \
             patch("ppt_graph.build_graph", return_value=graph) as build_graph:
            result = ppt_graph.run_langgraph(args)
        build_graph.assert_called_once_with(entry_point="begin_attempt")
        self.assertEqual(result, {"ok": 3})

    def test_run_langgraph_resume_restores_api_key_from_environment_when_checkpoint_redacted_it(self):
        args = SimpleNamespace(artifact_root=str(self.out), resume_run_id="run-9", checkpoint_mode="artifact", api_key="")
        loaded = {
            "path": "p",
            "next_node": "begin_attempt",
            "state": {
                "attempt": 3,
                "provider": "deepseek",
                "api_key": "",
                "args": argparse.Namespace(output="demo.pptx", checkpoint_mode="artifact"),
            },
        }
        graph = SimpleNamespace(invoke=lambda state: state)
        with patch("ppt_graph.load_latest_graph_checkpoint", return_value=loaded), \
             patch("ppt_graph.get_api_key", return_value="RESTORED_KEY") as get_api_key, \
             patch("ppt_graph.build_graph", return_value=graph):
            result = ppt_graph.run_langgraph(args)
        get_api_key.assert_called_once_with("", "deepseek")
        self.assertEqual(result["api_key"], "RESTORED_KEY")

    def test_run_langgraph_resume_keeps_checkpoint_output_name(self):
        args = SimpleNamespace(artifact_root=str(self.out), resume_run_id="run-9", checkpoint_mode="artifact", api_key="", output="new.pptx")
        loaded = {
            "path": "p",
            "next_node": "begin_attempt",
            "state": {
                "attempt": 3,
                "provider": "deepseek",
                "api_key": "KEY",
                "args": argparse.Namespace(output="old.pptx", checkpoint_mode="artifact"),
            },
        }
        graph = SimpleNamespace(invoke=lambda state: state)
        with patch("ppt_graph.load_latest_graph_checkpoint", return_value=loaded), \
             patch("ppt_graph.build_graph", return_value=graph):
            result = ppt_graph.run_langgraph(args)
        self.assertEqual(result["args"].output, "old.pptx")

    def test_validate_inputs_allows_resume_without_papers(self):
        args = argparse.Namespace(
            papers=[],
            artifact_root=str(self.out),
            images_dir="",
            total_slides=32,
            max_regen=3,
            llm_max_retries=2,
            llm_timeout_sec=60,
            divider_reuse_quality_gap_threshold=0.12,
            resume_run_id="run-1",
        )
        with patch("ppt_graph.validate_runtime_args", return_value=(32, 3, 2, 60, 0.12)):
            state = ppt_graph.validate_inputs_node({"args": args})
        self.assertEqual(state["paper_paths"], [])

    def test_validate_artifact_root_path_keeps_repo_relative_artifacts_path(self):
        with patch("ppt_pipeline.Path.cwd", return_value=Path(r"E:\workspace\ppt_agent")):
            resolved = ppt_pipeline.validate_artifact_root_path(r".\artifacts")
        self.assertEqual(resolved, Path(r"E:\workspace\ppt_agent\artifacts"))

    def test_configure_pytesseract_command_uses_env_override(self):
        fake_tesseract = self.out / "tesseract.exe"
        fake_tesseract.write_bytes(b"fake")
        fake_module = SimpleNamespace(pytesseract=SimpleNamespace(tesseract_cmd=""))
        with patch.dict(os.environ, {"TESSERACT_CMD": str(fake_tesseract)}):
            configured = ppt_pipeline.configure_pytesseract_command(fake_module)
        self.assertTrue(configured)
        self.assertEqual(fake_module.pytesseract.tesseract_cmd, str(fake_tesseract))

    def test_normalize_plan_marks_missing_mapping_as_auto_filled(self):
        raw = {
            "deck_subtitle": "test",
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "divider_message": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "bullets": ["要点一", "要点二"],
                            "use_image": True,
                            "image_part_mapping": [],
                        }
                    ],
                },
                {"module_code": "B", "module_title": "B", "divider_message": "B", "slides": [{} for _ in range(7)]},
                {"module_code": "C", "module_title": "C", "divider_message": "C", "slides": [{} for _ in range(11)]},
                {"module_code": "D", "module_title": "D", "divider_message": "D", "slides": [{} for _ in range(4)]},
            ],
        }
        plan = ppt_repair.normalize_plan(
            raw=raw,
            total_slides=27,
            language="zh-CN",
            modules_spec=ppt_pipeline.MODULES,
            distribute_counts_func=ppt_pipeline.distribute_counts,
            ui_labels_func=_ui_labels,
            is_zh_language_func=ppt_pipeline.is_zh_language,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        repairs = plan["repair_report"]["content_repairs"]
        slide_a1 = next(item for item in repairs if item["slide"] == "A-1")
        self.assertIn("image_part_mapping_auto_filled", slide_a1["actions"])
        self.assertNotIn("image_part_mapping_rewritten", slide_a1["actions"])

    def test_targeted_repair_clears_stale_image_artifacts_when_switching_to_text_only(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["要点一", "要点二", "要点三", "要点四"],
                            "use_image": True,
                            "image_query": ["query"],
                            "image_caption": "已有图注",
                            "image_rationale": "已有图文关系",
                            "image_part_mapping": ["图中左侧主要对比区域 -> 关键证据"],
                            "image_path": "E:/workspace/agentdemo/ppt_agent/artifacts/test_tmp/existing.png",
                            "vector_spec_path": "E:/workspace/agentdemo/ppt_agent/artifacts/test_tmp/existing.json",
                            "image_retrieval_meta": {"score": 0.9},
                            "repair_summary": {"legality": [], "content": [], "high_risk": False},
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "纯文本页",
                        "core_message": "只保留文字",
                        "bullets": ["文本一", "文本二", "文本三", "文本四"],
                        "use_image": False,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]
        summary = ppt_review.summarize_plan_for_eval(
            plan=repaired,
            estimate_layout_risk_func=lambda _: [],
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
        )

        self.assertFalse(slide["use_image"])
        self.assertEqual(slide["image_part_mapping"], [])
        self.assertNotIn("image_path", slide)
        self.assertNotIn("vector_spec_path", slide)
        self.assertNotIn("image_retrieval_meta", slide)
        self.assertIn("image_asset=;", summary)
        self.assertNotIn("assigned_image_assets=", summary)
        self.assertNotIn("duplicate_assigned_images=", summary)

    def test_targeted_repair_preserves_detailed_content_repair_actions(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["方法摘要", "补充1", "补充2", "补充3"],
                            "use_image": True,
                            "image_query": ["query"],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {"legality": [], "content": [], "high_risk": False},
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "图文页",
                        "core_message": "保留图片",
                        "bullets": ["方法摘要", "补充1", "补充2", "补充3"],
                        "use_image": True,
                        "image_part_mapping": [],
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        actions = next(item for item in repaired["repair_report"]["content_repairs"] if item["slide"] == "A-1")["actions"]
        slide_actions = repaired["modules"][0]["slides"][0]["repair_summary"]["content"]
        high_risk_entries = repaired["repair_report"]["high_risk_auto_repair_slides"]

        self.assertIn("targeted_llm_repair_applied", actions)
        self.assertIn("image_part_mapping_auto_filled", actions)
        self.assertIn("missing_image_caption_filled", actions)
        self.assertIn("missing_image_rationale_filled", actions)
        self.assertIn("image_grounded_bullets_strengthened", actions)
        self.assertEqual(actions, slide_actions)
        self.assertTrue(repaired["modules"][0]["slides"][0]["repair_summary"]["high_risk"])
        self.assertEqual(high_risk_entries, [{"slide": "A-1", "reasons": actions}])

    def test_targeted_repair_high_risk_report_keeps_inherited_legality_reasons(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["要点一", "要点二", "要点三", "要点四"],
                            "use_image": False,
                            "image_query": [],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": ["missing_title_filled"],
                                "content": [],
                                "high_risk": False,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "core_message": "修复后内容",
                        "bullets": ["文本一", "文本二", "文本三", "文本四"],
                        "use_image": False,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]
        high_risk_entries = repaired["repair_report"]["high_risk_auto_repair_slides"]

        self.assertTrue(slide["repair_summary"]["high_risk"])
        self.assertEqual(
            high_risk_entries,
            [{"slide": "A-1", "reasons": ["missing_title_filled", "targeted_llm_repair_applied"]}],
        )

    def test_targeted_repair_clears_resolved_legality_reason_and_high_risk(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "自动补齐页 A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["文本一", "文本二", "文本三", "文本四"],
                            "use_image": False,
                            "image_query": [],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": ["missing_title_filled"],
                                "content": [],
                                "high_risk": False,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "正式标题",
                        "core_message": "修复后内容",
                        "bullets": ["文本一", "文本二", "文本三", "文本四"],
                        "use_image": False,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]

        self.assertEqual(slide["repair_summary"]["legality"], [])
        self.assertFalse(slide["repair_summary"]["high_risk"])
        self.assertEqual(
            repaired["repair_report"]["high_risk_auto_repair_slides"],
            [],
        )

    def test_targeted_repair_clears_resolved_list_legality_reasons(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["文本一", "文本二", "文本三", "文本四"],
                            "use_image": True,
                            "image_query": [],
                            "image_caption": "已有图注",
                            "image_rationale": "已有图文关系",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": ["image_query_not_list_replaced", "image_part_mapping_not_list_replaced"],
                                "content": [],
                                "high_risk": False,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "core_message": "修复后内容",
                        "bullets": ["文本一", "文本二", "文本三", "文本四"],
                        "use_image": True,
                        "image_query": ["query"],
                        "image_part_mapping": ["图中左侧主要对比区域 -> 关键证据"],
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]

        self.assertEqual(slide["repair_summary"]["legality"], [])
        self.assertEqual(repaired["repair_report"]["high_risk_auto_repair_slides"], [])

    def test_targeted_repair_can_reduce_preexisting_high_risk_when_reasons_are_resolved(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [{"slide": "A-1", "reasons": ["missing_title_filled"]}],
                "legal_repairs": [],
                "content_repairs": [{"slide": "A-1", "actions": ["targeted_llm_repair_applied"]}],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "自动补齐页 A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["文本一", "文本二", "文本三", "文本四"],
                            "use_image": False,
                            "image_query": [],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": ["missing_title_filled"],
                                "content": ["targeted_llm_repair_applied"],
                                "high_risk": True,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "正式标题",
                        "core_message": "修复后内容",
                        "bullets": ["文本一", "文本二", "文本三", "文本四"],
                        "use_image": False,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]

        self.assertFalse(slide["repair_summary"]["high_risk"])
        self.assertEqual(slide["repair_summary"]["legality"], [])
        self.assertEqual(repaired["repair_report"]["high_risk_auto_repair_slides"], [])

    def test_targeted_repair_clears_resolved_inherited_content_repair_reasons(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [
                    {
                        "slide": "A-1",
                        "actions": [
                            "missing_image_caption_filled",
                            "missing_image_rationale_filled",
                            "image_part_mapping_auto_filled",
                            "targeted_llm_repair_applied",
                        ],
                    }
                ],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                            "use_image": True,
                            "image_query": ["query"],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": [],
                                "content": [
                                    "missing_image_caption_filled",
                                    "missing_image_rationale_filled",
                                    "image_part_mapping_auto_filled",
                                    "targeted_llm_repair_applied",
                                ],
                                "high_risk": True,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "core_message": "修复后内容",
                        "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                        "use_image": True,
                        "image_caption": "正式图注",
                        "image_rationale": "正式图文关系",
                        "image_part_mapping": ["图中左侧主要对比区域 -> 关键证据"],
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        actions = next(item for item in repaired["repair_report"]["content_repairs"] if item["slide"] == "A-1")["actions"]
        slide = repaired["modules"][0]["slides"][0]

        self.assertEqual(actions, ["targeted_llm_repair_applied"])
        self.assertEqual(slide["repair_summary"]["content"], ["targeted_llm_repair_applied"])

    def test_targeted_repair_can_reduce_high_risk_after_resolved_inherited_content_reasons(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [
                    {
                        "slide": "A-1",
                        "reasons": [
                            "missing_image_caption_filled",
                            "missing_image_rationale_filled",
                            "image_part_mapping_auto_filled",
                            "targeted_llm_repair_applied",
                        ],
                    }
                ],
                "legal_repairs": [],
                "content_repairs": [
                    {
                        "slide": "A-1",
                        "actions": [
                            "missing_image_caption_filled",
                            "missing_image_rationale_filled",
                            "image_part_mapping_auto_filled",
                            "targeted_llm_repair_applied",
                        ],
                    }
                ],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "Context",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                            "use_image": True,
                            "image_query": ["query"],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": [],
                                "content": [
                                    "missing_image_caption_filled",
                                    "missing_image_rationale_filled",
                                    "image_part_mapping_auto_filled",
                                    "targeted_llm_repair_applied",
                                ],
                                "high_risk": True,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "修复后标题",
                        "core_message": "修复后内容",
                        "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                        "use_image": True,
                        "image_caption": "正式图注",
                        "image_rationale": "正式图文关系",
                        "image_part_mapping": ["图中左侧主要对比区域 -> 关键证据"],
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]

        self.assertFalse(slide["repair_summary"]["high_risk"])
        self.assertEqual(repaired["repair_report"]["high_risk_auto_repair_slides"], [])

    def test_targeted_repair_clears_stale_inherited_content_reasons_from_current_slide_state(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [
                    {
                        "slide": "A-1",
                        "actions": [
                            "missing_image_caption_filled",
                            "missing_image_rationale_filled",
                            "image_part_mapping_auto_filled",
                            "targeted_llm_repair_applied",
                        ],
                    }
                ],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "旧内容",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                            "use_image": True,
                            "image_query": ["query"],
                            "image_caption": "已经修复的图注",
                            "image_rationale": "已经修复的图文关系",
                            "image_part_mapping": ["图中左侧主要对比区域 -> 关键证据"],
                            "repair_summary": {
                                "legality": [],
                                "content": [
                                    "missing_image_caption_filled",
                                    "missing_image_rationale_filled",
                                    "image_part_mapping_auto_filled",
                                    "targeted_llm_repair_applied",
                                ],
                                "high_risk": True,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "core_message": "仅修正文案，不改图字段",
                        "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                        "use_image": True,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        actions = next(item for item in repaired["repair_report"]["content_repairs"] if item["slide"] == "A-1")["actions"]
        slide = repaired["modules"][0]["slides"][0]

        self.assertEqual(actions, ["targeted_llm_repair_applied"])
        self.assertEqual(slide["repair_summary"]["content"], ["targeted_llm_repair_applied"])

    def test_targeted_repair_can_reduce_high_risk_from_stale_content_reasons_without_new_field_override(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [
                    {
                        "slide": "A-1",
                        "reasons": [
                            "missing_image_caption_filled",
                            "missing_image_rationale_filled",
                            "image_part_mapping_auto_filled",
                            "targeted_llm_repair_applied",
                        ],
                    }
                ],
                "legal_repairs": [],
                "content_repairs": [
                    {
                        "slide": "A-1",
                        "actions": [
                            "missing_image_caption_filled",
                            "missing_image_rationale_filled",
                            "image_part_mapping_auto_filled",
                            "targeted_llm_repair_applied",
                        ],
                    }
                ],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "旧内容",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                            "use_image": True,
                            "image_query": ["query"],
                            "image_caption": "已经修复的图注",
                            "image_rationale": "已经修复的图文关系",
                            "image_part_mapping": ["图中左侧主要对比区域 -> 关键证据"],
                            "repair_summary": {
                                "legality": [],
                                "content": [
                                    "missing_image_caption_filled",
                                    "missing_image_rationale_filled",
                                    "image_part_mapping_auto_filled",
                                    "targeted_llm_repair_applied",
                                ],
                                "high_risk": True,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "更新后的标题",
                        "core_message": "仅修正文案，不改图字段",
                        "bullets": ["图中曲线显示趋势", "图中柱状对比基线", "结论一", "结论二"],
                        "use_image": True,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]

        self.assertFalse(slide["repair_summary"]["high_risk"])
        self.assertEqual(repaired["repair_report"]["high_risk_auto_repair_slides"], [])

    def test_targeted_repair_text_only_transition_clears_image_shape_legality_reasons(self):
        plan = {
            "repair_report": {
                "native_generated_slides": [],
                "rule_repaired_slides": [],
                "targeted_repaired_slides": [],
                "truncated_fields": [],
                "high_risk_auto_repair_slides": [],
                "legal_repairs": [],
                "content_repairs": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {
                            "title": "Slide A-1",
                            "core_message": "旧内容",
                            "experiment_conclusion": "",
                            "innovation_detail": "创新点",
                            "data_structure_explanation": "N/A",
                            "bullets": ["文本一", "文本二", "文本三", "文本四"],
                            "use_image": True,
                            "image_query": [],
                            "image_caption": "",
                            "image_rationale": "",
                            "image_part_mapping": [],
                            "repair_summary": {
                                "legality": ["image_query_not_list_replaced", "image_part_mapping_not_list_replaced"],
                                "content": [],
                                "high_risk": False,
                            },
                        }
                    ],
                }
            ],
        }

        repaired = ppt_repair.merge_targeted_slide_repairs(
            plan=deepcopy(plan),
            repairs=[
                {
                    "module_code": "A",
                    "slide_index": 1,
                    "slide": {
                        "title": "纯文本页",
                        "core_message": "改成纯文本",
                        "bullets": ["文本一", "文本二", "文本三", "文本四"],
                        "use_image": False,
                    },
                }
            ],
            language="zh-CN",
            ui_labels_func=_ui_labels,
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
            truncate_text_func=ppt_pipeline.truncate_text,
        )

        slide = repaired["modules"][0]["slides"][0]

        self.assertFalse(slide["use_image"])
        self.assertEqual(slide["repair_summary"]["legality"], [])
        self.assertFalse(slide["repair_summary"]["high_risk"])
        self.assertEqual(repaired["repair_report"]["high_risk_auto_repair_slides"], [])

    def test_repair_helpers_use_utf8_chinese_visual_text(self):
        mapping = ppt_repair.build_specific_image_mapping([], True, ppt_pipeline.truncate_text)
        self.assertEqual(mapping[0], "图中左侧主要对比区域 -> 关键证据")
        self.assertTrue(ppt_repair.bullet_mentions_visual_evidence("图中曲线显示性能提升"))

        bullets, changed = ppt_repair.strengthen_image_slide_text(
            bullets=["方法摘要"],
            image_caption="实验结果图",
            image_rationale="性能在主数据集上提升",
            mapping=["图中左侧主要对比区域 -> 关键证据"],
            is_zh=True,
            truncate_text_func=ppt_pipeline.truncate_text,
        )
        self.assertTrue(changed)
        self.assertTrue(any("图中展示的核心证据是：" in item for item in bullets))
        self.assertTrue(any("这张图支持本页结论，因为" in item for item in bullets))
        self.assertFalse(any("鍥" in item or "璇" in item or "缁" in item for item in bullets))

    def test_get_api_key_prefers_cli_even_in_interactive_mode(self):
        with patch.dict(
            "os.environ",
            {"MOONSHOT_API_KEY": "env-key", "DEEPSEEK_API_KEY": "other-env"},
            clear=True,
        ):
            chosen = ppt_pipeline.get_api_key("cli-key", "kimi")
        self.assertEqual(chosen, "cli-key")

    def test_build_run_id_is_unique_for_rapid_consecutive_calls(self):
        run_id_1 = ppt_pipeline.build_run_id("Test Deck", "kimi", "kimi-k2.5")
        run_id_2 = ppt_pipeline.build_run_id("Test Deck", "kimi", "kimi-k2.5")

        self.assertNotEqual(run_id_1, run_id_2)

    def test_validate_run_id_rejects_path_traversal(self):
        with self.assertRaises(ValueError):
            ppt_pipeline.validate_run_id_value(r"..\outside")
        with self.assertRaises(ValueError):
            ppt_pipeline.validate_run_id_value("../outside")

    def test_prepare_run_context_rejects_unsafe_run_id(self):
        args = SimpleNamespace(
            artifact_root=str(ppt_pipeline.DEFAULT_ARTIFACT_ROOT),
            run_id=r"..\outside",
            title="Demo",
            output="demo.pptx",
        )
        with self.assertRaises(ValueError):
            ppt_pipeline.prepare_run_context(args, provider="kimi", model="kimi-k2.5")

    def test_load_latest_graph_checkpoint_rejects_unsafe_resume_run_id(self):
        with self.assertRaises(ValueError):
            ppt_graph.load_latest_graph_checkpoint(ppt_pipeline.DEFAULT_ARTIFACT_ROOT, r"..\outside")

    def test_collect_candidate_images_rejects_debug_report_outside_artifacts(self):
        outside_report = AGENT1_DIR.parent / "outside_image_debug.jsonl"
        with patch.dict(os.environ, {"PPT_IMAGE_DEBUG_REPORT": str(outside_report)}):
            with self.assertRaises(ValueError):
                ppt_pipeline.collect_candidate_images(
                    images_dir=None,
                    paper_paths=[],
                    reference_ppts=[],
                    extracted_dir=self.out / "extracted",
                    papers=[],
                )

    def test_collect_candidate_images_writes_filename_only_debug_report_under_artifacts(self):
        extracted_dir = self.out / "run" / "images" / "ppt_extracted"
        cwd_report = AGENT1_DIR / "debug.jsonl"
        cwd_report_existed = cwd_report.exists()
        with patch.dict(os.environ, {"PPT_IMAGE_DEBUG_REPORT": "debug.jsonl"}):
            ppt_pipeline.collect_candidate_images(
                images_dir=None,
                paper_paths=[],
                reference_ppts=[],
                extracted_dir=extracted_dir,
                papers=[],
            )

        debug_report = extracted_dir.parent / "debug.jsonl"
        self.assertTrue(debug_report.exists())
        if not cwd_report_existed:
            self.assertFalse(cwd_report.exists())

    def test_hard_rule_review_checks_placeholder_cover_slide(self):
        ppt_path = self.out / "placeholder_cover.pptx"
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(8.0), Inches(0.8))
        box.text_frame.text = "自动补齐页 A-1"
        prs.save(str(ppt_path))

        review = ppt_review.evaluate_hard_rule_review(
            ppt_path=ppt_path,
            plan={"modules": []},
            language="zh-CN",
        )

        self.assertFalse(review["passed"])
        self.assertGreater(review["checks"]["placeholder_slide_issues"], 0)

    def test_hard_rule_review_counts_placeholder_slide_once(self):
        ppt_path = self.out / "placeholder_once.pptx"
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(8.0), Inches(0.8))
        title_box.text_frame.text = "自动补齐页 A-1"
        body_box = slide.shapes.add_textbox(Inches(0.6), Inches(1.4), Inches(8.5), Inches(1.0))
        body_box.text_frame.text = "This slide is still a placeholder."
        prs.save(str(ppt_path))

        review = ppt_review.evaluate_hard_rule_review(
            ppt_path=ppt_path,
            plan={"modules": []},
            language="zh-CN",
        )

        self.assertFalse(review["passed"])
        self.assertEqual(review["checks"]["placeholder_slide_issues"], 1)
        self.assertIn("placeholder_slide=1", review["summary"])

    def test_hard_rule_review_detects_utf8_chinese_placeholder_without_english_hint(self):
        ppt_path = self.out / "placeholder_cn_only.pptx"
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(8.0), Inches(0.8))
        title_box.text_frame.text = "自动补齐页 C-2"
        body_box = slide.shapes.add_textbox(Inches(0.6), Inches(1.4), Inches(8.5), Inches(1.0))
        body_box.text_frame.text = "实验结论待补充"
        prs.save(str(ppt_path))

        review = ppt_review.evaluate_hard_rule_review(
            ppt_path=ppt_path,
            plan={"modules": []},
            language="zh-CN",
        )

        self.assertFalse(review["passed"])
        self.assertEqual(review["checks"]["placeholder_slide_issues"], 1)
        self.assertIn("placeholder_slide=1", review["summary"])

    def test_hard_rule_review_allows_soft_warnings_when_score_is_still_passing(self):
        ppt_path = self.out / "soft_warning_pass.pptx"
        prs = Presentation()
        prs.slides.add_slide(prs.slide_layouts[6])
        prs.slides.add_slide(prs.slide_layouts[6])
        slide_1 = prs.slides.add_slide(prs.slide_layouts[6])
        slide_2 = prs.slides.add_slide(prs.slide_layouts[6])
        for slide in (slide_1, slide_2):
            title = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(8.0), Inches(0.8))
            title.text_frame.text = "Repeated takeaway"
            title.text_frame.paragraphs[0].font.size = Pt(24)
        prs.save(str(ppt_path))

        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {"title": "Repeated takeaway", "use_image": False},
                        {"title": "Repeated takeaway", "use_image": False},
                    ],
                }
            ]
        }

        review = ppt_review.evaluate_hard_rule_review(
            ppt_path=ppt_path,
            plan=plan,
            language="en",
        )

        self.assertTrue(review["passed"])
        self.assertGreater(review["checks"]["title_repeat_issues"], 0)

    def test_hard_rule_review_counts_overlap_once_per_slide(self):
        ppt_path = self.out / "overlap_once.pptx"
        prs = Presentation()
        prs.slides.add_slide(prs.slide_layouts[6])
        prs.slides.add_slide(prs.slide_layouts[6])
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        pic = self.out / "overlap.png"
        PILImage.new("RGB", (200, 120), color=(180, 210, 235)).save(pic)
        slide.shapes.add_picture(str(pic), Inches(4.0), Inches(1.5), width=Inches(3.5), height=Inches(2.5))
        for top in (1.6, 2.0):
            box = slide.shapes.add_textbox(Inches(4.1), Inches(top), Inches(2.5), Inches(0.8))
            box.text_frame.text = "Overlap text"
        prs.save(str(ppt_path))

        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "A",
                    "slides": [
                        {"title": "Overlap slide", "use_image": True},
                    ],
                }
            ]
        }

        review = ppt_review.evaluate_hard_rule_review(
            ppt_path=ppt_path,
            plan=plan,
            language="en",
        )

        self.assertFalse(review["passed"])
        self.assertEqual(review["checks"]["overlap_issues"], 1)
        self.assertEqual(sum(1 for issue in review["issues"] if "overlapping text/image blocks" in issue), 1)

    def test_build_image_asset_backfills_missing_source_metadata_from_paper_context(self):
        image_path = self.out / "figure_3.png"
        PILImage.new("RGB", (64, 64), color=(200, 220, 240)).save(image_path)
        ppt_pipeline.image_sidecar_path(image_path).write_text(
            json.dumps(
                {
                    "caption": "Measured latency curve",
                    "source_paper": "",
                    "source_section": "",
                    "figure_id": "figure 3",
                    "keywords": ["latency"],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        with patch(
            "ppt_pipeline.find_best_paper_context",
            return_value=("paper.pdf", "Experiments", "Fallback caption", 0.78),
        ):
            asset = ppt_pipeline.build_image_asset(image_path, [{"path": "paper.pdf"}])

        self.assertEqual(asset.caption, "Measured latency curve")
        self.assertEqual(asset.source_paper, "paper.pdf")
        self.assertEqual(asset.source_section, "Experiments")

    def test_build_image_asset_does_not_accept_numeric_source_section_from_weak_fallback(self):
        image_path = self.out / "figure_numeric_section.png"
        PILImage.new("RGB", (80, 80), color=(210, 220, 240)).save(image_path)
        ppt_pipeline.image_sidecar_path(image_path).write_text(
            json.dumps(
                {
                    "caption": "",
                    "source_paper": "",
                    "source_section": "",
                    "figure_id": "",
                    "keywords": [],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        with patch(
            "ppt_pipeline.find_best_paper_context",
            return_value=("paper.pdf", "530", "Weak snippet", 0.38),
        ):
            asset = ppt_pipeline.build_image_asset(image_path, [{"path": "paper.pdf"}])

        self.assertEqual(asset.source_paper, "paper.pdf")
        self.assertEqual(asset.source_section, "")
        self.assertNotEqual(asset.caption, "Weak snippet")
        self.assertLessEqual(asset.metadata_confidence, 0.42)

    def test_is_meaningful_section_title_rejects_body_fragment_sentence(self):
        self.assertFalse(
            ppt_pipeline.is_meaningful_section_title(
                "ment for this approach to be cost-effective is that Curator must"
            )
        )
        self.assertEqual(
            ppt_pipeline.sanitize_section_title(
                "ment for this approach to be cost-effective is that Curator must"
            ),
            "",
        )

    def test_build_image_asset_caps_rendered_metadata_confidence(self):
        rendered_dir = self.out / "rendered_pages"
        rendered_dir.mkdir(exist_ok=True)
        image_path = rendered_dir / "curator_page12_render.png"
        PILImage.new("RGB", (426, 798), color=(235, 235, 235)).save(image_path)
        ppt_pipeline.image_sidecar_path(image_path).write_text(
            json.dumps(
                {
                    "caption": "Rendered figure region from page 12",
                    "source_paper": "curator.pdf",
                    "source_section": "Experiments",
                    "figure_id": "figure 12",
                    "keywords": ["curator", "figure", "12"],
                    "source_kind": "paper_pdf_extract",
                    "metadata_confidence": 0.9,
                    "page_num": 12,
                    "extraction_method": "rendered_main_crop",
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        asset = ppt_pipeline.build_image_asset(image_path, [])

        self.assertEqual(asset.extraction_method, "rendered_main_crop")
        self.assertEqual(asset.source_section, "Experiments")
        self.assertLessEqual(asset.metadata_confidence, 0.74)

    def test_should_skip_rendered_main_crop_when_regions_exist_and_main_looks_like_page_fragment(self):
        analysis = {
            "text_fragment_score": 0.18,
            "paragraph_like_score": 0.56,
            "table_like_score": 0.22,
            "diagram_like_score": 0.84,
            "aspect_ratio": 1.88,
        }
        self.assertTrue(
            ppt_pipeline.should_skip_rendered_main_crop(
                analysis,
                coverage_ratio=1.0,
                region_count=2,
            )
        )

    def test_should_not_skip_rendered_main_crop_without_regions(self):
        analysis = {
            "text_fragment_score": 0.18,
            "paragraph_like_score": 0.56,
            "table_like_score": 0.22,
            "diagram_like_score": 0.84,
            "aspect_ratio": 1.88,
        }
        self.assertFalse(
            ppt_pipeline.should_skip_rendered_main_crop(
                analysis,
                coverage_ratio=1.0,
                region_count=0,
            )
        )

    def test_call_llm_json_repairs_truncated_json_tail(self):
        class _FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError("responses unavailable")

        class _FakeCompletions:
            def create(self, **kwargs):
                message = SimpleNamespace(content='```json\n{"a": 1, "b": "hello')
                choice = SimpleNamespace(message=message)
                return SimpleNamespace(choices=[choice])

        fake_client = SimpleNamespace(
            responses=_FakeResponses(),
            chat=SimpleNamespace(completions=_FakeCompletions()),
        )

        with patch("ppt_pipeline.OpenAI", return_value=fake_client):
            payload = ppt_pipeline.call_llm_json(
                api_key="k",
                base_url="https://api.deepseek.com",
                model="m",
                system_prompt="s",
                user_prompt="u",
                max_retries=1,
                timeout_sec=30,
            )
        self.assertEqual(payload, {"a": 1, "b": "hello"})

    def test_call_llm_json_still_raises_on_non_json_content(self):
        class _FakeResponses:
            def create(self, **kwargs):
                raise RuntimeError("responses unavailable")

        class _FakeCompletions:
            def create(self, **kwargs):
                message = SimpleNamespace(content="not json at all")
                choice = SimpleNamespace(message=message)
                return SimpleNamespace(choices=[choice])

        fake_client = SimpleNamespace(
            responses=_FakeResponses(),
            chat=SimpleNamespace(completions=_FakeCompletions()),
        )

        with patch("ppt_pipeline.OpenAI", return_value=fake_client):
            with self.assertRaises(RuntimeError):
                ppt_pipeline.call_llm_json(
                    api_key="k",
                    base_url="https://api.deepseek.com",
                    model="m",
                    system_prompt="s",
                    user_prompt="u",
                    max_retries=1,
                    timeout_sec=30,
                )

    def test_find_best_paper_context_prefers_meaningful_section_title_over_numeric_noise(self):
        papers_index = [
            {
                "paper_name": "paper.pdf",
                "paper_stem": "paper",
                "sections": [
                    ("530", "530 530 530"),
                    ("Experiments", "Latency and throughput evaluation with Figure 3 comparison."),
                ],
                "figure_mentions": {
                    "figure 3": {
                        "caption": "Figure 3 shows the latency and throughput comparison.",
                        "confidence": 0.82,
                    }
                },
                "text": "Figure 3 shows the latency and throughput comparison.",
            }
        ]
        paper_name, section_title, caption, confidence = ppt_pipeline.find_best_paper_context(
            path=Path("figure_3.png"),
            tokens=["latency", "throughput"],
            figure_id="figure 3",
            papers_index=papers_index,
        )
        self.assertEqual(paper_name, "paper.pdf")
        self.assertEqual(section_title, "Experiments")
        self.assertIn("Figure 3", caption)
        self.assertGreater(confidence, 0.6)

    def test_should_render_pdf_page_fallback_triggers_for_vector_like_page_without_embedded_images(self):
        self.assertTrue(
            ppt_pipeline.should_render_pdf_page_fallback(
                page_text="Fig. 3 shows the system architecture and pipeline.",
                embedded_image_count=0,
                form_xobject_count=2,
                visual_stats={"draw_ops": 26, "path_ops": 12, "complexity": 0.66},
            )
        )

    def test_extracted_image_filter_reason_does_not_drop_black_white_pipeline(self):
        image_path = self.out / "pipeline_bw.png"
        img = PILImage.new("RGB", (420, 110), color="white")
        draw = ImageDraw.Draw(img)
        draw.rectangle((10, 25, 110, 85), outline="black", width=3)
        draw.rectangle((160, 25, 260, 85), outline="black", width=3)
        draw.rectangle((310, 25, 410, 85), outline="black", width=3)
        draw.line((110, 55, 160, 55), fill="black", width=3)
        draw.line((260, 55, 310, 55), fill="black", width=3)
        img.save(image_path)

        self.assertEqual(ppt_pipeline.extracted_image_filter_reason(image_path, "system_architecture"), "")

    def test_filter_images_for_current_papers_keeps_unlabeled_local_dir_assets(self):
        image_path = self.out / "supplement.png"
        PILImage.new("RGB", (180, 180), color=(220, 240, 250)).save(image_path)
        local_asset = ppt_pipeline.ImageAsset(
            path=image_path,
            tokens=["supplement"],
            caption="extra illustration",
            ocr_text="",
            figure_type="method_diagram",
            source_paper="",
            source_section="",
            figure_id="",
            keywords=["illustration"],
            embedding=[0.1, 0.2],
            source_kind="local_dir",
            quality_score=0.8,
        )
        pdf_asset = _image_asset(self.out / "pdf_asset.png")
        pdf_asset.source_kind = "paper_pdf_extract"
        kept, dropped = ppt_pipeline.filter_images_for_current_papers(
            [pdf_asset, local_asset],
            [ppt_pipeline.PaperDoc(path=Path("curator.pdf"), text="Curator paper body")],
        )
        self.assertEqual(dropped, 0)
        self.assertEqual(len(kept), 2)
        local_kept = next(item for item in kept if item.source_kind == "local_dir")
        self.assertLess(local_kept.local_alignment_score, 0.0)

    def test_dedupe_candidate_images_prefers_embedded_over_rendered_duplicate(self):
        embedded_path = self.out / "dup_embedded.png"
        rendered_path = self.out / "dup_rendered.png"
        img = PILImage.new("RGB", (240, 180), color="white")
        draw = ImageDraw.Draw(img)
        draw.rectangle((20, 20, 220, 160), outline="black", width=4)
        draw.line((20, 90, 220, 90), fill="black", width=3)
        img.save(embedded_path)
        rendered_img = img.copy()
        rendered_img.putpixel((5, 5), (245, 245, 245))
        rendered_img.save(rendered_path)
        embedded = ppt_pipeline.build_image_asset(embedded_path, [])
        embedded.source_kind = "paper_pdf_extract"
        embedded.extraction_method = "embedded"
        rendered = ppt_pipeline.build_image_asset(rendered_path, [])
        rendered.source_kind = "paper_pdf_extract"
        rendered.extraction_method = "rendered_main_crop"
        rendered.quality_score = max(0.0, embedded.quality_score - 0.02)
        deduped, debug = ppt_pipeline.dedupe_candidate_images([embedded, rendered])
        self.assertEqual(len(deduped), 1)
        self.assertEqual(deduped[0].extraction_method, "embedded")
        self.assertTrue(any("duplicate_visual_keep_" in item["reason"] for item in debug))

    def test_render_ppt_cover_decorations_stay_within_slide_bounds(self):
        output_path = self.out / "cover_bounds.pptx"
        args = SimpleNamespace(
            language="zh-CN",
            font_cn="Microsoft YaHei",
            font_en="Arial",
            title="Curator",
            footer_text="Internal Use Only",
            image_cache_dir=self.out / ".image_cache",
        )
        plan = {
            "deck_subtitle": "封面边界回归",
            "modules": [],
        }

        ppt_pipeline.render_ppt(args, plan, output_path)

        prs = Presentation(str(output_path))
        slide = prs.slides[0]
        slide_width = int(prs.slide_width)
        slide_height = int(prs.slide_height)
        out_of_bounds = []
        for sp in slide.shapes:
            left = int(getattr(sp, "left", 0))
            top = int(getattr(sp, "top", 0))
            width = int(getattr(sp, "width", 0))
            height = int(getattr(sp, "height", 0))
            if left < 0 or top < 0 or left + width > slide_width or top + height > slide_height:
                out_of_bounds.append((left, top, width, height))
        self.assertEqual(out_of_bounds, [])

    def test_assign_images_preserves_module_c_and_uses_canvas_fallback(self):
        canvas_path_a = self.out / "canvas_a.png"
        canvas_path_c = self.out / "canvas_c.png"
        PILImage.new("RGB", (64, 64), color=(220, 235, 252)).save(canvas_path_a)
        PILImage.new("RGB", (64, 64), color=(200, 225, 245)).save(canvas_path_c)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                },
                {
                    "module_code": "C",
                    "module_title": "Experiments",
                    "divider_message": "Evidence",
                    "slides": [
                        {
                            "slide_ref": "C-1",
                            "title": "Experiment slide",
                            "core_message": "Key result",
                            "bullets": ["c1"],
                            "use_image": True,
                        }
                    ],
                },
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            with patch("ppt_pipeline.generate_canvas_figures", return_value=[canvas_path_a, canvas_path_c]) as mocked_canvas:
                with patch("ppt_pipeline.build_image_asset", side_effect=lambda path, _: _image_asset(Path(path))):
                    ppt_pipeline.assign_images(
                        plan=plan,
                        images=[],
                        run_context=run_context,
                        api_key="",
                        base_url="",
                        model="",
                        language="zh-CN",
                        paper_context="",
                        image_max_regen=1,
                        divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                    )

        module_a = next(mod for mod in plan["modules"] if mod["module_code"] == "A")
        module_c = next(mod for mod in plan["modules"] if mod["module_code"] == "C")
        slide_a = module_a["slides"][0]
        slide_c = module_c["slides"][0]

        self.assertTrue(mocked_canvas.called)
        self.assertTrue(slide_a["use_image"])
        self.assertEqual(slide_a["image_path"], str(canvas_path_a))
        self.assertEqual(slide_a["image_policy_reason"], "")
        self.assertTrue(slide_c["use_image"])
        self.assertEqual(slide_c["image_path"], str(canvas_path_c))
        self.assertEqual(plan["image_policy_report"]["downgraded_for_shortage"], [])

    def test_assign_images_generates_canvas_when_only_high_fragment_main_crops_are_available(self):
        risky_path = self.out / "risky_main.png"
        canvas_path = self.out / "safe_canvas.png"
        PILImage.new("RGB", (425, 780), color=(240, 240, 240)).save(risky_path)
        PILImage.new("RGB", (64, 64), color=(210, 235, 250)).save(canvas_path)
        risky_asset = ppt_pipeline.ImageAsset(
            path=risky_path,
            tokens=["analysis", "experiment"],
            caption="Rendered figure region from page 9",
            ocr_text="",
            figure_type="experiment_figure",
            source_paper="curator.pdf",
            source_section="Experiments",
            figure_id="figure 9",
            keywords=["analysis", "experiment"],
            embedding=[0.1, 0.2],
            source_kind="paper_pdf_extract",
            quality_score=0.28,
            metadata_confidence=0.74,
            page_num=9,
            extraction_method="rendered_main_crop",
            debug_info={"fragment_risk": 0.48, "text_fragment_score": 0.18, "diagram_like_score": 0.9, "table_like_score": 0.2},
        )
        plan = {
            "modules": [
                {
                    "module_code": "C",
                    "module_title": "Experiments",
                    "divider_message": "Evidence",
                    "slides": [
                        {
                            "slide_ref": "C-1",
                            "title": "Experiment slide",
                            "core_message": "Key result",
                            "bullets": ["c1"],
                            "use_image": True,
                        }
                    ],
                },
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            with patch("ppt_pipeline.generate_canvas_figures", return_value=[canvas_path]) as mocked_canvas:
                with patch("ppt_pipeline.build_image_asset", side_effect=lambda path, _: _image_asset(Path(path))):
                    ppt_pipeline.assign_images(
                        plan=plan,
                        images=[risky_asset],
                        run_context=run_context,
                        api_key="",
                        base_url="",
                        model="",
                        language="zh-CN",
                        paper_context="",
                        image_max_regen=1,
                        divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                    )

        slide_c = plan["modules"][0]["slides"][0]
        self.assertTrue(mocked_canvas.called)
        self.assertEqual(slide_c["image_path"], str(canvas_path))

    def test_assign_images_empty_pool_uses_canvas_before_weak_match_downgrade(self):
        canvas_path = self.out / "canvas_only.png"
        PILImage.new("RGB", (64, 64), color=(210, 240, 250)).save(canvas_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            with patch("ppt_pipeline.generate_canvas_figures", return_value=[canvas_path]) as mocked_canvas:
                with patch("ppt_pipeline.build_image_asset", side_effect=lambda path, _: _image_asset(Path(path))):
                    ppt_pipeline.assign_images(
                        plan=plan,
                        images=[],
                        run_context=run_context,
                        api_key="",
                        base_url="",
                        model="",
                        language="zh-CN",
                        paper_context="",
                        image_max_regen=1,
                        divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                    )

        slide = plan["modules"][0]["slides"][0]
        self.assertTrue(mocked_canvas.called)
        self.assertTrue(slide["use_image"])
        self.assertEqual(slide["image_path"], str(canvas_path))
        self.assertEqual(slide["image_policy_reason"], "")
        self.assertEqual(plan["image_policy_report"]["downgraded_for_weak_match"], [])

    def test_assign_images_fallback_assets_do_not_mutate_caller_image_pool(self):
        canvas_path = self.out / "canvas_only.png"
        PILImage.new("RGB", (64, 64), color=(210, 240, 250)).save(canvas_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        shared_images = []
        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            with patch("ppt_pipeline.generate_canvas_figures", return_value=[canvas_path]):
                with patch("ppt_pipeline.build_image_asset", side_effect=lambda path, _: _image_asset(Path(path))):
                    ppt_pipeline.assign_images(
                        plan=plan,
                        images=shared_images,
                        run_context=run_context,
                        api_key="",
                        base_url="",
                        model="",
                        language="zh-CN",
                        paper_context="",
                        image_max_regen=1,
                        divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                    )

        self.assertEqual(shared_images, [])

    def test_assign_images_uses_canvas_fallback_for_weak_match_before_downgrade(self):
        real_path = self.out / "real_mismatch.png"
        canvas_path = self.out / "canvas_match.png"
        PILImage.new("RGB", (64, 64), color=(200, 220, 240)).save(real_path)
        PILImage.new("RGB", (64, 64), color=(180, 230, 250)).save(canvas_path)
        plan = {
            "modules": [
                {
                    "module_code": "B",
                    "module_title": "Method",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "B-1",
                            "title": "Dual-index architecture",
                            "core_message": "Shared clustering tree with query routing.",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        def fake_asset(path: Path, _papers_index):
            asset = _image_asset(Path(path))
            if Path(path).name == "canvas_match.png":
                asset.figure_type = "system_architecture"
                asset.caption = "Dual-index architecture overview"
                asset.keywords = ["dual", "index", "architecture", "shared", "tree"]
                asset.embedding = ppt_pipeline.text_to_embedding("dual index architecture shared tree")
            else:
                asset.figure_type = "experiment_figure"
                asset.caption = "Latency benchmark"
                asset.keywords = ["latency", "benchmark"]
                asset.embedding = ppt_pipeline.text_to_embedding("latency benchmark")
            return asset

        def fake_score(_embedding, _tokens, query_text_lower, _desired_types, asset):
            name = Path(asset.path).name
            if "dual-index architecture" in query_text_lower.lower():
                return 0.82 if name == "canvas_match.png" else 0.12
            return 0.1

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.45):
            with patch("ppt_pipeline.generate_canvas_figures", return_value=[canvas_path]):
                with patch("ppt_pipeline.generate_images_with_quality_loop", return_value=[]):
                    with patch("ppt_pipeline.build_image_asset", side_effect=fake_asset):
                        with patch("ppt_pipeline.score_image_asset", side_effect=fake_score):
                            ppt_pipeline.assign_images(
                                plan=plan,
                                images=[fake_asset(real_path, [])],
                                run_context=run_context,
                                api_key="",
                                base_url="",
                                model="",
                                language="zh-CN",
                                paper_context="",
                                image_max_regen=1,
                                divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                            )

        slide = plan["modules"][0]["slides"][0]
        self.assertTrue(slide["use_image"])
        self.assertEqual(Path(slide["image_path"]).name, "canvas_match.png")
        self.assertEqual(slide["image_policy_reason"], "")
        self.assertEqual(plan["image_policy_report"]["downgraded_for_weak_match"], [])

    def test_assign_images_records_weak_match_downgrade_reason(self):
        image_path = self.out / "real.png"
        PILImage.new("RGB", (64, 64), color=(200, 220, 240)).save(image_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                            "image_caption": "old caption",
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 1.0):
            with patch("ppt_pipeline.generate_canvas_figures", return_value=[]):
                with patch("ppt_pipeline.generate_images_with_quality_loop", return_value=[]):
                    ppt_pipeline.assign_images(
                        plan=plan,
                        images=[_image_asset(image_path)],
                        run_context=run_context,
                        api_key="",
                        base_url="",
                        model="",
                        language="zh-CN",
                        paper_context="",
                        image_max_regen=1,
                        divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                    )

        slide = plan["modules"][0]["slides"][0]
        self.assertFalse(slide["use_image"])
        self.assertTrue(slide["image_policy_downgraded"])
        self.assertEqual(slide["image_policy_reason"], "weak_match")
        self.assertEqual(slide["image_caption"], "")
        self.assertEqual(plan["image_policy_report"]["downgraded_for_weak_match"], ["A-1"])

    def test_polish_plan_content_localizes_terms_and_compresses_module_b_data_structure(self):
        plan = {
            "modules": [
                {
                    "module_code": "B",
                    "slides": [
                        {
                            "title": "partition-based dual index",
                            "core_message": "The cost becomes prohibitive under low selectivity.",
                            "innovation_detail": "Use partition-based routing.",
                            "experiment_conclusion": "N/A",
                            "data_structure_explanation": "??????????????????????????????????????????????????????split_dim?split_val?left_child?right_child?label_bitmap?posting_lists?",
                            "bullets": ["partition-based routing avoids prohibitive graph expansion"],
                            "use_image": False,
                        }
                    ],
                }
            ]
        }

        polished = ppt_pipeline.polish_plan_content(plan, "zh-CN")
        slide = polished["modules"][0]["slides"][0]

        self.assertNotIn("prohibitive", slide["core_message"].lower())
        self.assertNotIn("partition-based", slide["title"].lower())
        self.assertIn("代价过高", slide["core_message"])
        self.assertIn("分区式", slide["title"])
        self.assertNotIn("?", slide["core_message"])
        self.assertNotIn("?", slide["title"])
        self.assertLessEqual(len(slide["data_structure_explanation"]), 130)
        self.assertNotIn("split_dim", slide["data_structure_explanation"])

    def test_canvas_spec_uses_utf8_chinese_labels_without_mojibake(self):
        import canvas_draw

        spec = canvas_draw.build_canvas_spec(
            {
                "module_code": "B",
                "module_title": "方法",
                "title": "分区式双索引",
                "core_message": "用图解释关键机制",
                "bullets": [],
                "image_part_mapping": [],
                "image_query": [],
            },
            "zh-CN",
        )

        self.assertEqual(spec["left_points"][0], "关键证据")
        self.assertEqual(spec["right_cards"], ["输入线索", "机制变化", "结论要点"])
        self.assertNotIn("?", "".join(spec["left_points"] + spec["right_cards"]))

    def test_summarize_plan_for_eval_includes_weak_match_deck_level_context(self):
        plan = {
            "deck_subtitle": "test",
            "image_policy_report": {
                "real_images_available": 1,
                "total_content_slides": 1,
                "required_image_slides_after_policy": 1,
                "text_only_content_slides_after_policy": 0,
                "real_image_budget_constrained": False,
                "downgraded_for_shortage": [],
                "downgraded_for_weak_match": ["A-1"],
                "divider_image_assignments": [
                    {
                        "module_code": "A",
                        "divider_image_asset": "divider_a.png",
                        "has_divider_image": True,
                        "reused_from_content": False,
                        "reuse_reason": "",
                        "quality_compromised_to_avoid_reuse": True,
                        "selected_score": 0.21,
                        "best_unused_score": 0.21,
                        "best_overall_score": 0.38,
                    }
                ],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "slides": [
                        {
                            "title": "Slide A",
                            "core_message": "Context",
                            "use_image": False,
                            "image_policy_reason": "weak_match",
                            "bullets": ["b1"],
                            "image_part_mapping": [],
                        }
                    ],
                }
            ],
        }

        summary = ppt_review.summarize_plan_for_eval(
            plan=plan,
            estimate_layout_risk_func=lambda _: [],
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
        )

        self.assertIn("downgraded_for_weak_match=['A-1']", summary)
        self.assertIn("image_policy_reason=weak_match", summary)
        self.assertIn("real_image_budget_constrained=False", summary)
        self.assertIn("'quality_compromised_to_avoid_reuse': True", summary)
        self.assertIn("'best_overall_score': 0.38", summary)

    def test_assign_images_reports_real_image_budget_constraint(self):
        image_path = self.out / "budget.png"
        PILImage.new("RGB", (64, 64), color=(180, 210, 235)).save(image_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": False,
                        },
                        {
                            "slide_ref": "A-2",
                            "title": "Evidence slide",
                            "core_message": "Evidence",
                            "bullets": ["b2"],
                            "use_image": True,
                            "image_caption": "Figure 12 shows the evidence.",
                        },
                        {
                            "slide_ref": "A-3",
                            "title": "Conclusion slide",
                            "core_message": "Conclusion",
                            "bullets": ["b3"],
                            "use_image": False,
                        },
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        asset = _image_asset(image_path)
        asset.figure_id = "figure 6"
        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            ppt_pipeline.assign_images(
                plan=plan,
                images=[asset],
                run_context=run_context,
                api_key="",
                base_url="",
                model="",
                language="zh-CN",
                paper_context="",
                image_max_regen=1,
                divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
            )

        report = plan["image_policy_report"]
        self.assertEqual(report["total_content_slides"], 3)
        self.assertEqual(report["text_only_content_slides_after_policy"], 2)
        self.assertTrue(report["real_image_budget_constrained"])
        self.assertEqual(plan["modules"][0]["slides"][1]["image_caption"], "Figure 6 shows the evidence.")

    def test_summarize_plan_for_eval_includes_real_image_budget_constraint(self):
        plan = {
            "deck_subtitle": "test",
            "image_policy_report": {
                "real_images_available": 1,
                "total_content_slides": 3,
                "required_image_slides_after_policy": 1,
                "text_only_content_slides_after_policy": 2,
                "real_image_budget_constrained": True,
                "downgraded_for_shortage": [],
                "downgraded_for_weak_match": [],
                "divider_image_assignments": [],
                "divider_content_duplicate_assets": [],
            },
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "slides": [
                        {
                            "title": "Slide A",
                            "core_message": "Context",
                            "use_image": False,
                            "image_policy_reason": "",
                            "bullets": ["b1"],
                            "image_part_mapping": [],
                        }
                    ],
                }
            ],
        }

        summary = ppt_review.summarize_plan_for_eval(
            plan=plan,
            estimate_layout_risk_func=lambda _: [],
            parse_bool_flag_func=ppt_pipeline.parse_bool_flag,
        )

        self.assertIn("total_content_slides=3", summary)
        self.assertIn("text_only_content_slides_after_policy=2", summary)
        self.assertIn("real_image_budget_constrained=True", summary)

    def test_assign_images_reports_divider_image_assignment(self):
        image_path = self.out / "divider.png"
        PILImage.new("RGB", (64, 64), color=(180, 210, 235)).save(image_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        ppt_pipeline.assign_images(
            plan=plan,
            images=[_image_asset(image_path)],
            run_context=run_context,
            api_key="",
            base_url="",
            model="",
            language="zh-CN",
            paper_context="",
            image_max_regen=1,
            divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
        )

        report = plan["image_policy_report"]
        self.assertEqual(
            report["divider_image_assignments"],
            [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_image_asset": "divider.png",
                    "has_divider_image": True,
                    "reused_from_content": False,
                    "reuse_reason": "",
                    "selected_score": report["divider_image_assignments"][0]["selected_score"],
                    "best_unused_score": report["divider_image_assignments"][0]["best_unused_score"],
                    "best_overall_score": report["divider_image_assignments"][0]["best_overall_score"],
                    "quality_compromised_to_avoid_reuse": False,
                }
            ],
        )
        self.assertEqual(report["divider_content_duplicate_assets"], [])

    def test_assign_images_prefers_unique_divider_image_when_available(self):
        divider_path = self.out / "divider_unique.png"
        content_path = self.out / "content_unique.png"
        PILImage.new("RGB", (64, 64), color=(170, 205, 230)).save(divider_path)
        PILImage.new("RGB", (64, 64), color=(180, 215, 240)).save(content_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            ppt_pipeline.assign_images(
                plan=plan,
                images=[_image_asset(divider_path), _image_asset(content_path)],
                run_context=run_context,
                api_key="",
                base_url="",
                model="",
                language="zh-CN",
                paper_context="",
                image_max_regen=1,
                divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
            )

        report = plan["image_policy_report"]
        slide = plan["modules"][0]["slides"][0]
        self.assertNotEqual(Path(slide["image_path"]).name, report["divider_image_assignments"][0]["divider_image_asset"])
        self.assertFalse(report["divider_image_assignments"][0]["reused_from_content"])
        self.assertEqual(report["divider_image_assignments"][0]["reuse_reason"], "")
        self.assertEqual(report["divider_content_duplicate_assets"], [])
        self.assertIn("quality_compromised_to_avoid_reuse", report["divider_image_assignments"][0])

    def test_assign_images_allows_divider_reuse_when_quality_gap_is_large(self):
        divider_path = self.out / "divider_best.png"
        content_path = self.out / "content_slide.png"
        PILImage.new("RGB", (64, 64), color=(160, 200, 230)).save(divider_path)
        PILImage.new("RGB", (64, 64), color=(190, 220, 245)).save(content_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        def fake_score(_embedding, _tokens, query_text_lower, _desired_types, asset):
            name = Path(asset.path).name
            if "background slide" in query_text_lower:
                return 0.9 if name == "content_slide.png" else 0.2
            return 0.95 if name == "content_slide.png" else 0.2

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            with patch("ppt_pipeline.score_image_asset", side_effect=fake_score):
                ppt_pipeline.assign_images(
                    plan=plan,
                    images=[_image_asset(divider_path), _image_asset(content_path)],
                    run_context=run_context,
                    api_key="",
                    base_url="",
                    model="",
                    language="zh-CN",
                    paper_context="",
                    image_max_regen=1,
                    divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
                )

        report = plan["image_policy_report"]
        self.assertEqual(report["divider_content_duplicate_assets"], ["content_slide.png"])
        self.assertTrue(report["divider_image_assignments"][0]["reused_from_content"])
        self.assertEqual(report["divider_image_assignments"][0]["reuse_reason"], "quality_gap")
        self.assertFalse(report["divider_image_assignments"][0]["quality_compromised_to_avoid_reuse"])

    def test_assign_images_threshold_can_disable_quality_gap_reuse(self):
        divider_path = self.out / "divider_best.png"
        content_path = self.out / "content_slide.png"
        PILImage.new("RGB", (64, 64), color=(160, 200, 230)).save(divider_path)
        PILImage.new("RGB", (64, 64), color=(190, 220, 245)).save(content_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        def fake_score(_embedding, _tokens, query_text_lower, _desired_types, asset):
            name = Path(asset.path).name
            if "background slide" in query_text_lower:
                return 0.9 if name == "content_slide.png" else 0.2
            return 0.95 if name == "content_slide.png" else 0.2

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            with patch("ppt_pipeline.score_image_asset", side_effect=fake_score):
                ppt_pipeline.assign_images(
                    plan=plan,
                    images=[_image_asset(divider_path), _image_asset(content_path)],
                    run_context=run_context,
                    api_key="",
                    base_url="",
                    model="",
                    language="zh-CN",
                    paper_context="",
                    image_max_regen=1,
                    divider_reuse_quality_gap_threshold=1.0,
                )

        report = plan["image_policy_report"]
        self.assertEqual(report["divider_content_duplicate_assets"], [])
        self.assertFalse(report["divider_image_assignments"][0]["reused_from_content"])
        self.assertTrue(report["divider_image_assignments"][0]["quality_compromised_to_avoid_reuse"])
        self.assertEqual(report["divider_image_assignments"][0]["reuse_reason"], "")

    def test_assign_images_reports_divider_content_duplicate_assets_when_unavoidable(self):
        image_path = self.out / "shared.png"
        PILImage.new("RGB", (64, 64), color=(170, 205, 230)).save(image_path)
        plan = {
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [
                        {
                            "slide_ref": "A-1",
                            "title": "Background slide",
                            "core_message": "Context",
                            "bullets": ["b1"],
                            "use_image": True,
                        }
                    ],
                }
            ]
        }
        run_context = SimpleNamespace(
            canvas_image_dir=self.out / "canvas",
            generated_image_dir=self.out / "generated",
            image_eval_dir=self.out / "image_eval",
        )
        for directory in [run_context.canvas_image_dir, run_context.generated_image_dir, run_context.image_eval_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.IMAGE_WEAK_MATCH_THRESHOLD", 0.0):
            ppt_pipeline.assign_images(
                plan=plan,
                images=[_image_asset(image_path)],
                run_context=run_context,
                api_key="",
                base_url="",
                model="",
                language="zh-CN",
                paper_context="",
                image_max_regen=1,
                divider_reuse_quality_gap_threshold=ppt_pipeline.DIVIDER_REUSE_QUALITY_GAP_THRESHOLD,
            )

        report = plan["image_policy_report"]
        self.assertEqual(report["divider_content_duplicate_assets"], ["shared.png"])
        self.assertTrue(report["divider_image_assignments"][0]["reused_from_content"])
        self.assertEqual(report["divider_image_assignments"][0]["reuse_reason"], "pool_exhausted")
        self.assertFalse(report["divider_image_assignments"][0]["quality_compromised_to_avoid_reuse"])

    def test_render_only_entry_delegates_to_pipeline_renderer(self):
        plan_path = self.out / "plan.json"
        output_path = ppt_pipeline.DEFAULT_ARTIFACT_ROOT / "render_only" / "deck.pptx"
        plan = {"deck_subtitle": "测试汇报", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch("ppt_agent.render_ppt") as mocked_render:
            with patch.object(
                sys,
                "argv",
                ["ppt_agent.py", "--plan-json", str(plan_path), "--output", "deck.pptx", "--title", "Render Test"],
            ):
                ppt_agent.main()

        mocked_render.assert_called_once()
        args, called_plan, called_output = mocked_render.call_args[0]
        self.assertEqual(called_plan, plan)
        self.assertEqual(called_output, output_path.resolve())
        self.assertEqual(args.title, "Render Test")
        self.assertEqual(args.image_cache_dir, output_path.resolve().parent / ".image_cache")

    def test_render_only_entry_normalizes_output_suffix_and_writes_ppt(self):
        plan_path = self.out / "plan.json"
        expected_output = ppt_pipeline.DEFAULT_ARTIFACT_ROOT / "render_only" / "render_only_deck.pptx"
        if expected_output.exists():
            expected_output.unlink()
        plan = {"deck_subtitle": "测试汇报", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch.object(
            sys,
            "argv",
            ["ppt_agent.py", "--plan-json", str(plan_path), "--output", "render_only_deck", "--title", "Render Test"],
        ):
            ppt_agent.main()

        self.assertTrue(expected_output.exists())

    def test_render_only_entry_rejects_output_outside_artifacts(self):
        plan_path = self.out / "plan.json"
        output_path = AGENT1_DIR.parent / "outside_artifacts_render_only.pptx"
        if output_path.exists():
            output_path.unlink()
        plan = {"deck_subtitle": "????", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch.object(
            sys,
            "argv",
            ["ppt_agent.py", "--plan-json", str(plan_path), "--output", str(output_path), "--title", "Render Test"],
        ):
            with self.assertRaisesRegex(ValueError, "must stay under artifacts"):
                ppt_agent.main()

    def test_render_only_entry_rejects_output_prefix_collision_outside_artifacts(self):
        plan_path = self.out / "plan_prefix_collision.json"
        output_path = AGENT1_DIR / "artifacts_bad" / "collision_deck.pptx"
        plan = {"deck_subtitle": "test", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch.object(
            sys,
            "argv",
            ["ppt_agent.py", "--plan-json", str(plan_path), "--output", str(output_path), "--title", "Render Test"],
        ):
            with self.assertRaisesRegex(ValueError, "must stay under artifacts"):
                ppt_agent.main()

    def test_render_only_entry_normalizes_relative_image_cache_dir_into_artifacts(self):
        plan_path = self.out / "plan_cache_dir.json"
        plan = {"deck_subtitle": "test", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        expected_cache_dir = (ppt_pipeline.DEFAULT_ARTIFACT_ROOT / "cache_dir").resolve()

        with patch("ppt_agent.render_ppt") as mocked_render:
            with patch.object(
                sys,
                "argv",
                [
                    "ppt_agent.py",
                    "--plan-json",
                    str(plan_path),
                    "--output",
                    "cache_dir_deck.pptx",
                    "--image-cache-dir",
                    "cache_dir",
                ],
            ):
                ppt_agent.main()

        args, _called_plan, called_output = mocked_render.call_args[0]
        self.assertEqual(called_output, (ppt_pipeline.DEFAULT_ARTIFACT_ROOT / "render_only" / "cache_dir_deck.pptx").resolve())
        self.assertEqual(args.image_cache_dir, expected_cache_dir)
        self.assertTrue(expected_cache_dir.exists())

    def test_render_only_entry_rejects_invalid_cache_dir_without_creating_output_dir(self):
        plan_path = self.out / "plan_invalid_cache_dir.json"
        plan = {"deck_subtitle": "test", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        output_dir = (self.out / "render_only_invalid_cache_guard").resolve()
        invalid_cache_dir = AGENT1_DIR.parent / "outside_artifacts_cache"

        with patch.object(
            sys,
            "argv",
            [
                "ppt_agent.py",
                "--plan-json",
                str(plan_path),
                "--output",
                str(output_dir / "deck.pptx"),
                "--image-cache-dir",
                str(invalid_cache_dir),
            ],
        ):
            with self.assertRaisesRegex(ValueError, "must stay under artifacts"):
                ppt_agent.main()

        self.assertFalse(output_dir.exists())

    def test_render_only_entry_rejects_invalid_plan_shape(self):
        plan_path = self.out / "bad_plan.json"
        plan_path.write_text(json.dumps(["not", "a", "dict"], ensure_ascii=False), encoding="utf-8")

        with patch.object(sys, "argv", ["ppt_agent.py", "--plan-json", str(plan_path)]):
            with self.assertRaisesRegex(ValueError, "top-level object"):
                ppt_agent.main()

    def test_render_only_entry_rejects_invalid_module_slide_shape(self):
        plan_path = self.out / "bad_nested_plan.json"
        plan = {"deck_subtitle": "测试汇报", "modules": [{"module_code": "A", "slides": "not-a-list"}]}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch.object(sys, "argv", ["ppt_agent.py", "--plan-json", str(plan_path)]):
            with self.assertRaisesRegex(ValueError, "module #1 must contain a list field: slides"):
                ppt_agent.main()

    def test_main_skip_review_marks_run_as_unreviewed(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root = self.out / "artifacts"

        normalized_plan = {
            "deck_subtitle": "测试汇报",
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [],
                }
            ],
        }

        def fake_render(_args, _plan, output_path):
            prs = Presentation()
            prs.slides.add_slide(prs.slide_layouts[6])
            prs.save(str(output_path))

        with patch("ppt_pipeline.choose_provider", return_value="kimi"), \
            patch("ppt_pipeline.get_api_key", return_value="cli-key"), \
            patch("ppt_pipeline.fetch_available_models", return_value=[]), \
            patch("ppt_pipeline.choose_model", return_value="kimi-k2.5"), \
            patch("ppt_pipeline.ensure_model_access", return_value="kimi-k2.5"), \
            patch("ppt_pipeline.choose_kimi_thinking_mode", return_value=False), \
            patch("ppt_pipeline.read_paper", return_value="paper body"), \
            patch("ppt_pipeline.discover_reference_ppts", return_value=[]), \
            patch("ppt_pipeline.collect_candidate_images", return_value=([], "local")), \
            patch("ppt_pipeline.filter_images_for_current_papers", return_value=([], 0)), \
            patch("ppt_pipeline.write_local_image_index"), \
            patch("ppt_pipeline.build_plan_with_llm", return_value={"modules": []}), \
            patch("ppt_pipeline.ppt_repair.normalize_plan", return_value=normalized_plan), \
            patch("ppt_pipeline.polish_plan_content", side_effect=lambda plan, _language: plan), \
            patch("ppt_pipeline.assign_images"), \
            patch("ppt_pipeline.render_ppt", side_effect=fake_render), \
            patch("ppt_pipeline.append_run_log"):
            with patch.object(
                sys,
                "argv",
                [
                    "ppt_pipeline.py",
                    "--paper",
                    str(paper_path),
                    "--output",
                    "skip_review_deck",
                    "--artifact-root",
                    str(artifact_root),
                    "--skip-review",
                ],
            ):
                ppt_pipeline.main()

        run_dirs = [p for p in (artifact_root / "runs").iterdir() if p.is_dir()]
        self.assertEqual(len(run_dirs), 1)
        run_dir = run_dirs[0]
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        eval_payload = json.loads((run_dir / "eval" / "eval_attempt1.json").read_text(encoding="utf-8"))

        self.assertEqual(manifest["status"], "completed_skip_review")
        self.assertFalse(manifest["result"]["passed"])
        self.assertTrue(manifest["result"]["review_skipped"])
        self.assertFalse(eval_payload["passed"])
        self.assertTrue(eval_payload["review_skipped"])
        self.assertEqual(eval_payload["summary"], "Review skipped by --skip-review.")

    def test_main_rejects_invalid_divider_reuse_threshold(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root = self.out / "artifacts_invalid_threshold"

        with patch.object(
            sys,
            "argv",
            [
                "ppt_pipeline.py",
                "--paper",
                str(paper_path),
                "--artifact-root",
                str(artifact_root),
                "--divider-reuse-quality-gap-threshold",
                "1.5",
            ],
        ):
            with self.assertRaisesRegex(ValueError, "must be in \\[0, 1\\]"):
                ppt_pipeline.main()

        self.assertFalse((artifact_root / "runs").exists())

    def test_main_rejects_artifact_root_outside_artifacts_before_provider_selection(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root = AGENT1_DIR.parent / "outside_artifacts_root"

        with patch("ppt_pipeline.choose_provider", side_effect=AssertionError("choose_provider should not be called")) as mocked_choose_provider:
            with patch.object(
                sys,
                "argv",
                [
                    "ppt_pipeline.py",
                    "--paper",
                    str(paper_path),
                    "--artifact-root",
                    str(artifact_root),
                ],
            ):
                with self.assertRaisesRegex(ValueError, "All outputs must stay under artifacts"):
                    ppt_pipeline.main()

        mocked_choose_provider.assert_not_called()

    def test_main_normalizes_relative_artifact_root_into_artifacts(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root_arg = Path("ppt_agent") / "artifacts" / "test_tmp" / self._testMethodName / "relative_smoke_root"
        expected_root = (AGENT1_DIR.parent / artifact_root_arg).resolve()
        if expected_root.exists():
            shutil.rmtree(expected_root)

        normalized_plan = {"deck_subtitle": "????", "modules": []}

        def fake_render(_args, _plan, output_path):
            prs = Presentation()
            prs.slides.add_slide(prs.slide_layouts[6])
            prs.save(str(output_path))

        with ExitStack() as stack:
            stack.enter_context(patch("ppt_pipeline.choose_provider", return_value="kimi"))
            stack.enter_context(patch("ppt_pipeline.get_api_key", return_value="cli-key"))
            stack.enter_context(patch("ppt_pipeline.fetch_available_models", return_value=[]))
            stack.enter_context(patch("ppt_pipeline.choose_model", return_value="kimi-k2.5"))
            stack.enter_context(patch("ppt_pipeline.ensure_model_access", return_value="kimi-k2.5"))
            stack.enter_context(patch("ppt_pipeline.choose_kimi_thinking_mode", return_value=False))
            stack.enter_context(patch("ppt_pipeline.read_paper", return_value="paper body"))
            stack.enter_context(patch("ppt_pipeline.discover_reference_ppts", return_value=[]))
            stack.enter_context(patch("ppt_pipeline.collect_candidate_images", return_value=([], "local")))
            stack.enter_context(patch("ppt_pipeline.filter_images_for_current_papers", return_value=([], 0)))
            stack.enter_context(patch("ppt_pipeline.write_local_image_index"))
            stack.enter_context(patch("ppt_pipeline.build_plan_with_llm", return_value={"modules": []}))
            stack.enter_context(patch("ppt_pipeline.ppt_repair.normalize_plan", return_value=normalized_plan))
            stack.enter_context(patch("ppt_pipeline.polish_plan_content", side_effect=lambda plan, _language: plan))
            stack.enter_context(patch("ppt_pipeline.assign_images"))
            stack.enter_context(patch("ppt_pipeline.render_ppt", side_effect=fake_render))
            stack.enter_context(patch("ppt_pipeline.append_run_log"))
            stack.enter_context(patch("ppt_review.summarize_plan_for_eval", return_value="plan summary"))
            stack.enter_context(patch("ppt_review.summarize_rendered_ppt_for_review", return_value="render summary"))
            stack.enter_context(patch("ppt_review.evaluate_plan_review", return_value={"passed": True, "score": 90, "issues": [], "suggestions": [], "summary": "ok"}))
            stack.enter_context(patch("ppt_review.evaluate_render_review", return_value={"passed": True, "score": 90, "issues": [], "suggestions": [], "summary": "ok"}))
            stack.enter_context(patch("ppt_review.evaluate_hard_rule_review", return_value={"passed": True, "score": 90, "issues": [], "suggestions": [], "summary": "ok"}))
            with patch.object(
                sys,
                "argv",
                [
                    "ppt_pipeline.py",
                    "--paper",
                    str(paper_path),
                    "--artifact-root",
                    str(artifact_root_arg),
                ],
            ):
                ppt_pipeline.main()

        self.assertTrue((expected_root / "runs").exists())

    def test_main_rejects_invalid_total_slides_without_creating_run_dir(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root = self.out / "artifacts_invalid_total_slides"

        with patch.object(
            sys,
            "argv",
            [
                "ppt_pipeline.py",
                "--paper",
                str(paper_path),
                "--artifact-root",
                str(artifact_root),
                "--total-slides",
                "26",
            ],
        ):
            with self.assertRaisesRegex(ValueError, "--total-slides must be >= 27"):
                ppt_pipeline.main()

        self.assertFalse((artifact_root / "runs").exists())

    def test_main_persists_divider_reuse_threshold_to_manifest(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root = self.out / "artifacts_threshold"

        normalized_plan = {
            "deck_subtitle": "测试汇报",
            "modules": [
                {
                    "module_code": "A",
                    "module_title": "Background",
                    "divider_message": "Context",
                    "slides": [],
                }
            ],
        }

        def fake_render(_args, _plan, output_path):
            prs = Presentation()
            prs.slides.add_slide(prs.slide_layouts[6])
            prs.save(str(output_path))

        with patch("ppt_pipeline.choose_provider", return_value="kimi"), \
            patch("ppt_pipeline.get_api_key", return_value="cli-key"), \
            patch("ppt_pipeline.fetch_available_models", return_value=[]), \
            patch("ppt_pipeline.choose_model", return_value="kimi-k2.5"), \
            patch("ppt_pipeline.ensure_model_access", return_value="kimi-k2.5"), \
            patch("ppt_pipeline.choose_kimi_thinking_mode", return_value=False), \
            patch("ppt_pipeline.read_paper", return_value="paper body"), \
            patch("ppt_pipeline.discover_reference_ppts", return_value=[]), \
            patch("ppt_pipeline.collect_candidate_images", return_value=([], "local")), \
            patch("ppt_pipeline.filter_images_for_current_papers", return_value=([], 0)), \
            patch("ppt_pipeline.write_local_image_index"), \
            patch("ppt_pipeline.build_plan_with_llm", return_value={"modules": []}), \
            patch("ppt_pipeline.ppt_repair.normalize_plan", return_value=normalized_plan), \
            patch("ppt_pipeline.polish_plan_content", side_effect=lambda plan, _language: plan), \
            patch("ppt_pipeline.assign_images"), \
            patch("ppt_pipeline.render_ppt", side_effect=fake_render), \
            patch("ppt_pipeline.append_run_log"):
            with patch.object(
                sys,
                "argv",
                [
                    "ppt_pipeline.py",
                    "--paper",
                    str(paper_path),
                    "--output",
                    "threshold_manifest_deck",
                    "--artifact-root",
                    str(artifact_root),
                    "--skip-review",
                    "--divider-reuse-quality-gap-threshold",
                    "0.33",
                ],
            ):
                ppt_pipeline.main()

        run_dirs = [p for p in (artifact_root / "runs").iterdir() if p.is_dir()]
        self.assertEqual(len(run_dirs), 1)
        manifest = json.loads((run_dirs[0] / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["runtime"]["divider_reuse_quality_gap_threshold"], 0.33)

    def test_main_rejects_explicit_existing_run_id(self):
        paper_path = self.out / "paper.pdf"
        paper_path.write_text("placeholder", encoding="utf-8")
        artifact_root = self.out / "artifacts_existing_run"
        existing_run_dir = artifact_root / "runs" / "fixed-run-id"
        existing_run_dir.mkdir(parents=True, exist_ok=True)

        with patch("ppt_pipeline.choose_provider", return_value="kimi"), \
            patch("ppt_pipeline.get_api_key", return_value="cli-key"), \
            patch("ppt_pipeline.fetch_available_models", return_value=[]), \
            patch("ppt_pipeline.choose_model", return_value="kimi-k2.5"), \
            patch("ppt_pipeline.ensure_model_access", return_value="kimi-k2.5"), \
            patch("ppt_pipeline.choose_kimi_thinking_mode", return_value=False), \
            patch("ppt_pipeline.read_paper", return_value="paper body"), \
            patch("ppt_pipeline.discover_reference_ppts", return_value=[]), \
            patch("ppt_pipeline.collect_candidate_images", return_value=([], "local")), \
            patch("ppt_pipeline.filter_images_for_current_papers", return_value=([], 0)), \
            patch("ppt_pipeline.write_local_image_index"), \
            patch("ppt_pipeline.append_run_log"):
            with patch.object(
                sys,
                "argv",
                [
                    "ppt_pipeline.py",
                    "--paper",
                    str(paper_path),
                    "--artifact-root",
                    str(artifact_root),
                    "--run-id",
                    "fixed-run-id",
                ],
            ):
                with self.assertRaisesRegex(FileExistsError, "Run directory already exists"):
                    ppt_pipeline.main()


if __name__ == "__main__":
    unittest.main()




