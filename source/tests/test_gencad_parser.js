#!/usr/bin/env node
'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const processorPath = path.resolve(__dirname, '../vendor/processor.js');

function loadProcessor() {
  const code = fs.readFileSync(processorPath, 'utf8');
  const sandbox = {
    console,
    TextDecoder,
    TextEncoder,
    Uint8Array,
    Int32Array,
    Float32Array,
    Float64Array,
    DataView,
    ArrayBuffer,
    Map,
    Set,
    Math,
    Number,
    String,
    Array,
    Object,
    RegExp,
    Error,
    Promise,
    parseFloat,
    parseInt,
    isNaN,
    isFinite,
    DecompressionStream: global.DecompressionStream,
    Blob: global.Blob,
    Response: global.Response,
  };
  sandbox.globalThis = sandbox;
  sandbox.window = sandbox;
  vm.runInNewContext(code, sandbox, { filename: processorPath });
  return sandbox.__XPROBE_PROCESSOR__;
}

const processor = loadProcessor();

function makeFile(name, content) {
  const buf = Buffer.from(content, 'utf8');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    text: async () => content,
    arrayBuffer: async () => ab,
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  };
}

function approx(actual, expected, tol = 0.05, msg = '') {
  assert.ok(
    Math.abs(actual - expected) <= tol,
    `${msg ? msg + ': ' : ''}expected ${expected} (±${tol}), got ${actual}`
  );
}

async function parseCad(name, content) {
  const f = makeFile(name, content);
  const fmt = await processor.detectFabricationFormat(f);
  assert.strictEqual(fmt, 'gencad', `${name}: expected format 'gencad', got '${fmt}'`);
  const res = await processor.parseFabricationFile(f);
  return JSON.parse(JSON.stringify(res));
}

// 1. Baseline: standard MM GenCAD 1.4 board (baseline-gencad-mm)
async function testBaselineGencadMm() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    'DRAWING "baseline_board.cad"',
    '$ENDHEADER',
    '$BOARD',
    'LINE 0 0 80 0',
    'LINE 80 0 80 50',
    'LINE 80 50 0 50',
    'LINE 0 50 0 0',
    '$ENDBOARD',
    '$PADS',
    'PAD P_SMD RECT 0',
    'RECTANGLE -0.5 -0.25 1.0 0.5',
    '$ENDPADS',
    '$SHAPES',
    'SHAPE R0603',
    'LINE -1 -0.5 1 -0.5',
    'LINE 1 -0.5 1 0.5',
    'LINE 1 0.5 -1 0.5',
    'LINE -1 0.5 -1 -0.5',
    'PIN 1 P_SMD -0.8 0 TOP 0 0',
    'PIN 2 P_SMD 0.8 0 TOP 0 0',
    '$ENDSHAPES',
    '$DEVICES',
    'DEVICE DEV_R1',
    'PART 10K',
    'PACKAGE R0603',
    '$ENDDEVICES',
    '$SIGNALS',
    'SIGNAL VCC',
    'NODE R1 1',
    'SIGNAL GND',
    'NODE R1 2',
    '$ENDSIGNALS',
    '$COMPONENTS',
    'COMPONENT R1',
    'DEVICE DEV_R1',
    'PLACE 20 15',
    'LAYER TOP',
    'ROTATION 0',
    'SHAPE R0603 0 0',
    '$ENDCOMPONENTS',
    '$TRACKS',
    'TRACK T1 0.25',
    '$ENDTRACKS',
    '$ROUTES',
    'ROUTE VCC',
    'TRACK T1',
    'LAYER TOP',
    'LINE 19.2 15 10 15',
    '$ENDROUTES',
  ].join('\n');

  const { pcb, odbBom } = await parseCad('baseline-gencad-mm.cad', cad);
  assert.strictEqual(pcb.step, 'baseline_board');
  approx(pcb.bbox[2] - pcb.bbox[0], 80.0, 0.05, 'board width');
  approx(pcb.bbox[3] - pcb.bbox[1], 50.0, 0.05, 'board height');
  assert.strictEqual(pcb.components.length, 1);
  assert.strictEqual(pcb.components[0].refdes, 'R1');
  assert.strictEqual(odbBom.R1.value, '10K');
  const topLyr = pcb.layers.find((l) => l.name === 'TOP');
  assert.ok(topLyr, 'TOP layer must exist');
  assert.strictEqual(topLyr.group, 'copper');
  assert.strictEqual(topLyr.type, 'SIGNAL');
  assert.strictEqual(topLyr.pads.length, 2);
  assert.strictEqual(topLyr.lines.length, 1);
  console.log('PASS: baseline-gencad-mm');
}

