"""Regression tests and benchmark for 3D hover coalescing, viewport rect caching,
scalar slab picking, and inactive 3D ruler overlay guarding.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


def _extract_js_block(source: str, start_marker: str) -> str:
    """Extract a balanced brace-delimited JS block starting at start_marker."""
    idx = source.index(start_marker)
    brace_start = source.index("{", idx)
    depth = 0
    in_single = False
    in_double = False
    in_template = False
    escaped = False
    i = brace_start
    n = len(source)
    while i < n:
        ch = source[i]
        if escaped:
            escaped = False
        elif ch == "\\" and (in_single or in_double or in_template):
            escaped = True
        elif in_single:
            if ch == "'":
                in_single = False
        elif in_double:
            if ch == '"':
                in_double = False
        elif in_template:
            if ch == "`":
                in_template = False
        else:
            if ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            elif ch == "`":
                in_template = True
            elif ch == "/" and i + 1 < n and source[i + 1] == "/":
                nl = source.find("\n", i)
                i = n if nl == -1 else nl
            elif ch == "/" and i + 1 < n and source[i + 1] == "*":
                end_c = source.find("*/", i + 2)
                i = n if end_c == -1 else end_c + 1
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return source[idx : i + 1]
        i += 1
    raise AssertionError(f"Unclosed block for marker: {start_marker}")


class ThreeDInteractionPerfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_single_view3d_rect_read_and_no_pick_axes_allocation(self) -> None:
        rect_calls = re.findall(r"view3dVp\.getBoundingClientRect\(\)", self.html)
        self.assertEqual(
            len(rect_calls),
            1,
            f"Expected exactly 1 view3dVp.getBoundingClientRect() call (in refresh3dVpRect), found {len(rect_calls)}",
        )
        pick_src = _extract_js_block(self.html, "function pick3dComponentAt(clientX, clientY)")
        self.assertNotIn("const axes = [", pick_src)
        self.assertIn("getCached3dRect()", pick_src)
        self.assertIn("rulerOverlayDirty: false", self.html)

        for fn_marker in (
            "function pick3dPointAt(clientX, clientY)",
            "function render3dRulerOverlay()",
            "function pick3dPcbAt(clientX, clientY)",
        ):
            fn_src = _extract_js_block(self.html, fn_marker)
            self.assertIn("getCached3dRect()", fn_src, f"{fn_marker} should use getCached3dRect()")
            self.assertNotIn("getBoundingClientRect()", fn_src, f"{fn_marker} must not call getBoundingClientRect()")

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for JS behavioral and benchmark tests")
    def test_hover_coalescing_rect_cache_ruler_guard_and_pick_equivalence(self) -> None:
        refresh_3d_src = _extract_js_block(self.html, "function refresh3dVpRect()")
        get_cached_src = _extract_js_block(self.html, "function getCached3dRect()")
        resize_3d_src = _extract_js_block(self.html, "function resize3dCanvas()")
        ruler_src = _extract_js_block(self.html, "function render3dRulerOverlay()")
        pick_comp_src = _extract_js_block(self.html, "function pick3dComponentAt(clientX, clientY)")
        vp_listeners_src = _extract_js_block(self.html, "if (view3dVp)")

        node_script = f"""
'use strict';
const assert = require('assert');
const {{ performance }} = require('perf_hooks');

// Minimal mocks for 3D viewport, canvases, rAF queue, and state
let rectReadCount = 0;
let currentRect = {{ left: 100, top: 50, width: 800, height: 600 }};
const listeners = new Map();

const view3dVp = {{
  style: {{ cursor: '' }},
  getBoundingClientRect() {{
    rectReadCount++;
    return {{ ...currentRect }};
  }},
  addEventListener(type, fn) {{
    if (!listeners.has(type)) listeners.set(type, []);
    listeners.get(type).push(fn);
  }},
  setPointerCapture() {{}},
  releasePointerCapture() {{}},
}};

