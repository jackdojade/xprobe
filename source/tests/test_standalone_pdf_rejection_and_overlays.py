"""Tests for rejecting standalone PDF schematics, staging UI remediation, viewport transforms, and diagonal wire tracing."""

from __future__ import annotations

import base64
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
VENDOR_DIR = SOURCE_DIR / "vendor"
PROCESSOR_JS = VENDOR_DIR / "processor.js"
VIEWER_UI_PY = SOURCE_DIR / "viewer_ui.py"


def _require_node() -> str:
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    return node


def _build_pdf_with_transform_and_diagonals(
    media_box: tuple[float, float, float, float],
    crop_box: tuple[float, float, float, float],
    rotate: int,
    stream_ops: str,
) -> bytes:
    """Build a valid single-page PDF with Helvetica font, custom CropBox, /Rotate, and vector/text content."""
    stream_bytes = stream_ops.encode("ascii")
    mb = f"{media_box[0]} {media_box[1]} {media_box[2]} {media_box[3]}"
    cb = f"{crop_box[0]} {crop_box[1]} {crop_box[2]} {crop_box[3]}"
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [{mb}] /CropBox [{cb}] "
            f"/Rotate {rotate} /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ).encode("ascii"),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


class StandalonePdfRejectionAndOverlaysTests(unittest.TestCase):
    def test_no_original_sch_visual_or_standalone_candidate_scraper_remains(self) -> None:
        ui_src = VIEWER_UI_PY.read_text(encoding="utf-8")
        proc_src = PROCESSOR_JS.read_text(encoding="utf-8")
        self.assertNotIn("original-sch-visual", ui_src)
        self.assertNotIn("original-sch-visual", proc_src)
        self.assertNotIn("extractStandalonePdfCandidates", proc_src)

    def test_staging_ui_blocks_bare_pdf_and_unlocks_with_netlist_or_fabrication(self) -> None:
        node = _require_node()
        if str(SOURCE_DIR) not in sys.path:
            sys.path.insert(0, str(SOURCE_DIR))
        import viewer_ui

        shell_js = viewer_ui.GEMINI_SHELL_JS
        # Extract staging helper functions from GEMINI_SHELL_JS and run them in Node
        start_marker = "const ORIGINAL_SLOTS = ["
        end_marker = "if (folderStatus) {"
        s_idx = shell_js.index(start_marker)
        e_idx = shell_js.index(end_marker, s_idx)
        staging_slice = shell_js[s_idx:e_idx]

        driver = textwrap.dedent(
            """
            const fs = require('fs');
            const stagingCode = fs.readFileSync(process.argv[2], 'utf8');

            let folderInnerHtml = '';
            let dropReady = false;
            let dropTitle = '';
            let actionable = false;
            const announcements = [];

            const folderStatus = {
              classList: {
                remove(c) { if (c === 'is-actionable') actionable = false; },
                toggle(c, v) { if (c === 'is-actionable') actionable = Boolean(v); },
              },
              get innerHTML() { return folderInnerHtml; },
              set innerHTML(v) { folderInnerHtml = String(v); },
            };
            const dropzone = {
              classList: { toggle(c, v) { if (c === 'is-ready') dropReady = Boolean(v); } },
            };
            const dropzoneIconUpload = { hidden: false };
            const dropzoneIconReady = { hidden: true };
            const dropzoneTitle = {
              get textContent() { return dropTitle; },
              set textContent(v) { dropTitle = String(v); },
            };
            const esc = (s) => String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
            globalThis.window = {
              announceStatus(msg) { announcements.push(msg); },
            };
            globalThis.document = {
              getElementById: () => null,
            };

            const fn = new Function(
              'folderStatus', 'dropzone', 'dropzoneIconUpload', 'dropzoneIconReady', 'dropzoneTitle', 'esc',
              stagingCode + `
              return {
                setStaged(next) { stagedFiles = { sch: null, odb: null, bom: null, netlist: null, schCcz: null, pcbCcz: null, model3d: null, model3dLib: null, ...next }; },
                getStagedSummary: () => getStagedSummary(stagedFiles),
                isOptionalSlot: (k) => isOptionalSlot(stagedFiles, k),
                renderStagedStatus: () => renderStagedStatus(),
              };
              `
            );

            const api = fn(folderStatus, dropzone, dropzoneIconUpload, dropzoneIconReady, dropzoneTitle, esc);

            // 1. Bare schematic PDF only
            api.setStaged({ sch: { name: 'board_sch.pdf' } });
            api.renderStagedStatus();
            const bareSummary = api.getStagedSummary();
            const bareState = {
              summary: bareSummary,
              actionable,
              dropReady,
              hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'),
              optOdb: api.isOptionalSlot('odb'),
              optNetlist: api.isOptionalSlot('netlist'),
              optBom: api.isOptionalSlot('bom'),
              html: folderInnerHtml,
            };

            // 2. Add KiCad netlist alongside staged PDF
            api.setStaged({ sch: { name: 'board_sch.pdf' }, netlist: { name: 'board.net' } });
            api.renderStagedStatus();
            const withNetlist = {
              summary: api.getStagedSummary(),
              actionable,
              dropReady,
              hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'),
              hasWarn: folderInnerHtml.includes('gem-alert-warn'),
              optOdb: api.isOptionalSlot('odb'),
              optBom: api.isOptionalSlot('bom'),
            };

            // 3. Add ODB++ fabrication file alongside staged PDF
            api.setStaged({ sch: { name: 'board_sch.pdf' }, odb: { name: 'board_odb.tgz' } });
            api.renderStagedStatus();
            const withOdb = {
              summary: api.getStagedSummary(),
              actionable,
              dropReady,
              hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'),
              hasWarn: folderInnerHtml.includes('gem-alert-warn'),
              optNetlist: api.isOptionalSlot('netlist'),
            };

            // 4. Existing workflows: VisECAD SCH-only, PCB-only, 3D-only
            api.setStaged({ schCcz: { name: 'board_SCH.ccz' } });
            api.renderStagedStatus();
            const visecadSch = { summary: api.getStagedSummary(), actionable, hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'), hasWarn: folderInnerHtml.includes('gem-alert-warn') };

            api.setStaged({ odb: { name: 'board.tgz' } });
            api.renderStagedStatus();
            const pcbOnly = { summary: api.getStagedSummary(), actionable, hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'), hasWarn: folderInnerHtml.includes('gem-alert-warn') };

            api.setStaged({ model3d: { name: 'board.step' } });
            api.renderStagedStatus();
            const model3dOnly = { summary: api.getStagedSummary(), actionable, hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'), hasWarn: folderInnerHtml.includes('gem-alert-warn') };

            api.setStaged({ sch: { name: 'sch_bbb_spectra.DSN' } });
            api.renderStagedStatus();
            const nativeDsn = {
              summary: api.getStagedSummary(),
              actionable,
              dropReady,
              dropTitle,
              hasLoadBtn: folderInnerHtml.includes('gem-load-staged-btn'),
              hasWarn: folderInnerHtml.includes('gem-alert-warn'),
              optOdb: api.isOptionalSlot('odb'),
              optNetlist: api.isOptionalSlot('netlist'),
            };

            console.log(JSON.stringify({ bareState, withNetlist, withOdb, visecadSch, pcbOnly, model3dOnly, nativeDsn }));
            """
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            staging_path = tmp / "staging.js"
            driver_path = tmp / "driver.js"
            staging_path.write_text(staging_slice, encoding="utf-8")
            driver_path.write_text(driver, encoding="utf-8")
            proc = subprocess.run(
                [node, str(driver_path), str(staging_path)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
            data = json.loads(proc.stdout.strip().splitlines()[-1])

        bare = data["bareState"]
        self.assertIsNone(bare["summary"]["singleReady"])
        self.assertFalse(bare["summary"]["fullReady"])
        self.assertFalse(bare["actionable"])
        self.assertFalse(bare["dropReady"])
        self.assertFalse(bare["hasLoadBtn"])
        self.assertFalse(bare["optOdb"], "Fabrication slot must remain required for bare schematic PDF")
        self.assertFalse(bare["optNetlist"], "Netlist slot must remain required for bare schematic PDF")
        self.assertTrue(bare["optBom"], "BOM slot remains optional")
        self.assertIn("gem-alert-warn", bare["html"])
        for fmt in ("EDIF", "KiCad", "OrCAD PCB II", "Allegro", "CADSTAR", "PADS", "IPC-D-356", "ODB++", "IPC-2581", "GenCAD"):
            self.assertIn(fmt, bare["html"])

        with_net = data["withNetlist"]
        self.assertEqual(with_net["summary"]["singleReady"], "original-sch")
        self.assertTrue(with_net["actionable"])
        self.assertTrue(with_net["dropReady"])
        self.assertTrue(with_net["hasLoadBtn"])
        self.assertFalse(with_net["hasWarn"])
        self.assertTrue(with_net["optOdb"])
        self.assertTrue(with_net["optBom"])

        with_odb = data["withOdb"]
        self.assertEqual(with_odb["summary"]["singleReady"], "original-partial-cross")
        self.assertTrue(with_odb["actionable"])
        self.assertTrue(with_odb["hasLoadBtn"])
        self.assertFalse(with_odb["hasWarn"])
        self.assertTrue(with_odb["optNetlist"])

        self.assertEqual(data["visecadSch"]["summary"]["singleReady"], "visecad-sch")
        self.assertTrue(data["visecadSch"]["hasLoadBtn"])
        self.assertFalse(data["visecadSch"]["hasWarn"])

        self.assertEqual(data["pcbOnly"]["summary"]["singleReady"], "original-pcb")
        self.assertTrue(data["pcbOnly"]["hasLoadBtn"])
        self.assertFalse(data["pcbOnly"]["hasWarn"])

        self.assertEqual(data["model3dOnly"]["summary"]["singleReady"], "model-3d")
        self.assertTrue(data["model3dOnly"]["hasLoadBtn"])
        self.assertFalse(data["model3dOnly"]["hasWarn"])

        native_dsn = data["nativeDsn"]
        self.assertEqual(native_dsn["summary"]["singleReady"], "original-sch")
        self.assertTrue(native_dsn["actionable"])
        self.assertTrue(native_dsn["dropReady"])
        self.assertTrue(native_dsn["hasLoadBtn"])
        self.assertFalse(native_dsn["hasWarn"], "Native .dsn schematic must not trigger standalone PDF warning")
        self.assertTrue(native_dsn["optOdb"], "Fabrication slot must remain optional for .dsn schematic")
        self.assertTrue(native_dsn["optNetlist"], "Netlist slot must remain optional for .dsn schematic")
        self.assertIn("Native Schematic ready", native_dsn["dropTitle"])

    def test_processor_rejects_bare_pdf_and_aligns_rotated_cropped_diagonal_schematic(self) -> None:
        node = _require_node()
        # Construct a real PDF with:
        # - MediaBox [0, 0, 800, 600]
        # - Non-zero CropBox [100, 50, 500, 350] (unrotated 400 x 300)
        # - /Rotate 90 (so visual viewport is 300 wide x 400 tall!)
        #
        # In PDF user space (inside CropBox [100..500] x [50..350]):
        # Draw a wire chain for single-token net "SDA":
        #   1) Horizontal PDF segment: (180, 150) -> (260, 150)
        #   2) 45-degree diagonal tap: (260, 150) -> (300, 190)
        #   3) Vertical PDF segment:   (300, 190) -> (300, 260)
        # Draw another single-token net "CLK" with a 45-degree diagonal:
        #   (200, 250) -> (240, 290) -> (280, 290)
        # Place net labels "SDA", "CLK", and refdes "U1" near their wires.
        stream_ops = "\n".join(
            [
                "q",
                "1 w",
                # SDA wire chain: horizontal -> 45-deg diagonal -> vertical
                "180 150 m 260 150 l S",
                "260 150 m 300 190 l S",
                "300 190 m 300 260 l S",
                # CLK wire chain: 45-deg diagonal -> horizontal
                "200 250 m 240 290 l S",
                "240 290 m 280 290 l S",
                "Q",
                "BT /F1 10 Tf 1 0 0 1 190 154 Tm (SDA) Tj ET",
                "BT /F1 10 Tf 1 0 0 1 245 294 Tm (CLK) Tj ET",
                "BT /F1 10 Tf 1 0 0 1 350 220 Tm (U1) Tj ET",
            ]
        )
        pdf_bytes = _build_pdf_with_transform_and_diagonals(
            media_box=(0, 0, 800, 600),
            crop_box=(100, 50, 500, 350),
            rotate=90,
            stream_ops=stream_ops,
        )

        runner_mjs = textwrap.dedent(
            """
            import fs from 'node:fs';
            import path from 'node:path';
            import { pathToFileURL } from 'node:url';

            const vendorDir = process.argv[2];
            const pdfB64 = fs.readFileSync(process.argv[3], 'utf8');
            globalThis.pdfjsWorker = await import(pathToFileURL(path.join(vendorDir, 'pdf.worker.min.mjs')).href);
            const pdfjs = await import(pathToFileURL(path.join(vendorDir, 'pdf.min.mjs')).href);
            globalThis.location = {
              protocol: 'https:',
              href: pathToFileURL(path.join(path.dirname(vendorDir), 'index.html')).href,
            };
            if (typeof globalThis.DOMMatrix === 'undefined') {
              globalThis.DOMMatrix = class DOMMatrix {
                constructor(init) {
                  const a = Array.isArray(init) && init.length === 6 ? init : [1, 0, 0, 1, 0, 0];
                  [this.a, this.b, this.c, this.d, this.e, this.f] = a;
                }
              };
            }

            const processorCode = fs.readFileSync(path.join(vendorDir, 'processor.js'), 'utf8');
            new Function(processorCode)();
            const proc = globalThis.__XPROBE_PROCESSOR__;

            const pdfBuf = Buffer.from(pdfB64, 'base64');
            const mkPdfFile = (name = 'rotated_sch.pdf') => ({
              name,
              size: pdfBuf.length,
              async arrayBuffer() { return pdfBuf.buffer.slice(pdfBuf.byteOffset, pdfBuf.byteOffset + pdfBuf.byteLength); },
              async text() { return pdfBuf.toString('latin1'); },
            });

            // 1. discoverDesignFiles must not return original-sch-visual
            const discoveredBare = proc.discoverDesignFiles([mkPdfFile()]);

            // 2. processDesignFilesOffline must reject bare PDF and PDF+3D without connectivity
            let bareError = null;
            try {
              await proc.processDesignFilesOffline({ sch: mkPdfFile() });
            } catch (err) {
              bareError = err?.message || String(err);
            }

            let pdfWith3dError = null;
            try {
              await proc.processDesignFilesOffline({
                sch: mkPdfFile(),
                model3d: { name: 'dummy.stl', size: 10, async arrayBuffer() { return new ArrayBuffer(10); }, async text() { return ''; } },
              });
            } catch (err) {
              pdfWith3dError = err?.message || String(err);
            }

            // 3. Paired PDF + KiCad netlist with single-token nets SDA and CLK
            const kicadNet = `(export (version "E")
              (components
                (comp (ref "U1") (value "MCU"))
                (comp (ref "R1") (value "4.7k"))
              )
              (nets
                (net (code "1") (name "SDA") (node (ref "U1") (pin "1")) (node (ref "R1") (pin "1")))
                (net (code "2") (name "CLK") (node (ref "U1") (pin "2")) (node (ref "R1") (pin "2")))
              )
            )`;
            const netFile = {
              name: 'board.net',
              size: kicadNet.length,
              async arrayBuffer() { return new TextEncoder().encode(kicadNet).buffer; },
              async text() { return kicadNet; },
            };

            const ds = await proc.processDesignFilesOffline({ sch: mkPdfFile(), netlist: netFile });
            await ds.schematic._pdfRuntime.ensurePageAnalyzed(1);

            // Also compute exact expected normalized coordinates using PDF.js vp1.transform directly
            const doc = await pdfjs.getDocument({ data: new Uint8Array(pdfBuf), isEvalSupported: false }).promise;
            const page = await doc.getPage(1);
            const vp1 = page.getViewport({ scale: 1.0 });
            const project = (x, y) => {
              const t = vp1.transform;
              const vx = t[0] * x + t[2] * y + t[4];
              const vy = t[1] * x + t[3] * y + t[5];
              return [vx / vp1.width, vy / vp1.height];
            };

            const pg = ds.schematic.pages[0];
            const out = {
              discoveredBareSingleMode: discoveredBare.singleMode,
              bareError,
              pdfWith3dError,
              pageWidth: pg.width,
              pageHeight: pg.height,
              vpWidth: vp1.width,
              vpHeight: vp1.height,
              hotspots: pg.hotspots,
              wires: pg.wires,
              expectedSdaPt: project(190, 154),
              expectedClkPt: project(245, 294),
              expectedU1Pt: project(350, 220),
              expectedSdaWirePts: [
                project(180, 150),
                project(260, 150),
                project(300, 190),
                project(300, 260),
              ],
              expectedClkWirePts: [
                project(200, 250),
                project(240, 290),
                project(280, 290),
              ],
            };

            ds.schematic._pdfRuntime.destroy();
            await doc.destroy();
            console.log(JSON.stringify(out));
            """
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            pdf_b64_path = tmp / "pdf.b64"
            runner_path = tmp / "runner.mjs"
            pdf_b64_path.write_text(base64.b64encode(pdf_bytes).decode("ascii"), encoding="utf-8")
            runner_path.write_text(runner_mjs, encoding="utf-8")

            proc = subprocess.run(
                [node, str(runner_path), str(VENDOR_DIR), str(pdf_b64_path)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}\nstdout: {proc.stdout}")
            res = json.loads(proc.stdout.strip().splitlines()[-1])

        # Verify bare PDF rejection
        self.assertIsNone(res["discoveredBareSingleMode"])
        self.assertIsNotNone(res["bareError"])
        self.assertIn("connectivity source", res["bareError"].lower())
        self.assertIsNotNone(res["pdfWith3dError"])
        self.assertIn("connectivity source", res["pdfWith3dError"].lower())

        # Verify rotated viewport dimensions (CropBox 400x300 rotated 90 deg -> 300x400)
        self.assertAlmostEqual(res["pageWidth"], 300.0, places=1)
        self.assertAlmostEqual(res["pageHeight"], 400.0, places=1)

        # Verify single-token nets SDA, CLK and component U1 are preserved and aligned to vp1.transform
        hs_by_id = {h["id"]: h for h in res["hotspots"]}
        self.assertIn("SDA", hs_by_id)
        self.assertIn("CLK", hs_by_id)
        self.assertIn("U1", hs_by_id)

        for label, exp_key in [("SDA", "expectedSdaPt"), ("CLK", "expectedClkPt"), ("U1", "expectedU1Pt")]:
            b = hs_by_id[label]["b"]
            ex, ey = res[exp_key]
            cx = (b[0] + b[2]) * 0.5
            cy = (b[1] + b[3]) * 0.5
            self.assertLess(abs(cx - ex), 0.08, f"{label} hotspot X misaligned: box={b}, expected={res[exp_key]}")
            self.assertLess(abs(cy - ey), 0.08, f"{label} hotspot Y misaligned: box={b}, expected={res[exp_key]}")

        # Verify continuous wire traces including 45-degree diagonal segments!
        wires_by_net = {w["net"]: w["segs"] for w in res["wires"]}
        self.assertIn("SDA", wires_by_net, f"SDA wire missing; wires={res['wires']}")
        self.assertIn("CLK", wires_by_net, f"CLK wire missing; wires={res['wires']}")

        # SDA has 3 segments (horizontal -> 45-deg diagonal -> vertical) all connected in one CC!
        sda_segs = wires_by_net["SDA"]
        self.assertEqual(len(sda_segs), 3, f"Expected all 3 SDA segments including 45-deg diagonal, got {sda_segs}")
        has_sda_diag = any(abs(s[2] - s[0]) > 0.02 and abs(s[3] - s[1]) > 0.02 for s in sda_segs)
        self.assertTrue(has_sda_diag, f"Expected 45-degree diagonal segment in SDA wire trace, got {sda_segs}")

        # Verify all expected projected endpoints appear in SDA wire segments within tolerance
        for ex, ey in res["expectedSdaWirePts"]:
            matched = any(
                (abs(s[0] - ex) < 0.015 and abs(s[1] - ey) < 0.015)
                or (abs(s[2] - ex) < 0.015 and abs(s[3] - ey) < 0.015)
                for s in sda_segs
            )
            self.assertTrue(matched, f"Expected rotated/cropped SDA vertex ({ex:.4f}, {ey:.4f}) in {sda_segs}")

        # CLK has 2 segments (45-deg diagonal -> horizontal) connected in one CC
        clk_segs = wires_by_net["CLK"]
        self.assertEqual(len(clk_segs), 2, f"Expected both CLK segments including 45-deg diagonal, got {clk_segs}")
        for ex, ey in res["expectedClkWirePts"]:
            matched = any(
                (abs(s[0] - ex) < 0.015 and abs(s[1] - ey) < 0.015)
                or (abs(s[2] - ex) < 0.015 and abs(s[3] - ey) < 0.015)
                for s in clk_segs
            )
            self.assertTrue(matched, f"Expected rotated/cropped CLK vertex ({ex:.4f}, {ey:.4f}) in {clk_segs}")


    def test_construct_path_line_to_without_move_to_and_diode_triangle_filtered(self) -> None:
        node = _require_node()
        driver = textwrap.dedent(
            """
            const fs = require('fs');
            const code = fs.readFileSync(process.argv[2], 'utf8');
            // Inject an accessor right before the IIFE closes so we can call analyzeSchematicPage directly
            const patched = code.replace(
              'function extractSchematicVectorGeometry(',
              'globalThis.__TEST_ANALYZE_SCH__ = analyzeSchematicPage; function extractSchematicVectorGeometry('
            );
            new Function(patched)();
            const analyzeSchematicPage = globalThis.__TEST_ANALYZE_SCH__;
            const OPS = {
              save: 10, restore: 11, transform: 12,
              moveTo: 13, lineTo: 14, curveTo: 15, curveTo2: 16, curveTo3: 17,
              closePath: 18, rectangle: 19,
              stroke: 20, closeStroke: 21, fill: 22, eoFill: 23,
              fillStroke: 24, eoFillStroke: 25, closeFillStroke: 26, closeEOFillStroke: 27,
              constructPath: 91,
            };
            const opList = {
              fnArray: [
                // 1) Malformed constructPath starting with lineTo (no moveTo)
                OPS.constructPath, OPS.eoFillStroke,
                // 2) Signal wire GPIO3 (horizontal at y=200) -> vertical drop to diode cathode y=180
                OPS.constructPath, OPS.stroke,
                OPS.constructPath, OPS.stroke,
                // 3) Diode triangle (2 diagonals + horizontal base y=160) between GPIO3 and GND
                OPS.constructPath, OPS.stroke,
                OPS.constructPath, OPS.stroke,
                OPS.constructPath, OPS.stroke,
                // 4) GND wire at y=160 -> y=140
                OPS.constructPath, OPS.stroke,
                // 5) Real open 45-degree diagonal wire on CLK (len ~42pt)
                OPS.constructPath, OPS.stroke,
                OPS.constructPath, OPS.stroke,
              ],
              argsArray: [
                [[OPS.lineTo, OPS.lineTo], [200, 150, 200, 140]], [],
                [[OPS.moveTo, OPS.lineTo], [60, 200, 140, 200]], [],
                [[OPS.moveTo, OPS.lineTo], [100, 200, 100, 180]], [],
                [[OPS.moveTo, OPS.lineTo], [89.2, 160, 100, 178.7]], [],
                [[OPS.moveTo, OPS.lineTo], [100, 178.7, 110.8, 160]], [],
                [[OPS.moveTo, OPS.lineTo], [89.2, 160, 110.8, 160]], [],
                [[OPS.moveTo, OPS.lineTo], [100, 160, 100, 130]], [],
                [[OPS.moveTo, OPS.lineTo], [240, 200, 270, 230]], [],
                [[OPS.moveTo, OPS.lineTo], [270, 230, 340, 230]], [],
              ],
            };
            const textContent = {
              items: [
                { str: 'GPIO3', transform: [1, 0, 0, 1, 65, 204], width: 28, height: 10 },
                { str: 'GND', transform: [1, 0, 0, 1, 104, 132], width: 20, height: 10 },
                { str: 'CLK', transform: [1, 0, 0, 1, 280, 234], width: 18, height: 10 },
              ],
            };
            const vpTransform = [1, 0, 0, -1, 0, 300];
            const res = analyzeSchematicPage(
              opList, OPS, textContent, 400, 300,
              new Map(), new Map(),
              new Map([['GPIO3', 'GPIO3'], ['GND', 'GND'], ['CLK', 'CLK']]),
              new Map([['GPIO3', 'GPIO3'], ['GND', 'GND'], ['CLK', 'CLK']]),
              new Map([['GPIO3', 'GPIO3'], ['GND', 'GND'], ['CLK', 'CLK']]),
              new Set(['GPIO3', 'GND', 'CLK']), null, vpTransform
            );
            console.log(JSON.stringify(res));
            """
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            driver_path = Path(tmpdir) / "driver.js"
            driver_path.write_text(driver, encoding="utf-8")
            proc = subprocess.run(
                [node, str(driver_path), str(PROCESSOR_JS)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
            res = json.loads(proc.stdout.strip().splitlines()[-1])
        wires_by_net = {w["net"]: w["segs"] for w in res.get("wires", [])}
        # No phantom (0, 1) origin diagonal anywhere
        for net, segs in wires_by_net.items():
            for s in segs:
                self.assertFalse(
                    (abs(s[0]) < 0.01 and abs(s[1] - 1.0) < 0.01) or (abs(s[2]) < 0.01 and abs(s[3] - 1.0) < 0.01),
                    f"Phantom origin diagonal leaked into {net}: {s}",
                )
        # Diode triangle must not short GPIO3 to GND
        self.assertIn("GPIO3", wires_by_net, f"GPIO3 missing: {wires_by_net}")
        self.assertIn("GND", wires_by_net, f"GND missing: {wires_by_net}")
        # Open 45-degree diagonal wire on CLK must remain traced as 2 connected segments
        self.assertIn("CLK", wires_by_net, f"CLK missing: {wires_by_net}")
        self.assertEqual(len(wires_by_net["CLK"]), 2, f"Expected 2 connected CLK segments: {wires_by_net['CLK']}")


if __name__ == "__main__":
    unittest.main()