// 2. Units: MM100, USERM, USER, INCH, THOU, MIL, CM
async function testUnitsResolution() {
  const makeBoardWithUnits = (unitLine, w, h) =>
    [
      '$HEADER',
      'GENCAD 1.4',
      unitLine,
      '$ENDHEADER',
      '$BOARD',
      `LINE 0 0 ${w} 0`,
      `LINE ${w} 0 ${w} ${h}`,
      `LINE ${w} ${h} 0 ${h}`,
      `LINE 0 ${h} 0 0`,
      '$ENDBOARD',
    ].join('\n');

  // gencad-units-mm100: 10,000 units * 0.01 mm = 100.00 mm
  const rMm100 = await parseCad('gencad-units-mm100.cad', makeBoardWithUnits('UNITS MM100', 10000, 5000));
  approx(rMm100.pcb.bbox[2] - rMm100.pcb.bbox[0], 100.0, 0.05, 'MM100 width');
  approx(rMm100.pcb.bbox[3] - rMm100.pcb.bbox[1], 50.0, 0.05, 'MM100 height');

  // USERM 1000: 100,000 units * 0.001 mm = 100.00 mm
  const rUserm = await parseCad('gencad-units-userm.cad', makeBoardWithUnits('UNITS USERM 1000', 100000, 40000));
  approx(rUserm.pcb.bbox[2] - rUserm.pcb.bbox[0], 100.0, 0.05, 'USERM 1000 width');
  approx(rUserm.pcb.bbox[3] - rUserm.pcb.bbox[1], 40.0, 0.05, 'USERM 1000 height');

  // USER 1000: 1000 units * (25.4 / 1000) = 25.40 mm
  const rUser = await parseCad('gencad-units-user.cad', makeBoardWithUnits('UNITS USER 1000', 1000, 2000));
  approx(rUser.pcb.bbox[2] - rUser.pcb.bbox[0], 25.4, 0.05, 'USER 1000 width');
  approx(rUser.pcb.bbox[3] - rUser.pcb.bbox[1], 50.8, 0.05, 'USER 1000 height');

  // INCH: 2 x 1 inch = 50.8 x 25.4 mm
  const rInch = await parseCad('gencad-units-inch.cad', makeBoardWithUnits('UNITS INCH', 2, 1));
  approx(rInch.pcb.bbox[2] - rInch.pcb.bbox[0], 50.8, 0.05, 'INCH width');

  // THOU / MIL: 1000 thou = 25.4 mm
  const rThou = await parseCad('gencad-units-thou.cad', makeBoardWithUnits('UNITS THOU', 1000, 500));
  approx(rThou.pcb.bbox[2] - rThou.pcb.bbox[0], 25.4, 0.05, 'THOU width');
  const rMil = await parseCad('gencad-units-mil.cad', makeBoardWithUnits('UNITS MIL', 1000, 500));
  approx(rMil.pcb.bbox[2] - rMil.pcb.bbox[0], 25.4, 0.05, 'MIL width');

  // CM: 10 cm = 100 mm
  const rCm = await parseCad('gencad-units-cm.cad', makeBoardWithUnits('UNITS CM', 10, 5));
  approx(rCm.pcb.bbox[2] - rCm.pcb.bbox[0], 100.0, 0.05, 'CM width');

  console.log('PASS: gencad-units-mm100 & all unit modes');
}

