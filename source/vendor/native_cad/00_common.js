// ─────────────────────────────────────────────────────────────────────────────
// Native Open EDA CAD Parsers — Shared Runtime, Helpers, Budgets & Vector Font
// Loaded lazily into viewer/vendor/native_cad.js (cached in VENDOR_CACHE_NAME).
// ─────────────────────────────────────────────────────────────────────────────

const __ncHost = (global && global.__XPROBE_NATIVE_CAD__) || {};
const __ncHelpers = __ncHost.helpers || {};

const registerNativeCadParser = typeof __ncHost.registerParser === 'function'
  ? __ncHost.registerParser
  : function registerNativeCadParserNoop(id, spec) {
      if (__ncHost.parsers && typeof __ncHost.parsers.set === 'function') {
        __ncHost.parsers.set(id, { id, ...spec });
      }
    };

const isUnsafeKey = __ncHelpers.isUnsafeKey || ((k) => k === '__proto__' || k === 'constructor' || k === 'prototype');
const roundNum = __ncHelpers.roundNum || ((v, ndigits = 4) => {
  const f = Math.pow(10, ndigits);
  return Math.round(Number(v) * f) / f;
});
const createUnsupportedBinaryCadError = __ncHost.createUnsupportedBinaryCadError || ((message) => {
  const err = new Error(message);
  err.isUnsupportedBinaryCad = true;
  return err;
});
const isUnsupportedBinaryCadError = __ncHost.isUnsupportedBinaryCadError || ((err) => Boolean(err && err.isUnsupportedBinaryCad));
const createResourceLimitError = __ncHelpers.createResourceLimitError || ((message) => {
  const err = new Error(message);
  err.isResourceLimitError = true;
  return err;
});
const isResourceLimitError = __ncHelpers.isResourceLimitError || ((err) => Boolean(err && err.isResourceLimitError));

const COPPER_COLORS = __ncHelpers.COPPER_COLORS || [
  '#E03131', '#2F9E44', '#F08C00', '#7950F2',
  '#1098AD', '#1C7ED6', '#D6336C', '#5C940D',
];
const DRILL_COLORS = __ncHelpers.DRILL_COLORS || [
  '#E8590C', '#C2255C', '#9C36B5', '#099268', '#6741D9', '#0B7285',
];
const MISC_LAYER_COLORS = __ncHelpers.MISC_LAYER_COLORS || {};

const createNetRegistry = __ncHelpers.createNetRegistry;
const chainProfileSegments = __ncHelpers.chainProfileSegments;
const computePcbBbox = __ncHelpers.computePcbBbox;
const parseKicadSexprTree = __ncHelpers.parseKicadSexprTree;
const parseSimpleXml = __ncHelpers.parseSimpleXml;
const xmlChild = __ncHelpers.xmlChild;
const xmlChildren = __ncHelpers.xmlChildren;
const splitFootprintLib = __ncHelpers.splitFootprintLib;

// Shared security & resource budgets for native CAD parsers (Phase 2B reusable)
const NATIVE_CAD_BUDGETS = Object.freeze({
  MAX_CAD_FILE_BYTES: 128 * 1024 * 1024,
  MAX_STREAM_BYTES: 64 * 1024 * 1024,
  MAX_TEXT_BYTES: 64 * 1024 * 1024,
  MAX_CHAIN_SECTORS: 262144,
  MAX_DIR_ENTRIES: 65536,
  MAX_TREE_DEPTH: 64,
  MAX_RECORDS: 2000000,
  MAX_STRINGS: 2000000,
  MAX_FUTURE_DEPTH: 32,
  MAX_PAGE_OBJECTS: 500000,
  MAX_COMPANION_LIBS: 32,
  MAX_COMPANION_LIB_BYTES: 32 * 1024 * 1024,
});

function finalizeNativeSch(sourceName, sheets, schParts, schNetPins, meta = null) {
  const res = buildVectorSchematicResult(sourceName, sheets, schParts, schNetPins);
  if (meta && typeof meta === 'object') {
    if (Array.isArray(meta.warnings) && meta.warnings.length) res.warnings = meta.warnings.slice();
    if (meta.notice) res.notice = String(meta.notice);
  }
  return res;
}

// Clip a 2D polygon [[x, y], ...] against a convex clip polygon [[x, y], ...]
function clipPolygonToConvex(subjectPts, clipPts) {
  if (!Array.isArray(subjectPts) || subjectPts.length < 3 || !Array.isArray(clipPts) || clipPts.length < 3) {
    return [];
  }
  const c = clipPts.slice();
  if (c.length > 3 && Math.hypot(c[0][0] - c[c.length - 1][0], c[0][1] - c[c.length - 1][1]) < 1e-4) {
    c.pop();
  }
  if (c.length < 3) return [];
  let area2 = 0;
  for (let i = 0; i < c.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length];
    area2 += p[0] * q[1] - q[0] * p[1];
  }
  if (Math.abs(area2) <= 1e-4) return [];
  const sign = area2 >= 0 ? 1 : -1;
  let out = subjectPts;
  for (let i = 0; i < c.length && out.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length];
    const ex = q[0] - p[0], ey = q[1] - p[1];
    const next = [];
    const signedDist = (u) => sign * (ex * (u[1] - p[1]) - ey * (u[0] - p[0]));
    for (let j = 0; j < out.length; j++) {
      const u = out[j], v = out[(j + 1) % out.length];
      const d1 = signedDist(u), d2 = signedDist(v);
      if (d1 >= 0) next.push(u);
      if ((d1 >= 0) !== (d2 >= 0)) {
        const t = d1 / (d1 - d2);
        next.push([roundNum(u[0] + t * (v[0] - u[0])), roundNum(u[1] + t * (v[1] - u[1]))]);
      }
    }
    out = next;
  }
  return out;
}

