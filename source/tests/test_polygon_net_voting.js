#!/usr/bin/env node
'use strict';

const assert = require('assert');
const path = require('path');
const { loadProcessorFns, generateBoard } = require('./bench_polygon_net_voting');

const processorPath = path.resolve(__dirname, '../vendor/processor.js');
const { pointInPoly2D, propagateCopperLayerNets } = loadProcessorFns(processorPath);

/**
 * Brute-force reference implementation matching the original linear scan
 * of labeledPts + pointInPoly2D + Map insertion-order tie-breaking.
 */
function referencePolygonVote(copperLayers) {
  const expected = [];
  for (const lyr of copperLayers) {
    const labeledPts = [];
    for (const p of lyr.pads) {
      if (p[6] > 0) labeledPts.push([p[0], p[1], p[6]]);
    }
    for (const s of lyr.lines) {
      if (s[5] > 0) labeledPts.push([(s[0] + s[2]) * 0.5, (s[1] + s[3]) * 0.5, s[5]]);
    }
    const layerExpected = [];
    for (const poly of lyr.polys) {
      if (poly.n > 0) {
        layerExpected.push(poly.n);
        continue;
      }
      const outer = poly.c && poly.c.find((c) => c.i === 1 && c.pts && c.pts.length >= 3);
      if (!outer) {
        layerExpected.push(poly.n);
        continue;
      }
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (const [px, py] of outer.pts) {
        if (px < minX) minX = px;
        if (px > maxX) maxX = px;
        if (py < minY) minY = py;
        if (py > maxY) maxY = py;
      }
      const netVotes = new Map();
      for (let k = 0; k < labeledPts.length; k++) {
        const [lx, ly, nIdx] = labeledPts[k];
        if (lx < minX || lx > maxX || ly < minY || ly > maxY) continue;
        if (pointInPoly2D(lx, ly, outer.pts)) {
          netVotes.set(nIdx, (netVotes.get(nIdx) || 0) + 1);
        }
      }
      let bestNet = 0;
      let bestCount = 0;
      for (const [nIdx, cnt] of netVotes.entries()) {
        if (cnt > bestCount) { bestCount = cnt; bestNet = nIdx; }
      }
      layerExpected.push(bestNet > 0 ? bestNet : poly.n);
    }
    expected.push(layerExpected);
  }
  return expected;
}

function cloneLayers(copperLayers) {
  return copperLayers.map((lyr) => ({
    pads: lyr.pads.map((p) => p.slice()),
    lines: lyr.lines.map((s) => s.slice()),
    arcs: lyr.arcs.map((a) => a.slice()),
    polys: lyr.polys.map((poly) => ({
      n: poly.n,
      c: poly.c ? poly.c.map((c) => ({ i: c.i, pts: c.pts ? c.pts.map((pt) => pt.slice()) : c.pts })) : poly.c,
    })),
  }));
}

function assertMatchesReference(name, copperLayers) {
  const refLayers = cloneLayers(copperLayers);
  const optLayers = cloneLayers(copperLayers);

  // Run BFS + polygon voting on optLayers; on refLayers run propagateCopperLayerNets
  // with polys stripped so BFS produces identical pad/line nets, then compute reference polygon votes.
  const bfsOnlyLayers = cloneLayers(copperLayers);
  for (const lyr of bfsOnlyLayers) lyr.polys = [];
  propagateCopperLayerNets(bfsOnlyLayers);
  for (let li = 0; li < refLayers.length; li++) {
    refLayers[li].pads = bfsOnlyLayers[li].pads;
    refLayers[li].lines = bfsOnlyLayers[li].lines;
    refLayers[li].arcs = bfsOnlyLayers[li].arcs;
  }
  const expected = referencePolygonVote(refLayers);

  propagateCopperLayerNets(optLayers);

  for (let li = 0; li < optLayers.length; li++) {
    const polys = optLayers[li].polys;
    assert.strictEqual(polys.length, expected[li].length, `${name}: layer ${li} poly count mismatch`);
    for (let pi = 0; pi < polys.length; pi++) {
      assert.strictEqual(
        polys[pi].n,
        expected[li][pi],
        `${name}: layer ${li} poly ${pi} expected net ${expected[li][pi]}, got ${polys[pi].n}`
      );
    }
  }
}