// 3. Padstack ALL expansion on 2-layer board (gencad-padstack-all-layer)
async function testPadstackAllLayer2L() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$BOARD',
    'LINE 0 0 40 0',
    'LINE 40 0 40 30',
    'LINE 40 30 0 30',
    'LINE 0 30 0 0',
    '$ENDBOARD',
    '$PADS',
    'PAD P_VIA ROUND 0.4',
    'CIRCLE 0 0 0.4',
    '$ENDPADS',
    '$PADSTACKS',
    'PADSTACK PS_VIA 0.4',
    'PAD P_VIA ALL 0 0',
    'PAD P_VIA INNER 0 0',
    '$ENDPADSTACKS',
    '$ROUTES',
    'ROUTE GND',
    'VIA PS_VIA 10 10 ALL 0.4',
    '$ENDROUTES',
  ].join('\n');

  const { pcb } = await parseCad('gencad-padstack-all-layer.cad', cad);
  const layerNames = pcb.layers.map((l) => l.name);
  assert.ok(!layerNames.includes('ALL'), `must not emit bogus ALL layer: ${JSON.stringify(layerNames)}`);
  assert.ok(!layerNames.includes('INNER'), `must not emit bogus INNER layer: ${JSON.stringify(layerNames)}`);
  const copperLayers = pcb.layers.filter((l) => l.group === 'copper');
  assert.deepStrictEqual(
    copperLayers.map((l) => l.name),
    ['TOP', 'BOTTOM'],
    '2-layer board ALL expansion must target TOP and BOTTOM without inventing inner layers'
  );
  assert.strictEqual(copperLayers[0].pads.length, 1);
  assert.strictEqual(copperLayers[1].pads.length, 1);
  const drillLyr = pcb.layers.find((l) => l.group === 'drill');
  assert.ok(drillLyr && drillLyr.pads.length === 1);
  console.log('PASS: gencad-padstack-all-layer (2-layer)');
}

// 4. 4-layer board: ALL expands to all 4 copper layers, INNER expands to INNER1 & INNER2
async function testPadstackAllAndInner4L() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$PADS',
    'PAD P_OUTER ROUND 0.3',
    'CIRCLE 0 0 0.5',
    'PAD P_INNER ROUND 0.3',
    'CIRCLE 0 0 0.4',
    '$ENDPADS',
    '$PADSTACKS',
    'PADSTACK PS_4L_ALL 0.3',
    'PAD P_OUTER ALL 0 0',
    'PADSTACK PS_4L_INNER_ONLY 0.3',
    'PAD P_INNER INNER 0 0',
    '$ENDPADSTACKS',
    '$ROUTES',
    'ROUTE SIG1',
    'LAYER INNER2',
    'LINE 0 0 10 0',
    'LAYER INNER1',
    'LINE 0 5 10 5',
    'VIA PS_4L_ALL 5 5 ALL 0.3',
    'VIA PS_4L_INNER_ONLY 15 5 ALL 0.3',
    '$ENDROUTES',
  ].join('\n');

  const { pcb } = await parseCad('gencad-4layer.cad', cad);
  const copperLayers = pcb.layers.filter((l) => l.group === 'copper');
  assert.deepStrictEqual(
    copperLayers.map((l) => l.name),
    ['TOP', 'INNER1', 'INNER2', 'BOTTOM'],
    'copper layers must be canonically ordered TOP, INNER1, INNER2, BOTTOM'
  );
  assert.strictEqual(copperLayers[0].pads.length, 1, 'TOP gets ALL via');
  assert.strictEqual(copperLayers[1].pads.length, 2, 'INNER1 gets ALL + INNER vias');
  assert.strictEqual(copperLayers[2].pads.length, 2, 'INNER2 gets ALL + INNER vias');
  assert.strictEqual(copperLayers[3].pads.length, 1, 'BOTTOM gets ALL via');
  assert.strictEqual(copperLayers[0].side, 'top');
  assert.strictEqual(copperLayers[1].side, 'inner');
  assert.strictEqual(copperLayers[2].side, 'inner');
  assert.strictEqual(copperLayers[3].side, 'bot');
  console.log('PASS: gencad-padstack-all-and-inner (4-layer)');
}

