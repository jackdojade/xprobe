"""Parser conformance tests for VisECAD CCZ decoding, schNetPins format, and BOM ingestion/merge."""

from __future__ import annotations

import base64
import io
import json
import subprocess
import threading
import unittest
import zipfile
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _build_xlsx_bytes(sheets: list[tuple[str, list[list[str]]]], shared_strings: list[str] | None = None) -> bytes:
    """Build a minimal valid .xlsx ZIP archive with one or more worksheets."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if shared_strings is not None:
            si_xml = "".join(f"<si><t>{s}</t></si>" for s in shared_strings)
            zf.writestr(
                "xl/sharedStrings.xml",
                f'<?xml version="1.0" encoding="UTF-8"?><sst count="{len(shared_strings)}">{si_xml}</sst>',
            )
        for sheet_name, rows in sheets:
            row_xml_parts = []
            for r_idx, row in enumerate(rows, start=1):
                cells_xml = []
                for c_idx, val in enumerate(row):
                    col_letter = chr(ord("A") + c_idx)
                    cell_ref = f"{col_letter}{r_idx}"
                    if shared_strings is not None and val in shared_strings:
                        s_idx = shared_strings.index(val)
                        cells_xml.append(f'<c r="{cell_ref}" t="s"><v>{s_idx}</v></c>')
                    else:
                        cells_xml.append(f'<c r="{cell_ref}" t="inlineStr"><is><t>{val}</t></is></c>')
                row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')
            sheet_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet><sheetData>'
                + "".join(row_xml_parts)
                + "</sheetData></worksheet>"
            )
            zf.writestr(f"xl/worksheets/{sheet_name}", sheet_xml)
    return buf.getvalue()


def _build_visecad_sch_ccz_bytes(xml_str: str, encoding: str = "utf-8", zip_wrap: bool = True) -> bytes:
    raw = xml_str.encode(encoding)
    if not zip_wrap:
        return raw
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("schematic.cc", raw)
    return buf.getvalue()


def _sample_sch_xml(value_symbol: str = "10kΩ ±1% 4.7µF") -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<CCDoc>'
        '<Keywords>'
        '<Keyword index="1" CCKeyword="Designator"/>'
        '<Keyword index="2" CCKeyword="INSTANCENAME"/>'
        '<Keyword index="3" CCKeyword="compDesignator"/>'
        '<Keyword index="4" CCKeyword="pinDesignator"/>'
        '<Keyword index="5" CCKeyword="Value"/>'
        '<Keyword index="6" CCKeyword="@PRINTORDER"/>'
        '<Keyword index="7" CCKeyword="@Sheet"/>'
        '</Keywords>'
        '<Layers>'
        '<Layer num="1" name="Symbol" layerType="0"/>'
        '<Layer num="2" name="Signal" layerType="0"/>'
        '<Layer num="8" name="Text" layerType="0"/>'
        '</Layers>'
        '<Geometries>'
        '<Geometry num="100" name="SYM_COMP" geomType="11">'
        '<Datas>'
        '<PolyStruct layer="1"><Poly>'
        '<Pnt x="0" y="0"/><Pnt x="10" y="0"/><Pnt x="10" y="6"/><Pnt x="0" y="6"/>'
        '</Poly></PolyStruct>'
        '</Datas>'
        '</Geometry>'
        '<Geometry num="1" name="Sheet1 (Main)" geomType="17">'
        '<Datas>'
        '<Insert insertType="0" x="0" y="0">'
        '<Attrib key="6" val="1"/>'
        '<Attrib key="7" val="Main"/>'
        '</Insert>'
        '<Insert insertType="11" refName="INST_R1" geomNum="100" x="10" y="10">'
        '<Attrib key="1" val="R1" visible="1" x="0" y="0" height="0.2" layer="8"/>'
        '<Attrib key="2" val="INST_R1" visible="0"/>'
        f'<Attrib key="5" val="{value_symbol}" visible="1" x="0" y="1" height="0.2" layer="8"/>'
        '</Insert>'
        '<Insert insertType="11" refName="INST_U1" geomNum="100" x="30" y="10">'
        '<Attrib key="1" val="U1" visible="1" x="0" y="0" height="0.2" layer="8"/>'
        '<Attrib key="2" val="INST_U1" visible="0"/>'
        '</Insert>'
        '</Datas>'
        '</Geometry>'
        '</Geometries>'
        '<Files>'
        '<File name="TEST_SCH" geomNum="1" geomType="17"/>'
        '</Files>'
        '<Nets>'
        '<Net name="VCC_3V3">'
        '<CompPin comp="INST_U1" pin="2"><Attrib key="3" val="U1"/><Attrib key="4" val="2"/></CompPin>'
        '<CompPin comp="INST_R1" pin="1"><Attrib key="3" val="R1"/><Attrib key="4" val="1"/></CompPin>'
        '<CompPin comp="INST_R1" pin="1"><Attrib key="3" val="R1"/><Attrib key="4" val="1"/></CompPin>'
        '</Net>'
        '<Net name="GND">'
        '<CompPin comp="INST_U1" pin="1"><Attrib key="3" val="U1"/><Attrib key="4" val="1"/></CompPin>'
        '</Net>'
        '</Nets>'
        '</CCDoc>'
    )


def _sample_pcb_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<CCDoc>'
        '<Keywords>'
        '<Keyword index="1" CCKeyword="Value"/>'
        '<Keyword index="2" CCKeyword="DXDB_LIBNAME"/>'
        '<Keyword index="3" CCKeyword="TopPartGeometry"/>'
        '<Keyword index="4" CCKeyword="LOADED"/>'
        '</Keywords>'
        '<Layers>'
        '<Layer num="1" name="TOP" layerType="1" electricStackup="1"/>'
        '<Layer num="2" name="OUTLINE" layerType="28"/>'
        '</Layers>'
        '<Geometries>'
        '<Geometry num="10" name="PAD_ROUND" geomType="0" shape="1" sizeA="0.8"/>'
        '<Geometry num="11" name="PADSTACK_1" geomType="1">'
        '<Datas><Insert insertType="0" layer="1" geomNum="10" x="0" y="0"/></Datas>'
        '</Geometry>'
        '<Geometry num="20" name="PKG_0402" originalName="0402" geomType="3">'
        '<Datas>'
        '<Insert insertType="2" refName="1" geomNum="11" x="-1" y="0"/>'
        '<Insert insertType="2" refName="2" geomNum="11" x="1" y="0"/>'
        '</Datas>'
        '</Geometry>'
        '<Geometry num="1" name="BOARD_TOP" geomType="5">'
        '<Datas>'
        '<PolyStruct layer="2"><Poly>'
        '<Pnt x="0" y="0"/><Pnt x="40" y="0"/><Pnt x="40" y="20"/><Pnt x="0" y="20"/>'
        '</Poly></PolyStruct>'
        '<Insert insertType="3" refName="R1" geomNum="20" x="10" y="10" angle="0">'
        '<Attrib key="1" val="10kΩ"/>'
        '<Attrib key="2" val="ResLib"/>'
        '<Attrib key="3" val="0402"/>'
        '</Insert>'
        '<Insert insertType="3" refName="R2" geomNum="20" x="25" y="10" angle="0">'
        '<Attrib key="1" val="4.7kΩ"/>'
        '<Attrib key="2" val="ResLib"/>'
        '<Attrib key="3" val="0402"/>'
        '</Insert>'
        '</Datas>'
        '</Geometry>'
        '</Geometries>'
        '<Files>'
        '<File name="TEST_PCB" geomNum="1" geomType="5"/>'
        '</Files>'
        '<Variants>'
        '<Variant name="Default">'
        '<VariantItem name="R1"><Attrib key="4" val="FALSE"/></VariantItem>'
        '</Variant>'
        '</Variants>'
        '<Nets>'
        '<Net name="VCC_3V3">'
        '<CompPin comp="R1" pin="1" pinCoords="1" x="9" y="10"/>'
        '<CompPin comp="R2" pin="1" pinCoords="1" x="24" y="10"/>'
        '</Net>'
        '<Net name="GND">'
        '<CompPin comp="R1" pin="2" pinCoords="1" x="11" y="10"/>'
        '<CompPin comp="R2" pin="2" pinCoords="1" x="26" y="10"/>'
        '</Net>'
        '</Nets>'
        '</CCDoc>'
    )


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class ParserConformanceNodeTests(unittest.TestCase):
    """Fast Node.js unit tests for decoding, BOM discovery, CSV/TSV parsing, and BOM merge."""

    def _run_node(self, script: str) -> dict:
        wrapper = f"""