// Smooth proportional single-stroke Hershey-style vector font (Apache-2.0 original geometry).
// Grid: y=0 baseline, y=10 cap height, y=6.8 x-height, y=-2.8 descender.
// Entry format: [advanceWidth, ...polylines] where each polyline is "x,y x,y ...".
// Calibrated to match KiCad Newstroke & EAGLE vector text proportions (lineH = 1.62 * sizeY).
const NATIVE_STROKE_FONT_DEF = Object.freeze({
  ' ': [4.6],
  '!': [3.4, '1.7,10 1.7,2.8', '1.7,0.9 1.7,0'],
  '"': [4.8, '1.4,10 1.4,6.9', '3.4,10 3.4,6.9'],
  '#': [8.4, '2.8,10 1.8,0', '6.6,10 5.6,0', '0.8,6.6 7.8,6.6', '0.5,3.4 7.5,3.4'],
  '$': [7.8, '3.9,11.2 3.9,-1.2', '6.6,8.4 5.9,9.3 4.4,9.8 3.2,9.8 1.9,9.3 1.2,8.4 1.2,7.2 1.8,6.3 2.9,5.7 5.0,4.8 6.1,4.1 6.7,3.1 6.7,1.9 6.0,0.9 4.6,0.3 3.1,0.3 1.7,0.9 1.0,1.9'],
  '%': [8.8, '1.2,0 7.6,10', '2.2,10 1.3,9.6 0.9,8.7 1.3,7.8 2.2,7.4 3.1,7.8 3.5,8.7 3.1,9.6 2.2,10', '6.6,2.6 5.7,2.2 5.3,1.3 5.7,0.4 6.6,0 7.5,0.4 7.9,1.3 7.5,2.2 6.6,2.6'],
  '&': [8.2, '7.4,0 2.0,6.6 1.5,7.8 1.8,9.0 2.8,9.8 4.1,10 5.3,9.5 5.8,8.4 5.5,7.2 4.6,6.1 1.6,3.5 1.0,2.2 1.3,0.9 2.3,0.1 3.7,0 5.1,0.5 6.4,1.8 7.4,3.8'],
  "'": [3.0, '1.5,10 1.5,7.0'],
  '(': [4.6, '3.2,10.6 2.0,8.7 1.3,6.4 1.3,3.6 2.0,1.3 3.2,-0.6'],
  ')': [4.6, '1.4,10.6 2.6,8.7 3.3,6.4 3.3,3.6 2.6,1.3 1.4,-0.6'],
  '*': [6.4, '3.2,8.4 3.2,2.4', '0.7,6.9 5.7,3.9', '0.7,3.9 5.7,6.9'],
  '+': [7.4, '3.7,8.2 3.7,1.8', '0.8,5.0 6.6,5.0'],
  ',': [3.4, '1.9,1.0 1.9,0 1.2,-1.6'],
  '-': [6.4, '1.0,4.6 5.4,4.6'],
  '.': [3.4, '1.7,0.8 1.7,0'],
  '/': [6.2, '0.8,-0.2 5.4,10.2'],
  '0': [7.8, '3.9,10 2.4,9.6 1.4,8.2 1.0,6.2 1.0,3.8 1.4,1.8 2.4,0.4 3.9,0 5.4,0.4 6.4,1.8 6.8,3.8 6.8,6.2 6.4,8.2 5.4,9.6 3.9,10', '2.9,5.0 4.9,5.0'],
  '1': [6.0, '1.4,8.1 2.4,8.8 3.5,10 3.5,0', '1.4,0 5.4,0'],
  '2': [7.6, '1.1,7.8 1.5,8.9 2.3,9.6 3.6,10 4.9,10 6.0,9.5 6.6,8.5 6.6,7.1 5.9,5.7 1.0,0 6.7,0'],
  '3': [7.6, '1.2,8.3 2.0,9.4 3.4,10 4.7,10 5.9,9.5 6.5,8.5 6.5,7.3 5.9,6.2 4.6,5.5 3.1,5.5', '4.6,5.5 6.0,4.8 6.7,3.5 6.7,2.1 6.0,0.8 4.7,0.1 3.3,0 1.9,0.5 1.0,1.5'],
  '4': [8.0, '5.4,0 5.4,10 0.8,3.1 7.2,3.1'],
  '5': [7.6, '6.3,10 1.6,10 1.2,5.6 2.3,6.3 3.8,6.5 5.2,6.1 6.3,5.0 6.7,3.5 6.5,1.9 5.5,0.6 4.0,0 2.4,0.1 1.1,1.0'],
  '6': [7.6, '6.0,8.8 5.2,9.7 3.9,10 2.7,9.7 1.6,8.7 1.1,6.9 1.0,3.6 1.5,1.6 2.6,0.4 4.0,0 5.4,0.4 6.4,1.5 6.7,3.1 6.3,4.7 5.3,5.8 3.9,6.1 2.4,5.7 1.4,4.6 1.0,3.6'],
  '7': [7.4, '0.9,10 6.6,10 2.7,0'],
  '8': [7.8, '3.9,5.4 2.4,5.8 1.5,6.7 1.4,8.0 2.0,9.2 3.2,9.9 4.6,9.9 5.8,9.2 6.4,8.0 6.3,6.7 5.4,5.8 3.9,5.4 2.2,4.8 1.2,3.7 1.0,2.3 1.5,1.0 2.7,0.2 3.9,0 5.1,0.2 6.3,1.0 6.8,2.3 6.6,3.7 5.6,4.8 3.9,5.4'],
  '9': [7.6, '6.6,6.4 6.2,5.2 5.2,4.2 3.7,3.9 2.3,4.2 1.3,5.3 1.0,6.9 1.3,8.5 2.4,9.6 3.8,10 5.2,9.6 6.2,8.4 6.6,6.4 6.5,3.1 5.9,1.3 4.8,0.3 3.5,0 2.2,0.3 1.4,1.2'],
  ':': [3.4, '1.7,6.2 1.7,5.4', '1.7,0.9 1.7,0.1'],
  ';': [3.4, '1.8,6.2 1.8,5.4', '1.9,1.0 1.9,0 1.2,-1.6'],
  '<': [7.0, '6.0,8.2 1.2,5.0 6.0,1.8'],
  '=': [7.2, '1.0,6.5 6.2,6.5', '1.0,3.5 6.2,3.5'],
  '>': [7.0, '1.0,8.2 5.8,5.0 1.0,1.8'],
  '?': [7.2, '1.1,7.9 1.5,9.0 2.5,9.8 3.8,10 5.1,9.7 6.0,8.9 6.2,7.6 5.7,6.4 4.4,5.4 3.6,4.6 3.5,3.0', '3.5,0.9 3.5,0'],
  '@': [9.6, '6.6,5.8 5.9,6.7 4.7,7.0 3.5,6.6 2.8,5.5 2.8,3.9 3.4,2.8 4.5,2.4 5.6,2.8 6.3,3.8', '6.6,6.9 6.2,2.9 6.6,2.4 7.5,2.6 8.3,3.7 8.6,5.4 8.2,7.4 7.2,8.9 5.5,9.8 3.7,9.9 2.0,9.1 1.0,7.5 0.6,5.3 1.0,3.0 2.2,1.2 4.0,0.3 6.0,0.2 7.5,0.8'],
  A: [8.4, '0.8,0 4.2,10 7.6,0', '2.1,3.3 6.3,3.3'],
  B: [8.2, '1.1,0 1.1,10 4.8,10 6.1,9.6 6.8,8.7 6.8,7.3 6.2,6.2 4.9,5.5 1.1,5.5', '4.9,5.5 6.4,4.9 7.1,3.7 7.1,2.0 6.4,0.8 5.0,0 1.1,0'],
  C: [8.2, '7.2,8.0 6.4,9.2 5.1,9.9 3.6,10 2.3,9.5 1.4,8.3 0.9,6.5 0.9,3.5 1.4,1.7 2.3,0.5 3.6,0 5.1,0.1 6.4,0.8 7.2,2.0'],
  D: [8.4, '1.1,0 1.1,10 4.2,10 5.8,9.5 6.9,8.2 7.3,6.2 7.3,3.8 6.9,1.8 5.8,0.5 4.2,0 1.1,0'],
  E: [7.6, '6.7,10 1.1,10 1.1,0 6.8,0', '1.1,5.2 5.4,5.2'],
  F: [7.2, '6.5,10 1.1,10 1.1,0', '1.1,5.2 5.2,5.2'],
  G: [8.6, '7.5,8.0 6.6,9.2 5.3,9.9 3.8,10 2.4,9.5 1.4,8.3 0.9,6.5 0.9,3.5 1.4,1.7 2.4,0.5 3.9,0 5.4,0.2 6.7,1.0 7.5,2.3 7.5,4.6 4.5,4.6'],
  H: [8.4, '1.1,0 1.1,10', '7.3,0 7.3,10', '1.1,5.2 7.3,5.2'],
  I: [4.2, '2.1,0 2.1,10', '1.1,10 3.1,10', '1.1,0 3.1,0'],
  J: [6.4, '5.2,10 5.2,2.6 4.8,1.2 3.9,0.3 2.7,0 1.6,0.4 0.9,1.4'],
  K: [8.2, '1.1,0 1.1,10', '7.1,10 1.1,3.7', '3.3,6.2 7.3,0'],
  L: [7.0, '1.1,10 1.1,0 6.4,0'],
  M: [9.8, '1.1,0 1.1,10 4.9,1.6 8.7,10 8.7,0'],
  N: [8.6, '1.1,0 1.1,10 7.5,0 7.5,10'],
  O: [8.8, '4.4,10 2.9,9.6 1.7,8.5 1.0,6.6 1.0,3.4 1.7,1.5 2.9,0.4 4.4,0 5.9,0.4 7.1,1.5 7.8,3.4 7.8,6.6 7.1,8.5 5.9,9.6 4.4,10'],
  P: [8.0, '1.1,0 1.1,10 4.8,10 6.1,9.5 6.9,8.4 6.9,6.8 6.1,5.7 4.8,5.1 1.1,5.1'],
  Q: [8.8, '4.4,10 2.9,9.6 1.7,8.5 1.0,6.6 1.0,3.4 1.7,1.5 2.9,0.4 4.4,0 5.9,0.4 7.1,1.5 7.8,3.4 7.8,6.6 7.1,8.5 5.9,9.6 4.4,10', '4.8,2.2 8.0,-0.4'],
  R: [8.2, '1.1,0 1.1,10 4.8,10 6.1,9.5 6.9,8.4 6.9,6.9 6.1,5.8 4.8,5.2 1.1,5.2', '4.2,5.2 7.1,0'],
  S: [7.8, '6.7,8.5 5.8,9.5 4.4,10 3.1,10 1.8,9.5 1.1,8.5 1.1,7.3 1.7,6.3 2.8,5.7 5.0,4.8 6.2,4.1 6.8,3.1 6.8,1.8 6.1,0.7 4.7,0.1 3.2,0 1.8,0.5 0.9,1.5'],
  T: [7.6, '0.6,10 7.0,10', '3.8,10 3.8,0'],
  U: [8.4, '1.1,10 1.1,3.2 1.5,1.5 2.6,0.4 4.2,0 5.8,0.4 6.9,1.5 7.3,3.2 7.3,10'],
  V: [8.2, '0.8,10 4.1,0 7.4,10'],
  W: [10.4, '0.7,10 2.8,0 5.2,7.4 7.6,0 9.7,10'],
  X: [8.0, '0.9,10 7.1,0', '7.1,10 0.9,0'],
  Y: [8.0, '0.8,10 4.0,4.8 7.2,10', '4.0,4.8 4.0,0'],
  Z: [7.6, '0.9,10 6.7,10 0.9,0 6.7,0'],
  '[': [4.6, '3.3,10.6 1.5,10.6 1.5,-0.6 3.3,-0.6'],
  '\\': [6.2, '0.8,10.2 5.4,-0.2'],
  ']': [4.6, '1.3,10.6 3.1,10.6 3.1,-0.6 1.3,-0.6'],
  '^': [6.4, '1.2,7.4 3.2,10 5.2,7.4'],
  '_': [7.4, '0.2,-1.0 7.2,-1.0'],
  '`': [3.8, '1.2,10.2 2.6,8.6'],
  a: [7.0, '1.5,5.6 2.3,6.5 3.6,6.8 4.8,6.5 5.6,5.5 5.8,4.0 5.8,0', '5.8,3.6 3.0,3.6 1.7,3.1 1.0,2.1 1.2,0.9 2.2,0.1 3.7,0 4.9,0.5 5.8,1.5'],
  b: [7.2, '1.2,10 1.2,0', '1.2,5.3 2.2,6.4 3.5,6.8 4.8,6.5 5.8,5.4 6.2,3.7 6.1,2.0 5.3,0.7 4.0,0 2.6,0.2 1.2,1.3'],
  c: [6.8, '5.8,5.4 4.9,6.4 3.6,6.8 2.4,6.4 1.4,5.3 1.0,3.4 1.4,1.5 2.4,0.4 3.6,0 4.9,0.4 5.8,1.4'],
  d: [7.2, '6.0,10 6.0,0', '6.0,5.3 5.0,6.4 3.7,6.8 2.4,6.5 1.4,5.4 1.0,3.7 1.1,2.0 1.9,0.7 3.2,0 4.6,0.2 6.0,1.3'],
  e: [7.0, '1.1,3.5 6.0,3.5 6.0,4.8 5.4,6.0 4.3,6.7 3.0,6.8 1.8,6.1 1.1,4.6 1.1,2.5 1.7,1.0 2.9,0.1 4.4,0.1 5.7,1.0'],
  f: [5.0, '4.3,9.6 3.5,10 2.5,9.7 2.0,8.7 2.0,0', '0.7,6.7 3.9,6.7'],
  g: [7.2, '6.0,6.7 6.0,-0.4 5.6,-1.8 4.6,-2.6 3.2,-2.8 1.8,-2.3 1.2,-1.5', '6.0,5.3 5.0,6.4 3.7,6.8 2.4,6.5 1.4,5.4 1.0,3.7 1.1,2.0 1.9,0.7 3.2,0 4.6,0.2 6.0,1.3'],
  h: [7.0, '1.2,10 1.2,0', '1.2,4.8 2.3,6.2 3.7,6.8 4.9,6.5 5.7,5.5 5.9,4.0 5.9,0'],
  i: [3.2, '1.6,6.7 1.6,0', '1.6,9.4 1.6,8.6'],
  j: [3.8, '2.3,6.7 2.3,-0.6 1.9,-1.9 1.0,-2.6 0.2,-2.6', '2.3,9.4 2.3,8.6'],
  k: [6.8, '1.2,10 1.2,0', '5.7,6.7 1.2,2.5', '2.8,4.0 5.9,0'],
  l: [3.4, '1.7,10 1.7,1.0 2.1,0.2 2.9,0'],
  m: [9.8, '1.2,6.7 1.2,0', '1.2,4.9 2.1,6.2 3.2,6.8 4.2,6.5 4.9,5.4 5.0,0', '5.0,4.9 5.9,6.2 7.0,6.8 8.0,6.5 8.7,5.4 8.8,0'],
  n: [7.0, '1.2,6.7 1.2,0', '1.2,4.8 2.3,6.2 3.7,6.8 4.9,6.5 5.7,5.5 5.9,4.0 5.9,0'],
  o: [7.2, '3.6,6.8 2.3,6.4 1.3,5.3 1.0,3.4 1.3,1.5 2.3,0.4 3.6,0 4.9,0.4 5.9,1.5 6.2,3.4 5.9,5.3 4.9,6.4 3.6,6.8'],
  p: [7.2, '1.2,6.7 1.2,-2.8', '1.2,5.3 2.2,6.4 3.5,6.8 4.8,6.5 5.8,5.4 6.2,3.7 6.1,2.0 5.3,0.7 4.0,0 2.6,0.2 1.2,1.3'],
  q: [7.2, '6.0,6.7 6.0,-2.8', '6.0,5.3 5.0,6.4 3.7,6.8 2.4,6.5 1.4,5.4 1.0,3.7 1.1,2.0 1.9,0.7 3.2,0 4.6,0.2 6.0,1.3'],
  r: [5.2, '1.2,6.7 1.2,0', '1.2,4.5 2.0,5.9 3.1,6.7 4.3,6.7 4.7,6.3'],
  s: [6.4, '5.4,5.5 4.6,6.5 3.4,6.8 2.2,6.6 1.3,5.9 1.2,4.9 1.9,4.0 4.5,3.2 5.4,2.4 5.5,1.2 4.7,0.3 3.4,0 2.0,0.2 1.0,1.0'],
  t: [5.0, '2.2,9.4 2.2,1.2 2.7,0.2 3.7,0 4.4,0.3', '0.8,6.7 4.0,6.7'],
  u: [7.0, '1.2,6.7 1.2,2.1 1.7,0.8 2.8,0.1 4.1,0.1 5.2,0.8 5.9,2.1', '5.9,6.7 5.9,0'],
  v: [6.6, '0.8,6.7 3.3,0 5.8,6.7'],
  w: [8.8, '0.7,6.7 2.4,0 4.4,4.9 6.4,0 8.1,6.7'],
  x: [6.6, '0.9,6.7 5.7,0', '5.7,6.7 0.9,0'],
  y: [6.8, '0.9,6.7 3.4,0.2', '5.9,6.7 2.5,-1.5 1.8,-2.5 0.9,-2.8'],
  z: [6.4, '0.9,6.7 5.5,6.7 0.9,0 5.5,0'],
  '{': [4.8, '3.6,10.6 2.8,10.2 2.5,9.3 2.5,6.2 2.0,5.3 1.2,5.0 2.0,4.7 2.5,3.8 2.5,0.7 2.8,-0.2 3.6,-0.6'],
  '|': [3.4, '1.7,10.6 1.7,-0.6'],
  '}': [4.8, '1.2,10.6 2.0,10.2 2.3,9.3 2.3,6.2 2.8,5.3 3.6,5.0 2.8,4.7 2.3,3.8 2.3,0.7 2.0,-0.2 1.2,-0.6'],
  '~': [7.4, '0.9,4.7 1.6,5.8 2.6,6.1 3.7,5.2 4.7,4.2 5.8,4.5 6.5,5.6'],
  '°': [4.6, '2.3,10 1.4,9.6 1.0,8.7 1.4,7.8 2.3,7.4 3.2,7.8 3.6,8.7 3.2,9.6 2.3,10'],
  'µ': [7.2, '1.3,6.7 1.3,-2.8', '1.3,2.1 1.8,0.8 2.9,0.1 4.2,0.1 5.3,0.8 6.0,2.1', '6.0,6.7 6.0,0'],
  'μ': [7.2, '1.3,6.7 1.3,-2.8', '1.3,2.1 1.8,0.8 2.9,0.1 4.2,0.1 5.3,0.8 6.0,2.1', '6.0,6.7 6.0,0'],
  'Ω': [8.6, '0.9,0 3.0,0 2.0,2.4 1.2,4.4 1.1,6.6 1.9,8.6 3.2,9.7 4.3,10 5.4,9.7 6.7,8.6 7.5,6.6 7.4,4.4 6.6,2.4 5.6,0 7.7,0'],
});

