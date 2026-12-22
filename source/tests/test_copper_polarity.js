#!/usr/bin/env node
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const processorPath = path.resolve(__dirname, '../vendor/processor.js');

function loadProcessorExports() {
  let src = fs.readFileSync(processorPath, 'utf8');
  const exportNames = [
    'parseLayerFeatures',
    'parseOdbFile',
    'parseIpc2581File',
    'parseSingleGerber',
    'parseGerberFile',
    'propagateCopperLayerNets',
  ];
  src = src.replace(
    /\}\)\(typeof globalThis !== 'undefined' \? globalThis : window\);\s*$/,
    `\n  global.__TEST_EXPORTS__ = { ${exportNames.join(', ')} };\n})(global);\n`
  );
  const sandbox = {
    TextDecoder,
    TextEncoder,
    Uint8Array,
    Int32Array,
    Float64Array,
    ArrayBuffer,
    DataView,
    Map,
    Set,
    WeakMap,
    Math,
    Number,
    String,
    Array,
    Object,
    RegExp,
    Error,
    Promise,
    console,
    isFinite,
    isNaN,
    parseInt,
    parseFloat,
  };
  sandbox.self = sandbox;
  sandbox.window = sandbox;
  const wrapped = `(function(global, window, self) {\n${src}\n})`;
  const fn = vm.runInThisContext(wrapped, { filename: processorPath });
  fn(sandbox, sandbox, sandbox);
  return sandbox.__TEST_EXPORTS__;
}

/**
 * Minimal uncompressed POSIX tar builder for ODB++ test archives.
 */
function buildTar(files) {
  const enc = new TextEncoder();
  const blocks = [];
  for (const [name, content] of Object.entries(files)) {
    const data = typeof content === 'string' ? enc.encode(content) : content;
    const hdr = new Uint8Array(512);
    const writeStr = (off, str, len) => {
      const b = enc.encode(str);
      hdr.set(b.subarray(0, len), off);
    };
    const writeOctal = (off, val, len) => {
      const s = val.toString(8).padStart(len - 1, '0') + '\0';
      writeStr(off, s, len);
    };
    writeStr(0, name, 100);
    writeOctal(100, 0o644, 8);
    writeOctal(108, 0, 8);
    writeOctal(116, 0, 8);
    writeOctal(124, data.length, 12);
    writeOctal(136, 0, 12);
    for (let i = 148; i < 156; i++) hdr[i] = 32;
    hdr[156] = 48; // '0' regular file
    writeStr(257, 'ustar', 6);
    writeStr(263, '00', 2);
    let chksum = 0;
    for (let i = 0; i < 512; i++) chksum += hdr[i];
    writeOctal(148, chksum, 7);
    hdr[155] = 32;
    blocks.push(hdr);
    blocks.push(data);
    const rem = data.length % 512;
    if (rem) blocks.push(new Uint8Array(512 - rem));
  }
  blocks.push(new Uint8Array(1024));
  let total = 0;
  for (const b of blocks) total += b.length;
  const out = new Uint8Array(total);
  let off = 0;
  for (const b of blocks) { out.set(b, off); off += b.length; }
  return out;
}

function makeMockFile(name, bytesOrText) {
  const bytes = typeof bytesOrText === 'string'
    ? new TextEncoder().encode(bytesOrText)
    : bytesOrText;
  return {
    name,
    async arrayBuffer() {
      return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
    },
    async text() {
      return new TextDecoder('utf-8').decode(bytes);
    },
  };
}

