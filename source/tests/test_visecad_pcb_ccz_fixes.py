"""Regression tests for VisECAD PCB .ccz parsing fixes:
1. Standalone and component-embedded NPTH mounting holes (insertType=14 / 13)
2. Skipping duplicate unfilled void outlines and zero-width closed plane outlines
3. Expanding Multi-Via Objects (MVO, insertType=41)
4. Applying aperture xOffset/yOffset and rendering shape=7 donut rings
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _require_node() -> str:
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    return node


SAMPLE_CCZ_XML = """<?xml version="1.0" encoding="UTF-8"?>
<CCDoc version="7.1">
  <Keywords>
    <Keyword index="0" CCKeyword="NETNAME"/>
  </Keywords>
  <Layers>
    <Layer num="1" name="SOLDERMASK_TOP" layerType="13" mirror="25"/>
    <Layer num="2" name="SIGNAL_1" layerType="1" electricStackup="1" mirror="23"/>
    <Layer num="3" name="PadLayer_SIGNAL_1" layerType="6" electricStackup="1" mirror="24"/>
    <Layer num="5" name="GND_2" layerType="3" electricStackup="2" mirror="20"/>
    <Layer num="23" name="SIGNAL_8" layerType="2" electricStackup="8" mirror="2"/>
    <Layer num="24" name="PadLayer_SIGNAL_8" layerType="7" electricStackup="8" mirror="3"/>
    <Layer num="25" name="SOLDERMASK_BOT" layerType="14" mirror="1"/>
    <Layer num="30" name="BOARD_OUTLINE" layerType="28"/>
    <Layer num="55" name="DRILLHOLE" layerType="24"/>
    <Layer num="56" name="SOLDERPASTE_TOP" layerType="11" mirror="57"/>
    <Layer num="57" name="SOLDERPASTE_BOT" layerType="12" mirror="56"/>
    <Layer num="59" name="SOLDER_MASK_BASIC_1" layerType="60"/>
    <Layer num="60" name="SOLDER_MASK_BASIC_2" layerType="60"/>
  </Layers>
  <WidthTable>
    <Width index="0" geomNum="1"/>
    <Width index="1" geomNum="2"/>
    <Width index="2" geomNum="3"/>
  </WidthTable>
  <Geometries>
    <Geometry num="1" name="Small Width" geomType="0" shape="1" sizeA="0.001"/>
    <Geometry num="2" name="Zero Width" geomType="0" shape="1" sizeA="0"/>
    <Geometry num="3" name="Trace 0.2" geomType="0" shape="1" sizeA="0.2"/>
    <Geometry num="10" name="AP Round 4.0" geomType="0" shape="1" sizeA="4"/>
    <Geometry num="11" name="AP Donut 5.3/3.5 Off 0,-2.2" geomType="0" shape="7" sizeA="5.3" sizeB="3.5" xOffset="0" yOffset="-2.2"/>
    <Geometry num="12" name="AP Round 0.5" geomType="0" shape="1" sizeA="0.5"/>
    <Geometry num="13" name="AP Custom Shape" geomType="0" shape="6" sizeA="43"/>
    <Geometry num="14" name="AP Fid 1.0" geomType="0" shape="1" sizeA="1.0"/>
    <Geometry num="15" name="AP Fid Mask 2.0" geomType="0" shape="2" sizeA="2.0"/>
    <Geometry num="20" name=".HOLE_3.4" geomType="20" toolSize="3.4" plated="0"/>
    <Geometry num="21" name=".HOLE_3.0" geomType="20" toolSize="3.0" plated="0"/>
    <Geometry num="22" name=".VIA_0.2" geomType="20" toolSize="0.2" plated="1"/>
    <Geometry num="30" name="npth_h3.40" geomType="11">
      <Datas>
        <Insert layer="1" insertType="0" geomNum="10"/>
        <Insert layer="25" insertType="0" geomNum="10"/>
        <Insert layer="55" insertType="13" geomNum="20"/>
      </Datas>
    </Geometry>
    <Geometry num="31" name="mh3.00" geomType="11">
      <Datas>
        <Insert layer="55" insertType="13" geomNum="21"/>
      </Datas>
    </Geometry>
    <Geometry num="32" name="pad_donut" geomType="4">
      <Datas>
        <Insert layer="3" insertType="0" geomNum="11"/>
      </Datas>
    </Geometry>
    <Geometry num="33" name="via_std" geomType="4">
      <Datas>
        <Insert layer="3" insertType="0" geomNum="12"/>
        <Insert layer="55" insertType="13" geomNum="22"/>
      </Datas>
    </Geometry>
    <Geometry num="40" name="J454_fp" geomType="5">
      <Datas>
        <Insert insertType="2" refName="1" geomNum="32" x="0" y="2.2" angle="0" mirror="0"/>
        <Insert insertType="2" refName="2" geomNum="45" x="5" y="0" angle="0" mirror="0"/>
        <Insert insertType="14" refName="Rnd 3.0 Non-Plated" geomNum="31" x="0" y="0" angle="0" mirror="0"/>
        <PolyStruct layer="59">
          <Poly widthIndex="1" closed="1" filled="1">
            <Pnt x="-2" y="-2"/>
            <Pnt x="2" y="-2"/>
            <Pnt x="2" y="2"/>
            <Pnt x="-2" y="2"/>
          </Poly>
        </PolyStruct>
      </Datas>
    </Geometry>
    <Geometry num="41" name="MVO_0" geomType="36">
      <Datas>
        <PolyStruct layer="2">
          <Poly widthIndex="2">
            <Pnt x="0" y="0"/>
            <Pnt x="1" y="0"/>
          </Poly>
        </PolyStruct>
        <Insert insertType="1" geomNum="33" x="1" y="0" angle="0" mirror="0">
          <Attrib key="0" val="GND"/>
        </Insert>
      </Datas>
    </Geometry>
    <Geometry num="42" name="vendor_id_neg" geomType="6">
      <Datas>
        <Insert insertType="14" refName="mh1.00" geomNum="31" x="0" y="2.54" angle="0" mirror="0"/>
      </Datas>
    </Geometry>
    <Geometry num="42" name="vendor_id_neg" geomType="6">
      <Datas>
        <Insert insertType="14" refName="mh1.00" geomNum="31" x="0" y="2.54" angle="0" mirror="0"/>
        <Insert insertType="7" refName="psm_fig_GU" geomNum="44" x="0" y="-2.54" angle="0" mirror="0"/>
      </Datas>
    </Geometry>
    <Geometry num="43" name="SHAPE_CUSTOM" geomType="2">
      <Datas>
        <PolyStruct layer="0">
          <Poly widthIndex="1" closed="1" filled="1">
            <Pnt x="-1" y="-1"/>
            <Pnt x="1" y="-1"/>
            <Pnt x="1" y="0"/>
            <Pnt x="0" y="0"/>
            <Pnt x="0" y="1"/>
            <Pnt x="-1" y="1"/>
          </Poly>
        </PolyStruct>
      </Datas>
    </Geometry>
    <Geometry num="44" name="psm_fig_GU" geomType="10">
      <Datas>
        <Insert layer="3" insertType="0" geomNum="14"/>
        <Insert layer="1" insertType="0" geomNum="15"/>
      </Datas>
    </Geometry>
    <Geometry num="45" name="pad_custom" geomType="4">
      <Datas>
        <Insert layer="56" insertType="0" geomNum="13"/>
      </Datas>
    </Geometry>
    <Geometry num="100" name="BOARD" geomType="1">
      <Datas>
        <PolyStruct layer="30">
          <Poly widthIndex="1" closed="1">
            <Pnt x="0" y="0"/>
            <Pnt x="100" y="0"/>
            <Pnt x="100" y="80"/>
            <Pnt x="0" y="80"/>
          </Poly>
        </PolyStruct>
        <!-- Filled plane with void cutout -->
        <PolyStruct layer="5">
          <Attrib key="0" val="GND"/>
          <Poly widthIndex="1" closed="1" filled="1">
            <Pnt x="10" y="10"/>
            <Pnt x="90" y="10"/>
            <Pnt x="90" y="70"/>
            <Pnt x="10" y="70"/>
          </Poly>
          <Poly widthIndex="1" closed="1" filled="1" void="1">
            <Pnt x="20" y="20"/>
            <Pnt x="30" y="20"/>
            <Pnt x="30" y="30"/>
            <Pnt x="20" y="30"/>
          </Poly>
        </PolyStruct>
        <!-- Duplicate zero-width outline copy (must NOT emit solid orphan void or 0.1mm stroke) -->
        <PolyStruct layer="5">
          <Attrib key="0" val="GND"/>
          <Poly widthIndex="1" closed="1">
            <Pnt x="10" y="10"/>
            <Pnt x="90" y="10"/>
            <Pnt x="90" y="70"/>
            <Pnt x="10" y="70"/>
          </Poly>
          <Poly widthIndex="1" closed="1" void="1">
            <Pnt x="20" y="20"/>
            <Pnt x="30" y="20"/>
            <Pnt x="30" y="30"/>
            <Pnt x="20" y="30"/>
          </Poly>
        </PolyStruct>
        <!-- Standalone NPTH mounting hole -->
        <Insert insertType="14" refName="Rnd 3.4 Non-Plated" geomNum="30" x="5" y="5" angle="0" mirror="0"/>
        <!-- Component with offset donut pad + embedded NPTH mounting hole -->
        <Insert insertType="3" refName="J454" geomNum="40" x="55.6" y="25.05" angle="0" mirror="0"/>
        <!-- MVO fanout trace + via -->
        <Insert insertType="41" geomNum="41" x="20" y="40" angle="0" mirror="0"/>
        <!-- Fixture / vendor-id mechanical insert with embedded NPTH hole (rotated 180 deg) -->
        <Insert insertType="4" geomNum="42" x="89.155" y="7.5" angle="3.14159265" mirror="0"/>
        <!-- SOLDERMASK_TOP exposed copper text -->
        <Text layer="1" text="CAM 0-5" x="40.96" y="-0.23" height="1" width="1" angle="0" mirror="0" penWidthIndex="2" textAlignment="0" lineAlignment="2"/>
      </Datas>
    </Geometry>
  </Geometries>
  <Files>
    <File name="TEST_PCB" geomNum="100" geomType="1"/>
  </Files>