const _NATIVE_GLYPH_CACHE = new Map();
function _getNativeStrokeGlyph(ch) {
  if (_NATIVE_GLYPH_CACHE.has(ch)) return _NATIVE_GLYPH_CACHE.get(ch);
  const def = Object.prototype.hasOwnProperty.call(NATIVE_STROKE_FONT_DEF, ch)
    ? NATIVE_STROKE_FONT_DEF[ch]
    : (Object.prototype.hasOwnProperty.call(NATIVE_STROKE_FONT_DEF, ch.toUpperCase())
      ? NATIVE_STROKE_FONT_DEF[ch.toUpperCase()]
      : null);
  if (!def) {
    _NATIVE_GLYPH_CACHE.set(ch, null);
    return null;
  }
  const segs = [];
  for (let pi = 1; pi < def.length; pi++) {
    const rawPts = def[pi].split(' ');
    for (let i = 0; i + 1 < rawPts.length; i++) {
      const a = rawPts[i].split(',');
      const b = rawPts[i + 1].split(',');
      segs.push([parseFloat(a[0]), parseFloat(a[1]), parseFloat(b[0]), parseFloat(b[1])]);
    }
  }
  const out = { adv: def[0], segs };
  _NATIVE_GLYPH_CACHE.set(ch, out);
  return out;
}

