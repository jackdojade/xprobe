import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { performance } from 'node:perf_hooks';

const repoRoot = path.resolve(import.meta.dirname, '..');
const processorPath = path.resolve(
  repoRoot,
  process.env.PROCESSOR_PATH || 'source/vendor/processor.js'
);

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
  assert.equal(typeof sandbox.__XPROBE_PROCESSOR__.parse3dModelFile, 'function');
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

const processor = loadProcessor();

// ── Malicious / DoS proof vectors ───────────────────────────────────────────

test('glTF cycle proof vector rejects cleanly in <1s without RangeError', async () => {
  const payload = JSON.stringify({
    meshes: [],
    scenes: [{ nodes: [0] }],
    nodes: [{ children: [0] }],
  });
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('cycle.gltf', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /cycle/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000, 'glTF cycle check took >= 1s');
});

test('glTF oversized accessor count rejects cleanly before allocation', async () => {
  const payload = JSON.stringify({
    buffers: [{ uri: 'data:application/octet-stream;base64,AAAA', byteLength: 3 }],
    bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: 3 }],
    accessors: [{ bufferView: 0, componentType: 5126, count: 500000000, type: 'VEC3' }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0 }],
  });
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('oom.gltf', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /accessor|limit/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000);
});

test('glTF accessor out-of-bounds bufferView rejects cleanly', async () => {
  const payload = JSON.stringify({
    buffers: [{ uri: 'data:application/octet-stream;base64,AAAAAAAAAAAAAAAA', byteLength: 12 }],
    bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: 12 }],
    accessors: [{ bufferView: 0, componentType: 5126, count: 100, type: 'VEC3' }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
    scenes: [{ nodes: [0] }],
    nodes: [{ mesh: 0 }],
  });
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('oob.gltf', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /exceeds buffer/i);
      return true;
    }
  );
});

test('PLY OOM proof vector rejects cleanly in <1s without RangeError', async () => {
  const payload = 'ply\nformat ascii 1.0\nelement vertex 500000000\nend_header\n';
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('oom.ply', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /vertex count|exceeds/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000, 'PLY OOM check took >= 1s');
});

test('PLY truncated ASCII EOF finishes safely in <1s', async () => {
  // Enough padding bytes to pass byte-length heuristic, but only 1 actual vertex line
  const padding = ' '.repeat(100);
  const payload = `ply\nformat ascii 1.0\nelement vertex 10\nproperty float x\nproperty float y\nproperty float z\nend_header\n0 0 0\n${padding}\n`;
  const t0 = performance.now();
  const model = await processor.parse3dModelFile(makeFile('truncated.ply', payload));
  assert.equal(model.format, 'PLY');
  assert.ok(performance.now() - t0 < 1000);
});

test('VRML 25-level DEF/USE DAG proof vector rejects cleanly in <1s', async () => {
  const lines = [
    '#VRML V2.0 utf8',
    'DEF N0 Shape { geometry IndexedFaceSet { coord Coordinate { point [ 0 0 0, 1 0 0, 0 1 0 ] } coordIndex [ 0 1 2 -1 ] } }',
  ];
  for (let i = 1; i <= 25; i++) {
    lines.push(`DEF N${i} Group { children [ USE N${i - 1} USE N${i - 1} ] }`);
  }
  const payload = lines.join('\n') + '\n';
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('dag.wrl', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /visit|vertex/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000, 'VRML DAG check took >= 1s');
});

test('VRML deep nesting rejects cleanly without RangeError', async () => {
  const depth = 200;
  const payload = '#VRML V2.0 utf8\n' + 'Group { children [ '.repeat(depth) + ' ] }'.repeat(depth);
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('deep.wrl', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /nesting depth/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000);
});

test('BREP Locations EOF proof vector rejects cleanly in <1s', async () => {
  const payload = 'Locations 1000000000\n';
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('eof.brep', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /Locations count/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000, 'BREP Locations check took >= 1s');
});

test('BREP truncated Locations under cap exits cleanly on EOF', async () => {
  const payload = 'Locations 5000\n';
  const t0 = performance.now();
  const model = await processor.parse3dModelFile(makeFile('trunc.brep', payload));
  assert.equal(model.format, 'BREP');
  assert.ok(performance.now() - t0 < 1000);
});

test('BREP excessive location power rejects cleanly in <1s', async () => {
  const payload = [
    'Locations 2',
    '1',
    '1 0 0 1',
    '0 1 0 0',
    '0 0 1 0',
    '2',
    '1 999999999 0',
  ].join('\n') + '\n';
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('pow.brep', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /power/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000);
});

