"""Tests for ordered copper polarity parsing, net isolation, and offscreen compositing."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class CopperPolarityTests(unittest.TestCase):
    def test_node_parser_and_net_voting_conformance(self) -> None:
        script = SOURCE_DIR / "tests" / "test_copper_polarity.js"
        proc = subprocess.run(
            ["node", str(script)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"test_copper_polarity.js failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("PASS: odb-negative-polarity", proc.stdout)
        self.assertIn("PASS: ipc2581-negative-set", proc.stdout)
        self.assertIn("PASS: gerber-lpc-clear-polarity", proc.stdout)
        self.assertIn("PASS: net-voting-hole-and-clear-exclusion", proc.stdout)
        self.assertIn("PASS: gerber-mask-compound-ipneg-and-nested-island", proc.stdout)

    def test_viewer_offscreen_compositing_and_void_hit_testing_hooks(self) -> None:
        html = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        for symbol in (
            "function layerHasPolarityComposite(",
            "function fillBoardProfileWorld(",
            "function renderCompositeLayerSteps(",
            "function getPcbHiResScratch(",
            "function isPointClearedAfterStep(",
            "function isPointInLayerPoly(",
            "ctx.globalCompositeOperation = 'destination-out';",
        ):
            self.assertIn(symbol, html)

        # Verify positive-only fast path is preserved in overview, hi-res, and 3D mask baking
        ov_start = html.index("function stepLayerOverviewSlice(")
        ov_end = html.index("function stepCompOverviewSlice(", ov_start)
        ov_body = html[ov_start:ov_end]
        self.assertIn("if (layerHasPolarityComposite(lyr))", ov_body)
        self.assertIn("lyr._simplePolys", ov_body)

        hires_start = html.index("function pumpHiResBuild()")
        hires_end = html.index("// Batched unselected component boundary outlines", hires_start)
        hires_body = html[hires_start:hires_end]
        self.assertIn("if (job.phase === 0 && layerHasPolarityComposite(lyr))", hires_body)
        self.assertIn("getPcbHiResScratch(pcbHiResStaging.width, pcbHiResStaging.height)", hires_body)

        mask_start = html.index("function rasterizePcb3dLayerMask(")
        mask_end = html.index("function v3dTintMask(", mask_start)
        mask_body = html[mask_start:mask_end]
        self.assertIn("if (layerHasPolarityComposite(lyr))", mask_body)

        # Verify scratch canvas is released in releaseOverviewCanvases
        rel_start = html.index("function releaseOverviewCanvases()")
        rel_end = html.index("function initPcbOverviewGeometry()", rel_start)
        rel_body = html[rel_start:rel_end]
        self.assertIn("pcbHiResScratch = null;", rel_body)


if __name__ == "__main__":
    unittest.main()