function renderStrokeTextSegments(text, x, y, opts = {}) {
  const raw = String(text ?? '');
  if (!raw) return [];
  const sx = Math.max(0.05, Number(opts.sizeX ?? opts.size ?? 1.2));
  const sy = Math.max(0.05, Number(opts.sizeY ?? opts.size ?? sx));
  const thick = Math.max(0.02, Number(opts.thickness ?? Math.min(sx, sy) * 0.15));
  const angleRad = ((Number(opts.angleDeg) || 0) * Math.PI) / 180;
  const mirror = Boolean(opts.mirror);
  const hAlign = opts.hAlign || 'center'; // 'left' | 'center' | 'right'
  const vAlign = opts.vAlign || 'center'; // 'top' | 'center' | 'bottom'
  const netIdx = opts.netIdx != null ? opts.netIdx : -1;

  const lines = raw.split(/\r?\n/);
  // Calibrated horizontal factor so mixed/upper strings match KiCad Newstroke & EAGLE vector width
  const gx = (sx / 10) * 1.18;
  const gy = sy / 10;
  // KiCad Newstroke default vertical pitch is ~1.62 * capHeight
  const lineH = sy * (Number(opts.lineSpacing) || 1.62);
  const totalH = (lines.length - 1) * lineH + sy;
  const yStart = vAlign === 'top' ? -sy : vAlign === 'bottom' ? totalH - sy : totalH * 0.5 - sy;
  const cos = Math.cos(angleRad), sin = Math.sin(angleRad);
  const segs = [];

  for (let li = 0; li < lines.length; li++) {
    const line = lines[li];
    const glyphs = [];
    let lineW = 0;
    for (let ci = 0; ci < line.length; ci++) {
      const ch = line[ci];
      const g = _getNativeStrokeGlyph(ch);
      if (!g) {
        if (ch === ' ') {
          glyphs.push({ g: null, xOff: lineW });
          lineW += 4.6 * gx;
        }
        continue;
      }
      glyphs.push({ g, xOff: lineW });
      lineW += g.adv * gx;
    }
    const xStart = hAlign === 'left' ? 0 : hAlign === 'right' ? -lineW : -lineW * 0.5;
    const lyOff = yStart - li * lineH;
    for (let ci = 0; ci < glyphs.length; ci++) {
      const item = glyphs[ci];
      if (!item.g) continue;
      const lxOff = xStart + item.xOff;
      const gSegs = item.g.segs;
      for (let si = 0; si < gSegs.length; si++) {
        const s = gSegs[si];
        let lx1 = lxOff + s[0] * gx, ly1 = lyOff + s[1] * gy;
        let lx2 = lxOff + s[2] * gx, ly2 = lyOff + s[3] * gy;
        if (mirror) { lx1 = -lx1; lx2 = -lx2; }
        const wx1 = roundNum(x + lx1 * cos - ly1 * sin);
        const wy1 = roundNum(y + lx1 * sin + ly1 * cos);
        const wx2 = roundNum(x + lx2 * cos - ly2 * sin);
        const wy2 = roundNum(y + lx2 * sin + ly2 * cos);
        segs.push([wx1, wy1, wx2, wy2, roundNum(thick), netIdx]);
      }
    }
  }
  return segs;
}