async function testOdbNegativePolarity(exp) {
  const matrix = [
    'STEP {',
    '  COL=1',
    '  NAME=pcb',
    '}',
    'LAYER {',
    '  ROW=1',
    '  CONTEXT=BOARD',
    '  TYPE=SIGNAL',
    '  NAME=top',
    '  POLARITY=POSITIVE',
    '}',
    'LAYER {',
    '  ROW=2',
    '  CONTEXT=BOARD',
    '  TYPE=POWER_GROUND',
    '  NAME=gnd_plane',
    '  POLARITY=NEGATIVE',
    '}',
  ].join('\n');

  const profile = [
    'UNITS=MM',
    'S P 0',
    'OB 0 0 I',
    'OS 20 0',
    'OS 20 20',
    'OS 0 20',
    'OS 0 0',
    'OE',
    'SE',
  ].join('\n');

  const topFeatures = [
    'UNITS=MM',
    '$0 r1000',
    'P 5 5 0 P 0 0',
  ].join('\n');

  const gndFeatures = [
    'UNITS=MM',
    '$0 r2000',
    '$1 r500',
    // Anti-pad (N), clear line (N), clear arc (N), clear surface (N), then dark pad (P) inside void
    'P 10 10 0 N 0 0',
    'L 2 2 8 2 1 N 0',
    'A 14 10 16 10 15 10 1 N 0 Y',
    'S N 0',
    'OB 12 12 I',
    'OS 16 12',
    'OS 16 16',
    'OS 12 16',
    'OS 12 12',
    'OE',
    'SE',
    'P 10 10 1 P 0 0',
  ].join('\n');

  const tar = buildTar({
    'matrix/matrix': matrix,
    'steps/pcb/profile': profile,
    'steps/pcb/layers/top/features': topFeatures,
    'steps/pcb/layers/gnd_plane/features': gndFeatures,
  });

  const res = await exp.parseOdbFile(makeMockFile('neg_test.tar', tar));
  const top = res.pcb.layers.find((l) => l.name === 'top');
  const gnd = res.pcb.layers.find((l) => l.name === 'gnd_plane');

  assert.ok(top, 'top layer must exist');
  assert.strictEqual(top.polarity, 'P', 'top layer polarity must be P');
  assert.strictEqual(top.polarity_steps, undefined, 'positive-only ODB++ layer must not allocate polarity_steps');

  assert.ok(gnd, 'gnd_plane layer must exist');
  assert.strictEqual(gnd.polarity, 'N', 'gnd_plane polarity must be N from matrix POLARITY=NEGATIVE');
  assert.ok(Array.isArray(gnd.polarity_steps), 'gnd_plane must preserve polarity_steps');
  assert.strictEqual(gnd.polarity_steps.length, 2, 'expected [N, P] coalesced polarity steps');
  assert.strictEqual(gnd.polarity_steps[0].polarity, 'N');
  assert.strictEqual(gnd.polarity_steps[0].pads.length, 1, 'N-polarity pad preserved');
  assert.strictEqual(gnd.polarity_steps[0].lines.length, 1, 'N-polarity line preserved');
  assert.strictEqual(gnd.polarity_steps[0].arcs.length, 1, 'N-polarity arc preserved');
  assert.strictEqual(gnd.polarity_steps[0].polys.length, 1, 'N-polarity surface preserved');
  assert.strictEqual(gnd.polarity_steps[1].polarity, 'P');
  assert.strictEqual(gnd.polarity_steps[1].pads.length, 1, 'trailing P-polarity pad preserved in order');
  assert.strictEqual(gnd.pads.length, 1, 'only positive pad in layer.pads');
  console.log('PASS: odb-negative-polarity');
}