function dispatch(type, ev = {{}}) {{
  const fns = listeners.get(type) || [];
  const full = {{
    pointerId: 1,
    pointerType: 'mouse',
    button: 0,
    shiftKey: false,
    clientX: 0,
    clientY: 0,
    cancelable: false,
    preventDefault() {{}},
    target: {{ closest() {{ return null; }} }},
    ...ev,
  }};
  for (const fn of fns) fn(full);
}}

let clearRectCount = 0;
let drawSolidWorksCount = 0;
let drawGraduatedCount = 0;
let arcCount = 0;

const rulerCtx = {{
  setTransform() {{}},
  clearRect() {{ clearRectCount++; }},
  save() {{}},
  restore() {{}},
  beginPath() {{}},
  arc() {{ arcCount++; }},
  fill() {{}},
  fillStyle: '',
}};

const view3dRulerCanvas = {{
  width: 800,
  height: 600,
  getContext() {{ return rulerCtx; }},
}};
const view3dCanvas = {{ width: 800, height: 600 }};
const view3dTip = {{
  textContent: '',
  style: {{ left: '', top: '', display: 'none' }},
}};
const view3dEmpty = {{ hidden: true, textContent: '' }};
const state = {{ pcbFilter: {{ footprints: true }} }};
const window = {{ devicePixelRatio: 1 }};

let rafNextId = 1;
const rafQueue = new Map();
let rafScheduledCount = 0;
let rafCancelledCount = 0;
function requestAnimationFrame(cb) {{
  rafScheduledCount++;
  const id = rafNextId++;
  rafQueue.set(id, cb);
  return id;
}}
function cancelAnimationFrame(id) {{
  if (rafQueue.delete(id)) rafCancelledCount++;
}}
function flushRaf() {{
  const entries = Array.from(rafQueue.entries());
  rafQueue.clear();
  for (const [, cb] of entries) cb();
}}

const rulerState = {{
  v3d: {{ active: false, p1: null, p2: null, hover: null }},
}};
const v3d = {{
  model: null,
  showModel3d: true,
  pcbScene: null,
  pendingInit: false,
  selectionUiDirty: false,
  hoverRef: '',
  hoverPcbHit: null,
  spatialTool: 'orbit',
  viewPreset: 'top',
  radius: 40,
  cur: {{ q: [0, 0, 0, 1], dist: 120, tx: 0, ty: 0, tz: 0 }},
  tgt: {{ q: [0, 0, 0, 1], dist: 120, tx: 0, ty: 0, tz: 0 }},
  lastViewProj: null,
  lastInvViewProj: null,
  rulerOverlayDirty: false,
}};

let renderRequests = 0;
function request3dRender() {{ renderRequests++; }}
function has3dScene() {{ return true; }}
function is3dViewMounted() {{ return true; }}
function upload3dModel() {{}}
function sync3dSelection() {{}}
function announceStatus() {{}}
function update3dModeButtons() {{}}
function fit3dCamera() {{}}
function selectEntity() {{}}
function clearSelection() {{}}
function isDarkCanvasContext() {{ return true; }}
function qRotVec(q, v) {{ return v.slice(); }}
function qFromAxisAngle() {{ return [0, 0, 0, 1]; }}
function qMul(a) {{ return a.slice(); }}
function qNorm(a) {{ return a.slice(); }}
function project3dToScreen(x, y, z, w, h) {{ return [w * 0.5 + x, h * 0.5 - y]; }}
function drawSolidWorksMeasurement() {{ drawSolidWorksCount++; }}
function drawGraduatedRuler() {{ drawGraduatedCount++; }}

let pickCompCalls = [];
let pickPcbCalls = 0;
let pickPointCalls = 0;

let view3dVpRect = {{ left: 0, top: 0, width: 0, height: 0 }};

{refresh_3d_src}
{get_cached_src}
{resize_3d_src}
{ruler_src}
{pick_comp_src}

