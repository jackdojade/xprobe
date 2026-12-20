"""Tests for shared per-frame grayscale Mat and reference Sobel edge caching."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class ArEngineGrayCacheTests(unittest.TestCase):
    def test_node_ar_engine_gray_mat_and_sobel_cache_suite(self) -> None:
        script = Path(__file__).resolve().parent / "test_ar_engine_gray_cache.js"
        proc = subprocess.run(
            ["node", str(script)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node test suite failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["counts"]["matFromImageData"], 27)
        self.assertEqual(payload["counts"]["cvtColor"], 27)
        self.assertEqual(payload["counts"]["matClone"], 0)
        self.assertEqual(payload["counts"]["refSobel"], 4)
        self.assertEqual(payload["counts"]["liveMats"], 0)

    def test_viewer_ui_shares_frame_gray_and_clears_board_ref_cache(self) -> None:
        html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

        self.assertIn("ar.cvEngine.rgbaImageDataToGray(arState.cv, imgData)", html)
        self.assertIn("arState.pcbTracker.adoptGray(frameGray)", html)
        self.assertIn("deferAdopt: true", html)
        self.assertGreaterEqual(
            html.count("window.XprobeAR?.cvEngine?.clearBoardRefCache?.()"),
            5,
            "Expected clearBoardRefCache() calls on board clear, board switch, stopLiveAr, loadDataset, and clearDataset",
        )
        clear_ds_start = html.index("clearDataset: () => {")
        clear_ds_end = html.index("renderAll();", clear_ds_start)
        clear_ds_body = html[clear_ds_start:clear_ds_end]
        self.assertIn("window.XprobeAR?.cvEngine?.clearBoardRefCache?.();", clear_ds_body)
        self.assertIn("arResetTracker();", clear_ds_body)


if __name__ == "__main__":
    unittest.main()
