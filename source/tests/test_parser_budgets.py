"""Tests for cycle detection and expansion budgets in CCZ and IPC-2581 parsers."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"

try:
    from playwright.sync_api import sync_playwright
except Exception:  # pragma: no cover
    sync_playwright = None


def _build_ipc2581_xml(dict_user_xml: str, pad_body_xml: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<IPC-2581 revision="B">'
        "<Content>"
        '<DictionaryStandard units="MILLIMETER">'
        '<EntryStandard id="STD_C"><Circle diameter="0.5"/></EntryStandard>'
        "</DictionaryStandard>"
        f'<DictionaryUser units="MILLIMETER">{dict_user_xml}</DictionaryUser>'
        "</Content>"
        "<Ecad>"
        '<CadHeader units="MILLIMETER"/>'
        "<CadData>"
        '<Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>'
        '<Step name="BOARD">'
        '<LayerFeature layerRef="TOP">'
        '<Set net="N1">'
        f"{pad_body_xml}"
        "</Set>"
        "</LayerFeature>"
        "</Step>"
        "</CadData>"
        "</Ecad>"
        "</IPC-2581>"
    )


def _ipc_benign_xml() -> str:
    return _build_ipc2581_xml(
        "",
        '<Pad><Location x="1" y="2"/><StandardPrimitiveRef id="STD_C"/></Pad>',
    )


def _ipc_sibling_reuse_xml() -> str:
    dict_user = (
        '<EntryUser id="LEAF"><UserSpecial>'
        '<Circle diameter="0.4"/>'
        "</UserSpecial></EntryUser>"
        '<EntryUser id="PAIR"><UserSpecial>'
        '<UserPrimitiveRef id="LEAF"/>'
        '<UserPrimitiveRef id="LEAF"/>'
        "</UserSpecial></EntryUser>"
    )
    pads = (
        '<Pad><Location x="1" y="1"/><UserPrimitiveRef id="PAIR"/></Pad>'
        '<Pad><Location x="2" y="2"/><UserPrimitiveRef id="PAIR"/></Pad>'
    )
    return _build_ipc2581_xml(dict_user, pads)


def _ipc_cyclic_xml() -> str:
    # Self-referencing and mutual cycle that amplified to thousands of pads before fix.
    self_refs = "".join('<UserPrimitiveRef id="U1"/>' for _ in range(3))
    dict_user = (
        '<EntryUser id="U1"><UserSpecial>'
        '<Circle diameter="0.5"/>'
        f"{self_refs}"
        "</UserSpecial></EntryUser>"
    )
    return _build_ipc2581_xml(
        dict_user,
        '<Pad><Location x="0" y="0"/><UserPrimitiveRef id="U1"/></Pad>',
    )


def _ipc_mutual_cycle_xml() -> str:
    dict_user = (
        '<EntryUser id="A"><UserSpecial>'
        '<Circle diameter="0.5"/>'
        '<UserPrimitiveRef id="B"/>'
        '<UserPrimitiveRef id="B"/>'
        "</UserSpecial></EntryUser>"
        '<EntryUser id="B"><UserSpecial>'
        '<Circle diameter="0.3"/>'
        '<UserPrimitiveRef id="A"/>'
        '<UserPrimitiveRef id="A"/>'
        "</UserSpecial></EntryUser>"
    )
    return _build_ipc2581_xml(
        dict_user,
        '<Pad><Location x="0" y="0"/><UserPrimitiveRef id="A"/></Pad>',
    )


def _ipc_dag_4_level_xml() -> str:
    # 15^4 = 50,625 pads without expansion budget.
    refs_l1 = "".join('<UserPrimitiveRef id="L1"/>' for _ in range(15))
    refs_l2 = "".join('<UserPrimitiveRef id="L2"/>' for _ in range(15))
    refs_l3 = "".join('<UserPrimitiveRef id="L3"/>' for _ in range(15))
    refs_l4 = "".join('<Circle diameter="0.2"/>' for _ in range(15))
    dict_user = (
        f'<EntryUser id="L0"><UserSpecial>{refs_l1}</UserSpecial></EntryUser>'
        f'<EntryUser id="L1"><UserSpecial>{refs_l2}</UserSpecial></EntryUser>'
        f'<EntryUser id="L2"><UserSpecial>{refs_l3}</UserSpecial></EntryUser>'
        f'<EntryUser id="L3"><UserSpecial>{refs_l4}</UserSpecial></EntryUser>'
    )
    return _build_ipc2581_xml(
        dict_user,
        '<Pad><Location x="0" y="0"/><UserPrimitiveRef id="L0"/></Pad>',
    )


def _build_ccz_xml(geoms_xml: str) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<CCDoc>"
        '<Keywords><Keyword index="1" CCKeyword="NETNAME"/></Keywords>'
        '<Layers><Layer num="1" name="Signal"/></Layers>'
        '<Files><File geomType="17"/></Files>'
        '<Nets><Net name="N1"/></Nets>'
        f"<Geometries>{geoms_xml}</Geometries>"
        "</CCDoc>"
    )


def _ccz_cyclic_xml() -> str:
    inserts = "".join('<Insert geomNum="1" x="0" y="0"/>' for _ in range(3))
    geom = (
        '<Geometry num="1" geomType="17" name="Sheet1"><Datas>'
        '<PolyStruct layer="1"><Attrib key="1" val="N1"/>'
        '<Poly><Pnt x="0" y="0"/><Pnt x="1" y="0"/></Poly></PolyStruct>'
        f"{inserts}"
        "</Datas></Geometry>"
    )
    return _build_ccz_xml(geom)


def _ccz_mutual_cycle_xml() -> str:
    geoms = (
        '<Geometry num="1" geomType="17" name="Sheet1"><Datas>'
        '<Insert geomNum="2" x="0" y="0"/>'
        "</Datas></Geometry>"
        '<Geometry num="2" geomType="0" name="SymA"><Datas>'
        '<PolyStruct layer="1"><Attrib key="1" val="N1"/>'
        '<Poly><Pnt x="0" y="0"/><Pnt x="1" y="0"/></Poly></PolyStruct>'
        '<Insert geomNum="3" x="1" y="0"/>'
        "</Datas></Geometry>"
        '<Geometry num="3" geomType="0" name="SymB"><Datas>'
        '<PolyStruct layer="1"><Attrib key="1" val="N1"/>'
        '<Poly><Pnt x="0" y="0"/><Pnt x="0" y="1"/></Poly></PolyStruct>'
        '<Insert geomNum="2" x="0" y="1"/>'
        "</Datas></Geometry>"
    )
    return _build_ccz_xml(geoms)


def _ccz_sibling_reuse_xml() -> str:
    geoms = (
        '<Geometry num="1" geomType="17" name="Sheet1"><Datas>'
        '<Insert geomNum="2" x="0" y="0"/>'
        '<Insert geomNum="2" x="2" y="0"/>'
        '<Insert geomNum="2" x="4" y="0"/>'
        "</Datas></Geometry>"
        '<Geometry num="2" geomType="0" name="SymWire"><Datas>'
        '<PolyStruct layer="1"><Attrib key="1" val="N1"/>'
        '<Poly><Pnt x="0" y="0"/><Pnt x="1" y="0"/></Poly></PolyStruct>'
        "</Datas></Geometry>"
    )
    return _build_ccz_xml(geoms)


def _ccz_dag_budget_xml() -> str:
    # 20^4 = 160,000 leaf visits without a per-sheet budget.
    i2 = "".join('<Insert geomNum="2" x="0" y="0"/>' for _ in range(20))
    i3 = "".join('<Insert geomNum="3" x="0" y="0"/>' for _ in range(20))
    i4 = "".join('<Insert geomNum="4" x="0" y="0"/>' for _ in range(20))
    i5 = "".join('<Insert geomNum="5" x="0" y="0"/>' for _ in range(20))
    geoms = (
        f'<Geometry num="1" geomType="17" name="Sheet1"><Datas>{i2}</Datas></Geometry>'
        f'<Geometry num="2" geomType="0" name="L1"><Datas>{i3}</Datas></Geometry>'
        f'<Geometry num="3" geomType="0" name="L2"><Datas>{i4}</Datas></Geometry>'
        f'<Geometry num="4" geomType="0" name="L3"><Datas>{i5}</Datas></Geometry>'
        '<Geometry num="5" geomType="0" name="Leaf"><Datas>'
        '<PolyStruct layer="1"><Attrib key="1" val="N1"/>'
        '<Poly><Pnt x="0" y="0"/><Pnt x="1" y="0"/></Poly></PolyStruct>'
        "</Datas></Geometry>"
    )
    return _build_ccz_xml(geoms)


class Ipc2581BudgetNodeTests(unittest.TestCase):
    """Run IPC-2581 cycle and DAG budget tests directly in Node.js."""

    @unittest.skipUnless(shutil.which("node"), "node is required")
    def test_ipc2581_cycles_dag_and_benign_in_node(self) -> None:
        cases = {
            "benign": _ipc_benign_xml(),
            "sibling": _ipc_sibling_reuse_xml(),
            "cyclic": _ipc_cyclic_xml(),
            "mutual": _ipc_mutual_cycle_xml(),
            "dag4": _ipc_dag_4_level_xml(),
        }
        script = r"""