const realPick3dComponentAt = pick3dComponentAt;
pick3dComponentAt = function(cx, cy) {{
  pickCompCalls.push([cx, cy]);
  return realPick3dComponentAt(cx, cy);
}};
function pick3dPcbAt() {{ pickPcbCalls++; return null; }}
function pick3dPointAt(cx, cy) {{ pickPointCalls++; return {{ x: cx, y: cy, z: 0 }}; }}

{vp_listeners_src}

// ── 1. Inactive render3dRulerOverlay: zero rect reads, zero clears ──
for (let i = 0; i < 100; i++) render3dRulerOverlay();
assert.strictEqual(rectReadCount, 0, 'Inactive ruler must not read getBoundingClientRect');
assert.strictEqual(clearRectCount, 0, 'Inactive clean ruler must not call clearRect');
assert.strictEqual(v3d.rulerOverlayDirty, false);

// ── 2. Active ruler draws, deactivation clears once, subsequent inactive frames do zero work ──
resize3dCanvas();
assert.strictEqual(rectReadCount, 1, 'resize3dCanvas should refresh cached rect once');

v3d.lastViewProj = new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
rulerState.v3d.active = true;
rulerState.v3d.p1 = {{ x: 0, y: 0, z: 0 }};
rulerState.v3d.p2 = {{ x: 10, y: 5, z: 2 }};
render3dRulerOverlay();
assert.strictEqual(rectReadCount, 1, 'Active ruler should use cached rect');
assert.strictEqual(clearRectCount, 1);
assert.strictEqual(drawSolidWorksCount, 1);
assert.strictEqual(v3d.rulerOverlayDirty, true);

// Deactivate ruler -> clears once without reading getBoundingClientRect
rulerState.v3d.active = false;
rulerState.v3d.p1 = null;
rulerState.v3d.p2 = null;
render3dRulerOverlay();
assert.strictEqual(rectReadCount, 1, 'Deactivation cleanup must not read getBoundingClientRect');
assert.strictEqual(clearRectCount, 2, 'Deactivation must clear previously drawn ruler once');
assert.strictEqual(v3d.rulerOverlayDirty, false);

// 50 more inactive frames -> 0 clears, 0 rect reads
for (let i = 0; i < 50; i++) render3dRulerOverlay();
assert.strictEqual(rectReadCount, 1);
assert.strictEqual(clearRectCount, 2);

// ── 3. Hover coalescing via rAF & zero getBoundingClientRect during pointermove ──
v3d.lastInvViewProj = new Float32Array([
  100, 0, 0, 0,
  0, 100, 0, 0,
  0, 0, 100, 0,
  0, 0, 0, 1,
]);
v3d.model = {{
  components: [
    {{ refdes: 'U1', packageName: 'QFN', bbox: [-5, -5, -5, 5, 5, 5] }},
  ],
}};

const beforeMoveRects = rectReadCount;
for (let i = 1; i <= 25; i++) {{
  dispatch('pointermove', {{ clientX: 480 + i, clientY: 330 + i }});
}}
assert.strictEqual(rafScheduledCount, 1, 'Burst of 25 pointermoves must schedule only 1 rAF');
assert.strictEqual(pickCompCalls.length, 0, 'Picking must not run synchronously inside pointermove');
assert.strictEqual(rectReadCount, beforeMoveRects, 'pointermove hover must not call getBoundingClientRect');

flushRaf();
assert.strictEqual(pickCompCalls.length, 1, 'Flushing rAF should run picking once');
assert.deepStrictEqual(pickCompCalls[0], [505, 355], 'Picking should use the latest pointer coordinates');
assert.strictEqual(rectReadCount, beforeMoveRects, 'Tooltip positioning must use cached rect');
assert.strictEqual(v3d.hoverRef, 'U1');
assert.strictEqual(view3dTip.style.display, 'block');
assert.strictEqual(view3dTip.style.left, `${{505 - 100 + 14}}px`);
assert.strictEqual(view3dTip.style.top, `${{355 - 50 + 14}}px`);