// 5. Non-copper solder mask & solder paste classification (never SIGNAL/copper) + bottom flip
async function testNonCopperMaskAndPaste() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$PADS',
    'PAD P_CU RECT 0',
    'RECTANGLE -0.5 -0.5 1.0 1.0',
    'PAD P_SM RECT 0',
    'RECTANGLE -0.6 -0.6 1.2 1.2',
    'PAD P_SP RECT 0',
    'RECTANGLE -0.45 -0.45 0.9 0.9',
    '$ENDPADS',
    '$PADSTACKS',
    'PADSTACK PS_SMD 0',
    'PAD P_CU TOP 0 0',
    'PAD P_SM SOLDERMASK_TOP 0 0',
    'PAD P_SP SOLDERPASTE_TOP 0 0',
    '$ENDPADSTACKS',
    '$SHAPES',
    'SHAPE S1',
    'PIN 1 PS_SMD 0 0 TOP 0 0',
    '$ENDSHAPES',
    '$COMPONENTS',
    'COMPONENT U_TOP',
    'PLACE 10 10',
    'LAYER TOP',
    'ROTATION 0',
    'SHAPE S1 0 0',
    'COMPONENT U_BOT',
    'PLACE 20 10',
    'LAYER BOTTOM',
    'ROTATION 0',
    'SHAPE S1 0 0',
    '$ENDCOMPONENTS',
  ].join('\n');

  const { pcb } = await parseCad('gencad-mask-paste.cad', cad);
  for (const lyr of pcb.layers) {
    if (lyr.name.includes('MASK')) {
      assert.strictEqual(lyr.type, 'SOLDER_MASK', `${lyr.name} must be SOLDER_MASK`);
      assert.strictEqual(lyr.group, 'solder_mask', `${lyr.name} must be solder_mask`);
    }
    if (lyr.name.includes('PASTE')) {
      assert.strictEqual(lyr.type, 'SOLDER_PASTE', `${lyr.name} must be SOLDER_PASTE`);
      assert.strictEqual(lyr.group, 'solder_paste', `${lyr.name} must be solder_paste`);
    }
  }
  const copperNames = pcb.layers.filter((l) => l.group === 'copper').map((l) => l.name);
  assert.deepStrictEqual(copperNames, ['TOP', 'BOTTOM']);
  assert.ok(pcb.layers.some((l) => l.name === 'SOLDERMASK_TOP' && l.side === 'top' && l.pads.length === 1));
  assert.ok(pcb.layers.some((l) => l.name === 'SOLDERMASK_BOTTOM' && l.side === 'bot' && l.pads.length === 1));
  assert.ok(pcb.layers.some((l) => l.name === 'SOLDERPASTE_TOP' && l.side === 'top' && l.pads.length === 1));
  assert.ok(pcb.layers.some((l) => l.name === 'SOLDERPASTE_BOTTOM' && l.side === 'bot' && l.pads.length === 1));
  console.log('PASS: gencad-non-copper-mask-paste');
}

// 6. Pad (ox, oy) offsets on both component pins and $ROUTES vias (with rotation & mirror)
async function testPadOffsets() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$PADS',
    'PAD P_OFF_CIRC ROUND 0',
    'CIRCLE 2.0 1.0 0.5',
    'PAD P_OFF_RECT RECT 0',
    'RECTANGLE 0.0 0.0 2.0 1.0',
    '$ENDPADS',
    '$PADSTACKS',
    'PADSTACK PS_VIA_OFF 0.3',
    'PAD P_OFF_CIRC TOP 90 0',
    '$ENDPADSTACKS',
    '$SHAPES',
    'SHAPE S_OFF',
    'PIN 1 P_OFF_RECT 0 0 TOP 0 0',
    '$ENDSHAPES',
    '$COMPONENTS',
    'COMPONENT U_ROT',
    'PLACE 10 20',
    'LAYER TOP',
    'ROTATION 90',
    'SHAPE S_OFF 0 0',
    'COMPONENT U_MIRY',
    'PLACE 30 20',
    'LAYER TOP',
    'ROTATION 0',
    'SHAPE S_OFF MIRRORY 0',
    '$ENDCOMPONENTS',
    '$ROUTES',
    'ROUTE NET1',
    'VIA PS_VIA_OFF 50 50 TOP 0.3',
    '$ENDROUTES',
  ].join('\n');

  const { pcb } = await parseCad('gencad-pad-offsets.cad', cad);
  const top = pcb.layers.find((l) => l.name === 'TOP');
  assert.ok(top);
  // Via at (50, 50) with pad ox=2, oy=1 rotated 90 deg CCW -> (-1, 2) => (49, 52)
  const viaPad = top.pads.find((p) => p[7] === 1);
  assert.ok(viaPad, 'via pad must exist');
  approx(viaPad[0], 49.0, 0.01, 'via offset X');
  approx(viaPad[1], 52.0, 0.01, 'via offset Y');

  // Component U_ROT at (10, 20), rot=90 CCW; P_OFF_RECT has ox=1.0, oy=0.5 -> rotated 90 CCW = (-0.5, 1.0) => (9.5, 21.0)
  // Component U_MIRY at (30, 20), MIRRORY; P_OFF_RECT has ox=1.0, oy=0.5 -> mirrored Y = (1.0, -0.5) => (31.0, 19.5)
  const compPads = top.pads.filter((p) => p[7] === 0);
  assert.strictEqual(compPads.length, 2);
  approx(compPads[0][0], 9.5, 0.01, 'U_ROT pad offset X');
  approx(compPads[0][1], 21.0, 0.01, 'U_ROT pad offset Y');
  approx(compPads[1][0], 31.0, 0.01, 'U_MIRY pad offset X');
  approx(compPads[1][1], 19.5, 0.01, 'U_MIRY pad offset Y');
  console.log('PASS: gencad-pad-offsets');
}

