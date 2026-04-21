import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from pptx import Presentation
from pptx.util import Inches


AGENT1_DIR = Path(__file__).resolve().parent
if str(AGENT1_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT1_DIR))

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

    def test_get_api_key_prefers_cli_even_in_interactive_mode(self):
        with patch.dict(
            "os.environ",
            {"MOONSHOT_API_KEY": "env-key", "DEEPSEEK_API_KEY": "other-env"},
            clear=True,
        ):
            chosen = ppt_pipeline.get_api_key("cli-key", "kimi")
        self.assertEqual(chosen, "cli-key")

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


if __name__ == "__main__":
    unittest.main()
