"""Conformance and regression tests for Gerber, Excellon, PnP, loose file discovery, and net propagation."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _run_node(script: str, max_old_space_mb: int = 128, timeout_s: int = 10) -> subprocess.CompletedProcess[str]:
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run(
        [node, f"--max-old-space-size={max_old_space_mb}", "-e", script],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )


def _node_preamble() -> str:
    return f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const ctx = {{
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
}};
ctx.globalThis = ctx;
ctx.window = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx);
const proc = ctx.__XPROBE_PROCESSOR__;
const mkFile = (name, text, size) => ({{
  name,
  size: size !== undefined ? size : text.length,
  text: async () => text,
  arrayBuffer: async () => new TextEncoder().encode(text).buffer,
}});
"""


class GerberExcellonPnpParserTests(unittest.TestCase):
    def test_gerber_lpc_clear_polarity_steps(self) -> None:
        script = _node_preamble() + """
const gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%LPD*%",
  "G36*",
  "X0Y0D02*",
  "X200000Y0D01*",
  "X200000Y200000D01*",
  "X0Y200000D01*",
  "X0Y0D01*",
  "G37*",
  "%LPC*%",
  "G36*",
  "X50000Y50000D02*",
  "X150000Y50000D01*",
  "X150000Y150000D01*",
  "X50000Y150000D01*",
  "X50000Y50000D01*",
  "G37*",
  "M02*",
].join("\\n");
proc.parseFabricationFile(mkFile("board.gtl", gtl)).then((res) => {
  const lyr = res.pcb.layers[0];
  console.log(JSON.stringify({
    polyCount: lyr.polys.length,
    steps: (lyr.polarity_steps || []).map((s) => ({ polarity: s.polarity, polys: s.polys.length })),
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        # Preserves PR #47 ordered polarity_steps for offscreen destination-out compositing
        self.assertEqual(payload["polyCount"], 1)
        self.assertEqual(
            payload["steps"],
            [{"polarity": "P", "polys": 1}, {"polarity": "N", "polys": 1}],
        )

    def test_gerber_g74_single_quadrant_and_g75_baseline_arcs(self) -> None:
        script = _node_preamble() + """
