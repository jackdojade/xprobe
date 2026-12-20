"""Regression tests for 3D mesh VBO batching and indexed highlight slices."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


NODE_TEST_DRIVER = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const html = fs.readFileSync(0, 'utf8');
const startMarker = '  const v3d = {';
const endMarker = '  function step3dAnimation(ts) {';
const startIdx = html.indexOf(startMarker);
const endIdx = html.indexOf(endMarker, startIdx);
assert.ok(startIdx >= 0 && endIdx > startIdx, 'Could not locate 3D WebGL section in viewer HTML');
const snippet = html.slice(startIdx, endIdx);

function createHarness(opts = {}) {
  const isWebGL2 = opts.isWebGL2 !== undefined ? opts.isWebGL2 : true;
  const hasUintExt = opts.hasUintExt !== undefined ? opts.hasUintExt : false;
  let nextBufId = 1;
  const liveBuffers = new Set();
  const bufferUploads = new Map();
  let boundArrayBuf = null;
  let boundElemBuf = null;
  let contextLost = false;
  let boardVis = true;

  const stats = {
    createBuffer: 0,
    deleteBuffer: 0,
    drawCalls: 0,
    glCalls: 0,
    trianglesDrawn: 0,
    draws: [],
  };
  const uniforms = {
    uColor: null,
    uHighlight: null,
    uDim: null,
    uUseVCol: null,
    uXray: null,
  };
  let depthMaskState = true;
  let blendState = false;

  const resetFrameStats = () => {
    stats.drawCalls = 0;
    stats.glCalls = 0;
    stats.trianglesDrawn = 0;
    stats.draws = [];
  };

  const track = (fn) => (...args) => {
    stats.glCalls++;
    return fn(...args);
  };

  const gl = {
    ARRAY_BUFFER: 0x8892,
    ELEMENT_ARRAY_BUFFER: 0x8893,
    STATIC_DRAW: 0x88E4,
    DYNAMIC_DRAW: 0x88E8,
    FLOAT: 0x1406,
    UNSIGNED_SHORT: 0x1403,
    UNSIGNED_INT: 0x1405,
    TRIANGLES: 0x0004,
    LINES: 0x0001,
    DEPTH_TEST: 0x0B71,
    LEQUAL: 0x0203,
    BLEND: 0x0BE2,
    SRC_ALPHA: 0x0302,
    ONE_MINUS_SRC_ALPHA: 0x0303,
    POLYGON_OFFSET_FILL: 0x8037,
    COLOR_BUFFER_BIT: 0x4000,
    DEPTH_BUFFER_BIT: 0x0100,
    VERTEX_SHADER: 0x8B31,
    FRAGMENT_SHADER: 0x8B30,
    COMPILE_STATUS: 0x8B81,
    LINK_STATUS: 0x8B82,
    TEXTURE0: 0x84C0,
    TEXTURE_2D: 0x0DE1,
    isContextLost: () => contextLost,
    getExtension: (name) => (name === 'OES_element_index_uint' && hasUintExt ? {} : null),
    getParameter: () => 1,
    createShader: () => ({}),
    shaderSource: () => {},
    compileShader: () => {},
    getShaderParameter: () => true,
    getShaderInfoLog: () => '',
    deleteShader: () => {},
    createProgram: () => ({}),
    attachShader: () => {},
    linkProgram: () => {},
    getProgramParameter: () => true,
    getProgramInfoLog: () => '',
    deleteProgram: () => {},
    getAttribLocation: (_p, name) => ({ aPos: 0, aNorm: 1, aVCol: 2, aUV: 3 }[name] ?? 0),
    getUniformLocation: (_p, name) => ({ name }),
    createBuffer: track(() => {
      const id = nextBufId++;
      liveBuffers.add(id);
      stats.createBuffer++;
      return { id };
    }),
    deleteBuffer: track((b) => {
      if (b && liveBuffers.has(b.id)) {
        liveBuffers.delete(b.id);
        bufferUploads.delete(b.id);
        stats.deleteBuffer++;
      }
    }),
    bindBuffer: track((target, buf) => {
      if (target === 0x8892) boundArrayBuf = buf;
      if (target === 0x8893) boundElemBuf = buf;
    }),
    bufferData: track((target, data) => {
      const buf = target === 0x8892 ? boundArrayBuf : boundElemBuf;
      if (buf && data) bufferUploads.set(buf.id, data);
    }),
    enableVertexAttribArray: track(() => {}),
    disableVertexAttribArray: track(() => {}),
    vertexAttribPointer: track(() => {}),
    vertexAttrib3f: track(() => {}),
    useProgram: track(() => {}),
    uniformMatrix4fv: track(() => {}),
    uniform4f: track((loc, r, g, b, a) => {
      if (loc && loc.name === 'uColor') uniforms.uColor = [r, g, b, a];
    }),
    uniform3f: track(() => {}),
    uniform1f: track((loc, v) => {
      if (loc && loc.name in uniforms) uniforms[loc.name] = v;
    }),
    uniform1i: track(() => {}),
    viewport: track(() => {}),
    clearColor: track(() => {}),
    clear: track(() => {}),
    enable: track((cap) => { if (cap === 0x0BE2) blendState = true; }),
    disable: track((cap) => { if (cap === 0x0BE2) blendState = false; }),
    depthFunc: track(() => {}),
    depthMask: track((flag) => { depthMaskState = Boolean(flag); }),
    blendFunc: track(() => {}),
    polygonOffset: track(() => {}),
    activeTexture: track(() => {}),
    bindTexture: track(() => {}),
    drawElements: track((mode, cnt, type, byteOffset) => {
      stats.drawCalls++;
      if (mode === 0x0004) stats.trianglesDrawn += cnt / 3;
      stats.draws.push({
        kind: 'elements',
        mode,
        count: cnt,
        type,
        byteOffset,
        uColor: uniforms.uColor ? uniforms.uColor.slice() : null,
        uHighlight: uniforms.uHighlight,
        uDim: uniforms.uDim,
        uUseVCol: uniforms.uUseVCol,
        depthMask: depthMaskState,
        blend: blendState,
      });
    }),
    drawArrays: track((mode, first, cnt) => {
      stats.drawCalls++;
      if (mode === 0x0004) stats.trianglesDrawn += cnt / 3;
      stats.draws.push({
        kind: 'arrays',
        mode,
        first,
        count: cnt,
        uHighlight: uniforms.uHighlight,
        uDim: uniforms.uDim,
        depthMask: depthMaskState,
        blend: blendState,
      });
    }),
  };

  class FakeWebGL2 {}
  if (isWebGL2) {
    Object.setPrototypeOf(gl, FakeWebGL2.prototype);
  }

  const canvas = {
    width: 1280,
    height: 720,
    addEventListener: () => {},
    getContext: (kind) => {
      if (isWebGL2 && kind === 'webgl2') return gl;
      if (!isWebGL2 && kind === 'webgl') return gl;
      return null;
    },
  };

  const sandbox = {
    console,
    Math,
    Float32Array,
    Uint16Array,
    Uint32Array,
    Set,
    Map,
    Array,
    Object,
    Number,
    String,
    Boolean,
    Infinity,
    isFinite,
    performance: { now: () => 0 },
    setTimeout: () => 0,
    clearTimeout: () => {},
    requestAnimationFrame: () => 0,
    cancelAnimationFrame: () => {},
    WebGL2RenderingContext: FakeWebGL2,
    window: { devicePixelRatio: 1 },
    document: {
      documentElement: { getAttribute: () => 'dark' },
      createElement: () => canvas,
    },
    CP_DATA: {},
    state: { selection: [] },
    Q_TOP: [0, 0, 0, 1],
    Q_BOT: [1, 0, 0, 0],
    Q_ISO: [0, 0, 0, 1],
    V3D_BOARD_KEY: '__board_substrate__',
    V3D_VIEWCUBE_TARGETS: {},
    view3dCanvas: canvas,
    view3dVp: {
      closest: () => null,
      offsetParent: {},
      getBoundingClientRect: () => ({ width: 1280, height: 720, left: 0, top: 0 }),
    },
    view3dEmpty: null,
    view3dShowModelWrap: null,
    view3dShowModelChk: null,
    view3dNetFilter: null,
    view3dNetsList: null,
    kcCompFilter: null,
    kcCompList: null,
    view3dCompFilter: null,
    view3dCompList: null,
    arCompFilter: null,
    arCompList: null,
    view3dFooter: null,
    view3dProps: null,
    view3dPropsType: null,
    view3dOrbitBtn: null,
    view3dPanBtn: null,
    view3dXrayBtn: null,
    view3dXrayChk: null,
    view3dLayersPanel: null,
    view3dLayersList: null,
    view3dSeg: null,
    view3dIsoBtn: null,
    view3dViewCube: null,
    view3dVcIso: null,
    view3dVcCube: null,
    view3dVcWrap: null,
    _v3dViewMat: new Float32Array(16),
    _v3dPMat: new Float32Array(16),
    _v3dOMat: new Float32Array(16),
    _v3dProjMat: new Float32Array(16),
    _v3dMvpMat: new Float32Array(16),
    _v3dInvMat: new Float32Array(16),
    _v3dBoxVerts: new Float32Array(72),
    qRotVec: (_q, v) => v.slice(),
    qNorm: (q) => q,
    qMul: (a) => a,
    qFromAxisAngle: () => [0, 0, 0, 1],
    getDataCapabilities: () => ({ hasPcb: false }),
    render3dPcbLayersPanel: () => {},
    render3dProperties: () => {},
    render3dComponentList: () => {},
    render3dNetsList: () => {},
    set3dAppTab: () => {},
    update3dFooter: () => {},
    update3dViewCube: () => {},
    update3dModeButtons: () => {},
    fit3dCamera: () => {},
    sync3dSelection: () => {},
    request3dRender: () => {},
    render3dRulerOverlay: () => {},
    buildPcb3dScene: () => {},
    is3dLayerVis: (k) => (k === '__board_substrate__' ? boardVis : true),
    getTopCopperName: () => '',
    getBotCopperName: () => '',
    ownGet: (obj, k) => (obj && Object.prototype.hasOwnProperty.call(obj, k) ? obj[k] : undefined),
    getCached3dRect: () => ({ width: 1280, height: 720, left: 0, top: 0 }),
    refresh3dVpRect: () => ({ width: 1280, height: 720, left: 0, top: 0 }),
    compByRef: null,
    netNameToIdx: null,
  };

  vm.createContext(sandbox);
  vm.runInContext(
    snippet + '\nthis.__exports = { v3d, init3dWebGL, upload3dModel, render3dFrame, dispose3dGpuMeshes, has3dScene, recover3dViewer, build3dMeshBatches, compute3dComplementRanges };',
    sandbox
  );

  return {
    ...sandbox.__exports,
    gl,
    stats,
    liveBuffers,
    bufferUploads,
    resetFrameStats,
    setContextLost: (v) => { contextLost = v; },
    setBoardVis: (v) => { boardVis = v; },
  };
}

function makeTriMesh(refdes, isBoard, color, opts = {}) {
  const numTris = opts.numTris || 2;
  const indexed = opts.indexed !== undefined ? opts.indexed : true;
  const vCount = indexed ? numTris + 2 : numTris * 3;
  const positions = new Float32Array(vCount * 3);
  const normals = new Float32Array(vCount * 3);
  for (let i = 0; i < vCount; i++) {
    positions[i * 3] = i;
    positions[i * 3 + 1] = i * 0.5;
    positions[i * 3 + 2] = 0;
    normals[i * 3 + 2] = 1;
  }
  let indices = null;
  if (indexed) {
    indices = new Uint32Array(numTris * 3);
    for (let t = 0; t < numTris; t++) {
      indices[t * 3] = 0;
      indices[t * 3 + 1] = t + 1;
      indices[t * 3 + 2] = t + 2;
    }
  }
  return {
    name: refdes || (isBoard ? 'Board' : 'Part'),
    refdes,
    isBoard,
    color,
    positions,
    normals,
    indices,
    colors: opts.colors || null,
    bbox: [0, 0, 0, 1, 1, 1],
    triCount: numTris,
  };
}

const results = {};

// 1. Dense IDFv3 (3001 meshes) & GLB (6000 meshes) batching + draw-call limits
{
  const h = createHarness({ isWebGL2: true });
  h.init3dWebGL();
  const baseBufs = h.liveBuffers.size; // boxVbo

  // IDFv3: 1 board + 2000 holes + 1000 components = 3001 meshes
  const idfMeshes = [makeTriMesh('', true, [0.12, 0.42, 0.24, 1], { indexed: false, numTris: 12 })];
  const idfComps = [];
  for (let i = 0; i < 2000; i++) idfMeshes.push(makeTriMesh('', false, [0.8, 0.7, 0.3, 1], { indexed: false, numTris: 4 }));
  for (let i = 0; i < 1000; i++) {
    const ref = `U${i + 1}`;
    idfMeshes.push(makeTriMesh(ref, false, [0.2, 0.2, 0.25, 1], { indexed: false, numTris: 12 }));
    idfComps.push({ refdes: ref, bbox: [0, 0, 0, 1, 1, 1], center: [0.5, 0.5, 0.5], side: 'top' });
  }
  h.stats.createBuffer = 0;
  h.upload3dModel({ meshes: idfMeshes, components: idfComps, bbox: { size: [100, 100, 5], center: [50, 50, 2.5] } });
  const idfVbos = h.stats.createBuffer;
  assert.ok(idfVbos <= 8, `IDFv3 VBO count expected <= 8, got ${idfVbos}`);
  assert.strictEqual(h.has3dScene(), true);

  // Verify CPU geometry released while metadata remains
  assert.strictEqual(idfMeshes[0].positions, null);
  assert.strictEqual(idfMeshes[0].normals, null);
  assert.strictEqual(idfMeshes[0].colors, null);
  assert.strictEqual(idfMeshes[0].indices, null);
  assert.strictEqual(idfMeshes[0].isBoard, true);
  assert.ok(Array.isArray(idfMeshes[0].bbox));

  h.resetFrameStats();
  h.render3dFrame();
  assert.ok(h.stats.drawCalls <= 2, `IDFv3 idle draw calls expected <= 2, got ${h.stats.drawCalls}`);
  assert.ok(h.stats.glCalls < 40, `IDFv3 idle GL calls expected < 40, got ${h.stats.glCalls}`);
  assert.strictEqual(h.stats.trianglesDrawn, 12 + 2000 * 4 + 1000 * 12);

  // GLB: 2000 components * 3 color buckets = 6000 meshes
  const glbMeshes = [];
  const glbComps = [];
  for (let i = 0; i < 2000; i++) {
    const ref = `R${i + 1}`;
    for (let b = 0; b < 3; b++) {
      glbMeshes.push(makeTriMesh(ref, false, [0.2 * (b + 1), 0.3, 0.4, 1], { indexed: true, numTris: 4 }));
    }
    glbComps.push({ refdes: ref, bbox: [0, 0, 0, 1, 1, 1], center: [0.5, 0.5, 0.5], side: 'top' });
  }
  h.stats.createBuffer = 0;
  h.upload3dModel({ meshes: glbMeshes, components: glbComps, bbox: { size: [100, 100, 5], center: [50, 50, 2.5] } });
  const glbVbos = h.stats.createBuffer;
  assert.ok(glbVbos <= 8, `GLB VBO count expected <= 8, got ${glbVbos}`);
  // Coalesced refRanges: each component has 3 buckets -> 1 contiguous slice of 12 tris = 36 indices
  assert.strictEqual(h.v3d.refRanges['R100'].length, 1);
  assert.strictEqual(h.v3d.refRanges['R100'][0].indexCount, 36);

  h.resetFrameStats();
  h.render3dFrame();
  assert.ok(h.stats.drawCalls <= 2, `GLB idle draw calls expected <= 2, got ${h.stats.drawCalls}`);
  assert.ok(h.stats.glCalls < 40, `GLB idle GL calls expected < 40, got ${h.stats.glCalls}`);
  assert.strictEqual(h.stats.trianglesDrawn, 2000 * 3 * 4);

  // Dispose and verify zero GPU buffer leaks
  h.dispose3dGpuMeshes();
  assert.strictEqual(h.liveBuffers.size, baseBufs, 'dispose3dGpuMeshes leaked GPU buffers');
  assert.strictEqual(h.v3d.gpuBatches.length, 0);
  assert.strictEqual(Object.keys(h.v3d.refRanges).length, 0);
  assert.strictEqual(h.has3dScene(), false);
  results.denseBatching = { idfVbos, glbVbos };
}

// 2. Vertex color baking (uniform & multiplied per-vertex colors) + alpha partitioning
{
  const h = createHarness({ isWebGL2: true });
  const m1 = makeTriMesh('U1', false, [0.5, 0.25, 1.0, 1.0], { indexed: false, numTris: 1 });
  const vCols = new Float32Array([0.5, 0.5, 0.5, 1.0, 0.0, 0.5, 0.2, 0.4, 0.6]);
  const m2 = makeTriMesh('U2', false, [0.8, 0.5, 0.5, 1.0], { indexed: false, numTris: 1, colors: vCols });
  const m3 = makeTriMesh('D1', false, [1.0, 0.2, 0.2, 0.5], { indexed: false, numTris: 1 }); // VRML alpha 0.5
  const { batches } = h.build3dMeshBatches([m1, m2, m3], true);
  assert.strictEqual(batches.length, 2, 'Expected 2 batches (alpha=1.0 and alpha=0.5)');
  const opaque = batches.find((b) => Math.abs(b.alpha - 1.0) < 1e-4);
  const trans = batches.find((b) => Math.abs(b.alpha - 0.5) < 1e-4);
  assert.ok(opaque && trans);
  // m1 is sorted before m2 ('U1' < 'U2'), first 3 verts are m1 uniform color
  assert.ok(Math.abs(opaque.colors[0] - 0.5) < 1e-5);
  assert.ok(Math.abs(opaque.colors[1] - 0.25) < 1e-5);
  assert.ok(Math.abs(opaque.colors[2] - 1.0) < 1e-5);
  // next 3 verts are m2 (vCols * [0.8, 0.5, 0.5])
  assert.ok(Math.abs(opaque.colors[9] - 0.4) < 1e-5);
  assert.ok(Math.abs(opaque.colors[10] - 0.25) < 1e-5);
  assert.ok(Math.abs(opaque.colors[11] - 0.25) < 1e-5);
  results.colorBaking = 'ok';
}

// 3. Complement range splitting, hover/selection dimming, X-ray depthMask, and boardSubVis toggling
{
  const h = createHarness({ isWebGL2: true });
  h.init3dWebGL();

  // Pure unit checks for compute3dComplementRanges
  const eqJson = (a, b) => assert.strictEqual(JSON.stringify(a), JSON.stringify(b));
  eqJson(h.compute3dComplementRanges(100, []), [[0, 100]]);
  eqJson(h.compute3dComplementRanges(100, [[20, 40]]), [[0, 20], [40, 60]]);
  eqJson(h.compute3dComplementRanges(100, [[0, 30], [70, 100]]), [[30, 40]]);
  eqJson(h.compute3dComplementRanges(100, [[40, 60], [20, 40]]), [[0, 20], [60, 40]]);
  eqJson(h.compute3dComplementRanges(100, [[0, 100]]), []);

  const model = {
    meshes: [
      makeTriMesh('', true, [0.1, 0.4, 0.2, 1], { numTris: 2 }),
      makeTriMesh('U1', false, [0.3, 0.3, 0.3, 1], { numTris: 2 }),
      makeTriMesh('U2', false, [0.4, 0.4, 0.4, 1], { numTris: 3 }),
      makeTriMesh('U3', false, [0.5, 0.5, 0.5, 1], { numTris: 4 }),
    ],
    components: [
      { refdes: 'U1', bbox: [0, 0, 0, 1, 1, 1], center: [0.5, 0.5, 0.5], side: 'top' },
      { refdes: 'U2', bbox: [0, 0, 0, 1, 1, 1], center: [0.5, 0.5, 0.5], side: 'top' },
      { refdes: 'U3', bbox: [0, 0, 0, 1, 1, 1], center: [0.5, 0.5, 0.5], side: 'top' },
    ],
    bbox: { size: [10, 10, 2], center: [5, 5, 1] },
  };
  h.upload3dModel(model);

  // Board visibility toggle skips board batch without rebuilding GPU buffers
  h.v3d.pcbScene = { bbox: model.bbox, innerSheets: [] }; // enable boardSubVis check
  h.v3d.pcbLayerVis['__board_substrate__'] = false;
  const bufsBefore = h.stats.createBuffer;
  h.resetFrameStats();
  h.render3dFrame();
  assert.strictEqual(h.stats.createBuffer, bufsBefore, 'Toggling boardSubVis must not rebuild GPU buffers');
  assert.strictEqual(h.stats.trianglesDrawn, 2 + 3 + 4, 'Hidden board triangles must not be drawn');
  h.v3d.pcbScene = null;
  h.v3d.pcbLayerVis['__board_substrate__'] = true;

  // Selection + Hover in X-ray mode (U2 selected, U3 hovered -> exact triangle count, no double-draw)
  h.v3d.cur.xray = 1.0;
  h.v3d.selectedRefs.add('U2');
  h.v3d.hoverRef = 'U3';
  h.resetFrameStats();
  h.render3dFrame();
  assert.strictEqual(h.stats.trianglesDrawn, 2 + 2 + 3 + 4, 'Exact triangle count with zero double-blending');
  const elemDraws = h.stats.draws.filter((d) => d.kind === 'elements');
  const hovDraw = elemDraws.find((d) => Math.abs(d.uHighlight - 0.45) < 1e-5);
  const selDraw = elemDraws.find((d) => Math.abs(d.uHighlight - 1.0) < 1e-5);
  const unselDraws = elemDraws.filter((d) => d.uHighlight === 0.0);
  assert.ok(hovDraw && Math.abs(hovDraw.uDim - 0.55) < 1e-5 && hovDraw.depthMask === false && hovDraw.blend === true);
  assert.ok(selDraw && selDraw.uDim === 0.0 && selDraw.depthMask === true && selDraw.blend === true);
  assert.ok(unselDraws.length >= 2 && unselDraws.every((d) => Math.abs(d.uDim - 0.55) < 1e-5 && d.depthMask === false));

  // Hovering an already-selected ref must NOT draw it twice
  h.v3d.hoverRef = 'U2';
  h.resetFrameStats();
  h.render3dFrame();
  assert.strictEqual(h.stats.trianglesDrawn, 2 + 2 + 3 + 4, 'Hover on selected ref must not double-draw');
  results.highlightAndXray = 'ok';
}

// 4. WebGL1 16-bit chunking (canUint32 === false)
{
  const h = createHarness({ isWebGL2: false, hasUintExt: false });
  h.init3dWebGL();

  // Multi-mesh overflow: 3 meshes of 30,000 verts each -> must split into 16-bit chunks <= 65,535 verts
  const meshes = [];
  for (let i = 0; i < 3; i++) {
    meshes.push(makeTriMesh(`C${i + 1}`, false, [0.5, 0.5, 0.5, 1], { indexed: true, numTris: 29998 }));
  }
  // Single oversized mesh: 70,000 verts -> must split into 16-bit indexed chunks
  meshes.push(makeTriMesh('BIG1', false, [0.9, 0.1, 0.1, 1], { indexed: true, numTris: 69998 }));

  h.upload3dModel({ meshes, components: [], bbox: { size: [10, 10, 2], center: [5, 5, 1] } });
  assert.ok(h.v3d.gpuBatches.length >= 5, `Expected >= 5 WebGL1 16-bit chunks, got ${h.v3d.gpuBatches.length}`);
  for (const b of h.v3d.gpuBatches) {
    assert.strictEqual(b.idxType, h.gl.UNSIGNED_SHORT, 'All WebGL1 chunks must use UNSIGNED_SHORT');
    assert.strictEqual(b.idxBytes, 2);
  }
  assert.ok(h.v3d.refRanges['BIG1'].length >= 4, 'Oversized mesh must register slices across all its chunks');

  h.resetFrameStats();
  h.render3dFrame();
  assert.strictEqual(h.stats.trianglesDrawn, 3 * 29998 + 69998);
  results.webgl1Chunking = { batchCount: h.v3d.gpuBatches.length };
}

// 5. Model reload & WebGL context loss recovery leak zero GPU buffers
{
  const h = createHarness({ isWebGL2: true });
  h.init3dWebGL();
  const baseBufs = h.liveBuffers.size;

  const makeSmallModel = () => ({
    meshes: [makeTriMesh('U1', false, [0.5, 0.5, 0.5, 1], { numTris: 4 })],
    components: [{ refdes: 'U1', bbox: [0, 0, 0, 1, 1, 1], center: [0.5, 0.5, 0.5], side: 'top' }],
    bbox: { size: [10, 10, 2], center: [5, 5, 1] },
  });

  h.upload3dModel(makeSmallModel());
  assert.strictEqual(h.liveBuffers.size, baseBufs + 4);
  h.upload3dModel(null);
  assert.strictEqual(h.liveBuffers.size, baseBufs, 'upload3dModel(null) must free all batch buffers');
  h.upload3dModel(makeSmallModel());
  assert.strictEqual(h.liveBuffers.size, baseBufs + 4, 'Reloading model must not leak buffers');

  // Simulate context loss and recovery
  h.setContextLost(true);
  h.recover3dViewer('test-context-lost');
  assert.strictEqual(h.v3d.gpuBatches.length, 0);
  assert.strictEqual(Object.keys(h.v3d.refRanges).length, 0);
  results.lifecycle = 'ok';
}

console.log(JSON.stringify(results));
"""


class ThreeDMeshBatchingTests(unittest.TestCase):
    def test_3d_mesh_batching_and_highlight_slices(self) -> None:
        node_bin = shutil.which("node")
        self.assertIsNotNone(node_bin, "Node.js is required to execute 3D batching behavioral tests")
        html = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        proc = subprocess.run(
            [node_bin, "-e", NODE_TEST_DRIVER],
            input=html,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"3D batching Node test driver failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout.strip())
        self.assertLessEqual(payload["denseBatching"]["idfVbos"], 8)
        self.assertLessEqual(payload["denseBatching"]["glbVbos"], 8)
        self.assertEqual(payload["colorBaking"], "ok")
        self.assertEqual(payload["highlightAndXray"], "ok")
        self.assertGreaterEqual(payload["webgl1Chunking"]["batchCount"], 5)
        self.assertEqual(payload["lifecycle"], "ok")


if __name__ == "__main__":
    unittest.main()