test('STEP cyclic VERTEX_POINT proof vector rejects cleanly in <1s without RangeError', async () => {
  const payload = [
    'ISO-10303-21;',
    'HEADER;',
    "FILE_NAME('cycle.step','2026-01-01',(''),(''),'','','');",
    'ENDSEC;',
    'DATA;',
    "#1=VERTEX_POINT('',#1);",
    "#2=LINE('',#1,#1);",
    "#3=EDGE_CURVE('',#1,#1,#2,.T.);",
    "#4=ORIENTED_EDGE('',*,*,#3,.T.);",
    "#5=EDGE_LOOP('',(#4,#4,#4));",
    "#6=FACE_OUTER_BOUND('',#5,.T.);",
    "#7=ADVANCED_FACE('',(#6),#8,.T.);",
    "#9=SHAPE_REPRESENTATION('root',(#7),#10);",
    'ENDSEC;',
    'END-ISO-10303-21;',
  ].join('\n');
  const t0 = performance.now();
  await assert.rejects(
    () => processor.parse3dModelFile(makeFile('cycle.step', payload)),
    (err) => {
      assert.ok(err instanceof Error);
      assert.notEqual(err.name, 'RangeError');
      assert.match(err.message, /cycle/i);
      return true;
    }
  );
  assert.ok(performance.now() - t0 < 1000, 'STEP cycle check took >= 1s');
});

// ── Valid sample models for all 5 formats ───────────────────────────────────

test('valid glTF model parses and preserves geometry schema', async () => {
  const verts = new Float32Array([0, 0, 0, 10, 0, 0, 0, 0, -10]);
  const b64 = Buffer.from(verts.buffer).toString('base64');
  const gltf = {
    asset: { version: '2.0' },
    buffers: [{ uri: `data:application/octet-stream;base64,${b64}`, byteLength: verts.byteLength }],
    bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: verts.byteLength }],
    accessors: [{
      bufferView: 0,
      componentType: 5126,
      count: 3,
      type: 'VEC3',
      min: [0, 0, -10],
      max: [10, 0, 0],
    }],
    meshes: [{ name: 'SOIC8', primitives: [{ attributes: { POSITION: 0 } }] }],
    nodes: [{ name: 'U1', mesh: 0 }],
    scenes: [{ nodes: [0] }],
    scene: 0,
  };
  const model = await processor.parse3dModelFile(makeFile('board.gltf', JSON.stringify(gltf)));
  assert.equal(model.format, 'glTF');
  assert.equal(model.stats.triangles, 1);
  assert.equal(model.stats.vertices, 3);
  assert.equal(model.meshes.length, 1);
  assert.equal(model.components.length, 1);
  assert.equal(model.components[0].refdes, 'U1');
});

test('valid ASCII and binary PLY models parse correctly', async () => {
  const asciiPly = [
    'ply',
    'format ascii 1.0',
    'element vertex 3',
    'property float x',
    'property float y',
    'property float z',
    'element face 1',
    'property list uchar int vertex_indices',
    'end_header',
    '0 0 0',
    '10 0 0',
    '0 10 0',
    '3 0 1 2',
  ].join('\n') + '\n';
  const mAscii = await processor.parse3dModelFile(makeFile('board_ascii.ply', asciiPly));
  assert.equal(mAscii.format, 'PLY');
  assert.equal(mAscii.stats.triangles, 1);
  assert.equal(mAscii.stats.vertices, 3);

  const binHeader = Buffer.from([
    'ply',
    'format binary_little_endian 1.0',
    'element vertex 3',
    'property float x',
    'property float y',
    'property float z',
    'element face 1',
    'property list uchar int vertex_indices',
    'end_header',
    '',
  ].join('\n'), 'ascii');
  const binData = Buffer.alloc(3 * 12 + 1 + 3 * 4);
  binData.writeFloatLE(0, 0); binData.writeFloatLE(0, 4); binData.writeFloatLE(0, 8);
  binData.writeFloatLE(10, 12); binData.writeFloatLE(0, 16); binData.writeFloatLE(0, 20);
  binData.writeFloatLE(0, 24); binData.writeFloatLE(10, 28); binData.writeFloatLE(0, 32);
  binData.writeUInt8(3, 36);
  binData.writeInt32LE(0, 37); binData.writeInt32LE(1, 41); binData.writeInt32LE(2, 45);
  const mBin = await processor.parse3dModelFile(makeFile('board_bin.ply', Buffer.concat([binHeader, binData])));
  assert.equal(mBin.format, 'PLY');
  assert.equal(mBin.stats.triangles, 1);
  assert.equal(mBin.stats.vertices, 3);
});

