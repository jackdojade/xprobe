"""Tests for Gerber X2/X3 attribute dictionary, component merge, odbBom, and net propagation."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _run_node(script: str, timeout_s: int = 10) -> subprocess.CompletedProcess[str]:
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run(
        [node, "-e", script],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )


def _node_prelude() -> str:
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
const mkFile = (name, text) => ({{
  name,
  text: async () => text,
  arrayBuffer: async () => new TextEncoder().encode(text).buffer,
}});
"""


class GerberX2X3PipelineTests(unittest.TestCase):
    def test_component_layer_classification_top_and_bot(self) -> None:
        script = (
            _node_prelude()
            + """
const topComp = [
  "%TF.FileFunction,Component,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,ComponentMain*%",
  "%ADD10C,0.2*%",
  "D10*",
  "%TO.C,R1*%",
  "X5000000Y5000000D03*",
  "M02*",
].join("\\n");
const botComp = [
  "%TF.FileFunction,Component,L4,Bot*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,ComponentMain*%",
  "%ADD10C,0.2*%",
  "D10*",
  "%TO.C,U1*%",
  "X20000000Y30000000D03*",
  "M02*",
].join("\\n");
const fab = {
  name: "x3_comp_layers",
  isGerberSet: true,
  files: [mkFile("board-Top_Comp.gbr", topComp), mkFile("board-Bot_Comp.gbr", botComp)],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const byName = Object.fromEntries(res.pcb.layers.map((l) => [l.name, { group: l.group, type: l.type, side: l.side }]));
  console.log(JSON.stringify(byName));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["board-Bot_Comp"], {"group": "component", "type": "COMPONENT", "side": "bot"})
        self.assertEqual(payload["board-Top_Comp"], {"group": "component", "type": "COMPONENT", "side": "top"})

    def test_via_flag_cleared_on_smdpad_and_td_p_does_not_leak_comp(self) -> None:
        script = (
            _node_prelude()
            + """
const topCu = [
  "%TF.FileFunction,Copper,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,ViaPad*%",
  "%ADD10C,0.6*%",
  "%TA.AperFunction,SMDPad,CuDef*%",
  "%ADD11R,1.0X0.5*%",
  "D11*",
  "%TO.N,GND,AGND*%",
  "%TO.P,R1,1*%",
  "X5000000Y5000000D03*",
  "%TO.N,N/C*%",
  "%TO.P,R1,2*%",
  "X7000000Y5000000D03*",
  "%TD.P*%",
  "%TD.N*%",
  "D10*",
  "X90000000Y90000000D03*",
  "M02*",
].join("\\n");
const fab = {
  name: "x2_attrs",
  isGerberSet: true,
  files: [mkFile("board-F_Cu.gtl", topCu)],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const pads = res.pcb.layers[0].pads;
  const r1 = res.pcb.components.find((c) => c.refdes === "R1");
  console.log(JSON.stringify({
    nets: res.pcb.nets,
    pad0Via: pads[0][7],
    pad1Via: pads[1][7],
    pad2Via: pads[2][7],
    r1Bbox: r1.bbox,
    r1Nets: r1.nets,
    r1Pins: r1.pins,
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        # D11 SMDPad flashes must have isVia = 0; D10 ViaPad flash must have isVia = 1
        self.assertEqual(payload["pad0Via"], 0)
        self.assertEqual(payload["pad1Via"], 0)
        self.assertEqual(payload["pad2Via"], 1)
        # Comma-separated %TO.N,GND,AGND*% split into separate entries; N/C ignored
        self.assertIn("GND", payload["nets"])
        self.assertIn("AGND", payload["nets"])
        self.assertNotIn("GND,AGND", payload["nets"])
        self.assertNotIn("N/C", payload["nets"])
        self.assertEqual(sorted(payload["r1Nets"]), ["AGND", "GND"])
        # Via at (90, 90) after %TD.P*% must NOT expand R1's bounding box
        self.assertEqual(payload["r1Bbox"], [4.5, 4.75, 7.5, 5.25])
        self.assertEqual(len(payload["r1Pins"]), 2)

    def test_bottom_x3_component_metadata_merge_and_odb_bom(self) -> None:
        script = (
            _node_prelude()
            + """
const botComp = [
  "%TF.FileFunction,Component,L4,Bot*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,ComponentMain*%",
  "%ADD10C,0.0*%",
  "%TA.AperFunction,ComponentOutline,Body*%",
  "%ADD11C,0.1*%",
  "D10*",
  "%TO.C,U1*%",
  "%TO.CRot,90*%",
  "%TO.CMfr,Texas Instruments*%",
  "%TO.CMPN,LM358DR*%",
  "%TO.CVal,OPAMP*%",
  "%TO.CMnt,SMD*%",
  "%TO.CFtp,SOIC-8*%",
  "%TO.CHgt,1.75*%",
  "%TO.CSup,DigiKey,296-1014-1-ND*%",
  "X20000000Y30000000D03*",
  "%TD*%",
  "D10*",
  "%TO.C,R2*%",
  "%TO.CRot,180*%",
  "%TO.CVal,10k*%",
  "%TO.CFtp,0603*%",
  "X40000000Y10000000D03*",
  "M02*",
].join("\\n");
const botCu = [
  "%TF.FileFunction,Copper,L4,Bot*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,SMDPad,CuDef*%",
  "%ADD10R,1.2X0.6*%",
  "D10*",
  "%TO.N,VCC*%",
  "%TO.P,U1,8*%",
  "X18000000Y28000000D03*",
  "%TO.N,GND*%",
  "%TO.P,U1,4*%",
  "X22000000Y32000000D03*",
  "%TD.P*%",
  "%TD.N*%",
  "M02*",
].join("\\n");
const fab = {
  name: "x3_full",
  isGerberSet: true,
  files: [mkFile("board-B_Cu.gbl", botCu), mkFile("board-B_Comp.gbr", botComp)],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const u1 = res.pcb.components.find((c) => c.refdes === "U1");
  const r2 = res.pcb.components.find((c) => c.refdes === "R2");
  console.log(JSON.stringify({ u1, r2, bomU1: res.odbBom.U1, bomR2: res.odbBom.R2 }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        u1 = payload["u1"]
        self.assertEqual(u1["side"], "bot")
        self.assertEqual(u1["x"], 20)
        self.assertEqual(u1["y"], 30)
        self.assertEqual(u1["rot"], 90)
        self.assertEqual(u1["pkg"], "SOIC-8")
        self.assertEqual(u1["part"], "LM358DR")
        self.assertEqual(sorted(u1["nets"]), ["GND", "VCC"])
        self.assertEqual(len(u1["pins"]), 2)
        self.assertEqual(u1["bbox"], [17.4, 27.7, 22.6, 32.3])

        bom_u1 = payload["bomU1"]
        self.assertEqual(bom_u1["mpn"], "LM358DR")
        self.assertEqual(bom_u1["mfg"], "Texas Instruments")
        self.assertEqual(bom_u1["value"], "OPAMP")
        self.assertEqual(bom_u1["package"], "SOIC-8")
        self.assertEqual(bom_u1["cell"], "SOIC-8")
        self.assertEqual(bom_u1["status"], "POPULATED")
        self.assertEqual(bom_u1["pin_count"], 2)
        self.assertTrue(bom_u1["in_odb"])

        # Component with CVal but no CMPN falls back to CVal for part & mpn
        r2 = payload["r2"]
        self.assertEqual(r2["side"], "bot")
        self.assertEqual(r2["rot"], 180)
        self.assertEqual(r2["part"], "10k")
        self.assertEqual(payload["bomR2"]["mpn"], "10k")
        self.assertEqual(payload["bomR2"]["value"], "10k")

    def test_standalone_x2_copper_net_propagation_without_pnp_or_ipc356(self) -> None:
        script = (
            _node_prelude()
            + """
const topCu = [
  "%TF.FileFunction,Copper,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,SMDPad,CuDef*%",
  "%ADD10C,1.0*%",
  "%TA.AperFunction,Conductor*%",
  "%ADD11C,0.25*%",
  "D10*",
  "%TO.N,SIG_A*%",
  "%TO.P,U1,1*%",
  "X10000000Y10000000D03*",
  "%TD*%",
  // Unlabeled trace starting at (10,10) -> (20,10)
  "D11*",
  "G01*",
  "X10000000Y10000000D02*",
  "X20000000Y10000000D01*",
  // Unlabeled CCW arc from (20,10) -> (25,15) with center (20,15)
  "G75*",
  "G03*",
  "X25000000Y15000000I0J5000000D01*",
  "G01*",
  // Unlabeled copper polygon pour enclosing (10,10)
  "G36*",
  "X5000000Y5000000D02*",
  "X15000000Y5000000D01*",
  "X15000000Y15000000D01*",
  "X5000000Y15000000D01*",
  "X5000000Y5000000D01*",
  "G37*",
  "M02*",
].join("\\n");
const fab = {
  name: "standalone_x2_nets",
  isGerberSet: true,
  files: [mkFile("board-F_Cu.gtl", topCu)],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const lyr = res.pcb.layers[0];
  const sigIdx = res.pcb.nets.indexOf("SIG_A");
  console.log(JSON.stringify({
    sigIdx,
    lineNet: lyr.lines[0][5],
    arcNet: lyr.arcs[0][8],
    polyNet: lyr.polys[0].n,
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertGreater(payload["sigIdx"], 0)
        self.assertEqual(payload["lineNet"], payload["sigIdx"])
        self.assertEqual(payload["arcNet"], payload["sigIdx"])
        self.assertEqual(payload["polyNet"], payload["sigIdx"])

    def test_hybrid_x3_plus_pnp_and_ipc356_preserves_x3_metadata(self) -> None:
        script = (
            _node_prelude()
            + """
const botComp = [
  "%TF.FileFunction,Component,L4,Bot*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,ComponentMain*%",
  "%ADD10C,0.0*%",
  "D10*",
  "%TO.C,U1*%",
  "%TO.CRot,90*%",
  "%TO.CMfr,Analog Devices*%",
  "%TO.CMPN,AD8605*%",
  "%TO.CVal,OPAMP*%",
  "%TO.CFtp,SOT-23-5*%",
  "X20000000Y30000000D03*",
  "M02*",
].join("\\n");
const topCu = [
  "%TF.FileFunction,Copper,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%ADD10C,0.8*%",
  "D10*",
  "X5000000Y5000000D03*",
  "M02*",
].join("\\n");
// PnP CSV with blank val/pkg for U1 (should NOT clobber X3 fields) and full entry for C1
const pnp = [
  "Ref,Val,Package,PosX,PosY,Rot,Side",
  "U1,,,20,30,0,top",
  "C1,100nF,0402,5,5,45,top",
].join("\\n");
const fab = {
  name: "hybrid_x3_pnp",
  isGerberSet: true,
  files: [mkFile("board-B_Comp.gbr", botComp), mkFile("board-F_Cu.gtl", topCu), mkFile("board-pos.csv", pnp)],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const u1 = res.pcb.components.find((c) => c.refdes === "U1");
  const c1 = res.pcb.components.find((c) => c.refdes === "C1");
  console.log(JSON.stringify({ u1, c1, bomU1: res.odbBom.U1, bomC1: res.odbBom.C1 }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["u1"]["side"], "bot")
        self.assertEqual(payload["u1"]["rot"], 90)
        self.assertEqual(payload["u1"]["pkg"], "SOT-23-5")
        self.assertEqual(payload["u1"]["part"], "AD8605")
        self.assertEqual(payload["bomU1"]["mfg"], "Analog Devices")
        self.assertEqual(payload["bomU1"]["mpn"], "AD8605")
        self.assertEqual(payload["c1"]["pkg"], "0402")
        self.assertEqual(payload["c1"]["part"], "100nF")
        self.assertEqual(payload["bomC1"]["value"], "100nF")

    def test_legacy_rs274x_and_unsafe_refdes_guard(self) -> None:
        script = (
            _node_prelude()
            + """
const legacy = [
  "%FSLAX24Y24*%",
  "%MOMM*%",
  "%ADD10C,0.5*%",
  "D10*",
  "X10000Y20000D03*",
  "M02*",
].join("\\n");
const unsafeX2 = [
  "%TF.FileFunction,Copper,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%ADD10C,0.5*%",
  "D10*",
  "%TO.C,__proto__*%",
  "X1000000Y1000000D03*",
  "%TO.C,constructor*%",
  "X2000000Y2000000D03*",
  "M02*",
].join("\\n");
Promise.all([
  ctx.__XPROBE_PROCESSOR__.parseFabricationFile({
    name: "legacy",
    isGerberSet: true,
    files: [mkFile("board.gtl", legacy)],
  }),
  ctx.__XPROBE_PROCESSOR__.parseFabricationFile({
    name: "unsafe",
    isGerberSet: true,
    files: [mkFile("board-F_Cu.gtl", unsafeX2)],
  }),
]).then(([legRes, unsafeRes]) => {
  console.log(JSON.stringify({
    legLayers: legRes.pcb.layers.length,
    legComps: legRes.pcb.components.length,
    legNets: legRes.pcb.nets,
    legBomKeys: Object.keys(legRes.odbBom),
    unsafeComps: unsafeRes.pcb.components.length,
    unsafeBomKeys: Object.keys(unsafeRes.odbBom),
    protoPolluted: Object.prototype.hasOwnProperty.call(Object.prototype, "mpn"),
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["legLayers"], 1)
        self.assertEqual(payload["legComps"], 0)
        self.assertEqual(payload["legNets"], ["$NONE$"])
        self.assertEqual(payload["legBomKeys"], [])
        self.assertEqual(payload["unsafeComps"], 0)
        self.assertEqual(payload["unsafeBomKeys"], [])
        self.assertFalse(payload["protoPolluted"])

    def test_non_x3_layer_priority_side_voting_and_silkscreen_bounds(self) -> None:
        script = (
            _node_prelude()
            + """
const bMask = [
  "%TF.FileFunction,Soldermask,Bot*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%ADD10C,1.0*%",
  "D10*",
  "%TO.C,X2*%",
  "X50000000Y10000000D03*",
  "%TD*%",
  "%TO.C,P1*%",
  "X10000000Y10000000D03*",
  "%TD*%",
  "M02*",
].join("\\n");
const botCu = [
  "%TF.FileFunction,Copper,L4,Bot*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%ADD10C,1.0*%",
  "D10*",
  "%TO.P,P1,1*%",
  "X10000000Y10000000D03*",
  "%TO.P,P1,2*%",
  "X12000000Y10000000D03*",
  "%TO.P,U2,1*%",
  "X30000000Y20000000D03*",
  "%TO.P,U2,2*%",
  "X32000000Y20000000D03*",
  "%TD*%",
  "M02*",
].join("\\n");
const fSilk = [
  "%TF.FileFunction,Legend,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%ADD10C,0.2*%",
  "D10*",
  "%TO.C,X2*%",
  "X20000000Y10000000D02*",
  "X35000000Y10000000D01*",
  "%TD*%",
  "%TO.C,FID1*%",
  "X5000000Y5000000D03*",
  "%TD*%",
  "M02*",
].join("\\n");
const topCu = [
  "%TF.FileFunction,Copper,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%ADD10C,1.0*%",
  "D10*",
  "%TO.P,X2,1*%",
  "X20000000Y10000000D03*",
  "%TO.P,X2,2*%",
  "X24000000Y10000000D03*",
  "%TO.P,P1,1*%",
  "X10000000Y10000000D03*",
  "%TO.P,P1,2*%",
  "X12000000Y10000000D03*",
  "%TO.P,U2,MTG*%",
  "X30000000Y20000000D03*",
  "%TD*%",
  "M02*",
].join("\\n");
const fab = {
  name: "non_x3_priority",
  isGerberSet: true,
  files: [
    mkFile("board-B_Mask.gbs", bMask),
    mkFile("board-Bottom.gbl", botCu),
    mkFile("board-F_SilkS.gto", fSilk),
    mkFile("board-Top.gtl", topCu),
  ],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const byRef = Object.fromEntries(res.pcb.components.map((c) => [c.refdes, { side: c.side, bbox: c.bbox }]));
  console.log(JSON.stringify(byRef));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        # X2: B_Mask sorted before Top, but Top copper wins for side & F_SilkS does not inflate bbox
        self.assertEqual(payload["X2"]["side"], "top")
        self.assertEqual(payload["X2"]["bbox"], [19.5, 9.5, 24.5, 10.5])
        # P1: equal pins on Top and Bottom copper -> defaults to top
        self.assertEqual(payload["P1"]["side"], "top")
        # U2: 2 pins on Bottom copper vs 1 pin on Top copper -> resolves to bot
        self.assertEqual(payload["U2"]["side"], "bot")
        # FID1: silkscreen-only fallback keeps its side and bounds
        self.assertEqual(payload["FID1"]["side"], "top")
        self.assertEqual(payload["FID1"]["bbox"], [4.9, 4.9, 5.1, 5.1])

    def test_fine_pitch_rect_pads_do_not_bleed_nets_in_bfs(self) -> None:
        script = (
            _node_prelude()
            + """
// 0.5 mm pitch connector: 0.8 x 0.3 mm rectangular pads (0.2 mm gap)
// Old circular max(w, h) radius reached 0.5335 mm and bridged GND onto DPHY_N!
const topCu = [
  "%TF.FileFunction,Copper,L1,Top*%",
  "%FSLAX46Y46*%",
  "%MOMM*%",
  "%TA.AperFunction,SMDPad,CuDef*%",
  "%ADD10R,0.8X0.3*%",
  "%TA.AperFunction,Conductor*%",
  "%ADD11C,0.127*%",
  "D10*",
  "%TO.N,GND*%",
  "%TO.P,J1,1*%",
  "X10000000Y10000000D03*",
  "%TO.N,DPHY_N*%",
  "%TO.P,J1,2*%",
  "X10000000Y10500000D03*",
  "%TD*%",
  "D11*",
  "G01*",
  // Trace exiting DPHY_N pad center to the left (0.5 mm from GND center, 0.35 mm from GND edge)
  "X10000000Y10500000D02*",
  "X8000000Y10500000D01*",
  // Trace exiting GND pad center to the left
  "X10000000Y10000000D02*",
  "X8000000Y10000000D01*",
  "M02*",
].join("\\n");
const fab = {
  name: "fine_pitch_bfs",
  isGerberSet: true,
  files: [mkFile("board-F_Cu.gtl", topCu)],
};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {
  const lyr = res.pcb.layers[0];
  const nets = res.pcb.nets;
  console.log(JSON.stringify({
    line0Net: nets[lyr.lines[0][5]],
    line1Net: nets[lyr.lines[1][5]],
  }));
}).catch((e) => { console.error(e); process.exit(1); });
"""
        )
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["line0Net"], "DPHY_N")
        self.assertEqual(payload["line1Net"], "GND")


if __name__ == "__main__":
    unittest.main()
