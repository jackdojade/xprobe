"""Conformance and format coverage tests for the modular netlist parser registry."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _run_node(script: str) -> dict:
    proc = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Node script failed (rc={proc.returncode})\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return json.loads(proc.stdout)


NODE_HARNESS_PREAMBLE = f"""
const fs = require('fs');
const vm = require('vm');
const zlib = require('zlib');

// Minimal DecompressionStream polyfill for Node if needed (Node 22 has native DecompressionStream)
const code = fs.readFileSync({json.dumps(str(PROCESSOR_JS))}, 'utf8');
const sandbox = {{
  console,
  TextDecoder,
  TextEncoder,
  Uint8Array,
  Uint16Array,
  Uint32Array,
  Int32Array,
  Float32Array,
  Float64Array,
  ArrayBuffer,
  DataView,
  Map,
  Set,
  Promise,
  RegExp,
  Error,
  Math,
  Date,
  Object,
  Array,
  String,
  Number,
  Boolean,
  JSON,
  parseInt,
  parseFloat,
  isNaN,
  isFinite,
  DecompressionStream,
  Blob,
  URL,
}};
sandbox.globalThis = sandbox;
sandbox.window = sandbox;
vm.runInNewContext(code, sandbox);
const proc = sandbox.__XPROBE_PROCESSOR__;

function makeFile(name, content) {{
  const buf = typeof content === 'string' ? Buffer.from(content, 'utf8') : Buffer.from(content);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {{
    name,
    size: buf.length,
    async text() {{ return buf.toString('utf8'); }},
    async arrayBuffer() {{ return ab; }},
    slice(s, e) {{
      const sub = buf.subarray(s, e);
      const sab = sub.buffer.slice(sub.byteOffset, sub.byteOffset + sub.byteLength);
      return {{ async arrayBuffer() {{ return sab; }} }};
    }},
  }};
}}