// 7. MIRRORY transforms across silkscreen lines, circles, pins, and bounding boxes
async function testMirrorYComponent() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$PADS',
    'PAD P1 ROUND 0',
    'CIRCLE 0 0 0.5',
    '$ENDPADS',
    '$SHAPES',
    'SHAPE S_ASYM',
    'LINE 0 1 4 3',
    'CIRCLE 2 5 1',
    'PIN 1 P1 1 2 TOP 0 0',
    '$ENDSHAPES',
    '$COMPONENTS',
    'COMPONENT U_MY',
    'PLACE 10 20',
    'LAYER TOP',
    'ROTATION 0',
    'SHAPE S_ASYM MIRRORY 0',
    '$ENDCOMPONENTS',
  ].join('\n');

  const { pcb } = await parseCad('gencad-mirrory.cad', cad);
  const comp = pcb.components[0];
  // Pin at local (1, 2) -> MIRRORY -> (1, -2) -> world (11, 18)
  approx(comp.pins[0].x, 11.0, 0.01, 'MIRRORY pin X');
  approx(comp.pins[0].y, 18.0, 0.01, 'MIRRORY pin Y');

  // Silkscreen line (0,1)-(4,3) -> MIRRORY -> (0,-1)-(4,-3) -> world (10,19)-(14,17)
  const silk = pcb.layers.find((l) => l.name === 'SILKSCREEN_TOP');
  assert.ok(silk, 'SILKSCREEN_TOP must exist');
  const firstLine = silk.lines[0];
  approx(firstLine[0], 10.0, 0.01, 'silk line x1');
  approx(firstLine[1], 19.0, 0.01, 'silk line y1');
  approx(firstLine[2], 14.0, 0.01, 'silk line x2');
  approx(firstLine[3], 17.0, 0.01, 'silk line y2');

  // Silkscreen circle centered at local (2, 5) -> MIRRORY -> (2, -5) -> world (12, 15), r=1
  const circleLines = silk.lines.slice(1);
  assert.ok(circleLines.length >= 16, 'circle should be sampled into segments');
  // First segment must start at (13, 15) and last segment must end at (13, 15) (closed without gap!)
  approx(circleLines[0][0], 13.0, 0.01, 'circle start X');
  approx(circleLines[0][1], 15.0, 0.01, 'circle start Y');
  const lastSeg = circleLines[circleLines.length - 1];
  approx(lastSeg[2], 13.0, 0.01, 'circle end X');
  approx(lastSeg[3], 15.0, 0.01, 'circle end Y');

  // Shape local minY=1, maxY=6 (from circle cy=5, r=1) -> with padMargin 0.25: [0.75, 6.25] -> MIRRORY -> [-6.25, -0.75] -> world Y [13.75, 19.25]
  approx(comp.bbox[1], 13.75, 0.02, 'MIRRORY bbox minY');
  approx(comp.bbox[3], 19.25, 0.02, 'MIRRORY bbox maxY');
  console.log('PASS: gencad-mirrory-components');
}