// Cancel pending hover rAF on pointerdown
dispatch('pointermove', {{ clientX: 500, clientY: 350 }});
assert.strictEqual(rafQueue.size, 1);
dispatch('pointerdown', {{ clientX: 500, clientY: 350, button: 0 }});
assert.strictEqual(rafQueue.size, 0, 'pointerdown must cancel pending hover rAF');
assert.strictEqual(rafCancelledCount, 1);
assert.strictEqual(rectReadCount, beforeMoveRects + 1, 'pointerdown should refresh cached rect');

// Pan drag uses cached rect without extra getBoundingClientRect calls
const beforePanRects = rectReadCount;
v3d.spatialTool = 'pan';
dispatch('pointerup', {{ clientX: 500, clientY: 350 }});
dispatch('pointerdown', {{ clientX: 500, clientY: 350, button: 0 }});
const afterPanDownRects = rectReadCount;
assert.strictEqual(afterPanDownRects, beforePanRects + 1);
for (let i = 0; i < 20; i++) {{
  dispatch('pointermove', {{ clientX: 500 + i * 2, clientY: 350 + i }});
}}
assert.strictEqual(rectReadCount, afterPanDownRects, 'Pan pointermove must not call getBoundingClientRect');
dispatch('pointerup', {{ clientX: 540, clientY: 370 }});
v3d.spatialTool = 'orbit';

// Cancel pending hover rAF on pointerleave
dispatch('pointermove', {{ clientX: 500, clientY: 350 }});
assert.strictEqual(rafQueue.size, 1);
dispatch('pointerleave', {{}});
assert.strictEqual(rafQueue.size, 0, 'pointerleave must cancel pending hover rAF');
assert.strictEqual(v3d.hoverRef, '');
assert.strictEqual(view3dTip.style.display, 'none');

// Zero-dimension cache auto-refreshes, and pointerenter refreshes
view3dVpRect = {{ left: 0, top: 0, width: 0, height: 0 }};
const beforeAutoRefresh = rectReadCount;
const refreshed = getCached3dRect();
assert.strictEqual(rectReadCount, beforeAutoRefresh + 1, 'Zero-width cached rect must auto-refresh');
assert.strictEqual(refreshed.width, 800);
dispatch('pointerenter', {{}});
assert.strictEqual(rectReadCount, beforeAutoRefresh + 2, 'pointerenter must refresh cached rect');

// ── 4. pick3dComponentAt equivalence & benchmark vs reference array implementation ──
function refPick3dComponentAt(clientX, clientY) {{
  const rect = getCached3dRect();
  if (rect.width <= 0 || rect.height <= 0) return null;
  const ndcX = ((clientX - rect.left) / rect.width) * 2 - 1;
  const ndcY = 1 - ((clientY - rect.top) / rect.height) * 2;
  const unproj = (x, y, z) => {{
    const m = v3d.lastInvViewProj;
    const ox = m[0]*x + m[4]*y + m[8]*z + m[12];
    const oy = m[1]*x + m[5]*y + m[9]*z + m[13];
    const oz = m[2]*x + m[6]*y + m[10]*z + m[14];
    const ow = m[3]*x + m[7]*y + m[11]*z + m[15] || 1;
    return [ox / ow, oy / ow, oz / ow];
  }};
  const pNear = unproj(ndcX, ndcY, -1);
  const pFar = unproj(ndcX, ndcY, 1);
  const dx = pFar[0] - pNear[0], dy = pFar[1] - pNear[1], dz = pFar[2] - pNear[2];
  const len = Math.hypot(dx, dy, dz) || 1;
  const rdx = dx / len, rdy = dy / len, rdz = dz / len;

  let best = null, bestT = Infinity;
  for (const c of v3d.model.components) {{
    const b = c.bbox;
    const pad = 0.25;
    let tmin = -Infinity, tmax = Infinity;
    const axes = [
      [pNear[0], rdx, b[0] - pad, b[3] + pad],
      [pNear[1], rdy, b[1] - pad, b[4] + pad],
      [pNear[2], rdz, b[2] - pad, b[5] + pad],
    ];
    let hit = true;
    for (const [ro, rd, b0, b1] of axes) {{
      if (Math.abs(rd) < 1e-9) {{
        if (ro < b0 || ro > b1) {{ hit = false; break; }}
      }} else {{
        let t1 = (b0 - ro) / rd;
        let t2 = (b1 - ro) / rd;
        if (t1 > t2) {{ const tmp = t1; t1 = t2; t2 = tmp; }}
        if (t1 > tmin) tmin = t1;
        if (t2 < tmax) tmax = t2;
        if (tmin > tmax) {{ hit = false; break; }}
      }}
    }}
    if (hit && tmax >= 0) {{
      const tHit = tmin >= 0 ? tmin : tmax;
      if (tHit < bestT) {{ bestT = tHit; best = c; }}
    }}
  }}
  return best;
}}

