import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image as PILImage
from pptx import Presentation
from pptx.util import Inches


AGENT1_DIR = Path(__file__).resolve().parent
if str(AGENT1_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT1_DIR))

import ppt_agent  # noqa: E402
import ppt_pipeline  # noqa: E402
import ppt_repair  # noqa: E402
import ppt_review  # noqa: E402


TEST_TMP_ROOT = AGENT1_DIR / ".test_tmp"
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

    def test_summarize_plan_for_eval_includes_weak_match_deck_level_context(self):
        plan = {
            "deck_subtitle": "test",
            "image_policy_report": {
                "real_images_available": 1,
                "required_image_slides_after_policy": 1,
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
        self.assertIn("'quality_compromised_to_avoid_reuse': True", summary)
        self.assertIn("'best_overall_score': 0.38", summary)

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
        output_path = self.out / "deck.pptx"
        plan = {"deck_subtitle": "测试汇报", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch("ppt_agent.render_ppt") as mocked_render:
            with patch.object(
                sys,
                "argv",
                ["ppt_agent.py", "--plan-json", str(plan_path), "--output", str(output_path), "--title", "Render Test"],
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
        output_base = self.out / "render_only_deck"
        plan = {"deck_subtitle": "测试汇报", "modules": []}
        plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")

        with patch.object(
            sys,
            "argv",
            ["ppt_agent.py", "--plan-json", str(plan_path), "--output", str(output_base), "--title", "Render Test"],
        ):
            ppt_agent.main()

        self.assertTrue((self.out / "render_only_deck.pptx").exists())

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