// Test 1: Multi-layer boards with pads, traces, and concave star polygons
function testMultiLayerBoards() {
  for (const cfg of [
    { layers: 2, polysPerLayer: 50, ptsPerLayer: 800, vertsPerPoly: 32, seed: 101 },
    { layers: 4, polysPerLayer: 80, ptsPerLayer: 1200, vertsPerPoly: 64, seed: 202 },
    { layers: 8, polysPerLayer: 40, ptsPerLayer: 600, vertsPerPoly: 96, seed: 303 },
  ]) {
    const board = generateBoard(cfg);
    assertMatchesReference(`multi-layer(${cfg.layers}L)`, board);
  }
  console.log('PASS: testMultiLayerBoards');
}

// Test 2: Tied votes must break by lowest original labeledPts index regardless of spatial grid order
function testTieBreakingOrder() {
  const square = [[0, 0], [100, 0], [100, 100], [0, 100]];

  // Net 7 appears first at (95, 95) [high grid cell], net 3 appears second at (5, 5) [low grid cell].
  // Spatial grid visits (5, 5) before (95, 95), so without origIdx tie-breaking net 3 would wrongly win!
  const layers1 = [{
    pads: [
      [95, 95, 'c', 0.2, 0.2, 0, 7], // origIdx 0
      [5, 5, 'c', 0.2, 0.2, 0, 3],   // origIdx 1
    ],
    lines: [],
    arcs: [],
    polys: [{ n: 0, c: [{ i: 1, pts: square }] }],
  }];
  assertMatchesReference('tie-break-pad-vs-pad', layers1);
  propagateCopperLayerNets(layers1);
  assert.strictEqual(layers1[0].polys[0].n, 7);

  // Tie between 2 votes each: net 9 has origIdx 0 and 3; net 4 has origIdx 1 and 2. Net 9 must win.
  const layers2 = [{
    pads: [
      [90, 90, 'c', 0.2, 0.2, 0, 9], // origIdx 0
      [10, 10, 'c', 0.2, 0.2, 0, 4], // origIdx 1
      [15, 15, 'c', 0.2, 0.2, 0, 4], // origIdx 2
    ],
    lines: [
      [80, 80, 82, 82, 0.2, 9],      // origIdx 3 (midpoint 81, 81)
    ],
    arcs: [],
    polys: [{ n: 0, c: [{ i: 1, pts: square }] }],
  }];
  assertMatchesReference('tie-break-multi-vote', layers2);
  propagateCopperLayerNets(layers2);
  assert.strictEqual(layers2[0].polys[0].n, 9);

  // Pad vs line tie: pads always come before lines in labeledPts
  const layers3 = [{
    pads: [
      [95, 95, 'c', 0.2, 0.2, 0, 12], // origIdx 0
    ],
    lines: [
      [2, 2, 4, 4, 0.2, 5],           // origIdx 1
    ],
    arcs: [],
    polys: [{ n: 0, c: [{ i: 1, pts: square }] }],
  }];
  assertMatchesReference('tie-break-pad-before-line', layers3);
  propagateCopperLayerNets(layers3);
  assert.strictEqual(layers3[0].polys[0].n, 12);

  console.log('PASS: testTieBreakingOrder');
}

// Test 3: Concave U-shaped, comb-shaped, and spiral-like polygons
function testConcavePolygons() {
  // U-shape: outer [0..20]x[0..20] with notch [6..14]x[6..20] cut out from top
  const uPoly = [
    [0, 0], [20, 0], [20, 20], [14, 20], [14, 6], [6, 6], [6, 20], [0, 20],
  ];
  // Comb polygon with 40 vertices (triggers Y-slab subdivision)
  const combPoly = [[0, 0], [100, 0]];
  for (let i = 0; i < 18; i++) {
    const xRight = 100 - i * 5;
    const xLeft = xRight - 2.5;
    combPoly.push([xRight, 50], [xLeft, 50], [xLeft, 10], [xLeft - 2.5, 10]);
  }
  combPoly.push([0, 50]);

  const layers = [{
    pads: [
      // Inside the notch of U-shape (must NOT vote!)
      [10, 12, 'c', 0.2, 0.2, 0, 99],
      [10, 15, 'c', 0.2, 0.2, 0, 99],
      [10, 18, 'c', 0.2, 0.2, 0, 99],
      // Inside left arm of U-shape (must vote!)
      [3, 15, 'c', 0.2, 0.2, 0, 5],
      // Points in comb teeth and gaps
      [99, 30, 'c', 0.2, 0.2, 0, 11],
      [96, 30, 'c', 0.2, 0.2, 0, 22], // in gap
      [94, 30, 'c', 0.2, 0.2, 0, 11],
      [50, 5, 'c', 0.2, 0.2, 0, 11],
    ],
    lines: [],
    arcs: [],
    polys: [
      { n: 0, c: [{ i: 1, pts: uPoly }] },
      { n: 0, c: [{ i: 1, pts: combPoly }] },
    ],
  }];
  assertMatchesReference('concave-u-and-comb', layers);
  propagateCopperLayerNets(layers);
  assert.strictEqual(layers[0].polys[0].n, 5);
  assert.strictEqual(layers[0].polys[1].n, 11);
  console.log('PASS: testConcavePolygons');
}