const g74Gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10C,0.2*%",
  "D10*",
  "G74*",
  "X100000Y0D02*",
  "G03X0Y100000I100000J0D01*",
  "M02*",
].join("\\n");
const g75Gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10C,0.2*%",
  "D10*",
  "G75*",
  "X100000Y0D02*",
  "G03X0Y100000I-100000J0D01*",
  "M02*",
].join("\\n");
Promise.all([
  proc.parseFabricationFile(mkFile("g74.gtl", g74Gtl)),
  proc.parseFabricationFile(mkFile("g75.gtl", g75Gtl)),
]).then(([r74, r75]) => {
  const a74 = r74.pcb.layers[0].arcs[0];
  const a75 = r75.pcb.layers[0].arcs[0];
  console.log(JSON.stringify({
    g74Center: [a74[4], a74[5]],
    g74Cw: a74[6],
    g75Center: [a75[4], a75[5]],
    g75Cw: a75[6],
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertAlmostEqual(payload["g74Center"][0], 0.0, delta=0.1)
        self.assertAlmostEqual(payload["g74Center"][1], 0.0, delta=0.1)
        self.assertEqual(payload["g74Cw"], 0)
        self.assertAlmostEqual(payload["g75Center"][0], 0.0, delta=0.1)
        self.assertAlmostEqual(payload["g75Center"][1], 0.0, delta=0.1)
        self.assertEqual(payload["g75Cw"], 0)

    def test_gerber_ab_sr_lm_lr_ls_transforms_and_sr_cap(self) -> None:
        script = _node_preamble() + """
const gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10R,2.0X1.0*%",
  "%ABD11*%",
  "D10*",
  "X10000Y0D03*",
  "X-10000Y0D03*",
  "%AB*%",
  "D11*",
  "%LS2.0*%",
  "%LR90*%",
  "%LMX*%",
  "X100000Y200000D03*",
  "%LS1.0*%",
  "%LR0*%",
  "%LMN*%",
  "%SRX2Y3I5.0J4.0*%",
  "D10*",
  "X0Y0D03*",
  "%SR*%",
  "M02*",
].join("\\n");
const runawaySr = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10C,0.5*%",
  "%SRX1000Y1000I1.0J1.0*%",
  "D10*",
  "X0Y0D03*",
  "%SR*%",
  "M02*",
].join("\\n");
Promise.all([
  proc.parseFabricationFile(mkFile("blocks.gtl", gtl)),
  proc.parseFabricationFile(mkFile("runaway.gtl", runawaySr)),
]).then(([r1, r2]) => {
  const pads = r1.pcb.layers[0].pads;
  console.log(JSON.stringify({
    padCount: pads.length,
    abPads: pads.slice(0, 2),
    srPads: pads.slice(2),
    runawayCount: r2.pcb.layers[0].pads.length,
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        # 2 pads from %AB block + 2*3=6 pads from %SR grid = 8 pads
        self.assertEqual(payload["padCount"], 8)
        # First %AB pad at local (1,0): scale 2 -> (2,0), mirrorX -> (-2,0), rot 90 -> (0,-2), translate (10,20) -> (10, 18)
        self.assertAlmostEqual(payload["abPads"][0][0], 10.0, delta=0.05)
        self.assertAlmostEqual(payload["abPads"][0][1], 18.0, delta=0.05)
        self.assertAlmostEqual(payload["abPads"][0][3], 4.0, delta=0.05)
        self.assertAlmostEqual(payload["abPads"][0][4], 2.0, delta=0.05)
        # Second %AB pad at local (-1,0) -> (10, 22)
        self.assertAlmostEqual(payload["abPads"][1][0], 10.0, delta=0.05)
        self.assertAlmostEqual(payload["abPads"][1][1], 22.0, delta=0.05)
        # %SR grid: 6 pads at x in {0, 5}, y in {0, 4, 8}
        sr_coords = sorted((p[0], p[1]) for p in payload["srPads"])
        self.assertEqual(sr_coords, [(0, 0), (0, 4), (0, 8), (5, 0), (5, 4), (5, 8)])
        # Runaway %SR is safely capped at MAX_SR_REPEATS (4096)
        self.assertLessEqual(payload["runawayCount"], 4096)
        self.assertGreater(payload["runawayCount"], 0)

    def test_gerber_macro_variables_rotations_clear_and_primitives_5_6_7(self) -> None:
        script = _node_preamble() + """
const gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%AMVARRECT*$3=$1x2*$4=$2+0.5*21,1,$3,$4,0,0,90*21,0,10,10,0,0,0*%",
  "%AMPOLY5*5,1,6,0,0,4.0,0*%",
  "%AMMOIRE6*6,0,0,2.0,0.1,0.1,2,0.1,3.0,0*%",
  "%AMTHERM7*7,0,0,2.4,1.2,0.3,45*%",
  "%ADD10VARRECT,1.0X0.5*%",
  "%ADD11POLY5*%",
  "%ADD12MOIRE6*%",
  "%ADD13THERM7*%",
  "D10*X0Y0D03*",
  "D11*X50000Y0D03*",
  "D12*X100000Y0D03*",
  "D13*X150000Y0D03*",
  "M02*",
].join("\\n");
proc.parseFabricationFile(mkFile("macros.gtl", gtl)).then((res) => {
  const pads = res.pcb.layers[0].pads;
  console.log(JSON.stringify(pads.map((p) => ({ w: p[3], h: p[4], st: p[2] }))));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        pads = json.loads(res.stdout.strip().splitlines()[-1])
        # VARRECT: $3=2.0, $4=1.0, rotated 90 deg -> w=1.0, h=2.0; clear 10x10 rect ignored!
        self.assertAlmostEqual(pads[0]["w"], 1.0, delta=0.05)
        self.assertAlmostEqual(pads[0]["h"], 2.0, delta=0.05)
        # POLY5: regular hexagon diameter 4.0 -> w=4.0, h=2*sqrt(3)≈3.464
        self.assertAlmostEqual(pads[1]["w"], 4.0, delta=0.05)
        self.assertAlmostEqual(pads[1]["h"], 3.4641, delta=0.05)
        # MOIRE6: outerD=2.0, crosshairLen=3.0 -> 3.0 x 3.0
        self.assertAlmostEqual(pads[2]["w"], 3.0, delta=0.05)
        self.assertAlmostEqual(pads[2]["h"], 3.0, delta=0.05)
        # THERM7: outerD=2.4 -> 2.4 x 2.4
        self.assertAlmostEqual(pads[3]["w"], 2.4, delta=0.05)
        self.assertAlmostEqual(pads[3]["h"], 2.4, delta=0.05)

    def test_excellon_metric_lz_modal_and_g85_slots(self) -> None:
        script = _node_preamble() + """
const drl = [
  "M48",
  "METRIC,LZ",
  "T01C0.8",
  "%",
  "T01",
  "X010Y020",
  "Y030",
  "X040Y050G85X045Y050",
  "M30",
].join("\\n");
const inchTz = [
  "M48",
  "INCH,TZ",
  "T01C0.0394",
  "%",
  "T01",
  "X10000Y20000",
  "M30",
].join("\\n");
Promise.all([
  proc.parseFabricationFile(mkFile("board.drl", drl)),
  proc.parseFabricationFile(mkFile("inch.drl", inchTz)),
]).then(([r1, r2]) => {
  const l1 = r1.pcb.layers[0];
  const l2 = r2.pcb.layers[0];
  console.log(JSON.stringify({
    pads: l1.pads.map((p) => [p[0], p[1], p[3]]),
    lines: l1.lines,
    inchPad: l2.pads.map((p) => [p[0], p[1]]),
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(len(payload["pads"]), 2)
        self.assertAlmostEqual(payload["pads"][0][0], 10.0, delta=0.01)
        self.assertAlmostEqual(payload["pads"][0][1], 20.0, delta=0.01)
        self.assertAlmostEqual(payload["pads"][1][0], 10.0, delta=0.01)
        self.assertAlmostEqual(payload["pads"][1][1], 30.0, delta=0.01)
        self.assertEqual(len(payload["lines"]), 1)
        self.assertAlmostEqual(payload["lines"][0][0], 40.0, delta=0.01)
        self.assertAlmostEqual(payload["lines"][0][1], 50.0, delta=0.01)
        self.assertAlmostEqual(payload["lines"][0][2], 45.0, delta=0.01)
        self.assertAlmostEqual(payload["lines"][0][3], 50.0, delta=0.01)
        self.assertAlmostEqual(payload["lines"][0][4], 0.8, delta=0.01)
        # INCH,TZ baseline: X10000 = 1.0 in = 25.4 mm, Y20000 = 2.0 in = 50.8 mm
        self.assertAlmostEqual(payload["inchPad"][0][0], 25.4, delta=0.05)
        self.assertAlmostEqual(payload["inchPad"][0][1], 50.8, delta=0.05)

    def test_pnp_unit_suffixed_headers_and_loose_discovery(self) -> None:
        script = _node_preamble() + """
const gtl = "%FSLAX34Y34*%\\n%MOMM*%\\n%ADD10C,1.0*%\\nD10*\\nX125000Y240000D03*\\nM02*\\n";
const pnpCsvMm = [
  "Designator,Footprint,Mid X(mm),Mid Y(mm),Layer,Rotation",
  "R1,0603,12.5,24.0,Top,90",
].join("\\n");
const pnpCsvMil = [
  "Ref,Center-X(mil),Center-Y(in),Side,Rot",
  "C1,1000,2.0,Bottom,180",
].join("\\n");
const discovered = proc.discoverDesignFiles([
  mkFile("board.gtl", gtl),
  mkFile("board_cpl.csv", pnpCsvMm),
  mkFile("board_extra.pos", pnpCsvMil),
  mkFile("notes.csv", "note,text\\n1,hello"),
  mkFile("BOM_xy.csv", "Ref,Val\\nR1,10k"),
  mkFile("BOM_board.xlsx", "fake"),
  mkFile("board.edn", "(edif)"),
]);
const noGerber = proc.discoverDesignFiles([
  mkFile("BOM.csv", "Ref,Val\\nR1,10k"),
  mkFile("BOM_board.xlsx", "fake"),
  mkFile("board.edn", "(edif)"),
]);
proc.parseFabricationFile(discovered.files.odb).then((res) => {
  console.log(JSON.stringify({
    isGerberSet: Boolean(discovered.files.odb && discovered.files.odb.isGerberSet),
    setFiles: discovered.files.odb ? discovered.files.odb.files.map((f) => f.name) : [],
    bomName: discovered.files.bom ? discovered.files.bom.name : null,
    netlistName: discovered.files.netlist ? discovered.files.netlist.name : null,
    noGerberOdb: noGerber.files.odb,
    comps: res.pcb.components.map((c) => ({ refdes: c.refdes, x: c.x, y: c.y, side: c.side })),
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertTrue(payload["isGerberSet"])
        self.assertIn("board_cpl.csv", payload["setFiles"])
        self.assertIn("board_extra.pos", payload["setFiles"])
        self.assertNotIn("notes.csv", payload["setFiles"])
        self.assertNotIn("BOM_xy.csv", payload["setFiles"])
        self.assertEqual(payload["bomName"], "BOM_board.xlsx")
        self.assertEqual(payload["netlistName"], "board.edn")
        self.assertIsNone(payload["noGerberOdb"])
        by_ref = {c["refdes"]: c for c in payload["comps"]}
        self.assertIn("R1", by_ref)
        self.assertAlmostEqual(by_ref["R1"]["x"], 12.5, delta=0.01)
        self.assertAlmostEqual(by_ref["R1"]["y"], 24.0, delta=0.01)
        self.assertEqual(by_ref["R1"]["side"], "top")
        self.assertIn("C1", by_ref)
        self.assertAlmostEqual(by_ref["C1"]["x"], 25.4, delta=0.01)
        self.assertAlmostEqual(by_ref["C1"]["y"], 50.8, delta=0.01)
        self.assertEqual(by_ref["C1"]["side"], "bot")

    def test_smd_pad_isolation_and_via_drill_cross_layer_net_propagation(self) -> None:
        script = _node_preamble() + """
const gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10R,1.0X1.0*%",
  "%TA.AperFunction,ViaPad*%",
  "%ADD11C,0.6*%",
  "%TD.AperFunction*%",
  "%ADD12C,1.2*%",
  "D10*",
  "X50000Y50000D03*",
  "D11*",
  "X150000Y50000D03*",
  "D12*",
  "X250000Y50000D03*",
  "M02*",
].join("\\n");
const gbl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10R,1.0X1.0*%",
  "%ADD11C,0.6*%",
  "%ADD12C,1.2*%",
  "D10*",
  "X50000Y50000D03*",
  "D11*",
  "X150000Y50000D03*",
  "D12*",
  "X250000Y50000D03*",
  "M02*",
].join("\\n");
const drl = [
  "M48",
  "METRIC,TZ",
  "T01C0.8",
  "%",
  "T01",
  "X25000Y5000",
  "M30",
].join("\\n");
const ipc = [
  "P  JOB   TEST",
  "P  UNITS MM",
  "327TOP_NET       U1    -1   D0000PA01X+005000Y+005000X0000Y0000R000 S0",
  "327BOT_NET       U2    -1   D0000PA02X+005000Y+005000X0000Y0000R000 S0",
  "327VIA_NET       U1    -2   D0000PA01X+015000Y+005000X0000Y0000R000 S0",
  "327PTH_NET       U1    -3   D0000PA01X+025000Y+005000X0000Y0000R000 S0",
  "999",
].join("\\n");
const fab = {
  name: "two_layer_smd",
  isGerberSet: true,
  files: [
    mkFile("board.gtl", gtl),
    mkFile("board.gbl", gbl),
    mkFile("board_PTH.drl", drl),
    mkFile("board.d356", ipc),
  ],
};
proc.parseFabricationFile(fab).then((res) => {
  const top = res.pcb.layers.find((l) => l.side === "top");
  const bot = res.pcb.layers.find((l) => l.side === "bot");
  const nets = res.pcb.nets;
  console.log(JSON.stringify({
    topNets: top.pads.map((p) => nets[p[6]]),
    botNets: bot.pads.map((p) => nets[p[6]]),
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        payload = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["topNets"], ["TOP_NET", "VIA_NET", "PTH_NET"])
        # Aligned SMD pad at (5,5) stays BOT_NET; via at (15,5) propagates VIA_NET; plated drill at (25,5) propagates PTH_NET
        self.assertEqual(payload["botNets"], ["BOT_NET", "VIA_NET", "PTH_NET"])

    def test_bottom_layer_gerber_x2_component_side_and_rotation(self) -> None:
        script = _node_preamble() + """
const gbl = [
  "%TF.FileFunction,Copper,L2,Bot*%",
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10R,1.0X0.6*%",
  "%TO.C,U5*%",
  "%TO.CRot,90*%",
  "%TO.P,U5,1*%",
  "%TO.N,VCC*%",
  "D10*",
  "X100000Y100000D03*",
  "%TO.P,U5,2*%",
  "%TO.N,GND*%",
  "X120000Y100000D03*",
  "%TD*%",
  "M02*",
].join("\\n");
proc.parseFabricationFile(mkFile("board.gbl", gbl)).then((res) => {
  console.log(JSON.stringify(res.pcb.components));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        res = _run_node(script)
        self.assertEqual(res.returncode, 0, f"stderr: {res.stderr}")
        comps = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(len(comps), 1)
        self.assertEqual(comps[0]["refdes"], "U5")
        self.assertEqual(comps[0]["side"], "bot")
        self.assertAlmostEqual(comps[0]["rot"], 90.0, delta=0.01)
        self.assertEqual(len(comps[0]["pins"]), 2)


if __name__ == "__main__":
    unittest.main()