// Shared PCB Finalizer for native open EDA PCB parsers
function finalizeNativePcb(sourceName, stepName, routeLayers, miscLayers, drillPads, boardRawLines, boardPolys, netReg, components, odbBom) {
  const copperKeys = Array.from(routeLayers.keys()).sort((a, b) => {
    const rank = (k) => {
      const u = String(k || '').toUpperCase();
      if (u === 'F.CU' || u === 'TOP' || u === 'L1' || u === '1') return 0;
      if (u === 'B.CU' || u === 'BOTTOM' || u === '16') return 10000;
      const m = u.match(/(\d+)/);
      return m ? parseInt(m[1], 10) : 500;
    };
    return rank(a) - rank(b);
  });

  const topCopperName = copperKeys[0] || '';
  const botCopperName = copperKeys.length >= 2 ? copperKeys[copperKeys.length - 1] : '';
  const layersOut = [];
  let copperIdx = 0;

  if (miscLayers.silkTop && (miscLayers.silkTop.lines.length || miscLayers.silkTop.arcs.length || miscLayers.silkTop.polys.length)) {
    layersOut.push({
      name: miscLayers.silkTop.name || 'SILKSCREEN_TOP',
      label: 'SILKSCREEN_TOP (Silk Screen)',
      type: 'SILK_SCREEN',
      group: 'silk_screen',
      side: 'top',
      color: MISC_LAYER_COLORS['f.silkscreen'] || '#FDE047',
      start_layer: '',
      end_layer: '',
      pads: [],
      lines: miscLayers.silkTop.lines,
      arcs: miscLayers.silkTop.arcs || [],
      polys: miscLayers.silkTop.polys || [],
    });
  }

  for (const ck of copperKeys) {
    const b = routeLayers.get(ck);
    if (!b.pads.length && !b.lines.length && !b.arcs.length && !b.polys.length) continue;
    const color = COPPER_COLORS[copperIdx % COPPER_COLORS.length];
    copperIdx++;
    const side = ck === topCopperName ? 'top' : ck === botCopperName ? 'bot' : 'inner';
    layersOut.push({
      name: ck,
      label: `${ck} (Copper L${copperIdx})`,
      type: 'SIGNAL',
      group: 'copper',
      side,
      color,
      start_layer: '',
      end_layer: '',
      pads: b.pads,
      lines: b.lines,
      arcs: b.arcs,
      polys: b.polys,
    });
  }

  if (miscLayers.silkBot && (miscLayers.silkBot.lines.length || miscLayers.silkBot.arcs.length || miscLayers.silkBot.polys.length)) {
    layersOut.push({
      name: miscLayers.silkBot.name || 'SILKSCREEN_BOTTOM',
      label: 'SILKSCREEN_BOTTOM (Silk Screen)',
      type: 'SILK_SCREEN',
      group: 'silk_screen',
      side: 'bot',
      color: MISC_LAYER_COLORS['b.silkscreen'] || '#A3B86C',
      start_layer: '',
      end_layer: '',
      pads: [],
      lines: miscLayers.silkBot.lines,
      arcs: miscLayers.silkBot.arcs || [],
      polys: miscLayers.silkBot.polys || [],
    });
  }

  if (drillPads.length) {
    layersOut.push({
      name: 'DRILL',
      label: 'DRILL (Drill)',
      type: 'DRILL',
      group: 'drill',
      side: 'both',
      color: DRILL_COLORS[0],
      start_layer: topCopperName,
      end_layer: botCopperName,
      pads: drillPads,
      lines: [],
      arcs: [],
      polys: [],
    });
  }

  if (Array.isArray(miscLayers.extraLayers)) {
    for (const e of miscLayers.extraLayers) {
      if (e && (e.pads?.length || e.lines?.length || e.arcs?.length || e.polys?.length)) {
        layersOut.push({
          name: e.name,
          label: e.label || e.name,
          type: e.type || 'DOCUMENT',
          group: e.group || 'document',
          side: e.side || 'both',
          color: e.color || '#94A3B8',
          start_layer: e.start_layer || '',
          end_layer: e.end_layer || '',
          pads: e.pads || [],
          lines: e.lines || [],
          arcs: e.arcs || [],
          polys: e.polys || [],
        });
      }
    }
  }

  let profileContours = [];
  if (boardPolys && boardPolys.length) {
    profileContours = boardPolys.map((pts) => (Array.isArray(pts) ? { i: 1, pts } : pts));
  } else if (boardRawLines && boardRawLines.length) {
    const segPolylines = boardRawLines.map((seg) =>
      Array.isArray(seg[0]) ? seg : [[seg[0], seg[1]], [seg[2], seg[3]]]
    );
    profileContours = chainProfileSegments(segPolylines, 0.15);
  }
  if (stepName === 'eagle_board' && profileContours.length === 1 && profileContours[0].pts?.length >= 3) {
    const c = profileContours[0].pts.slice();
    if (c.length > 3 && Math.hypot(c[0][0] - c[c.length - 1][0], c[0][1] - c[c.length - 1][1]) < 1e-4) c.pop();
    let a0 = 0;
    let ok = true;
    for (let i = 0; i < c.length; i++) {
      const p = c[i], q = c[(i + 1) % c.length];
      a0 += p[0] * q[1] - q[0] * p[1];
    }
    const s = a0 >= 0 ? 1 : -1;
    ok = Math.abs(a0) > 1e-4;
    for (let i = 0; ok && i < c.length; i++) {
      const p = c[i], q = c[(i + 1) % c.length], r = c[(i + 2) % c.length];
      if (s * ((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])) < -1e-3) ok = false;
    }
    if (ok) {
      for (const l of layersOut) {
        if (l.group === 'copper' && l.polys?.length) {
          l.polys = l.polys
            .map((po) => ({
              n: po.n,
              c: po.c.map((ct) => ({ i: ct.i, pts: clipPolygonToConvex(ct.pts, c) })).filter((ct) => ct.pts.length >= 3),
            }))
            .filter((po) => po.c.length);
        }
      }
    }
  }
  const bbox = computePcbBbox(profileContours, layersOut);
  if (!profileContours.length && bbox[2] > bbox[0] && bbox[3] > bbox[1]) {
    profileContours = [{
      i: 1,
      pts: [
        [bbox[0], bbox[1]],
        [bbox[2], bbox[1]],
        [bbox[2], bbox[3]],
        [bbox[0], bbox[3]],
        [bbox[0], bbox[1]],
      ],
    }];
  }

  return {
    pcb: {
      source: sourceName,
      step: stepName || 'board',
      bbox,
      top_copper: topCopperName,
      bot_copper: botCopperName,
      profile: profileContours,
      nets: netReg.netNames,
      layers: layersOut,
      components,
    },
    odbBom,
  };
}

