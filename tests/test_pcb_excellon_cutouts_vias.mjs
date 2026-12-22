import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const repoRoot = path.resolve(import.meta.dirname, '..');
const processorPath = path.resolve(
  repoRoot,
  process.env.PROCESSOR_PATH || 'source/vendor/processor.js'
);
const viewerUiPath = path.resolve(repoRoot, 'source/viewer_ui.py');

function loadProcessor() {
  const code = fs.readFileSync(processorPath, 'utf8');
  const sandbox = {
    globalThis: null,
    TextDecoder,
    TextEncoder,
    atob: (s) => Buffer.from(s, 'base64').toString('binary'),
    btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
    console,
    Uint8Array,
    Uint16Array,
    Uint32Array,
    Int8Array,
    Int16Array,
    Int32Array,
    Float32Array,
    Float64Array,
    ArrayBuffer,
    DataView,
    Map,
    Set,
    Math,
    Number,
    String,
    Array,
    Object,
    RegExp,
    Error,
    TypeError,
    RangeError,
    JSON,
    Infinity,
    NaN,
    isFinite,
    isNaN,
    parseInt,
    parseFloat,
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(code, sandbox, { filename: processorPath });
  assert.ok(sandbox.__XPROBE_PROCESSOR__, 'Expected __XPROBE_PROCESSOR__ to be registered');
  return sandbox.__XPROBE_PROCESSOR__;
}

function makeFile(name, data) {
  const buf = typeof data === 'string'
    ? Buffer.from(data, 'utf8')
    : Buffer.from(data);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    async arrayBuffer() {
      return ab;
    },
    async text() {
      return buf.toString('utf8');
    },
  };
}

function makeGerberSet(name, entries) {
  return {
    name,
    isGerberSet: true,
    files: entries.map(([fname, text]) => makeFile(fname, text)),
  };
}

const processor = loadProcessor();

// ── 1. Excellon M71 / M72 body unit commands & routed slots ─────────────────

test('parseExcellonDrill handles M71 metric body units, G85 linear slots, and G01/M15 routed slots', async () => {
  const drl = [
    'M48',
    'T01C1.000',
    'T02C2.000',
    '%',
    'M71',
    'T01',
    'X10000Y20000',
    'X15000Y20000G85X25000Y20000',
    'T02',
    'G00X30000Y10000',
    'M15',
    'G01X45000Y10000',
    'G02X45000Y20000A5000',
    'M16',
    'G05',
    'X50000Y30000',
    'M30',
  ].join('\n');

  const res = await processor.parseFabricationFile(makeGerberSet('slots_m71', [['slots.drl', drl]]));
  assert.equal(res.pcb.layers.length, 1);
  const drill = res.pcb.layers[0];
  assert.equal(drill.group, 'drill');

  // M71 sets decDigits = 3 (mm): X10000Y20000 -> (10, 20), X50000Y30000 -> (50, 30)
  assert.equal(drill.pads.length, 2);
  assert.equal(drill.pads[0][0], 10);
  assert.equal(drill.pads[0][1], 20);
  assert.equal(drill.pads[0][3], 1);
  assert.equal(drill.pads[1][0], 50);
  assert.equal(drill.pads[1][1], 30);
  assert.equal(drill.pads[1][3], 2);

  // G85 slot (15,20)->(25,20) width 1mm + G01/M15 routed slot (30,10)->(45,10) width 2mm
  assert.equal(drill.lines.length, 2);
  assert.deepEqual(Array.from(drill.lines[0]), [15, 20, 25, 20, 1, 0]);
  assert.deepEqual(Array.from(drill.lines[1]), [30, 10, 45, 10, 2, 0]);

  // G02 arc (45,10)->(45,20) R=5mm -> semicircle centered at (45,15), CW (cw=1)
  assert.equal(drill.arcs.length, 1);
  assert.deepEqual(Array.from(drill.arcs[0]), [45, 10, 45, 20, 45, 15, 1, 2, 0]);
});

test('parseExcellonDrill handles M72 inch body units and rescales header tools', async () => {
  const drl = [
    'M48',
    'T01C0.100',
    '%',
    'M72',
    'T01',
    'X10000Y20000',
    'X10000Y10000G85X20000Y10000',
    'M30',
  ].join('\n');

  const res = await processor.parseFabricationFile(makeGerberSet('slots_m72', [['inch.drl', drl]]));
  const drill = res.pcb.layers[0];
  // M72 sets scale = 25.4, decDigits = 4 -> X10000 = 1.0 in = 25.4 mm, Y20000 = 2.0 in = 50.8 mm
  assert.equal(drill.pads.length, 1);
  assert.ok(Math.abs(drill.pads[0][0] - 25.4) < 1e-3);
  assert.ok(Math.abs(drill.pads[0][1] - 50.8) < 1e-3);
  assert.ok(Math.abs(drill.pads[0][3] - 2.54) < 1e-3);
  assert.equal(drill.lines.length, 1);
  assert.ok(Math.abs(drill.lines[0][0] - 25.4) < 1e-3);
  assert.ok(Math.abs(drill.lines[0][2] - 50.8) < 1e-3);
});

