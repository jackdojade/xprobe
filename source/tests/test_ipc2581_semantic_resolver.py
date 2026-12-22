"""Tests for the multi-pass semantic resolver in parseIpc2581File."""

from __future__ import annotations

import json
import math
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


def _run_ipc_in_node(cases: dict[str, str]) -> dict:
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
    const res = await proc.parseFabricationFile(makeFile(xml, `${key}.xml`));
    out[key] = {
      pcb: res.pcb,
      odbBom: res.odbBom,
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
    return json.loads(proc.stdout)


def _padstackdef_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="C">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="PAD_VIA"><Circle diameter="0.5"/></EntryStandard>
      <EntryStandard id="ANTIPAD_VIA"><Circle diameter="0.9"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Layer name="L2" layerFunction="PLANE" side="INTERNAL"/>
      <Layer name="L3" layerFunction="SIGNAL" side="INTERNAL"/>
      <Layer name="BOTTOM" layerFunction="CONDUCTOR" side="BOTTOM"/>
      <Stackup name="STACK_4L">
        <StackupGroup name="MAIN">
          <StackupLayer layerOrGroupRef="TOP" sequence="1"/>
          <StackupLayer layerOrGroupRef="L2" sequence="2"/>
          <StackupLayer layerOrGroupRef="L3" sequence="3"/>
          <StackupLayer layerOrGroupRef="BOTTOM" sequence="4"/>
        </StackupGroup>
      </Stackup>
      <Step name="BOARD">
        <PadStackDef name="VIA_THRU">
          <PadstackHoleDef name="H_THRU" diameter="0.25" platingStatus="VIA" x="0" y="0"/>
          <PadstackPadDef layerRef="TOP" padUse="REGULAR">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="PAD_VIA"/>
          </PadstackPadDef>
          <PadstackPadDef layerRef="L2" padUse="ANTIPAD">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="ANTIPAD_VIA"/>
          </PadstackPadDef>
          <PadstackPadDef layerRef="BOTTOM" padUse="REGULAR">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="PAD_VIA"/>
          </PadstackPadDef>
        </PadStackDef>
        <PadStackDef name="VIA_BLIND_1_2">
          <PadstackHoleDef name="H_BLIND" diameter="0.15" platingStatus="VIA" x="0" y="0"/>
          <PadstackPadDef layerRef="TOP" padUse="REGULAR">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="PAD_VIA"/>
          </PadstackPadDef>
          <PadstackPadDef layerRef="L2" padUse="REGULAR">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="PAD_VIA"/>
          </PadstackPadDef>
        </PadStackDef>
        <PadStackDef name="VIA_BURIED_2_3">
          <PadstackHoleDef name="H_BURIED" diameter="0.15" platingStatus="VIA" x="0" y="0"/>
          <PadstackPadDef layerRef="L2" padUse="REGULAR">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="PAD_VIA"/>
          </PadstackPadDef>
          <PadstackPadDef layerRef="L3" padUse="REGULAR">
            <Location x="0" y="0"/>
            <StandardPrimitiveRef id="PAD_VIA"/>
          </PadstackPadDef>
        </PadStackDef>
        <PadStackInstance padstackDefRef="VIA_THRU" net="GND">
          <Location x="10" y="20"/>
        </PadStackInstance>
        <PadStackInstance padstackDefRef="VIA_BLIND_1_2" net="VCC">
          <Location x="15" y="20"/>
        </PadStackInstance>
        <PadStackInstance padstackDefRef="VIA_BURIED_2_3" net="SIG1">
          <Location x="20" y="20"/>
        </PadStackInstance>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _stackup_and_span_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="P1"><Circle diameter="0.4"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <!-- Intentionally out of stackup order -->
      <Layer name="BOTTOM" layerFunction="CONDUCTOR" side="BOTTOM"/>
      <Layer name="L3_SIG" layerFunction="SIGNAL" side="INTERNAL"/>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Layer name="L2_GND" layerFunction="PLANE" side="INTERNAL"/>
      <Layer name="CORE1" layerFunction="DIELCORE" side="INTERNAL"/>
      <Layer name="DRILL_THRU" layerFunction="DRILL" side="ALL">
        <Span fromLayer="TOP" toLayer="BOTTOM"/>
      </Layer>
      <Layer name="DRILL_BLIND" layerFunction="DRILL" side="ALL">
        <Span fromLayer="TOP" toLayer="L2_GND"/>
      </Layer>
      <Layer name="ROUT_SLOT" layerFunction="ROUT" side="ALL">
        <Span fromLayer="TOP" toLayer="BOTTOM"/>
      </Layer>
      <Stackup name="MAIN_STACK">
        <StackupGroup name="G1">
          <StackupLayer layerOrGroupRef="TOP" sequence="1"/>
          <StackupLayer layerOrGroupRef="CORE1" sequence="2"/>
          <StackupLayer layerOrGroupRef="L2_GND" sequence="3"/>
          <StackupLayer layerOrGroupRef="L3_SIG" sequence="4"/>
          <StackupLayer layerOrGroupRef="BOTTOM" sequence="5"/>
        </StackupGroup>
      </Stackup>
      <Step name="BOARD">
        <LayerFeature layerRef="TOP"><Set net="N1"><Pad><Location x="1" y="1"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
        <LayerFeature layerRef="L2_GND"><Set net="GND"><Pad><Location x="2" y="2"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
        <LayerFeature layerRef="L3_SIG"><Set net="N2"><Pad><Location x="3" y="3"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
        <LayerFeature layerRef="BOTTOM"><Set net="N1"><Pad><Location x="4" y="4"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
        <LayerFeature layerRef="DRILL_THRU"><Set net="N1"><Hole x="1" y="1" diameter="0.3" platingStatus="PLATED"/></Set></LayerFeature>
        <LayerFeature layerRef="DRILL_BLIND"><Set net="GND"><Hole x="2" y="2" diameter="0.15" platingStatus="VIA"/></Set></LayerFeature>
        <LayerFeature layerRef="ROUT_SLOT"><Set><Hole x="5" y="5" diameter="1.0" platingStatus="NONPLATED"/></Set></LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _avl_and_bom_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="P1"><Circle diameter="0.5"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <LogisticHeader>
    <Enterprise id="ENT_YAG" name="Yageo"/>
    <Enterprise id="ENT_TI" name="Texas Instruments"/>
    <Enterprise id="ENT_ALT" name="AltVendor"/>
  </LogisticHeader>
  <Bom name="MAIN_BOM">
    <BomItem OEMDesignNumberRef="OEM_R_10K" description="10k 0402 Resistor" pinCount="2">
      <RefDes name="R1" packageRef="R0402" populate="true"/>
    </BomItem>
    <BomItem OEMDesignNumberRef="OEM_U_LDO" description="3.3V LDO Regulator" pinCount="5">
      <RefDes name="U1" packageRef="SOT23_5" populate="true"/>
    </BomItem>
    <BomItem OEMDesignNumberRef="OEM_NO_AVL" description="Unlisted Part" pinCount="2">
      <RefDes name="C1" packageRef="C0402" populate="true"/>
    </BomItem>
  </Bom>
  <Avl name="MAIN_AVL">
    <AvlItem OEMDesignNumber="OEM_R_10K">
      <AvlVmpn qualified="true" chosen="false">
        <AvlMpn name="ALT-10K" rank="2"/>
        <AvlVendor enterpriseRef="ENT_ALT"/>
      </AvlVmpn>
      <AvlVmpn qualified="true" chosen="true">
        <AvlMpn name="RC0402FR-0710KL" rank="1"/>
        <AvlVendor enterpriseRef="ENT_YAG"/>
      </AvlVmpn>
    </AvlItem>
    <AvlItem OEMDesignNumber="OEM_U_LDO">
      <AvlVmpn qualified="false" chosen="false">
        <AvlMpn name="UNQUAL-LDO" rank="1"/>
        <AvlVendor enterpriseRef="ENT_ALT"/>
      </AvlVmpn>
      <AvlVmpn qualified="true" chosen="false">
        <AvlMpn name="TPS7A0533PDBVR" rank="1"/>
        <AvlVendor enterpriseRef="ENT_TI"/>
      </AvlVmpn>
    </AvlItem>
  </Avl>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Step name="BOARD">
        <LayerFeature layerRef="TOP"><Set net="N1"><Pad><Location x="1" y="1"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _package_pins_and_phynet_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="P1"><Circle diameter="0.4"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Layer name="BOTTOM" layerFunction="CONDUCTOR" side="BOTTOM"/>
      <Step name="BOARD">
        <Package name="PKG_2PIN">
          <Outline>
            <Polygon>
              <PolyBegin x="-2" y="-1"/>
              <PolyStepSegment x="2" y="-1"/>
              <PolyStepSegment x="2" y="1"/>
              <PolyStepSegment x="-2" y="1"/>
              <PolyStepSegment x="-2" y="-1"/>
            </Polygon>
          </Outline>
          <Pin number="1"><Location x="-1" y="0"/></Pin>
          <Pin number="2"><Location x="1" y="0"/></Pin>
        </Package>
        <!-- Rotated 90 deg CCW at (10, 20): pin 1 -> (10, 19), pin 2 -> (10, 21) -->
        <Component refDes="R1" packageRef="PKG_2PIN" part="RES_10K" layerRef="TOP">
          <Xform rotation="90" mirror="false"/>
          <Location x="10" y="20"/>
        </Component>
        <!-- Mirrored across X at (30, 40): pin 1 (-1,0) -> (31, 40), pin 2 (1,0) -> (29, 40) -->
        <Component refDes="R2" packageRef="PKG_2PIN" part="RES_10K" layerRef="BOTTOM">
          <Xform rotation="0" mirror="true"/>
          <Location x="30" y="40"/>
        </Component>
        <PhyNetGroup name="PHY">
          <PhyNet name="VCC">
            <PhyNetPoint x="10" y="19" layerRef="TOP" componentRef="R1" pin="1"/>
            <PhyNetPoint x="31" y="40" layerRef="BOTTOM"/>
          </PhyNet>
          <PhyNet name="GND">
            <PhyNetPoint x="10" y="21" layerRef="TOP"/>
            <PinRef componentRef="R2" pin="2"/>
          </PhyNet>
        </PhyNetGroup>
        <LayerFeature layerRef="TOP">
          <Set>
            <Pad><Location x="10" y="19"/><StandardPrimitiveRef id="P1"/></Pad>
          </Set>
        </LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _step_repeat_panel_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="P1"><Circle diameter="0.5"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <LogisticHeader>
    <Enterprise id="ENT_M" name="Murata"/>
  </LogisticHeader>
  <Bom name="B1">
    <BomItem OEMDesignNumberRef="CAP_100N" description="100nF" pinCount="2">
      <RefDes name="C1" packageRef="C0402" populate="true"/>
    </BomItem>
  </Bom>
  <Avl name="A1">
    <AvlItem OEMDesignNumber="CAP_100N">
      <AvlVmpn chosen="true" qualified="true">
        <AvlMpn name="GRM155R71C104KA88D" rank="1"/>
        <AvlVendor enterpriseRef="ENT_M"/>
      </AvlVmpn>
    </AvlItem>
  </Avl>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <!-- Sub-step declared BEFORE panel step -->
      <Step name="BOARD">
        <Package name="C0402">
          <Pin number="1"><Location x="-0.5" y="0"/></Pin>
          <Pin number="2"><Location x="0.5" y="0"/></Pin>
        </Package>
        <Component refDes="C1" packageRef="C0402" part="CAP_100N" layerRef="TOP">
          <Location x="2" y="3"/>
        </Component>
        <LogicalNet name="VCC">
          <PinRef componentRef="C1" pin="1"/>
        </LogicalNet>
        <LayerFeature layerRef="TOP">
          <Set net="VCC">
            <Pad><Location x="1.5" y="3"/><StandardPrimitiveRef id="P1"/></Pad>
          </Set>
        </LayerFeature>
      </Step>
      <Step name="PANEL">
        <Profile>
          <Polygon>
            <PolyBegin x="0" y="0"/>
            <PolyStepSegment x="100" y="0"/>
            <PolyStepSegment x="100" y="80"/>
            <PolyStepSegment x="0" y="80"/>
            <PolyStepSegment x="0" y="0"/>
          </Polygon>
        </Profile>
        <StepRepeat stepRef="BOARD" x="10" y="10" nx="2" ny="2" dx="40" dy="30" angle="0" mirror="false"/>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _step_repeat_cyclic_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="P1"><Circle diameter="0.5"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Step name="STEP_A">
        <LayerFeature layerRef="TOP"><Set net="N1"><Pad><Location x="1" y="1"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
        <StepRepeat stepRef="STEP_B" x="10" y="0" nx="1" ny="1"/>
      </Step>
      <Step name="STEP_B">
        <LayerFeature layerRef="TOP"><Set net="N1"><Pad><Location x="2" y="2"/><StandardPrimitiveRef id="P1"/></Pad></Set></LayerFeature>
        <StepRepeat stepRef="STEP_A" x="10" y="0" nx="1" ny="1"/>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _mirror_and_arc_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="RC_OFF">
        <RectCorner lowerLeftX="1" lowerLeftY="0" upperRightX="3" upperRightY="2"/>
      </EntryStandard>
      <EntryStandard id="POLY_TRI">
        <Polygon>
          <PolyBegin x="1" y="0"/>
          <PolyStepSegment x="3" y="0"/>
          <PolyStepSegment x="3" y="2"/>
          <PolyStepSegment x="1" y="0"/>
        </Polygon>
      </EntryStandard>
      <EntryStandard id="CONT_BOX">
        <Contour>
          <Polygon>
            <PolyBegin x="2" y="0"/>
            <PolyStepSegment x="6" y="0"/>
            <PolyStepSegment x="6" y="4"/>
            <PolyStepSegment x="2" y="4"/>
            <PolyStepSegment x="2" y="0"/>
          </Polygon>
          <Cutout>
            <PolyBegin x="3" y="1"/>
            <PolyStepSegment x="5" y="1"/>
            <PolyStepSegment x="5" y="3"/>
            <PolyStepSegment x="3" y="3"/>
            <PolyStepSegment x="3" y="1"/>
          </Cutout>
        </Contour>
      </EntryStandard>
    </DictionaryStandard>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Step name="BOARD">
        <LayerFeature layerRef="TOP">
          <Set net="N1">
            <!-- Mirrored RectCorner at (10, 0): local center (2, 1) -> mirrored (-2, 1) -> world (8, 1) -->
            <Pad>
              <Xform rotation="0" mirror="true"/>
              <Location x="10" y="0"/>
              <StandardPrimitiveRef id="RC_OFF"/>
            </Pad>
            <!-- Mirrored Polygon at (10, 0): local x in [1, 3] -> world x in [7, 9] -->
            <Pad>
              <Xform rotation="0" mirror="true"/>
              <Location x="10" y="0"/>
              <StandardPrimitiveRef id="POLY_TRI"/>
            </Pad>
            <!-- Mirrored Contour at (10, 0): outer x in [4, 8], cutout x in [5, 7] -->
            <Pad>
              <Xform rotation="0" mirror="true"/>
              <Location x="10" y="0"/>
              <StandardPrimitiveRef id="CONT_BOX"/>
            </Pad>
            <!-- PolyStepCurve 90-deg CCW arc from (10, 0) to (0, 10) centered at (0, 0) -->
            <Features>
              <Location x="0" y="0"/>
              <Polygon>
                <PolyBegin x="0" y="0"/>
                <PolyStepSegment x="10" y="0"/>
                <PolyStepCurve x="0" y="10" centerX="0" centerY="0" clockwise="false"/>
                <PolyStepSegment x="0" y="0"/>
              </Polygon>
            </Features>
          </Set>
        </LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


def _rev_a_minimal_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="A">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="P1"><Circle diameter="0.6"/></EntryStandard>
    </DictionaryStandard>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Step name="MAIN">
        <LayerFeature layerRef="TOP">
          <Set net="SIG">
            <Pad><Location x="5" y="5"/><StandardPrimitiveRef id="P1"/></Pad>
          </Set>
        </LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""


class Ipc2581SemanticResolverTests(unittest.TestCase):
    """Verify all 8 multi-pass semantic resolver requirements in Node.js."""

    @unittest.skipUnless(shutil.which("node"), "node is required")
    def test_all_semantic_resolver_requirements_in_node(self) -> None:
        cases = {
            "padstackdef": _padstackdef_xml(),
            "stackup_span": _stackup_and_span_xml(),
            "avl_bom": _avl_and_bom_xml(),
            "pkg_phynet": _package_pins_and_phynet_xml(),
            "step_repeat": _step_repeat_panel_xml(),
            "step_repeat_cyclic": _step_repeat_cyclic_xml(),
            "mirror_arc": _mirror_and_arc_xml(),
            "rev_a": _rev_a_minimal_xml(),
        }
        results = _run_ipc_in_node(cases)

        # 1. PadStackDef & PadStackInstance (including blind & buried vias, skipping ANTIPAD)
        ps = results["padstackdef"]["pcb"]
        ps_layers = {l["name"]: l for l in ps["layers"]}
        self.assertEqual(len(ps_layers["TOP"]["pads"]), 2)      # THRU + BLIND
        self.assertEqual(len(ps_layers["L2"]["pads"]), 2)       # BLIND + BURIED (THRU ANTIPAD skipped!)
        self.assertEqual(len(ps_layers["L3"]["pads"]), 1)       # BURIED
        self.assertEqual(len(ps_layers["BOTTOM"]["pads"]), 1)   # THRU
        drill_layers = [l for l in ps["layers"] if l["group"] == "drill"]
        self.assertEqual(len(drill_layers), 3)
        spans = {(l["start_layer"], l["end_layer"]) for l in drill_layers}
        self.assertIn(("TOP", "BOTTOM"), spans)
        self.assertIn(("TOP", "L2"), spans)
        self.assertIn(("L2", "L3"), spans)
        for dl in drill_layers:
            self.assertEqual(len(dl["pads"]), 1)

        # 2. Stackup canonical copper ordering & Span start_layer/end_layer
        ss = results["stackup_span"]["pcb"]
        copper_names = [l["name"] for l in ss["layers"] if l["group"] == "copper"]
        self.assertEqual(copper_names, ["TOP", "L2_GND", "L3_SIG", "BOTTOM"])
        self.assertEqual(ss["top_copper"], "TOP")
        self.assertEqual(ss["bot_copper"], "BOTTOM")
        ss_layers = {l["name"]: l for l in ss["layers"]}
        self.assertEqual(ss_layers["DRILL_THRU"]["start_layer"], "TOP")
        self.assertEqual(ss_layers["DRILL_THRU"]["end_layer"], "BOTTOM")
        self.assertEqual(ss_layers["DRILL_BLIND"]["start_layer"], "TOP")
        self.assertEqual(ss_layers["DRILL_BLIND"]["end_layer"], "L2_GND")
        self.assertEqual(ss_layers["ROUT_SLOT"]["start_layer"], "TOP")
        self.assertEqual(ss_layers["ROUT_SLOT"]["end_layer"], "BOTTOM")

        # 3. AVL -> odbBom mfg & mpn
        bom = results["avl_bom"]["odbBom"]
        self.assertEqual(bom["R1"]["mfg"], "Yageo")
        self.assertEqual(bom["R1"]["mpn"], "RC0402FR-0710KL")
        self.assertEqual(bom["U1"]["mfg"], "Texas Instruments")
        self.assertEqual(bom["U1"]["mpn"], "TPS7A0533PDBVR")
        self.assertEqual(bom["C1"]["mfg"], "")
        self.assertEqual(bom["C1"]["mpn"], "OEM_NO_AVL")

        # 4. Package Pin + PhyNetGroup
        pp = results["pkg_phynet"]["pcb"]
        pp_bom = results["pkg_phynet"]["odbBom"]
        comps = {c["refdes"]: c for c in pp["components"]}
        self.assertIn("VCC", pp["nets"])
        self.assertIn("GND", pp["nets"])
        r1 = comps["R1"]
        r1_pins = {p["pin"]: p for p in r1["pins"]}
        self.assertEqual(len(r1["pins"]), 2)
        self.assertAlmostEqual(r1_pins["1"]["x"], 10.0, places=3)
        self.assertAlmostEqual(r1_pins["1"]["y"], 19.0, places=3)
        self.assertEqual(r1_pins["1"]["net"], "VCC")
        self.assertAlmostEqual(r1_pins["2"]["x"], 10.0, places=3)
        self.assertAlmostEqual(r1_pins["2"]["y"], 21.0, places=3)
        self.assertEqual(r1_pins["2"]["net"], "GND")
        self.assertEqual(set(r1["nets"]), {"VCC", "GND"})
        self.assertEqual(pp_bom["R1"]["pin_count"], 2)

        r2 = comps["R2"]
        r2_pins = {p["pin"]: p for p in r2["pins"]}
        self.assertEqual(len(r2["pins"]), 2)
        self.assertAlmostEqual(r2_pins["1"]["x"], 31.0, places=3)
        self.assertAlmostEqual(r2_pins["1"]["y"], 40.0, places=3)
        self.assertEqual(r2_pins["1"]["net"], "VCC")
        self.assertAlmostEqual(r2_pins["2"]["x"], 29.0, places=3)
        self.assertAlmostEqual(r2_pins["2"]["y"], 40.0, places=3)
        self.assertEqual(r2_pins["2"]["net"], "GND")
        self.assertEqual(set(r2["nets"]), {"VCC", "GND"})
        self.assertEqual(pp_bom["R2"]["pin_count"], 2)

        # Verify LayerFeature pad with empty Set net recovered VCC from PhyNetPoint
        top_pad = pp["layers"][0]["pads"][0]
        self.assertEqual(pp["nets"][top_pad[6]], "VCC")

        # 5. StepRepeat panel expansion & disambiguated refdes + BOM cloning
        sr = results["step_repeat"]["pcb"]
        sr_bom = results["step_repeat"]["odbBom"]
        self.assertEqual(sr["step"], "PANEL")
        self.assertEqual(len(sr["components"]), 4)
        sr_refs = {c["refdes"] for c in sr["components"]}
        self.assertEqual(len(sr_refs), 4)
        sr_coords = sorted((c["x"], c["y"]) for c in sr["components"])
        self.assertEqual(sr_coords, [(12, 13), (12, 43), (52, 13), (52, 43)])
        for ref in sr_refs:
            self.assertEqual(sr_bom[ref]["mfg"], "Murata")
            self.assertEqual(sr_bom[ref]["mpn"], "GRM155R71C104KA88D")
        self.assertEqual(len(sr["layers"][0]["pads"]), 4)

        # Cyclic StepRepeat terminates cleanly with warning
        cyc = results["step_repeat_cyclic"]
        self.assertEqual(len(cyc["pcb"]["layers"][0]["pads"]), 2)
        self.assertTrue(
            any("steprepeat" in w.lower() for w in cyc["warnings"]),
            f"Expected StepRepeat cycle warning, got: {cyc['warnings']}",
        )

        # 6. Mirrored RectCorner, Polygon, Contour & PolyStepCurve arcPts[0] retention
        ma = results["mirror_arc"]["pcb"]
        ma_top = ma["layers"][0]
        # RectCorner mirrored: world center (8, 1)
        self.assertEqual(len(ma_top["pads"]), 1)
        self.assertAlmostEqual(ma_top["pads"][0][0], 8.0, places=3)
        self.assertAlmostEqual(ma_top["pads"][0][1], 1.0, places=3)
        # 3 polys: POLY_TRI, CONT_BOX, and PolyStepCurve polygon
        self.assertEqual(len(ma_top["polys"]), 3)
        # Mirrored POLY_TRI x values in [7, 9]
        tri_xs = [pt[0] for pt in ma_top["polys"][0]["c"][0]["pts"]]
        self.assertAlmostEqual(min(tri_xs), 7.0, places=3)
        self.assertAlmostEqual(max(tri_xs), 9.0, places=3)
        # Mirrored CONT_BOX outer x in [4, 8], cutout x in [5, 7]
        outer_xs = [pt[0] for pt in ma_top["polys"][1]["c"][0]["pts"]]
        cut_xs = [pt[0] for pt in ma_top["polys"][1]["c"][1]["pts"]]
        self.assertAlmostEqual(min(outer_xs), 4.0, places=3)
        self.assertAlmostEqual(max(outer_xs), 8.0, places=3)
        self.assertAlmostEqual(min(cut_xs), 5.0, places=3)
        self.assertAlmostEqual(max(cut_xs), 7.0, places=3)
        # PolyStepCurve 90 deg at 15 deg maxSeg -> 6 steps -> first interpolated point at 15 deg:
        # (10 * cos(15°), 10 * sin(15°)) ≈ (9.6593, 2.5882)
        arc_poly_pts = ma_top["polys"][2]["c"][0]["pts"]
        # pts: [0,0], [10,0], arcPts[0..5], [0,0] => 9 points
        self.assertEqual(len(arc_poly_pts), 9)
        self.assertAlmostEqual(arc_poly_pts[2][0], 10.0 * math.cos(math.radians(15)), places=2)
        self.assertAlmostEqual(arc_poly_pts[2][1], 10.0 * math.sin(math.radians(15)), places=2)

        # 7. Rev A backward compatibility
        ra = results["rev_a"]["pcb"]
        self.assertEqual(ra["step"], "MAIN")
        self.assertEqual(len(ra["layers"]), 1)
        self.assertEqual(len(ra["layers"][0]["pads"]), 1)
        self.assertEqual(results["rev_a"]["warnings"], [])

    @unittest.skipUnless(shutil.which("node"), "node is required")
    def test_mirror_rotation_order_pin_precedence_and_hollow_fills(self) -> None:
        xml_mirror_and_prec = """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="C">
  <Content>
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="PAD_C"><Circle diameter="1.0"/></EntryStandard>
      <EntryStandard id="PAD_R"><RectCenter width="2.0" height="0.8"/></EntryStandard>
    </DictionaryStandard>
    <DictionaryUser units="MILLIMETER">
      <EntryUser id="H_CIRC">
        <UserSpecial>
          <Circle diameter="1.4">
            <LineDesc lineWidth="0.2" lineEnd="ROUND"/>
            <FillDesc fillProperty="HOLLOW"/>
          </Circle>
        </UserSpecial>
      </EntryUser>
      <EntryUser id="H_RECT">
        <UserSpecial>
          <RectRound width="2.0" height="2.0" radius="0.0">
            <LineDesc lineWidth="0.12" lineEnd="ROUND"/>
            <FillDesc fillProperty="HOLLOW"/>
          </RectRound>
        </UserSpecial>
      </EntryUser>
      <EntryUser id="H_POLY">
        <UserSpecial>
          <Contour>
            <Polygon>
              <PolyBegin x="0" y="0"/>
              <PolyStepSegment x="3" y="0"/>
              <PolyStepSegment x="3" y="2"/>
              <PolyStepSegment x="0" y="2"/>
              <PolyStepSegment x="0" y="0"/>
              <LineDesc lineWidth="0.15" lineEnd="ROUND"/>
              <FillDesc fillProperty="HOLLOW"/>
            </Polygon>
          </Contour>
        </UserSpecial>
      </EntryUser>
    </DictionaryUser>
  </Content>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Layer name="BOT" layerFunction="CONDUCTOR" side="BOTTOM"/>
      <Layer name="B.Mask" layerFunction="SOLDERMASK" side="BOTTOM"/>
      <Step name="BOARD">
        <Package name="PKG_MIR">
          <!-- local (-10, 2), rot=270, mirror=true => M_x * R(270) = (-2, -10) -> (98, -110) -->
          <Pin number="P1"><Location x="-10" y="2"/></Pin>
          <!-- local (-19.24, 2.03), overridden by real B.Mask pad at (80.77, -81.76) -->
          <Pin number="NPTH0"><Location x="-19.24" y="2.03"/></Pin>
        </Package>
        <Component refDes="J3" packageRef="PKG_MIR" part="CONN" layerRef="BOT">
          <Xform rotation="270" mirror="true"/>
          <Location x="100" y="-100"/>
        </Component>
        <LayerFeature layerRef="B.Mask">
          <Set>
            <Pad>
              <Location x="80.77" y="-81.76"/>
              <StandardPrimitiveRef id="PAD_C"/>
              <PinRef componentRef="J3" pin="NPTH0"/>
            </Pad>
          </Set>
        </LayerFeature>
        <LayerFeature layerRef="TOP">
          <Set net="SIG">
            <Pad>
              <Xform rotation="30" mirror="true"/>
              <Location x="10" y="10"/>
              <StandardPrimitiveRef id="PAD_R"/>
            </Pad>
            <Features>
              <Location x="20" y="20"/>
              <UserPrimitiveRef id="H_CIRC"/>
            </Features>
            <Features>
              <Location x="30" y="20"/>
              <UserPrimitiveRef id="H_RECT"/>
            </Features>
            <Features>
              <Location x="40" y="20"/>
              <UserPrimitiveRef id="H_POLY"/>
            </Features>
          </Set>
        </LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""
        xml_compose = """<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="C">
  <Content/>
  <Ecad>
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP"/>
      <Step name="CHILD">
        <Package name="P1">
          <Pin number="1"><Location x="1" y="0"/></Pin>
        </Package>
        <Component refDes="R1" packageRef="P1" part="RES" layerRef="TOP">
          <Xform rotation="30" mirror="false"/>
          <Location x="0" y="0"/>
        </Component>
        <Component refDes="R2" packageRef="P1" part="RES" layerRef="TOP">
          <Xform rotation="30" mirror="true"/>
          <Location x="0" y="0"/>
        </Component>
      </Step>
      <Step name="PANEL">
        <StepRepeat stepRef="CHILD" x="10" y="0" nx="1" ny="1" angle="90" mirror="true"/>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>"""
        res = _run_ipc_in_node({"fix": xml_mirror_and_prec, "compose": xml_compose})

        # Fix 1 & 3: rotate-then-mirror on J3.P1 + B.Mask NPTH0 overrides Package fallback
        j3 = {c["refdes"]: c for c in res["fix"]["pcb"]["components"]}["J3"]
        j3_pins = {p["pin"]: p for p in j3["pins"]}
        # M_x * R(270) * (-10, 2) = M_x * (2, 10) = (-2, 10) => (98, -90)
        self.assertAlmostEqual(j3_pins["P1"]["x"], 98.0, places=3)
        self.assertAlmostEqual(j3_pins["P1"]["y"], -90.0, places=3)
        self.assertAlmostEqual(j3_pins["NPTH0"]["x"], 80.77, places=3)
        self.assertAlmostEqual(j3_pins["NPTH0"]["y"], -81.76, places=3)

        top = {l["name"]: l for l in res["fix"]["pcb"]["layers"]}["TOP"]
        # Fix 4: RectCenter at (10,10) with rot=30, mirror=true => cwRot = 30
        rect_pad = [p for p in top["pads"] if p[2] == 1][0]
        self.assertAlmostEqual(rect_pad[5], 30.0, places=1)
        # Fix 5: H_CIRC -> donut (shape=3, od=1.6, id=1.2)
        donut_pads = [p for p in top["pads"] if p[2] == 3]
        self.assertEqual(len(donut_pads), 1)
        self.assertAlmostEqual(donut_pads[0][3], 1.6, places=3)
        self.assertAlmostEqual(donut_pads[0][4], 1.2, places=3)
        # Fix 5: H_RECT (4 lines) + H_POLY (4 lines), 0 filled polys
        self.assertEqual(len(top["lines"]), 8)
        self.assertEqual(len(top["polys"]), 0)

        # Fix 2: composeXform M_x*R(90) composed with R(30) and M_x*R(30)
        comps = {c["refdes"]: c for c in res["compose"]["pcb"]["components"]}
        # R1: M_x * R(90) * R(30) * (1, 0) = M_x * (cos 120, sin 120) = (0.5, 0.866) + (10, 0)
        r1p = comps["R1"]["pins"][0]
        self.assertAlmostEqual(r1p["x"], 10.5, places=2)
        self.assertAlmostEqual(r1p["y"], math.sin(math.radians(120)), places=2)
        # R2: M_x * R(90) * M_x * R(30) * (1, 0) = R(-60) * (1, 0) = (0.5, -0.866) + (10, 0)
        r2p = comps["R2"]["pins"][0]
        self.assertAlmostEqual(r2p["x"], 10.5, places=2)
        self.assertAlmostEqual(r2p["y"], -math.sin(math.radians(60)), places=2)


@unittest.skipUnless(sync_playwright is not None, "playwright is required for browser tests")
class BrowserIpc2581SemanticResolverTests(unittest.TestCase):
    """Run IPC-2581 semantic resolver inside headless Chromium."""

    def test_padstackdef_and_steprepeat_in_chromium(self) -> None:
        payloads = {
            "padstackdef": _padstackdef_xml(),
            "stepRepeat": _step_repeat_panel_xml(),
        }
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
            try:
                page = browser.new_page()
                page.set_content("<!doctype html><html><body></body></html>")
                page.add_script_tag(path=str(PROCESSOR_JS))
                res = page.evaluate(
                    """async (payloads) => {
                      const proc = window.__XPROBE_PROCESSOR__;
                      const run = async (xml, name) => proc.parseFabricationFile(new File([xml], name));
                      const ps = await run(payloads.padstackdef, 'padstackdef.xml');
                      const sr = await run(payloads.stepRepeat, 'panel.xml');
                      return {
                        psTotalPads: ps.pcb.layers.reduce((a, l) => a + l.pads.length, 0),
                        psDrillSpans: ps.pcb.layers
                          .filter((l) => l.group === 'drill')
                          .map((l) => [l.start_layer, l.end_layer]),
                        srStep: sr.pcb.step,
                        srCompCount: sr.pcb.components.length,
                      };
                    }""",
                    payloads,
                )
            finally:
                browser.close()

        self.assertGreaterEqual(res["psTotalPads"], 9)
        self.assertEqual(len(res["psDrillSpans"]), 3)
        self.assertEqual(res["srStep"], "PANEL")
        self.assertEqual(res["srCompCount"], 4)


if __name__ == "__main__":
    unittest.main()