const fs = require('fs');
const vm = require('vm');
const cases = JSON.parse(process.argv[1]);
const procPath = process.argv[2];

const warnings = [];
const sandbox = {
  console: {
    log: () => {},
    info: () => {},
    error: (...a) => warnings.push(['error', a.join(' ')]),
    warn: (...a) => warnings.push(['warn', a.join(' ')]),
  },
  TextDecoder,
  TextEncoder,
  Uint8Array,
  ArrayBuffer,
  DataView,
  Map,
  Set,
  Promise,
  Math,
  Date,
  JSON,
  Number,
  String,
  Object,
  Array,
  RegExp,
  Error,
  parseFloat,
  parseInt,
  isNaN,
  isFinite,
  setTimeout,
  clearTimeout,
};
sandbox.globalThis = sandbox;
sandbox.window = sandbox;

vm.runInNewContext(fs.readFileSync(procPath, 'utf8'), sandbox);
const proc = sandbox.__XPROBE_PROCESSOR__;

function makeFile(text, name) {
  const buf = new TextEncoder().encode(text).buffer;
  return {
    name,
    size: buf.byteLength,
    text: async () => text,
    arrayBuffer: async () => buf,
    slice: (s, e) => ({ arrayBuffer: async () => buf.slice(s, e) }),
  };
}

