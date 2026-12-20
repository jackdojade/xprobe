"""Tests for spatial grid indexing and invariant map hoisting in analyzeSchematicPage."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"

NODE_HARNESS = r"""
const fs = require('node:fs');
const vm = require('node:vm');
const { performance } = require('node:perf_hooks');

const processorPath = process.argv[1];

const OPS = {
  save: 10,
  restore: 11,
  transform: 12,
  moveTo: 13,
  lineTo: 14,
  curveTo: 15,
  curveTo2: 16,
  curveTo3: 17,
  closePath: 18,
  rectangle: 19,
  stroke: 20,
  closeStroke: 21,
  fill: 22,
  eoFill: 23,
  fillStroke: 24,
  eoFillStroke: 25,
  closeFillStroke: 26,
  closeEOFillStroke: 27,
  constructPath: 91,
};

function loadProcessorWorker() {
  const code = fs.readFileSync(processorPath, 'utf8');
  const pending = new Map();
  let nextId = 1;
  const sandbox = {
    console,
    Math,
    Date,
    Set,
    Map,
    Array,
    Object,
    String,
    Number,
    Boolean,
    RegExp,
    Error,
    Int32Array,
    Float32Array,
    Float64Array,
    Uint8Array,
    Uint16Array,
    Uint32Array,
    ArrayBuffer,
    TextDecoder,
    TextEncoder,
    Promise,
    postMessage(msg) {
      const entry = pending.get(msg.id);
      if (entry) {
        pending.delete(msg.id);
        if (msg.ok) entry.resolve(msg.result);
        else entry.reject(new Error(msg.error || 'Worker error'));
      }
    },
  };
  sandbox.globalThis = sandbox;
  sandbox.self = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(
    'class WorkerGlobalScope { static [Symbol.hasInstance](x) { return x === globalThis; } } globalThis.WorkerGlobalScope = WorkerGlobalScope;',
    ctx
  );
  vm.runInContext(code, ctx, { filename: processorPath });

  return (cmd, payload) =>
    new Promise((resolve, reject) => {
      const id = nextId++;
      pending.set(id, { resolve, reject });
      sandbox.onmessage({ data: { id, cmd, ...payload } });
    });
}

function makeHelpers(fnArray, argsArray, textItems) {
  const addLine = (x1, y1, x2, y2) => {
    fnArray.push(OPS.constructPath, OPS.stroke);
    argsArray.push([[OPS.moveTo, OPS.lineTo], [x1, y1, x2, y2]], []);
  };
  const addRect = (x, y, w, h) => {
    fnArray.push(OPS.constructPath, OPS.stroke);
    argsArray.push([[OPS.rectangle], [x, y, w, h]], []);
  };
  const addText = (str, x, y, fontH = 8) => {
    textItems.push({
      str,
      transform: [fontH, 0, 0, fontH, x, y],
      width: str.length * fontH * 0.55,
      height: fontH,
    });
  };
  return { addLine, addRect, addText };
}

