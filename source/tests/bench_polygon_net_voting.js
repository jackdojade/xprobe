#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { performance } = require('perf_hooks');

function loadProcessorFns(processorPath) {
  const src = fs.readFileSync(processorPath, 'utf8');
  const marker = 'global.__XPROBE_PROCESSOR__ = {';
  const idx = src.lastIndexOf(marker);
  if (idx === -1) {
    throw new Error(`Could not locate export marker in ${processorPath}`);
  }
  const patched =
    '(function(global, window) {\n' +
    src.slice(0, idx) +
    'global.__TEST_POLYGON_VOTING__ = { pointInPoly2D, propagateCopperLayerNets };\n' +
    src.slice(idx).replace(/\}\)\(typeof globalThis !== 'undefined' \? globalThis : window\);?\s*$/, '})(global);\n') +
    '\n})';

  const sandbox = {};
  const init = vm.runInThisContext(patched, { filename: processorPath });
  init(sandbox, sandbox);
  return sandbox.__TEST_POLYGON_VOTING__;
}

function makeRng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function makeStarPolygon(cx, cy, rOuter, rInner, numVerts) {
  const pts = [];
  for (let i = 0; i < numVerts; i++) {
    const angle = (i / numVerts) * Math.PI * 2;
    const r = i % 2 === 0 ? rOuter : rInner;
    pts.push([cx + Math.cos(angle) * r, cy + Math.sin(angle) * r]);
  }
  return pts;
}

function generateBoard({ layers, polysPerLayer, ptsPerLayer, vertsPerPoly, boardSize = 200, seed = 42 }) {
  const rng = makeRng(seed);
  const copperLayers = [];
  for (let l = 0; l < layers; l++) {
    const pads = [];
    const lines = [];
    const arcs = [];
    const polys = [];

    const padCount = Math.floor(ptsPerLayer / 2);
    const lineCount = ptsPerLayer - padCount;

    for (let i = 0; i < padCount; i++) {
      const x = rng() * boardSize;
      const y = rng() * boardSize;
      const netIdx = 1 + (i % 20);
      // pad: [x, y, shape, w, h, rot, netIdx]
      pads.push([x, y, 'c', 0.4, 0.4, 0, netIdx]);
    }
    for (let i = 0; i < lineCount; i++) {
      const x1 = rng() * boardSize;
      const y1 = rng() * boardSize;
      const x2 = x1 + (rng() - 0.5) * 2.0;
      const y2 = y1 + (rng() - 0.5) * 2.0;
      const netIdx = 1 + (i % 20);
      // line: [x1, y1, x2, y2, width, netIdx]
      lines.push([x1, y1, x2, y2, 0.2, netIdx]);
    }

    const gridSide = Math.ceil(Math.sqrt(polysPerLayer));
    const cellW = boardSize / gridSide;
    for (let p = 0; p < polysPerLayer; p++) {
      const gx = p % gridSide;
      const gy = Math.floor(p / gridSide);
      const cx = (gx + 0.5) * cellW;
      const cy = (gy + 0.5) * cellW;
      // Mix of localized copper pours and occasional large plane pours
      const isLargePour = (p % 25 === 0);
      const rOuter = isLargePour ? boardSize * 0.25 : cellW * 0.48;
      const rInner = rOuter * 0.65;
      polys.push({
        n: 0,
        c: [{ i: 1, pts: makeStarPolygon(cx, cy, rOuter, rInner, vertsPerPoly) }],
      });
    }

    copperLayers.push({ pads, lines, arcs, polys });
  }
  return copperLayers;
}

function resetPolyNets(copperLayers) {
  for (const lyr of copperLayers) {
    for (const poly of lyr.polys) {
      poly.n = 0;
    }
  }
}

function median(values) {
  const sorted = values.slice().sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

function runBench(processorPath) {
  const { propagateCopperLayerNets } = loadProcessorFns(processorPath);
  const scenarios = [
    { name: '2-layer (50 polys/lyr, 2,000 pts/lyr, 32 verts)', layers: 2, polysPerLayer: 50, ptsPerLayer: 2000, vertsPerPoly: 32, runs: 5 },
    { name: '4-layer (200 polys/lyr, 8,000 pts/lyr, 48 verts)', layers: 4, polysPerLayer: 200, ptsPerLayer: 8000, vertsPerPoly: 48, runs: 3 },
    { name: '8-layer (500 polys/lyr, 16,000 pts/lyr, 64 verts)', layers: 8, polysPerLayer: 500, ptsPerLayer: 16000, vertsPerPoly: 64, runs: 3 },
  ];

  console.log(`Benchmarking propagateCopperLayerNets (${path.relative(process.cwd(), processorPath)}):`);
  const results = [];
  for (const sc of scenarios) {
    const board = generateBoard(sc);
    // Warmup
    propagateCopperLayerNets(board);
    const times = [];
    for (let r = 0; r < sc.runs; r++) {
      resetPolyNets(board);
      const t0 = performance.now();
      propagateCopperLayerNets(board);
      const t1 = performance.now();
      times.push(t1 - t0);
    }
    const med = median(times);
    let assigned = 0;
    let total = 0;
    for (const lyr of board) {
      for (const poly of lyr.polys) {
        total++;
        if (poly.n > 0) assigned++;
      }
    }
    results.push({ name: sc.name, medianMs: med, assigned, total });
    console.log(`  ${sc.name}: median ${med.toFixed(2)} ms (assigned ${assigned}/${total} polys)`);
  }
  const ratio = results[results.length - 1].medianMs / results[0].medianMs;
  console.log(`  Scaling ratio (8-layer / 2-layer): ${ratio.toFixed(2)}x`);
}

if (require.main === module) {
  const processorPath = path.resolve(__dirname, '../vendor/processor.js');
  runBench(processorPath);
}

module.exports = { loadProcessorFns, generateBoard };
