"""Synthetic unit tests for Autodesk EAGLE / Fusion XML (.sch, .brd) parser upgrades."""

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


NODE_TEST_SCRIPT = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const processorCode = fs.readFileSync(process.argv[1], 'utf8');
const nativeCadCode = fs.readFileSync(process.argv[2], 'utf8');

function makeFile(name, content) {
  const buf = Buffer.from(String(content), 'utf8');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    size: ab.byteLength,
    arrayBuffer: async () => ab.slice(0),
    text: async () => Buffer.from(ab).toString('utf8'),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s || 0, e === undefined ? ab.byteLength : e) }),
  };
}

function loadProcessor() {
  const sb = {
    console, TextDecoder, TextEncoder, URL, Uint8Array, Int32Array, Float32Array, Float64Array,
    ArrayBuffer, DataView, Map, Set, WeakMap, Promise, Math, Date, JSON, Number, String, Boolean,
    Array, Object, RegExp, Error, TypeError, RangeError, parseInt, parseFloat, isNaN, isFinite,
    setTimeout, clearTimeout,
  };
  sb.globalThis = sb; sb.window = sb; sb.self = sb;
  vm.createContext(sb);
  vm.runInContext(processorCode, sb, { filename: 'processor.js' });
  vm.runInContext(nativeCadCode, sb, { filename: 'native_cad.js' });
  return sb.__XPROBE_PROCESSOR__;
}

