"""Tests for spatial hash grid coordinate bounds and cell-count caps in processor.js."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _run_node(script: str, max_old_space_mb: int = 96, timeout_s: int = 6) -> subprocess.CompletedProcess[str]:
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


class SpatialGridBoundsTests(unittest.TestCase):
    def test_gerber_huge_aperture_does_not_oom(self) -> None:
        script = f"""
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

const gtl = "%FSLAX24Y24*%\\n%MOMM*%\\n%ADD10C,100000.0*%\\nD10*\\nX0Y0D03*\\nM02*\\n";
const ipc = "P  JOB   TEST\\nP  UNITS CUST 0\\n327NET1          R1    -1   D0000PA01X+000000Y+000000X0000Y0000R000 S0\\n999\\n";
const mkFile = (name, text) => ({{
  name,
  text: async () => text,
  arrayBuffer: async () => new TextEncoder().encode(text).buffer,
}});
const fab = {{
  name: "oom_gerber",
  isGerberSet: true,
  files: [mkFile("board.gtl", gtl), mkFile("board.d356", ipc)],
}};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {{
  const pad = res.pcb.layers[0].pads[0];
  console.log(JSON.stringify({{ layers: res.pcb.layers.length, nets: res.pcb.nets, padW: pad[3], padH: pad[4] }}));
}}).catch((e) => {{
  console.error(e);
  process.exit(1);
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["layers"], 1)
        self.assertIn("NET1", payload["nets"])
        self.assertLessEqual(payload["padW"], 500)
        self.assertLessEqual(payload["padH"], 500)

    def test_gerber_extreme_coords_and_macro_do_not_oom(self) -> None:
        script = f"""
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

const gtl = [
  "%FSLAX64Y64*%",
  "%MOMM*%",
  "%AMHUGE*1,1,999999,0,0*%",
  "%ADD10HUGE*%",
  "%ADD11C,0.2*%",
  "D10*",
  "X0Y0D03*",
  "D11*",
  "X0Y0D02*",
  "X9999999999Y9999999999D01*",
  "M02*",
].join("\\n");
const ipc = "P  JOB   TEST\\nP  UNITS CUST 0\\n327NET1          R1    -1   D0000PA01X+000000Y+000000X0000Y0000R000 S0\\n999\\n";
const mkFile = (name, text) => ({{
  name,
  text: async () => text,
  arrayBuffer: async () => new TextEncoder().encode(text).buffer,
}});
const fab = {{
  name: "extreme_gerber",
  isGerberSet: true,
  files: [mkFile("board.gtl", gtl), mkFile("board.d356", ipc)],
}};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {{
  console.log(JSON.stringify({{ layers: res.pcb.layers.length, padW: res.pcb.layers[0].pads[0][3] }}));
}}).catch((e) => {{
  console.error(e);
  process.exit(1);
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(payload["layers"], 1)
        self.assertLessEqual(payload["padW"], 500)

    def test_normal_gerber_net_propagation_preserved(self) -> None:
        script = f"""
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

const gtl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10C,1.0*%",
  "%ADD11C,0.25*%",
  "D10*",
  "X0Y0D03*",
  "X100000Y0D03*",
  "D11*",
  "X0Y0D02*",
  "X100000Y0D01*",
  "M02*",
].join("\\n");
const gbl = [
  "%FSLAX34Y34*%",
  "%MOMM*%",
  "%ADD10C,1.0*%",
  "D10*",
  "X100000Y0D03*",
  "M02*",
].join("\\n");
const ipc = "P  JOB   TEST\\nP  UNITS CUST 0\\n327NET1          R1    -1   D0000PA01X+000000Y+000000X0000Y0000R000 S0\\n999\\n";
const mkFile = (name, text) => ({{
  name,
  text: async () => text,
  arrayBuffer: async () => new TextEncoder().encode(text).buffer,
}});
const fab = {{
  name: "valid_gerber",
  isGerberSet: true,
  files: [mkFile("board.gtl", gtl), mkFile("board.gbl", gbl), mkFile("board.d356", ipc)],
}};
ctx.__XPROBE_PROCESSOR__.parseFabricationFile(fab).then((res) => {{
  const top = res.pcb.layers.find((l) => l.side === "top");
  const bot = res.pcb.layers.find((l) => l.side === "bot");
  console.log(JSON.stringify({{
    nets: res.pcb.nets,
    topPadNets: top.pads.map((p) => p[6]),
    topLineNets: top.lines.map((s) => s[5]),
    botPadNets: bot.pads.map((p) => p[6]),
  }}));
}}).catch((e) => {{
  console.error(e);
  process.exit(1);
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        net_idx = payload["nets"].index("NET1")
        self.assertEqual(payload["topPadNets"], [net_idx, net_idx])
        self.assertEqual(payload["topLineNets"], [net_idx])
        # Second pad at (10, 0) on top layer gets NET1 via BFS, while bottom pad at (10, 0) was checked before BFS
        self.assertEqual(len(payload["botPadNets"]), 1)

    def test_schematic_extreme_horizontal_and_diagonal_segments_do_not_oom(self) -> None:
        script = f"""
const fs = require("fs");
const vm = require("vm");
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, "utf8");
const WorkerGlobalScope = {{ [Symbol.hasInstance]: () => true }};
const responses = [];
const ctx = {{
  WorkerGlobalScope,
  console, Math, Date, Map, Set, WeakMap, Array, Object, Number, String, Boolean, RegExp, Error, TypeError, RangeError,
  Uint8Array, Uint16Array, Uint32Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
  TextDecoder, TextEncoder, Promise, JSON, parseInt, parseFloat, isNaN, isFinite,
  setTimeout, clearTimeout,
  postMessage: (m) => {{
    responses.push(m);
    if (m.id === 3) {{
      console.log(JSON.stringify(responses));
      process.exit(responses.every((r) => r.ok) ? 0 : 1);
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
    validComps: ["R1"],
    validNets: ["NET1"],
    compPinsEntries: [["R1", new Map([["1", "NET1"]])]],
  }},
}});
// Huge horizontal segment: (100, 100) -> (100000000, 100)
ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{
      fnArray: [OPS.constructPath, OPS.stroke],
      argsArray: [[[OPS.moveTo, OPS.lineTo], [100, 100, 100000000, 100]], []],
    }},
    textContent: {{
      items: [{{ str: "R1", transform: [10, 0, 0, 10, 100, 100], width: 12, height: 10 }}],
    }},
  }},
}});
// Huge diagonal segment: (100, 100) -> (100000, 100000)
ctx.onmessage({{
  data: {{
    id: 3,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{
      fnArray: [OPS.constructPath, OPS.stroke],
      argsArray: [[[OPS.moveTo, OPS.lineTo], [100, 100, 100000, 100000]], []],
    }},
    textContent: {{
      items: [{{ str: "R1", transform: [10, 0, 0, 10, 100, 100], width: 12, height: 10 }}],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        responses = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(len(responses), 3)
        self.assertTrue(all(r["ok"] for r in responses))

    def test_normal_schematic_wire_detection_and_clipping_preserved(self) -> None:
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
    validComps: ["R1"],
    validNets: ["VCC"],
    compPinsEntries: [["R1", new Map([["1", "VCC"]])]],
  }},
}});
ctx.onmessage({{
  data: {{
    id: 2,
    cmd: "analyzePage",
    pw: 612,
    ph: 792,
    opList: {{
      fnArray: [OPS.constructPath, OPS.stroke, OPS.constructPath, OPS.stroke],
      argsArray: [
        [[OPS.moveTo, OPS.lineTo], [100, 300, 260, 300]], [],
        [[OPS.moveTo, OPS.lineTo], [260, 300, 100000, 300]], [],
      ],
    }},
    textContent: {{
      items: [
        {{ str: "VCC", transform: [10, 0, 0, 10, 140, 304], width: 20, height: 10 }},
      ],
    }},
  }},
}});
"""
        proc = _run_node(script)
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
        msg = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(msg["ok"])
        wires = msg["result"]["wires"]
        self.assertEqual(len(wires), 1)
        self.assertEqual(wires[0]["net"], "VCC")
        # All returned segment endpoints must be clipped within [0, 612] x [0, 792]
        for seg in wires[0]["segs"]:
            self.assertGreaterEqual(seg[0], 0)
            self.assertLessEqual(seg[0], 612)
            self.assertGreaterEqual(seg[2], 0)
            self.assertLessEqual(seg[2], 612)
            self.assertGreaterEqual(seg[1], 0)
            self.assertLessEqual(seg[1], 792)
            self.assertGreaterEqual(seg[3], 0)
            self.assertLessEqual(seg[3], 792)


if __name__ == "__main__":
    unittest.main()
