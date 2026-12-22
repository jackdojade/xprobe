"""Regression tests for capping PDF overview and viewport canvas dimensions."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402

PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _build_minimal_pdf(width: float, height: float, user_unit: float | None = None) -> bytes:
    """Build a valid minimal 1-page PDF with exact xref offsets."""
    extra = f" /UserUnit {user_unit}" if user_unit is not None else ""
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            f"3 0 obj << /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {width} {height}]{extra} /Contents 4 0 R >> endobj\n"
        ).encode("ascii"),
        b"4 0 obj << /Length 0 >> stream\nendstream endobj\n",
    ]

    header = b"%PDF-1.4\n"
    buf = bytearray(header)
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_offset = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        (
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buf)


class PdfOverviewCanvasCapTests(unittest.TestCase):
    def test_pwa_bundle_includes_capped_pdf_renderer(self) -> None:
        src_text = PROCESSOR_JS.read_text(encoding="utf-8")
        self.assertIn("const MAX_OVERVIEW_DIM = 4096;", src_text)
        self.assertIn("const MAX_OVERVIEW_PIXELS = 16777216;", src_text)
        self.assertNotIn("Math.max(1.0, 3600 / Math.max(dims.pw, dims.ph))", src_text)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "viewer"
            viewer_builder.write_standalone_pwa(
                out_dir=out_dir,
                release_dir=Path(tmpdir) / "release",
                build_installers=False,
            )
            built_processor = out_dir / "processor.js"
            self.assertTrue(built_processor.is_file())
            built_text = built_processor.read_text(encoding="utf-8")
            self.assertIn("MAX_OVERVIEW_DIM=4096", built_text.replace(" ", ""))
            self.assertIn("MAX_OVERVIEW_PIXELS=16777216", built_text.replace(" ", ""))
            self.assertNotIn("Math.max(1.0,3600/", built_text.replace(" ", ""))

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to execute processor.js PDF rendering tests")
    def test_process_design_files_offline_caps_oversized_pdf_canvases(self) -> None:
        cases = [
            {"name": "oversized_14400", "pdf": _build_minimal_pdf(14400, 14400)},
            {"name": "user_unit_scaled", "pdf": _build_minimal_pdf(14400, 14400, user_unit=5)},
            {"name": "extreme_aspect_20000x100", "pdf": _build_minimal_pdf(20000, 100)},
            {"name": "extreme_aspect_200000x10", "pdf": _build_minimal_pdf(200000, 10)},
            {"name": "normal_ansi_d", "pdf": _build_minimal_pdf(2448, 1584)},
            {"name": "normal_ansi_a", "pdf": _build_minimal_pdf(792, 612)},
        ]

        runner_js = textwrap.dedent(
            """
            import fs from 'node:fs';
            import path from 'node:path';
            import { pathToFileURL } from 'node:url';

            const vendorDir = process.argv[2];
            const casesFile = process.argv[3];
            const cases = JSON.parse(fs.readFileSync(casesFile, 'utf8'));

            try {
              // Pre-load PDF.js worker in-process so Node doesn't try to spawn a browser Web Worker
              globalThis.pdfjsWorker = await import(pathToFileURL(path.join(vendorDir, 'pdf.worker.min.mjs')).href);

              // Point location.href to vendorDir parent so loadPdfJs resolves ./vendor/pdf.min.mjs
              globalThis.location = {
                protocol: 'https:',
                href: pathToFileURL(path.join(path.dirname(vendorDir), 'index.html')).href,
              };

              // Minimal DOMMatrix shim if not present in Node
              if (typeof globalThis.DOMMatrix === 'undefined') {
                globalThis.DOMMatrix = class DOMMatrix {
                  constructor(init) {
                    const a = Array.isArray(init) && init.length === 6 ? init : [1, 0, 0, 1, 0, 0];
                    [this.a, this.b, this.c, this.d, this.e, this.f] = a;
                  }
                };
              }

              // Minimal canvas + 2D context instrumentation to record every canvas allocation
              let allocations = [];
              function makeFakeCanvas() {
                let _w = 0;
                let _h = 0;
                const record = () => {
                  if (_w > 0 && _h > 0) {
                    allocations.push({ width: _w, height: _h });
                  }
                };
                const noop = () => {};
                const fakeCtx = new Proxy(
                  {
                    canvas: null,
                    fillStyle: '#FFFFFF',
                    strokeStyle: '#000000',
                    save: noop,
                    restore: noop,
                    scale: noop,
                    translate: noop,
                    transform: noop,
                    setTransform: noop,
                    resetTransform: noop,
                    getTransform: () => ({ a: 1, b: 0, c: 0, d: 1, e: 0, f: 0 }),
                    beginPath: noop,
                    closePath: noop,
                    moveTo: noop,
                    lineTo: noop,
                    rect: noop,
                    clip: noop,
                    fill: noop,
                    stroke: noop,
                    fillRect: noop,
                    clearRect: noop,
                    strokeRect: noop,
                    drawImage: noop,
                    measureText: () => ({ width: 0 }),
                    createImageData: (w, h) => ({ data: new Uint8ClampedArray(Math.max(1, w * h * 4)), width: w, height: h }),
                    getImageData: (x, y, w, h) => ({ data: new Uint8ClampedArray(Math.max(1, w * h * 4)), width: w, height: h }),
                    putImageData: noop,
                    setLineDash: noop,
                    getLineDash: () => [],
                  },
                  {
                    get(target, prop) {
                      if (prop in target) return target[prop];
                      return noop;
                    },
                  }
                );
                const canvas = {
                  get width() { return _w; },
                  set width(v) { _w = Number(v); record(); },
                  get height() { return _h; },
                  set height(v) { _h = Number(v); record(); },
                  getContext() { return fakeCtx; },
                };
                fakeCtx.canvas = canvas;
                return canvas;
              }

              globalThis.document = {
                createElement(tag) {
                  if (tag === 'canvas') return makeFakeCanvas();
                  return { style: {} };
                },
              };
              globalThis.createImageBitmap = async (canvas) => {
                if (!canvas || !(canvas.width > 0) || !(canvas.height > 0)) {
                  throw new Error(`Invalid canvas size for createImageBitmap: ${canvas?.width}x${canvas?.height}`);
                }
                return { width: canvas.width, height: canvas.height, close() {} };
              };

              // Load processor.js into global scope
              const processorCode = fs.readFileSync(path.join(vendorDir, 'processor.js'), 'utf8');
              new Function(processorCode)();

              const proc = globalThis.__XPROBE_PROCESSOR__;
              const results = {};

              for (const c of cases) {
                allocations = [];
                const bytes = Buffer.from(c.pdfBase64, 'base64');
                const ab = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
                const fileObj = {
                  name: `${c.name}.pdf`,
                  size: bytes.length,
                  async arrayBuffer() { return ab; },
                  async text() { return bytes.toString('latin1'); },
                };

                const netlistText = `(export (version "E") (components (comp (ref "R1") (value "10k"))) (nets (net (code "1") (name "VCC") (node (ref "R1") (pin "1")))))`;
                const netlistObj = {
                  name: `${c.name}.net`,
                  size: netlistText.length,
                  async arrayBuffer() { return new TextEncoder().encode(netlistText).buffer; },
                  async text() { return netlistText; },
                };

                const res = await proc.processDesignFilesOffline({ sch: fileObj, netlist: netlistObj });
                const rt = res.schematic._pdfRuntime;
                const pageEntry = await rt.renderPage(1);
                const overviewAllocs = allocations.slice();

                let vp3600 = null;
                let vp8000 = null;
                if (c.name === 'oversized_14400') {
                  allocations = [];
                  const t1 = await rt.renderViewport(1, 0, 0, 1, 1, 3600, 3600);
                  vp3600 = t1 ? { width: t1.width, height: t1.height, u0: t1.u0, v0: t1.v0, u1: t1.u1, v1: t1.v1, allocs: allocations.slice() } : null;
                  allocations = [];
                  const t2 = await rt.renderViewport(1, 0, 0, 1, 1, 8000, 8000);
                  vp8000 = t2 ? { width: t2.width, height: t2.height, u0: t2.u0, v0: t2.v0, u1: t2.u1, v1: t2.v1, allocs: allocations.slice() } : null;
                }

                rt.destroy();
                results[c.name] = {
                  width: pageEntry.width,
                  height: pageEntry.height,
                  overviewAllocs,
                  vp3600,
                  vp8000,
                };
              }

              console.log(JSON.stringify(results));
            } catch (err) {
              console.error(err && err.stack ? err.stack : String(err));
              process.exit(1);
            }
            """
        )

        import base64

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            runner_path = tmp_path / "run_pdf_cap_test.mjs"
            cases_path = tmp_path / "cases.json"
            runner_path.write_text(runner_js, encoding="utf-8")
            cases_payload = [
                {"name": c["name"], "pdfBase64": base64.b64encode(c["pdf"]).decode("ascii")}
                for c in cases
            ]
            cases_path.write_text(json.dumps(cases_payload), encoding="utf-8")

            proc_res = subprocess.run(
                ["node", str(runner_path), str(SOURCE_DIR / "vendor"), str(cases_path)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(
                proc_res.returncode,
                0,
                f"Node runner failed (rc={proc_res.returncode}):\nSTDOUT:\n{proc_res.stdout}\nSTDERR:\n{proc_res.stderr}",
            )
            data = json.loads(proc_res.stdout.strip().splitlines()[-1])

        # Every case must stay within 4096px/side and 16,777,216 total pixels, with >= 1px dimensions
        for name, res in data.items():
            with self.subTest(case=name):
                self.assertGreaterEqual(res["width"], 1)
                self.assertGreaterEqual(res["height"], 1)
                self.assertLessEqual(res["width"], 4096)
                self.assertLessEqual(res["height"], 4096)
                self.assertLessEqual(res["width"] * res["height"], 16_777_216)
                self.assertTrue(res["overviewAllocs"], f"Expected canvas allocations for {name}")
                for alloc in res["overviewAllocs"]:
                    self.assertGreaterEqual(alloc["width"], 1)
                    self.assertGreaterEqual(alloc["height"], 1)
                    self.assertLessEqual(alloc["width"], 4096)
                    self.assertLessEqual(alloc["height"], 4096)
                    self.assertLessEqual(alloc["width"] * alloc["height"], 16_777_216)

        # Oversized 14400x14400 should scale cleanly to 3600x3600
        self.assertEqual(data["oversized_14400"]["width"], 3600)
        self.assertEqual(data["oversized_14400"]["height"], 3600)

        # renderViewport on oversized 14400x14400 must stay <= 4096 and cover full [0, 1] range
        for key in ("vp3600", "vp8000"):
            vp = data["oversized_14400"][key]
            self.assertIsNotNone(vp)
            self.assertLessEqual(vp["width"], 4096)
            self.assertLessEqual(vp["height"], 4096)
            self.assertAlmostEqual(vp["u0"], 0.0, places=4)
            self.assertAlmostEqual(vp["v0"], 0.0, places=4)
            self.assertAlmostEqual(vp["u1"], 1.0, places=4)
            self.assertAlmostEqual(vp["v1"], 1.0, places=4)

        # Normal sheets keep identical overview resolution
        self.assertEqual(data["normal_ansi_d"]["width"], 3600)
        self.assertEqual(data["normal_ansi_d"]["height"], 2329)
        self.assertEqual(data["normal_ansi_a"]["width"], 2772)
        self.assertEqual(data["normal_ansi_a"]["height"], 2142)

        # Extreme aspect ratios never drop to 0
        self.assertEqual(data["extreme_aspect_20000x100"]["width"], 3600)
        self.assertEqual(data["extreme_aspect_20000x100"]["height"], 18)
        self.assertEqual(data["extreme_aspect_200000x10"]["width"], 3600)
        self.assertEqual(data["extreme_aspect_200000x10"]["height"], 1)