// 8. Arc start points preserved for $BOARD and $SHAPES
async function testArcStartPoints() {
  // Board outline: rectangle with rounded top-right corner (radius 5 at center (15, 5))
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$BOARD',
    'LINE 0 0 20 0',
    'LINE 20 0 20 5',
    'ARC 20 5 15 10 15 5',
    'LINE 15 10 0 10',
    'LINE 0 10 0 0',
    '$ENDBOARD',
    '$SHAPES',
    'SHAPE S_ARC',
    'ARC 5 0 0 5 0 0',
    '$ENDSHAPES',
    '$COMPONENTS',
    'COMPONENT U_ARC',
    'PLACE 0 0',
    'LAYER TOP',
    'ROTATION 0',
    'SHAPE S_ARC 0 0',
    '$ENDCOMPONENTS',
  ].join('\n');

  const { pcb } = await parseCad('gencad-arcs.cad', cad);
  assert.strictEqual(pcb.profile.length, 1, 'curved board outline must chain into a single closed contour');
  const pts = pcb.profile[0].pts;
  // Must contain the arc start vertex (20, 5)
  assert.ok(
    pts.some(([x, y]) => Math.abs(x - 20) < 0.02 && Math.abs(y - 5) < 0.02),
    'board profile must include arc start vertex (20, 5)'
  );
  // $SHAPES arc must start at (5, 0)
  const silk = pcb.layers.find((l) => l.name === 'SILKSCREEN_TOP');
  assert.ok(silk && silk.lines.length >= 4);
  approx(silk.lines[0][0], 5.0, 0.01, 'shape arc first segment starts at xs=5');
  approx(silk.lines[0][1], 0.0, 0.01, 'shape arc first segment starts at ys=0');
  console.log('PASS: gencad-arc-start-points');
}

// 9. $ROUTES copper planes & polygon pours with net assignments (and cutouts)
async function testRoutesCopperPlanes() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$TRACKS',
    'TRACK T1 0.2',
    '$ENDTRACKS',
    '$ROUTES',
    'ROUTE GND',
    'LAYER BOTTOM',
    'PLANE GND_POUR',
    'LINE 0 0 50 0',
    'LINE 50 0 50 30',
    'LINE 50 30 0 30',
    'LINE 0 30 0 0',
    'CUTOUT',
    'LINE 10 10 20 10',
    'LINE 20 10 20 20',
    'LINE 20 20 10 20',
    'LINE 10 20 10 10',
    'ENDPLANE',
    'ROUTE VCC',
    'LAYER TOP',
    'POLYGON 5 5 25 5 25 15 5 15',
    'TRACK T1',
    'LINE 5 5 30 5',
    '$ENDROUTES',
  ].join('\n');

  const { pcb } = await parseCad('gencad-planes.cad', cad);
  const gndIdx = pcb.nets.indexOf('GND');
  const vccIdx = pcb.nets.indexOf('VCC');
  assert.ok(gndIdx > 0 && vccIdx > 0);

  const bot = pcb.layers.find((l) => l.name === 'BOTTOM');
  assert.ok(bot && bot.polys.length === 1, 'BOTTOM must have 1 GND plane poly');
  assert.strictEqual(bot.polys[0].n, gndIdx, 'BOTTOM plane must have GND net index');
  assert.strictEqual(bot.polys[0].c.length, 2, 'GND plane must have 1 outer contour + 1 cutout contour');
  assert.strictEqual(bot.polys[0].c[0].i, 1);
  assert.strictEqual(bot.polys[0].c[1].i, 0);

  const top = pcb.layers.find((l) => l.name === 'TOP');
  assert.ok(top && top.polys.length === 1, 'TOP must have 1 VCC polygon pour');
  assert.strictEqual(top.polys[0].n, vccIdx, 'TOP polygon must have VCC net index');
  assert.strictEqual(top.lines.length, 1, 'subsequent trace after polygon must still emit as line');
  console.log('PASS: gencad-routes-copper-planes');
}