async function testIpc2581NegativeSet(exp) {
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="B">
  <Content roleRef="Owner">
    <DictionaryStandard units="MILLIMETER">
      <EntryStandard id="C2"><Circle diameter="2.0"/></EntryStandard>
      <EntryStandard id="C08"><Circle diameter="0.8"/></EntryStandard>
    </DictionaryStandard>
    <DictionaryLineDesc units="MILLIMETER">
      <EntryLineDesc id="L02"><LineDesc lineWidth="0.2"/></EntryLineDesc>
    </DictionaryLineDesc>
  </Content>
  <Ecad name="TestBoard">
    <CadHeader units="MILLIMETER"/>
    <CadData>
      <Layer name="TOP" layerFunction="CONDUCTOR" side="TOP" polarity="POSITIVE"/>
      <Layer name="GND" layerFunction="PLANE" side="INTERNAL" polarity="NEGATIVE"/>
      <Step name="PCB">
        <Profile>
          <Polygon>
            <PolyBegin x="0" y="0"/>
            <PolyStepSegment x="20" y="0"/>
            <PolyStepSegment x="20" y="20"/>
            <PolyStepSegment x="0" y="20"/>
            <PolyStepSegment x="0" y="0"/>
          </Polygon>
        </Profile>
        <LayerFeature layerRef="TOP">
          <Set net="SIG1" polarity="POSITIVE">
            <Pad><Location x="5" y="5"/><StandardPrimitiveRef id="C08"/></Pad>
          </Set>
        </LayerFeature>
        <LayerFeature layerRef="GND">
          <Set polarity="NEGATIVE">
            <Pad><Location x="10" y="10"/><StandardPrimitiveRef id="C2"/></Pad>
            <Features>
              <Line startX="2" startY="2" endX="6" endY="2"><LineDescRef id="L02"/></Line>
              <Polygon>
                <PolyBegin x="12" y="12"/>
                <PolyStepSegment x="16" y="12"/>
                <PolyStepSegment x="16" y="16"/>
                <PolyStepSegment x="12" y="16"/>
                <PolyStepSegment x="12" y="12"/>
              </Polygon>
            </Features>
          </Set>
          <Set net="SIG1" polarity="POSITIVE">
            <Pad><Location x="10" y="10"/><StandardPrimitiveRef id="C08"/></Pad>
          </Set>
        </LayerFeature>
      </Step>
    </CadData>
  </Ecad>
</IPC-2581>`;

  const res = await exp.parseIpc2581File(makeMockFile('neg_test.cvg', xml));
  const top = res.pcb.layers.find((l) => l.name === 'TOP');
  const gnd = res.pcb.layers.find((l) => l.name === 'GND');

  assert.ok(top, 'TOP layer must exist');
  assert.strictEqual(top.polarity, 'P');
  assert.strictEqual(top.polarity_steps, undefined, 'positive-only IPC-2581 layer must not allocate polarity_steps');

  assert.ok(gnd, 'GND layer must exist');
  assert.strictEqual(gnd.polarity, 'N', 'GND layer polarity must be N');
  assert.ok(Array.isArray(gnd.polarity_steps), 'GND must have polarity_steps');
  assert.strictEqual(gnd.polarity_steps.length, 2, 'expected [N, P] steps');
  assert.strictEqual(gnd.polarity_steps[0].polarity, 'N');
  assert.strictEqual(gnd.polarity_steps[0].pads.length, 1, 'negative pad routed to N step');
  assert.strictEqual(gnd.polarity_steps[0].lines.length, 1, 'negative line routed to N step');
  assert.strictEqual(gnd.polarity_steps[0].polys.length, 1, 'negative polygon routed to N step');
  assert.strictEqual(gnd.polarity_steps[1].polarity, 'P');
  assert.strictEqual(gnd.polarity_steps[1].pads.length, 1, 'positive pad routed to P step');
  assert.strictEqual(gnd.pads.length, 1, 'only positive pad emitted into layer.pads');
  assert.strictEqual(gnd.lines.length, 0, 'negative line must NOT be emitted into positive layer.lines');
  assert.strictEqual(gnd.polys.length, 0, 'negative polygon must NOT be emitted into positive layer.polys');
  console.log('PASS: ipc2581-negative-set');
}

async function testGerberLpcClearPolarity(exp) {
  const gbr = [
    '%FSLAX46Y46*%',
    '%MOMM*%',
    '%TF.FileFunction,Copper,L1,Top*%',
    '%ADD10C,2.0*%',
    '%ADD11C,0.8*%',
    '%ADD12C,0.3*%',
    // Step 0 (P): dark pour 0..20 x 0..20
    '%LPD*%',
    'G36*',
    'X0Y0D02*',
    'X20000000Y0D01*',
    'X20000000Y20000000D01*',
    'X0Y20000000D01*',
    'X0Y0D01*',
    'G37*',
    // Step 1 (N): clear cutout region + clear round flash + clear draw
    '%LPC*%',
    'G36*',
    'X8000000Y8000000D02*',
    'X12000000Y8000000D01*',
    'X12000000Y12000000D01*',
    'X8000000Y12000000D01*',
    'X8000000Y8000000D01*',
    'G37*',
    'D10*',
    'X5000000Y5000000D03*',
    'D12*',
    'X2000000Y15000000D02*',
    'X6000000Y15000000D01*',
    // Step 2 (P): isolated dark pad inside the clear cutout
    '%LPD*%',
    'D11*',
    'X10000000Y10000000D03*',
    'M02*',
  ].join('\n');

  const negPlaneGbr = [
    '%FSLAX46Y46*%',
    '%MOMM*%',
    '%IPNEG*%',
    '%TF.FileFunction,Copper,L2,Inr*%',
    '%ADD10C,2.0*%',
    '%LPC*%',
    'D10*',
    'X10000000Y10000000D03*',
    'M02*',
  ].join('\n');

  const res = await exp.parseGerberFile({
    name: 'bundle',
    isGerberSet: true,
    files: [
      makeMockFile('top.gtl', gbr),
      makeMockFile('gnd.gp1', negPlaneGbr),
    ],
  });

  const top = res.pcb.layers.find((l) => l.name === 'top');
  const gnd = res.pcb.layers.find((l) => l.name === 'gnd');

  assert.ok(top, 'top Gerber layer must exist');
  assert.strictEqual(top.polarity, 'P');
  assert.ok(Array.isArray(top.polarity_steps), 'top must preserve polarity_steps');
  assert.strictEqual(top.polarity_steps.length, 3, 'expected [P, N, P] steps');
  assert.strictEqual(top.polarity_steps[0].polarity, 'P');
  assert.strictEqual(top.polarity_steps[0].polys.length, 1);
  assert.strictEqual(top.polarity_steps[1].polarity, 'N');
  assert.strictEqual(top.polarity_steps[1].polys.length, 1, '%LPC* clear region preserved');
  assert.strictEqual(top.polarity_steps[1].pads.length, 1, '%LPC* clear flash preserved');
  assert.strictEqual(top.polarity_steps[1].lines.length, 1, '%LPC* clear draw preserved');
  assert.strictEqual(top.polarity_steps[2].polarity, 'P');
  assert.strictEqual(top.polarity_steps[2].pads.length, 1, 'trailing %LPD* pad preserved in order');
  assert.strictEqual(top.polys.length, 1, 'only dark pour in layer.polys');
  assert.strictEqual(top.pads.length, 1, 'only dark pad in layer.pads');

  assert.ok(gnd, 'negative-polarity Gerber layer must exist even with only clear features');
  assert.strictEqual(gnd.polarity, 'N', '%IPNEG*% sets layer polarity to N');
  assert.strictEqual(gnd.polarity_steps.length, 1);
  assert.strictEqual(gnd.polarity_steps[0].polarity, 'N');
  console.log('PASS: gerber-lpc-clear-polarity');
}

function testNetVotingHoleAndClearStepExclusion(exp) {
  const outer = [[0, 0], [20, 0], [20, 20], [0, 20]];
  const hole = [[8, 8], [12, 8], [12, 12], [8, 12]];

  // Case 1: Polygon with hole contour (c.i === 0).
  // 3 pads of net 9 inside hole, 1 pad of net 2 on surrounding pour -> pour must get net 2!
  const lyrHole = {
    pads: [
      [10, 10, 0, 0.5, 0.5, 0, 9, 0],
      [9.5, 10, 0, 0.5, 0.5, 0, 9, 0],
      [10.5, 10, 0, 0.5, 0.5, 0, 9, 0],
      [2, 2, 0, 0.5, 0.5, 0, 2, 0],
    ],
    lines: [],
    arcs: [],
    polys: [{ n: 0, c: [{ i: 1, pts: outer }, { i: 0, pts: hole }] }],
  };
  exp.propagateCopperLayerNets([lyrHole]);
  assert.strictEqual(lyrHole.polys[0].n, 2, 'pads inside c.i === 0 hole must not vote for surrounding pour');

  // Case 2: Ordered clear step (Gerber %LPD* pour -> %LPC* round anti-pad -> %LPD* isolated pads).
  // 3 pads of net 7 inside round anti-pad at (10,10) diameter 4, 1 pad of net 3 at (2,2) -> pour must get net 3!
  const pourPoly = { n: 0, c: [{ i: 1, pts: outer }] };
  const isoPad1 = [10, 10, 0, 0.6, 0.6, 0, 7, 0];
  const isoPad2 = [10.5, 10, 0, 0.6, 0.6, 0, 7, 0];
  const isoPad3 = [9.5, 10, 0, 0.6, 0.6, 0, 7, 0];
  const pourPad = [2, 2, 0, 0.6, 0.6, 0, 3, 0];
  const lyrClear = {
    polarity: 'P',
    pads: [isoPad1, isoPad2, isoPad3, pourPad],
    lines: [],
    arcs: [],
    polys: [pourPoly],
    polarity_steps: [
      { polarity: 'P', pads: [pourPad], lines: [], arcs: [], polys: [pourPoly] },
      { polarity: 'N', pads: [[10, 10, 0, 4.0, 4.0, 0, 0, 0]], lines: [], arcs: [], polys: [] },
      { polarity: 'P', pads: [isoPad1, isoPad2, isoPad3], lines: [], arcs: [], polys: [] },
    ],
  };
  exp.propagateCopperLayerNets([lyrClear]);
  assert.strictEqual(pourPoly.n, 3, 'isolated pads inside later clear anti-pad must not vote for surrounding pour');

  // Case 3: Pour with ONLY isolated pads inside a clear polygon cutout -> pour stays unlabeled (0).
  const pourPoly3 = { n: 0, c: [{ i: 1, pts: outer }] };
  const lyrOnlyVoid = {
    polarity: 'P',
    pads: [[10, 10, 0, 0.6, 0.6, 0, 5, 0]],
    lines: [],
    arcs: [],
    polys: [pourPoly3],
    polarity_steps: [
      { polarity: 'P', pads: [], lines: [], arcs: [], polys: [pourPoly3] },
      { polarity: 'N', pads: [], lines: [], arcs: [], polys: [{ n: 0, c: [{ i: 1, pts: hole }] }] },
      { polarity: 'P', pads: [[10, 10, 0, 0.6, 0.6, 0, 5, 0]], lines: [], arcs: [], polys: [] },
    ],
  };
  exp.propagateCopperLayerNets([lyrOnlyVoid]);
  assert.strictEqual(pourPoly3.n, 0, 'pour with only void-isolated pads must remain unlabeled');

  console.log('PASS: net-voting-hole-and-clear-exclusion');
}

async function testGerberMaskAndCompoundIpneg(exp) {
  const maskGbr = [
    '%TF.FileFunction,Soldermask,Top*%',
    '%TF.FilePolarity,Negative*%',
    '%FSLAX46Y46*%',
    '%MOMM*%',
    '%ADD10C,1.5*%',
    '%LPD*%',
    'D10*',
    'X5000000Y5000000D03*',
    'M02*',
  ].join('\n');

  const compoundNegPlane = [
    '%FSLAX46Y46*%',
    '%MOMM*%',
    '%IR0*IPNEG*OFA0.00000B0.00000*MIA0B0*SFA1.00000B1.00000*%',
    '%ADD10C,2.0*%',
    '%LPC*%',
    'D10*',
    'X10000000Y10000000D03*',
    'M02*',
  ].join('\n');

  const res = await exp.parseGerberFile({
    name: 'mask_and_compound',
    isGerberSet: true,
    files: [
      makeMockFile('board-F_Mask.gts', maskGbr),
      makeMockFile('board-In1_Plane.g1', compoundNegPlane),
    ],
  });

  const mask = res.pcb.layers.find((l) => l.name === 'board-F_Mask');
  const plane = res.pcb.layers.find((l) => l.name === 'board-In1_Plane');
  assert.ok(mask, 'F_Mask layer must exist');
  assert.strictEqual(mask.group, 'solder_mask');
  assert.strictEqual(mask.polarity, 'P', 'KiCad negative-header solder mask opening file with no %LPC* must remain positive openings');
  assert.strictEqual(mask.polarity_steps, undefined, 'opening-only solder mask must stay on direct positive path');
  assert.strictEqual(mask.pads.length, 1);

  assert.ok(plane, 'In1_Plane layer must exist');
  assert.strictEqual(plane.polarity, 'N', 'compound RS-274X %IR0*IPNEG*...*% must set polarity to N');
  assert.ok(Array.isArray(plane.polarity_steps) && plane.polarity_steps[0].polarity === 'N');

  // Nested island (c.i === 1) inside hole (c.i === 0) must still vote for polygon net
  const outer = [[0, 0], [30, 0], [30, 30], [0, 30]];
  const hole = [[5, 5], [25, 5], [25, 25], [5, 25]];
  const island = [[12, 12], [18, 12], [18, 18], [12, 18]];
  const lyrNested = {
    pads: [
      [15, 15, 0, 0.5, 0.5, 0, 4, 0], // inside nested island
      [8, 8, 0, 0.5, 0.5, 0, 9, 0],   // inside hole ring (outside island)
      [8.5, 8, 0, 0.5, 0.5, 0, 9, 0],
    ],
    lines: [],
    arcs: [],
    polys: [{ n: 0, c: [{ i: 1, pts: outer }, { i: 0, pts: hole }, { i: 1, pts: island }] }],
  };
  exp.propagateCopperLayerNets([lyrNested]);
  assert.strictEqual(lyrNested.polys[0].n, 4, 'pad on nested island inside hole must vote while hole-ring pads are excluded');

  console.log('PASS: gerber-mask-compound-ipneg-and-nested-island');
}

(async () => {
  const exp = loadProcessorExports();
  await testOdbNegativePolarity(exp);
  await testIpc2581NegativeSet(exp);
  await testGerberLpcClearPolarity(exp);
  testNetVotingHoleAndClearStepExclusion(exp);
  await testGerberMaskAndCompoundIpneg(exp);
  console.log('ALL COPPER POLARITY TESTS PASSED');
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