const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, 'utf8');
const sandbox = {{
  globalThis: null,
  TextDecoder, TextEncoder, console,
  Uint8Array, Uint16Array, Uint32Array, Int8Array, Int16Array, Int32Array,
  Float32Array, Float64Array, ArrayBuffer, DataView,
  Map, Set, Math, Number, String, Array, Object, RegExp,
  Error, TypeError, RangeError, JSON, Infinity, NaN,
  isFinite, isNaN, parseInt, parseFloat, Promise,
}};
sandbox.globalThis = sandbox;
vm.runInNewContext(code, sandbox, {{ filename: 'processor.js' }});
const proc = sandbox.__XPROBE_PROCESSOR__;
function makeFile(name, data) {{
  const buf = Buffer.isBuffer(data) ? data : Buffer.from(data, 'utf8');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {{
    name,
    size: buf.length,
    async arrayBuffer() {{ return ab; }},
    async text() {{ return buf.toString('utf8'); }},
  }};
}}
(async () => {{
  const res = await (async () => {{
{script}
  }})();
  process.stdout.write(JSON.stringify(res));
}})().catch((err) => {{
  console.error(err && err.stack ? err.stack : err);
  process.exit(1);
}});
"""
        completed = subprocess.run(
            ["node", "-e", wrapper],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        self.assertEqual(
            completed.returncode,
            0,
            f"Node script failed:\nSTDOUT:\n{completed.stdout}\nSTDERR:\n{completed.stderr}",
        )
        return json.loads(completed.stdout)

    def test_visecad_utf8_decoding_and_latin1_fallback(self) -> None:
        res = self._run_node(
            """
            const utf8Text = '10kΩ ±1% 4.7µF 日本語';
            const utf8Bytes = new TextEncoder().encode(utf8Text);
            const decodedUtf8 = proc.decodeCczBytes(utf8Bytes);

            // Legacy ISO-8859-1 bytes: 0xB5 (µ), 0xB1 (±), 0xE9 (é) — invalid UTF-8 sequence
            const latin1Bytes = new Uint8Array([0x34, 0x2e, 0x37, 0xb5, 0x46, 0x20, 0xb1, 0x35, 0x25, 0x20, 0xe9]);
            const decodedLatin1 = proc.decodeCczBytes(latin1Bytes);
            return { decodedUtf8, decodedLatin1 };
            """
        )
        self.assertEqual(res["decodedUtf8"], "10kΩ ±1% 4.7µF 日本語")
        self.assertEqual(res["decodedLatin1"], "4.7µF ±5% é")

    def test_discover_design_files_csv_tsv_and_pnp_exclusion(self) -> None:
        res = self._run_node(
            """
            const f = (name) => ({ name, size: 10 });
            const csvWithPnp = proc.discoverDesignFiles([
              f('board_sch.pdf'),
              f('board.tgz'),
              f('board_cpl.csv'),
              f('pick_and_place.csv'),
              f('board_bom.csv'),
            ]);
            const tsvWithPos = proc.discoverDesignFiles([
              f('board_sch.pdf'),
              f('board.tgz'),
              f('board-all-pos.csv'),
              f('parts_list.tsv'),
            ]);
            const onlyPnp = proc.discoverDesignFiles([
              f('board_sch.pdf'),
              f('board.tgz'),
              f('board_position.csv'),
              f('board_xy.tsv'),
            ]);
            const bomCsvBeatsGenericXlsx = proc.discoverDesignFiles([
              f('board_sch.pdf'),
              f('board.tgz'),
              f('notes.xlsx'),
              f('project_BOM.csv'),
            ]);
            return {
              csvWithPnp: csvWithPnp.files.bom && csvWithPnp.files.bom.name,
              tsvWithPos: tsvWithPos.files.bom && tsvWithPos.files.bom.name,
              onlyPnp: onlyPnp.files.bom && onlyPnp.files.bom.name,
              bomCsvBeatsGenericXlsx: bomCsvBeatsGenericXlsx.files.bom && bomCsvBeatsGenericXlsx.files.bom.name,
            };
            """
        )
        self.assertEqual(res["csvWithPnp"], "board_bom.csv")
        self.assertEqual(res["tsvWithPos"], "parts_list.tsv")
        self.assertIsNone(res["onlyPnp"])
        self.assertEqual(res["bomCsvBeatsGenericXlsx"], "project_BOM.csv")

    def test_parse_csv_and_tsv_bom_with_reference_headers_and_dnp(self) -> None:
        res = self._run_node(
            """
            const csvText = [
              'Reference,Value,Footprint,Manufacturer,Manufacturer Part Number,Description,DNP',
              '"R1, R2",10k,0402,Yageo,RC0402FR-0710KL,"RES 10K 1% 0402",No',
              'C1,100nF,0402,Murata,GRM155R71C104KA88D,"CAP 100NF 16V 10% 0402",Yes',
            ].join('\\r\\n');
            const tsvText = [
              'Ref\\tValue\\tMPN\\tPopulated',
              'U1\\tSTM32F4\\tSTM32F405RGT6\\tYes',
              'R9\\t0R\\tRC0402JR-070RL\\tNo',
            ].join('\\n');
            const csvBom = await proc.parseBomFile(makeFile('design_bom.csv', csvText));
            const tsvBom = await proc.parseBomFile(makeFile('design_bom.tsv', tsvText));
            return { csvBom, tsvBom };
            """
        )
        csv_bom = res["csvBom"]
        self.assertEqual(csv_bom["R1"]["mpn"], "RC0402FR-0710KL")
        self.assertEqual(csv_bom["R1"]["mfg"], "Yageo")
        self.assertEqual(csv_bom["R1"]["value"], "10k")
        self.assertEqual(csv_bom["R1"]["package"], "0402")
        self.assertEqual(csv_bom["R1"]["status"], "POPULATED")
        self.assertEqual(csv_bom["R2"]["mpn"], "RC0402FR-0710KL")
        self.assertEqual(csv_bom["C1"]["status"], "DNP")
        self.assertEqual(csv_bom["C1"]["voltage"], "16V")
        self.assertEqual(csv_bom["C1"]["tolerance"], "10%")

        tsv_bom = res["tsvBom"]
        self.assertEqual(tsv_bom["U1"]["mpn"], "STM32F405RGT6")
        self.assertEqual(tsv_bom["U1"]["status"], "POPULATED")
        self.assertEqual(tsv_bom["R9"]["status"], "DNP")

    def test_bom_merge_preserves_metadata(self) -> None:
        res = self._run_node(
            """
            const existing = {
              mpn: '',
              mfg: '',
              value: '10k',
              tolerance: '1%',
              voltage: '50V',
              dielectric: 'C0G',
              package: '0402',
              desc: '',
              status: 'DNP',
              block: 'PWR',
              library: 'ResLib',
              cell: 'R0402',
              dxdb_lib: 'DX_RES',
              in_bom: false,
              in_edif: true,
              in_ccz: true,
              pin_count: 2,
            };
            const incoming = {
              mpn: 'RC0402FR-0710KL',
              mfg: 'Yageo',
              value: '',
              tolerance: '',
              voltage: '',
              dielectric: '',
              package: '',
              desc: 'RES SMD 10K OHM 1% 0402',
              status: 'POPULATED',
              block: '',
              library: '',
              cell: '',
              in_bom: true,
              in_edif: false,
              pin_count: 0,
            };
            const merged = proc.mergeBomEntry(existing, incoming);

            const popExisting = { ...existing, status: 'POPULATED' };
            const dnpIncoming = { ...incoming, status: 'DNP' };
            const upgradedToDnp = proc.mergeBomEntry(popExisting, dnpIncoming);

            return { merged, upgradedToDnp };
            """
        )
        m = res["merged"]
        self.assertEqual(m["mpn"], "RC0402FR-0710KL")
        self.assertEqual(m["mfg"], "Yageo")
        self.assertEqual(m["desc"], "RES SMD 10K OHM 1% 0402")
        self.assertEqual(m["value"], "10k")
        self.assertEqual(m["package"], "0402")
        self.assertEqual(m["library"], "ResLib")
        self.assertEqual(m["cell"], "R0402")
        self.assertEqual(m["dxdb_lib"], "DX_RES")
        self.assertEqual(m["status"], "DNP")
        self.assertEqual(m["pin_count"], 2)
        self.assertTrue(m["in_edif"])
        self.assertTrue(m["in_ccz"])
        self.assertTrue(m["in_bom"])

        self.assertEqual(res["upgradedToDnp"]["status"], "DNP")


class ParserConformanceBrowserTests(unittest.TestCase):
    """End-to-end Chromium tests verifying DOMParser-based XLSX & VisECAD CCZ pipelines."""

    server: ThreadingHTTPServer
    server_thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401
        except ImportError as exc:
            raise unittest.SkipTest(f"Playwright not available: {exc}")

        vendor_dir = SOURCE_DIR / "vendor"

        class Handler(_QuietHandler):
            def __init__(self, *args: object, **kwargs: object) -> None:
                super().__init__(*args, directory=str(vendor_dir), **kwargs)

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        if hasattr(cls, "server"):
            cls.server.shutdown()
            cls.server.server_close()

    def test_visecad_utf8_schnets_and_multisheet_xlsx_bom_merge(self) -> None:
        from playwright.sync_api import sync_playwright

        sch_utf8_b64 = base64.b64encode(_build_visecad_sch_ccz_bytes(_sample_sch_xml("10kΩ ±1% 4.7µF"), "utf-8")).decode("ascii")
        sch_latin1_b64 = base64.b64encode(_build_visecad_sch_ccz_bytes(_sample_sch_xml("4.7µF ±5%"), "iso-8859-1")).decode("ascii")
        pcb_b64 = base64.b64encode(_build_visecad_sch_ccz_bytes(_sample_pcb_xml(), "utf-8")).decode("ascii")

        # Multi-sheet XLSX: sheet1 is a cover page without BOM headers; sheet2 has Reference header & DNP column
        xlsx_bytes = _build_xlsx_bytes(
            [
                ("sheet1.xml", [["Project", "TestBoard"], ["Revision", "Rev A"]]),
                (
                    "sheet2.xml",
                    [
                        ["Reference", "MPN", "Manufacturer", "Description", "DNP"],
                        ["R1", "RC0402FR-0710KL", "Yageo", "RES 10K 1% 0402", ""],
                        ["R2", "RC0402FR-074K7L", "Yageo", "RES 4.7K 1% 0402", "Yes"],
                    ],
                ),
            ]
        )
        xlsx_b64 = base64.b64encode(xlsx_bytes).decode("ascii")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content("<!doctype html><html><head></head><body></body></html>")
                page.add_script_tag(url=f"{self.base_url}/processor.js")
                result = page.evaluate(
                    """
                    async ({ schUtf8B64, schLatin1B64, pcbB64, xlsxB64 }) => {
                      const b64ToFile = (b64, name) => {
                        const bin = atob(b64);
                        const bytes = new Uint8Array(bin.length);
                        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
                        return new File([bytes], name);
                      };
                      const proc = window.__XPROBE_PROCESSOR__;

                      // 1. Multi-sheet XLSX with Reference header & DNP column
                      const xlsxFile = b64ToFile(xlsxB64, 'Board_BOM.xlsx');
                      const parsedXlsx = await proc.parseBomXlsxFile(xlsxFile);

                      // 2. Full VisECAD pipeline with UTF-8 SCH CCZ + PCB CCZ + multi-sheet XLSX BOM
                      const schUtf8File = b64ToFile(schUtf8B64, 'TEST_SCH.ccz');
                      const pcbFile = b64ToFile(pcbB64, 'TEST_PCB.ccz');
                      const dataset = await proc.processDesignFilesOffline({
                        schCcz: schUtf8File,
                        pcbCcz: pcbFile,
                        bom: xlsxFile,
                      });

                      // 3. Latin-1 SCH CCZ fallback
                      const schLatin1File = b64ToFile(schLatin1B64, 'LEGACY_SCH.ccz');
                      const latin1Dataset = await proc.processDesignFilesOffline({
                        schCcz: schLatin1File,
                      });

                      return {
                        parsedXlsx,
                        edifNets: dataset.edif_nets,
                        bomR1: dataset.bom.R1,
                        bomR2: dataset.bom.R2,
                        utf8Texts: dataset.schematic.pages[0]?.text_items || [],
                        latin1Nets: latin1Dataset.edif_nets,
                      };
                    }
                    """,
                    {
                        "schUtf8B64": sch_utf8_b64,
                        "schLatin1B64": sch_latin1_b64,
                        "pcbB64": pcb_b64,
                        "xlsxB64": xlsx_b64,
                    },
                )
            finally:
                browser.close()

        # Verify multi-sheet XLSX parsed sheet2 via 'Reference' header and DNP column
        self.assertEqual(result["parsedXlsx"]["R1"]["mpn"], "RC0402FR-0710KL")
        self.assertEqual(result["parsedXlsx"]["R2"]["status"], "DNP")

        # Verify VisECAD schNetPins -> edif_nets emits deduplicated sorted "REF.PIN" strings
        self.assertEqual(result["edifNets"]["VCC_3V3"], ["R1.1", "U1.2"])
        self.assertEqual(result["edifNets"]["GND"], ["U1.1"])
        self.assertEqual(result["latin1Nets"]["VCC_3V3"], ["R1.1", "U1.2"])

        # Verify BOM merge preserved CCZ metadata (DNP, UTF-8 value, package, library, pin_count, in_ccz)
        r1 = result["bomR1"]
        self.assertEqual(r1["mpn"], "RC0402FR-0710KL")
        self.assertEqual(r1["mfg"], "Yageo")
        self.assertEqual(r1["value"], "10kΩ")
        self.assertEqual(r1["package"], "0402")
        self.assertEqual(r1["library"], "ResLib")
        self.assertEqual(r1["status"], "DNP")
        self.assertEqual(r1["pin_count"], 2)
        self.assertTrue(r1["in_ccz"])
        self.assertTrue(r1["in_bom"])

        # Verify explicit BOM DNP upgraded POPULATED CCZ component R2 to DNP while keeping UTF-8 value/pin_count
        r2 = result["bomR2"]
        self.assertEqual(r2["status"], "DNP")
        self.assertEqual(r2["value"], "4.7kΩ")
        self.assertEqual(r2["pin_count"], 2)


if __name__ == "__main__":
    unittest.main()