// Build a minimal uncompressed (STORE) ZIP buffer in pure JS
function buildZip(entries) {{
  const localParts = [];
  const centralParts = [];
  let offset = 0;
  for (const [name, content] of entries) {{
    const nameBuf = Buffer.from(name, 'utf8');
    const dataBuf = typeof content === 'string' ? Buffer.from(content, 'utf8') : Buffer.from(content);
    const local = Buffer.alloc(30 + nameBuf.length);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(0, 6);
    local.writeUInt16LE(0, 8);
    local.writeUInt16LE(0, 10);
    local.writeUInt16LE(0, 12);
    local.writeUInt32LE(0, 14);
    local.writeUInt32LE(dataBuf.length, 18);
    local.writeUInt32LE(dataBuf.length, 22);
    local.writeUInt16LE(nameBuf.length, 26);
    local.writeUInt16LE(0, 28);
    nameBuf.copy(local, 30);
    localParts.push(local, dataBuf);

    const central = Buffer.alloc(46 + nameBuf.length);
    central.writeUInt32LE(0x02014b50, 0);
    central.writeUInt16LE(20, 4);
    central.writeUInt16LE(20, 6);
    central.writeUInt16LE(0, 8);
    central.writeUInt16LE(0, 10);
    central.writeUInt16LE(0, 12);
    central.writeUInt16LE(0, 14);
    central.writeUInt32LE(0, 16);
    central.writeUInt32LE(dataBuf.length, 20);
    central.writeUInt32LE(dataBuf.length, 24);
    central.writeUInt16LE(nameBuf.length, 28);
    central.writeUInt16LE(0, 30);
    central.writeUInt16LE(0, 32);
    central.writeUInt16LE(0, 34);
    central.writeUInt16LE(0, 36);
    central.writeUInt32LE(0, 38);
    central.writeUInt32LE(offset, 42);
    nameBuf.copy(central, 46);
    centralParts.push(central);
    offset += local.length + dataBuf.length;
  }}
  const centralBuf = Buffer.concat(centralParts);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(centralBuf.length, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);
  return Buffer.concat([...localParts, centralBuf, eocd]);
}}
"""


class NetlistParserRegistryTests(unittest.TestCase):
    def test_registry_structure_and_eleven_formats(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  const ids = proc.NETLIST_PARSER_REGISTRY.map((e) => e.id);
  const validShape = proc.NETLIST_PARSER_REGISTRY.every(
    (e) => typeof e.id === 'string' && Array.isArray(e.extensions) && typeof e.detect === 'function' && typeof e.parse === 'function'
  );
  console.log(JSON.stringify({ ids, validShape }));
})();
"""
        )
        self.assertTrue(res["validShape"])
        self.assertEqual(len(res["ids"]), 11)
        for fmt in (
            "edif",
            "kicad",
            "kicad_xml",
            "pads",
            "cadstar",
            "allegro_dat",
            "allegro",
            "ipcd356",
            "protel",
            "orcadpcb2",
            "spice",
        ):
            self.assertIn(fmt, res["ids"])

    def test_conformance_ipcd356_nname_alias(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  const ipcText = [
    'P  VER IPC-D-356',
    'P  UNITS CUST 0',
    'P  NNAME01 LONG_SIGNAL_NET_NAME_SPI_CLK',
    '317NNAME01          R1    -1   D0100PA00X+010000Y+020000X0050Y0050R000',
    '327NNAME01          U1    -5         A01X+030000Y+020000X0040Y0040R000',
    '367NNAME01          H1    -1         A00X+040000Y+020000X0040Y0040R000',
    '999',
  ].join('\\n');
  const parsed = await proc.parseNetlistFile(makeFile('board.d356', ipcText));
  console.log(JSON.stringify({
    format: parsed.format,
    nets: parsed.edifNetPins,
    padNets: parsed.ipc356Pads.map((p) => p.net),
  }));
})();
"""
        )
        self.assertEqual(res["format"], "ipcd356")
        self.assertIn("LONG_SIGNAL_NET_NAME_SPI_CLK", res["nets"])
        self.assertNotIn("NNAME01", res["nets"])
        self.assertEqual(res["nets"]["LONG_SIGNAL_NET_NAME_SPI_CLK"], ["R1.1", "U1.5"])
        self.assertEqual(
            res["padNets"],
            [
                "LONG_SIGNAL_NET_NAME_SPI_CLK",
                "LONG_SIGNAL_NET_NAME_SPI_CLK",
                "LONG_SIGNAL_NET_NAME_SPI_CLK",
            ],
        )

    def test_conformance_edif_renamed_port_id(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  const edifText = `
  (edif TEST
    (edifVersion 2 0 0)
    (edifLevel 0)
    (keywordMap (keywordLevel 0))
    (library LIB1
      (edifLevel 0)
      (technology (numberDefinition))
      (cell RES
        (cellType GENERIC)
        (view NET
          (viewType NETLIST)
          (interface
            (port (rename &1 "1"))
            (port (rename &2 "2") (designator "2A"))
          )
        )
      )
      (cell TOP
        (cellType GENERIC)
        (view NET
          (viewType NETLIST)
          (interface)
          (contents
            (instance R1
              (viewRef NET (cellRef RES (libraryRef LIB1)))
              (designator "R1")
              (property Value (string "10k"))
            )
            (net VCC
              (joined
                (portRef &1 (instanceRef R1))
              )
            )
            (net GND
              (joined
                (portRef &2 (instanceRef R1))
              )
            )
          )
        )
      )
    )
    (design TOP (cellRef TOP (libraryRef LIB1)))
  )`;
  const parsed = await proc.parseNetlistFile(makeFile('design.edn', edifText));
  console.log(JSON.stringify({
    format: parsed.format,
    nets: parsed.edifNetPins,
    r1: parsed.edifParts.R1,
  }));
})();
"""
        )
        self.assertEqual(res["format"], "edif")
        self.assertEqual(res["nets"]["VCC"], ["R1.1"])
        self.assertEqual(res["nets"]["GND"], ["R1.2A"])
        self.assertEqual(res["r1"]["value"], "10k")

    def test_conformance_pads_cadstar_orcad_allegro_fixes(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  const padsText = [
    '*PADS-PCB*',
    '*PART*',
    '*REMARK* Resistors section',
    'R1 0603',
    'C1 0402',
    '*NET*',
    '*SIGNAL* VCC',
    '*REMARK* Power pins',
    'R1.1 C1.1',
    '*END*',
  ].join('\\n');
  const pads = await proc.parseNetlistFile(makeFile('board.asc', padsText));

  const cadstarText = [
    '.HEA',
    '.ADD_COM R1 "10k" "0603"',
    '.ADD_COM C1 "100n" "0402"',
    '.ADD_TER R1 1 "VCC"',
    '',
    '.ATT_NET "WIDTH" "0.2"',
    '.TER C1 1',
    '',
    'R1 2',
    '.END',
  ].join('\\n');
  const cadstar = await proc.parseNetlistFile(makeFile('board.frp', cadstarText));

  const orcadText = [
    '( { OrCAD PCB II }',
    '  ( 0603 R1 10 kOhm 1%',
    '    ( 1',
    '      VCC )',
    '    ( 2 GND )',
    '  )',
    '  ( /5E1A2B3C SOIC-8 U1 LM358 Dual',
    '    ( 8 VCC )',
    '  )',
    ')*',
  ].join('\\n');
  const orcad = await proc.parseNetlistFile(makeFile('board.net', orcadText));

  const allegroNet = [
    '$PACKAGES',
    '0603 ! R_DEV !',
    '  10k ; R1,',
    '  R2',
    '$NETS',
    "'NET;1' ; R1.1 ,",
    '  R2.1',
    '$END',
  ].join('\\n');
  const allegroDev = [
    '(DEVICE FILE: R_DEV)',
    'PACKAGE 0603',
    'CLASS DISCRETE',
    'PINCOUNT 2',
    'FUNCTION G1 R_DEV 1 2',
    'SWAPINFO 1 2',
    'PINSWAP 1 2',
    'TEXT DO_NOT_TREAT_AS_PIN',
    'PACKAGEPROP VALUE 10k',
    'END',
  ].join('\\n');
  const allegroZip = buildZip([
    ['netlist.tel', allegroNet],
    ['devices/r_dev.txt', allegroDev],
  ]);
  const allegro = await proc.parseNetlistFile(makeFile('allegro_pkg.zip', allegroZip));

  console.log(JSON.stringify({ pads, cadstar, orcad, allegro }));
})();
"""
        )
        # PADS
        self.assertEqual(res["pads"]["edifParts"]["R1"]["package"], "0603")
        self.assertEqual(res["pads"]["edifParts"]["C1"]["package"], "0402")
        self.assertEqual(res["pads"]["edifNetPins"]["VCC"], ["C1.1", "R1.1"])

        # CADSTAR
        self.assertEqual(res["cadstar"]["edifParts"]["R1"]["package"], "0603")
        self.assertEqual(res["cadstar"]["edifNetPins"]["VCC"], ["C1.1", "R1.1", "R1.2"])

        # OrCAD PCB II
        self.assertEqual(res["orcad"]["edifParts"]["R1"]["package"], "0603")
        self.assertEqual(res["orcad"]["edifParts"]["R1"]["value"], "10 kOhm 1%")
        self.assertEqual(res["orcad"]["edifParts"]["U1"]["package"], "SOIC-8")
        self.assertEqual(res["orcad"]["edifParts"]["U1"]["value"], "LM358 Dual")
        self.assertEqual(res["orcad"]["edifNetPins"]["VCC"], ["R1.1", "U1.8"])
        self.assertEqual(res["orcad"]["edifNetPins"]["GND"], ["R1.2"])

        # Allegro third-party + device file
        self.assertEqual(res["allegro"]["edifParts"]["R1"]["package"], "0603")
        self.assertEqual(res["allegro"]["edifParts"]["R2"]["package"], "0603")
        self.assertEqual(res["allegro"]["edifNetPins"]["NET;1"], ["R1.1", "R2.1"])
        r1_pins = sorted(p["pin"] for p in res["allegro"]["edifParts"]["R1"]["edif_pins"])
        self.assertEqual(r1_pins, ["1", "2"])

    def test_four_new_formats_and_xml_disambiguation(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  // 1. Protel / Altium ASCII
  const protelText = [
    '[',
    'R1',
    '0603',
    '10k',
    'Pull-up resistor',
    ']',
    '[',
    'U1',
    'SOIC-8',
    'LM358',
    ']',
    '(',
    'VCC',
    'R1-1',
    'U1-8',
    ')',
    '(',
    'OUT',
    'R1-2',
    'U1-1',
    ')',
  ].join('\\n');
  const protel = await proc.parseNetlistFile(makeFile('altium.net', protelText));

  // 2. KiCad XML
  const kicadXmlText = `<?xml version="1.0" encoding="UTF-8"?>
  <export version="E">
    <components>
      <comp ref="R1">
        <value>4.7k</value>
        <footprint>Resistor_SMD:R_0603</footprint>
        <fields>
          <field name="MPN">RC0603FR-074K7L</field>
          <field name="Tolerance">1%</field>
        </fields>
        <libsource lib="Device" part="R" description="Resistor"/>
      </comp>
      <comp ref="C1">
        <value>100nF</value>
        <footprint>Capacitor_SMD:C_0402</footprint>
      </comp>
    </components>
    <nets>
      <net code="1" name="SDA">
        <node ref="R1" pin="1" pinfunction="1"/>
        <node ref="C1" pin="1" pinfunction="1"/>
      </net>
    </nets>
  </export>`;
  const kicadXmlFile = makeFile('board_netlist.xml', kicadXmlText);
  const kicadXmlIsNetlist = await proc.isNetlistFile(kicadXmlFile);
  const kicadXmlIsIpc = await proc.isIpc2581File(kicadXmlFile);
  const kicadXml = await proc.parseNetlistFile(kicadXmlFile);

  // IPC-2581 XML must NOT be misclassified as KiCad XML netlist
  const ipcXmlText = `<?xml version="1.0" encoding="UTF-8"?>
  <IPC-2581 revision="B"><Content/><Ecad/></IPC-2581>`;
  const ipcXmlFile = makeFile('board.xml', ipcXmlText);
  const ipcXmlIsNetlist = await proc.isNetlistFile(ipcXmlFile);
  const ipcXmlIsIpc = await proc.isIpc2581File(ipcXmlFile);
  const ipcXmlDetect = proc.detectNetlistFormat(ipcXmlText, 'board.xml');

  // 3. SPICE
  const spiceText = [
    '* Simple RC + Subckt filter',
    '.subckt MYBUF IN OUT VCC GND',
    'Rint IN OUT 100',
    '.ends MYBUF',
    'R1 VIN MID 10k',
    'C1 MID 0 100n',
    'X1 MID VOUT',
    '+ VCC 0 MYBUF',
    '.end',
  ].join('\\n');
  const spiceFile = makeFile('filter.cir', spiceText);
  const spiceIsNetlist = await proc.isNetlistFile(spiceFile);
  const spice = await proc.parseNetlistFile(spiceFile);

  // 4. Cadence Allegro .dat triptych (both folder discovery bundle and ZIP)
  const pstchip = [
    'FILE_TYPE = LIBRARY_PARTS;',
    "primitive 'RES_0603';",
    '  pin',
    "    '1':",
    "      PIN_NUMBER='(1)';",
    "    '2':",
    "      PIN_NUMBER='(2)';",
    '  end_pin;',
    '  body',
    "    JEDEC_TYPE='0603';",
    "    VALUE='10k';",
    "    PART_NUMBER='RC0603-10K';",
    '  end_body;',
    'end_primitive;',
    'END.',
  ].join('\\n');
  const pstxprt = [
    'FILE_TYPE = EXPANDEDPARTLIST;',
    'PART_NAME',
    " R1 'RES_0603':",
    'SECTION_NUMBER 1',
    " '@DESIGN.SCH(SCH_1):INS1';",
    'END.',
  ].join('\\n');
  const pstxnet = [
    'FILE_TYPE = EXPANDEDNETLIST;',
    'NET_NAME',
    "'VCC_3V3'",
    " '@DESIGN.SCH(SCH_1):VCC_3V3':;",
    'NODE_NAME R1 1',
    " '@DESIGN.SCH(SCH_1):INS1':",
    " '1':;",
    'NET_NAME',
    "'GND'",
    " '@DESIGN.SCH(SCH_1):GND':;",
    'NODE_NAME R1 2',
    " '@DESIGN.SCH(SCH_1):INS1':",
    " '2':;",
    'END.',
  ].join('\\n');

  const fNet = makeFile('pstxnet.dat', pstxnet);
  const fPrt = makeFile('pstxprt.dat', pstxprt);
  const fChip = makeFile('pstchip.dat', pstchip);
  const discovered = proc.discoverDesignFiles([fNet, fPrt, fChip]);
  const datBundleParsed = await proc.parseNetlistFile(discovered.files.netlist);

  const datZipBuf = buildZip([
    ['allegro/pstxnet.dat', pstxnet],
    ['allegro/pstxprt.dat', pstxprt],
    ['allegro/pstchip.dat', pstchip],
  ]);
  const datZipFile = makeFile('allegro_export.zip', datZipBuf);
  const datZipIsNetlist = await proc.isNetlistFile(datZipFile);
  const datZipParsed = await proc.parseNetlistFile(datZipFile);

  // ODB++ zip must NOT be misclassified as netlist
  const odbZipBuf = buildZip([
    ['odb/matrix/matrix', 'STEP { NAME=PCB }'],
    ['odb/misc/notes.txt', '* Simple note\\nR1 a b 10k\\n.end'],
  ]);
  const odbZipIsNetlist = await proc.isNetlistFile(makeFile('odb.zip', odbZipBuf));

  // discoverDesignFiles with KiCad XML and SPICE
  const discKicadXml = proc.discoverDesignFiles([makeFile('my_kicad_netlist.xml', kicadXmlText)]);
  const discSpice = proc.discoverDesignFiles([spiceFile]);

  console.log(JSON.stringify({
    protel,
    kicadXmlIsNetlist,
    kicadXmlIsIpc,
    kicadXml,
    ipcXmlIsNetlist,
    ipcXmlIsIpc,
    ipcXmlDetect,
    spiceIsNetlist,
    spice,
    discoveredHasBundle: Boolean(discovered.files.netlist && discovered.files.netlist.isNetlistBundle),
    datBundleParsed,
    datZipIsNetlist,
    datZipParsed,
    odbZipIsNetlist,
    discKicadXmlNet: discKicadXml.files.netlist ? discKicadXml.files.netlist.name : null,
    discKicadXmlOdb: discKicadXml.files.odb ? discKicadXml.files.odb.name : null,
    discSpiceNet: discSpice.files.netlist ? discSpice.files.netlist.name : null,
  }));
})();
"""
        )
        # Protel
        self.assertEqual(res["protel"]["format"], "protel")
        self.assertEqual(res["protel"]["edifParts"]["R1"]["package"], "0603")
        self.assertEqual(res["protel"]["edifParts"]["R1"]["value"], "10k")
        self.assertEqual(res["protel"]["edifNetPins"]["VCC"], ["R1.1", "U1.8"])
        self.assertEqual(res["protel"]["edifNetPins"]["OUT"], ["R1.2", "U1.1"])

        # KiCad XML vs IPC-2581 XML
        self.assertTrue(res["kicadXmlIsNetlist"])
        self.assertFalse(res["kicadXmlIsIpc"])
        self.assertEqual(res["kicadXml"]["format"], "kicad_xml")
        self.assertEqual(res["kicadXml"]["edifParts"]["R1"]["package"], "R_0603")
        self.assertEqual(res["kicadXml"]["edifParts"]["R1"]["library"], "Resistor_SMD")
        self.assertEqual(res["kicadXml"]["edifParts"]["R1"]["mpn"], "RC0603FR-074K7L")
        self.assertEqual(res["kicadXml"]["edifNetPins"]["SDA"], ["C1.1", "R1.1"])

        self.assertFalse(res["ipcXmlIsNetlist"])
        self.assertTrue(res["ipcXmlIsIpc"])
        self.assertIsNone(res["ipcXmlDetect"])
        self.assertEqual(res["discKicadXmlNet"], "my_kicad_netlist.xml")
        self.assertIsNone(res["discKicadXmlOdb"])

        # SPICE
        self.assertTrue(res["spiceIsNetlist"])
        self.assertEqual(res["spice"]["format"], "spice")
        self.assertEqual(res["discSpiceNet"], "filter.cir")
        self.assertNotIn("Rint", res["spice"]["edifParts"])
        self.assertEqual(res["spice"]["edifParts"]["R1"]["value"], "10k")
        self.assertEqual(res["spice"]["edifParts"]["X1"]["cell"], "MYBUF")
        self.assertEqual(res["spice"]["edifNetPins"]["MID"], ["C1.1", "R1.2", "X1.1"])
        self.assertEqual(res["spice"]["edifNetPins"]["0"], ["C1.2", "X1.4"])

        # Allegro .dat triptych (folder bundle + ZIP)
        self.assertTrue(res["discoveredHasBundle"])
        self.assertTrue(res["datZipIsNetlist"])
        for parsed in (res["datBundleParsed"], res["datZipParsed"]):
            self.assertEqual(parsed["format"], "allegro_dat")
            self.assertEqual(parsed["edifParts"]["R1"]["package"], "0603")
            self.assertEqual(parsed["edifParts"]["R1"]["value"], "10k")
            self.assertEqual(parsed["edifParts"]["R1"]["mpn"], "RC0603-10K")
            self.assertEqual(parsed["edifNetPins"]["VCC_3V3"], ["R1.1"])
            self.assertEqual(parsed["edifNetPins"]["GND"], ["R1.2"])

        # ODB++ not misclassified
        self.assertFalse(res["odbZipIsNetlist"])

    def test_baseline_kicad_sexpr_regression(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  const kicadSexpr = `
  (export (version D)
    (components
      (comp (ref R1)
        (value 10k)
        (footprint Resistor_SMD:R_0603)
      )
    )
    (nets
      (net (code 1) (name VCC)
        (node (ref R1) (pin 1))
      )
    )
  )`;
  const parsed = await proc.parseNetlistFile(makeFile('design.net', kicadSexpr));
  console.log(JSON.stringify(parsed));
})();
"""
        )
        self.assertEqual(res["format"], "kicad")
        self.assertEqual(res["edifParts"]["R1"]["package"], "R_0603")
        self.assertEqual(res["edifNetPins"]["VCC"], ["R1.1"])

    def test_regression_ipcd356_kicad_short_alias_and_orcad_paren_nets(self) -> None:
        res = _run_node(
            NODE_HARNESS_PREAMBLE
            + """
