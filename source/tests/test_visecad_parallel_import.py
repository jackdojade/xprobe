"""Tests for parallelized VisECAD offline imports and Web Worker offloading."""

from __future__ import annotations

import base64
import io
import json
import re
import struct
import threading
import unittest
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"
VIEWER_DIR = REPO_ROOT / "viewer"


def _build_pcb_ccz_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<CCDoc>
  <Keywords>
    <Keyword index="1" CCKeyword="PARTNUMBER"/>
    <Keyword index="2" CCKeyword="DESCRIPTION"/>
    <Keyword index="3" CCKeyword="VALUE"/>
  </Keywords>
  <Layers>
    <Layer num="1" name="TOP" layerType="1" electricStackup="1"/>
    <Layer num="2" name="OUTLINE" layerType="28"/>
  </Layers>
  <Geometries>
    <Geometry num="10" name="PAD_ROUND" geomType="0" shape="1" sizeA="0.8"/>
    <Geometry num="11" name="PADSTACK_1" geomType="1">
      <Datas>
        <Insert insertType="0" layer="1" geomNum="10" x="0" y="0"/>
      </Datas>
    </Geometry>
    <Geometry num="20" name="PKG_IC" geomType="3">
      <Datas>
        <Insert insertType="2" refName="1" geomNum="11" x="-2" y="0"/>
        <Insert insertType="2" refName="2" geomNum="11" x="2" y="0"/>
      </Datas>
    </Geometry>
    <Geometry num="21" name="PKG_RES" geomType="3">
      <Datas>
        <Insert insertType="2" refName="1" geomNum="11" x="-1" y="0"/>
        <Insert insertType="2" refName="2" geomNum="11" x="1" y="0"/>
      </Datas>
    </Geometry>
    <Geometry num="1" name="BOARD_TOP" geomType="5">
      <Datas>
        <PolyStruct layer="2">
          <Poly>
            <Pnt x="0" y="0"/>
            <Pnt x="50" y="0"/>
            <Pnt x="50" y="30"/>
            <Pnt x="0" y="30"/>
          </Poly>
        </PolyStruct>
        <Insert insertType="3" refName="U1" geomNum="20" x="15" y="15" angle="0">
          <Attrib keywordIndex="1" val="MCU-100"/>
          <Attrib keywordIndex="2" val="Controller IC"/>
        </Insert>
        <Insert insertType="3" refName="R1" geomNum="21" x="35" y="15" angle="0">
          <Attrib keywordIndex="1" val="RES-10K"/>
          <Attrib keywordIndex="3" val="10k"/>
        </Insert>
      </Datas>
    </Geometry>
  </Geometries>
  <Files>
    <File name="TEST_BOARD_PCB" geomNum="1" geomType="5"/>
  </Files>
  <Nets>
    <Net name="VCC_3V3">
      <CompPin comp="U1" pin="1" pinCoords="1" x="13" y="15"/>
      <CompPin comp="R1" pin="1" pinCoords="1" x="34" y="15"/>
    </Net>
    <Net name="GND">
      <CompPin comp="U1" pin="2" pinCoords="1" x="17" y="15"/>
      <CompPin comp="R1" pin="2" pinCoords="1" x="36" y="15"/>
    </Net>
  </Nets>