// 10. Out-of-order sections: $ROUTES and $COMPONENTS before $TRACKS, $PADSTACKS, $PADS, $HEADER
async function testOutOfOrderSections() {
  const cad = [
    '$ROUTES',
    'ROUTE SIG_A',
    'TRACK W_WIDE',
    'LAYER TOP',
    'LINE 0 0 1000 0',
    'VIA PS1 500 500 ALL 40',
    '$ENDROUTES',
    '$TRACKS',
    'TRACK W_WIDE 50',
    '$ENDTRACKS',
    '$PADSTACKS',
    'PADSTACK PS1 40',
    'PAD P1 ALL 0 0',
    '$ENDPADSTACKS',
    '$PADS',
    'PAD P1 ROUND 40',
    'CIRCLE 0 0 40',
    '$ENDPADS',
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM100',
    '$ENDHEADER',
  ].join('\n');

  const { pcb } = await parseCad('gencad-out-of-order.cad', cad);
  const top = pcb.layers.find((l) => l.name === 'TOP');
  const bot = pcb.layers.find((l) => l.name === 'BOTTOM');
  assert.ok(top && bot);
  // 1000 * 0.01 = 10.0 mm trace, width 50 * 0.01 = 0.5 mm
  approx(top.lines[0][2], 10.0, 0.01, 'out-of-order trace end X');
  approx(top.lines[0][4], 0.5, 0.01, 'out-of-order trace width');
  // Via at (500, 500) * 0.01 = (5, 5), diameter 0.8 mm on both TOP and BOTTOM
  approx(top.pads[0][0], 5.0, 0.01, 'out-of-order via X');
  approx(top.pads[0][3], 0.8, 0.01, 'out-of-order via pad diameter');
  approx(bot.pads[0][0], 5.0, 0.01, 'out-of-order bottom via X');
  console.log('PASS: gencad-out-of-order-sections');
}

// 11. Bottom-side rotated component with MIRRORX FLIP & rotated MIRRORY (rotate first, then mirror)
async function testRotatedMirroredComponents() {
  const cad = [
    '$HEADER',
    'GENCAD 1.4',
    'UNITS MM',
    '$ENDHEADER',
    '$PADS',
    'PAD P1 RECT 0',
    'RECTANGLE -0.5 -0.5 1.0 1.0',
    '$ENDPADS',
    '$SHAPES',
    'SHAPE S_CONN',
    'PIN 1 P1 -17.25 3.086 TOP 0 0',
    'PIN 2 P1 -17.25 -3.086 TOP 0 0',
    '$ENDSHAPES',
    '$COMPONENTS',
    'COMPONENT J3',
    'PLACE 82.8 -101',
    'LAYER BOTTOM',
    'ROTATION 270',
    'SHAPE S_CONN MIRRORX FLIP',
    'COMPONENT U_RM',
    'PLACE 10 20',
    'LAYER TOP',
    'ROTATION 90',
    'SHAPE S_CONN MIRRORY 0',
    '$ENDCOMPONENTS',
  ].join('\n');

  const { pcb } = await parseCad('gencad-rot-mirror.cad', cad);
  const j3 = pcb.components.find((c) => c.refdes === 'J3');
  assert.ok(j3 && j3.side === 'bot');
  // Rotate (-17.25, +3.086) by 270 CCW -> (+3.086, +17.25); MIRRORX -> (-3.086, +17.25); + (82.8, -101) = (79.714, -83.75)
  approx(j3.pins[0].x, 79.714, 0.01, 'J3 pin 1 X');
  approx(j3.pins[0].y, -83.75, 0.01, 'J3 pin 1 Y');
  // Rotate (-17.25, -3.086) by 270 CCW -> (-3.086, +17.25); MIRRORX -> (+3.086, +17.25); + (82.8, -101) = (85.886, -83.75)
  approx(j3.pins[1].x, 85.886, 0.01, 'J3 pin 2 X');
  approx(j3.pins[1].y, -83.75, 0.01, 'J3 pin 2 Y');

  const u = pcb.components.find((c) => c.refdes === 'U_RM');
  assert.ok(u && u.side === 'top');
  // Rotate (-17.25, +3.086) by 90 CCW -> (-3.086, -17.25); MIRRORY -> (-3.086, +17.25); + (10, 20) = (6.914, 37.25)
  approx(u.pins[0].x, 6.914, 0.01, 'U_RM pin 1 X');
  approx(u.pins[0].y, 37.25, 0.01, 'U_RM pin 1 Y');
  console.log('PASS: gencad-rotated-mirrored-components');
}

(async () => {
  await testBaselineGencadMm();
  await testUnitsResolution();
  await testPadstackAllLayer2L();
  await testPadstackAllAndInner4L();
  await testNonCopperMaskAndPaste();
  await testPadOffsets();
  await testMirrorYComponent();
  await testArcStartPoints();
  await testRoutesCopperPlanes();
  await testOutOfOrderSections();
  await testRotatedMirroredComponents();
  console.log('ALL GENCAD PARSER TESTS PASSED');
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