// ── S-expression helpers (shared by KiCad .kicad_sch, .kicad_pcb, Specctra .dsn) ──

function sexprChild(node, tag) {
  if (!Array.isArray(node)) return null;
  for (let i = 1; i < node.length; i++) {
    if (Array.isArray(node[i]) && node[i][0] === tag) return node[i];
  }
  return null;
}

function sexprChildren(node, tag) {
  const out = [];
  if (!Array.isArray(node)) return out;
  for (let i = 1; i < node.length; i++) {
    if (Array.isArray(node[i]) && node[i][0] === tag) out.push(node[i]);
  }
  return out;
}

function sexprNum(val, fallback = 0) {
  const n = parseFloat(val);
  return Number.isFinite(n) ? n : fallback;
}

function makeCirclePts(cx, cy, r, segs = 20) {
  const pts = [];
  for (let i = 0; i <= segs; i++) {
    const a = (i / segs) * Math.PI * 2;
    pts.push([roundNum(cx + r * Math.cos(a), 4), roundNum(cy + r * Math.sin(a), 4)]);
  }
  return pts;
}

function buildVectorSchematicResult(sourceName, sheets, schParts, schNetPins) {
  const pagesOut = [];
  const compPages = Object.create(null);
  const netPages = Object.create(null);
  const pinPages = Object.create(null);
  const sheetDrawSpecs = [];
  let defaultPageNum = 1;
  let foundCompPage = false;

  for (let idx = 0; idx < sheets.length; idx++) {
    const sh = sheets[idx];
    const p = idx + 1;
    const drawPolys = sh.drawPolys || [];
    const drawTexts = sh.drawTexts || [];
    const rawHotspots = sh.rawHotspots || [];
    const rawWires = sh.rawWires || new Map();
    const rawPins = sh.rawPins || [];

    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    const expand = (x, y) => {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return;
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    };
    for (const pl of drawPolys) {
      for (const pt of pl.pts || []) expand(pt[0], pt[1]);
    }
    for (const t of drawTexts) {
      expand(t.x, t.y);
      const estW = Math.max(2, String(t.text || '').length * (t.height || 1.27) * 0.65);
      expand(t.x + estW, t.y + (t.height || 1.27));
    }
    for (const hs of rawHotspots) {
      expand(hs.x0, hs.y0);
      expand(hs.x1, hs.y1);
    }
    for (const pn of rawPins) {
      expand(pn.x, pn.y);
      expand(pn.bx, pn.by);
    }
    if (!Number.isFinite(minX) || maxX <= minX || maxY <= minY) {
      minX = 0; minY = 0; maxX = 297; maxY = 210;
    }
    const padX = Math.max((maxX - minX) * 0.06, 4);
    const padY = Math.max((maxY - minY) * 0.06, 4);
    minX -= padX; maxX += padX; minY -= padY; maxY += padY;
    const spanX = maxX - minX;
    const spanY = maxY - minY;

    const maxDim = 3200;
    const scalePx = maxDim / Math.max(spanX, spanY);
    const cw = Math.max(800, Math.round(spanX * scalePx));
    const ch = Math.max(560, Math.round(spanY * scalePx));
    sheetDrawSpecs.push({ page: p, cw, ch, minX, maxY, spanX, spanY, scalePx, drawPolys, drawTexts });

    const normX = (x) => Math.max(0, Math.min(1, (x - minX) / spanX));
    const normY = (y) => Math.max(0, Math.min(1, (maxY - y) / spanY));

    const hotspots = [];
    const seenHs = new Set();
    for (const hs of rawHotspots) {
      const x0 = normX(Math.min(hs.x0, hs.x1));
      const x1 = normX(Math.max(hs.x0, hs.x1));
      const y0 = normY(Math.max(hs.y0, hs.y1));
      const y1 = normY(Math.min(hs.y0, hs.y1));
      if (x1 - x0 <= 0.0002 || y1 - y0 <= 0.0002) continue;
      const dKey = `${hs.k}|${hs.id}|${Math.round(x0 * 150)}|${Math.round(y0 * 150)}`;
      if (seenHs.has(dKey)) continue;
      seenHs.add(dKey);
      hotspots.push({ k: hs.k, id: hs.id, b: [roundNum(x0, 5), roundNum(y0, 5), roundNum(x1, 5), roundNum(y1, 5)] });
      if (!foundCompPage && hs.k === 'c') {
        defaultPageNum = p;
        foundCompPage = true;
      }
      const targetMap = hs.k === 'c' ? compPages : netPages;
      if (!isUnsafeKey(hs.id)) {
        if (!Object.prototype.hasOwnProperty.call(targetMap, hs.id)) targetMap[hs.id] = [];
        if (!targetMap[hs.id].includes(p)) targetMap[hs.id].push(p);
      }
    }

    const wires = [];
    const wireEntries = rawWires instanceof Map ? Array.from(rawWires.entries()) : Object.entries(rawWires);
    for (const [netName, segs] of wireEntries) {
      const nSegs = segs.map(([x1, y1, x2, y2]) => [
        roundNum(normX(x1), 5),
        roundNum(normY(y1), 5),
        roundNum(normX(x2), 5),
        roundNum(normY(y2), 5),
      ]);
      if (!nSegs.length) continue;
      wires.push({ net: netName, segs: nSegs });
      if (!isUnsafeKey(netName)) {
        if (!Object.prototype.hasOwnProperty.call(netPages, netName)) netPages[netName] = [];
        if (!netPages[netName].includes(p)) netPages[netName].push(p);
      }
    }

    const pins = rawPins.map((pn) => ({
      ref: pn.ref,
      pin: pn.pin,
      port: pn.port || '',
      net: pn.net || '',
      x: roundNum(normX(pn.x), 5),
      y: roundNum(normY(pn.y), 5),
      bx: roundNum(normX(pn.bx), 5),
      by: roundNum(normY(pn.by), 5),
    }));
    for (const pn of pins) {
      const pid = `${pn.ref}.${pn.pin}`;
      if (!isUnsafeKey(pid)) {
        if (!Object.prototype.hasOwnProperty.call(pinPages, pid)) pinPages[pid] = [];
        if (!pinPages[pid].includes(p)) pinPages[pid].push(p);
      }
      if (!isUnsafeKey(pn.ref)) {
        if (!Object.prototype.hasOwnProperty.call(compPages, pn.ref)) compPages[pn.ref] = [];
        if (!compPages[pn.ref].includes(p)) compPages[pn.ref].push(p);
      }
    }

    pagesOut.push({
      page: p,
      title: sh.title || `Sheet ${p}`,
      png: '',
      width: cw,
      height: ch,
      hotspots,
      wires,
      pins,
    });
  }

  return {
    source: sourceName,
    pages: pagesOut,
    pageBlobs: [],
    comp_pages: compPages,
    net_pages: netPages,
    pin_pages: pinPages,
    schParts,
    schNetPins,
    sheetDrawSpecs,
    defaultPageNum,
  };
}