</CCDoc>
"""


def _build_sch_ccz_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<CCDoc>
  <Keywords>
    <Keyword index="1" CCKeyword="Designator"/>
    <Keyword index="2" CCKeyword="INSTANCENAME"/>
    <Keyword index="3" CCKeyword="@PRINTORDER"/>
    <Keyword index="4" CCKeyword="@Sheet"/>
    <Keyword index="5" CCKeyword="compDesignator"/>
  </Keywords>
  <Layers>
    <Layer num="1" name="Symbol" layerType="0"/>
    <Layer num="2" name="Signal" layerType="0"/>
  </Layers>
  <Geometries>
    <Geometry num="100" name="SYM_IC" geomType="11">
      <Datas>
        <PolyStruct layer="1">
          <Poly>
            <Pnt x="0" y="0"/>
            <Pnt x="20" y="0"/>
            <Pnt x="20" y="10"/>
            <Pnt x="0" y="10"/>
          </Poly>
        </PolyStruct>
      </Datas>
    </Geometry>
    <Geometry num="1" name="MainSheet (Power)" geomType="17">
      <Datas>
        <Insert insertType="0" x="0" y="0">
          <Attrib keywordIndex="3" val="1"/>
          <Attrib keywordIndex="4" val="Power"/>
        </Insert>
        <Insert insertType="11" refName="INST_U1" geomNum="100" x="10" y="10">
          <Attrib keywordIndex="1" val="U1"/>
          <Attrib keywordIndex="2" val="INST_U1"/>
        </Insert>
        <Insert insertType="11" refName="INST_R1" geomNum="100" x="50" y="10">
          <Attrib keywordIndex="1" val="R1"/>
          <Attrib keywordIndex="2" val="INST_R1"/>
        </Insert>
      </Datas>
    </Geometry>
  </Geometries>
  <Files>
    <File name="TEST_BOARD_SCH" geomNum="1" geomType="17"/>
  </Files>
  <Nets>
    <Net name="VCC_3V3">
      <CompPin comp="INST_U1" pin="1">
        <Attrib keywordIndex="5" val="U1"/>
      </CompPin>
      <CompPin comp="INST_R1" pin="1">
        <Attrib keywordIndex="5" val="R1"/>
      </CompPin>
    </Net>
    <Net name="GND">
      <CompPin comp="INST_U1" pin="2">
        <Attrib keywordIndex="5" val="U1"/>
      </CompPin>
      <CompPin comp="INST_R1" pin="2">
        <Attrib keywordIndex="5" val="R1"/>
      </CompPin>
    </Net>
  </Nets>
</CCDoc>
"""


def _build_edif_netlist() -> str:
    return """(edif TEST_BOARD
  (edifVersion 2 0 0)
  (edifLevel 0)
  (keywordMap (keywordLevel 0))
  (library LIB_MAIN
    (edifLevel 0)
    (technology (numberDefinition))
    (cell MCU_CELL
      (cellType GENERIC)
      (view NETLIST_VIEW
        (viewType NETLIST)
        (interface (port P1) (port P2))))
    (cell RES_CELL
      (cellType GENERIC)
      (view NETLIST_VIEW
        (viewType NETLIST)
        (interface (port P1) (port P2))))
    (cell TOP
      (cellType GENERIC)
      (view NETLIST_VIEW
        (viewType NETLIST)
        (contents
          (instance U1
            (viewRef NETLIST_VIEW (cellRef MCU_CELL (libraryRef LIB_MAIN)))
            (designator "U1"))
          (instance R1
            (viewRef NETLIST_VIEW (cellRef RES_CELL (libraryRef LIB_MAIN)))
            (designator "R1"))
          (net VCC_3V3
            (joined
              (portRef P1 (instanceRef U1))
              (portRef P1 (instanceRef R1))))
          (net GND
            (joined
              (portRef P2 (instanceRef U1))
              (portRef P2 (instanceRef R1))))))))
  (design TEST_BOARD
    (cellRef TOP
      (libraryRef LIB_MAIN))))
"""


