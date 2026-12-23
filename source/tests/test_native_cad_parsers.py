"""Regression tests for the modular native open EDA CAD parser registry in processor.js."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"
NATIVE_CAD_DIR = SOURCE_DIR / "vendor" / "native_cad"
VIEWER_UI_PY = SOURCE_DIR / "viewer_ui.py"
README_MD = REPO_ROOT / "README.md"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))
import viewer_builder  # noqa: E402


NODE_HARNESS = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const processorCode = fs.readFileSync(process.argv[1], 'utf8');
const nativeCadCode = process.argv[2] ? fs.readFileSync(process.argv[2], 'utf8') : '';

function makeFile(name, content) {
  const buf = Buffer.isBuffer(content) ? content : Buffer.from(String(content), 'utf8');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    size: ab.byteLength,
    arrayBuffer: async () => ab.slice(0),
    text: async () => Buffer.from(ab).toString('utf8'),
    slice: (s, e) => {
      const sub = ab.slice(s || 0, e === undefined ? ab.byteLength : e);
      return { arrayBuffer: async () => sub };
    },
  };
}

function loadProcessor(extraGlobals = {}) {
  const sandbox = {
    console,
    TextDecoder,
    TextEncoder,
    URL,
    Uint8Array,
    Int32Array,
    Float32Array,
    Float64Array,
    ArrayBuffer,
    DataView,
    Map,
    Set,
    WeakMap,
    Promise,
    Math,
    Date,
    JSON,
    Number,
    String,
    Boolean,
    Array,
    Object,
    RegExp,
    Error,
    TypeError,
    RangeError,
    parseInt,
    parseFloat,
    isNaN,
    isFinite,
    setTimeout,
    clearTimeout,
    ...extraGlobals,
  };
  sandbox.globalThis = sandbox;
  sandbox.window = sandbox;
  sandbox.self = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(processorCode, sandbox, { filename: 'processor.js' });
  if (nativeCadCode && !extraGlobals.__skipNativeCad) {
    vm.runInContext(nativeCadCode, sandbox, { filename: 'native_cad.js' });
  }
  return sandbox;
}

// ── Test Fixtures ────────────────────────────────────────────────────────────

const KICAD_SCH = `(kicad_sch (version 20230121) (generator eeschema)
  (title_block (title "Main Controller"))
  (lib_symbols
    (symbol "Device:R"
      (symbol "R_0_1"
        (rectangle (start -1.016 -2.54) (end 1.016 2.54) (fill (type background))))
      (symbol "R_1_1"
        (pin passive line (at 0 3.81 270) (length 1.27) (name "~") (number "1"))
        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~") (number "2"))))
    (symbol "MCU:IC2"
      (symbol "IC2_0_1"
        (rectangle (start -5.08 -5.08) (end 5.08 5.08) (fill (type background))))
      (symbol "IC2_1_1"
        (pin input line (at -7.62 2.54 0) (length 2.54) (name "VCC") (number "1"))
        (pin passive line (at -7.62 -2.54 0) (length 2.54) (name "GND") (number "2"))))
    (symbol "power:+3V3" (power)
      (symbol "+3V3_1_1"
        (pin power_in line (at 0 0 90) (length 0) (name "+3V3") (number "1"))))
  )
  (symbol (lib_id "MCU:IC2") (at 50 50 0)
    (property "Reference" "U1" (at 50 42 0))
    (property "Value" "STM32G0" (at 50 58 0))
    (property "Footprint" "Package_SO:SOIC-8" (at 50 60 0))
    (property "MPN" "STM32G030F6P6" (at 50 62 0)))
  (symbol (lib_id "Device:R") (at 30 50 0)
    (property "Reference" "R1" (at 30 44 0))
    (property "Value" "10k" (at 30 56 0))
    (property "Footprint" "Resistor_SMD:R_0603" (at 30 58 0)))
  (symbol (lib_id "power:+3V3") (at 30 40 0)
    (property "Reference" "#PWR01" (at 30 38 0))
    (property "Value" "VCC_3V3" (at 30 37 0)))
  (wire (pts (xy 30 40) (xy 30 46.19)))
  (wire (pts (xy 30 46.19) (xy 42.38 47.46)))
  (wire (pts (xy 30 53.81) (xy 42.38 52.54)))
  (junction (at 30 46.19))
  (label "GND" (at 30 53.81 0))
)`;

const KICAD_PCB = `(kicad_pcb (version 20221018) (generator pcbnew)
  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (37 "F.SilkS" user)
    (44 "Edge.Cuts" user)
  )
  (net 0 "")
  (net 1 "VCC_3V3")
  (net 2 "GND")
  (gr_rect (start 0 0) (end 50 30) (layer "Edge.Cuts"))
  (footprint "Package_SO:SOIC-8" (layer "F.Cu") (at 20 15 0)
    (property "Reference" "U1")
    (property "Value" "STM32G0")
    (fp_rect (start -2 -2) (end 2 2) (layer "F.SilkS"))
    (pad "1" smd rect (at -1.5 -1) (size 1.0 0.6) (layers "F.Cu") (net 1 "VCC_3V3"))
    (pad "2" smd rect (at -1.5 1) (size 1.0 0.6) (layers "F.Cu") (net 2 "GND"))
  )
  (footprint "Resistor_SMD:R_0603" (layer "F.Cu") (at 35 15 0)
    (fp_text reference "R1" (at 0 -1.5))
    (fp_text value "10k" (at 0 1.5))
    (pad "1" smd rect (at -0.8 0) (size 0.8 0.9) (layers "F.Cu") (net 1 "VCC_3V3"))
    (pad "2" thru_hole circle (at 0.8 0) (size 1.2 1.2) (drill 0.6) (layers "*.Cu") (net 2 "GND"))
  )
  (segment (start 18.5 14) (end 34.2 15) (width 0.25) (layer "F.Cu") (net 1))
  (via (at 25 15) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 2))
)`;

const EAGLE_SCH = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2">
<drawing>
<schematic>
  <libraries>
    <library name="rcl">
      <symbols>
        <symbol name="R-US">
          <wire x1="-2.54" y1="0" x2="2.54" y2="0" width="0.254" layer="94"/>
          <pin name="1" x="-5.08" y="0" length="short" rot="R0"/>
          <pin name="2" x="5.08" y="0" length="short" rot="R180"/>
        </symbol>
      </symbols>
      <devicesets>
        <deviceset name="R">
          <gates><gate name="G$1" symbol="R-US" x="0" y="0"/></gates>
          <devices>
            <device name="0603" package="R0603">
              <connects>
                <connect gate="G$1" pin="1" pad="1"/>
                <connect gate="G$1" pin="2" pad="2"/>
              </connects>
            </device>
          </devices>
        </deviceset>
      </devicesets>
    </library>
  </libraries>
  <parts>
    <part name="R1" library="rcl" deviceset="R" device="0603" value="4.7k"/>
    <part name="R2" library="rcl" deviceset="R" device="0603" value="10k"/>
  </parts>
  <sheets>
    <sheet>
      <description>Power Sheet</description>
      <plain><text x="5" y="25" size="1.778">REV A</text></plain>
      <instances>
        <instance part="R1" gate="G$1" x="20" y="10" rot="R0"/>
      </instances>
      <nets>
        <net name="VIN">
          <segment>
            <pinref part="R1" gate="G$1" pin="1"/>
            <wire x1="10" y1="10" x2="14.92" y2="10" width="0.1524" layer="91"/>
            <label x="10" y="10"/>
          </segment>
        </net>
        <net name="MID">
          <segment>
            <pinref part="R1" gate="G$1" pin="2"/>
            <wire x1="25.08" y1="10" x2="35" y2="10" width="0.1524" layer="91"/>
            <label x="30" y="10"/>
          </segment>
        </net>
      </nets>
    </sheet>
    <sheet>
      <description>Load Sheet</description>
      <instances>
        <instance part="R2" gate="G$1" x="20" y="10" rot="R0"/>
      </instances>
      <nets>
        <net name="MID">
          <segment>
            <pinref part="R2" gate="G$1" pin="1"/>
            <wire x1="10" y1="10" x2="14.92" y2="10" width="0.1524" layer="91"/>
            <label x="10" y="10"/>
          </segment>
        </net>
        <net name="GND">
          <segment>
            <pinref part="R2" gate="G$1" pin="2"/>
            <wire x1="25.08" y1="10" x2="35" y2="10" width="0.1524" layer="91"/>
            <label x="30" y="10"/>
          </segment>
        </net>
      </nets>
    </sheet>
  </sheets>
</schematic>
</drawing>
</eagle>`;

const EAGLE_BRD = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2">
<drawing>
<board>
  <plain>
    <wire x1="0" y1="0" x2="40" y2="0" width="0.1" layer="20"/>
    <wire x1="40" y1="0" x2="40" y2="25" width="0.1" layer="20"/>
    <wire x1="40" y1="25" x2="0" y2="25" width="0.1" layer="20"/>
    <wire x1="0" y1="25" x2="0" y2="0" width="0.1" layer="20"/>
  </plain>
  <libraries>
    <library name="rcl">
      <packages>
        <package name="R0603">
          <smd name="1" x="-0.8" y="0" dx="0.8" dy="0.9" layer="1"/>
          <smd name="2" x="0.8" y="0" dx="0.8" dy="0.9" layer="1"/>
          <wire x1="-1" y1="-0.6" x2="1" y2="-0.6" width="0.12" layer="21"/>
        </package>
      </packages>
    </library>
  </libraries>
  <elements>
    <element name="R1" library="rcl" package="R0603" value="4.7k" x="12" y="12" rot="R0"/>
    <element name="R2" library="rcl" package="R0603" value="10k" x="28" y="12" rot="MR0"/>
  </elements>
  <signals>
    <signal name="VIN">
      <contactref element="R1" pad="1"/>
    </signal>
    <signal name="MID">
      <contactref element="R1" pad="2"/>
      <contactref element="R2" pad="1"/>
      <wire x1="12.8" y1="12" x2="28.8" y2="12" width="0.25" layer="1"/>
      <via x="20" y="12" extent="1-16" drill="0.3"/>
    </signal>
    <signal name="GND">
      <contactref element="R2" pad="2"/>
    </signal>
  </signals>
</board>
</drawing>
</eagle>`;

const EASYEDA_SCH_STD = JSON.stringify({
  docType: "1",
  head: { c_para: { name: "EasyTest" } },
  shape: [
    "LIB~100~100~package`R0603`name`1k`~0~gge1#@$R~95~95~0~0~10~10~#000~1~0~none~gge2#@$P~show~0~1~90~100~180~gge3^^90~100^^M 90 100 h 5^^0~90~100~0~IN~start~0~0~0~gge4#@$P~show~0~2~110~100~0~gge5^^110~100^^M 110 100 h -5^^0~110~100~0~OUT~end~0~0~0~gge6#@$T~P~100~90~0~#000~Times~7pt~~~R1~gge7#@$T~N~100~112~0~#000~Times~7pt~~~1k~gge8",
    "W~70 100 90 100~#008800~1~0~none~gge9",
    "W~110 100 130 100~#008800~1~0~none~gge10",
    "N~70~100~0~#0000ff~VCC_5V~gge11",
    "F~part_netLabel_gnD~130~100~0~gge12^^130~100^^GND~#000~130~105~0~start~1~Times~8pt~flag_gnd",
  ],
});

const EASYEDA_PCB_STD = JSON.stringify({
  docType: "3",
  head: { c_para: {} },
  shape: [
    "TRACK~1~10~~0 0 200 0 200 120 0 120 0 0~gge1",
    "LIB~100~60~package`R0603`Value`1k`~0~gge2~1#@$PAD~RECT~95~60~4~4~1~VCC_5V~1~0~~0~gge3#@$PAD~RECT~105~60~4~4~1~GND~2~0~~0~gge4#@$TEXT~P~100~55~0~1~3~0~~~R1~gge5",
    "TRACK~1.2~1~VCC_5V~60 60 95 60~gge6",
    "VIA~120~60~2.4~GND~0.6~gge7",
  ],
});

const EASYEDA_SCH_PRO = [
  '["DOCTYPE","SCH","1.1"]',
  '["COMPONENT","c1","R",100,100,0]',
  '["ATTR","a1","c1","Designator","R10"]',
  '["ATTR","a2","c1","Value","2.2k"]',
  '["PIN","p1","c1","1",80,100,0,"A"]',
  '["PIN","p2","c1","2",120,100,0,"B"]',
  '["WIRE","w1",[[60,100,80,100],[120,100,140,100]]]',
  '["NET","n1","SIG_A",60,100]',
  '["NET","n2","GND",140,100]',
].join('\n');

const EASYEDA_PCB_PRO = [
  '["DOCTYPE","PCB","1.1"]',
  '["LINE","o1","", "",11,0,0,100,0,1]',
  '["LINE","o2","", "",11,100,0,100,60,1]',
  '["LINE","o3","", "",11,100,60,0,60,1]',
  '["LINE","o4","", "",11,0,60,0,0,1]',
  '["COMPONENT","c1","R0603",1,50,30,0]',
  '["ATTR","a1","c1","Designator","R10"]',
  '["ATTR","a2","c1","Value","2.2k"]',
  '["PAD","p1","c1","SIG_A",1,"1",45,30,4,4,0]',
  '["PAD","p2","c1","GND",1,"2",55,30,4,4,0]',
  '["LINE","t1","","SIG_A",1,20,30,45,30,1]',
].join('\n');

const SPECCTRA_DSN = `# Specctra DSN test board
(pcb "specctra_demo.dsn"
  (parser (string_quote "))
  (resolution mm 100)
  (structure
    (layer F.Cu (type signal))
    (layer B.Cu (type signal))
    (boundary (rect pcb 0 0 6000 4000))
  )
  (placement
    (component "SOIC8"
      (place U1 3000 2000 front 0)
    )
  )
  (library
    (image "SOIC8"
      (outline (path F.SilkS 12 -200 -200 200 -200 200 200 -200 200 -200 -200))
      (pin "SMD_PAD" 1 -150 -100)
      (pin "SMD_PAD" 2 -150 100)
    )
    (padstack "SMD_PAD"
      (shape (rect F.Cu -50 -30 50 30))
    )
    (padstack "VIA_STD"
      (shape (circle F.Cu 60))
      (shape (circle B.Cu 60))
    )
  )
  (network
    (net "CLK" (pins U1-1))
    (net "GND" (pins U1-2))
  )
  (wiring
    (wire (path F.Cu 25 2850 1900 4500 1900) (net "CLK"))
    (via "VIA_STD" 4500 1900 (net "CLK"))
  )
)`;

const IPC2581_XML = `<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content roleRef="Owner"/>
</IPC-2581>`;

const KICAD_NETLIST = `(export (version D)
  (components
    (comp (ref R1) (value 10k) (footprint Resistor_SMD:R_0603)))
  (nets
    (net (code 1) (name VCC_3V3) (node (ref R1) (pin 1)))
    (net (code 2) (name GND) (node (ref R1) (pin 2)))))`;

function buildBinaryStl() {
  const buf = Buffer.alloc(84 + 50);
  buf.write('TEST STL', 0);
  buf.writeUInt32LE(1, 80);
  buf.writeFloatLE(0, 84); buf.writeFloatLE(0, 88); buf.writeFloatLE(1, 92);
  buf.writeFloatLE(0, 96); buf.writeFloatLE(0, 100); buf.writeFloatLE(0, 104);
  buf.writeFloatLE(10, 108); buf.writeFloatLE(0, 112); buf.writeFloatLE(0, 116);
  buf.writeFloatLE(5, 120); buf.writeFloatLE(10, 124); buf.writeFloatLE(1.6, 128);
  return buf;
}

(async () => {
  const sb = loadProcessor();
  const proc = sb.__XPROBE_PROCESSOR__;

  // 1. Registry completeness
  const parsers = proc.listNativeCadParsers();
  const ids = new Set(parsers.map((p) => p.id));
  for (const req of ['kicad-sch', 'kicad-pcb', 'eagle-sch', 'eagle-pcb', 'easyeda-sch', 'easyeda-pcb', 'specctra-dsn']) {
    assert(ids.has(req), `Missing registered parser: ${req}`);
  }

  // 2. Discovery
  const discKicad = proc.discoverDesignFiles([makeFile('board.kicad_sch', KICAD_SCH), makeFile('board.kicad_pcb', KICAD_PCB)]);
  assert.strictEqual(discKicad.ok, true);
  assert.strictEqual(discKicad.hasSch, true);
  assert.strictEqual(discKicad.hasPcb, true);
  assert.strictEqual(discKicad.mode, 'native');

  // 3. XML disambiguation (IPC-2581 vs EAGLE XML)
  const sniffIpc = await proc.sniffNativeCadFormat(makeFile('board.xml', IPC2581_XML));
  assert.strictEqual(sniffIpc.format, 'ipc2581');
  assert.strictEqual(await proc.detectFabricationFormat(makeFile('board.xml', IPC2581_XML)), 'ipc2581');
  const sniffEagleSchXml = await proc.sniffNativeCadFormat(makeFile('design.xml', EAGLE_SCH));
  assert.strictEqual(sniffEagleSchXml.format, 'eagle-sch');
  const sniffEagleBrdXml = await proc.sniffNativeCadFormat(makeFile('design_brd.xml', EAGLE_BRD));
  assert.strictEqual(sniffEagleBrdXml.format, 'eagle-pcb');
  assert.strictEqual(await proc.isIpc2581File(makeFile('design_brd.xml', EAGLE_BRD)), false);

  // 4. Proprietary binary rejection (OrCAD OLE2 .dsn, Allegro binary .brd, legacy EAGLE binary .sch)
  const ole2Buf = Buffer.from([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1, 0x00, 0x00, 0x00, 0x00, 0x52, 0x6f, 0x6f, 0x74]);
  const sniffOle2 = await proc.sniffNativeCadFormat(makeFile('capture.dsn', ole2Buf));
  assert.strictEqual(sniffOle2.kind, 'unsupported-binary');
  assert(/ODB\+\+.*IPC-2581.*EDIF/i.test(sniffOle2.message));

  const allegroBuf = Buffer.from([0x00, 0x14, 0x00, 0x00, 0x41, 0x6c, 0x6c, 0x65, 0x67, 0x72, 0x6f, 0x00, 0x00, 0x01]);
  const sniffAllegro = await proc.sniffNativeCadFormat(makeFile('layout.brd', allegroBuf));
  assert.strictEqual(sniffAllegro.kind, 'unsupported-binary');

  const eagleBinBuf = Buffer.from([0x10, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00, 0x00]);
  const sniffEagleBin = await proc.sniffNativeCadFormat(makeFile('old.sch', eagleBinBuf));
  assert.strictEqual(sniffEagleBin.kind, 'unsupported-binary');

  let binaryRejected = false;
  try {
    await proc.processDesignFilesOffline({ odb: makeFile('capture.dsn', ole2Buf) });
  } catch (err) {
    binaryRejected = proc.isUnsupportedBinaryCadError(err) && /ODB\+\+/i.test(err.message);
  }
  assert.strictEqual(binaryRejected, true, 'Binary OrCAD .dsn must be rejected cleanly');

  // 5. KiCad .kicad_sch + .kicad_pcb full cross-probe + mixed-mode 3D STL
  const kicadDs = await proc.processDesignFilesOffline({
    sch: makeFile('demo.kicad_sch', KICAD_SCH),
    odb: makeFile('demo.kicad_pcb', KICAD_PCB),
    model3d: makeFile('demo.stl', buildBinaryStl()),
  });
  assert.strictEqual(kicadDs.view_scope, 'split');
  assert.strictEqual(kicadDs.schematic.pages.length, 1);
  assert(kicadDs.schematic.comp_pages.U1 && kicadDs.schematic.comp_pages.R1, 'KiCad SCH comp_pages missing');
  assert(kicadDs.schematic.pin_pages['U1.1'] && kicadDs.schematic.pin_pages['R1.1'], 'KiCad SCH pin_pages missing');
  assert(kicadDs.schematic.net_pages.VCC_3V3 && kicadDs.schematic.net_pages['/GND'], 'KiCad SCH net_pages missing');
  assert.strictEqual(kicadDs.pcb.components.length, 2);
  assert(kicadDs.pcb.nets.includes('VCC_3V3') && kicadDs.pcb.nets.includes('GND'));
  assert(kicadDs.pcb.profile.length >= 1, 'KiCad PCB profile missing');
  assert(kicadDs.pcb.layers.some((l) => l.group === 'copper') && kicadDs.pcb.layers.some((l) => l.group === 'drill'));
  assert.strictEqual(kicadDs.bom.U1.mpn, 'STM32G030F6P6');
  assert(kicadDs.edif_nets.VCC_3V3.includes('U1.1') && kicadDs.edif_nets.VCC_3V3.includes('R1.1'));
  assert(kicadDs.model3d && kicadDs.model3d.stats.triangles === 1, 'Mixed-mode 3D model missing');

  // 6. EAGLE XML .sch (2 sheets) + .brd full cross-probe
  const eagleDs = await proc.processDesignFilesOffline({
    sch: makeFile('divider.sch', EAGLE_SCH),
    odb: makeFile('divider.brd', EAGLE_BRD),
  });
  assert.strictEqual(eagleDs.view_scope, 'split');
  assert.strictEqual(eagleDs.schematic.pages.length, 2);
  assert.deepStrictEqual(Array.from(eagleDs.schematic.comp_pages.R1), [1]);
  assert.deepStrictEqual(Array.from(eagleDs.schematic.comp_pages.R2), [2]);
  assert(eagleDs.schematic.net_pages.MID.includes(1) && eagleDs.schematic.net_pages.MID.includes(2));
  assert(eagleDs.edif_nets.MID.includes('R1.2') && eagleDs.edif_nets.MID.includes('R2.1'));
  assert.strictEqual(eagleDs.pcb.components.length, 2);
  assert(eagleDs.pcb.nets.includes('MID') && eagleDs.pcb.nets.includes('VIN'));
  assert(eagleDs.pcb.layers.some((l) => l.group === 'drill'));

  // 7. EasyEDA Standard .esch + .epcb full cross-probe
  const easyStdDs = await proc.processDesignFilesOffline({
    sch: makeFile('easy.esch', EASYEDA_SCH_STD),
    odb: makeFile('easy.epcb', EASYEDA_PCB_STD),
  });
  assert.strictEqual(easyStdDs.view_scope, 'split');
  assert(easyStdDs.schematic.comp_pages.R1, 'EasyEDA Std SCH R1 missing');
  assert(easyStdDs.edif_nets.VCC_5V && easyStdDs.edif_nets.VCC_5V.includes('R1.1'));
  assert(easyStdDs.edif_nets.GND && easyStdDs.edif_nets.GND.includes('R1.2'));
  assert.strictEqual(easyStdDs.pcb.components.length, 1);
  assert.strictEqual(easyStdDs.pcb.components[0].refdes, 'R1');
  assert(easyStdDs.pcb.nets.includes('VCC_5V') && easyStdDs.pcb.nets.includes('GND'));

  // 8. EasyEDA Pro JSON-lines .esch + .epcb full cross-probe
  const easyProDs = await proc.processDesignFilesOffline({
    sch: makeFile('pro.esch', EASYEDA_SCH_PRO),
    odb: makeFile('pro.epcb', EASYEDA_PCB_PRO),
  });
  assert.strictEqual(easyProDs.view_scope, 'split');
  assert(easyProDs.schematic.comp_pages.R10, 'EasyEDA Pro SCH R10 missing');
  assert(easyProDs.edif_nets.SIG_A && easyProDs.edif_nets.SIG_A.includes('R10.1'));
  assert.strictEqual(easyProDs.pcb.components[0].refdes, 'R10');

  // 9. Standalone Specctra .dsn PCB
  const dsnDs = await proc.processDesignFilesOffline({
    odb: makeFile('specctra_demo.dsn', SPECCTRA_DSN),
  });
  assert.strictEqual(dsnDs.view_scope, 'pcb');
  assert.strictEqual(dsnDs.pcb.components.length, 1);
  assert.strictEqual(dsnDs.pcb.components[0].refdes, 'U1');
  assert(dsnDs.pcb.nets.includes('CLK') && dsnDs.pcb.nets.includes('GND'));
  assert(dsnDs.pcb.profile.length === 1 && dsnDs.pcb.profile[0].pts.length === 4);
  assert(dsnDs.pcb.bbox[2] === 60 && dsnDs.pcb.bbox[3] === 40);

  // 10. Existing KiCad (export ...) netlist regression check
  const netRes = await proc.parseNetlistFile(makeFile('board.net', KICAD_NETLIST));
  assert(netRes.edifParts.R1 && netRes.edifParts.R1.value === '10k');
  assert(netRes.edifNetPins.VCC_3V3.includes('R1.1'));

  // 11. Web Worker parseNativeCad execution test
  const posted = [];
  const workerSb = loadProcessor({
    WorkerGlobalScope: { [Symbol.hasInstance]: () => true },
    postMessage: (msg) => posted.push(msg),
  });
  assert.strictEqual(typeof workerSb.onmessage, 'function', 'Worker onmessage not registered');
  const kicadPcbBuf = Buffer.from(KICAD_PCB, 'utf8');
  await workerSb.onmessage({
    data: {
      id: 1,
      cmd: 'parseNativeCad',
      name: 'worker.kicad_pcb',
      expectedRole: 'pcb',
      buffer: kicadPcbBuf.buffer.slice(kicadPcbBuf.byteOffset, kicadPcbBuf.byteOffset + kicadPcbBuf.byteLength),
    },
  });
  assert.strictEqual(posted.length, 1);
  assert.strictEqual(posted[0].ok, true);
  assert.strictEqual(posted[0].result.pcb.components.length, 2);

  await workerSb.onmessage({
    data: {
      id: 2,
      cmd: 'parseNativeCad',
      name: 'bad.dsn',
      expectedRole: 'pcb',
      buffer: ole2Buf.buffer.slice(ole2Buf.byteOffset, ole2Buf.byteOffset + ole2Buf.byteLength),
    },
  });
  assert.strictEqual(posted.length, 2);
  assert.strictEqual(posted[1].ok, false);
  assert(/Unsupported proprietary binary CAD/i.test(posted[1].error));

  // ── Regression: KiCad 10 inline (net "NAME"), custom copper layers, zone {n, c} schema & keepout skip ──
  const KICAD10_PCB = `(kicad_pcb (version 20260206) (generator "pcbnew") (generator_version "10.0")
    (layers (0 "Top" signal) (2 "Bottom" signal) (25 "Edge.Cuts" user))
    (footprint "R:R_0402" (layer "Top") (at 10 20)
      (property "Reference" "R1") (property "Value" "10k")
      (pad "1" thru_hole circle (at 0 0) (size 1 1) (drill 0.5) (layers *.Cu) (net "VCC_3V3"))
      (pad "2" smd rect (at 2 0) (size 1 1) (layers "Top") (net "GND")))
    (segment (start 10 20) (end 14 20) (width 0.25) (layer "Top") (net "VCC_3V3"))
    (zone (layers "Top" "Bottom") (net "GND")
      (filled_polygon (layer "Top") (pts (xy 0 0) (xy 20 0) (xy 20 20) (xy 0 20))))
    (zone (layer "Top") (keepout (tracks allowed) (copperpour not_allowed))
      (polygon (pts (xy 5 5) (xy 6 5) (xy 6 6) (xy 5 6))))
  )`;
  const k10Res = await proc.parseNativeCadFile(makeFile('k10.kicad_pcb', KICAD10_PCB), { expectedRole: 'pcb' });
  assert(k10Res.pcb.nets.includes('VCC_3V3'), 'KiCad 10 inline net VCC_3V3 missing');
  assert(k10Res.pcb.nets.includes('GND'), 'KiCad 10 inline net GND missing');
  const k10LayerNames = k10Res.pcb.layers.map((l) => l.name);
  assert(!k10LayerNames.includes('F.Cu') && !k10LayerNames.includes('B.Cu'), 'Unexpected phantom F.Cu/B.Cu layers: ' + k10LayerNames);
  const k10Top = k10Res.pcb.layers.find((l) => l.name === 'Top');
  assert.strictEqual(k10Top.polys.length, 1, 'Expected 1 copper zone (keepout skipped)');
  assert(Array.isArray(k10Top.polys[0].c) && k10Top.polys[0].c.length === 1 && Array.isArray(k10Top.polys[0].c[0].pts), 'KiCad zone must use { n, c: [{ i: 1, pts }] } schema');
  assert.strictEqual(k10Res.pcb.nets[k10Top.polys[0].n], 'GND');

  // ── Regression: EAGLE polygon uses { n, c: [{ i: 1, pts }] } schema ──
  const EAGLE_POLY_BRD = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2"><drawing><board>
  <plain><wire x1="0" y1="0" x2="10" y2="0" width="0.1" layer="20"/></plain>
  <libraries></libraries><elements></elements>
  <signals><signal name="GND">
    <polygon width="0.2" layer="1"><vertex x="0" y="0"/><vertex x="10" y="0"/><vertex x="10" y="10"/><vertex x="0" y="10"/></polygon>
  </signal></signals>
</board></drawing></eagle>`;
  const egPolyRes = await proc.parseNativeCadFile(makeFile('poly.brd', EAGLE_POLY_BRD), { expectedRole: 'pcb' });
  const egTop = egPolyRes.pcb.layers.find((l) => l.name === 'TOP');
  assert(egTop && egTop.polys.length === 1, 'Expected 1 EAGLE copper polygon');
  assert(Array.isArray(egTop.polys[0].c) && egTop.polys[0].c.length === 1 && Array.isArray(egTop.polys[0].c[0].pts), 'EAGLE polygon must use { n, c: [{ i: 1, pts }] } schema');

  // ── Regression: Legacy KiCad v4/v5 EESchema .sch ──
  const LEGACY_KICAD_SCH = `EESchema Schematic File Version 2
$Descr A4 11693 8268
Title "Legacy Test"
$EndDescr
Wire Wire Line
\t1000 1000 2000 1000
Text Label 1000 1000 0 60 ~ 0
SIG_A
$Comp
L DEVICE:R R1
U 1 1 5992052F
P 2000 1000
F 0 "R1" H 2050 1050 50 0000 L BNN
F 1 "10k" H 2050 950 50 0000 L BNN
F 2 "Resistors:R_0402" H 2000 800 50 0001 L TNN
$EndComp
$EndSCHEMATC`;
  const legFile = makeFile('legacy.sch', LEGACY_KICAD_SCH);
  const legSniff = await proc.sniffNativeCadFormat(legFile);
  assert.strictEqual(legSniff.format, 'kicad-sch-legacy');
  assert.strictEqual(legSniff.role, 'sch');
  const legRes = await proc.parseNativeCadFile(legFile, { expectedRole: 'sch' });
  assert(legRes.comp_pages && legRes.comp_pages.R1, 'Legacy KiCad SCH must index R1');
  assert(legRes.net_pages && legRes.net_pages['/SIG_A'], 'Legacy KiCad SCH must index net /SIG_A');
  assert.strictEqual(legRes.schParts.R1.value, '10k');
  assert.strictEqual(legRes.schParts.R1.package, 'R_0402');

  // ── Regression: EAGLE curved outline clips oversized copper pour ──
  const EAGLE_CURVED_BRD = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2"><drawing><board>
  <plain>
    <wire x1="45" y1="35" x2="10" y2="35" width="0" layer="20"/>
    <wire x1="10" y1="35" x2="0" y2="25" width="0" layer="20" curve="90"/>
    <wire x1="0" y1="25" x2="0" y2="10" width="0" layer="20"/>
    <wire x1="0" y1="10" x2="10" y2="0" width="0" layer="20" curve="90"/>
    <wire x1="10" y1="0" x2="45" y2="0" width="0" layer="20"/>
    <wire x1="45" y1="0" x2="55" y2="10" width="0" layer="20" curve="90"/>
    <wire x1="55" y1="10" x2="55" y2="25" width="0" layer="20"/>
    <wire x1="55" y1="25" x2="45" y2="35" width="0" layer="20" curve="90"/>
  </plain>
  <libraries></libraries><elements></elements>
  <signals><signal name="GND">
    <polygon width="0.2" layer="1"><vertex x="-1" y="-1"/><vertex x="56" y="-1"/><vertex x="56" y="36"/><vertex x="-1" y="36"/></polygon>
  </signal></signals>
</board></drawing></eagle>`;
  const egCurved = await proc.parseNativeCadFile(makeFile('curved.brd', EAGLE_CURVED_BRD), { expectedRole: 'pcb' });
  assert(egCurved.pcb.profile[0].pts.length > 20, 'Curved EAGLE outline must be arc-sampled');
  const egCTop = egCurved.pcb.layers.find((l) => l.name === 'TOP');
  assert(egCTop.polys[0].c[0].pts.every(([x, y]) => !(x < 1 && y > 34)), 'Oversized EAGLE pour must clip to rounded board corners');

  // ── Regression: EAGLE multi-frame single <sheet> splits into pages ──
  const EAGLE_MULTI_FRAME = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2"><drawing><schematic>
  <libraries><library name="frames"><symbols><symbol name="FRAME_A_L"><frame x1="0" y1="0" x2="279.4" y2="215.9" columns="6" rows="5" layer="94"/></symbol></symbols>
  <devicesets><deviceset name="FRAME_A_L"><gates><gate name="G$1" symbol="FRAME_A_L" x="0" y="0"/></gates><devices><device name=""></device></devices></deviceset></devicesets></library></libraries>
  <parts><part name="FRAME1" library="frames" deviceset="FRAME_A_L" device=""/><part name="FRAME2" library="frames" deviceset="FRAME_A_L" device=""/></parts>
  <sheets><sheet><plain><text x="20" y="20" size="2" layer="94">Page One</text><text x="320" y="20" size="2" layer="94">Page Two</text></plain>
  <instances><instance part="FRAME1" gate="G$1" x="0" y="0"/><instance part="FRAME2" gate="G$1" x="300" y="0"/></instances><nets></nets></sheet></sheets>
</schematic></drawing></eagle>`;
  const egMf = await proc.parseNativeCadFile(makeFile('multiframe.sch', EAGLE_MULTI_FRAME), { expectedRole: 'sch' });
  assert.strictEqual(egMf.pages.length, 2, 'Multi-frame EAGLE single sheet must split into 2 pages');

  // ── Regression: KiCad extra mask/paste/fab/crtyd layers & gr_arc ──
  const KICAD_EXTRA_PCB = `(kicad_pcb (version 20230121) (generator pcbnew)
    (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (39 "F.Mask" user) (37 "F.SilkS" user) (44 "Edge.Cuts" user) (47 "F.CrtYd" user) (49 "F.Fab" user))
    (gr_arc (start 10 10) (end 10 0) (angle -90) (layer Edge.Cuts) (width 0.15))
    (gr_line (start 0 10) (end 0 20) (layer Edge.Cuts) (width 0.15))
    (footprint "R:R_0402" (layer "F.Cu") (at 5 5)
      (property "Reference" "R1") (property "Value" "1k")
      (fp_line (start -1 -1) (end 1 -1) (layer "F.Fab") (width 0.1))
      (fp_line (start -1 -1) (end 1 -1) (layer "F.CrtYd") (width 0.05))
      (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu" "F.Paste" "F.Mask") (net "SIG")))
  )`;
  const kxRes = await proc.parseNativeCadFile(makeFile('extra.kicad_pcb', KICAD_EXTRA_PCB), { expectedRole: 'pcb' });
  const kxNames = kxRes.pcb.layers.map((l) => l.name);
  for (const req of ['F.Paste', 'F.Mask', 'F.Fab', 'F.CrtYd']) assert(kxNames.includes(req), 'Missing KiCad layer ' + req);

  // ── Regression: Phase 2A lazy loader (deduped importScripts), binary sniffer routing & companion .lib priority ──
  let importCount = 0;
  let lazySb;
  lazySb = loadProcessor({
    __skipNativeCad: true,
    importScripts: (url) => {
      importCount++;
      assert(String(url).includes('vendor/native_cad.js'), 'Unexpected importScripts URL: ' + url);
      vm.runInContext(nativeCadCode, lazySb, { filename: 'native_cad.js' });
    },
    location: { href: 'https://example.com/viewer/processor.js' },
  });
  assert.strictEqual(lazySb.__XPROBE_PROCESSOR__.listNativeCadParsers().length, 0, 'Parsers must be lazily loaded');
  const [l1, l2] = await Promise.all([
    lazySb.__XPROBE_PROCESSOR__.loadNativeCadModule(),
    lazySb.__XPROBE_PROCESSOR__.loadNativeCadModule(),
  ]);
  assert.strictEqual(l1, l2, 'loadNativeCadModule must deduplicate in-flight promise');
  assert.strictEqual(importCount, 1, 'importScripts must run exactly once');
  assert(lazySb.__XPROBE_PROCESSOR__.listNativeCadParsers().length >= 10);

  // Allegro v16.x (0x00130c03) routes to allegro-pcb parseBytes placeholder
  const allegro16Buf = Buffer.from([0x03, 0x0c, 0x13, 0x00, 0x03, 0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00]);
  const sniffAlg16 = await proc.sniffNativeCadFormat(makeFile('bbb.brd', allegro16Buf));
  assert.strictEqual(sniffAlg16.kind, 'native');
  assert.strictEqual(sniffAlg16.format, 'allegro-pcb');
  assert.strictEqual(sniffAlg16.binary, true);
  let algErr = false;
  try {
    await proc.parseNativeCadFile(makeFile('bbb.brd', allegro16Buf), { expectedRole: 'pcb' });
  } catch (err) {
    algErr = proc.isUnsupportedBinaryCadError(err) && /Allegro v16/i.test(err.message);
  }
  assert.strictEqual(algErr, true, 'Allegro v16 placeholder must throw unsupported-binary error');

  // Valid 512B OLE2 CFB .DSN (sector_shift=9) routes to orcad-sch parseBytes placeholder
  const orcadBuf = Buffer.alloc(512, 0);
  Buffer.from([0xd0, 0xcf, 0x11, 0xe0, 0xa1, 0xb1, 0x1a, 0xe1]).copy(orcadBuf, 0);
  orcadBuf.writeUInt16LE(9, 30);
  const sniffOrcad = await proc.sniffNativeCadFormat(makeFile('bbb.DSN', orcadBuf));
  assert.strictEqual(sniffOrcad.kind, 'native');
  assert.strictEqual(sniffOrcad.format, 'orcad-sch');
  assert.strictEqual(sniffOrcad.role, 'sch');
  assert.strictEqual(sniffOrcad.binary, true);
  let orcadErr = false;
  try {
    await proc.parseNativeCadFile(makeFile('bbb.DSN', orcadBuf), { expectedRole: 'sch' });
  } catch (err) {
    orcadErr = proc.isUnsupportedBinaryCadError(err) && /OrCAD/i.test(err.message);
  }
  assert.strictEqual(orcadErr, true, 'OrCAD OLE2 placeholder must throw unsupported-binary error');

  // Companion .lib matching priority order
  const libOrder = proc.matchCompanionKicadLibs(
    'board.sch',
    'EESchema Schematic File Version 4\nLIBS:alpha\nLIBS:beta\n',
    [
      makeFile('zzz.lib', 'EESchema-LIBRARY Version 2.3'),
      makeFile('other-cache.lib', 'EESchema-LIBRARY Version 2.3'),
      makeFile('beta.lib', 'EESchema-LIBRARY Version 2.3'),
      makeFile('alpha.lib', 'EESchema-LIBRARY Version 2.3'),
      makeFile('board-cache.lib', 'EESchema-LIBRARY Version 2.3'),
    ]
  ).map((f) => f.name);
  assert.strictEqual(
    JSON.stringify(libOrder),
    JSON.stringify(['board-cache.lib', 'alpha.lib', 'beta.lib', 'other-cache.lib', 'zzz.lib'])
  );

  // Legacy KiCad .sch notice when companion .lib is missing vs present
  assert(Array.isArray(legRes.warnings) && legRes.warnings.length >= 1, 'Legacy .sch without .lib must emit non-blocking notice');
  const legWithLib = await proc.parseNativeCadFile(legFile, {
    expectedRole: 'sch',
    companionLibTexts: [{ name: 'legacy-cache.lib', text: 'EESchema-LIBRARY Version 2.3\n' }],
  });
  assert(!legWithLib.warnings || legWithLib.warnings.length === 0, 'Legacy .sch with companion .lib must omit missing-lib warning');

  // ── Ported PR #56 Regression Checks (non-regressing against main v1.15.12) ──

  // 1. Wire-to-wire T-junctions & explicit junction nodes
  const KICAD_SCH_TJUNC = `(kicad_sch (version 20230121) (generator eeschema)
    (lib_symbols
      (symbol "Device:R"
        (symbol "R_0_1" (rectangle (start -1 -2) (end 1 2)))
        (symbol "R_1_1"
          (pin passive line (at 0 3 270) (length 1) (name "~") (number "1"))
          (pin passive line (at 0 -3 90) (length 1) (name "~") (number "2")))))
    (symbol (lib_id "Device:R") (at 20 53 0) (unit 1) (property "Reference" "R1") (property "Value" "1k"))
    (symbol (lib_id "Device:R") (at 40 63 0) (unit 1) (property "Reference" "R2") (property "Value" "2k"))
    (symbol (lib_id "Device:R") (at 50 63 0) (unit 1) (property "Reference" "R3") (property "Value" "3k"))
    (wire (pts (xy 20 50) (xy 60 50)))
    (wire (pts (xy 40 50) (xy 40 60)))
    (wire (pts (xy 50 40) (xy 50 60)))
    (junction (at 50 50))
    (label "BUS_SIG" (at 20 50 0))
  )`;
  const tjRes = await proc.processDesignFilesOffline({ sch: makeFile('tjunc.kicad_sch', KICAD_SCH_TJUNC) });
  assert(tjRes.edif_nets['/BUS_SIG'], '/BUS_SIG net missing (main root-sheet / prefix preserved)');
  assert(tjRes.edif_nets['/BUS_SIG'].includes('R1.1'), 'R1.1 missing from /BUS_SIG');
  assert(tjRes.edif_nets['/BUS_SIG'].includes('R2.1'), 'T-junction tapped R2.1 missing from /BUS_SIG');
  assert(tjRes.edif_nets['/BUS_SIG'].includes('R3.1'), 'Explicit-junction R3.1 missing from /BUS_SIG');

  // 2. Multi-sheet KiCad discovery, bundling, hierarchical (sheet ...) linking, and worker bundle
  const KICAD_ROOT_SCH = `(kicad_sch (version 20230121) (generator eeschema)
    (title_block (title "Top Sheet"))
    (lib_symbols
      (symbol "Device:R"
        (symbol "R_1_1"
          (pin passive line (at 0 3 270) (length 1) (name "~") (number "1"))
          (pin passive line (at 0 -3 90) (length 1) (name "~") (number "2")))))
    (symbol (lib_id "Device:R") (at 20 53 0) (unit 1) (property "Reference" "R1") (property "Value" "10k"))
    (wire (pts (xy 20 50) (xy 50 50)))
    (label "MAIN_VIN" (at 20 50 0))
    (sheet (at 50 45) (size 20 15)
      (property "Sheetname" "Power" (at 50 44 0))
      (property "Sheetfile" "power.kicad_sch" (at 50 61 0))
      (pin "VIN" input (at 50 50 180))
    )
  )`;
  const KICAD_CHILD_SCH = `(kicad_sch (version 20230121) (generator eeschema)
    (title_block (title "Power Sheet"))
    (lib_symbols
      (symbol "Device:R"
        (symbol "R_1_1"
          (pin passive line (at 0 3 270) (length 1) (name "~") (number "1"))
          (pin passive line (at 0 -3 90) (length 1) (name "~") (number "2")))))
    (symbol (lib_id "Device:R") (at 30 53 0) (unit 1) (property "Reference" "R2") (property "Value" "4.7k"))
    (wire (pts (xy 10 50) (xy 30 50)))
    (hierarchical_label "VIN" (at 10 50 0))
  )`;
  const multiFiles = [
    makeFile('power.kicad_sch', KICAD_CHILD_SCH),
    makeFile('root.kicad_sch', KICAD_ROOT_SCH),
    makeFile('board.kicad_pcb', KICAD_PCB),
  ];
  const discMulti = proc.discoverDesignFiles(multiFiles);
  assert.strictEqual(discMulti.files.sch.isNativeSchBundle, true, 'Multiple .kicad_sch must form a bundle');
  assert.strictEqual(discMulti.files.sch.files.length, 2);
  const multiDs = await proc.processDesignFilesOffline({ sch: discMulti.files.sch, odb: discMulti.files.odb });
  assert.strictEqual(multiDs.schematic.pages.length, 2, 'Multi-sheet KiCad must render 2 pages');
  assert.strictEqual(multiDs.schematic.pages[0].title, 'Top Sheet');
  assert.strictEqual(multiDs.schematic.pages[1].title, 'Power Sheet');
  assert(multiDs.edif_nets['/MAIN_VIN'] && multiDs.edif_nets['/MAIN_VIN'].includes('R1.1') && multiDs.edif_nets['/MAIN_VIN'].includes('R2.1'),
    'Hierarchical sheet pin must link /MAIN_VIN across sheets');
  const rootBuf = Buffer.from(KICAD_ROOT_SCH, 'utf8');
  const childBuf = Buffer.from(KICAD_CHILD_SCH, 'utf8');
  await workerSb.onmessage({
    data: {
      id: 3,
      cmd: 'parseNativeCad',
      name: 'project (2 sheets)',
      expectedRole: 'sch',
      bundle: [
        { name: 'root.kicad_sch', path: 'root.kicad_sch', buffer: rootBuf.buffer.slice(rootBuf.byteOffset, rootBuf.byteOffset + rootBuf.byteLength) },
        { name: 'power.kicad_sch', path: 'power.kicad_sch', buffer: childBuf.buffer.slice(childBuf.byteOffset, childBuf.byteOffset + childBuf.byteLength) },
      ],
    },
  });
  assert.strictEqual(posted[2].ok, true);
  assert.strictEqual(posted[2].result.pages.length, 2);

  // 3. KiCad (extends "BaseSymbol") inheritance
  const KICAD_SCH_EXT = `(kicad_sch (version 20230121) (generator eeschema)
    (lib_symbols
      (symbol "Device:R_Base"
        (symbol "R_Base_1_1"
          (pin passive line (at 0 3 270) (length 1) (name "~") (number "1"))
          (pin passive line (at 0 -3 90) (length 1) (name "~") (number "2"))))
      (symbol "Device:R_Derived" (extends "R_Base")))
    (symbol (lib_id "Device:R_Derived") (at 20 53 0) (unit 1) (property "Reference" "R9") (property "Value" "10k"))
    (wire (pts (xy 20 50) (xy 30 50)))
    (label "EXT_NET" (at 30 50 0))
  )`;
  const extRes = await proc.processDesignFilesOffline({ sch: makeFile('ext.kicad_sch', KICAD_SCH_EXT) });
  assert(extRes.edif_nets['/EXT_NET'] && extRes.edif_nets['/EXT_NET'].includes('R9.1'), 'Derived symbol must inherit pins via (extends ...)');

  // 4. KiCad via isVia=1 + inner layer propagation + zone (layers ...) fallback
  const KICAD_PCB_VIA_ZONE = `(kicad_pcb (version 20230121) (generator pcbnew)
    (layers
      (0 "F.Cu" signal)
      (1 "In1.Cu" signal)
      (31 "B.Cu" signal)
      (44 "Edge.Cuts" user))
    (net 0 "")
    (net 1 "GND")
    (via (at 15 10) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net 1))
    (zone (net 1) (net_name "GND") (layers "F.Cu" "B.Cu")
      (polygon (pts (xy 2 2) (xy 28 2) (xy 28 18) (xy 2 18))))
  )`;
  const kViaRes = await proc.processDesignFilesOffline({ odb: makeFile('via.kicad_pcb', KICAD_PCB_VIA_ZONE) });
  const kvFcu = kViaRes.pcb.layers.find((l) => l.name === 'F.Cu');
  const kvIn1 = kViaRes.pcb.layers.find((l) => l.name === 'In1.Cu');
  const kvBcu = kViaRes.pcb.layers.find((l) => l.name === 'B.Cu');
  const kvDrill = kViaRes.pcb.layers.find((l) => l.group === 'drill');
  assert(kvFcu.pads.some((p) => p[7] === 1) && kvIn1.pads.some((p) => p[7] === 1) && kvBcu.pads.some((p) => p[7] === 1), 'KiCad via must set isVia=1 and populate inner layers');
  assert(kvDrill.pads.some((p) => p[7] === 1), 'KiCad via drill must set isVia=1');
  assert.strictEqual(kvFcu.polys.length, 1, 'Zone (layers "F.Cu" "B.Cu") polygon must emit to F.Cu');
  assert.strictEqual(kvBcu.polys.length, 1, 'Zone (layers "F.Cu" "B.Cu") polygon must emit to B.Cu');

  // 5. EAGLE schematic multi-pad <connect pad="5 6 7 8"> & PCB via isVia=1
  const EAGLE_SCH_MULTIPAD = `<?xml version="1.0" encoding="utf-8"?>
  <eagle version="9.6.2"><drawing><schematic>
    <libraries><library name="mosfet">
      <symbols><symbol name="NMOS"><pin name="D" x="0" y="5.08" length="short" rot="R270"/></symbol></symbols>
      <devicesets><deviceset name="SI4800">
        <gates><gate name="G$1" symbol="NMOS" x="0" y="0"/></gates>
        <devices><device name="SO8" package="SO8"><connects>
          <connect gate="G$1" pin="D" pad="5 6 7 8"/>
        </connects></device></devices>
      </deviceset></devicesets>
    </library></libraries>
    <parts><part name="Q1" library="mosfet" deviceset="SI4800" device="SO8" value="SI4800"/></parts>
    <sheets><sheet>
      <instances><instance part="Q1" gate="G$1" x="10" y="10" rot="R0"/></instances>
      <nets><net name="DRAIN"><segment><pinref part="Q1" gate="G$1" pin="D"/></segment></net></nets>
    </sheet></sheets>
  </schematic></drawing></eagle>`;
  const eMpRes = await proc.processDesignFilesOffline({ sch: makeFile('mos.sch', EAGLE_SCH_MULTIPAD) });
  for (const padId of ['Q1.5', 'Q1.6', 'Q1.7', 'Q1.8']) {
    assert(eMpRes.edif_nets.DRAIN.includes(padId), `EAGLE multi-pad connect missing ${padId}`);
  }
  assert.strictEqual(eMpRes.bom.Q1.edif_pins.length, 4);

  const EAGLE_BRD_VIA = `<?xml version="1.0" encoding="utf-8"?>
  <eagle version="9.6.2"><drawing>
    <layers><layer number="1" name="Top"/><layer number="2" name="Route2"/><layer number="16" name="Bottom"/></layers>
    <board>
      <plain><hole x="5" y="5" drill="3.2"/></plain>
      <signals><signal name="SIG">
        <via x="10" y="2" extent="1-16" drill="0.3" diameter="0.6"/>
      </signal></signals>
    </board>
  </drawing></eagle>`;
  const eViaRes = await proc.processDesignFilesOffline({ odb: makeFile('via.brd', EAGLE_BRD_VIA) });
  assert(eViaRes.pcb.layers.find((l) => l.name === 'TOP').pads.some((p) => p[7] === 1), 'EAGLE via must set isVia=1');
  assert(eViaRes.pcb.layers.find((l) => l.group === 'drill' && l.name === 'DRILL').pads.some((p) => p[7] === 1), 'EAGLE via drill must set isVia=1');

  // 6. EasyEDA Standard multi-sheet doc.schematics[], SOLIDREGION~, LIB~ rotation, VIA isVia=1
  const EASYEDA_SCH_MULTI = JSON.stringify({
    docType: '1',
    schematics: [
      {
        title: 'Sheet One',
        dataStr: {
          shape: [
            'LIB~100~100~package`R0603`name`1k`~0~gge1#@$P~show~0~1~90~100~180~gge2^^90~100^^M 90 100 h 5^^0~90~100~0~A~start~0~0~0~gge3#@$T~P~100~90~0~#000~Times~7pt~~~R1~gge4',
            'W~70 100 90 100~#008800~1~0~none~gge5',
            'N~70~100~0~#0000ff~BUS_NET~gge6',
          ],
        },
      },
      {
        title: 'Sheet Two',
        dataStr: JSON.stringify({
          shape: [
            'LIB~100~100~package`R0603`name`2k`~0~gge11#@$P~show~0~1~90~100~180~gge12^^90~100^^M 90 100 h 5^^0~90~100~0~A~start~0~0~0~gge13#@$T~P~100~90~0~#000~Times~7pt~~~R2~gge14',
            'W~70 100 90 100~#008800~1~0~none~gge15',
            'N~70~100~0~#0000ff~BUS_NET~gge16',
          ],
        }),
      },
    ],
  });
  const easyMultiRes = await proc.processDesignFilesOffline({ sch: makeFile('multi.esch', EASYEDA_SCH_MULTI) });
  assert.strictEqual(easyMultiRes.schematic.pages.length, 2, 'EasyEDA multi-sheet must emit 2 pages');
  assert.deepStrictEqual(Array.from(easyMultiRes.schematic.comp_pages.R1), [1]);
  assert.deepStrictEqual(Array.from(easyMultiRes.schematic.comp_pages.R2), [2]);
  assert(easyMultiRes.edif_nets.BUS_NET.includes('R1.1') && easyMultiRes.edif_nets.BUS_NET.includes('R2.1'));

  const EASYEDA_PCB_FULL = JSON.stringify({
    docType: '3',
    head: { c_para: {} },
    shape: [
      'VIA~120~60~2.4~GND~0.6~gge7',
      'TRACK~1~10~~0 0 200 0 200 120 0 120 0 0~gge1',
      'TRACK~1~21~GND~10 10 50 10~gge8',
      'SOLIDREGION~1~GND~M 10 10 L 190 10 L 190 110 L 10 110 Z~solid~gge2',
      'SOLIDREGION~1~~M 20 20 L 40 20 L 40 40 L 20 40 Z~cutout~gge3',
      'LIB~100~60~package`R0603`Value`1k`~90~gge4~1#@$PAD~RECT~95~60~4~4~1~GND~1~0~~90~gge5#@$TEXT~P~100~55~0~1~3~0~~~R1~gge6',
    ],
  });
  const easyPcbRes = await proc.processDesignFilesOffline({ odb: makeFile('pour.epcb', EASYEDA_PCB_FULL) });
  const easyTop = easyPcbRes.pcb.layers.find((l) => l.name === 'TOP');
  const easyIn21 = easyPcbRes.pcb.layers.find((l) => l.name === 'INNER_21');
  assert.strictEqual(easyTop.polys.length, 1, 'EasyEDA SOLIDREGION~ solid must emit 1 copper pour and skip cutout');
  assert(easyTop.polys[0].c && easyTop.polys[0].c[0].pts.length >= 4, 'EasyEDA pour must use { n, c: [{ i: 1, pts }] } schema');
  assert.strictEqual(easyPcbRes.pcb.components[0].rot, 90, 'EasyEDA LIB~ must preserve component rotation');
  assert(easyTop.pads.some((p) => p[7] === 1), 'EasyEDA via must set isVia=1');
  assert(easyIn21 && easyIn21.pads.some((p) => p[7] === 1), 'EasyEDA via declared before inner track must still populate INNER_21');

  // 7. Specctra DSN back-side SMD flip, pin (rotate deg) offset, and via isVia=1 + inner layer
  const SPECCTRA_DSN_FULL = `(pcb "full.dsn"
    (parser (string_quote "))
    (resolution mm 100)
    (structure
      (layer F.Cu (type signal))
      (layer In1.Cu (type signal))
      (layer B.Cu (type signal))
      (boundary (rect pcb 0 0 5000 3000))
    )
    (placement
      (component "PKG_FRONT" (place U1 1500 1500 front 0))
      (component "PKG_BACK" (place U2 3500 1500 back 0))
    )
    (library
      (image "PKG_FRONT" (pin "OFF_PAD" (rotate 90) 1 0 0))
      (image "PKG_BACK" (pin "SMD_TOP" 1 0 0))
      (padstack "OFF_PAD" (shape (rect F.Cu 0 -20 100 20)))
      (padstack "SMD_TOP" (shape (rect F.Cu -50 -30 50 30)))
      (padstack "VIA_TH" (shape (circle F.Cu 60)) (shape (circle B.Cu 60)))
    )
    (network (net "SIG1" (pins U1-1 U2-1)))
    (wiring (via "VIA_TH" 2500 1500 (net "SIG1")))
  )`;
  const dsnFull = await proc.processDesignFilesOffline({ odb: makeFile('full.dsn', SPECCTRA_DSN_FULL) });
  const dsnFcu = dsnFull.pcb.layers.find((l) => l.name === 'F.Cu');
  const dsnIn1 = dsnFull.pcb.layers.find((l) => l.name === 'In1.Cu');
  const dsnBcu = dsnFull.pcb.layers.find((l) => l.name === 'B.Cu');
  const frontCompPad = dsnFcu.pads.find((p) => p[7] === 0);
  const backCompPad = dsnBcu.pads.find((p) => p[7] === 0);
  assert(frontCompPad && Math.abs(frontCompPad[0] - 15) < 0.01 && Math.abs(frontCompPad[1] - 15.5) < 0.01,
    'Specctra pin (rotate 90) must rotate padstack offset');
  assert(backCompPad && backCompPad[0] === 35 && backCompPad[1] === 15,
    'Specctra back-side SMD pad must flip from F.Cu to B.Cu');
  assert.strictEqual(dsnFcu.pads.filter((p) => p[7] === 0).length, 1, 'Back-side SMD pad must not remain on F.Cu');
  assert(dsnFcu.pads.some((p) => p[7] === 1) && dsnIn1 && dsnIn1.pads.some((p) => p[7] === 1) && dsnBcu.pads.some((p) => p[7] === 1),
    'Specctra via must set isVia=1 and populate inner copper layers');

  console.log(JSON.stringify({ ok: true, parsers: Array.from(ids).sort() }));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


class NativeCadParserRegistryTests(unittest.TestCase):
    """End-to-end Node.js and static contract tests for the native CAD parser registry."""

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to run processor.js parser tests")
    def test_native_cad_parsers_and_worker_harness(self) -> None:
        self.assertTrue(NATIVE_CAD_DIR.is_dir(), f"Missing {NATIVE_CAD_DIR}")
        bundle = viewer_builder.build_native_cad_bundle()
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(bundle)
            bundle_path = Path(tf.name)
        try:
            proc = subprocess.run(
                ["node", "-e", NODE_HARNESS, str(PROCESSOR_JS), str(bundle_path)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        finally:
            bundle_path.unlink(missing_ok=True)
        self.assertEqual(
            proc.returncode,
            0,
            f"Native CAD parser harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(payload["ok"])
        self.assertEqual(
            payload["parsers"],
            [
                "allegro-pcb",
                "eagle-pcb",
                "eagle-sch",
                "easyeda-pcb",
                "easyeda-sch",
                "kicad-pcb",
                "kicad-sch",
                "kicad-sch-legacy",
                "orcad-sch",
                "specctra-dsn",
            ],
        )

    def test_ui_picker_format_guide_and_readme_document_native_open_eda(self) -> None:
        ui_src = VIEWER_UI_PY.read_text(encoding="utf-8")
        for ext in (".kicad_sch", ".kicad_pcb", ".sch", ".lib", ".brd", ".mcm", ".dra", ".esch", ".epcb", ".dsn", ".DSN"):
            self.assertIn(ext, ui_src, f"Missing {ext} in viewer_ui.py")
        self.assertIn("Native CAD pair", ui_src)
        self.assertIn("Newstroke Vector Stroke Font", ui_src)
        self.assertIn("CC0 1.0 Universal", ui_src)
        self.assertNotIn("Native CAD Vector Font", ui_src)
        self.assertIn("sniffNativeCadFormat", ui_src)
        self.assertIn("createNativeSchBundle", ui_src)
        self.assertIn("sniffedNativeSch", ui_src)
        self.assertIn("isNativeSchFileOrBundle", ui_src)

        common_src = (REPO_ROOT / "source" / "vendor" / "native_cad" / "00_common.js").read_text(encoding="utf-8")
        self.assertIn("NEWSTROKE_ASCII", common_src)
        self.assertIn("CC0 1.0 Universal", common_src)
        self.assertNotIn("NATIVE_STROKE_FONT_DEF", common_src)

        readme = README_MD.read_text(encoding="utf-8")
        for tok in (".kicad_sch", ".kicad_pcb", ".sch", ".lib", ".brd", ".mcm", ".dra", ".esch", ".epcb", ".dsn", ".DSN"):
            self.assertIn(tok, readme, f"Missing {tok} in README.md")
        for notice in ("Newstroke Vector Stroke Font", "Vladimir Uryvaev", "CC0 1.0 Universal"):
            self.assertIn(notice, readme, f"Missing {notice} in README.md")
        for stale in (
            "new internal vector font",
            "applies to this vector font",
            "does not include third-party vector font files",
        ):
            self.assertNotIn(stale, readme, f"Found stale vector font claim in README.md: {stale}")

    def test_readme_documents_newstroke_cc0_attribution(self) -> None:
        readme = README_MD.read_text(encoding="utf-8")
        for tok in (".kicad_sch", ".kicad_pcb", ".sch", ".lib", ".brd", ".mcm", ".dra", ".esch", ".epcb", ".dsn", ".DSN"):
            self.assertIn(tok, readme, f"Missing {tok} in README.md")
        for notice in ("Newstroke Vector Stroke Font", "Vladimir Uryvaev", "CC0 1.0 Universal"):
            self.assertIn(notice, readme, f"Missing {notice} in README.md")
        for stale in (
            "new internal vector font",
            "applies to this vector font",
            "does not include third-party vector font files",
        ):
            self.assertNotIn(stale, readme, f"Found stale vector font claim in README.md: {stale}")

    def test_newstroke_font_renders_ascii_latin1_greek_and_italic(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node is required for JS font rendering tests")
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const code = fs.readFileSync(process.argv[1], 'utf8');
const sb = {
  console, Math, Number, String, Array, Object, Map, Set, Boolean, Error,
  __XPROBE_NATIVE_CAD__: { helpers: {}, registerParser: () => {} },
};
sb.global = sb;
vm.createContext(sb);
vm.runInContext(code, sb, { filename: '00_common.js' });

const segsA = sb.renderStrokeTextSegments('A', 0, 0, { size: 10, hAlign: 'left', vAlign: 'bottom' });
assert(segsA.length >= 2, 'Expected segments for A');
const ysA = segsA.flatMap((s) => [s[1], s[3]]);
assert(Math.max(...ysA) > 9.0 && Math.max(...ysA) <= 10.1, `Unexpected cap height for A: ${Math.max(...ysA)}`);
assert(Math.min(...ysA) >= -0.6 && Math.min(...ysA) <= 0.1, `Unexpected baseline for A: ${Math.min(...ysA)}`);

// Italic leans upper vertices to the right (+x)
const segsI = sb.renderStrokeTextSegments('I', 0, 0, { size: 10, hAlign: 'left', vAlign: 'bottom', italic: true });
const topPt = segsI.flatMap((s) => [[s[0], s[1]], [s[2], s[3]]]).sort((a, b) => b[1] - a[1])[0];
const botPt = segsI.flatMap((s) => [[s[0], s[1]], [s[2], s[3]]]).sort((a, b) => a[1] - b[1])[0];
assert(topPt[0] > botPt[0] + 0.8, `Expected italic slant right, got top=${topPt} bot=${botPt}`);

// Symbols: degree, micro/mu, Ohm/OHM SIGN, Latin-1, arrows
for (const ch of ['g', '°', 'µ', 'μ', 'Ω', 'Ω', 'ä', '±', '→']) {
  const s = sb.renderStrokeTextSegments(ch, 0, 0, { size: 2 });
  assert(s.length > 0, `Missing Newstroke glyph segments for ${ch}`);
}
// Lowercase descender dips below baseline
const segsG = sb.renderStrokeTextSegments('g', 0, 0, { size: 10, hAlign: 'left', vAlign: 'bottom' });
const minYG = Math.min(...segsG.flatMap((s) => [s[1], s[3]]));
assert(minYG < -3.0, `Expected descender for g below -3.0, got ${minYG}`);

// Unknown CJK char falls back to '?' (same segment count as '?')
const segsQ = sb.renderStrokeTextSegments('?', 0, 0, { size: 2 });
const segsU = sb.renderStrokeTextSegments('漢', 0, 0, { size: 2 });
assert.strictEqual(segsU.length, segsQ.length, 'Expected unknown glyph to fall back to ?');

// Multiline ordering: line 1 above line 2
const segsML = sb.renderStrokeTextSegments('H\nH', 0, 0, { size: 10, vAlign: 'center' });
const midYs = segsML.map((s) => (s[1] + s[3]) * 0.5);
assert(Math.max(...midYs) - Math.min(...midYs) > 12, 'Expected vertical separation across lines');

console.log(JSON.stringify({ ok: true }));
"""
        common_js = REPO_ROOT / "source" / "vendor" / "native_cad" / "00_common.js"
        proc = subprocess.run([node, "-e", script, str(common_js)], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}")


if __name__ == "__main__":
    unittest.main()