(async () => {
  const proc = loadProcessor();

  // 1. Full EAGLE PCB layer stack + DRC stop/cream + NPTH + mirrored layer flip + L46 milling + ignored >=200/37..43
  const FULL_STACK_BRD = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2">
<drawing>
  <layers>
    <layer number="1" name="Top" active="yes"/>
    <layer number="2" name="VDD" active="yes"/>
    <layer number="15" name="DigitalGND" active="yes"/>
    <layer number="16" name="Bottom" active="yes"/>
    <layer number="20" name="Dimension" active="yes"/>
    <layer number="21" name="tPlace" active="yes"/>
    <layer number="22" name="bPlace" active="yes"/>
    <layer number="25" name="tNames" active="yes"/>
    <layer number="26" name="bNames" active="yes"/>
    <layer number="27" name="tValues" active="yes"/>
    <layer number="29" name="tStop" active="yes"/>
    <layer number="31" name="tCream" active="yes"/>
    <layer number="46" name="Milling" active="yes"/>
    <layer number="47" name="Measures" active="yes"/>
    <layer number="49" name="Reference" active="yes"/>
    <layer number="51" name="tDocu" active="yes"/>
  </layers>
  <board>
    <designrules>
      <param name="mdCopperDimension" value="10mil"/>
      <param name="mlMinStopFrame" value="4mil"/>
      <param name="mlMaxStopFrame" value="4mil"/>
      <param name="mvStopFrame" value="1"/>
      <param name="mlViaStopLimit" value="40mil"/>
      <param name="mlMinCreamFrame" value="0mil"/>
      <param name="mlMaxCreamFrame" value="0mil"/>
    </designrules>
    <plain>
      <wire x1="0" y1="0" x2="40" y2="0" width="0" layer="20"/>
      <wire x1="40" y1="0" x2="40" y2="30" width="0" layer="20"/>
      <wire x1="40" y1="30" x2="0" y2="30" width="0" layer="20"/>
      <wire x1="0" y1="30" x2="0" y2="0" width="0" layer="20"/>
      <wire x1="5" y1="5" x2="10" y2="5" width="0.2" layer="46"/>
      <hole x="3" y="3" drill="2.2"/>
      <rectangle x1="1" y1="1" x2="2" y2="2" layer="203"/>
      <text x="20" y="28" size="1.2" layer="21" align="bottom-center">TOP_TXT</text>
      <text x="20" y="2" size="1.2" layer="22" rot="MR0" align="bottom-center">BOT_TXT</text>
    </plain>
    <libraries>
      <library name="demo">
        <packages>
          <package name="PKG_MIX">
            <smd name="1" x="-1" y="0" dx="1.0" dy="0.8" layer="1" rot="R0"/>
            <smd name="2" x="1" y="0" dx="1.0" dy="0.8" layer="1" rot="R90" cream="no" stop="no"/>
            <pad name="3" x="0" y="2" drill="0.8" diameter="1.6"/>
            <hole x="2" y="2" drill="1.0"/>
            <wire x1="-2" y1="-1" x2="2" y2="-1" width="0.12" layer="21"/>
            <wire x1="-2" y1="1" x2="2" y2="1" width="0.1" layer="51"/>
            <wire x1="-2" y1="0" x2="2" y2="0" width="0.1" layer="37"/>
            <wire x1="-2" y1="0.5" x2="2" y2="0.5" width="0.1" layer="205"/>
            <circle x="0" y="0" radius="0.5" width="0" layer="29"/>
            <circle x="0" y="0" radius="1.0" width="0.1" layer="21"/>
            <rectangle x1="-0.5" y1="-0.5" x2="0.5" y2="0.5" rot="R45" layer="51"/>
            <dimension x1="-1" y1="-2" x2="1" y2="-2" x3="0" y3="-4" textsize="0.5" layer="47"/>
            <text x="0" y="3" size="0.8" layer="25">&gt;NAME</text>
            <text x="0" y="-3" size="0.8" layer="27">&gt;VALUE</text>
          </package>
          <package name="TP">
            <smd name="TP" x="0" y="0" dx="1.27" dy="1.27" layer="1" roundness="100" cream="no"/>
          </package>
        </packages>
      </library>
    </libraries>
    <elements>
      <element name="U1" library="demo" package="PKG_MIX" value="VAL1" x="10" y="10" rot="R90"/>
      <element name="U2" library="demo" package="PKG_MIX" value="VAL2" x="25" y="10" rot="MR0"/>
      <element name="TP1" library="demo" package="TP" value="TEST" x="5" y="20" rot="MR0"/>
      <element name="TP2" library="demo" package="TP" value="TEST" x="8" y="20" rot="MR270"/>
    </elements>
    <signals>
      <signal name="GND">
        <contactref element="U1" pad="1"/>
        <contactref element="U2" pad="1"/>
        <via x="15" y="15" extent="1-16" drill="0.4"/>
        <via x="18" y="15" extent="1-16" drill="1.2"/>
        <via x="21" y="15" extent="1-16" drill="0.3" alwaysstop="yes"/>
        <wire x1="10" y1="10" x2="15" y2="15" width="0.25" layer="2"/>
        <wire x1="15" y1="15" x2="20" y2="15" width="0.25" layer="15"/>
        <polygon width="0.2" layer="1" rank="3">
          <vertex x="0" y="0"/><vertex x="40" y="0"/><vertex x="40" y="30"/><vertex x="0" y="30"/>
        </polygon>
        <polygon width="0.2" layer="1" rank="1">
          <vertex x="5" y="5"/><vertex x="15" y="5"/><vertex x="15" y="15"/><vertex x="5" y="15"/>
        </polygon>
      </signal>
      <signal name="SIG">
        <contactref element="TP1" pad="TP"/>
        <wire x1="5" y1="20" x2="10" y2="20" width="0.2" layer="16"/>
      </signal>
    </signals>
  </board>
</drawing>
</eagle>`;

  const res = await proc.parseNativeCadFile(makeFile('full.brd', FULL_STACK_BRD), { expectedRole: 'pcb' });
  const byName = Object.fromEntries(res.pcb.layers.map((l) => [l.name, l]));

  // Copper stack ordering with named inner layers
  const copperNames = res.pcb.layers.filter((l) => l.group === 'copper').map((l) => l.name);
  assert.deepStrictEqual(Array.from(copperNames), ['TOP', 'L2_VDD', 'L15_DigitalGND', 'BOTTOM']);

  // Drills: PTH (2 pads + 3 vias = 5) vs NPTH (1 plain hole + 2 pkg holes = 3)
  assert.strictEqual(byName.DRILL.pads.length, 5, 'Expected 5 PTH drills');
  assert.strictEqual(byName.NPTH.pads.length, 3, 'Expected 3 NPTH drills');
  assert.strictEqual(byName.NPTH.group, 'drill');
  assert.strictEqual(byName.NPTH.type, 'DRILL');

  // Solder mask & paste layers exist with DRC auto openings
  assert(byName.SOLDERMASK_TOP && byName.SOLDERMASK_TOP.group === 'solder_mask');
  assert(byName.SOLDERMASK_BOTTOM && byName.SOLDERMASK_BOTTOM.group === 'solder_mask');
  assert(byName.PASTE_TOP && byName.PASTE_TOP.group === 'solder_paste');
  // Explicit circle (width=0) on tStop emitted as filled poly on top (U1) and flipped to bot (U2)
  assert.strictEqual(byName.SOLDERMASK_TOP.polys.length, 1);
  assert.strictEqual(byName.SOLDERMASK_BOTTOM.polys.length, 1);
  // Auto paste: U1 smd 1 (yes), U1 smd 2 (cream=no skipped), TP1/TP2 (cream=no skipped), U2 smd 1 -> PASTE_BOTTOM
  assert.strictEqual(byName.PASTE_TOP.pads.length, 1);
  assert.strictEqual(byName.PASTE_BOTTOM.pads.length, 1);
  // Auto mask stop frame: 4mil = 0.1016mm per side -> dx=1.0 -> 1.2032
  const u1TopMask = byName.SOLDERMASK_TOP.pads.find((p) => Math.abs(p[3] - 1.2032) < 0.01);
  assert(u1TopMask, 'Expected SMD mask opening inflated by 2*4mil');
  // Auto via stop: drill=1.2 (>40mil=1.016mm) and alwaysstop=yes -> 2 via mask pads per side + 2 pads + 1 smd = 5 on top
  assert.strictEqual(byName.SOLDERMASK_TOP.pads.length, 5);
  assert.strictEqual(byName.SOLDERMASK_BOTTOM.pads.length, 7); // 2 via + 2 pad + U2 smd 1 + TP1 + TP2

  // Fab / Doc / Milling routing and flipped mirrored layers
  assert(byName.FAB_TOP && byName.FAB_TOP.polys.length === 1 && byName.FAB_TOP.lines.length === 1);
  assert(byName.FAB_BOTTOM && byName.FAB_BOTTOM.polys.length === 1 && byName.FAB_BOTTOM.lines.length === 1);
  assert(byName.MILLING && byName.MILLING.lines.length === 1);
  assert(byName.DOCUMENT && byName.DOCUMENT.lines.length === 6); // 2 instances * 3 dimension segs

  // ODB++ CW mirror rotation parity: U1 R90->270, U2 MR0->180, TP1 MR0->180, TP2 MR270->90
  const compByRef = Object.fromEntries(res.pcb.components.map((c) => [c.refdes, c]));
  assert.strictEqual(compByRef.U1.rot, 270);
  assert.strictEqual(compByRef.U2.rot, 180);
  assert.strictEqual(compByRef.TP1.rot, 180);
  assert.strictEqual(compByRef.TP2.rot, 90);

  // Mirrored SMD local rotation: U2 (MR0) has smd 2 at R90 -> mirrored local rot = ((90 - 0) % 360) = 90
  // U1 (R90) has smd 2 at R90 -> (-(90 + 90) % 360 + 360) % 360 = 180
  const u1Smd2 = byName.TOP.pads.find((p) => p[0] === 10 && p[1] === 11);
  const u2Smd2 = byName.BOTTOM.pads.find((p) => p[0] === 24 && p[1] === 10);
  assert.strictEqual(u1Smd2[5], 180, 'U1 R90 smd R90 padCwRot must be 180');
  assert.strictEqual(u2Smd2[5], 90, 'U2 MR0 smd R90 padCwRot must be 90');

  // Pour clipping with mdCopperDimension (0.254mm) & descending rank sort (rank 3 first, rank 1 on top)
  assert.strictEqual(byName.TOP.polys.length, 2);
  const p0Pts = byName.TOP.polys[0].c[0].pts;
  const p1Pts = byName.TOP.polys[1].c[0].pts;
  assert(p0Pts.every(([x, y]) => x >= 0.25 && x <= 39.75 && y >= 0.25 && y <= 29.75), 'Rank-3 pour must inset by mdCopperDimension');
  assert(p0Pts.some(([x]) => x < 1) && p1Pts.every(([x]) => x >= 4.9), 'Rank-3 must be drawn before Rank-1');
  assert(Array.isArray(res.warnings) && res.warnings.length === 1 && /Ratsnest/i.test(res.warnings[0]), 'Missing Ratsnest limit notice');

  // Ignored layers: L203 plain rect, L205 pkg wire, L37 pkg wire, L27 hidden value text
  // U1 (R90 at 10,10): L21 circle (r=1.0, w=0.1) emits 20 segs near (10,10); L37 (y=0->x=10) & L205 (y=0.5->x=9.5) must be skipped.
  const u1SilkCircleSegs = byName.SILKSCREEN_TOP.lines.filter(
    (s) => Math.abs(s[4] - 0.1) < 0.005 && Math.abs(Math.hypot(s[0] - 10, s[1] - 10) - 1.0) < 0.02
  );
  assert.strictEqual(u1SilkCircleSegs.length, 20, 'Only circle (w=0.1) should appear on silk around U1');
  const u1IgnoredSegs = byName.SILKSCREEN_TOP.lines.filter(
    (s) => Math.abs(s[4] - 0.1) < 0.005 && (Math.abs(s[0] - 10) < 0.001 && Math.abs(s[2] - 10) < 0.001 || Math.abs(s[0] - 9.5) < 0.001 && Math.abs(s[2] - 9.5) < 0.001)
  );
  assert.strictEqual(u1IgnoredSegs.length, 0, 'L37 and L205 package wires must be ignored');
  // L203 plain rect at (1,1)-(2,2) must not create any silkscreen poly
  assert.strictEqual(byName.SILKSCREEN_TOP.polys.length, 0, 'L203 plain rect must be ignored');

  // 2. Curved polygon vertex sampling
  const CURVED_POLY_BRD = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2"><drawing><board>
  <plain>
    <wire x1="0" y1="0" x2="20" y2="0" width="0" layer="20"/>
    <wire x1="20" y1="0" x2="20" y2="20" width="0" layer="20"/>
    <wire x1="20" y1="20" x2="0" y2="20" width="0" layer="20"/>
    <wire x1="0" y1="20" x2="0" y2="0" width="0" layer="20"/>
  </plain>
  <libraries></libraries><elements></elements>
  <signals><signal name="GND">
    <polygon width="0.2" layer="1">
      <vertex x="2" y="2"/>
      <vertex x="10" y="2" curve="90"/>
      <vertex x="18" y="10"/>
      <vertex x="2" y="18"/>
    </polygon>
  </signal></signals>
</board></drawing></eagle>`;
  const cpRes = await proc.parseNativeCadFile(makeFile('curved_poly.brd', CURVED_POLY_BRD), { expectedRole: 'pcb' });
  const cpPts = cpRes.pcb.layers.find((l) => l.name === 'TOP').polys[0].c[0].pts;
  assert(cpPts.length >= 10, `Curved polygon vertex must arc-sample, got ${cpPts.length} pts`);

  // 3. Logo overdraw dedup + parallel-hatch thinning
  const hatchWires = [];
  for (let i = 0; i < 600; i++) {
    const y = (i * 0.0027).toFixed(5);
    hatchWires.push(`<wire x1="0" y1="${y}" x2="5" y2="${y}" width="0.024" layer="25"/>`);
    if (i % 5 === 0) {
      // Exact duplicate
      hatchWires.push(`<wire x1="0" y1="${y}" x2="5" y2="${y}" width="0.024" layer="25"/>`);
    }
  }
  const LOGO_BRD = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2"><drawing><board>
  <plain>
    <wire x1="0" y1="0" x2="10" y2="0" width="0" layer="20"/>
    <wire x1="10" y1="0" x2="10" y2="10" width="0" layer="20"/>
    <wire x1="10" y1="10" x2="0" y2="10" width="0" layer="20"/>
    <wire x1="0" y1="10" x2="0" y2="0" width="0" layer="20"/>
  </plain>
  <libraries><library name="logo"><packages><package name="HATCH">${hatchWires.join('')}</package></packages></library></libraries>
  <elements><element name="L1" library="logo" package="HATCH" value="" x="2" y="2" rot="MR0"/></elements>
  <signals></signals>
</board></drawing></eagle>`;
  const logoRes = await proc.parseNativeCadFile(makeFile('logo.brd', LOGO_BRD), { expectedRole: 'pcb' });
  const logoSilkBot = logoRes.pcb.layers.find((l) => l.name === 'SILKSCREEN_BOTTOM');
  assert(logoSilkBot && logoSilkBot.lines.length < 250, `Expected strong logo thinning (<250), got ${logoSilkBot ? logoSilkBot.lines.length : 0}`);
  // Verify first & last scanlines preserved (y=2.0 and y=2 + 599*0.0027=3.6173)
  const ys = logoSilkBot.lines.map((s) => s[1]);
  assert(Math.abs(Math.min(...ys) - 2.0) < 0.001, 'First hatch scanline must be preserved');
  assert(Math.abs(Math.max(...ys) - (2.0 + 599 * 0.0027)) < 0.002, 'Last hatch scanline must be preserved');

  // 4. Multi-frame SCH with L200 bitmap ignored, L97 symbol text (>NAME/REV/DATE), DOCFIELD titling, FRAME7 Revision History
  const MULTI_FRAME_SCH = `<?xml version="1.0" encoding="utf-8"?>
<eagle version="9.6.2"><drawing><schematic>
  <libraries>
    <library name="frames">
      <symbols>
        <symbol name="FRAME_A_L">
          <frame x1="0" y1="0" x2="279.4" y2="215.9" columns="6" rows="5" layer="94" border-bottom="no"/>
        </symbol>
        <symbol name="DOCFIELD">
          <wire x1="0" y1="0" x2="101.6" y2="0" width="0.1" layer="94"/>
          <wire x1="101.6" y1="0" x2="101.6" y2="35.56" width="0.1" layer="94"/>
          <wire x1="101.6" y1="35.56" x2="0" y2="35.56" width="0.1" layer="94"/>
          <wire x1="0" y1="35.56" x2="0" y2="0" width="0.1" layer="94"/>
        </symbol>
        <symbol name="SEEDSTUDIO-SCH-MODLIST">
          <wire x1="0" y1="0" x2="180" y2="0" width="0.15" layer="97"/>
          <text x="2" y="-3" size="1.8" layer="97">REV</text>
          <text x="50" y="-3" size="1.8" layer="97">Description</text>
          <text x="145" y="-3" size="1.8" layer="97">DATE</text>
          <text x="170" y="-3" size="1.8" layer="97">BY</text>
        </symbol>
        <symbol name="RES">
          <wire x1="-2" y1="0" x2="2" y2="0" width="0.25" layer="94"/>
          <text x="0" y="2" size="1.2" layer="95" align="bottom-center">&gt;NAME</text>
          <text x="0" y="-2" size="1.2" layer="96" align="top-center">&gt;VALUE</text>
          <pin name="1" x="-5" y="0" length="short" rot="R0"/>
          <pin name="2" x="5" y="0" length="short" rot="R180"/>
        </symbol>
      </symbols>
      <devicesets>
        <deviceset name="FRAME_A_L">
          <gates>
            <gate name="G$1" symbol="FRAME_A_L" x="0" y="0"/>
            <gate name="G$2" symbol="DOCFIELD" x="173.99" y="3.81"/>
          </gates>
          <devices><device name=""/></devices>
        </deviceset>
        <deviceset name="MODLIST">
          <gates><gate name="G$1" symbol="SEEDSTUDIO-SCH-MODLIST" x="0" y="0"/></gates>
          <devices><device name=""/></devices>
        </deviceset>
        <deviceset name="R">
          <gates><gate name="G$1" symbol="RES" x="0" y="0"/></gates>
          <devices><device name="0402"><connects><connect gate="G$1" pin="1" pad="1"/><connect gate="G$1" pin="2" pad="2"/></connects></device></devices>
        </deviceset>
      </devicesets>
    </library>
  </libraries>
  <parts>
    <part name="FRAME1" library="frames" deviceset="FRAME_A_L" device=""/>
    <part name="FRAME2" library="frames" deviceset="FRAME_A_L" device=""/>
    <part name="FRAME7" library="frames" deviceset="FRAME_A_L" device=""/>
    <part name="U$6" library="frames" deviceset="MODLIST" device=""/>
    <part name="R1" library="frames" deviceset="R" device="0402" value="10k"/>
  </parts>
  <sheets>
    <sheet>
      <plain>
        <rectangle x1="10" y1="10" x2="11" y2="11" layer="200"/>
        <text x="180" y="20" size="2.3" layer="94">Power Supply Signals</text>
        <text x="180" y="10" size="2.2" layer="94">BOARD-NOLOGO</text>
        <text x="260" y="10" size="2.2" layer="94">A2</text>
        <text x="480" y="20" size="2.3" layer="94">Peripheral Connectors</text>
        <text x="480" y="10" size="2.2" layer="94">Prototyped by: Demo Corp</text>
        <text x="40" y="380" size="1.3" layer="97">A2b</text>
      </plain>
      <instances>
        <instance part="FRAME2" gate="G$1" x="300" y="0"/>
        <instance part="FRAME2" gate="G$2" x="473.99" y="3.81"/>
        <instance part="FRAME1" gate="G$1" x="0" y="0"/>
        <instance part="FRAME1" gate="G$2" x="173.99" y="3.81"/>
        <instance part="FRAME7" gate="G$1" x="0" y="250"/>
        <instance part="U$6" gate="G$1" x="40" y="400"/>
        <instance part="R1" gate="G$1" x="50" y="50"/>
      </instances>
      <nets></nets>
    </sheet>
  </sheets>
</schematic></drawing></eagle>`;

  const schRes = await proc.parseNativeCadFile(makeFile('frames.sch', MULTI_FRAME_SCH), { expectedRole: 'sch' });
  assert.strictEqual(schRes.pages.length, 3);
  assert.strictEqual(schRes.pages[0].title, 'FRAME1 — Power Supply Signals');
  assert.strictEqual(schRes.pages[1].title, 'FRAME2 — Peripheral Connectors');
  assert.strictEqual(schRes.pages[2].title, 'FRAME7 — Revision History');

  // Verify L97 MODLIST symbol text headers rendered on FRAME7
  const f7Texts = schRes.sheetDrawSpecs[2].drawTexts.map((t) => t.text);
  for (const hdr of ['REV', 'Description', 'DATE', 'BY', 'A2b']) {
    assert(f7Texts.includes(hdr), `Missing FRAME7 text "${hdr}"`);
  }
  // Verify >NAME / >VALUE substitution on R1
  const f1Texts = schRes.sheetDrawSpecs[0].drawTexts.map((t) => t.text);
  assert(f1Texts.includes('R1') && f1Texts.includes('10k'), 'Symbol >NAME/>VALUE substitution failed');
  // Verify L200 bitmap rect was skipped (no 1x1 filled rect at (10,10))
  const hasL200 = schRes.sheetDrawSpecs[0].drawPolys.some((p) => p.filled && p.pts.length === 4 && p.pts[0][0] === 10 && p.pts[0][1] === 10);
  assert.strictEqual(hasL200, false, 'L200 bitmap rectangle must be ignored');

  console.log(JSON.stringify({ ok: true, logoLines: logoSilkBot.lines.length }));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


class EagleNativeCadTests(unittest.TestCase):
    """Focused tests for EAGLE / Fusion XML .brd and .sch parser contracts."""

    @unittest.skipUnless(shutil.which("node"), "Node.js is required")
    def test_eagle_layer_stack_rotations_logo_thinning_pours_and_frames(self) -> None:
        bundle = viewer_builder.build_native_cad_bundle()
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(bundle)
            bundle_path = Path(tf.name)
        try:
            proc = subprocess.run(
                ["node", "-e", NODE_TEST_SCRIPT, str(PROCESSOR_JS), str(bundle_path)],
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
            f"EAGLE unit test harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(payload["ok"])


if __name__ == "__main__":
    unittest.main()