// ── 2. Gerber X2 TF.FileFunction drill layer spans ──────────────────────────

test('parseGerberFile maps TF.FileFunction blind and buried drill spans to sorted copper layer names', async () => {
  const makeCopper = (tf, x) => [
    `%TF.FileFunction,${tf}*%`,
    '%FSLAX36Y36*%',
    '%MOMM*%',
    '%ADD10C,1.0*%',
    'D10*',
    `X${x}000000Y10000000D03*`,
    'M02*',
  ].join('\n');

  const makeDrill = (tf, x, y) => [
    'M48',
    `;TF.FileFunction,${tf}`,
    'METRIC,TZ',
    'T01C0.3',
    '%',
    'T01',
    `X${x}000Y${y}000`,
    'M30',
  ].join('\n');

  const set = makeGerberSet('hdi_4layer', [
    ['board-F_Cu.gbr', makeCopper('Copper,L1,Top', 10)],
    ['board-In1_Cu.gbr', makeCopper('Copper,L2,Inr', 10)],
    ['board-In2_Cu.gbr', makeCopper('Copper,L3,Inr', 10)],
    ['board-B_Cu.gbr', makeCopper('Copper,L4,Bot', 10)],
    ['board-L1_L2-Blind.drl', makeDrill('Plated,1,2,Blind', 10, 10)],
    ['board-L2_L3-Buried.drl', makeDrill('Plated,2,3,Buried', 10, 10)],
    ['board-PTH.drl', makeDrill('Plated,1,4,PTH', 20, 10)],
    ['board-Legacy.drl', [
      'M48', 'METRIC,TZ', 'T01C0.5', '%', 'T01', 'X30000Y10000', 'M30',
    ].join('\n')],
  ]);

  const res = await processor.parseFabricationFile(set);
  const byName = new Map(res.pcb.layers.map((l) => [l.name, l]));

  const blind = byName.get('board-L1_L2-Blind');
  assert.ok(blind);
  assert.equal(blind.start_layer, 'board-F_Cu');
  assert.equal(blind.end_layer, 'board-In1_Cu');

  const buried = byName.get('board-L2_L3-Buried');
  assert.ok(buried);
  assert.equal(buried.start_layer, 'board-In1_Cu');
  assert.equal(buried.end_layer, 'board-In2_Cu');

  const pth = byName.get('board-PTH');
  assert.ok(pth);
  assert.equal(pth.start_layer, 'board-F_Cu');
  assert.equal(pth.end_layer, 'board-B_Cu');

  const legacy = byName.get('board-Legacy');
  assert.ok(legacy);
  assert.equal(legacy.start_layer, '');
  assert.equal(legacy.end_layer, '');
});

// ── 3. Profile contour nesting (chainProfileSegments) ───────────────────────

test('chainProfileSegments marks 20x20 inner cutout as i: 0 inside 100x100 outer board (i: 1)', async () => {
  const rectCmds = (x0, y0, x1, y1) => [
    `X${x0}000000Y${y0}000000D02*`,
    `X${x1}000000Y${y0}000000D01*`,
    `X${x1}000000Y${y1}000000D01*`,
    `X${x0}000000Y${y1}000000D01*`,
    `X${x0}000000Y${y0}000000D01*`,
  ];

  // Outer 100x100 (0..100) + same-wound inner cutout 20x20 (40..60)
  const edgeCuts = [
    '%TF.FileFunction,Profile,NP*%',
    '%FSLAX36Y36*%',
    '%MOMM*%',
    '%ADD10C,0.1*%',
    'D10*',
    ...rectCmds(0, 0, 100, 100),
    ...rectCmds(40, 40, 60, 60),
    'M02*',
  ].join('\n');

  const res = await processor.parseFabricationFile(makeGerberSet('cutout_board', [['Edge_Cuts.gm1', edgeCuts]]));
  assert.equal(res.pcb.profile.length, 2);
  assert.deepEqual(Array.from(res.pcb.profile, (c) => c.i), [1, 0]);
});

test('chainProfileSegments handles island-in-cutout (3 levels) and inner-first contour order', async () => {
  const rectCmds = (x0, y0, x1, y1) => [
    `X${x0}000000Y${y0}000000D02*`,
    `X${x1}000000Y${y0}000000D01*`,
    `X${x1}000000Y${y1}000000D01*`,
    `X${x0}000000Y${y1}000000D01*`,
    `X${x0}000000Y${y0}000000D01*`,
  ];

  // Put cutout FIRST, then island inside cutout, then outer board LAST
  const edgeCuts = [
    '%TF.FileFunction,Profile,NP*%',
    '%FSLAX36Y36*%',
    '%MOMM*%',
    '%ADD10C,0.1*%',
    'D10*',
    ...rectCmds(20, 20, 80, 80), // depth 1 -> i: 0
    ...rectCmds(45, 45, 55, 55), // depth 2 -> i: 1
    ...rectCmds(0, 0, 100, 100), // depth 0 -> i: 1
    'M02*',
  ].join('\n');

  const res = await processor.parseFabricationFile(makeGerberSet('nested_board', [['Edge_Cuts.gm1', edgeCuts]]));
  assert.equal(res.pcb.profile.length, 3);
  assert.deepEqual(Array.from(res.pcb.profile, (c) => c.i), [0, 1, 1]);
});