// Test 4: Edge cases (zero-height, no outer contour, already labeled, out-of-bounds, outlier coords, collinear pts)
function testEdgeCases() {
  const layers = [{
    pads: [
      [10, 10, 'c', 0.2, 0.2, 0, 2],
      [1e7, -1e7, 'c', 0.2, 0.2, 0, 8], // extreme outlier coordinate (tests 128x128 grid cap)
    ],
    lines: [
      [10, 10, 12, 10, 0.2, 2],
    ],
    arcs: [],
    polys: [
      // Zero-height polygon (minY === maxY)
      { n: 0, c: [{ i: 1, pts: [[0, 10], [20, 10], [10, 10]] }] },
      // Zero-width polygon (minX === maxX)
      { n: 0, c: [{ i: 1, pts: [[10, 0], [10, 20], [10, 10]] }] },
      // No outer contour (only hole c.i === 0)
      { n: 0, c: [{ i: 0, pts: [[0, 0], [20, 0], [20, 20], [0, 20]] }] },
      // Contour with < 3 vertices
      { n: 0, c: [{ i: 1, pts: [[0, 0], [20, 20]] }] },
      // Already labeled polygon (must stay 42)
      { n: 42, c: [{ i: 1, pts: [[0, 0], [20, 0], [20, 20], [0, 20]] }] },
      // Outside labeledPts bounds
      { n: 0, c: [{ i: 1, pts: [[-500, 500], [-400, 500], [-400, 600], [-500, 600]] }] },
      // Valid polygon enclosing (10, 10)
      { n: 0, c: [{ i: 1, pts: [[5, 5], [15, 5], [15, 15], [5, 15]] }] },
      // Valid polygon enclosing extreme outlier (1e7, -1e7)
      { n: 0, c: [{ i: 1, pts: [[1e7 - 5, -1e7 - 5], [1e7 + 5, -1e7 - 5], [1e7 + 5, -1e7 + 5], [1e7 - 5, -1e7 + 5]] }] },
    ],
  }];
  assertMatchesReference('edge-cases-outlier', layers);
  propagateCopperLayerNets(layers);
  assert.strictEqual(layers[0].polys[0].n, 0);
  assert.strictEqual(layers[0].polys[1].n, 0);
  assert.strictEqual(layers[0].polys[2].n, 0);
  assert.strictEqual(layers[0].polys[3].n, 0);
  assert.strictEqual(layers[0].polys[4].n, 42);
  assert.strictEqual(layers[0].polys[5].n, 0);
  assert.strictEqual(layers[0].polys[6].n, 2);
  assert.strictEqual(layers[0].polys[7].n, 8);

  // Collinear points (spanX === 0, single point)
  const singlePtLayers = [{
    pads: [[5, 5, 'c', 0.2, 0.2, 0, 6]],
    lines: [],
    arcs: [],
    polys: [
      { n: 0, c: [{ i: 1, pts: [[0, 0], [10, 0], [10, 10], [0, 10]] }] },
      { n: 0, c: [{ i: 1, pts: [[20, 20], [30, 20], [30, 30], [20, 30]] }] },
    ],
  }];
  assertMatchesReference('single-point-span-zero', singlePtLayers);
  propagateCopperLayerNets(singlePtLayers);
  assert.strictEqual(singlePtLayers[0].polys[0].n, 6);
  assert.strictEqual(singlePtLayers[0].polys[1].n, 0);

  // Horizontal collinear points (spanY === 0)
  const horizLayers = [{
    pads: [
      [2, 5, 'c', 0.2, 0.2, 0, 3],
      [8, 5, 'c', 0.2, 0.2, 0, 3],
    ],
    lines: [],
    arcs: [],
    polys: [{ n: 0, c: [{ i: 1, pts: [[0, 0], [10, 0], [10, 10], [0, 10]] }] }],
  }];
  assertMatchesReference('collinear-spanY-zero', horizLayers);

  console.log('PASS: testEdgeCases');
}

testMultiLayerBoards();
testTieBreakingOrder();
testConcavePolygons();
testEdgeCases();
console.log('ALL POLYGON NET VOTING TESTS PASSED');