test('valid VRML model with legitimate DEF/USE reuse parses correctly', async () => {
  const wrl = [
    '#VRML V2.0 utf8',
    'DEF PAD Shape {',
    '  appearance Appearance { material Material { diffuseColor 0.2 0.7 0.3 } }',
    '  geometry IndexedFaceSet {',
    '    coord Coordinate { point [ 0 0 0, 5 0 0, 0 5 0 ] }',
    '    coordIndex [ 0 1 2 -1 ]',
    '  }',
    '}',
    'Transform { translation 10 0 0 children [ USE PAD ] }',
  ].join('\n');
  const model = await processor.parse3dModelFile(makeFile('board.wrl', wrl));
  assert.equal(model.format, 'VRML');
  assert.equal(model.stats.triangles, 2);
  assert.equal(model.meshes.length, 1);
  assert.ok(model.bbox.max[0] >= 15 - 1e-3);
});

test('valid BREP model with Locations type 1 and type 2 parses correctly', async () => {
  // TShapes 8 down to 1:
  // 8: Ve (0,0,0), 7: Ve (10,0,0), 6: Ve (0,10,0)
  // 5: Ed (8->7), 4: Ed (7->6), 3: Ed (6->8)
  // 2: Wi (5,4,3)
  // 1: Fa (2) with location 2 (which is location 1 raised to power 3 -> translate x by 6)
  const brep = [
    'DBRep_DrawableShape',
    'Locations 2',
    '1',
    '1 0 0 2',
    '0 1 0 0',
    '0 0 1 0',
    '2',
    '1 3 0',
    'TShapes 8',
    'Ve',
    '1e-7',
    '0 0 0',
    '0 0',
    '0101101',
    '*',
    'Ve',
    '1e-7',
    '10 0 0',
    '0 0',
    '0101101',
    '*',
    'Ve',
    '1e-7',
    '0 10 0',
    '0 0',
    '0101101',
    '*',
    'Ed',
    '1e-7 1 1 0',
    '0',
    '0101000',
    '+8 0 -7 0 *',
    'Ed',
    '1e-7 1 1 0',
    '0',
    '0101000',
    '+7 0 -6 0 *',
    'Ed',
    '1e-7 1 1 0',
    '0',
    '0101000',
    '+6 0 -8 0 *',
    'Wi',
    '0101000',
    '+5 0 +4 0 +3 0 *',
    'Fa',
    '0 1e-7 0 0',
    '0101000',
    '+2 2 *',
  ].join('\n');
  const model = await processor.parse3dModelFile(makeFile('board.brep', brep));
  assert.equal(model.format, 'BREP');
  assert.equal(model.stats.triangles, 1);
  // Translated by 2 * 3 = 6 along X: min X should be 6, max X should be 16
  assert.ok(Math.abs(model.bbox.min[0] - 6) < 1e-3, `Expected min X ~6, got ${model.bbox.min[0]}`);
  assert.ok(Math.abs(model.bbox.max[0] - 16) < 1e-3, `Expected max X ~16, got ${model.bbox.max[0]}`);
});

test('valid STEP model with VERTEX_POINT and ADVANCED_FACE parses correctly', async () => {
  const step = [
    'ISO-10303-21;',
    'HEADER;',
    "FILE_NAME('board.step','2026-01-01',(''),(''),'','','');",
    'ENDSEC;',
    'DATA;',
    "#1=CARTESIAN_POINT('',(0.,0.,0.));",
    "#2=CARTESIAN_POINT('',(20.,0.,0.));",
    "#3=CARTESIAN_POINT('',(0.,15.,0.));",
    "#11=VERTEX_POINT('',#1);",
    "#12=VERTEX_POINT('',#2);",
    "#13=VERTEX_POINT('',#3);",
    "#21=LINE('',#1,#2);",
    "#22=LINE('',#2,#3);",
    "#23=LINE('',#3,#1);",
    "#31=EDGE_CURVE('',#11,#12,#21,.T.);",
    "#32=EDGE_CURVE('',#12,#13,#22,.T.);",
    "#33=EDGE_CURVE('',#13,#11,#23,.T.);",
    "#41=ORIENTED_EDGE('',*,*,#31,.T.);",
    "#42=ORIENTED_EDGE('',*,*,#32,.T.);",
    "#43=ORIENTED_EDGE('',*,*,#33,.T.);",
    "#50=EDGE_LOOP('',(#41,#42,#43));",
    "#60=FACE_OUTER_BOUND('',#50,.T.);",
    "#70=ADVANCED_FACE('',(#60),#80,.T.);",
    "#90=SHAPE_REPRESENTATION('board',(#70),#99);",
    'ENDSEC;',
    'END-ISO-10303-21;',
  ].join('\n');
  const model = await processor.parse3dModelFile(makeFile('board.step', step));
  assert.equal(model.format, 'STEP');
  assert.equal(model.stats.triangles, 1);
  assert.equal(model.meshes.length, 1);
  assert.ok(Math.abs(model.bbox.max[0] - 20) < 1e-3);
  assert.ok(Math.abs(model.bbox.max[1] - 15) < 1e-3);
});