// 2D Schematic Electrical Connectivity Solver (Union-Find over endpoints + T-junctions)
function solveSchematicConnectivity(wireSegs, labels, pins, tol = 0.15) {
  const parent = [];
  const makeSet = () => {
    const id = parent.length;
    parent.push(id);
    return id;
  };
  const find = (a) => {
    while (parent[a] !== a) {
      parent[a] = parent[parent[a]];
      a = parent[a];
    }
    return a;
  };
  const union = (a, b) => {
    const ra = find(a);
    const rb = find(b);
    if (ra !== rb) parent[ra] = rb;
  };

  const cellSize = Math.max(tol * 2, 0.2);
  const grid = new Map();
  const points = []; // { x, y, nodeId }

  const registerPoint = (x, y, nodeId) => {
    const cx = Math.floor(x / cellSize);
    const cy = Math.floor(y / cellSize);
    for (let dx = -1; dx <= 1; dx++) {
      for (let dy = -1; dy <= 1; dy++) {
        const list = grid.get(`${cx + dx},${cy + dy}`);
        if (!list) continue;
        for (const pIdx of list) {
          const pt = points[pIdx];
          if (Math.hypot(pt.x - x, pt.y - y) <= tol) {
            union(nodeId, pt.nodeId);
          }
        }
      }
    }
    const idx = points.length;
    points.push({ x, y, nodeId });
    const k = `${cx},${cy}`;
    if (!grid.has(k)) grid.set(k, []);
    grid.get(k).push(idx);
  };

  const pointOnSeg = (px, py, x1, y1, x2, y2) => {
    const minX = Math.min(x1, x2) - tol, maxX = Math.max(x1, x2) + tol;
    const minY = Math.min(y1, y2) - tol, maxY = Math.max(y1, y2) + tol;
    if (px < minX || px > maxX || py < minY || py > maxY) return false;
    const dx = x2 - x1, dy = y2 - y1;
    const lenSq = dx * dx + dy * dy;
    if (lenSq < 1e-9) return Math.hypot(px - x1, py - y1) <= tol;
    const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lenSq));
    return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)) <= tol;
  };

  const wireNodes = [];
  for (const w of wireSegs) {
    const id = makeSet();
    wireNodes.push(id);
    registerPoint(w.x1, w.y1, id);
    registerPoint(w.x2, w.y2, id);
  }

  const labelNodes = [];
  for (const lb of labels) {
    const id = makeSet();
    labelNodes.push(id);
    registerPoint(lb.x, lb.y, id);
  }

  const pinNodes = [];
  for (const pn of pins) {
    const id = makeSet();
    pinNodes.push(id);
    registerPoint(pn.x, pn.y, id);
  }

  // Connect labels and pins that land on the interior of a wire segment (T-junctions)
  for (let wi = 0; wi < wireSegs.length; wi++) {
    const w = wireSegs[wi];
    const wId = wireNodes[wi];
    for (let li = 0; li < labels.length; li++) {
      if (pointOnSeg(labels[li].x, labels[li].y, w.x1, w.y1, w.x2, w.y2)) {
        union(wId, labelNodes[li]);
      }
    }
    for (let pi = 0; pi < pins.length; pi++) {
      if (pointOnSeg(pins[pi].x, pins[pi].y, w.x1, w.y1, w.x2, w.y2)) {
        union(wId, pinNodes[pi]);
      }
    }
  }

  // Merge same-named labels globally on the sheet (power symbols, global/local net labels)
  const nameToNode = new Map();
  for (let li = 0; li < labels.length; li++) {
    const nm = String(labels[li].name || '').trim();
    if (!nm) continue;
    if (nameToNode.has(nm)) {
      union(nameToNode.get(nm), labelNodes[li]);
    } else {
      nameToNode.set(nm, labelNodes[li]);
    }
  }

  // Determine net name for each connected component
  const rootToName = new Map();
  for (let li = 0; li < labels.length; li++) {
    const nm = String(labels[li].name || '').trim();
    if (!nm) continue;
    const r = find(labelNodes[li]);
    if (!rootToName.has(r)) rootToName.set(r, nm);
  }

  // Assign deterministic names to unnamed nets connecting >=2 pins or wires
  const rootPins = new Map();
  for (let pi = 0; pi < pins.length; pi++) {
    const r = find(pinNodes[pi]);
    if (!rootPins.has(r)) rootPins.set(r, []);
    rootPins.get(r).push(pins[pi]);
  }
  let autoIdx = 1;
  for (const [r, pList] of rootPins.entries()) {
    if (!rootToName.has(r) && pList.length >= 2) {
      rootToName.set(r, `Net-(${pList[0].ref}-Pad${pList[0].pin})`);
    }
  }
  for (let wi = 0; wi < wireSegs.length; wi++) {
    const r = find(wireNodes[wi]);
    if (!rootToName.has(r)) {
      rootToName.set(r, `N$${autoIdx++}`);
    }
  }

  const wireNetNames = wireNodes.map((id) => rootToName.get(find(id)) || '');
  const pinNetNames = pinNodes.map((id) => rootToName.get(find(id)) || '');
  return { wireNetNames, pinNetNames };
}

// Native CAD parser implementations live in source/vendor/native_cad/*.js
// and are lazily loaded from ./vendor/native_cad.js via loadNativeCadModule().
