import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ppt_agent import fetch_wikimedia_images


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
                return _FakeResponse(content_bytes=b"\x89PNG\r\n\x1a\nFAKEPNG")
            raise AssertionError(f"Unexpected URL: {url}")

        with tempfile.TemporaryDirectory() as td, patch("ppt_agent.requests.get", side_effect=fake_get):
            out = Path(td)
            assets = fetch_wikimedia_images(["test_query"], out, max_images=1, timeout_sec=3)
            self.assertEqual(len(assets), 1)
            self.assertTrue(assets[0].path.exists())
            self.assertEqual(assets[0].path.suffix.lower(), ".png")

    def test_fetch_wikimedia_images_live_optional(self):
        if os.getenv("RUN_LIVE_WEB_IMAGE_TEST", "0") != "1":
            self.skipTest("Set RUN_LIVE_WEB_IMAGE_TEST=1 to run live Wikimedia fetch test.")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            assets = fetch_wikimedia_images(["Wikimedia Commons"], out, max_images=1, timeout_sec=12)
            self.assertGreaterEqual(len(assets), 1, "Live fetch returned no images.")
            self.assertTrue(assets[0].path.exists())


if __name__ == "__main__":
    unittest.main()