function buildSyntheticSheet(numICs, passivesPerIC = 10) {
  const cols = Math.ceil(Math.sqrt(numICs));
  const rows = Math.ceil(numICs / cols);
  const cellW = 420;
  const cellH = 320;
  const pw = Math.max(1200, cols * cellW + 200);
  const ph = Math.max(900, rows * cellH + 200);

  const fnArray = [];
  const argsArray = [];
  const textItems = [];
  const compPinsEntries = [];
  const validComps = ['J1'];
  const validNets = new Set(['GND', 'VCC']);
  const { addLine, addRect, addText } = makeHelpers(fnArray, argsArray, textItems);

  compPinsEntries.push(['J1', [{ pin: '1', port: 'SIG', net: 'VCC' }]]);

  let passiveIdx = 0;
  for (let ic = 0; ic < numICs; ic++) {
    const col = ic % cols;
    const row = Math.floor(ic / cols);
    const ox = 80 + col * cellW;
    const oy = 100 + row * cellH;
    const ref = `U${ic + 1}`;
    validComps.push(ref);

    const bx = ox + 40;
    const by = oy + 40;
    const bw = 90;
    const bh = 120;
    addRect(bx, by, bw, bh);
    // Internal, perimeter, diagonal, and smallRect shapes inside symbol box
    addLine(bx + 10, by + 20, bx + bw - 10, by + 20);
    addLine(bx, by + 10, bx, by + bh - 10);
    addLine(bx + 20, by + 40, bx + 28, by + 48);
    addRect(bx + 35, by + 50, 14, 6);
    addText(ref, bx + 10, by + bh + 8, 12);

    const pins = [];
    const pinsPerSide = 6;
    for (let p = 0; p < pinsPerSide; p++) {
      const py = by + 15 + p * 18;
      const pinNumL = p === 0 ? 'J1' : String(p + 1);
      const netL = `NET_${ic}_L${p}`;
      validNets.add(netL);
      pins.push({ pin: pinNumL, port: `PL${p}`, net: netL });
      addLine(bx - 16, py, bx, py);
      if (p < pinsPerSide - 1) addText(pinNumL, bx - 12, py + 2, 7);
      addLine(bx - 40, py, bx - 16, py);
      if (p < pinsPerSide - 1) addText(netL, bx - 38, py + 3, 7);

      const pinNumR = String(pinsPerSide + p + 1);
      const netR = `NET_${ic}_R${p}`;
      validNets.add(netR);
      pins.push({ pin: pinNumR, port: `PR${p}`, net: netR });
      addLine(bx + bw, py, bx + bw + 16, py);
      addText(pinNumR, bx + bw + 4, py + 2, 7);
      addLine(bx + bw + 16, py, bx + bw + 45, py);
      if (p === 0) addText(netR, bx + bw + 20, py + 3, 7);
    }
    compPinsEntries.push([ref, pins]);

    for (let k = 0; k < passivesPerIC; k++) {
      passiveIdx++;
      const px = bx + bw + 65 + (k % 5) * 48;
      const py = by + 10 + Math.floor(k / 5) * 55;
      const pRef = k % 3 === 0 ? `C${passiveIdx}` : `R${passiveIdx}`;
      validComps.push(pRef);

      const nA = k === 0 ? `NET_${ic}_R0` : `NET_P_${ic}_${k - 1}`;
      const nB = `NET_P_${ic}_${k}`;
      validNets.add(nA);
      validNets.add(nB);
      compPinsEntries.push([
        pRef,
        [
          { pin: '1', port: '1', net: nA },
          { pin: '2', port: '2', net: nB },
        ],
      ]);
      addText(pRef, px - 6, py + 14, 8);

      if (k % 3 === 0) {
        addLine(px - 3, py - 5, px - 3, py + 5);
        addLine(px + 3, py - 5, px + 3, py + 5);
        addLine(px - 18, py, px - 3, py);
        addLine(px + 3, py, px + 18, py);
      } else if (k % 3 === 1) {
        const pts = [
          [px - 12, py],
          [px - 9, py + 4],
          [px - 5, py - 4],
          [px - 1, py + 4],
          [px + 3, py - 4],
          [px + 7, py + 4],
          [px + 11, py],
        ];
        for (let s = 0; s < pts.length - 1; s++) {
          addLine(pts[s][0], pts[s][1], pts[s + 1][0], pts[s + 1][1]);
        }
        addLine(px - 22, py, px - 12, py);
        addLine(px + 11, py, px + 22, py);
      } else {
        addRect(px - 8, py - 3, 16, 6);
        addLine(px - 20, py, px - 8, py);
        addLine(px + 8, py, px + 20, py);
      }
    }
  }

  return {
    opList: { fnArray, argsArray },
    textContent: { items: textItems },
    pw,
    ph,
    compPinsEntries,
    validComps,
    validNets: Array.from(validNets),
  };
}