</CCDoc>
"""


class VisEcadPcbCczFixesTests(unittest.TestCase):
    def test_ccz_mounting_holes_voids_mvo_and_offset_donut(self) -> None:
        node = _require_node()
        driver = textwrap.dedent(
            """
            const fs = require('fs');
            const xmlText = fs.readFileSync(process.argv[2], 'utf8');
            const procCode = fs.readFileSync(process.argv[3], 'utf8');

            // Minimal XML DOMParser supporting tags/attributes/querySelector(':scope > ...')
            function parseXml(src) {
              const stack = [];
              const root = { tagName: '#doc', attrs: {}, children: [], firstElementChild: null, nextElementSibling: null };
              stack.push(root);
              const re = /<!--[\s\S]*?-->|<\?[\s\S]*?\?>|<\/([A-Za-z0-9_:-]+)\s*>|<([A-Za-z0-9_:-]+)((?:\s+[A-Za-z0-9_:-]+="[^"]*")*)\s*(\/?)>/g;
              let m;
              while ((m = re.exec(src))) {
                if (m[1]) {
                  stack.pop();
                } else if (m[2]) {
                  const attrs = {};
                  const attrRe = /([A-Za-z0-9_:-]+)="([^"]*)"/g;
                  let am;
                  while ((am = attrRe.exec(m[3]))) attrs[am[1]] = am[2];
                  const el = {
                    tagName: m[2],
                    attrs,
                    children: [],
                    firstElementChild: null,
                    nextElementSibling: null,
                    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
                    querySelector(sel) {
                      const parts = sel.replace(/^:scope\\s*>\\s*/, '').split(/\\s*>\\s*/).map(s => s.trim()).filter(Boolean);
                      const matchPath = (node, idx) => {
                        for (const ch of node.children) {
                          if (ch.tagName === parts[idx]) {
                            if (idx === parts.length - 1) return ch;
                            const found = matchPath(ch, idx + 1);
                            if (found) return found;
                          }
                        }
                        return null;
                      };
                      return matchPath(this, 0);
                    },
                    getElementsByTagName(name) {
                      const out = [];
                      const walk = (n) => { for (const ch of n.children) { if (ch.tagName === name) out.push(ch); walk(ch); } };
                      walk(this);
                      return out;
                    },
                  };
                  const parent = stack[stack.length - 1];
                  if (parent.children.length) parent.children[parent.children.length - 1].nextElementSibling = el;
                  else parent.firstElementChild = el;
                  parent.children.push(el);
                  if (!m[4]) stack.push(el);
                }
              }
              return {
                documentElement: root.firstElementChild,
                querySelector() { return null; },
              };
            }

            globalThis.DOMParser = class DOMParser {
              parseFromString(s) { return parseXml(s); }
            };

            new Function(procCode)();
            const proc = globalThis.__XPROBE_PROCESSOR__;
            // Load native_cad stroke font helper if present
            const ncPath = process.argv[4];
            if (ncPath && fs.existsSync(ncPath)) {
              new Function(fs.readFileSync(ncPath, 'utf8'))();
            }

            (async () => {
              const bytes = Buffer.from(xmlText, 'utf8');
              const ds = await proc.processDesignFilesOffline({
                pcbCcz: {
                  name: 'TEST_PCB.ccz',
                  size: bytes.length,
                  async arrayBuffer() { return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength); },
                  async text() { return xmlText; },
                },
              });
              console.log(JSON.stringify(ds.pcb));
            })().catch(e => { console.error(e); process.exit(1); });
            """
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            xml_path = tmp / "sample.xml"
            driver_path = tmp / "driver.js"
            xml_path.write_text(SAMPLE_CCZ_XML, encoding="utf-8")
            driver_path.write_text(driver, encoding="utf-8")
            native_cad_js = REPO_ROOT / "viewer" / "vendor" / "native_cad.js"
            proc = subprocess.run(
                [node, str(driver_path), str(xml_path), str(PROCESSOR_JS), str(native_cad_js)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
            pcb = json.loads(proc.stdout.strip().splitlines()[-1])

        layers = {l["name"]: l for l in pcb["layers"]}

        # 1. Drill holes: standalone 3.4mm + component-embedded 3.0mm + fixture-embedded 3.0mm + MVO 0.2mm via
        drills = layers["DRILLHOLE"]["pads"]
        self.assertEqual(len(drills), 4, f"Expected 4 drills, got {drills}")
        by_size = sorted((round(d[3], 2), round(d[0], 2), round(d[1], 2)) for d in drills)
        self.assertEqual(by_size, [(0.2, 21.0, 40.0), (3.0, 55.6, 25.05), (3.0, 89.16, 4.96), (3.4, 5.0, 5.0)])

        # 2. Solder mask openings: standalone NPTH (p[7]=1), fiducial insertType=7 (2.0mm sq), and SOLDER_MASK_BASIC_1 component poly
        smt_pads = layers["SOLDERMASK_TOP"]["pads"]
        self.assertTrue(any(round(p[0], 2) == 5.0 and round(p[1], 2) == 5.0 and round(p[3], 2) == 4.0 and p[7] == 1 for p in smt_pads))
        self.assertTrue(any(round(p[0], 2) == 89.16 and round(p[1], 2) == 10.04 and round(p[3], 2) == 2.0 and p[2] == 1 for p in smt_pads))
        self.assertEqual(len(layers["SOLDERMASK_TOP"]["polys"]), 1, "Expected SOLDER_MASK_BASIC_1 poly aliased into SOLDERMASK_TOP")

        # 2b. Custom polygon aperture (shape=6) expanded as real filled poly on SOLDERPASTE_TOP (not a bbox rect pad)
        spt = layers["SOLDERPASTE_TOP"]
        self.assertEqual(len(spt["polys"]), 1, f"Expected shape=6 custom polygon on SOLDERPASTE_TOP, got {spt}")
        self.assertEqual(len(spt["pads"]), 0)
        self.assertEqual(len(spt["polys"][0]["c"][0]["pts"]), 7)  # 6 vertices + closing point

        # 2c. Fiducial insertType=7 copper pad emitted on SIGNAL_1
        sig1_pads = layers["SIGNAL_1"]["pads"]
        self.assertTrue(any(round(p[0], 2) == 89.16 and round(p[1], 2) == 10.04 and round(p[3], 2) == 1.0 for p in sig1_pads))

        # 2d. Verify <Text> renders vector stroke lines when native_cad stroke font is available
        self.assertGreater(len(layers["SOLDERMASK_TOP"]["lines"]), 0, "Expected stroke text lines on SOLDERMASK_TOP")

        # 3. Duplicate unfilled void outline & zero-width closed plane outline skipped on GND_2
        gnd2 = layers["GND_2"]
        self.assertEqual(len(gnd2["polys"]), 1, f"Expected exactly 1 filled plane poly, got {gnd2['polys']}")
        self.assertEqual([c["i"] for c in gnd2["polys"][0]["c"]], [1, 0])
        self.assertEqual(len(gnd2["lines"]), 0, f"Zero-width duplicate outlines must not become stroke lines: {gnd2['lines']}")

        # 4. MVO fanout trace expanded on SIGNAL_1
        sig1 = layers["SIGNAL_1"]
        self.assertEqual(sig1["lines"], [[20.0, 40.0, 21.0, 40.0, 0.2, 0]])

        # 5. Offset donut pad (shape=7, yOffset=-2.2) centered at (55.6, 25.05) as native st=3 ring pad
        ring_pads = [p for p in sig1["pads"] if p[2] == 3]
        self.assertEqual(len(ring_pads), 1, f"Expected st=3 donut pad on SIGNAL_1, got {sig1['pads']}")
        rp = ring_pads[0]
        self.assertAlmostEqual(rp[0], 55.6, places=2)
        self.assertAlmostEqual(rp[1], 25.05, places=2)
        self.assertAlmostEqual(rp[3], 5.3, places=2)
        self.assertAlmostEqual(rp[4], 3.5, places=2)

    def test_aux_mask_precedence_drill_spans_winding_and_helper_strokes(self) -> None:
        node = _require_node()
        xml = textwrap.dedent(
            """\
            <?xml version="1.0" encoding="UTF-8"?>
            <CCDoc version="7.1">
              <Keywords><Keyword index="0" CCKeyword="NETNAME"/></Keywords>
              <Layers>
                <Layer num="1" name="SOLDERMASK_TOP" layerType="13" mirror="25"/>
                <Layer num="2" name="SIGNAL_1" layerType="1" electricStackup="1" mirror="23"/>
                <Layer num="3" name="PadLayer_SIGNAL_1" layerType="6" electricStackup="1" mirror="24"/>
                <Layer num="5" name="GND_2" layerType="3" electricStackup="2" mirror="20"/>
                <Layer num="6" name="PadLayer_GND_2" layerType="8" electricStackup="2" mirror="21"/>
                <Layer num="20" name="GND_3" layerType="3" electricStackup="3" mirror="5"/>
                <Layer num="21" name="PadLayer_GND_3" layerType="8" electricStackup="3" mirror="6"/>
                <Layer num="23" name="SIGNAL_4" layerType="2" electricStackup="4" mirror="2"/>
                <Layer num="24" name="PadLayer_SIGNAL_4" layerType="7" electricStackup="4" mirror="3"/>
                <Layer num="25" name="SOLDERMASK_BOT" layerType="14" mirror="1"/>
                <Layer num="41" name="SOLDERMASK_BOT" layerType="60"/>
                <Layer num="42" name="SOLDERMASK_TOP" layerType="60"/>
                <Layer num="55" name="DRILLHOLE" layerType="24"/>
                <Layer num="56" name="SOLDERPASTE_TOP" layerType="11" mirror="57"/>
                <Layer num="57" name="SOLDERPASTE_BOT" layerType="12" mirror="56"/>
                <Layer num="59" name="SOLDER_MASK_BASIC_1" layerType="60"/>
                <Layer num="60" name="SOLDER_MASK_BASIC_2" layerType="60"/>
              </Layers>
              <WidthTable>
                <Width index="0" geomNum="1"/>
                <Width index="1" geomNum="2"/>
              </WidthTable>
              <Geometries>
                <Geometry num="1" geomType="0" shape="1" sizeA="0"/>
                <Geometry num="2" geomType="0" shape="1" sizeA="0.2"/>
                <Geometry num="10" geomType="0" shape="1" sizeA="0.5"/>
                <Geometry num="11" geomType="0" shape="6" sizeA="40"/>
                <Geometry num="12" geomType="0" shape="2" sizeA="1.2"/>
                <Geometry num="20" geomType="20" toolSize="0.1" plated="1"/>
                <Geometry num="21" geomType="20" toolSize="0.2" plated="1"/>
                <Geometry num="30" name="via_1_2" geomType="4">
                  <Datas>
                    <Insert layer="3" insertType="0" geomNum="10"/>
                    <Insert layer="6" insertType="0" geomNum="10"/>
                    <Insert layer="55" insertType="13" geomNum="20"/>
                  </Datas>
                </Geometry>
                <Geometry num="31" name="via_2_3" geomType="4">
                  <Datas>
                    <Insert layer="6" insertType="0" geomNum="10"/>
                    <Insert layer="21" insertType="0" geomNum="10"/>
                    <Insert layer="55" insertType="13" geomNum="20"/>
                  </Datas>
                </Geometry>
                <Geometry num="32" name="via_thru" geomType="4">
                  <Datas>
                    <Insert layer="3" insertType="0" geomNum="10"/>
                    <Insert layer="6" insertType="0" geomNum="10"/>
                    <Insert layer="21" insertType="0" geomNum="10"/>
                    <Insert layer="24" insertType="0" geomNum="10"/>
                    <Insert layer="55" insertType="13" geomNum="21"/>
                  </Datas>
                </Geometry>
                <Geometry num="33" name="pad_cross_mask" geomType="4">
                  <Datas>
                    <Insert layer="3" insertType="0" geomNum="10"/>
                    <Insert layer="56" insertType="0" geomNum="11"/>
                    <Insert layer="60" insertType="0" geomNum="12"/>
                  </Datas>
                </Geometry>
                <Geometry num="40" name="cust_with_helper" geomType="6">
                  <Datas>
                    <PolyStruct layer="0">
                      <Poly widthIndex="0"><Pnt x="0" y="0"/><Pnt x="0" y="0.2"/></Poly>
                      <Poly widthIndex="0" closed="1" filled="1">
                        <Pnt x="-0.5" y="0.5"/><Pnt x="0.5" y="0.5"/><Pnt x="0.5" y="-0.5"/><Pnt x="-0.5" y="-0.5"/>
                      </Poly>
                    </PolyStruct>
                  </Datas>
                </Geometry>
                <Geometry num="50" name="C1_fp" geomType="5">
                  <Datas>
                    <Insert insertType="2" refName="1" geomNum="33" x="0" y="0" angle="0" mirror="0"/>
                    <PolyStruct layer="59">
                      <Poly widthIndex="0" closed="1" filled="1">
                        <Pnt x="-1" y="1"/><Pnt x="1" y="1"/><Pnt x="1" y="-1"/><Pnt x="-1" y="-1"/>
                      </Poly>
                    </PolyStruct>
                  </Datas>
                </Geometry>
                <Geometry num="100" name="BOARD" geomType="1">
                  <Datas>
                    <Insert insertType="1" geomNum="30" x="5" y="5" angle="0" mirror="0"/>
                    <Insert insertType="1" geomNum="31" x="10" y="5" angle="0" mirror="0"/>
                    <Insert insertType="1" geomNum="32" x="15" y="5" angle="0" mirror="0"/>
                    <Insert insertType="3" refName="C1" geomNum="50" x="20" y="10" angle="0" mirror="0" placeBottom="0"/>
                    <PolyStruct layer="42">
                      <Poly widthIndex="0" closed="1" filled="1">
                        <Pnt x="2" y="4"/><Pnt x="4" y="4"/><Pnt x="4" y="2"/><Pnt x="2" y="2"/>
                      </Poly>
                    </PolyStruct>
                    <PolyStruct layer="41">
                      <Poly widthIndex="0" closed="1" filled="1">
                        <Pnt x="2" y="2"/><Pnt x="4" y="2"/><Pnt x="4" y="4"/><Pnt x="2" y="4"/>
                      </Poly>
                    </PolyStruct>
                  </Datas>
                </Geometry>
              </Geometries>
              <Files><File name="SPAN_TEST" geomNum="100" geomType="1"/></Files>
            </CCDoc>
            """
        )
        driver = textwrap.dedent(
            """\
            const fs = require('fs');
            const xmlText = fs.readFileSync(process.argv[2], 'utf8');
            const procCode = fs.readFileSync(process.argv[3], 'utf8');
            globalThis.window = globalThis;
            globalThis.self = globalThis;
            function parseXml(str) {
              const stack = [{ tagName: '__ROOT__', attrs: {}, children: [], firstElementChild: null, nextElementSibling: null }];
              const tagRe = /<(\\/?)([A-Za-z0-9_:.-]+)([^>]*?)(\\/?)>/g;
              const attrRe = /([A-Za-z0-9_:.-]+)="([^"]*)"/g;
              let m;
              while ((m = tagRe.exec(str))) {
                const raw = str.slice(m.index, m.index + m[0].length);
                if (raw.startsWith('<?') || raw.startsWith('<!--')) continue;
                if (m[1]) { if (stack.length > 1) stack.pop(); }
                else {
                  const attrs = {};
                  let am;
                  attrRe.lastIndex = 0;
                  while ((am = attrRe.exec(m[3]))) attrs[am[1]] = am[2];
                  const el = {
                    tagName: m[2], attrs, children: [], firstElementChild: null, nextElementSibling: null,
                    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; },
                    querySelector(sel) {
                      const parts = sel.replace(/^:scope\s*>\s*/, '').split(/\s*>\s*/);
                      if (parts.length === 1 && sel.startsWith(':scope >')) return this.children.find(c => c.tagName === parts[0]) || null;
                      const matchPath = (node, idx) => {
                        for (const ch of node.children) {
                          if (ch.tagName === parts[idx]) {
                            if (idx === parts.length - 1) return ch;
                            const found = matchPath(ch, idx + 1);
                            if (found) return found;
                          }
                        }
                        return null;
                      };
                      return matchPath(this, 0);
                    },
                    getElementsByTagName(name) {
                      const out = [];
                      const walk = (n) => { for (const ch of n.children) { if (ch.tagName === name) out.push(ch); walk(ch); } };
                      walk(this);
                      return out;
                    },
                  };
                  const parent = stack[stack.length - 1];
                  if (parent.children.length) parent.children[parent.children.length - 1].nextElementSibling = el;
                  else parent.firstElementChild = el;
                  parent.children.push(el);
                  if (!m[4]) stack.push(el);
                }
              }
              return { documentElement: root = stack[0].firstElementChild, querySelector() { return null; } };
            }
            globalThis.DOMParser = class DOMParser { parseFromString(s) { return parseXml(s); } };
            new Function(procCode)();
            const proc = globalThis.__XPROBE_PROCESSOR__;
            (async () => {
              const bytes = Buffer.from(xmlText, 'utf8');
              const ds = await proc.processDesignFilesOffline({
                pcbCcz: {
                  name: 'SPAN_TEST.ccz',
                  size: bytes.length,
                  async arrayBuffer() { return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength); },
                  async text() { return xmlText; },
                },
              });
              console.log(JSON.stringify(ds.pcb));
            })().catch(e => { console.error(e); process.exit(1); });
            """
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            xml_path = tmp / "span.xml"
            driver_path = tmp / "driver.js"
            xml_path.write_text(xml, encoding="utf-8")
            driver_path.write_text(driver, encoding="utf-8")
            proc = subprocess.run(
                [node, str(driver_path), str(xml_path), str(PROCESSOR_JS)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
            pcb = json.loads(proc.stdout.strip().splitlines()[-1])

        layers = {l["name"]: l for l in pcb["layers"]}

        # 1. Dedicated layerType=60 SOLDERMASK_TOP/BOT suppress SOLDER_MASK_BASIC_1/2
        self.assertEqual(len(layers["SOLDERMASK_TOP"]["polys"]), 1, "SOLDER_MASK_BASIC_1 must not leak when layer 42 exists")
        self.assertEqual(len(layers["SOLDERMASK_BOT"]["pads"]), 0, "SOLDER_MASK_BASIC_2 pad must not leak onto bot mask")
        self.assertEqual(len(layers["SOLDERMASK_BOT"]["polys"]), 1)

        # 2. All outer contours are normalized to positive signed area (CCW)
        def signed_area2(pts):
            return sum(pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1] for i in range(len(pts) - 1))

        self.assertGreater(signed_area2(layers["SOLDERMASK_TOP"]["polys"][0]["c"][0]["pts"]), 0)
        self.assertGreater(signed_area2(layers["SOLDERMASK_BOT"]["polys"][0]["c"][0]["pts"]), 0)
        self.assertGreater(signed_area2(layers["SOLDERPASTE_TOP"]["polys"][0]["c"][0]["pts"]), 0)

        # 3. Unfilled zero-width helper stroke inside shape=6 custom aperture is skipped
        self.assertEqual(len(layers["SOLDERPASTE_TOP"]["lines"]), 0)
        self.assertEqual(len(layers["SOLDERPASTE_TOP"]["polys"]), 1)

        # 4. Blind/buried vias split into separate span-aware drill layers
        drill_layers = [l for l in pcb["layers"] if l["group"] == "drill"]
        spans = sorted((l["start_layer"], l["end_layer"], len(l["pads"])) for l in drill_layers)
        self.assertEqual(
            spans,
            [
                ("GND_2", "GND_3", 1),
                ("SIGNAL_1", "GND_2", 1),
                ("SIGNAL_1", "SIGNAL_4", 1),
            ],
        )


if __name__ == "__main__":
    unittest.main()