(async () => {
  const out = {};
  for (const [key, xml] of Object.entries(cases)) {
    const startWarn = warnings.length;
    const t0 = Date.now();
    const res = await proc.parseFabricationFile(makeFile(xml, `${key}.xml`));
    const elapsedMs = Date.now() - t0;
    const padCount = (res.pcb.layers || []).reduce((acc, l) => acc + (l.pads ? l.pads.length : 0), 0);
    out[key] = {
      padCount,
      elapsedMs,
      warnings: warnings.slice(startWarn).map((w) => w[1]),
    };
  }
  process.stdout.write(JSON.stringify(out));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""
        proc = subprocess.run(
            ["node", "-e", script, json.dumps(cases), str(PROCESSOR_JS)],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        results = json.loads(proc.stdout)

        # Benign 1-pad file returns exactly 1 pad with no warnings
        self.assertEqual(results["benign"]["padCount"], 1)
        self.assertEqual(results["benign"]["warnings"], [])

        # Sibling reuse: 2 Pads * 2 sibling refs to LEAF = 4 pads, no warnings
        self.assertEqual(results["sibling"]["padCount"], 4)
        self.assertEqual(results["sibling"]["warnings"], [])

        # Self-cyclic UserPrimitiveRef: only 1 pad emitted (was 3,616), cycle warning logged
        self.assertEqual(results["cyclic"]["padCount"], 1)
        self.assertLess(results["cyclic"]["elapsedMs"], 2000)
        self.assertTrue(
            any("cyclic" in w.lower() for w in results["cyclic"]["warnings"]),
            f"Expected cycle warning, got: {results['cyclic']['warnings']}",
        )

        # Mutual A <-> B cycle: A emits 1 pad, calls B twice (sibling reuse of B), B skips A -> 1 + 2 = 3 pads
        self.assertEqual(results["mutual"]["padCount"], 3)
        self.assertTrue(
            any("cyclic" in w.lower() for w in results["mutual"]["warnings"]),
            f"Expected cycle warning, got: {results['mutual']['warnings']}",
        )

        # 4-level acyclic DAG (50,625 pads before fix): bounded well below 50,625 and fast
        self.assertGreater(results["dag4"]["padCount"], 0)
        self.assertLessEqual(results["dag4"]["padCount"], 10000)
        self.assertLess(results["dag4"]["elapsedMs"], 2000)
        self.assertTrue(
            any("truncated" in w.lower() for w in results["dag4"]["warnings"]),
            f"Expected truncation warning, got: {results['dag4']['warnings']}",
        )


@unittest.skipUnless(sync_playwright is not None, "playwright is required for browser tests")
class BrowserCczAndIpc2581BudgetTests(unittest.TestCase):
    """Run both CCZ and IPC-2581 parsers inside headless Chromium."""

    def test_ccz_and_ipc2581_in_chromium(self) -> None:
        payloads = {
            "cczCyclic": _ccz_cyclic_xml(),
            "cczMutual": _ccz_mutual_cycle_xml(),
            "cczSibling": _ccz_sibling_reuse_xml(),
            "cczDag": _ccz_dag_budget_xml(),
            "ipcBenign": _ipc_benign_xml(),
            "ipcSibling": _ipc_sibling_reuse_xml(),
            "ipcCyclic": _ipc_cyclic_xml(),
            "ipcDag": _ipc_dag_4_level_xml(),
        }

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-gpu"],
            )
            try:
                page = browser.new_page()
                console_warnings: list[str] = []
                page.on(
                    "console",
                    lambda msg: console_warnings.append(msg.text)
                    if msg.type == "warning"
                    else None,
                )
                page.set_content("<!doctype html><html><body></body></html>")
                page.add_script_tag(path=str(PROCESSOR_JS))

                results = page.evaluate(
                    """async (payloads) => {
                      const proc = window.__XPROBE_PROCESSOR__;
                      const runCcz = async (xml, name) => {
                        const t0 = performance.now();
                        const discovered = proc.discoverDesignFiles([new File([xml], name)]);
                        const res = await proc.processDesignFilesOffline(discovered.files);
                        const elapsedMs = performance.now() - t0;
                        const pages = res.schematic?.pages || [];
                        const segCount = pages.reduce(
                          (acc, pg) => acc + (pg.wires || []).reduce((wAcc, w) => wAcc + (w.segs || []).length, 0),
                          0
                        );
                        return { segCount, pageCount: pages.length, elapsedMs };
                      };
                      const runIpc = async (xml, name) => {
                        const t0 = performance.now();
                        const res = await proc.parseFabricationFile(new File([xml], name));
                        const elapsedMs = performance.now() - t0;
                        const padCount = (res.pcb?.layers || []).reduce(
                          (acc, l) => acc + (l.pads ? l.pads.length : 0),
                          0
                        );
                        return { padCount, elapsedMs };
                      };
                      return {
                        cczCyclic: await runCcz(payloads.cczCyclic, 'bomb_sch.ccz'),
                        cczMutual: await runCcz(payloads.cczMutual, 'mutual_sch.ccz'),
                        cczSibling: await runCcz(payloads.cczSibling, 'sibling_sch.ccz'),
                        cczDag: await runCcz(payloads.cczDag, 'dag_sch.ccz'),
                        ipcBenign: await runIpc(payloads.ipcBenign, 'benign.xml'),
                        ipcSibling: await runIpc(payloads.ipcSibling, 'sibling.xml'),
                        ipcCyclic: await runIpc(payloads.ipcCyclic, 'bomb_cyclic.xml'),
                        ipcDag: await runIpc(payloads.ipcDag, 'bomb_dag.xml'),
                      };
                    }""",
                    payloads,
                )
            finally:
                browser.close()

        # Cyclic CCZ: 1 wire segment (was 9,841 in 5,570 ms before fix)
        self.assertEqual(results["cczCyclic"]["segCount"], 1)
        self.assertLess(results["cczCyclic"]["elapsedMs"], 2000)

        # Mutual CCZ cycle: geom 2 + geom 3 = 2 segments
        self.assertEqual(results["cczMutual"]["segCount"], 2)
        self.assertLess(results["cczMutual"]["elapsedMs"], 2000)

        # Sibling reuse CCZ: 3 sibling inserts of geom 2 = 3 segments
        self.assertEqual(results["cczSibling"]["segCount"], 3)

        # Acyclic DAG CCZ (160,000 leaves without budget): bounded by 50,000 visits
        self.assertGreater(results["cczDag"]["segCount"], 0)
        self.assertLessEqual(results["cczDag"]["segCount"], 50000)
        self.assertLess(results["cczDag"]["elapsedMs"], 5000)

        # IPC-2581 checks in Chromium
        self.assertEqual(results["ipcBenign"]["padCount"], 1)
        self.assertEqual(results["ipcSibling"]["padCount"], 4)
        self.assertEqual(results["ipcCyclic"]["padCount"], 1)
        self.assertLess(results["ipcCyclic"]["elapsedMs"], 2000)
        self.assertGreater(results["ipcDag"]["padCount"], 0)
        self.assertLessEqual(results["ipcDag"]["padCount"], 10000)
        self.assertLess(results["ipcDag"]["elapsedMs"], 2000)

        # Verify warnings were emitted to console for cyclic and truncated runs
        self.assertTrue(
            any("VisECAD schematic sheet" in w and "cyclic" in w for w in console_warnings),
            f"Expected CCZ cycle warning in console, got: {console_warnings}",
        )
        self.assertTrue(
            any("VisECAD schematic sheet" in w and "expansion budget" in w for w in console_warnings),
            f"Expected CCZ budget warning in console, got: {console_warnings}",
        )
        self.assertTrue(
            any("IPC-2581 geometry truncated" in w and "cyclic" in w for w in console_warnings),
            f"Expected IPC-2581 cycle warning in console, got: {console_warnings}",
        )
        self.assertTrue(
            any("IPC-2581 geometry truncated" in w and "overly complex" in w for w in console_warnings),
            f"Expected IPC-2581 DAG truncation warning in console, got: {console_warnings}",
        )


if __name__ == "__main__":
    unittest.main()
