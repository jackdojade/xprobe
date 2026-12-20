"""Regression tests for constant-time VisECAD schematic angle normalization."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _extract_normalize_rad_angle(src: str) -> str:
    match = re.search(r"function normalizeRadAngle\(raw\)\s*\{[^}]*\}", src)
    if not match:
        raise AssertionError("normalizeRadAngle(raw) helper not found in source/vendor/processor.js")
    return match.group(0)


class VisEcadAngleNormalizationTests(unittest.TestCase):
    def test_no_unbounded_rotation_while_loops_in_processor(self) -> None:
        src = PROCESSOR_JS.read_text(encoding="utf-8")
        self.assertNotRegex(
            src,
            r"while\s*\(\s*rot\s*[<>]=?\s*[-+]?Math\.PI\s*\)",
            "Unbounded while loop normalizing rotation angle should be replaced with normalizeRadAngle",
        )
        self.assertIn("let rot = normalizeRadAngle(-(t.angle || 0));", src)
        self.assertGreaterEqual(
            src.count("let rot = normalizeRadAngle(-(t.angle || 0));"),
            2,
            "Both renderPage and renderViewport must use normalizeRadAngle",
        )

    def test_normalize_rad_angle_edge_cases(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node is not available to execute normalizeRadAngle")

        src = PROCESSOR_JS.read_text(encoding="utf-8")
        fn_code = _extract_normalize_rad_angle(src)

        script = f"""
{fn_code}

const cases = [
  ['NaN', NaN],
  ['Infinity', Infinity],
  ['-Infinity', -Infinity],
  ['0', 0],
  ['-0', -0],
  ['pi', Math.PI],
  ['-pi', -Math.PI],
  ['2pi', Math.PI * 2],
  ['-2pi', -Math.PI * 2],
  ['3pi', Math.PI * 3],
  ['-3pi', -Math.PI * 3],
  ['0.5', 0.5],
  ['-0.5', -0.5],
  ['pi+0.1', Math.PI + 0.1],
  ['-pi-0.1', -Math.PI - 0.1],
  ['1e17', 1e17],
  ['-1e17', -1e17],
  ['MAX_VALUE', Number.MAX_VALUE],
  ['-MAX_VALUE', -Number.MAX_VALUE],
];

const results = {{}};
for (const [label, val] of cases) {{
  const out = normalizeRadAngle(val);
  results[label] = {{
    value: out,
    finite: Number.isFinite(out),
    inRange: out >= -Math.PI && out <= Math.PI,
    isNegZero: Object.is(out, -0),
  }};
}}
process.stdout.write(JSON.stringify(results));
"""
        proc = subprocess.run(
            [node_bin, "-e", script],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        results = json.loads(proc.stdout)

        for label, info in results.items():
            with self.subTest(case=label):
                self.assertTrue(info["finite"], f"{label} produced non-finite output: {info}")
                self.assertTrue(info["inRange"], f"{label} out of [-pi, pi]: {info}")
                self.assertFalse(info["isNegZero"], f"{label} produced -0")

        self.assertEqual(results["NaN"]["value"], 0)
        self.assertEqual(results["Infinity"]["value"], 0)
        self.assertEqual(results["-Infinity"]["value"], 0)
        self.assertEqual(results["0"]["value"], 0)
        self.assertEqual(results["-0"]["value"], 0)
        self.assertAlmostEqual(results["pi"]["value"], math.pi, places=12)
        self.assertAlmostEqual(results["-pi"]["value"], -math.pi, places=12)
        self.assertAlmostEqual(results["2pi"]["value"], 0.0, places=12)
        self.assertAlmostEqual(results["-2pi"]["value"], 0.0, places=12)
        self.assertAlmostEqual(results["0.5"]["value"], 0.5, places=12)
        self.assertAlmostEqual(results["-0.5"]["value"], -0.5, places=12)
        self.assertAlmostEqual(results["pi+0.1"]["value"], -math.pi + 0.1, places=12)
        self.assertAlmostEqual(results["-pi-0.1"]["value"], math.pi - 0.1, places=12)


if __name__ == "__main__":
    unittest.main()