def _build_bom_xlsx_bytes() -> bytes:
    shared_strings = [
        "RefDes",
        "Part Number",
        "Description",
        "Status",
        "U1",
        "MCU-100-REV2",
        "Main MCU",
        "Installed",
        "R1",
        "RES-10K-0402",
        "Pull-up Resistor",
        "",
        "__proto__",
        "BAD-KEY",
        "Should be ignored",
        "Installed",
    ]
    ss_items = "".join(f"<si><t>{s}</t></si>" for s in shared_strings)
    ss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">{ss_items}</sst>'
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
        '<row r="1">'
        '<c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
        '<c r="C1" t="s"><v>2</v></c><c r="D1" t="s"><v>3</v></c>'
        "</row>"
        '<row r="2">'
        '<c r="A2" t="s"><v>4</v></c><c r="B2" t="s"><v>5</v></c>'
        '<c r="C2" t="s"><v>6</v></c><c r="D2" t="s"><v>7</v></c>'
        "</row>"
        '<row r="3">'
        '<c r="A3" t="s"><v>8</v></c><c r="B3" t="s"><v>9</v></c>'
        '<c r="C3" t="s"><v>10</v></c><c r="D3" t="s"><v>11</v></c>'
        "</row>"
        '<row r="4">'
        '<c r="A4" t="s"><v>12</v></c><c r="B4" t="s"><v>13</v></c>'
        '<c r="C4" t="s"><v>14</v></c><c r="D4" t="s"><v>15</v></c>'
        "</row>"
        "</sheetData></worksheet>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/sharedStrings.xml", ss_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def _build_binary_stl_bytes(tri_count: int = 24) -> bytes:
    header = b"XPROBE TEST BOARD 3D MODEL".ljust(80, b"\x00")
    out = bytearray(header)
    out.extend(struct.pack("<I", tri_count))
    for i in range(tri_count):
        x0 = float((i % 10) * 5.0)
        y0 = float((i // 10) * 5.0)
        z0 = 0.0 if i % 2 == 0 else 1.6
        out.extend(
            struct.pack(
                "<12fH",
                0.0, 0.0, 1.0,
                x0, y0, z0,
                x0 + 4.0, y0, z0,
                x0 + 2.0, y0 + 4.0, z0 + 0.4,
                0,
            )
        )
    return bytes(out)


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class VisecadParallelImportStaticTests(unittest.TestCase):
    """Fast static regression tests ensuring VisECAD shares worker helpers and uses Promise.all."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.src = PROCESSOR_JS.read_text(encoding="utf-8")

    def test_shared_worker_helpers_exist_and_terminate_in_finally(self) -> None:
        for fn_name, cmd in (
            ("parseNetlistWithWorker", "parseNetlist"),
            ("parse3dWithWorker", "parse3d"),
        ):
            pattern = re.compile(
                rf"async function {fn_name}\([^)]*\)\s*\{{.*?"
                rf"createProcessorWorkerClient\([^)]*\).*?"
                rf"worker\.call\('{cmd}'.*?"
                rf"finally\s*\{{\s*worker\.terminate\(\);\s*\}}",
                re.DOTALL,
            )
            self.assertRegex(
                self.src,
                pattern,
                f"Expected shared helper {fn_name} with '{cmd}' worker call and finally terminate()",
            )

    def test_visecad_branch_uses_promise_all_and_shared_worker_helpers(self) -> None:
        start = self.src.index("if (isVisecadMode) {")
        end = self.src.index("// Generic / Original workflow", start)
        visecad_body = self.src[start:end]

        self.assertIn("await Promise.all([", visecad_body)
        self.assertRegex(visecad_body, r"parseNetlistWithWorker\(files\.netlist(?:,\s*\{[^}]*\})?\)")
        self.assertRegex(visecad_body, r"parse3dWithWorker\(files\.model3d,\s*files\.model3dLib \|\| null(?:,\s*\{[^}]*\})?\)")
        self.assertNotIn("await parseNetlistFile(", visecad_body)
        self.assertNotIn("await parse3dModelFile(", visecad_body)

        # Ensure alignment happens strictly after Promise.all and schematic processing
        p_all_idx = visecad_body.index("await Promise.all([")
        sch_idx = visecad_body.index("await processSchematicCcz(")
        align_idx = visecad_body.index("align3dModelWithPcb(model3d, pcb)")
        self.assertLess(p_all_idx, sch_idx)
        self.assertLess(sch_idx, align_idx)

    def test_generic_branch_reuses_shared_worker_helpers(self) -> None:
        start = self.src.index("// Generic / Original workflow")
        end = self.src.index("return dataset;\n}", start)
        generic_body = self.src[start:end]

        self.assertRegex(generic_body, r"parseNetlistWithWorker\(files\.netlist(?:,\s*\{[^}]*\})?\)")
        self.assertRegex(generic_body, r"parse3dWithWorker\(files\.model3d,\s*files\.model3dLib \|\| null(?:,\s*\{[^}]*\})?\)")


class VisecadParallelImportBrowserTests(unittest.TestCase):
    """End-to-end headless Chromium tests verifying parity, concurrency, worker offload, and fallback."""

    server: ThreadingHTTPServer
    server_thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401
        except ImportError as exc:
            raise unittest.SkipTest(f"Playwright not available: {exc}")

        if not (VIEWER_DIR / "processor.js").exists():
            import subprocess
            import sys

            subprocess.run(
                [sys.executable, str(SOURCE_DIR / "build_all.py"), "--pwa-only"],
                cwd=str(REPO_ROOT),
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        handler = partial(_QuietHandler, directory=str(VIEWER_DIR))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()

        cls.fixtures = {
            "pcbCcz": base64.b64encode(_build_pcb_ccz_xml().encode("utf-8")).decode("ascii"),
            "schCcz": base64.b64encode(_build_sch_ccz_xml().encode("utf-8")).decode("ascii"),
            "netlist": base64.b64encode(_build_edif_netlist().encode("utf-8")).decode("ascii"),
            "bom": base64.b64encode(_build_bom_xlsx_bytes()).decode("ascii"),
            "model3d": base64.b64encode(_build_binary_stl_bytes(48)).decode("ascii"),
        }

    @classmethod
    def tearDownClass(cls) -> None:
        if hasattr(cls, "server"):
            cls.server.shutdown()
            cls.server.server_close()

    def _run_browser_script(self, js_body: str, arg: dict) -> dict:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
            )
            try:
                page = browser.new_page()
                page.goto(f"{self.base_url}/index.html", wait_until="domcontentloaded")
                page.add_script_tag(url=f"{self.base_url}/processor.js")
                page.wait_for_function("() => Boolean(window.__XPROBE_PROCESSOR__)")
                return page.evaluate(js_body, arg)
            finally:
                browser.close()

    def test_parallel_worker_import_parity_concurrency_and_termination(self) -> None:
        script = """async (fixtures) => {
          const b64ToFile = (b64, name) => {
            const raw = atob(b64);
            const bytes = new Uint8Array(raw.length);
            for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
            return new File([bytes], name);
          };
          const makeFiles = () => ({
            pcbCcz: b64ToFile(fixtures.pcbCcz, 'test_board_pcb.ccz'),
            schCcz: b64ToFile(fixtures.schCcz, 'test_board_sch.ccz'),
            netlist: b64ToFile(fixtures.netlist, 'test_board.edn'),
            bom: b64ToFile(fixtures.bom, 'test_board_bom.xlsx'),
            model3d: b64ToFile(fixtures.model3d, 'test_board.stl'),
          });
          const canonicalize = (ds) => JSON.stringify({
            design_id: ds.design_id,
            view_scope: ds.view_scope,
            sources: ds.sources,
            pcb: ds.pcb,
            schematic: ds.schematic,
            bom: ds.bom,
            edif_nets: ds.edif_nets,
            model3d: ds.model3d ? {
              ...ds.model3d,
              meshes: (ds.model3d.meshes || []).map((m) => ({
                ...m,
                positions: m.positions ? Array.from(m.positions) : null,
                normals: m.normals ? Array.from(m.normals) : null,
                indices: m.indices ? Array.from(m.indices) : null,
                colors: m.colors ? Array.from(m.colors) : null,
              })),
            } : null,
          });

          // 1. Instrument Worker to verify commands, transferables, concurrency, and termination
          const OrigWorker = window.Worker;
          const workerLog = [];
          let activeWorkers = 0;
          let maxConcurrentWorkers = 0;
          window.Worker = class TrackedWorker extends OrigWorker {
            constructor(url, opts) {
              super(url, opts);
              this._rec = { cmds: [], transferCounts: [], terminated: false, createdAt: performance.now() };
              workerLog.push(this._rec);
              activeWorkers++;
              if (activeWorkers > maxConcurrentWorkers) maxConcurrentWorkers = activeWorkers;
            }
            postMessage(msg, transfer) {
              this._rec.cmds.push(msg && msg.cmd ? msg.cmd : null);
              this._rec.transferCounts.push(Array.isArray(transfer) ? transfer.length : 0);
              return super.postMessage(msg, transfer);
            }
            terminate() {
              if (!this._rec.terminated) {
                this._rec.terminated = true;
                activeWorkers--;
              }
              return super.terminate();
            }
          };

          const progressMessages = [];
          const parallelDataset = await window.__XPROBE_PROCESSOR__.processDesignFilesOffline(
            makeFiles(),
            (m) => progressMessages.push(m)
          );

          // 2. Run main-thread fallback (Worker unavailable) as baseline reference
          window.Worker = undefined;
          const fallbackDataset = await window.__XPROBE_PROCESSOR__.processDesignFilesOffline(
            makeFiles(),
            () => {}
          );
          window.Worker = OrigWorker;

          return {
            parallelJson: canonicalize(parallelDataset),
            fallbackJson: canonicalize(fallbackDataset),
            workerLog,
            maxConcurrentWorkers,
            activeWorkers,
            progressMessages,
            hasProtoPollution: Object.prototype.hasOwnProperty.call(parallelDataset.bom, '__proto__'),
            u1Bom: parallelDataset.bom.U1,
            r1Bom: parallelDataset.bom.R1,
            pcbAlignment: parallelDataset.model3d?.pcbAlignment || null,
          };
        }"""

        res = self._run_browser_script(script, self.fixtures)

        # Byte-for-byte parity between worker-parallel and main-thread fallback
        self.assertEqual(res["parallelJson"], res["fallbackJson"])

        # Both parseNetlist and parse3d must have run in dedicated workers with transferable buffers
        all_cmds = [cmd for w in res["workerLog"] for cmd in w["cmds"]]
        self.assertIn("parseNetlist", all_cmds)
        self.assertIn("parse3d", all_cmds)
        self.assertGreaterEqual(
            res["maxConcurrentWorkers"],
            2,
            f"Expected >=2 concurrent workers (netlist + 3D), saw {res['maxConcurrentWorkers']}; log={res['workerLog']}",
        )
        for w in res["workerLog"]:
            self.assertTrue(w["terminated"], f"Worker was not terminated: {w}")
            self.assertTrue(all(c >= 1 for c in w["transferCounts"]), f"Expected transferable ArrayBuffer: {w}")
        self.assertEqual(res["activeWorkers"], 0)

        # Progress reporting: parallel stages first, then schematic, then finalization
        msgs = res["progressMessages"]
        self.assertTrue(
            any("VisECAD PCB + Netlist + BOM + 3D model in parallel" in m for m in msgs),
            f"Missing parallel progress message in {msgs}",
        )
        self.assertTrue(any("VisECAD Schematic" in m for m in msgs), f"Missing schematic progress in {msgs}")
        self.assertTrue(any("Finalizing cross-probe dataset" in m for m in msgs), f"Missing finalizing progress in {msgs}")

        # BOM merge & isUnsafeKey filtering & 3D alignment sanity
        self.assertFalse(res["hasProtoPollution"])
        self.assertEqual(res["u1Bom"]["status"], "POPULATED")
        self.assertEqual(res["u1Bom"]["desc"], "Main MCU")
        self.assertTrue(res["u1Bom"]["in_bom"])
        self.assertIsNotNone(res["pcbAlignment"])

    def test_worker_error_falls_back_to_main_thread_and_terminates(self) -> None:
        script = """async (fixtures) => {
          const b64ToFile = (b64, name) => {
            const raw = atob(b64);
            const bytes = new Uint8Array(raw.length);
            for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
            return new File([bytes], name);
          };
          const makeFiles = () => ({
            pcbCcz: b64ToFile(fixtures.pcbCcz, 'test_board_pcb.ccz'),
            schCcz: b64ToFile(fixtures.schCcz, 'test_board_sch.ccz'),
            netlist: b64ToFile(fixtures.netlist, 'test_board.edn'),
            bom: b64ToFile(fixtures.bom, 'test_board_bom.xlsx'),
            model3d: b64ToFile(fixtures.model3d, 'test_board.stl'),
          });

          const OrigWorker = window.Worker;
          const failingLog = [];
          window.Worker = class FailingWorker {
            constructor() {
              this._rec = { terminated: false, failedCmds: [] };
              failingLog.push(this._rec);
              this.onmessage = null;
              this.onerror = null;
            }
            postMessage(msg) {
              this._rec.failedCmds.push(msg.cmd);
              setTimeout(() => {
                if (this.onmessage) {
                  this.onmessage({ data: { id: msg.id, ok: false, error: 'Simulated worker crash' } });
                }
              }, 0);
            }
            terminate() {
              this._rec.terminated = true;
            }
          };

          const ds = await window.__XPROBE_PROCESSOR__.processDesignFilesOffline(makeFiles(), () => {});
          window.Worker = OrigWorker;

          return {
            failingLog,
            view_scope: ds.view_scope,
            compCount: ds.pcb?.components?.length || 0,
            edifNetCount: Object.keys(ds.edif_nets || {}).length,
            hasModel3d: Boolean(ds.model3d && ds.model3d.meshes?.length),
            hasAlignment: Boolean(ds.model3d && ds.model3d.pcbAlignment),
          };
        }"""

        res = self._run_browser_script(script, self.fixtures)
        self.assertEqual(len(res["failingLog"]), 2)
        for rec in res["failingLog"]:
            self.assertTrue(rec["terminated"], f"Failing worker was not terminated: {rec}")
        self.assertEqual(res["view_scope"], "split")
        self.assertEqual(res["compCount"], 2)
        self.assertGreaterEqual(res["edifNetCount"], 2)
        self.assertTrue(res["hasModel3d"])
        self.assertTrue(res["hasAlignment"])

    def test_schematic_only_and_pcb_only_visecad_modes(self) -> None:
        script = """async (fixtures) => {
          const b64ToFile = (b64, name) => {
            const raw = atob(b64);
            const bytes = new Uint8Array(raw.length);
            for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
            return new File([bytes], name);
          };

          const schOnly = await window.__XPROBE_PROCESSOR__.processDesignFilesOffline({
            schCcz: b64ToFile(fixtures.schCcz, 'only_sch.ccz'),
            netlist: b64ToFile(fixtures.netlist, 'only_sch.edn'),
          }, () => {});

          const pcbOnly = await window.__XPROBE_PROCESSOR__.processDesignFilesOffline({
            pcbCcz: b64ToFile(fixtures.pcbCcz, 'only_pcb.ccz'),
            model3d: b64ToFile(fixtures.model3d, 'only_pcb.stl'),
          }, () => {});

          return {
            schScope: schOnly.view_scope,
            schPcbComps: schOnly.pcb?.components?.length ?? -1,
            schPages: schOnly.schematic?.pages?.length ?? 0,
            pcbScope: pcbOnly.view_scope,
            pcbSchPages: pcbOnly.schematic?.pages?.length ?? -1,
            pcbComps: pcbOnly.pcb?.components?.length ?? 0,
            pcbHasAlignment: Boolean(pcbOnly.model3d?.pcbAlignment),
            pcbEdifNets: Object.keys(pcbOnly.edif_nets || {}),
          };
        }"""

        res = self._run_browser_script(script, self.fixtures)
        self.assertEqual(res["schScope"], "sch")
        self.assertEqual(res["schPcbComps"], 0)
        self.assertGreaterEqual(res["schPages"], 1)

        self.assertEqual(res["pcbScope"], "pcb")
        self.assertEqual(res["pcbSchPages"], 0)
        self.assertEqual(res["pcbComps"], 2)
        self.assertTrue(res["pcbHasAlignment"])
        self.assertIn("VCC_3V3", res["pcbEdifNets"])


if __name__ == "__main__":
    unittest.main()
