"""Regression tests for schematic PDF wire/symbol color separation and segmented IC border detection."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _run_node(script: str) -> subprocess.CompletedProcess[str]:
    if not shutil.which("node"):
        raise unittest.SkipTest("node is required to execute processor.js tests")
    return subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        check=False,
    )


class SchematicWireColorAndRectTests(unittest.TestCase):
    def test_kicad_color_separation_and_segmented_symbol_box_keep_nets_separate(self) -> None:
        script = f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const WorkerGlobalScope = {{ [Symbol.hasInstance]: () => true }};
const ctx = {{
  WorkerGlobalScope,
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
  postMessage: (m) => {{
    if (m.id === 2) {{
      console.log(JSON.stringify(m));
      process.exit(m.ok ? 0 : 1);
    }}
  }},
}};
ctx.globalThis = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx);

const OPS = {{
  save: 10,
  restore: 11,
  transform: 12,
  constructPath: 91,
  stroke: 20,
  moveTo: 13,
  lineTo: 14,
  setStrokeRGBColor: 59,
  setFillRGBColor: 58,
  setDash: 15,
}};

ctx.onmessage({{
  data: {{
    id: 1,
    cmd: "initSchContext",
    OPS,
    validComps: ["U1"],
    validNets: ["NET_A", "NET_B"],
    compPinsEntries: [["U1", [
      {{ pin: "1", port: "IN_A", net: "NET_A" }},
      {{ pin: "2", port: "IN_B", net: "NET_B" }},
      {{ pin: "3", port: "OUT", net: "NET_B" }},
    ]]],
  }},
}});

const fnArray = [];
const argsArray = [];
const pushLine = (x1, y1, x2, y2, rgb, dashed = false) => {{
  fnArray.push(OPS.setStrokeRGBColor);
  argsArray.push([rgb]);
  fnArray.push(OPS.setDash);
  argsArray.push([dashed ? [4, 4] : [], 0]);
  fnArray.push(OPS.constructPath, OPS.stroke);
  argsArray.push([[[OPS.moveTo, OPS.lineTo], [x1, y1, x2, y2]]][0], []);
}};

const RED = [132, 0, 0];
const GREEN = [0, 132, 0];
const BLUE = [0, 0, 194];

// Segmented multi-unit IC box U1A: [200, 100] -> [300, 220], left/right split into 3 pieces each
pushLine(200, 220, 300, 220, RED); // top
pushLine(200, 100, 300, 100, RED); // bottom
pushLine(200, 140, 300, 140, RED); // internal divider 1
pushLine(200, 180, 300, 180, RED); // internal divider 2
pushLine(200, 100, 200, 140, RED); // left seg 1
pushLine(200, 140, 200, 180, RED); // left seg 2
pushLine(200, 180, 200, 220, RED); // left seg 3
pushLine(300, 100, 300, 140, RED); // right seg 1
pushLine(300, 140, 300, 180, RED); // right seg 2
pushLine(300, 180, 300, 220, RED); // right seg 3

// Pin stubs in red
pushLine(180, 200, 200, 200, RED); // pin 1 stub
pushLine(180, 120, 200, 120, RED); // pin 2 stub
pushLine(300, 160, 320, 160, RED); // pin 3 stub

// Dashed blue graphic line crossing both green wires (must NOT short them!)
pushLine(140, 100, 140, 240, BLUE, true);

// Two separate green wires touching pin 1 (NET_A) and pin 2 (NET_B)
pushLine(100, 200, 180, 200, GREEN);
pushLine(100, 200, 100, 230, GREEN);
pushLine(120, 200, 120, 215, GREEN);
pushLine(100, 120, 180, 120, GREEN);
pushLine(100, 120, 100, 90, GREEN);
pushLine(120, 120, 120, 105, GREEN);

ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{ fnArray, argsArray }},
    textContent: {{
      items: [
        {{ str: "U1A", transform: [10, 0, 0, 10, 205, 226], width: 20, height: 10 }},
        {{ str: "1", transform: [6, 0, 0, 6, 188, 202], width: 5, height: 6 }},
        {{ str: "2", transform: [6, 0, 0, 6, 188, 122], width: 5, height: 6 }},
        {{ str: "3", transform: [6, 0, 0, 6, 305, 162], width: 5, height: 6 }},
        {{ str: "NET_A", transform: [8, 0, 0, 8, 110, 204], width: 28, height: 8 }},
        {{ str: "NET_B", transform: [8, 0, 0, 8, 110, 124], width: 28, height: 8 }},
      ],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        resp = json.loads(proc.stdout.strip().splitlines()[-1])
        payload = resp.get("result", {})
        wires = payload.get("wires", [])
        pins = payload.get("pins", [])
        net_names = {w["net"] for w in wires}
        self.assertIn("NET_A", net_names, f"Expected NET_A in {wires}")
        self.assertIn("NET_B", net_names, f"Expected NET_B in {wires}")
        pin_map = {(p["ref"], p["pin"]): p["net"] for p in pins}
        self.assertEqual(pin_map.get(("U1", "1")), "NET_A", f"Expected U1.1->NET_A in {pins}")
        self.assertEqual(pin_map.get(("U1", "2")), "NET_B", f"Expected U1.2->NET_B in {pins}")
        for w in wires:
            for s in w["segs"]:
                # No symbol box border (x=200 or x=300) or dashed blue line (x=140) should leak into wire segments.
                is_box_border = (abs(s[0] - 200) < 1 and abs(s[2] - 200) < 1) or (abs(s[0] - 300) < 1 and abs(s[2] - 300) < 1)
                is_blue_dashed = abs(s[0] - 140) < 1 and abs(s[2] - 140) < 1
                self.assertFalse(is_box_border, f"Symbol box border leaked into {w['net']}: {s}")
                self.assertFalse(is_blue_dashed, f"Blue dashed line leaked into {w['net']}: {s}")

    def test_monochrome_segmented_symbol_box_still_detected(self) -> None:
        script = f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const WorkerGlobalScope = {{ [Symbol.hasInstance]: () => true }};
const ctx = {{
  WorkerGlobalScope,
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
  postMessage: (m) => {{
    if (m.id === 2) {{
      console.log(JSON.stringify(m));
      process.exit(m.ok ? 0 : 1);
    }}
  }},
}};
ctx.globalThis = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx);

const OPS = {{ save: 10, restore: 11, transform: 12, constructPath: 91, stroke: 20, moveTo: 13, lineTo: 14 }};
ctx.onmessage({{
  data: {{
    id: 1,
    cmd: "initSchContext",
    OPS,
    validComps: ["U1"],
    validNets: ["SIG1", "SIG2"],
    compPinsEntries: [["U1", [
      {{ pin: "1", port: "", net: "SIG1" }},
      {{ pin: "2", port: "", net: "SIG2" }},
      {{ pin: "3", port: "", net: "SIG2" }},
    ]]],
  }},
}});

const fnArray = [];
const argsArray = [];
const pushLine = (x1, y1, x2, y2) => {{
  fnArray.push(OPS.constructPath, OPS.stroke);
  argsArray.push([[OPS.moveTo, OPS.lineTo], [x1, y1, x2, y2]], []);
}};

// Monochrome segmented IC box U1 (no color ops at all)
pushLine(200, 220, 300, 220);
pushLine(200, 100, 300, 100);
pushLine(200, 160, 300, 160); // divider
pushLine(200, 100, 200, 160); // left seg 1
pushLine(200, 160, 200, 220); // left seg 2
pushLine(300, 100, 300, 160); // right seg 1
pushLine(300, 160, 300, 220); // right seg 2
pushLine(180, 200, 200, 200); // pin 1 stub
pushLine(180, 120, 200, 120); // pin 2 stub
pushLine(100, 200, 180, 200); // SIG1 wire
pushLine(100, 120, 180, 120); // SIG2 wire

ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{ fnArray, argsArray }},
    textContent: {{
      items: [
        {{ str: "U1", transform: [10, 0, 0, 10, 205, 226], width: 15, height: 10 }},
        {{ str: "1", transform: [6, 0, 0, 6, 188, 202], width: 5, height: 6 }},
        {{ str: "2", transform: [6, 0, 0, 6, 188, 122], width: 5, height: 6 }},
        {{ str: "SIG1", transform: [8, 0, 0, 8, 110, 204], width: 22, height: 8 }},
        {{ str: "SIG2", transform: [8, 0, 0, 8, 110, 124], width: 22, height: 8 }},
      ],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        resp = json.loads(proc.stdout.strip().splitlines()[-1])
        payload = resp.get("result", {})
        wires = payload.get("wires", [])
        pins = payload.get("pins", [])
        net_names = {w["net"] for w in wires}
        self.assertIn("SIG1", net_names, f"Expected SIG1 in {wires}")
        self.assertIn("SIG2", net_names, f"Expected SIG2 in {wires}")
        pin_map = {(p["ref"], p["pin"]): p["net"] for p in pins}
        self.assertEqual(pin_map.get(("U1", "1")), "SIG1", f"Expected U1.1->SIG1 in {pins}")
        self.assertEqual(pin_map.get(("U1", "2")), "SIG2", f"Expected U1.2->SIG2 in {pins}")

    def test_parenthesized_net_labels_and_parallel_green_bus_wires_preserved(self) -> None:
        script = f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const WorkerGlobalScope = {{ [Symbol.hasInstance]: () => true }};
const ctx = {{
  WorkerGlobalScope,
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
  postMessage: (m) => {{
    if (m.id === 2) {{
      console.log(JSON.stringify(m));
      process.exit(m.ok ? 0 : 1);
    }}
  }},
}};
ctx.globalThis = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx);

const OPS = {{
  save: 10,
  restore: 11,
  transform: 12,
  constructPath: 91,
  stroke: 20,
  moveTo: 13,
  lineTo: 14,
  setStrokeRGBColor: 59,
}};

ctx.onmessage({{
  data: {{
    id: 1,
    cmd: "initSchContext",
    OPS,
    validComps: ["U1"],
    validNets: ["/(U1.G1)LCD.D2.B5", "/(U1.G2)LCD.D1.B4", "/(U1.A16)MMC0.D0"],
    compPinsEntries: [["U1", [
      {{ pin: "G1", port: "LCD2", net: "/(U1.G1)LCD.D2.B5" }},
      {{ pin: "G2", port: "LCD1", net: "/(U1.G2)LCD.D1.B4" }},
      {{ pin: "A16", port: "MMC0", net: "/(U1.A16)MMC0.D0" }},
    ]]],
  }},
}});

const fnArray = [];
const argsArray = [];
const pushLine = (x1, y1, x2, y2, rgb) => {{
  fnArray.push(OPS.setStrokeRGBColor, OPS.constructPath, OPS.stroke);
  argsArray.push([rgb], [[OPS.moveTo, OPS.lineTo], [x1, y1, x2, y2]], []);
}};

const RED = [132, 0, 0];
const GREEN = [0, 132, 0];

// >= 5 red symbol lines so hasGreenWirePalette is active
pushLine(200, 100, 300, 100, RED);
pushLine(200, 200, 300, 200, RED);
pushLine(200, 100, 200, 200, RED);
pushLine(300, 100, 300, 200, RED);
pushLine(200, 150, 300, 150, RED);

// 6 parallel short green bus wires (len=10.8, gap=7.2) that previously got misclassified as capacitor plates
pushLine(320, 120.0, 330.8, 120.0, GREEN);
pushLine(320, 127.2, 330.8, 127.2, GREEN);
pushLine(320, 134.4, 330.8, 134.4, GREEN);
pushLine(320, 141.6, 330.8, 141.6, GREEN);
pushLine(320, 148.8, 330.8, 148.8, GREEN);
pushLine(320, 156.0, 330.8, 156.0, GREEN);

// Separate MMC0 green wire
pushLine(320, 185.0, 380.0, 185.0, GREEN);

ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{ fnArray, argsArray }},
    textContent: {{
      items: [
        {{ str: "(U1.G1)LCD.D2.B5", transform: [5, 0, 0, 5, 332, 120], width: 50, height: 5 }},
        {{ str: "(U1.G2)LCD.D1.B4", transform: [5, 0, 0, 5, 332, 127.2], width: 50, height: 5 }},
        {{ str: "(U1.A16)MMC0.D0", transform: [5, 0, 0, 5, 332, 185], width: 50, height: 5 }},
      ],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        wires = json.loads(proc.stdout.strip().splitlines()[-1]).get("result", {}).get("wires", [])
        net_names = {w["net"] for w in wires}
        self.assertIn("/(U1.G1)LCD.D2.B5", net_names, f"Parallel green LCD wire lost or label split: {wires}")
        self.assertIn("/(U1.G2)LCD.D1.B4", net_names, f"Parallel green LCD wire lost or label split: {wires}")
        self.assertIn("/(U1.A16)MMC0.D0", net_names, f"Parenthesized MMC0 net label lost: {wires}")

    def test_kicad_overbar_prefix_aliasing_matches_only_when_unambiguous(self) -> None:
        script = f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const WorkerGlobalScope = {{ [Symbol.hasInstance]: () => true }};
const ctx = {{
  WorkerGlobalScope,
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
  postMessage: (m) => {{
    if (m.id === 2) {{
      console.log(JSON.stringify(m));
      process.exit(m.ok ? 0 : 1);
    }}
  }},
}};
ctx.globalThis = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx);

const OPS = {{
  save: 10, restore: 11, transform: 12, constructPath: 91, stroke: 20, moveTo: 13, lineTo: 14, setStrokeRGBColor: 59,
}};
ctx.onmessage({{
  data: {{
    id: 1,
    cmd: "initSchContext",
    OPS,
    validComps: [],
    validNets: ["/(U1.A8)AIN0~{{1.8V}}", "/(U1.F2)AIN6~{{3.3V}}", "AMB_SIG~{{1.8V}}", "AMB_SIG~{{3.3V}}"],
    compPinsEntries: [],
  }},
}});
const fnArray = [];
const argsArray = [];
const pushLine = (x1, y1, x2, y2, rgb) => {{
  fnArray.push(OPS.setStrokeRGBColor, OPS.constructPath, OPS.stroke);
  argsArray.push([rgb], [[OPS.moveTo, OPS.lineTo], [x1, y1, x2, y2]], []);
}};
const GREEN = [0, 132, 0];
pushLine(100, 120, 180, 120, GREEN);
pushLine(100, 180, 180, 180, GREEN);
pushLine(100, 240, 180, 240, GREEN);

ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{ fnArray, argsArray }},
    textContent: {{
      items: [
        {{ str: "(U1.A8)AIN0", transform: [5, 0, 0, 5, 110, 122], width: 40, height: 5 }},
        {{ str: "(U1.F2)AIN6", transform: [5, 0, 0, 5, 110, 182], width: 40, height: 5 }},
        {{ str: "AMB_SIG", transform: [5, 0, 0, 5, 110, 242], width: 35, height: 5 }},
      ],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        wires = json.loads(proc.stdout.strip().splitlines()[-1]).get("result", {}).get("wires", [])
        net_names = {w["net"] for w in wires}
        self.assertIn("/(U1.A8)AIN0~{1.8V}", net_names, f"Missing AIN0 overbar net in {wires}")
        self.assertIn("/(U1.F2)AIN6~{3.3V}", net_names, f"Missing AIN6 overbar net in {wires}")
        self.assertNotIn("AMB_SIG~{1.8V}", net_names, "Ambiguous overbar prefix must not resolve")
        self.assertNotIn("AMB_SIG~{3.3V}", net_names, "Ambiguous overbar prefix must not resolve")

    def test_open_bottom_split_ic_box_and_two_pass_label_voting(self) -> None:
        script = f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const WorkerGlobalScope = {{ [Symbol.hasInstance]: () => true }};
const ctx = {{
  WorkerGlobalScope,
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
  postMessage: (m) => {{
    if (m.id === 2) {{
      console.log(JSON.stringify(m));
      process.exit(m.ok ? 0 : 1);
    }}
  }},
}};
ctx.globalThis = ctx;
ctx.self = ctx;
vm.runInNewContext(code, ctx);

const OPS = {{ save: 10, restore: 11, transform: 12, constructPath: 91, stroke: 20, moveTo: 13, lineTo: 14 }};
ctx.onmessage({{
  data: {{
    id: 1,
    cmd: "initSchContext",
    OPS,
    validComps: ["U1"],
    validNets: ["DIR1", "VCCA", "SIG_A", "DIST_ONLY", "NOISE_FAR"],
    compPinsEntries: [["U1", [
      {{ pin: "1", port: "DIR1", net: "DIR1" }},
      {{ pin: "2", port: "DIR2", net: "DIR1" }},
      {{ pin: "15", port: "VCCA", net: "VCCA" }},
      {{ pin: "16", port: "VCCB", net: "VCCA" }},
      {{ pin: "3", port: "A1", net: "SIG_A" }},
      {{ pin: "4", port: "A2", net: "SIG_A" }},
      {{ pin: "13", port: "B1", net: "SIG_A" }},
      {{ pin: "14", port: "B2", net: "SIG_A" }},
    ]]],
  }},
}});

const fnArray = [];
const argsArray = [];
const pushLine = (x1, y1, x2, y2) => {{
  fnArray.push(OPS.constructPath, OPS.stroke);
  argsArray.push([[OPS.moveTo, OPS.lineTo], [x1, y1, x2, y2]], []);
}};

// 3-sided open-bottom top IC box [200..286, 300..380] (no bottom line!)
pushLine(200, 300, 200, 380);
pushLine(200, 380, 286, 380);
pushLine(286, 300, 286, 380);
// 4 stubs on top box
pushLine(175, 360, 200, 360);
pushLine(175, 340, 200, 340);
pushLine(286, 360, 311, 360);
pushLine(286, 340, 311, 340);
// External wires on top box
pushLine(120, 360, 175, 360);
pushLine(311, 360, 366, 360);

// Stacked closed sub-box [200..286, 220..285] (refdes U1 is above top box, > 85pt away!)
pushLine(200, 220, 286, 220);
pushLine(200, 285, 286, 285);
pushLine(200, 220, 200, 285);
pushLine(286, 220, 286, 285);
// 4 stubs on lower sub-box
pushLine(175, 265, 200, 265);
pushLine(175, 245, 200, 245);
pushLine(286, 265, 311, 265);
pushLine(286, 245, 311, 245);
pushLine(120, 265, 175, 265);

// Distant unlabeled wire: label DIST_ONLY is 26pt above it (must still resolve!)
pushLine(420, 150, 480, 150);

// Labeled wire: DIR1 at 2pt above; NOISE_FAR at 28pt below (must NOT pollute DIR1!)
// Already tested via (120,360)->(175,360) with NOISE_FAR at y=330? Put dedicated wire at y=460
pushLine(420, 460, 480, 460);

ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{ fnArray, argsArray }},
    textContent: {{
      items: [
        {{ str: "U1", transform: [10, 0, 0, 10, 210, 392], width: 15, height: 10 }},
        {{ str: "1", transform: [6, 0, 0, 6, 185, 362], width: 5, height: 6 }},
        {{ str: "2", transform: [6, 0, 0, 6, 185, 342], width: 5, height: 6 }},
        {{ str: "16", transform: [6, 0, 0, 6, 290, 362], width: 8, height: 6 }},
        {{ str: "15", transform: [6, 0, 0, 6, 290, 342], width: 8, height: 6 }},
        {{ str: "3", transform: [6, 0, 0, 6, 185, 267], width: 5, height: 6 }},
        {{ str: "4", transform: [6, 0, 0, 6, 185, 247], width: 5, height: 6 }},
        {{ str: "14", transform: [6, 0, 0, 6, 290, 267], width: 8, height: 6 }},
        {{ str: "13", transform: [6, 0, 0, 6, 290, 247], width: 8, height: 6 }},
        {{ str: "DIR1", transform: [7, 0, 0, 7, 130, 363], width: 20, height: 7 }},
        {{ str: "VCCA", transform: [7, 0, 0, 7, 320, 363], width: 20, height: 7 }},
        {{ str: "SIG_A", transform: [7, 0, 0, 7, 130, 268], width: 24, height: 7 }},
        {{ str: "DIST_ONLY", transform: [7, 0, 0, 7, 430, 176], width: 40, height: 7 }},
        {{ str: "DIR1", transform: [7, 0, 0, 7, 430, 462], width: 20, height: 7 }},
        {{ str: "NOISE_FAR", transform: [7, 0, 0, 7, 430, 488], width: 40, height: 7 }},
      ],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1]).get("result", {})
        wires = payload.get("wires", [])
        pins = payload.get("pins", [])
        net_names = {w["net"] for w in wires}
        self.assertIn("DIR1", net_names)
        self.assertIn("VCCA", net_names)
        self.assertIn("SIG_A", net_names)
        self.assertIn("DIST_ONLY", net_names, "Distant fallback label must still seed unlabeled wire")
        self.assertNotIn("NOISE_FAR", net_names, "Distant label must not override/bleed onto labeled wire")
        pin_nums = {p["pin"] for p in pins if p["ref"] == "U1"}
        self.assertTrue({"1", "16", "3", "14"}.issubset(pin_nums), f"Expected split-box pins in {pin_nums}")


if __name__ == "__main__":
    unittest.main()