// ── 4. viewer_ui.py 2D evenodd fills & 3D span-aware drill logic ────────────

test('viewer_ui.py uses evenodd for both 2D profile fills and resolves 3D drill spans accurately', () => {
  const uiSrc = fs.readFileSync(viewerUiPath, 'utf8');

  // Verify both 2D profile fills use 'evenodd'
  const profileFillMatches = uiSrc.match(/if \(state\.objects\.filledShapes\) ctx\.fill\('evenodd'\);/g) || [];
  assert.equal(profileFillMatches.length, 2, 'Expected both 2D profile renderers to call ctx.fill(\'evenodd\')');

  // Extract resolvePcb3dDrillSpan and verify span math on a 4-layer stackup
  const fnMatch = uiSrc.match(/function resolvePcb3dDrillSpan\(lyr, drillStack\) \{[\s\S]*?\n  \}/);
  assert.ok(fnMatch, 'Expected resolvePcb3dDrillSpan in source/viewer_ui.py');
  const resolvePcb3dDrillSpan = vm.runInNewContext(`(${fnMatch[0]})`, { Map, Math, String });

  const zTop = 0.8;
  const zBot = -0.8;
  const thick = zTop - zBot;
  const zIn1 = zTop - thick * (1 / 3);
  const zIn2 = zTop - thick * (2 / 3);
  const copperStackByName = new Map([
    ['F_Cu', { idx: 0, z: zTop }],
    ['f_cu', { idx: 0, z: zTop }],
    ['In1_Cu', { idx: 1, z: zIn1 }],
    ['in1_cu', { idx: 1, z: zIn1 }],
    ['In2_Cu', { idx: 2, z: zIn2 }],
    ['in2_cu', { idx: 2, z: zIn2 }],
    ['B_Cu', { idx: 3, z: zBot }],
    ['b_cu', { idx: 3, z: zBot }],
  ]);
  const drillStack = { copperStackByName, topIdx: 0, botIdx: 3, zTop, zBot };

  // Blind L1-L2 via punches only idx 0 and 1, barrel spans [zIn1, zTop]
  const blind = resolvePcb3dDrillSpan({ start_layer: 'F_Cu', end_layer: 'In1_Cu' }, drillStack);
  assert.equal(blind.startIdx, 0);
  assert.equal(blind.endIdx, 1);
  assert.ok(Math.abs(blind.zStart - zIn1) < 1e-6);
  assert.ok(Math.abs(blind.zEnd - zTop) < 1e-6);
  assert.equal(blind.isThrough, false);

  // Buried L2-L3 via punches only idx 1 and 2, barrel spans [zIn2, zIn1]
  const buried = resolvePcb3dDrillSpan({ start_layer: 'In1_Cu', end_layer: 'In2_Cu' }, drillStack);
  assert.equal(buried.startIdx, 1);
  assert.equal(buried.endIdx, 2);
  assert.ok(Math.abs(buried.zStart - zIn2) < 1e-6);
  assert.ok(Math.abs(buried.zEnd - zIn1) < 1e-6);
  assert.equal(buried.isThrough, false);

  // Missing or unresolved span falls back to full-board through-hole
  const missing = resolvePcb3dDrillSpan({ start_layer: '', end_layer: '' }, drillStack);
  assert.equal(missing.startIdx, 0);
  assert.equal(missing.endIdx, 3);
  assert.equal(missing.zStart, zBot);
  assert.equal(missing.zEnd, zTop);
  assert.equal(missing.isThrough, true);

  const unresolved = resolvePcb3dDrillSpan({ start_layer: 'UNKNOWN_L1', end_layer: 'In1_Cu' }, drillStack);
  assert.equal(unresolved.startIdx, 0);
  assert.equal(unresolved.endIdx, 3);
  assert.equal(unresolved.zStart, zBot);
  assert.equal(unresolved.zEnd, zTop);
  assert.equal(unresolved.isThrough, true);

  // Verify stacked microvia deduplication key includes zKey and MAX_BARRELS = 4000 is preserved
  assert.match(uiSrc, /const MAX_BARRELS = 4000;/);
  assert.match(uiSrc, /const hk = `\$\{Math\.round\(p\[0\] \* 20\)\},\$\{Math\.round\(p\[1\] \* 20\)\},\$\{zKey\}`;/);
});