// Deterministic PRNG for 1500 components
let seed = 42;
function rand() {{
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
}}
const benchComps = [];
for (let i = 0; i < 1500; i++) {{
  const cx = (rand() - 0.5) * 180;
  const cy = (rand() - 0.5) * 180;
  const cz = (rand() - 0.5) * 40;
  const sx = 1 + rand() * 8;
  const sy = 1 + rand() * 8;
  const sz = 1 + rand() * 6;
  benchComps.push({{
    refdes: 'C' + i,
    bbox: [cx - sx, cy - sy, cz - sz, cx + sx, cy + sy, cz + sz],
  }});
}}
v3d.model = {{ components: benchComps }};

// Test both orthographic-style axis-parallel rays and perspective-like tilted rays
const matrices = [
  new Float32Array([100,0,0,0, 0,100,0,0, 0,0,100,0, 0,0,0,1]),
  new Float32Array([90,15,-10,0, -12,85,18,0, 8,-14,110,0, 5,-3,10,1]),
];
let hitMatches = 0;
let missMatches = 0;
for (const mat of matrices) {{
  v3d.lastInvViewProj = mat;
  for (let i = 0; i < 100; i++) {{
    const cx = 100 + rand() * 800;
    const cy = 50 + rand() * 600;
    const got = realPick3dComponentAt(cx, cy);
    const exp = refPick3dComponentAt(cx, cy);
    assert.strictEqual(got ? got.refdes : null, exp ? exp.refdes : null, `Mismatch at ray ${{i}}`);
    if (got) hitMatches++; else missMatches++;
  }}
}}
assert.ok(hitMatches > 0 && missMatches > 0, 'Test rays should include both hits and misses');

// Micro-benchmark: 1500 components x 500 rays
v3d.lastInvViewProj = matrices[1];
const rays = Array.from({{ length: 500 }}, () => [100 + rand() * 800, 50 + rand() * 600]);
// Warmup
for (let i = 0; i < 50; i++) {{
  realPick3dComponentAt(rays[i][0], rays[i][1]);
  refPick3dComponentAt(rays[i][0], rays[i][1]);
}}
const t0 = performance.now();
for (let i = 0; i < rays.length; i++) realPick3dComponentAt(rays[i][0], rays[i][1]);
const scalarMs = performance.now() - t0;

const t1 = performance.now();
for (let i = 0; i < rays.length; i++) refPick3dComponentAt(rays[i][0], rays[i][1]);
const arrayMs = performance.now() - t1;

console.log(JSON.stringify({{
  ok: true,
  hitMatches,
  missMatches,
  scalarMs: Number(scalarMs.toFixed(2)),
  arrayMs: Number(arrayMs.toFixed(2)),
  speedup: Number((arrayMs / Math.max(scalarMs, 0.01)).toFixed(2)),
}}));
"""

        proc = subprocess.run(
            ["node", "-"],
            input=node_script,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node behavioral/benchmark harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        summary = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(summary["ok"])
        self.assertGreater(summary["hitMatches"], 0)
        self.assertGreater(summary["missMatches"], 0)


if __name__ == "__main__":
    unittest.main()