function median(arr) {
  const s = [...arr].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

(async () => {
  const callWorker = loadProcessorWorker();

  // Edge case 1: compTexts.length === 0 (only netTexts)
  {
    const fnArray = [], argsArray = [], textItems = [];
    const { addLine, addText } = makeHelpers(fnArray, argsArray, textItems);
    addLine(100, 200, 260, 200);
    addText('NET_ONLY', 140, 205, 8);
    await callWorker('initSchContext', {
      OPS,
      compPinsEntries: [],
      validComps: [],
      validNets: ['NET_ONLY'],
    });
    const out = await callWorker('analyzePage', {
      opList: { fnArray, argsArray },
      textContent: { items: textItems },
      pw: 800,
      ph: 600,
    });
    if (out.pins.length !== 0 || out.wires.length !== 1 || out.wires[0].net !== 'NET_ONLY' || out.ignoredCompBoxes.length !== 0) {
      throw new Error(`Unexpected net-only output: ${JSON.stringify(out)}`);
    }
  }

  // Edge case 2: symbolBoxes.length === 0 (only 2-pin passive)
  {
    const fnArray = [], argsArray = [], textItems = [];
    const { addLine, addRect, addText } = makeHelpers(fnArray, argsArray, textItems);
    addRect(200, 200, 16, 6);
    addLine(160, 203, 200, 203);
    addLine(216, 203, 256, 203);
    addText('R1', 202, 214, 8);
    addText('VIN', 165, 208, 7);
    await callWorker('initSchContext', {
      OPS,
      compPinsEntries: [['R1', [{ pin: '1', port: '1', net: 'VIN' }, { pin: '2', port: '2', net: 'VOUT' }]]],
      validComps: ['R1'],
      validNets: ['VIN', 'VOUT'],
    });
    const out = await callWorker('analyzePage', {
      opList: { fnArray, argsArray },
      textContent: { items: textItems },
      pw: 800,
      ph: 600,
    });
    const wireNets = new Set(out.wires.map((w) => w.net));
    if (out.pins.length !== 2 || !wireNets.has('VIN') || !wireNets.has('VOUT')) {
      throw new Error(`Unexpected passive-only output: ${JSON.stringify(out)}`);
    }
  }

  // Edge case 3: passiveBodies.length === 0 (IC only + Rule C deduction)
  {
    const sheet = buildSyntheticSheet(1, 0);
    await callWorker('initSchContext', {
      OPS,
      compPinsEntries: sheet.compPinsEntries,
      validComps: sheet.validComps,
      validNets: sheet.validNets,
    });
    const out = await callWorker('analyzePage', {
      opList: sheet.opList,
      textContent: sheet.textContent,
      pw: sheet.pw,
      ph: sheet.ph,
    });
    const wireNets = new Set(out.wires.map((w) => w.net));
    if (out.pins.length !== 12 || !wireNets.has('NET_0_L5') || out.ignoredCompBoxes.length < 1) {
      throw new Error(`Unexpected IC-only output: pins=${out.pins.length}, hasL5=${wireNets.has('NET_0_L5')}, ignored=${out.ignoredCompBoxes.length}`);
    }
  }

  // Dense sheet functional + scaling benchmark (10 ICs vs 100 ICs)
  const metrics = {};
  for (const numICs of [10, 100]) {
    const sheet = buildSyntheticSheet(numICs, 10);
    await callWorker('initSchContext', {
      OPS,
      compPinsEntries: sheet.compPinsEntries,
      validComps: sheet.validComps,
      validNets: sheet.validNets,
    });
    const first = await callWorker('analyzePage', {
      opList: sheet.opList,
      textContent: sheet.textContent,
      pw: sheet.pw,
      ph: sheet.ph,
    });
    const runs = numICs === 100 ? 5 : 7;
    const times = [];
    for (let r = 0; r < runs; r++) {
      const t0 = performance.now();
      await callWorker('analyzePage', {
        opList: sheet.opList,
        textContent: sheet.textContent,
        pw: sheet.pw,
        ph: sheet.ph,
      });
      times.push(performance.now() - t0);
    }
    metrics[numICs] = {
      medianMs: Number(median(times).toFixed(2)),
      pins: first.pins.length,
      wires: first.wires.length,
      ignored: first.ignoredCompBoxes.length,
      hasRuleCNet: first.wires.some((w) => w.net === 'NET_0_L5'),
    };
  }

  const ratio = metrics[100].medianMs / Math.max(0.01, metrics[10].medianMs);
  process.stdout.write(JSON.stringify({ ok: true, metrics, ratio: Number(ratio.toFixed(2)) }));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


class SchematicScanIndexingTests(unittest.TestCase):
    def test_processor_source_uses_spatial_grids_and_hoisted_maps(self) -> None:
        src = PROCESSOR_JS.read_text(encoding="utf-8")
        start = src.index("function analyzeSchematicPage(")
        end = src.index("function canUseProcessorWorker(")
        body = src[start:end]

        self.assertIn("compTextGrid = compTexts.length > 0 ? createGrid(32, compTexts.length) : null", body)
        self.assertIn("symbolBoxGrid = symbolBoxes.length > 0 ? createGrid(64, symbolBoxes.length) : null", body)
        self.assertIn("passiveBodyGrid = passiveBodies.length > 0 ? createGrid(64, passiveBodies.length) : null", body)

        iter_loop_idx = body.index("for (let iter = 0; iter < 8; iter++)")
        stubs_by_ref_idx = body.index("const stubsByRef = new Map();")
        nets_cache_idx = body.index("const netsByRefCache = new Map();")
        self.assertLess(stubs_by_ref_idx, iter_loop_idx, "stubsByRef must be hoisted before the iter < 8 loop")
        self.assertLess(nets_cache_idx, iter_loop_idx, "netsByRefCache must be hoisted before the iter < 8 loop")

    def test_analyze_schematic_page_edge_cases_and_subquadratic_scaling(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node is not installed in PATH")

        proc = subprocess.run(
            [node_bin, "-e", NODE_HARNESS, str(PROCESSOR_JS)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node schematic harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        data = json.loads(proc.stdout)
        self.assertTrue(data["ok"])

        m10 = data["metrics"]["10"]
        m100 = data["metrics"]["100"]
        self.assertEqual(m10["pins"], 320)
        self.assertEqual(m10["wires"], 122)
        self.assertEqual(m10["ignored"], 20)
        self.assertTrue(m10["hasRuleCNet"])

        self.assertEqual(m100["pins"], 3127)
        self.assertEqual(m100["wires"], 1167)
        self.assertEqual(m100["ignored"], 192)
        self.assertTrue(m100["hasRuleCNet"])

        # Unindexed quadratic scaling was ~22x for 10x input growth; indexed scaling is ~10x.
        self.assertLess(
            data["ratio"],
            16.0,
            f"Expected sub-quadratic scaling (<16x) for 10-IC -> 100-IC, got {data['ratio']}x ({m10['medianMs']}ms -> {m100['medianMs']}ms)",
        )


if __name__ == "__main__":
    unittest.main()
