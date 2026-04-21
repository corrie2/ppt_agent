import io
import os
import shutil
import sys
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image as PILImage

from ppt_pipeline import (
    ImageAsset,
    PaperDoc,
    extract_images_from_papers,
    extract_images_from_ppts,
    collect_images,
    fetch_wikimedia_images,
    filter_images_for_current_papers,
    score_image_asset,
)


TEST_TMP_ROOT = Path(__file__).resolve().parent / "artifacts" / "test_tmp"
TEST_TMP_ROOT.mkdir(parents=True, exist_ok=True)


class _FakeResponse:
    def __init__(self, json_data=None, content_bytes: bytes = b""):
        self._json_data = json_data
        self._content_bytes = content_bytes

    def raise_for_status(self):
        return None

    def json(self):
        return self._json_data

    def iter_content(self, chunk_size=8192):
        if self._content_bytes:
            yield self._content_bytes

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class WebImageFetchTests(unittest.TestCase):
    def setUp(self):
        self.out = TEST_TMP_ROOT / self._testMethodName
        shutil.rmtree(self.out, ignore_errors=True)
        self.out.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def _image_bytes(self, size, fmt="PNG", color=(20, 120, 200)):
        buf = io.BytesIO()
        img = PILImage.new("RGB", size, color)
        px = img.load()
        width, height = size
        for x in range(0, width, max(1, width // 6)):
            for y in range(height):
                px[x, y] = ((x * 13) % 255, (y * 7) % 255, (x + y) % 255)
        for y in range(0, height, max(1, height // 5)):
            for x in range(width):
                px[x, y] = ((x * 5) % 255, (y * 19) % 255, (x * y) % 255)
        img.save(buf, format=fmt)
        return buf.getvalue()

    def test_fetch_wikimedia_images_mocked(self):
        api_payload = {
            "query": {
                "pages": {
                    "1": {
                        "title": "File:Example.png",
                        "imageinfo": [{"url": "https://upload.wikimedia.org/example.png"}],
                    }
                }
            }
        }

        def fake_get(url, timeout=12, stream=False):
            if "w/api.php" in url:
                return _FakeResponse(json_data=api_payload)
            if "upload.wikimedia.org" in url:
                return _FakeResponse(content_bytes=self._image_bytes((420, 280), "PNG"))
            raise AssertionError(f"Unexpected URL: {url}")

        def fake_build_image_asset(path, papers_index):
            return ImageAsset(
                path=Path(path),
                tokens=[],
                caption="Example",
                ocr_text="",
                figure_type="unknown",
                source_paper="",
                source_section="",
                figure_id="",
                keywords=[],
                embedding=[],
                source_kind="web",
                quality_score=0.2,
            )

        with (
            patch("ppt_pipeline.requests.get", side_effect=fake_get),
            patch("ppt_pipeline.build_image_asset", side_effect=fake_build_image_asset),
        ):
            assets = fetch_wikimedia_images(["test_query"], self.out, max_images=1, timeout_sec=3)
            self.assertEqual(len(assets), 1)
            self.assertTrue(assets[0].path.exists())
            self.assertEqual(assets[0].path.suffix.lower(), ".png")

    def test_fetch_wikimedia_images_skips_unreadable_download(self):
        api_payload = {
            "query": {
                "pages": {
                    "1": {
                        "title": "File:Example.jpg",
                        "imageinfo": [{"url": "https://upload.wikimedia.org/example.jpg"}],
                    }
                }
            }
        }

        def fake_get(url, timeout=12, stream=False):
            if "w/api.php" in url:
                return _FakeResponse(json_data=api_payload)
            if "upload.wikimedia.org" in url:
                return _FakeResponse(content_bytes=b"<html>not an image</html>")
            raise AssertionError(f"Unexpected URL: {url}")

        with patch("ppt_pipeline.requests.get", side_effect=fake_get):
            assets = fetch_wikimedia_images(["test_query"], self.out, max_images=1, timeout_sec=3)
        self.assertEqual(assets, [])
        self.assertFalse(any(self.out.rglob("*.jpg")))

    def test_collect_images_skips_unreadable_local_file(self):
        valid_path = self.out / "valid.png"
        invalid_path = self.out / "invalid.jpg"
        valid_path.write_bytes(self._image_bytes((420, 280), "PNG"))
        invalid_path.write_bytes(b"<html>not an image</html>")
        built_paths = []

        def fake_build_image_asset(path, papers_index):
            built_paths.append(Path(path))
            return ImageAsset(
                path=Path(path),
                tokens=[],
                caption="Example",
                ocr_text="",
                figure_type="unknown",
                source_paper="",
                source_section="",
                figure_id="",
                keywords=[],
                embedding=[],
                source_kind="local_dir",
                quality_score=0.2,
            )

        with patch("ppt_pipeline.build_image_asset", side_effect=fake_build_image_asset):
            assets = collect_images(self.out, [])
        self.assertEqual([asset.path for asset in assets], [valid_path])
        self.assertEqual(built_paths, [valid_path])

    def test_fetch_wikimedia_images_live_optional(self):
        if os.getenv("RUN_LIVE_WEB_IMAGE_TEST", "0") != "1":
            self.skipTest("Set RUN_LIVE_WEB_IMAGE_TEST=1 to run live Wikimedia fetch test.")
        assets = fetch_wikimedia_images(["Wikimedia Commons"], self.out, max_images=1, timeout_sec=12)
        self.assertGreaterEqual(len(assets), 1, "Live fetch returned no images.")
        self.assertTrue(assets[0].path.exists())

    def test_extract_images_from_ppts(self):
        ppt_path = self.out / "sample_deck.pptx"
        with zipfile.ZipFile(ppt_path, "w") as zf:
            zf.writestr("[Content_Types].xml", "<Types></Types>")
            zf.writestr("ppt/media/image1.png", self._image_bytes((420, 280), "PNG"))
            zf.writestr("ppt/media/image2.jpg", self._image_bytes((60, 60), "JPEG"))
            zf.writestr("ppt/slides/slide1.xml", "<p:sld></p:sld>")
        extracted = extract_images_from_ppts([ppt_path], self.out / "extracted")
        self.assertEqual(len(extracted), 1)
        self.assertTrue(all(p.exists() for p in extracted))

    def test_extract_images_from_papers_mocked(self):
        pdf_path = self.out / "paper.pdf"
        pdf_path.write_bytes(b"%PDF-1.4")
        large_bytes = self._image_bytes((420, 280), "PNG")
        small_bytes = self._image_bytes((64, 64), "JPEG")

        class _FakeImage:
            def __init__(self, name, data):
                self.name = name
                self.data = data

        class _FakePage:
            def __init__(self, images):
                self.images = images

        class _FakeReader:
            def __init__(self, _path):
                self.pages = [
                    _FakePage([_FakeImage("img1.png", large_bytes)]),
                    _FakePage([_FakeImage("img2.jpg", small_bytes)]),
                ]

        with patch.dict(sys.modules, {"pypdf": SimpleNamespace(PdfReader=_FakeReader)}):
            extracted = extract_images_from_papers([pdf_path], self.out / "pdf_extracted")
        self.assertEqual(len(extracted), 1)
        self.assertTrue(all(p.exists() for p in extracted))

    def test_filter_unaligned_local_images_when_pdf_images_exist(self):
        papers = [PaperDoc(path=Path("curator.pdf"), text="paper text")]
        images = [
            ImageAsset(
                path=Path("paper_pdf.png"),
                tokens=[],
                caption="figure from current paper",
                ocr_text="",
                figure_type="experiment_figure",
                source_paper="curator.pdf",
                source_section="results",
                figure_id="figure 1",
                keywords=[],
                embedding=[],
                source_kind="paper_pdf_extract",
                quality_score=0.2,
            ),
            ImageAsset(
                path=Path("library_other.png"),
                tokens=[],
                caption="figure from another paper",
                ocr_text="",
                figure_type="experiment_figure",
                source_paper="other_paper.pdf",
                source_section="results",
                figure_id="figure 2",
                keywords=[],
                embedding=[],
                source_kind="local_dir",
                quality_score=0.3,
            ),
            ImageAsset(
                path=Path("library_curator.png"),
                tokens=[],
                caption="curator ablation figure",
                ocr_text="",
                figure_type="experiment_figure",
                source_paper="curator.pdf",
                source_section="results",
                figure_id="figure 3",
                keywords=[],
                embedding=[],
                source_kind="local_dir",
                quality_score=0.3,
            ),
        ]
        filtered, dropped = filter_images_for_current_papers(images, papers)
        self.assertEqual(dropped, 1)
        self.assertEqual(len(filtered), 2)
        self.assertTrue(all(img.source_paper != "other_paper.pdf" for img in filtered if img.source_kind == "local_dir"))

    def test_score_penalizes_local_images_without_source_or_figure_id_for_experiment_queries(self):
        query_embedding = [1.0, 0.0]
        query_tokens = {"accuracy", "ablation", "figure", "3"}
        query_text_lower = "experiment result figure 3 accuracy ablation"
        desired_types = ["experiment_figure", "table_screenshot"]
        local_unknown = ImageAsset(
            path=Path("local_unknown.png"),
            tokens=["accuracy", "ablation"],
            caption="accuracy ablation chart",
            ocr_text="",
            figure_type="experiment_figure",
            source_paper="",
            source_section="results",
            figure_id="",
            keywords=["accuracy", "ablation"],
            embedding=[1.0, 0.0],
            source_kind="local_dir",
            quality_score=0.2,
        )
        pdf_known = ImageAsset(
            path=Path("pdf_fig3.png"),
            tokens=["accuracy", "ablation"],
            caption="accuracy ablation chart",
            ocr_text="",
            figure_type="experiment_figure",
            source_paper="curator.pdf",
            source_section="results",
            figure_id="figure 3",
            keywords=["accuracy", "ablation"],
            embedding=[1.0, 0.0],
            source_kind="paper_pdf_extract",
            quality_score=0.2,
        )
        score_local = score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, local_unknown)
        score_pdf = score_image_asset(query_embedding, query_tokens, query_text_lower, desired_types, pdf_known)
        self.assertLess(score_local, score_pdf)


if __name__ == "__main__":
    unittest.main()

