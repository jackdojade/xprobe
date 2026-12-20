"""Regression tests verifying interpolateArc start-point handling across Gerber, GenCAD, and IPC-2581 parsers."""

from __future__ import annotations

import io
import json
import math
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _make_zip(entries: list[tuple[str, str]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in entries:
            zf.writestr(name, content.encode("utf-8"))
    return buf.getvalue()


class InterpolateArcStartPointTests(unittest.TestCase):
    def _run_node(self, script: str, payload: dict) -> dict:
        if not shutil.which("node"):
            self.skipTest("node is required to execute processor.js tests")
        with tempfile.TemporaryDirectory() as tmpdir:
            payload_path = Path(tmpdir) / "payload.json"
            payload_path.write_text(json.dumps(payload), encoding="utf-8")
            proc = subprocess.run(
                ["node", "-e", script, str(PROCESSOR_JS), str(payload_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            return json.loads(proc.stdout)

    def test_gerber_rounded_rect_outline_chains_into_single_closed_contour(self) -> None:
        edge_cuts = """%FSLAX46Y46*%
%MOMM*%
%TF.FileFunction,Profile,NP*%
%ADD10C,0.150000*%
D10*
G01*
X166000000Y-87500000D02*
X131000000Y-87500000D01*
X121000000Y-97500000D02*
G75*
G02*
X131000000Y-87500000I10000000J0D01*
G01*
X121000000Y-97500000D02*
X121000000Y-112500000D01*
X131000000Y-122500000D02*
G75*
G02*
X121000000Y-112500000I0J10000000D01*
G01*
X131000000Y-122500000D02*
X166000000Y-122500000D01*
X176000000Y-112500000D02*
G75*
G02*
X166000000Y-122500000I-10000000J0D01*
G01*
X176000000Y-112500000D02*
X176000000Y-97500000D01*
X166000000Y-87500000D02*
G75*
G02*
X176000000Y-97500000I0J-10000000D01*
G01*
M02*
"""
        top_cu = """%FSLAX46Y46*%
%MOMM*%
%TF.FileFunction,Copper,L1,Top*%
%ADD10C,0.500000*%
D10*
X140000000Y-100000000D03*
G36*
X130000000Y-100000000D02*
G75*
G02*
X140000000Y-90000000I10000000J0D01*
G01*
X140000000Y-100000000D01*
X130000000Y-100000000D01*
G37*
M02*
"""
        gerber_zip = _make_zip([
            ("board-Edge_Cuts.gbr", edge_cuts),
            ("board-Top.gbr", top_cu),
        ])
        script = r"""
const fs = require('fs');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
require(process.argv[1]);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;
const buf = Buffer.from(payload.zipHex, 'hex');
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
(async () => {
  const res = await parseFabricationFile({
    name: 'board_gerber.zip',
    arrayBuffer: async () => ab.slice(0),
    text: async () => '',
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  });
  const prof = res.pcb.profile || [];
  const topLayer = (res.pcb.layers || []).find((l) => /top/i.test(l.name));
  console.log(JSON.stringify({
    profileCount: prof.length,
    profilePts: prof[0] ? prof[0].pts : [],
    regionPts: topLayer && topLayer.polys && topLayer.polys[0] ? topLayer.polys[0].c[0].pts : [],
  }));
})();
"""
        res = self._run_node(script, {"zipHex": gerber_zip.hex()})
        self.assertEqual(res["profileCount"], 1, "Rounded rectangle Edge.Cuts must form 1 closed contour")
        pts = res["profilePts"]
        self.assertGreaterEqual(len(pts), 28)
        self.assertAlmostEqual(pts[0][0], pts[-1][0], places=3)
        self.assertAlmostEqual(pts[0][1], pts[-1][1], places=3)
        max_step = max(
            math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            for i in range(1, len(pts))
        )
        self.assertLessEqual(max_step, 35.01, f"Unexpected chord jump across outline: {max_step}")

        # Gerber G36/G37 region arc must keep its first 15 deg interpolated point (not jump 30 deg).
        rpts = res["regionPts"]
        self.assertGreaterEqual(len(rpts), 8)
        first_arc_step = math.hypot(rpts[1][0] - rpts[0][0], rpts[1][1] - rpts[0][1])
        expected_step = 2.0 * 10.0 * math.sin(math.radians(7.5))
        self.assertAlmostEqual(first_arc_step, expected_step, delta=0.1)

    def test_gencad_arc_outline_and_shape_keep_start_point(self) -> None:
        gencad_text = """$HEADER
GENCAD 1.4
UNITS MM
$ENDHEADER
$BOARD
LINE 10 0 30 0
ARC 30 0 40 10 30 10
LINE 40 10 40 30
ARC 40 30 30 40 30 30
LINE 30 40 10 40
ARC 10 40 0 30 10 30
LINE 0 30 0 10
ARC 0 10 10 0 10 10
$ENDBOARD
$PADS
PAD P1 ROUND 1.0
$ENDPADS
$SHAPES
SHAPE S1
ARC 10 0 0 10 0 0
CIRCLE 0 0 5
PIN 1 P1 0 0 TOP 0
$ENDSHAPES
$COMPONENTS
COMPONENT U1
PLACE 50 50
LAYER TOP
ROTATION 0
SHAPE S1
$ENDCOMPONENTS
"""
        script = r"""
const fs = require('fs');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
require(process.argv[1]);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;
const buf = Buffer.from(payload.text, 'utf8');
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
(async () => {
  const res = await parseFabricationFile({
    name: 'arc_board.cad',
    arrayBuffer: async () => ab.slice(0),
    text: async () => payload.text,
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  });
  const prof = res.pcb.profile || [];
  const silk = (res.pcb.layers || []).find((l) => /silk/i.test(l.name) || l.group === 'silk');
  console.log(JSON.stringify({
    profileCount: prof.length,
    profilePts: prof[0] ? prof[0].pts : [],
    silkLines: silk ? silk.lines : [],
  }));
})();
"""
        res = self._run_node(script, {"text": gencad_text})
        self.assertEqual(res["profileCount"], 1, "GenCAD $BOARD ARC outline must form 1 closed contour")
        pts = res["profilePts"]
        max_step = max(
            math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
            for i in range(1, len(pts))
        )
        self.assertLessEqual(max_step, 20.01, f"Unexpected chord jump in GenCAD outline: {max_step}")
        # Shape ARC starts at (50+10, 50+0) = (60, 50), circle starts at (50+5, 50+0) = (55, 50)
        starts = {(round(ln[0], 3), round(ln[1], 3)) for ln in res["silkLines"]}
        self.assertIn((60.0, 50.0), starts, "GenCAD $SHAPES ARC dropped its starting chord")
        self.assertIn((55.0, 50.0), starts, "GenCAD $SHAPES CIRCLE dropped its starting chord")

    def test_ipc2581_polystepcurve_keeps_first_arc_point(self) -> None:
        xml = """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Step name="pcb">
        <Profile>
          <Polygon>
            <PolyBegin x="0" y="0"/>
            <PolyStepCurve x="10" y="10" centerX="0" centerY="10" clockwise="false"/>
            <PolyStepSegment x="0" y="10"/>
            <PolyStepSegment x="0" y="0"/>
          </Polygon>
        </Profile>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>
"""
        script = r"""
const fs = require('fs');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
require(process.argv[1]);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;
const buf = Buffer.from(payload.xml, 'utf8');
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
(async () => {
  const res = await parseFabricationFile({
    name: 'curve_board.xml',
    arrayBuffer: async () => ab.slice(0),
    text: async () => payload.xml,
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  });
  console.log(JSON.stringify({
    profilePts: res.pcb.profile && res.pcb.profile[0] ? res.pcb.profile[0].pts : [],
  }));
})();
"""
        res = self._run_node(script, {"xml": xml})
        pts = res["profilePts"]
        self.assertGreaterEqual(len(pts), 8)
        first_arc_step = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        expected_step = 2.0 * 10.0 * math.sin(math.radians(7.5))
        self.assertAlmostEqual(first_arc_step, expected_step, delta=0.1)


if __name__ == "__main__":
    unittest.main()