(async () => {
  // KiCad IPC-D-356A defines P NNAMEM0000 and references M0000 in 317/327 records
  const kicadIpc = [
    'P  VER IPC-D-356A',
    'P  UNITS CUST 0',
    'P  NNAMEM0000 /GPIO_1V8_MFP3_LOCK',
    'P  NNAMEM0001 /I2C_3V3_SDA',
    '317M0000            VIA        MD0079PA00X+034350Y-034154X0177Y0000R000 S3',
    '327M0000            R16   -1          A01X+034017Y-039606X0281Y0252R000 S2',
    '327M0001            U1    -2          A01X+034017Y-039606X0281Y0252R000 S2',
    '999',
  ].join('\\n');
  const ipc = await proc.parseNetlistFile(makeFile('kicad_ipc.d356', kicadIpc));

  // KiCad OrcadPCB2 exports unquoted net names containing embedded parentheses
  const orcadParens = [
    '( { EESchema Netlist Version 1.1 }',
    '  ( /0dad8cb8-79d2-454b-a9cd-4eafc6ecaf71 SOT-23 Q2 NX3008NBK',
    '    ( 2 Net-(Q2-S) )',
    '  )',
    '  ( /1dad8cb8-79d2-454b-a9cd-4eafc6ecaf71 SOT-23 Q3 NX3008NBK',
    '    ( 2 Net-(Q3-S) )',
    '  )',
    '  ( /2dad8cb8-79d2-454b-a9cd-4eafc6ecaf71 CONN J3 QTH-060',
    '    ( 04 unconnected-(J3-Pad04) )',
    '    ( 09 unconnected-(J3-Pad09) )',
    '  )',
    '  ( R0402 R1 10uF(16V)',
    '    ( 1 Net-(Q2-S) )',
    '    ( 2 Net-(U1-Pad1)-BUF )',
    '  )',
    ')',
  ].join('\\n');
  const orcad = await proc.parseNetlistFile(makeFile('kicad_orcad.net', orcadParens));
  console.log(JSON.stringify({ ipcNets: ipc.edifNetPins, orcadNets: orcad.edifNetPins, r1Val: orcad.edifParts.R1?.value }));
})();
"""
        )
        self.assertIn("/GPIO_1V8_MFP3_LOCK", res["ipcNets"])
        self.assertIn("/I2C_3V3_SDA", res["ipcNets"])
        self.assertNotIn("M0000", res["ipcNets"])
        self.assertNotIn("M0001", res["ipcNets"])
        self.assertEqual(res["ipcNets"]["/GPIO_1V8_MFP3_LOCK"], ["R16.1"])
        self.assertEqual(res["ipcNets"]["/I2C_3V3_SDA"], ["U1.2"])

        self.assertEqual(res["orcadNets"]["Net-(Q2-S)"], ["Q2.2", "R1.1"])
        self.assertEqual(res["orcadNets"]["Net-(Q3-S)"], ["Q3.2"])
        self.assertEqual(res["orcadNets"]["unconnected-(J3-Pad04)"], ["J3.04"])
        self.assertEqual(res["orcadNets"]["unconnected-(J3-Pad09)"], ["J3.09"])
        self.assertEqual(res["orcadNets"]["Net-(U1-Pad1)-BUF"], ["R1.2"])
        self.assertNotIn("Net-", res["orcadNets"])
        self.assertNotIn("unconnected-", res["orcadNets"])
        self.assertEqual(res["r1Val"], "10uF(16V)")


if __name__ == "__main__":
    unittest.main()
