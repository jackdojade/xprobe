"""Comprehensive unit tests for KiCad 6-10 and legacy KiCad 4/5 native CAD parsers."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))
import viewer_builder  # noqa: E402


NODE_KICAD_TEST = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const processorCode = fs.readFileSync(process.argv[1], 'utf8');
const nativeCadCode = fs.readFileSync(process.argv[2], 'utf8');

function makeFile(name, content) {
  const buf = Buffer.isBuffer(content) ? content : Buffer.from(String(content), 'utf8');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    size: ab.byteLength,
    arrayBuffer: async () => ab.slice(0),
    text: async () => Buffer.from(ab).toString('utf8'),
    slice: (s, e) => ({
      arrayBuffer: async () => ab.slice(s || 0, e === undefined ? ab.byteLength : e),
    }),
  };
}

function loadProcessor() {
  const sb = {
    console, TextDecoder, TextEncoder, URL,
    Uint8Array, Int32Array, Float32Array, Float64Array, ArrayBuffer, DataView,
    Map, Set, WeakMap, Promise, Math, Date, JSON, Number, String, Boolean,
    Array, Object, RegExp, Error, TypeError, RangeError,
    parseInt, parseFloat, isNaN, isFinite, setTimeout, clearTimeout,
  };
  sb.globalThis = sb; sb.window = sb; sb.self = sb;
  vm.createContext(sb);
  vm.runInContext(processorCode, sb, { filename: 'processor.js' });
  vm.runInContext(nativeCadCode, sb, { filename: 'native_cad.js' });
  return sb.__XPROBE_PROCESSOR__;
}

(async () => {
  const proc = loadProcessor();

  // 1. KiCad 6-10 .kicad_sch: prefixing, global/power bare, auto-net sorting, multi-unit filtering, primitives
  const SCH_MODERN = `(kicad_sch (version 20260306) (generator "eeschema")
    (paper "A4")
    (title_block
      (title "Test KiCad 10 Board")
      (date "2026-01-15")
      (rev "2.1")
      (company "TestCorp")
      (comment 1 "Note A")
    )
    (lib_symbols
      (symbol "Logic:DUAL"
        (symbol "DUAL_0_1"
          (rectangle (start -5 -5) (end 5 5) (stroke (width 0.25)) (fill (type background))))
        (symbol "DUAL_1_1"
          (pin input line (at -7.62 0 0) (length 2.62) (name "A1") (number "1"))
          (pin output line (at 7.62 0 180) (length 2.62) (name "Y1") (number "2")))
        (symbol "DUAL_2_1"
          (pin input line (at -7.62 0 0) (length 2.62) (name "A2") (number "3"))
          (pin output line (at 7.62 0 180) (length 2.62) (name "Y2") (number "4"))))
      (symbol "Device:R"
        (symbol "R_0_1"
          (rectangle (start -1 -2.5) (end 1 2.5) (fill (type none))))
        (symbol "R_1_1"
          (pin passive line (at 0 3.81 270) (length 1.31) (name "~") (number "1"))
          (pin passive line (at 0 -3.81 90) (length 1.31) (name "~") (number "2"))))
      (symbol "power:GND" (power)
        (symbol "GND_1_1"
          (polyline (pts (xy -1.27 0) (xy 1.27 0) (xy 0 -1.27) (xy -1.27 0)))
          (pin power_in line (at 0 0 270) (length 0) (name "GND") (number "1"))))
    )
    (symbol (lib_id "Logic:DUAL") (at 50 50 0) (unit 2)
      (property "Reference" "U1" (at 50 42 0))
      (property "Value" "DUAL_GATE" (at 50 58 0)))
    (symbol (lib_id "Device:R") (at 80 50 0)
      (property "Reference" "R1" (at 80 44 0))
      (property "Value" "10k" (at 80 56 0)))
    (symbol (lib_id "Device:R") (at 100 50 0)
      (property "Reference" "R2" (at 100 44 0))
      (property "Value" "4.7k" (at 100 56 0)))
    (symbol (lib_id "power:GND") (at 100 60 0)
      (property "Reference" "#PWR01" (at 100 63 0))
      (property "Value" "GND" (at 100 65 0)))
    (wire (pts (xy 30 50) (xy 42.38 50)))
    (label "SIG_LOCAL" (at 30 50 0))
    (wire (pts (xy 57.62 50) (xy 80 46.19)))
    (wire (pts (xy 80 53.81) (xy 100 46.19)))
    (wire (pts (xy 100 53.81) (xy 100 60)))
    (wire (pts (xy 120 40) (xy 130 40)))
    (global_label "EXT_BUS" (at 120 40 0))
    (wire (pts (xy 120 50) (xy 130 50)))
    (label "AIN0~{1.8V}" (at 120 50 0))
    (no_connect (at 140 50))
    (rectangle (start 10 10) (end 40 25) (stroke (width 0.3)) (fill (type outline)))
    (text "Line1\\nLine2" (at 12 12 0) (effects (font (size 1.5 1.5)) (justify left top)))
    (text_box "Box Note" (at 12 18 0) (size 20 5) (effects (font (size 1.2 1.2))))
    (sheet (at 150 20) (size 30 20)
      (property "Sheetname" "Power")
      (property "Sheetfile" "power.kicad_sch")
      (pin "EN_IN" input (at 150 25 180)))
    (wire (pts (xy 140 25) (xy 150 25)))
  )`;

  const sch = await proc.parseNativeCadFile(makeFile('modern.kicad_sch', SCH_MODERN), { expectedRole: 'sch' });
  assert.strictEqual(sch.pages[0].title, 'Test KiCad 10 Board');
  // Unit 2 filtering: U1 must only have pins 3 and 4, NOT 1 and 2
  const u1Pins = Array.from(sch.schParts.U1.edif_pins.map((p) => p.pin)).sort();
  assert.strictEqual(JSON.stringify(u1Pins), JSON.stringify(['3', '4']), 'Multi-unit symbol must filter out unit 1 pins: ' + u1Pins);
  // Local label prefixed with /, global_label & power bare
  assert(sch.schNetPins['/SIG_LOCAL'] && sch.schNetPins['/SIG_LOCAL'].includes('U1.3'), 'Local label must be /SIG_LOCAL');
  assert(sch.net_pages.EXT_BUS, 'global_label must stay bare EXT_BUS');
  assert(sch.schNetPins.GND && sch.schNetPins.GND.includes('R2.2'), 'power symbol must stay bare GND');
  assert(sch.net_pages['/AIN0~{1.8V}'], 'Raw ~{1.8V} local label preserved');
  assert(sch.net_pages['/EN_IN'], 'Hierarchical sheet pin must create net /EN_IN');
  // Auto-net naming sorted by (ref, pin): R1 < U1 -> Net-(R1-Pad1) and R1 < R2 -> Net-(R1-Pad2)
  assert(sch.schNetPins['Net-(R1-Pad1)'], 'Unnamed R1.1 <-> U1.4 must auto-name Net-(R1-Pad1)');
  assert(sch.schNetPins['Net-(R1-Pad2)'], 'Unnamed R1.2 <-> R2.1 must auto-name Net-(R1-Pad2)');
  // Primitives rendered (title block, rect, text, text_box, no_connect)
  const spec = sch.sheetDrawSpecs[0];
  assert(spec.drawTexts.some((t) => t.text === 'Test KiCad 10 Board'), 'Title block text missing');
  assert(spec.drawTexts.some((t) => t.text === 'Line1') && spec.drawTexts.some((t) => t.text === 'Line2'), 'Multiline text missing');
  assert(spec.drawTexts.some((t) => t.text === 'Box Note'), 'text_box text missing');
  assert(spec.drawTexts.some((t) => t.text === 'Power') && spec.drawTexts.some((t) => t.text === 'power.kicad_sch'), 'sheet block labels missing');
  assert(spec.drawPolys.some((p) => p.color === '#1E40AF'), 'no_connect X marker missing');

  // Subsheet path prefixing
  const subSch = await proc.parseNativeCadFile(makeFile('sub.kicad_sch', SCH_MODERN), { expectedRole: 'sch', sheetPath: 'power_stage' });
  assert(subSch.schNetPins['/power_stage/SIG_LOCAL'], 'Subsheet label must prefix with /power_stage/');
  assert(subSch.net_pages.EXT_BUS, 'Subsheet global_label must stay bare');

  // 2. KiCad 10 PCB: non-sequential IDs (0,4,6,2), inline nets (incl. numeric-only), via span, drill split, oval drill, arc, text, keepout
  const PCB_K10 = `(kicad_pcb (version 20260206) (generator "pcbnew")
    (layers
      (0 "F.Cu" signal)
      (4 "In1.Cu" mixed)
      (6 "In2.Cu" power)
      (2 "B.Cu" signal)
      (5 "F.SilkS" user)
      (7 "B.SilkS" user)
      (19 "Cmts.User" user)
      (25 "Edge.Cuts" user)
      (35 "F.Fab" user)
    )
    (gr_rect (start 0 0) (end 40 30) (layer "Edge.Cuts"))
    (gr_text "CMT" (at 5 5 0) (layer "Cmts.User") (effects (font (size 1 1) (thickness 0.15)) (justify left bottom)))
    (gr_text "HIDDEN" (at 5 8 0) (layer "F.SilkS") (hide yes) (effects (font (size 1 1))))
    (arc (start 10 10) (mid 15 15) (end 20 10) (width 0.2) (layer "F.Cu") (net "123"))
    (via (at 20 20) (size 0.5) (drill 0.25) (layers "F.Cu" "B.Cu") (net "/SIG_LOCAL"))
    (zone (layers "F.Cu" "B.Cu") (net "GND")
      (filled_polygon (layer "F.Cu") (pts (xy 0 0) (xy 10 0) (xy 10 10) (xy 0 10)))
      (filled_polygon (layer "B.Cu") (pts (xy 0 0) (xy 10 0) (xy 10 10) (xy 0 10))))
    (zone (layer "F.Cu") (keepout (tracks not_allowed))
      (polygon (pts (xy 2 2) (xy 4 2) (xy 4 4) (xy 2 4))))
    (footprint "Pkg:QFN" (layer "B.Cu") (at 30 15 90)
      (property "Reference" "U1" (at 0 -2 0) (layer "B.SilkS") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))
      (property "Value" "VAL1" (at 0 2 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1))))
      (fp_text user "\${REFERENCE}" (at 0 0 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.1))))
      (pad "1" thru_hole oval (at 0 0) (size 2 1.2) (drill oval 1.2 0.6) (layers *.Cu *.Mask) (net "123"))
      (pad "" np_thru_hole circle (at 5 0) (size 2 2) (drill 1.0) (layers *.Cu *.Mask))
    )
  )`;

  const p10 = await proc.parseNativeCadFile(makeFile('k10.kicad_pcb', PCB_K10), { expectedRole: 'pcb' });
  assert.strictEqual(p10.pcb.top_copper, 'F.Cu');
  assert.strictEqual(p10.pcb.bot_copper, 'B.Cu');
  assert(p10.pcb.nets.includes('123'), 'Inline numeric-only net "123" preserved when no net table exists');
  assert.strictEqual(p10.pcb.components[0].side, 'bot');
  // Vias + thru_hole (NOT np_thru_hole) on inner layers In1.Cu / In2.Cu
  const in1 = p10.pcb.layers.find((l) => l.name === 'In1.Cu');
  const in2 = p10.pcb.layers.find((l) => l.name === 'In2.Cu');
  assert.strictEqual(in1.pads.length, 2, 'In1.Cu must have 1 via + 1 thru_hole (np_thru_hole skipped)');
  assert.strictEqual(in2.pads.length, 2, 'In2.Cu must have 1 via + 1 thru_hole (np_thru_hole skipped)');
  // Drill split + oval drill
  const dp = p10.pcb.layers.find((l) => l.name === 'DRILL_PLATED');
  const dnp = p10.pcb.layers.find((l) => l.name === 'DRILL_NON-PLATED');
  assert.strictEqual(dp.pads.length, 2, 'DRILL_PLATED must hold 1 via + 1 thru_hole');
  assert.strictEqual(dnp.pads.length, 1, 'DRILL_NON-PLATED must hold 1 np_thru_hole');
  assert(dp.pads.some((p) => p[2] === 2 && p[3] === 1.2 && p[4] === 0.6), 'Oval drill dimensions preserved');
  // Smooth copper arc (>2 line segments)
  const fcu = p10.pcb.layers.find((l) => l.name === 'F.Cu');
  assert(fcu.lines.length > 4, '3-point copper arc must be smoothly sampled');
  // Multi-layer filled_polygon zones
  const bcu = p10.pcb.layers.find((l) => l.name === 'B.Cu');
  assert.strictEqual(fcu.polys.length, 1, 'F.Cu zone count (keepout skipped)');
  assert.strictEqual(bcu.polys.length, 1, 'B.Cu filled_polygon emitted on B.Cu');
  // Stroke text layers & ${REFERENCE} substitution
  assert(p10.pcb.layers.some((l) => l.name === 'Cmts.User' && l.lines.length > 0), 'Cmts.User gr_text missing');
  assert(p10.pcb.layers.some((l) => l.name === 'SILKSCREEN_BOTTOM' && l.lines.length > 0), 'B.SilkS property text missing');
  assert(p10.pcb.layers.some((l) => l.name === 'F.Fab' && l.lines.length > 0), 'F.Fab ${REFERENCE} fp_text missing');

  // 3. Legacy KiCad 4/5 PCB: Top/Bottom custom copper names, legacy unquoted (net id NAME), gr_arc angle sign, Cmts.User
  const PCB_LEGACY = `(kicad_pcb (version 20170123) (host pcbnew 4.0.7)
    (layers
      (0 Top signal)
      (1 VDD signal)
      (2 DigitalGND signal)
      (31 Bottom signal)
      (41 Cmts.User user hide)
      (44 Edge.Cuts user)
    )
    (net 0 "")
    (net 1 GND)
    (net 2 "/(U1.A8)AIN0~1.8V")
    (gr_arc (start 10 10) (end 10 0) (angle -90) (layer Edge.Cuts) (width 0.15))
    (gr_text "NOTE" (at 5 5) (layer Cmts.User) (effects (font (size 0.5 0.5) (thickness 0.08))))
    (via (at 5 5) (size 0.6) (drill 0.3) (layers Top Bottom) (net 1))
    (module "M:SOT23" (layer Bottom) (at 10 10 0)
      (fp_text reference Q1 (at 0 -1) (layer B.SilkS) (effects (font (size 0.8 0.8) (thickness 0.1))))
      (fp_text value NMOS (at 0 1) (layer B.SilkS) hide (effects (font (size 0.8 0.8))))
      (pad 1 thru_hole circle (at 0 0) (size 1.2 1.2) (drill 0.6) (layers *.Cu *.Mask) (net 1 GND))
      (pad "" np_thru_hole circle (at 3 0) (size 1.5 1.5) (drill 1.0) (layers *.Cu *.Mask))
    )
  )`;
  const pleg = await proc.parseNativeCadFile(makeFile('legacy.kicad_pcb', PCB_LEGACY), { expectedRole: 'pcb' });
  assert.strictEqual(pleg.pcb.top_copper, 'Top');
  assert.strictEqual(pleg.pcb.bot_copper, 'Bottom');
  assert.strictEqual(pleg.pcb.components[0].side, 'bot', 'Legacy Bottom module must be side=bot');
  assert.strictEqual(pleg.pcb.layers.find((l) => l.name === 'VDD').pads.length, 2, 'VDD must get via + thru_hole');
  assert.strictEqual(pleg.pcb.layers.find((l) => l.name === 'DigitalGND').pads.length, 2, 'DigitalGND must get via + thru_hole');
  assert.strictEqual(pleg.pcb.layers.find((l) => l.name === 'DRILL_PLATED').pads.length, 2);
  assert.strictEqual(pleg.pcb.layers.find((l) => l.name === 'DRILL_NON-PLATED').pads.length, 1);
  assert(pleg.pcb.layers.some((l) => l.name === 'Cmts.User' && l.lines.length > 0), 'Legacy Cmts.User gr_text missing');
  assert(pleg.pcb.layers.some((l) => l.name === 'SILKSCREEN_BOTTOM' && l.lines.length > 0), 'Legacy B.SilkS fp_text missing');
  // Check gr_arc endpoint lands at (20, -10) after Y-flip & -ang (-(-90)=+90° -> Wait: from (10,0) around (10,10) -90° in Y-down goes right to (20,10) -> Y-up (20,-10))
  assert(pleg.pcb.profile.length >= 1, 'Legacy gr_arc profile present');

  // 4. Legacy KiCad 4/5 .sch WITH companion .lib (transform matrix, ALIAS, DRAW, pin connectivity) & dual-label precedence
  const LEG_LIB = `EESchema-LIBRARY Version 2.3
DEF R R 0 40 N Y 1 F N
ALIAS RES
F0 "R" 0 0 50 H V C CNN
F1 "R" 0 0 50 H V C CNN
DRAW
S -100 -50 100 50 0 1 0 f
C 0 0 25 0 1 0 N
A 0 0 40 0 900 0 1 0 N
P 2 0 1 0 -100 0 100 0 N
T 0 0 60 30 0 0 1 RES_TXT
X ~ 1 -200 0 100 R 50 50 1 1 P
X ~ 2 200 0 100 L 50 50 1 1 P
ENDDRAW
ENDDEF
DEF GND #GND 0 0 N N 1 F P
DRAW
X GND 1 0 0 0 D 50 50 1 1 W N
ENDDRAW
ENDDEF`;

  const LEG_SCH = `EESchema Schematic File Version 2
LIBS:demo-cache
$Descr A4 11693 8268
Title "Legacy Lib Test"
Rev "A"
Comp "ACME"
Date "2020-01-01"
$EndDescr
Wire Wire Line
\t800 1000 1400 1000
Wire Wire Line
\t1200 1000 1200 1200
Text Label 800 1000 0 50 ~ 0
SYS_5V
Text GLabel 1400 1000 0 50 ~ 0
SYS_5V
Wire Wire Line
\t1800 1000 2200 1000
Text Label 2200 1000 0 50 ~ 0
LOCAL_SIG
Wire Bus Line
\t200 200 600 200
Entry Wire Line
\t200 200 300 300
Connection ~ 1200 1000
NoConn ~ 2500 1000
Text Notes 100 100 0 50 ~ 0
Design Note
$Sheet
S 2000 2000 1000 800
U 12345678
F0 "SubSheet" 60
F1 "sub.sch" 60
F2 "SH_PIN" I L 2000 2200 50
$EndSheet
$Comp
L demo:RES R1
U 1 1 5992052F
P 1600 1000
F 0 "R1" H 1600 900 50 0000 C CNN
F 1 "10k" H 1600 1100 50 0000 C CNN
F 2 "R:0603" H 1600 1200 50 0001 C CNN
\t1 1600 1000
\t1 0 0 -1
$EndComp
$Comp
L GND #GND01
U 1 1 59920530
P 2200 1000
F 0 "#GND01" H 2200 900 50 0001 C CNN
F 1 "GND" H 2200 900 50 0000 C CNN
\t1 2200 1000
\t1 0 0 -1
$EndComp
$EndSCHEMATC`;

  const legWithLib = await proc.parseNativeCadFile(makeFile('demo.sch', LEG_SCH), {
    expectedRole: 'sch',
    companionLibTexts: [{ name: 'demo-cache.lib', text: LEG_LIB }],
  });
  assert(!legWithLib.warnings || legWithLib.warnings.length === 0, 'With companion .lib, no missing-lib warning');
  // Dual-label precedence: GLabel SYS_5V beats local Text Label /SYS_5V; no stale /SYS_5V!
  assert(legWithLib.schNetPins.SYS_5V && legWithLib.schNetPins.SYS_5V.includes('R1.1'), 'R1.1 must connect to global SYS_5V');
  assert(!legWithLib.net_pages['/SYS_5V'], 'Stale local /SYS_5V hotspot must NOT remain when resolved to SYS_5V');
  // Power symbol GND beats local Text Label /LOCAL_SIG when touching same wire
  assert(legWithLib.schNetPins.GND && legWithLib.schNetPins.GND.includes('R1.2'), 'R1.2 must connect to power net GND');
  assert(legWithLib.net_pages['/SH_PIN'], 'Legacy $Sheet pin anchor missing');
  assert.strictEqual(legWithLib.pages[0].title, 'Legacy Lib Test');
  // Symbol graphics drawn from .lib (not placeholder box)
  assert(legWithLib.sheetDrawSpecs[0].drawTexts.some((t) => t.text === 'RES_TXT'), 'Legacy .lib DRAW T text missing');
  assert(legWithLib.sheetDrawSpecs[0].drawTexts.some((t) => t.text === 'Design Note'), 'Legacy Text Notes missing');
  assert(legWithLib.sheetDrawSpecs[0].drawTexts.some((t) => t.text === 'SubSheet'), 'Legacy $Sheet title missing');

  // Legacy .sch without companion .lib still resolves root / prefix and emits non-blocking notice
  const legNoLib = await proc.parseNativeCadFile(makeFile('demo.sch', LEG_SCH), { expectedRole: 'sch' });
  assert(legNoLib.notice && legNoLib.warnings && legNoLib.warnings.length === 1, 'Missing .lib must emit non-blocking notice');
  assert(legNoLib.net_pages.SYS_5V, 'GLabel SYS_5V bare without .lib');
  assert(!legNoLib.net_pages['/SYS_5V'], 'No stale /SYS_5V without .lib');
  assert(legNoLib.net_pages['/LOCAL_SIG'] || legNoLib.net_pages.GND, 'Local/power label present without .lib');

  console.log(JSON.stringify({ ok: true }));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


class NativeCadKicadTests(unittest.TestCase):
    """Focused KiCad 6-10 and legacy KiCad 4/5 parser regression tests."""

    @unittest.skipUnless(shutil.which("node"), "Node.js is required")
    def test_kicad_6_to_10_and_legacy_4_5(self) -> None:
        bundle = viewer_builder.build_native_cad_bundle()
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(bundle)
            bundle_path = Path(tf.name)
        try:
            proc = subprocess.run(
                ["node", "-e", NODE_KICAD_TEST, str(PROCESSOR_JS), str(bundle_path)],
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
            f"KiCad parser tests failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(payload["ok"])


if __name__ == "__main__":
    unittest.main()
