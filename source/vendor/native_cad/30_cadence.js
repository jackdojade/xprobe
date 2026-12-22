// ── Cadence / Specctra Native CAD Parsers (.dsn, binary .brd/.DSN) ──────────

// Shared security & resource budgets (mirrors NATIVE_CAD_BUDGETS in 00_common.js)
const CADENCE_BUDGETS = Object.freeze({
  MAX_CAD_FILE_BYTES: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_CAD_FILE_BYTES) || 128 * 1024 * 1024,
  MAX_STREAM_BYTES: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_STREAM_BYTES) || 64 * 1024 * 1024,
  MAX_TEXT_BYTES: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_TEXT_BYTES) || 64 * 1024 * 1024,
  MAX_CHAIN_SECTORS: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_CHAIN_SECTORS) || 262144,
  MAX_DIR_ENTRIES: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_DIR_ENTRIES) || 65536,
  MAX_TREE_DEPTH: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_TREE_DEPTH) || 64,
  MAX_RECORDS: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_RECORDS) || 2000000,
  MAX_STRINGS: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_STRINGS) || 2000000,
  MAX_FUTURE_DEPTH: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_FUTURE_DEPTH) || 32,
  MAX_PAGE_OBJECTS: (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_PAGE_OBJECTS) || 500000,
});

function cadenceSafeCoord(val, scale) {
  const n = Number(val) * Number(scale);
  if (!Number.isFinite(n) || Math.abs(n) > 1e7) return null;
  return n;
}

function cadenceToUint8(bytes) {
  if (bytes instanceof Uint8Array) return bytes;
  if (bytes instanceof ArrayBuffer) return new Uint8Array(bytes);
  if (ArrayBuffer.isView(bytes)) return new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  throw new TypeError('Expected Uint8Array or ArrayBuffer input.');
}

function cadenceDecodeLatin1(u8, start, end) {
  const s = Math.max(0, start);
  const e = Math.min(u8.byteLength, end);
  if (e <= s) return '';
  const chunks = [];
  for (let i = s; i < e; i += 4096) {
    const hi = Math.min(e, i + 4096);
    chunks.push(String.fromCharCode.apply(null, u8.subarray(i, hi)));
  }
  return chunks.join('');
}

function cadenceDecodeUtf16Le(u8, start, end) {
  const s = Math.max(0, start);
  const e = Math.min(u8.byteLength, end);
  const chars = [];
  for (let i = s; i + 1 < e; i += 2) {
    const code = u8[i] | (u8[i + 1] << 8);
    if (code === 0) break;
    chars.push(String.fromCharCode(code));
  }
  return chars.join('');
}

function cadenceSampleArc(x1, y1, x2, y2, cx, cy, r, maxSegs = 24) {
  if (!Number.isFinite(r) || r <= 1e-6 || !Number.isFinite(cx) || !Number.isFinite(cy)) {
    return [[x1, y1], [x2, y2]];
  }
  const a1 = Math.atan2(y1 - cy, x1 - cx);
  const a2 = Math.atan2(y2 - cy, x2 - cx);
  let delta = a2 - a1;
  while (delta > Math.PI) delta -= Math.PI * 2;
  while (delta < -Math.PI) delta += Math.PI * 2;
  if (Math.abs(delta) < 1e-4) return [[x1, y1], [x2, y2]];
  const n = Math.max(4, Math.min(maxSegs, Math.ceil((Math.abs(delta) / (Math.PI / 2)) * 8)));
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = a1 + (delta * i) / n;
    pts.push([roundNum(cx + r * Math.cos(a)), roundNum(cy + r * Math.sin(a))]);
  }
  return pts;
}

function cadenceUnitToMm(unitStr) {
  const u = String(unitStr || 'um').toLowerCase();
  if (u === 'mm') return 1.0;
  if (u === 'cm') return 10.0;
  if (u === 'um' || u === 'micron') return 0.001;
  if (u === 'mil') return 0.0254;
  if (u === 'inch' || u === 'in') return 25.4;
  return 0.001;
}

function cadenceChainSegmentsToPolys(segments, tol = 0.05) {
  if (!segments.length) return [];
  const remaining = segments.map((s) => ({
    x1: s[0], y1: s[1], x2: s[2], y2: s[3], used: false,
  }));
  const polys = [];
  const closeEnough = (ax, ay, bx, by) => Math.hypot(ax - bx, ay - by) <= tol;
  for (let i = 0; i < remaining.length; i++) {
    if (remaining[i].used) continue;
    remaining[i].used = true;
    const pts = [[roundNum(remaining[i].x1), roundNum(remaining[i].y1)], [roundNum(remaining[i].x2), roundNum(remaining[i].y2)]];
    let progressed = true;
    while (progressed && pts.length < 20000) {
      progressed = false;
      const tail = pts[pts.length - 1];
      if (pts.length >= 4 && closeEnough(tail[0], tail[1], pts[0][0], pts[0][1])) break;
      for (let j = 0; j < remaining.length; j++) {
        const s = remaining[j];
        if (s.used) continue;
        if (closeEnough(tail[0], tail[1], s.x1, s.y1)) {
          s.used = true;
          pts.push([roundNum(s.x2), roundNum(s.y2)]);
          progressed = true;
          break;
        }
        if (closeEnough(tail[0], tail[1], s.x2, s.y2)) {
          s.used = true;
          pts.push([roundNum(s.x1), roundNum(s.y1)]);
          progressed = true;
          break;
        }
      }
    }
    if (pts.length >= 3) {
      polys.push(pts);
    }
  }
  return polys;
}

// ── Adapter 7: Specctra DSN (.dsn) ──────────────────────────────────────────

function stripSpecctraComments(text) {
  // Normalize Specctra's literal (string_quote ") directive so it doesn't open an unterminated quote
  const pre = String(text || '').replace(/\(\s*string_quote\s+"\s*\)/gi, '(string_quote "\\"")');
  let out = '';
  let inQuote = false;
  for (let i = 0; i < pre.length; i++) {
    const ch = pre[i];
    if (ch === '\\' && inQuote && i + 1 < pre.length) {
      out += ch + pre[i + 1];
      i++;
    } else if (ch === '"') {
      inQuote = !inQuote;
      out += ch;
    } else if (ch === '#' && !inQuote) {
      while (i < pre.length && pre[i] !== '\n') i++;
      if (i < pre.length) out += '\n';
    } else {
      out += ch;
    }
  }
  return out;
}

function specctraQarcPoints(x1, y1, x2, y2, cx, cy, segs = 10) {
  if (!Number.isFinite(cx) || !Number.isFinite(cy)) return [[x1, y1], [x2, y2]];
  const r = Math.hypot(x1 - cx, y1 - cy);
  if (r <= 1e-6) return [[x1, y1], [x2, y2]];
  return cadenceSampleArc(x1, y1, x2, y2, cx, cy, r, segs);
}

function specctraResolveScale(node, fallbackScale) {
  if (!Array.isArray(node)) return fallbackScale;
  const resN = sexprChild(node, 'resolution');
  if (resN && resN.length >= 3) {
    const unitMm = cadenceUnitToMm(resN[1]);
    const divisor = Math.max(1e-9, sexprNum(resN[2], 1));
    const s = unitMm / divisor;
    if (Number.isFinite(s) && s > 0) return s;
  }
  const unitN = sexprChild(node, 'unit');
  if (unitN && unitN.length >= 2) {
    const unitMm = cadenceUnitToMm(unitN[1]);
    if (Number.isFinite(unitMm) && unitMm > 0) return unitMm;
  }
  return fallbackScale;
}

function parseSpecctraDsnText(text, fileName) {
  const raw = String(text || '').replace(/^\uFEFF/, '');
  if (raw.length > CADENCE_BUDGETS.MAX_TEXT_BYTES) {
    throw createResourceLimitError(
      `Specctra DSN "${fileName || 'unknown'}" exceeds maximum allowed size (${Math.round(CADENCE_BUDGETS.MAX_TEXT_BYTES / (1024 * 1024))} MB).`
    );
  }
  const cleaned = stripSpecctraComments(raw);
  const tree = parseKicadSexprTree(cleaned);
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'pcb') {
    throw new Error(`Invalid Specctra DSN "${fileName}": expected (pcb ...) root.`);
  }

  // Root unit / resolution scaling to mm (supports standalone (unit ...) and cm)
  const rootScale = specctraResolveScale(tree, 0.001);

  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const layerMeta = new Map(); // name -> { type, index }
  const getCopperBucket = (name) => {
    const key = String(name || 'F.Cu');
    if (isUnsafeKey(key)) return { pads: [], lines: [], arcs: [], polys: [] };
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const keepoutLayer = {
    name: 'KEEPOUT',
    label: 'KEEPOUT (Keepout)',
    type: 'DOCUMENT',
    group: 'document',
    side: 'both',
    color: '#F59E0B',
    pads: [],
    lines: [],
    arcs: [],
    polys: [],
  };
  const drillPads = [];
  const boardRawLines = [];
  const boardPolys = [];
  const defaultVias = [];

  const extractPolyFromGeom = (geom, sc) => {
    if (!Array.isArray(geom)) return null;
    const gt = String(geom[0] || '').toLowerCase();
    if (gt === 'path') {
      const pts = [];
      for (let i = 3; i + 1 < geom.length; i += 2) {
        const x = cadenceSafeCoord(sexprNum(geom[i]), sc);
        const y = cadenceSafeCoord(sexprNum(geom[i + 1]), sc);
        if (x !== null && y !== null) pts.push([roundNum(x), roundNum(y)]);
      }
      return pts.length >= 2 ? { pts, closed: false } : null;
    }
    if (gt === 'polyline_path') {
      const pts = [];
      for (let i = 3; i + 1 < geom.length; i += 2) {
        const x = cadenceSafeCoord(sexprNum(geom[i]), sc);
        const y = cadenceSafeCoord(sexprNum(geom[i + 1]), sc);
        if (x !== null && y !== null) pts.push([roundNum(x), roundNum(y)]);
      }
      return pts.length >= 2 ? { pts, closed: false } : null;
    }
    if (gt === 'polygon') {
      const pts = [];
      for (let i = 3; i + 1 < geom.length; i += 2) {
        const x = cadenceSafeCoord(sexprNum(geom[i]), sc);
        const y = cadenceSafeCoord(sexprNum(geom[i + 1]), sc);
        if (x !== null && y !== null) pts.push([roundNum(x), roundNum(y)]);
      }
      return pts.length >= 3 ? { pts, closed: true } : null;
    }
    if (gt === 'rect') {
      const x1 = cadenceSafeCoord(sexprNum(geom[2]), sc);
      const y1 = cadenceSafeCoord(sexprNum(geom[3]), sc);
      const x2 = cadenceSafeCoord(sexprNum(geom[4]), sc);
      const y2 = cadenceSafeCoord(sexprNum(geom[5]), sc);
      if (x1 === null || y1 === null || x2 === null || y2 === null) return null;
      return {
        pts: [[roundNum(x1), roundNum(y1)], [roundNum(x2), roundNum(y1)], [roundNum(x2), roundNum(y2)], [roundNum(x1), roundNum(y2)]],
        closed: true,
      };
    }
    if (gt === 'circle') {
      const d = Math.abs(sexprNum(geom[2], 0)) * sc;
      const r = d * 0.5;
      const cx = cadenceSafeCoord(sexprNum(geom[3], 0), sc) || 0;
      const cy = cadenceSafeCoord(sexprNum(geom[4], 0), sc) || 0;
      if (!Number.isFinite(r) || r <= 0) return null;
      return { pts: makeCirclePts(cx, cy, r, 24), closed: true };
    }
    if (gt === 'qarc') {
      // (qarc layer width x1 y1 x2 y2 cx cy)
      const x1 = cadenceSafeCoord(sexprNum(geom[3]), sc);
      const y1 = cadenceSafeCoord(sexprNum(geom[4]), sc);
      const x2 = cadenceSafeCoord(sexprNum(geom[5]), sc);
      const y2 = cadenceSafeCoord(sexprNum(geom[6]), sc);
      const cx = cadenceSafeCoord(sexprNum(geom[7]), sc);
      const cy = cadenceSafeCoord(sexprNum(geom[8]), sc);
      if (x1 === null || y1 === null || x2 === null || y2 === null || cx === null || cy === null) return null;
      return { pts: specctraQarcPoints(x1, y1, x2, y2, cx, cy, 12), closed: false };
    }
    return null;
  };

  // 1. Structure -> layers, boundary, keepouts, planes, default vias
  const structN = sexprChild(tree, 'structure');
  const structScale = specctraResolveScale(structN, rootScale);
  const layerOrder = [];
  if (structN) {
    let fallbackIdx = 0;
    for (const lyr of sexprChildren(structN, 'layer')) {
      const lname = String(lyr[1] || '').trim();
      if (!lname || isUnsafeKey(lname)) continue;
      const typeNode = sexprChild(lyr, 'type');
      const ltype = typeNode ? String(typeNode[1] || 'signal').toLowerCase() : 'signal';
      let lidx = fallbackIdx++;
      const propNode = sexprChild(lyr, 'property');
      if (propNode) {
        const idxNode = sexprChild(propNode, 'index');
        if (idxNode && idxNode.length >= 2) {
          const parsedIdx = parseInt(String(idxNode[1]), 10);
          if (Number.isFinite(parsedIdx)) lidx = parsedIdx;
        }
      }
      layerMeta.set(lname, { type: ltype, index: lidx });
      layerOrder.push({ name: lname, index: lidx, type: ltype });
      getCopperBucket(lname);
    }
    layerOrder.sort((a, b) => a.index - b.index);

    const viaDefN = sexprChild(structN, 'via');
    if (viaDefN) {
      for (let i = 1; i < viaDefN.length; i++) {
        if (typeof viaDefN[i] === 'string' && viaDefN[i]) defaultVias.push(viaDefN[i]);
      }
    }

    for (const bnd of sexprChildren(structN, 'boundary')) {
      for (let i = 1; i < bnd.length; i++) {
        const item = bnd[i];
        if (!Array.isArray(item)) continue;
        const g = extractPolyFromGeom(item, structScale);
        if (!g) continue;
        if (g.closed || g.pts.length >= 3) {
          boardPolys.push(g.pts);
        } else {
          for (let j = 0; j + 1 < g.pts.length; j++) {
            boardRawLines.push([g.pts[j][0], g.pts[j][1], g.pts[j + 1][0], g.pts[j + 1][1]]);
          }
        }
      }
    }

    for (const koTag of ['keepout', 'via_keepout', 'place_keepout']) {
      for (const ko of sexprChildren(structN, koTag)) {
        for (let i = 1; i < ko.length; i++) {
          const item = ko[i];
          if (!Array.isArray(item)) continue;
          const g = extractPolyFromGeom(item, structScale);
          if (g && g.pts.length >= 2) {
            keepoutLayer.polys.push({ n: 0, c: [{ i: 1, pts: g.pts }] });
          }
        }
      }
    }

    for (const pl of sexprChildren(structN, 'plane')) {
      const netName = String(pl[1] || '').trim();
      const netIdx = netName && !isUnsafeKey(netName) ? netReg.getOrAdd(netName) : 0;
      for (let i = 2; i < pl.length; i++) {
        const item = pl[i];
        if (!Array.isArray(item)) continue;
        const lyr = String(item[1] || '');
        const g = extractPolyFromGeom(item, structScale);
        if (g && g.pts.length >= 3 && lyr && !isUnsafeKey(lyr)) {
          getCopperBucket(lyr).polys.push({ n: netIdx, c: [{ i: 1, pts: g.pts }] });
        }
      }
    }
  }
  const topLayer = (layerOrder[0] && layerOrder[0].name) || 'F.Cu';
  const botLayer = layerOrder.length >= 2 ? layerOrder[layerOrder.length - 1].name : topLayer;

  // 2. Library -> padstacks & images (inherit structure resolution when not set at root)
  const padstacks = new Map(); // name -> { shapes, drill, attach }
  const images = new Map();
  const libN = sexprChild(tree, 'library');
  const libScale = specctraResolveScale(libN, structScale);
  if (libN) {
    for (const ps of sexprChildren(libN, 'padstack')) {
      const psName = String(ps[1] || '');
      if (!psName || isUnsafeKey(psName)) continue;
      const shapes = [];
      let drill = 0;
      const attachNode = sexprChild(ps, 'attach');
      const attachOff = attachNode && String(attachNode[1] || '').toLowerCase() === 'off';
      const holeNode = sexprChild(ps, 'hole');
      if (holeNode && holeNode.length >= 3) {
        const hType = String(holeNode[1] || '').toLowerCase();
        if (hType === 'circle') {
          drill = Math.abs(sexprNum(holeNode[2], 0)) * libScale;
        } else if (hType === 'rect' && holeNode.length >= 6) {
          drill = Math.min(
            Math.abs(sexprNum(holeNode[4]) - sexprNum(holeNode[2])),
            Math.abs(sexprNum(holeNode[5]) - sexprNum(holeNode[3]))
          ) * libScale;
        }
      }
      for (const sh of sexprChildren(ps, 'shape')) {
        const geom = sh[1];
        if (!Array.isArray(geom)) continue;
        const gType = String(geom[0] || '').toLowerCase();
        const gLyr = String(geom[1] || topLayer);
        if (gType === 'circle') {
          const d = Math.abs(sexprNum(geom[2], 0)) * libScale;
          const ox = geom.length >= 5 ? (cadenceSafeCoord(sexprNum(geom[3], 0), libScale) || 0) : 0;
          const oy = geom.length >= 5 ? (cadenceSafeCoord(sexprNum(geom[4], 0), libScale) || 0) : 0;
          shapes.push({ layer: gLyr, st: 0, w: d, h: d, ox, oy, rot: 0 });
        } else if (gType === 'rect') {
          const rx1 = sexprNum(geom[2]) * libScale;
          const ry1 = sexprNum(geom[3]) * libScale;
          const rx2 = sexprNum(geom[4]) * libScale;
          const ry2 = sexprNum(geom[5]) * libScale;
          const w = Math.abs(rx2 - rx1);
          const h = Math.abs(ry2 - ry1);
          shapes.push({
            layer: gLyr, st: 1, w: w || 0.8, h: h || 0.8,
            ox: (rx1 + rx2) * 0.5, oy: (ry1 + ry2) * 0.5, rot: 0,
          });
        } else if (gType === 'path') {
          const pw = Math.abs(sexprNum(geom[2], 0)) * libScale || 0.8;
          if (geom.length >= 7) {
            const x1 = sexprNum(geom[3]) * libScale;
            const y1 = sexprNum(geom[4]) * libScale;
            const x2 = sexprNum(geom[5]) * libScale;
            const y2 = sexprNum(geom[6]) * libScale;
            const dx = x2 - x1;
            const dy = y2 - y1;
            const len = Math.hypot(dx, dy);
            const pathRot = len > 1e-6 ? (Math.atan2(dy, dx) * 180) / Math.PI : 0;
            shapes.push({
              layer: gLyr, st: 2, w: len + pw, h: pw,
              ox: (x1 + x2) * 0.5, oy: (y1 + y2) * 0.5, rot: pathRot,
            });
          } else {
            shapes.push({ layer: gLyr, st: 2, w: pw, h: pw, ox: 0, oy: 0, rot: 0 });
          }
        } else if (gType === 'polygon') {
          let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
          const polyPts = [];
          for (let i = 3; i + 1 < geom.length; i += 2) {
            const px = cadenceSafeCoord(sexprNum(geom[i]), libScale);
            const py = cadenceSafeCoord(sexprNum(geom[i + 1]), libScale);
            if (px === null || py === null) continue;
            polyPts.push([px, py]);
            if (px < minX) minX = px; if (px > maxX) maxX = px;
            if (py < minY) minY = py; if (py > maxY) maxY = py;
          }
          if (polyPts.length >= 3 && Number.isFinite(minX)) {
            shapes.push({
              layer: gLyr, st: 1,
              w: Math.max(0.1, maxX - minX),
              h: Math.max(0.1, maxY - minY),
              ox: (minX + maxX) * 0.5,
              oy: (minY + maxY) * 0.5,
              rot: 0,
              polyPts,
            });
          }
        }
      }
      padstacks.set(psName, { shapes, drill, attachOff });
    }
    for (const img of sexprChildren(libN, 'image')) {
      const imgName = String(img[1] || '');
      if (!imgName || isUnsafeKey(imgName)) continue;
      const def = { outlines: [], pins: [] };
      for (const ol of sexprChildren(img, 'outline')) {
        for (let i = 1; i < ol.length; i++) {
          const geom = ol[i];
          if (!Array.isArray(geom)) continue;
          const g = extractPolyFromGeom(geom, libScale);
          if (g && g.pts.length >= 2) {
            const pts = g.closed ? g.pts.concat([g.pts[0]]) : g.pts;
            def.outlines.push(pts);
          }
        }
      }
      for (const pn of sexprChildren(img, 'pin')) {
        // (pin padstackName [(rotate deg)] pinId x y)
        let idx = 2;
        let pinRot = 0;
        if (Array.isArray(pn[idx]) && String(pn[idx][0]).toLowerCase() === 'rotate') {
          pinRot = sexprNum(pn[idx][1], 0);
          idx++;
        }
        const psName = String(pn[1] || '');
        const pinId = String(pn[idx] || '');
        const px = cadenceSafeCoord(sexprNum(pn[idx + 1]), libScale) || 0;
        const py = cadenceSafeCoord(sexprNum(pn[idx + 2]), libScale) || 0;
        def.pins.push({ psName, pinId, x: px, y: py, rot: pinRot });
      }
      images.set(imgName, def);
    }
  }

  // 3. Placement pre-pass -> collect placed refdes set for accurate net-pin splitting
  const placeN = sexprChild(tree, 'placement');
  const placeScale = specctraResolveScale(placeN, structScale);
  const placedRefdesSet = new Set();
  const placedRecords = [];
  if (placeN) {
    for (const comp of sexprChildren(placeN, 'component')) {
      const imgName = String(comp[1] || '');
      for (const pl of sexprChildren(comp, 'place')) {
        const refdes = String(pl[1] || '').trim();
        if (!refdes || isUnsafeKey(refdes)) continue;
        placedRefdesSet.add(refdes);
        placedRecords.push({ imgName, pl, refdes });
      }
    }
  }
  const placedRefdesSorted = Array.from(placedRefdesSet).sort((a, b) => b.length - a.length);

  // 4. Network -> net-pin map (match longest placed refdes prefix first for pins containing '-')
  const compPinNet = new Map();
  const netClasses = new Map();
  const netN = sexprChild(tree, 'network');
  if (netN) {
    for (const cl of sexprChildren(netN, 'class')) {
      const clName = String(cl[1] || '').trim();
      if (clName && !isUnsafeKey(clName)) {
        const members = [];
        for (let i = 2; i < cl.length; i++) {
          if (typeof cl[i] === 'string' && cl[i]) members.push(cl[i]);
        }
        netClasses.set(clName, members);
      }
    }
    for (const n of sexprChildren(netN, 'net')) {
      const netName = String(n[1] || '').trim();
      if (!netName || isUnsafeKey(netName)) continue;
      netReg.getOrAdd(netName);
      const pinsN = sexprChild(n, 'pins');
      if (pinsN) {
        for (let i = 1; i < pinsN.length; i++) {
          const tok = String(pinsN[i] || '');
          let matchedRef = '';
          let matchedPin = '';
          if (tok.includes('-')) {
            // Fast path: match placed refdes set (handles pins like J1-A-1)
            for (const ref of placedRefdesSorted) {
              if (tok.startsWith(ref + '-') && tok.length > ref.length + 1) {
                matchedRef = ref;
                matchedPin = tok.slice(ref.length + 1);
                break;
              }
            }
            if (!matchedRef) {
              const dash = tok.lastIndexOf('-');
              if (dash > 0) {
                matchedRef = tok.slice(0, dash);
                matchedPin = tok.slice(dash + 1);
              }
            }
          }
          if (matchedRef && !isUnsafeKey(matchedRef)) {
            compPinNet.set(`${matchedRef}\0${matchedPin}`, netName);
          }
        }
      }
    }
  }

  // 5. Placement -> components & pads
  const components = [];
  const odbBom = Object.create(null);
  for (const { imgName, pl, refdes } of placedRecords) {
    const imgDef = images.get(imgName);
    const cx = cadenceSafeCoord(sexprNum(pl[2]), placeScale) || 0;
    const cy = cadenceSafeCoord(sexprNum(pl[3]), placeScale) || 0;
    const sideRaw = String(pl[4] || 'front').toLowerCase();
    const side = sideRaw === 'back' || sideRaw === 'bottom' ? 'bot' : 'top';
    const rot = sexprNum(pl[5], 0);
    const mirrored = side === 'bot';

    // Optional (PN ...) / (property ...) metadata on (place ...)
    let partNum = '';
    let valueStr = '';
    let mpnStr = '';
    let descStr = '';
    const pnNode = sexprChild(pl, 'PN');
    if (pnNode && pnNode.length >= 2) partNum = String(pnNode[1] || '').trim();
    const propNode = sexprChild(pl, 'property');
    if (propNode) {
      for (let i = 1; i < propNode.length; i++) {
        const kv = propNode[i];
        if (!Array.isArray(kv) || kv.length < 2) continue;
        const k = String(kv[0] || '').toLowerCase();
        const v = String(kv[1] || '').trim();
        if (k === 'value') valueStr = v;
        else if (k === 'mpn' || k === 'partnumber' || k === 'pn') mpnStr = v;
        else if (k === 'description' || k === 'desc') descStr = v;
      }
    }

    let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
    const expandComp = (x, y) => {
      if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
      if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
    };
    const pinsOut = [];
    const compNets = [];
    const silkBucket = side === 'bot' ? silkBot : silkTop;

    if (imgDef) {
      for (const olPts of imgDef.outlines) {
        const wpts = olPts.map(([lx, ly]) => xformEaglePt(lx, ly, cx, cy, rot, mirrored));
        for (let i = 0; i < wpts.length - 1; i++) {
          expandComp(wpts[i][0], wpts[i][1]); expandComp(wpts[i + 1][0], wpts[i + 1][1]);
          silkBucket.lines.push([wpts[i][0], wpts[i][1], wpts[i + 1][0], wpts[i + 1][1], 0.12, 0]);
        }
      }
      const flipLayerForSide = (lyrName) => {
        if (!mirrored) return lyrName;
        const li = layerOrder.findIndex((lo) => lo.name === lyrName);
        if (li >= 0) return layerOrder[layerOrder.length - 1 - li].name;
        if (lyrName === topLayer) return botLayer;
        if (lyrName === botLayer) return topLayer;
        return lyrName;
      };
      for (const pn of imgDef.pins) {
        const [wx, wy] = xformEaglePt(pn.x, pn.y, cx, cy, rot, mirrored);
        const netName = compPinNet.get(`${refdes}\0${pn.pinId}`) || '';
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        pinsOut.push({ pin: pn.pinId, x: wx, y: wy, net: netName });
        if (netName && !compNets.includes(netName)) compNets.push(netName);
        const psObj = padstacks.get(pn.psName);
        const psShapes = (psObj && psObj.shapes.length)
          ? psObj.shapes
          : [{ layer: topLayer, st: 0, w: 0.8, h: 0.8, ox: 0, oy: 0, rot: 0 }];
        const pinRot = pn.rot || 0;
        const totalPinRot = mirrored ? (rot - pinRot) : (rot + pinRot);
        const pinRad = (pinRot * Math.PI) / 180;
        const cosP = Math.cos(pinRad), sinP = Math.sin(pinRad);
        for (const sh of psShapes) {
          let px = wx, py = wy;
          if (sh.ox || sh.oy) {
            const rox = sh.ox * cosP - sh.oy * sinP;
            const roy = sh.ox * sinP + sh.oy * cosP;
            [px, py] = xformEaglePt(pn.x + rox, pn.y + roy, cx, cy, rot, mirrored);
          }
          const padCwRot = roundNum((-(totalPinRot + (sh.rot || 0)) % 360 + 360) % 360, 1);
          const targetLayer = flipLayerForSide(sh.layer || topLayer);
          const bucket = getCopperBucket(targetLayer);
          bucket.pads.push([px, py, sh.st, roundNum(sh.w), roundNum(sh.h), padCwRot, netIdx, 0]);
          if (sh.polyPts && sh.polyPts.length >= 3) {
            const worldPoly = sh.polyPts.map(([lx, ly]) => {
              const rlx = lx * cosP - ly * sinP;
              const rly = lx * sinP + ly * cosP;
              return xformEaglePt(pn.x + rlx, pn.y + rly, cx, cy, rot, mirrored);
            });
            bucket.polys.push({ n: netIdx, c: [{ i: 1, pts: worldPoly }] });
          }
          const r = Math.max(sh.w, sh.h) * 0.5;
          expandComp(px - r, py - r); expandComp(px + r, py + r);
        }
        const explicitDrill = psObj ? psObj.drill : 0;
        if (explicitDrill > 0 || (psObj && !psObj.attachOff && psShapes.length >= 2)) {
          const drill = roundNum(explicitDrill > 0 ? explicitDrill : Math.min(psShapes[0].w, psShapes[0].h) * 0.5);
          if (drill > 0) drillPads.push([wx, wy, 0, drill, drill, 0, netIdx, 0]);
        }
      }
    }

    if (!Number.isFinite(cMinX)) {
      cMinX = cx - 1; cMaxX = cx + 1; cMinY = cy - 1; cMaxY = cy + 1;
    }
    const poly = [
      [roundNum(cMinX), roundNum(cMinY)],
      [roundNum(cMaxX), roundNum(cMinY)],
      [roundNum(cMaxX), roundNum(cMaxY)],
      [roundNum(cMinX), roundNum(cMaxY)],
    ];
    components.push({
      refdes, side, x: roundNum(cx), y: roundNum(cy), rot: roundNum((-rot % 360 + 360) % 360, 1),
      pkg: imgName, part: partNum || mpnStr, bbox: [roundNum(cMinX), roundNum(cMinY), roundNum(cMaxX), roundNum(cMaxY)],
      poly, pins: pinsOut, nets: compNets,
    });
    odbBom[refdes] = {
      mpn: mpnStr || partNum, mfg: '', value: valueStr, tolerance: '', voltage: '', dielectric: '', package: imgName,
      desc: descStr, status: 'POPULATED', block: '', library: '', cell: imgName,
      dxdb_lib: '', in_bom: false, in_odb: true, pin_count: pinsOut.length,
    };
  }

  // 6. Wiring -> routed copper tracks, polygons, polyline_path, qarc & vias
  const wiringN = sexprChild(tree, 'wiring');
  const wireScale = specctraResolveScale(wiringN, structScale);
  if (wiringN) {
    for (const wire of sexprChildren(wiringN, 'wire')) {
      const netNode = sexprChild(wire, 'net');
      const netName = netNode ? String(netNode[1] || '').trim() : '';
      const netIdx = netName && !isUnsafeKey(netName) ? netReg.getOrAdd(netName) : 0;

      for (const pthTag of ['path', 'polyline_path']) {
        for (const pth of sexprChildren(wire, pthTag)) {
          const lyr = String(pth[1] || topLayer);
          const w = roundNum(Math.abs(sexprNum(pth[2], 0)) * wireScale || 0.25);
          const b = getCopperBucket(lyr);
          for (let i = 3; i + 3 < pth.length; i += 2) {
            const x1 = cadenceSafeCoord(sexprNum(pth[i]), wireScale);
            const y1 = cadenceSafeCoord(sexprNum(pth[i + 1]), wireScale);
            const x2 = cadenceSafeCoord(sexprNum(pth[i + 2]), wireScale);
            const y2 = cadenceSafeCoord(sexprNum(pth[i + 3]), wireScale);
            if (x1 !== null && y1 !== null && x2 !== null && y2 !== null) {
              b.lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), w, netIdx]);
            }
          }
        }
      }
      for (const pg of sexprChildren(wire, 'polygon')) {
        const lyr = String(pg[1] || topLayer);
        const g = extractPolyFromGeom(pg, wireScale);
        if (g && g.pts.length >= 3) {
          getCopperBucket(lyr).polys.push({ n: netIdx, c: [{ i: 1, pts: g.pts }] });
        }
      }
      for (const qa of sexprChildren(wire, 'qarc')) {
        const lyr = String(qa[1] || topLayer);
        const w = roundNum(Math.abs(sexprNum(qa[2], 0)) * wireScale || 0.25);
        const g = extractPolyFromGeom(qa, wireScale);
        if (g && g.pts.length >= 2) {
          const b = getCopperBucket(lyr);
          for (let i = 0; i + 1 < g.pts.length; i++) {
            b.lines.push([g.pts[i][0], g.pts[i][1], g.pts[i + 1][0], g.pts[i + 1][1], w, netIdx]);
          }
        }
      }
    }
    for (const via of sexprChildren(wiringN, 'via')) {
      const psName = String(via[1] || defaultVias[0] || '');
      const vx = cadenceSafeCoord(sexprNum(via[2]), wireScale);
      const vy = cadenceSafeCoord(sexprNum(via[3]), wireScale);
      if (vx === null || vy === null) continue;
      const rvx = roundNum(vx), rvy = roundNum(vy);
      const netNode = sexprChild(via, 'net');
      const netName = netNode ? String(netNode[1] || '').trim() : '';
      const netIdx = netName && !isUnsafeKey(netName) ? netReg.getOrAdd(netName) : 0;
      const psObj = padstacks.get(psName);
      const psShapes = (psObj && psObj.shapes.length)
        ? psObj.shapes
        : [{ layer: topLayer, st: 0, w: 0.6, h: 0.6 }, { layer: botLayer, st: 0, w: 0.6, h: 0.6 }];
      const targetLayers = psShapes.map((sh) => sh.layer || topLayer);
      const spansThrough = targetLayers.includes(topLayer) && targetLayers.includes(botLayer);
      const allLayerNames = spansThrough ? layerOrder.map((lo) => lo.name) : null;
      const viaDiam = psShapes[0]?.w || 0.6;
      const drill = psObj && psObj.drill > 0 ? psObj.drill : viaDiam * 0.5;
      emitNativeVia(getCopperBucket, drillPads, rvx, rvy, viaDiam, drill, netIdx, targetLayers, allLayerNames);
    }
  }

  const miscLayers = { silkTop, silkBot };
  if (keepoutLayer.polys.length) miscLayers.extraLayers = [keepoutLayer];

  const result = finalizeNativePcb(
    fileName,
    'specctra_dsn',
    routeLayers,
    miscLayers,
    drillPads,
    boardRawLines,
    boardPolys,
    netReg,
    components,
    odbBom
  );
  // Annotate layer types (signal/power/mixed/jumper) & order from (property (index N))
  if (result && result.pcb && Array.isArray(result.pcb.layers)) {
    for (const l of result.pcb.layers) {
      if (l.group === 'copper' && layerMeta.has(l.name)) {
        const meta = layerMeta.get(l.name);
        if (meta.type === 'power') l.type = 'POWER_GROUND';
        else if (meta.type === 'mixed') l.type = 'MIXED';
        else if (meta.type === 'jumper') l.type = 'JUMPER';
      }
    }
  }
  if (netClasses.size) {
    result.pcb.net_classes = Object.fromEntries(netClasses.entries());
  }
  return result;
}

// ── Adapter 8: Cadence Allegro Binary PCB (.brd, .mcm, .dra) — v16.x ────────

const ALLEGRO_SUPPORTED_MAJOR = 0x0013; // v16.x

function describeAllegroVersion(major) {
  switch (major) {
    case 0x0011: return 'Allegro v14.x (0x0011xxxx)';
    case 0x0012: return 'Allegro v15.x (0x0012xxxx)';
    case 0x0013: return 'Allegro v16.x (0x0013xxxx)';
    case 0x0014: return 'Allegro v17.x (0x0014xxxx)';
    case 0x0015: return 'Allegro v18/v22.x (0x0015xxxx)';
    case 0x0016: return 'Allegro v23.x (0x0016xxxx)';
    case 0x0017: return 'Allegro v24+ (0x0017xxxx)';
    default: return `Allegro/unknown binary (0x${major.toString(16).padStart(4, '0')}xxxx)`;
  }
}

function readAllegroWordSwappedF64(dv, off) {
  if (off < 0 || off + 8 > dv.byteLength) return NaN;
  const hi = dv.getUint32(off, true);
  const lo = dv.getUint32(off + 4, true);
  const tmp = new ArrayBuffer(8);
  const tdv = new DataView(tmp);
  tdv.setUint32(0, lo, true);
  tdv.setUint32(4, hi, true);
  const val = tdv.getFloat64(0, true);
  return Number.isFinite(val) ? val : NaN;
}

function parseAllegroPcbBytes(bytes, fileName, _opts = {}) {
  const u8 = cadenceToUint8(bytes);
  const label = fileName || 'unknown.brd';
  if (u8.byteLength > CADENCE_BUDGETS.MAX_CAD_FILE_BYTES) {
    throw createResourceLimitError(
      `Allegro PCB "${label}" exceeds maximum allowed size (${Math.round(CADENCE_BUDGETS.MAX_CAD_FILE_BYTES / (1024 * 1024))} MB).`
    );
  }
  if (u8.byteLength < 0x1200) {
    throw createUnsupportedBinaryCadError(
      `Cadence Allegro v16.x binary PCB "${label}" is truncated (${u8.byteLength} bytes < 4608-byte header). ` +
      `Please export ODB++ or IPC-2581 from Allegro instead.`
    );
  }

  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  const magic = dv.getUint32(0x00, true);
  const major = magic >>> 16;
  const verRaw = cadenceDecodeLatin1(u8, 0xF8, Math.min(0x138, u8.byteLength)).split('\0')[0].replace(/[^\x20-\x7E]/g, '').trim();

  if (major !== ALLEGRO_SUPPORTED_MAJOR) {
    const verLabel = describeAllegroVersion(major) + (verRaw ? ` [${verRaw}]` : '');
    throw createUnsupportedBinaryCadError(
      `Cadence ${verLabel} file "${label}" uses an unsupported binary database schema ` +
      `(only Allegro v16.x / 0x0013xxxx is decoded natively). ` +
      `Please export ODB++ or IPC-2581 from Allegro instead.`
    );
  }

  const headerFileSize = dv.getUint32(0x20, true);
  if (headerFileSize > 0 && headerFileSize > u8.byteLength + 1024) {
    throw createUnsupportedBinaryCadError(
      `Cadence Allegro v16.x file "${label}" appears truncated (header reports ${headerFileSize} bytes, got ${u8.byteLength}). ` +
      `Please re-export the file or export ODB++ / IPC-2581.`
    );
  }

  // Units & accuracy -> mm per DBU
  const unitsWord = dv.getUint32(0x16C, true);
  const unitCode = (unitsWord >>> 8) & 0xFF;
  const accuracy = (unitsWord >>> 16) & 0xFF;
  const dbuPerUnit = accuracy <= 9 ? Math.pow(10, accuracy) : (dv.getUint32(0x26C, true) || 100);
  const unitMm = unitCode === 1 ? 0.0254 : unitCode === 2 ? 1.0 : unitCode === 3 ? 25.4 : unitCode === 4 ? 0.001 : unitCode === 5 ? 10.0 : 0.0254;
  const scale = unitMm / Math.max(1, dbuPerUnit); // BBB: 0.0254 / 100 = 0.000254 mm/DBU

  // Drawing extents (fallback bbox sanity check)
  const extMinX = dv.getInt32(0x170, true);
  const extMinY = dv.getInt32(0x174, true);
  const extMaxX = dv.getInt32(0x178, true);
  const extMaxY = dv.getInt32(0x17C, true);
  const coordLimitDbu = Math.max(
    1e7,
    Math.abs(extMaxX - extMinX) * 4,
    Math.abs(extMaxY - extMinY) * 4
  );
  const inExtents = (x, y) => Number.isFinite(x) && Number.isFinite(y) && Math.abs(x) <= coordLimitDbu && Math.abs(y) <= coordLimitDbu;

  // String Table (0x1200 .. 0x1200 + stringTableBytes)
  const stringCount = dv.getUint32(0x194, true);
  const stringTableBytes = dv.getUint32(0x198, true);
  if (stringCount > CADENCE_BUDGETS.MAX_STRINGS || stringTableBytes > u8.byteLength - 0x1200) {
    throw createResourceLimitError(
      `Allegro PCB "${label}" has invalid or oversized string table (count=${stringCount}, bytes=${stringTableBytes}).`
    );
  }
  const strings = new Map();
  let sOff = 0x1200;
  const sEnd = 0x1200 + stringTableBytes;
  while (sOff + 4 <= sEnd && strings.size < CADENCE_BUDGETS.MAX_STRINGS) {
    const sid = dv.getUint32(sOff, true);
    sOff += 4;
    let nul = sOff;
    while (nul < sEnd && u8[nul] !== 0) nul++;
    if (nul >= sEnd) break;
    strings.set(sid, cadenceDecodeLatin1(u8, sOff, nul));
    sOff = nul + 1;
    while (sOff < sEnd && (sOff & 3) !== 0) sOff++;
  }
  const heapStart = sEnd;

  // Single linear pass indexing aligned object heap records by self_ptr
  const ptrMap = new Map(); // self_ptr -> offset (first occurrence wins)
  const ptrType = new Map(); // self_ptr -> type byte
  const clines = new Map(); // self_ptr -> { offset, layerIdx, branchPtr }
  const shapes = new Map(); // self_ptr -> { offset, cls, sub, netPtr }
  const devices = [];
  const nets = new Map(); // net_ptr -> name
  const padstacks = new Map(); // ps_ptr -> { name, drill, w, h, st }
  const fpDefs = new Map(); // fp_ptr -> name
  const refdesBySym = new Map(); // 0x2D sym_ptr -> { refdes, devInstPtr }
  const refdesByObj = new Map(); // 0x07 self_ptr -> refdes
  const placedSyms = [];
  const branches = new Map(); // branch_ptr -> net_ptr
  const vias = [];
  const pins = [];
  const layerNames = [];

  let recordCount = 0;
  let skippedBadCoords = 0;
  let skippedUnlinkedSegs = 0;

  // Detect valid heap self_ptr window from header root pointers (0x3C..0xF3)
  let minPtr = Infinity;
  let maxPtr = 0;
  for (let h = 0x3C; h + 8 <= 0xF4; h += 8) {
    const ptr = dv.getUint32(h + 4, true);
    if (ptr > 0x00100000) {
      if (ptr < minPtr) minPtr = ptr;
      if (ptr > maxPtr) maxPtr = ptr;
    }
  }
  if (!Number.isFinite(minPtr) || maxPtr <= minPtr) {
    minPtr = 0x01000000;
    maxPtr = 0xFFFFFFFF;
  } else {
    const span = Math.max(0x00200000, maxPtr - minPtr);
    minPtr = Math.max(0x00100000, minPtr - Math.min(span, 0x00200000));
    maxPtr = Math.min(0xFFFFFFFF, maxPtr + Math.min(span, 0x00200000));
  }
  const isHeapPtr = (p) => p >= minPtr && p <= maxPtr;

  // Pre-walk sequential fixed-stride blocks anchored by header pointers
  const findPtrOffset = (targetPtr, searchStart = heapStart, searchEnd = u8.byteLength) => {
    if (!targetPtr || !isHeapPtr(targetPtr)) return -1;
    for (let o = searchStart; o + 8 <= searchEnd; o += 4) {
      if (dv.getUint32(o + 4, true) === targetPtr && u8[o + 1] === 0) return o;
    }
    return -1;
  };

  // Header root lists: 0x44=Devices(0x06), 0x64=Nets(0x1B), 0x6C=Padstacks(0x1C), 0x84=FpDefs(0x2B), 0xD4=LayerTable(0x36)
  const walkContiguousBlock = (headPtr, expectedType, stride, cb) => {
    const startOff = findPtrOffset(headPtr);
    if (startOff < 0) return;
    let o = startOff;
    let count = 0;
    while (o + stride <= u8.byteLength && u8[o] === expectedType && u8[o + 1] === 0 && count < CADENCE_BUDGETS.MAX_RECORDS) {
      cb(o);
      o += stride;
      count++;
    }
  };

  const devHead = dv.getUint32(0x48, true);
  walkContiguousBlock(devHead, 0x06, 36, (o) => {
    const devSid = dv.getUint32(o + 0x0C, true);
    const fpSid = dv.getUint32(o + 0x10, true);
    devices.push({ dev: strings.get(devSid) || '', fp: strings.get(fpSid) || '' });
  });

  const fpHead = dv.getUint32(0x88, true);
  let lastFpEnd = -1;
  walkContiguousBlock(fpHead, 0x2B, 72, (o) => {
    const sp = dv.getUint32(o + 4, true);
    const sid = dv.getUint32(o + 8, true);
    fpDefs.set(sp, strings.get(sid) || '');
    lastFpEnd = o + 72;
  });

  // 0x2D Placed Symbol Instances follow 0x2B contiguously (64B each)
  if (lastFpEnd > 0) {
    let o = lastFpEnd;
    let count = 0;
    while (o + 64 <= u8.byteLength && u8[o] === 0x2D && u8[o + 1] === 0 && count < CADENCE_BUDGETS.MAX_RECORDS) {
      const sp = dv.getUint32(o + 4, true);
      const flags = dv.getUint16(o + 2, true);
      const refObjPtr = dv.getUint32(o + 0x0C, true);
      const rotMilliDeg = dv.getInt32(o + 0x18, true);
      const x = dv.getInt32(o + 0x1C, true);
      const y = dv.getInt32(o + 0x20, true);
      const firstPinPtr = dv.getUint32(o + 0x28, true);
      if (inExtents(x, y)) {
        placedSyms.push({
          sp,
          mirrored: Boolean(flags & 1),
          refObjPtr,
          rotDeg: rotMilliDeg / 1000,
          x,
          y,
          firstPinPtr,
        });
      }
      o += 64;
      count++;
    }
  }

  // 0x1B Nets (56B each)
  const netHead = dv.getUint32(0x68, true);
  walkContiguousBlock(netHead, 0x1B, 56, (o) => {
    const sp = dv.getUint32(o + 4, true);
    const sid = dv.getUint32(o + 0x0C, true);
    const nm = (strings.get(sid) || '').trim();
    if (nm && !isUnsafeKey(nm)) nets.set(sp, nm);
  });

  // 0x1C Padstacks (variable 444B SMD / 864B TH, linked via next_ptr with cycle guard)
  const psHead = dv.getUint32(0x70, true);
  const psStart = findPtrOffset(psHead);
  if (psStart >= 0) {
    let curOff = psStart;
    const visitedPs = new Set();
    while (curOff >= heapStart && curOff + 0x60 <= u8.byteLength && u8[curOff] === 0x1C && u8[curOff + 1] === 0) {
      const sp = dv.getUint32(curOff + 4, true);
      if (visitedPs.has(sp) || visitedPs.size >= CADENCE_BUDGETS.MAX_RECORDS) break;
      visitedPs.add(sp);
      const nextPtr = dv.getUint32(curOff + 8, true);
      const sid = dv.getUint32(curOff + 0x0C, true);
      const drill = dv.getUint32(curOff + 0x10, true);
      const pw = dv.getUint32(curOff + 0x18, true);
      const ph = dv.getUint32(curOff + 0x1C, true);
      const st0 = dv.getUint32(curOff + 0x54, true);
      const w0 = dv.getUint32(curOff + 0x58, true);
      const h0 = dv.getUint32(curOff + 0x5C, true);
      padstacks.set(sp, {
        name: strings.get(sid) || '',
        drill: drill > 0 && drill < 500000 ? drill : 0,
        w: (pw || w0 || 0),
        h: (ph || h0 || 0),
        st: st0 === 2 ? 0 : st0 === 6 ? 1 : 0,
      });
      if (!nextPtr || !isHeapPtr(nextPtr)) break;
      const nxtOff = findPtrOffset(nextPtr, curOff + 12, Math.min(u8.byteLength, curOff + 4096));
      if (nxtOff < 0) break;
      curOff = nxtOff;
    }
  }

  // 0x36 Layer Table — find inline copper layer table (6x36B: 32B ASCII name + 4B flags)
  const lyrHead = dv.getUint32(0xD8, true);
  const lyrOff = findPtrOffset(lyrHead);
  if (lyrOff >= 0) {
    // Scan backwards up to 512 bytes for the copper layer count + ASCII 'TOP'
    const scanLo = Math.max(heapStart, lyrOff - 512);
    for (let p = scanLo; p + 40 <= lyrOff; p += 2) {
      if (u8[p] === 0x54 && u8[p + 1] === 0x4F && u8[p + 2] === 0x50 && u8[p + 3] === 0x00) {
        const count = p >= 2 ? dv.getUint16(p - 2, true) : 0;
        if (count >= 1 && count <= 64 && p + count * 36 <= u8.byteLength) {
          for (let li = 0; li < count; li++) {
            const lo = p + li * 36;
            const nm = cadenceDecodeLatin1(u8, lo, lo + 32).split('\0')[0].trim();
            layerNames.push(nm && !isUnsafeKey(nm) ? nm : `L${li + 1}`);
          }
          break;
        }
      }
    }
  }
  const getLayerName = (idx) => {
    if (idx >= 0 && idx < layerNames.length) return layerNames[idx];
    return idx === 0 ? 'TOP' : `L${idx + 1}`;
  };

  // Single linear pass indexing 0x04, 0x05, 0x07, 0x28, 0x32, 0x33
  const segCandidates = []; // offsets of 0x15/0x16/0x17/0x01
  for (let o = heapStart; o + 36 <= u8.byteLength; o += 4) {
    if (u8[o + 1] !== 0) continue;
    const t = u8[o];
    if (t === 0x04 || t === 0x05 || t === 0x07 || t === 0x28 || t === 0x32 || t === 0x33 ||
        t === 0x15 || t === 0x16 || t === 0x17 || t === 0x01) {
      const sp = dv.getUint32(o + 4, true);
      if (!isHeapPtr(sp)) continue;
      if (++recordCount > CADENCE_BUDGETS.MAX_RECORDS) break;
      if (!ptrMap.has(sp)) {
        ptrMap.set(sp, o);
        ptrType.set(sp, t);
      }
      if (t === 0x04) {
        const netPtr = dv.getUint32(o + 8, true);
        if (nets.has(netPtr)) branches.set(sp, netPtr);
      } else if (t === 0x05) {
        const cls = u8[o + 2];
        const lyrIdx = u8[o + 3];
        if (cls === 6 && lyrIdx < 64) {
          clines.set(sp, { offset: o, layerIdx: lyrIdx, branchPtr: dv.getUint32(o + 0x0C, true) });
        }
      } else if (t === 0x07 && o + 24 <= u8.byteLength) {
        const symPtr = dv.getUint32(o + 0x0C, true);
        const sid = dv.getUint32(o + 0x14, true);
        const ref = (strings.get(sid) || '').trim();
        if (ref && !isUnsafeKey(ref) && /^[A-Za-z0-9_.\-+]+$/.test(ref)) {
          refdesByObj.set(sp, ref);
          if (isHeapPtr(symPtr)) refdesBySym.set(symPtr, { refdes: ref, devInstPtr: dv.getUint32(o + 0x18, true) });
        }
      } else if (t === 0x28) {
        const cls = u8[o + 2];
        const sub = u8[o + 3];
        if (cls === 1 || cls === 6 || cls === 15 || cls === 19 || cls === 21) {
          shapes.set(sp, { offset: o, cls, sub, branchPtr: dv.getUint32(o + 0x0C, true) });
        }
      } else if (t === 0x33 && o + 0x28 <= u8.byteLength) {
        const psPtr = dv.getUint32(o + 0x24, true);
        if (padstacks.has(psPtr)) {
          const vx = dv.getInt32(o + 0x18, true);
          const vy = dv.getInt32(o + 0x1C, true);
          if (inExtents(vx, vy)) {
            vias.push({ x: vx, y: vy, psPtr, branchPtr: dv.getUint32(o + 0x0C, true), flags: dv.getUint16(o + 2, true) });
          } else {
            skippedBadCoords++;
          }
        }
      } else if (t === 0x32 && o + 0x34 <= u8.byteLength) {
        pins.push({
          sp,
          branchPtr: dv.getUint32(o + 0x0C, true),
          symPtr: dv.getUint32(o + 0x18, true),
          refObjPtr: dv.getUint32(o + 0x30, true),
        });
      } else if ((t === 0x15 || t === 0x16 || t === 0x17 || t === 0x01) && o + 0x28 <= u8.byteLength) {
        segCandidates.push(o);
      }
    }
  }

  // Build output PCB buckets
  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const getCopperBucket = (name) => {
    const key = String(name || 'TOP');
    if (isUnsafeKey(key)) return { pads: [], lines: [], arcs: [], polys: [] };
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  for (const ln of layerNames) getCopperBucket(ln);

  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const drillPads = [];
  const boardGeomSegs = []; // class 1 (BOARD GEOMETRY)
  const etchOutlineSegs = new Map(); // layerIdx -> segs for closed copper pullback fallback
  const shapeSegs = new Map(); // shape_ptr -> segs

  const resolveNetIdx = (branchPtr) => {
    const netPtr = branches.get(branchPtr);
    const nm = netPtr ? nets.get(netPtr) : '';
    return nm ? netReg.getOrAdd(nm) : 0;
  };

  // Emit routed cline segments + collect shape segments
  let traceSegCount = 0;
  let traceArcCount = 0;
  for (let i = 0; i < segCandidates.length; i++) {
    const o = segCandidates[i];
    const t = u8[o];
    const par = dv.getUint32(o + 0x0C, true);
    const isCline = clines.has(par);
    const isShape = shapes.has(par);
    if (!isCline && !isShape) {
      skippedUnlinkedSegs++;
      continue;
    }

    const wRaw = dv.getInt32(o + 0x14, true);
    const x1Raw = dv.getInt32(o + 0x18, true);
    const y1Raw = dv.getInt32(o + 0x1C, true);
    const x2Raw = dv.getInt32(o + 0x20, true);
    const y2Raw = dv.getInt32(o + 0x24, true);
    if (!inExtents(x1Raw, y1Raw) || !inExtents(x2Raw, y2Raw)) {
      skippedBadCoords++;
      continue;
    }
    const x1 = cadenceSafeCoord(x1Raw, scale);
    const y1 = cadenceSafeCoord(y1Raw, scale);
    const x2 = cadenceSafeCoord(x2Raw, scale);
    const y2 = cadenceSafeCoord(y2Raw, scale);
    const w = cadenceSafeCoord(Math.abs(wRaw), scale);
    if (x1 === null || y1 === null || x2 === null || y2 === null || w === null) {
      skippedBadCoords++;
      continue;
    }

    let pts = [[roundNum(x1), roundNum(y1)], [roundNum(x2), roundNum(y2)]];
    if (t === 0x01 && o + 0x40 <= u8.byteLength) {
      const cxRaw = readAllegroWordSwappedF64(dv, o + 0x28);
      const cyRaw = readAllegroWordSwappedF64(dv, o + 0x30);
      const rRaw = readAllegroWordSwappedF64(dv, o + 0x38);
      const cx = cadenceSafeCoord(cxRaw, scale);
      const cy = cadenceSafeCoord(cyRaw, scale);
      const r = cadenceSafeCoord(rRaw, scale);
      if (cx !== null && cy !== null && r !== null && r > 0 && r < 5000) {
        pts = cadenceSampleArc(x1, y1, x2, y2, cx, cy, r, 18);
        traceArcCount++;
      } else {
        skippedBadCoords++;
      }
    }

    if (isCline) {
      const cl = clines.get(par);
      const lyr = getLayerName(cl.layerIdx);
      const netIdx = resolveNetIdx(cl.branchPtr);
      const b = getCopperBucket(lyr);
      const rw = roundNum(w > 0 ? w : 0.15);
      for (let j = 0; j + 1 < pts.length; j++) {
        b.lines.push([pts[j][0], pts[j][1], pts[j + 1][0], pts[j + 1][1], rw, netIdx]);
        traceSegCount++;
      }
    } else if (isShape) {
      const sh = shapes.get(par);
      if (sh.cls === 6) {
        if (!shapeSegs.has(par)) shapeSegs.set(par, { lyrIdx: sh.sub, netIdx: resolveNetIdx(sh.branchPtr), segs: [] });
        for (let j = 0; j + 1 < pts.length; j++) {
          shapeSegs.get(par).segs.push([pts[j][0], pts[j][1], pts[j + 1][0], pts[j + 1][1]]);
        }
        if (!etchOutlineSegs.has(sh.sub)) etchOutlineSegs.set(sh.sub, []);
        for (let j = 0; j + 1 < pts.length; j++) {
          etchOutlineSegs.get(sh.sub).push([pts[j][0], pts[j][1], pts[j + 1][0], pts[j + 1][1]]);
        }
      } else if (sh.cls === 1) {
        for (let j = 0; j + 1 < pts.length; j++) {
          boardGeomSegs.push([pts[j][0], pts[j][1], pts[j + 1][0], pts[j + 1][1]]);
        }
      }
    }
  }

  // Convert ETCH shapes into copper outlines / polygons
  for (const shInfo of shapeSegs.values()) {
    const lyr = getLayerName(shInfo.lyrIdx);
    const b = getCopperBucket(lyr);
    const polys = cadenceChainSegmentsToPolys(shInfo.segs, 0.08);
    if (polys.length) {
      for (const pts of polys) {
        b.polys.push({ n: shInfo.netIdx, c: [{ i: 1, pts }] });
      }
    } else {
      for (const s of shInfo.segs) {
        b.lines.push([s[0], s[1], s[2], s[3], 0.1, shInfo.netIdx]);
      }
    }
  }

  // Board outline: prefer closed contour from ETCH outer pullback or BOARD GEOMETRY shapes
  let boardPolys = [];
  let outlineBbox = null;
  const candidateOutlines = [];
  for (const sInfo of shapeSegs.values()) {
    const polys = cadenceChainSegmentsToPolys(sInfo.segs, 0.15);
    for (const pts of polys) {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of pts) {
        if (p[0] < x0) x0 = p[0]; if (p[0] > x1) x1 = p[0];
        if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1];
      }
      const area = Math.max(0, x1 - x0) * Math.max(0, y1 - y0);
      if (pts.length >= 4 && area > 100) candidateOutlines.push({ pts, area, bbox: [x0, y0, x1, y1] });
    }
  }
  if (boardGeomSegs.length) {
    const bgPolys = cadenceChainSegmentsToPolys(boardGeomSegs, 0.25);
    for (const pts of bgPolys) {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const p of pts) {
        if (p[0] < x0) x0 = p[0]; if (p[0] > x1) x1 = p[0];
        if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1];
      }
      const area = Math.max(0, x1 - x0) * Math.max(0, y1 - y0);
      if (pts.length >= 4 && area > 100) candidateOutlines.push({ pts, area, bbox: [x0, y0, x1, y1] });
    }
  }
  if (candidateOutlines.length) {
    candidateOutlines.sort((a, b) => b.area - a.area);
    boardPolys = [candidateOutlines[0].pts];
    outlineBbox = candidateOutlines[0].bbox;
  }

  // Emit vias & through-hole pins from 0x33 records
  const allCopperNames = layerNames.length ? layerNames : ['TOP', 'BOTTOM'];
  let drillCount = 0;
  for (const v of vias) {
    const ps = padstacks.get(v.psPtr);
    if (!ps) continue;
    const vx = cadenceSafeCoord(v.x, scale);
    const vy = cadenceSafeCoord(v.y, scale);
    if (vx === null || vy === null) continue;
    const rvx = roundNum(vx), rvy = roundNum(vy);
    const netIdx = resolveNetIdx(v.branchPtr);
    // Skip orphan netless 0x33 pads lying outside the board outline (e.g. drawing/origin library symbols at (0,0))
    if (netIdx === 0 && outlineBbox) {
      const [ox0, oy0, ox1, oy1] = outlineBbox;
      if (rvx < ox0 - 0.25 || rvx > ox1 + 0.25 || rvy < oy0 - 0.25 || rvy > oy1 + 0.25) continue;
    }
    const pw = roundNum(Math.max(0.05, (ps.w || ps.drill * 1.5 || 400) * scale));
    const ph = roundNum(Math.max(0.05, (ps.h || ps.w || ps.drill * 1.5 || 400) * scale));
    for (const ln of allCopperNames) {
      getCopperBucket(ln).pads.push([rvx, rvy, ps.st, pw, ph, 0, netIdx, 0]);
    }
    if (ps.drill > 0) {
      const dr = roundNum(ps.drill * scale);
      if (dr > 0) {
        drillPads.push([rvx, rvy, 0, dr, dr, 0, netIdx, 0]);
        drillCount++;
      }
    }
  }

  // Map component nets via 0x32 pins
  const compNetsMap = new Map(); // refObjPtr/symPtr -> Set<netName>
  const compPinCountMap = new Map();
  for (const pn of pins) {
    const key = pn.symPtr || pn.refObjPtr;
    if (!key) continue;
    compPinCountMap.set(key, (compPinCountMap.get(key) || 0) + 1);
    const netPtr = branches.get(pn.branchPtr);
    const nm = netPtr ? nets.get(netPtr) : '';
    if (nm) {
      if (!compNetsMap.has(key)) compNetsMap.set(key, new Set());
      compNetsMap.get(key).add(nm);
    }
  }

  // Placed components (0x2D joined with 0x07 refdes)
  const components = [];
  const odbBom = Object.create(null);
  const usedRefdes = new Set();
  let skippedNonCompSyms = 0;
  for (let i = 0; i < placedSyms.length; i++) {
    const ps = placedSyms[i];
    const refInfo = refdesBySym.get(ps.sp);
    const hasRealRef = Boolean((refInfo && refInfo.refdes) || refdesByObj.get(ps.refObjPtr));
    let refdes = (refInfo && refInfo.refdes) || refdesByObj.get(ps.refObjPtr) || `COMP_${i + 1}`;
    if (isUnsafeKey(refdes) || usedRefdes.has(refdes)) {
      refdes = `COMP_${i + 1}`;
    }
    const cx = cadenceSafeCoord(ps.x, scale);
    const cy = cadenceSafeCoord(ps.y, scale);
    if (cx === null || cy === null) continue;
    const rcx = roundNum(cx), rcy = roundNum(cy);
    const cNets = Array.from(compNetsMap.get(ps.sp) || []);
    const pCnt = compPinCountMap.get(ps.sp) || 0;
    // Filter non-electrical Allegro drawing/format/border/tooling 0x2D symbols (no refdes, no nets) lying outside board outline
    if (!hasRealRef && cNets.length === 0 && outlineBbox) {
      const [ox0, oy0, ox1, oy1] = outlineBbox;
      if (rcx < ox0 - 0.5 || rcx > ox1 + 0.5 || rcy < oy0 - 0.5 || rcy > oy1 + 0.5) {
        skippedNonCompSyms++;
        continue;
      }
    }
    usedRefdes.add(refdes);
    const side = ps.mirrored ? 'bot' : 'top';
    const hw = 0.8;
    const bbox = [roundNum(rcx - hw), roundNum(rcy - hw), roundNum(rcx + hw), roundNum(rcy + hw)];
    const poly = [
      [bbox[0], bbox[1]], [bbox[2], bbox[1]], [bbox[2], bbox[3]], [bbox[0], bbox[3]],
    ];
    components.push({
      refdes, side, x: rcx, y: rcy, rot: roundNum((ps.rotDeg % 360 + 360) % 360, 1),
      pkg: '', part: '', bbox, poly, pins: [], nets: cNets,
    });
    const silkBucket = side === 'bot' ? silkBot : silkTop;
    for (let j = 0; j < 4; j++) {
      const a = poly[j], b = poly[(j + 1) % 4];
      silkBucket.lines.push([a[0], a[1], b[0], b[1], 0.1, 0]);
    }
    odbBom[refdes] = {
      mpn: '', mfg: '', value: '', tolerance: '', voltage: '', dielectric: '', package: '',
      desc: '', status: 'POPULATED', block: '', library: '', cell: '',
      dxdb_lib: '', in_bom: false, in_odb: true, pin_count: pCnt,
    };
  }

  const result = finalizeNativePcb(
    fileName,
    'allegro_brd',
    routeLayers,
    { silkTop, silkBot },
    drillPads,
    [],
    boardPolys,
    netReg,
    components,
    odbBom
  );
  result.diagnostics = {
    version: verRaw || describeAllegroVersion(major),
    scaleMmPerDbu: scale,
    stringCount: strings.size,
    deviceCount: devices.length,
    netCount: nets.size,
    padstackCount: padstacks.size,
    footprintDefCount: fpDefs.size,
    componentCount: components.length,
    pinRecordCount: pins.length,
    viaDrillCount: drillCount,
    clineCount: clines.size,
    shapeCount: shapeSegs.size,
    traceSegments: traceSegCount,
    traceArcs: traceArcCount,
    skippedBadCoords,
    skippedUnlinkedSegs,
    skippedNonCompSyms,
  };
  return result;
}

// ── Minimal Zero-Dependency OLE2 Compound File Binary (CFB v3/v4) Reader ────

const OLE2_MAGIC = [0xD0, 0xCF, 0x11, 0xE0, 0xA1, 0xB1, 0x1A, 0xE1];
const CFB_FREESECT = 0xFFFFFFFF;
const CFB_ENDOFCHAIN = 0xFFFFFFFE;
const CFB_FATSECT = 0xFFFFFFFD;
const CFB_DIFSECT = 0xFFFFFFFC;
const CFB_MAXREGSECT = 0xFFFFFFFA;

function parseOle2Cfb(bytes, fileName = 'file', contextLabel = 'OLE2 CFB') {
  const u8 = cadenceToUint8(bytes);
  if (u8.byteLength > CADENCE_BUDGETS.MAX_CAD_FILE_BYTES) {
    throw createResourceLimitError(
      `${contextLabel} "${fileName}" exceeds maximum allowed size (${Math.round(CADENCE_BUDGETS.MAX_CAD_FILE_BYTES / (1024 * 1024))} MB).`
    );
  }
  if (u8.byteLength < 512) {
    throw createUnsupportedBinaryCadError(`Invalid ${contextLabel} "${fileName}": file too small (${u8.byteLength} bytes).`);
  }
  for (let i = 0; i < 8; i++) {
    if (u8[i] !== OLE2_MAGIC[i]) {
      throw createUnsupportedBinaryCadError(`Invalid ${contextLabel} "${fileName}": missing OLE2 header signature.`);
    }
  }

  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  const sectorShift = dv.getUint16(0x1E, true);
  const miniSectorShift = dv.getUint16(0x20, true);
  if (sectorShift !== 9 && sectorShift !== 12) {
    throw createUnsupportedBinaryCadError(`Invalid ${contextLabel} "${fileName}": unsupported sector_shift (${sectorShift}).`);
  }
  if (miniSectorShift !== 6) {
    throw createUnsupportedBinaryCadError(`Invalid ${contextLabel} "${fileName}": invalid mini_sector_shift (${miniSectorShift}).`);
  }

  const sectorSize = 1 << sectorShift;
  const miniSectorSize = 1 << miniSectorShift;
  const numFatSectors = dv.getUint32(0x2C, true);
  const firstDirSector = dv.getUint32(0x30, true);
  const miniStreamCutoff = dv.getUint32(0x38, true);
  const firstMiniFatSector = dv.getUint32(0x3C, true);
  const numMiniFatSectors = dv.getUint32(0x40, true);
  const firstDifatSector = dv.getUint32(0x44, true);
  const numDifatSectors = dv.getUint32(0x48, true);

  const totalSectors = Math.max(0, Math.floor((u8.byteLength - sectorSize) / sectorSize));
  if (totalSectors > CADENCE_BUDGETS.MAX_CHAIN_SECTORS) {
    throw createResourceLimitError(`OLE2 CFB "${fileName}" exceeds sector budget (${totalSectors}).`);
  }
  const sectorOffset = (sec) => (sec + 1) * sectorSize;

  // Read DIFAT (109 inline + optional DIFAT chain with cycle detection)
  const difat = [];
  for (let i = 0; i < 109; i++) {
    const s = dv.getUint32(0x4C + i * 4, true);
    if (s === CFB_FREESECT || s >= CFB_MAXREGSECT) continue;
    if (s < totalSectors) difat.push(s);
  }
  if (firstDifatSector < CFB_MAXREGSECT && numDifatSectors > 0) {
    let dSec = firstDifatSector;
    const seenDifat = new Set();
    let dSteps = 0;
    const perDifat = (sectorSize >>> 2) - 1;
    while (dSec < CFB_MAXREGSECT && dSteps < numDifatSectors && dSteps < CADENCE_BUDGETS.MAX_CHAIN_SECTORS) {
      if (dSec >= totalSectors || seenDifat.has(dSec)) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": cycle or invalid DIFAT sector ${dSec}.`);
      }
      seenDifat.add(dSec);
      const off = sectorOffset(dSec);
      if (off + sectorSize > u8.byteLength) break;
      for (let j = 0; j < perDifat; j++) {
        const s = dv.getUint32(off + j * 4, true);
        if (s < CFB_MAXREGSECT && s < totalSectors) difat.push(s);
      }
      dSec = dv.getUint32(off + perDifat * 4, true);
      dSteps++;
    }
  }

  // Build FAT table
  const fatCount = Math.min(difat.length, Math.max(numFatSectors, difat.length));
  const intsPerSec = sectorSize >>> 2;
  const fat = new Uint32Array(Math.min(fatCount * intsPerSec, CADENCE_BUDGETS.MAX_CHAIN_SECTORS));
  let fatPos = 0;
  for (let i = 0; i < fatCount && fatPos < fat.length; i++) {
    const s = difat[i];
    if (s >= totalSectors) break;
    const off = sectorOffset(s);
    if (off + sectorSize > u8.byteLength) break;
    for (let j = 0; j < intsPerSec && fatPos < fat.length; j++) {
      fat[fatPos++] = dv.getUint32(off + j * 4, true);
    }
  }

  const readFatChain = (startSec, byteSize = null) => {
    if (startSec >= CFB_MAXREGSECT) return new Uint8Array(0);
    if (byteSize !== null && byteSize > CADENCE_BUDGETS.MAX_STREAM_BYTES) {
      throw createResourceLimitError(`OLE2 stream in "${fileName}" exceeds ${CADENCE_BUDGETS.MAX_STREAM_BYTES} bytes.`);
    }
    const visited = new Uint8Array(Math.min(totalSectors + 1, CADENCE_BUDGETS.MAX_CHAIN_SECTORS + 1));
    const chunks = [];
    let total = 0;
    let s = startSec;
    let steps = 0;
    while (s !== CFB_ENDOFCHAIN) {
      if (s >= CFB_MAXREGSECT || s === CFB_FREESECT || s === CFB_FATSECT || s === CFB_DIFSECT || s >= totalSectors || s >= fat.length) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": invalid FAT sector ${s} in stream chain.`);
      }
      if (visited[s]) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": cycle detected in FAT chain at sector ${s}.`);
      }
      if (++steps > CADENCE_BUDGETS.MAX_CHAIN_SECTORS) {
        throw createResourceLimitError(`OLE2 CFB "${fileName}" FAT chain exceeded sector budget.`);
      }
      visited[s] = 1;
      const off = sectorOffset(s);
      if (off + sectorSize > u8.byteLength) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": truncated sector ${s}.`);
      }
      chunks.push(u8.subarray(off, off + sectorSize));
      total += sectorSize;
      if (total > CADENCE_BUDGETS.MAX_STREAM_BYTES) {
        throw createResourceLimitError(`OLE2 stream in "${fileName}" exceeded ${CADENCE_BUDGETS.MAX_STREAM_BYTES} bytes.`);
      }
      if (byteSize !== null && total >= byteSize) break;
      s = fat[s];
    }
    const targetLen = byteSize !== null ? Math.min(byteSize, total) : total;
    const out = new Uint8Array(targetLen);
    let pos = 0;
    for (let i = 0; i < chunks.length && pos < targetLen; i++) {
      const c = chunks[i];
      const n = Math.min(c.byteLength, targetLen - pos);
      out.set(c.subarray(0, n), pos);
      pos += n;
    }
    return out;
  };

  // Directory entries
  const dirBytes = readFatChain(firstDirSector, null);
  const dirCount = Math.floor(dirBytes.byteLength / 128);
  if (dirCount > CADENCE_BUDGETS.MAX_DIR_ENTRIES) {
    throw createResourceLimitError(`OLE2 CFB "${fileName}" exceeds directory entry budget (${dirCount}).`);
  }
  const dirDv = new DataView(dirBytes.buffer, dirBytes.byteOffset, dirBytes.byteLength);
  const entries = [];
  for (let i = 0; i < dirCount; i++) {
    const o = i * 128;
    const nameLen = dirDv.getUint16(o + 0x40, true);
    const type = dirBytes[o + 0x42];
    const leftId = dirDv.getUint32(o + 0x44, true);
    const rightId = dirDv.getUint32(o + 0x48, true);
    const childId = dirDv.getUint32(o + 0x4C, true);
    const startSec = dirDv.getUint32(o + 0x74, true);
    const sizeLow = dirDv.getUint32(o + 0x78, true);
    const name = nameLen >= 2 ? cadenceDecodeUtf16Le(dirBytes, o, o + Math.min(64, nameLen)) : '';
    entries.push({ id: i, type, name, leftId, rightId, childId, startSec, size: sizeLow });
  }

  // Iterative red-black directory tree traversal with cycle + depth guards
  const streams = new Map(); // fullPath -> entry
  if (entries.length > 0) {
    const visitedIds = new Set();
    const stack = [{ id: 0, prefix: '', depth: 0 }];
    while (stack.length) {
      const { id, prefix, depth } = stack.pop();
      if (id === CFB_FREESECT || id >= entries.length) continue;
      if (depth > CADENCE_BUDGETS.MAX_TREE_DEPTH) {
        throw createResourceLimitError(`OLE2 CFB "${fileName}" directory tree exceeded depth limit (${CADENCE_BUDGETS.MAX_TREE_DEPTH}).`);
      }
      if (visitedIds.has(id)) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": cycle detected in directory tree at entry ${id}.`);
      }
      visitedIds.add(id);
      const ent = entries[id];
      if (ent.type === 0) continue;
      const fullPath = prefix ? `${prefix}/${ent.name}` : ent.name;
      if (ent.type === 2) {
        streams.set(fullPath, ent);
      }
      if (ent.rightId !== CFB_FREESECT) stack.push({ id: ent.rightId, prefix, depth: depth + 1 });
      if ((ent.type === 1 || ent.type === 5) && ent.childId !== CFB_FREESECT) {
        stack.push({ id: ent.childId, prefix: fullPath, depth: depth + 1 });
      }
      if (ent.leftId !== CFB_FREESECT) stack.push({ id: ent.leftId, prefix, depth: depth + 1 });
    }
  }

  // MiniFAT + Root MiniStream (for small streams < miniStreamCutoff)
  let miniFat = null;
  let miniStream = null;
  const rootEntry = entries[0];
  if (firstMiniFatSector < CFB_MAXREGSECT && numMiniFatSectors > 0 && rootEntry && rootEntry.type === 5 && rootEntry.size > 0) {
    const mfBytes = readFatChain(firstMiniFatSector, null);
    const mfDv = new DataView(mfBytes.buffer, mfBytes.byteOffset, mfBytes.byteLength);
    const mfLen = Math.floor(mfBytes.byteLength / 4);
    miniFat = new Uint32Array(mfLen);
    for (let i = 0; i < mfLen; i++) miniFat[i] = mfDv.getUint32(i * 4, true);
    miniStream = readFatChain(rootEntry.startSec, rootEntry.size);
  }

  const readMiniChain = (startMiniSec, byteSize) => {
    if (!miniFat || !miniStream || startMiniSec >= CFB_MAXREGSECT || byteSize <= 0) return new Uint8Array(0);
    if (byteSize > CADENCE_BUDGETS.MAX_STREAM_BYTES) {
      throw createResourceLimitError(`OLE2 mini-stream in "${fileName}" exceeds ${CADENCE_BUDGETS.MAX_STREAM_BYTES} bytes.`);
    }
    const maxMini = Math.floor(miniStream.byteLength / miniSectorSize);
    const visited = new Uint8Array(Math.min(maxMini + 1, CADENCE_BUDGETS.MAX_CHAIN_SECTORS + 1));
    const out = new Uint8Array(byteSize);
    let s = startMiniSec;
    let pos = 0;
    let steps = 0;
    while (s !== CFB_ENDOFCHAIN && pos < byteSize) {
      if (s >= CFB_MAXREGSECT || s >= maxMini || s >= miniFat.length) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": invalid MiniFAT sector ${s}.`);
      }
      if (visited[s]) {
        throw createUnsupportedBinaryCadError(`Corrupt OLE2 CFB "${fileName}": cycle detected in MiniFAT chain at sector ${s}.`);
      }
      if (++steps > CADENCE_BUDGETS.MAX_CHAIN_SECTORS) {
        throw createResourceLimitError(`OLE2 CFB "${fileName}" MiniFAT chain exceeded sector budget.`);
      }
      visited[s] = 1;
      const off = s * miniSectorSize;
      const n = Math.min(miniSectorSize, byteSize - pos, miniStream.byteLength - off);
      if (n <= 0) break;
      out.set(miniStream.subarray(off, off + n), pos);
      pos += n;
      s = miniFat[s];
    }
    return out;
  };

  return {
    streamNames: Array.from(streams.keys()),
    hasStream: (path) => streams.has(path),
    readStream: (path) => {
      const ent = streams.get(path);
      if (!ent) return null;
      if (ent.size === 0 || ent.startSec >= CFB_MAXREGSECT) return new Uint8Array(0);
      if (ent.size < miniStreamCutoff) return readMiniChain(ent.startSec, ent.size);
      return readFatChain(ent.startSec, ent.size);
    },
  };
}

// ── Adapter 9: OrCAD Capture OLE2 Binary Schematic (.DSN) ───────────────────

const ORCAD_FUTURE_SENTINEL = 0x395CE4FF;

function orcadFindBytes(u8, needle, start, end) {
  const lim = Math.min(u8.byteLength, end) - needle.length;
  for (let i = Math.max(0, start); i <= lim; i++) {
    let ok = true;
    for (let j = 0; j < needle.length; j++) {
      if (u8[i + j] !== needle[j]) { ok = false; break; }
    }
    if (ok) return i;
  }
  return -1;
}

function orcadFindSentinel(dv, start, end) {
  const lim = Math.min(dv.byteLength, end) - 4;
  for (let i = Math.max(0, start); i <= lim; i++) {
    if (dv.getUint32(i, true) === ORCAD_FUTURE_SENTINEL) return i;
  }
  return -1;
}

function orcadReadLenStr(u8, dv, off, end) {
  if (off < 0 || off + 2 > end || off + 2 > u8.byteLength) return null;
  const len = dv.getUint16(off, true);
  if (len > 4096 || off + 2 + len > end || off + 2 + len > u8.byteLength) return null;
  const str = cadenceDecodeLatin1(u8, off + 2, off + 2 + len);
  let next = off + 2 + len;
  if (next < end && next < u8.byteLength && u8[next] === 0) next++;
  return { str, next };
}

function orcadParsePageStream(pageBytes, fallbackTitle) {
  const u8 = pageBytes;
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  const end = u8.byteLength;

  let pageName = fallbackTitle || 'Sheet';
  let widthMil = 15200;
  let heightMil = 9700;
  let pinToPinMil = 100;

  // Locate outer FutureData sentinel 0x395CE4FF
  const sent0 = orcadFindSentinel(dv, 0, Math.min(128, end));
  let cur = sent0 >= 0 ? sent0 + 8 : 0;
  const nmInfo = orcadReadLenStr(u8, dv, cur, end);
  if (nmInfo && nmInfo.str) {
    pageName = nmInfo.str;
    cur = nmInfo.next;
  }

  // Page size metadata (u32 width_mil, height_mil, pinToPin_mil)
  if (cur + 0x30 <= end) {
    // BBB verified: width_mil=15200, height_mil=9700, pinToPin_mil=100 right after 16 zero bytes + header word
    for (let s = cur; s + 12 <= Math.min(end, cur + 80); s += 1) {
      const w = dv.getUint32(s, true);
      const h = dv.getUint32(s + 4, true);
      const p = dv.getUint32(s + 8, true);
      if (w >= 1000 && w <= 100000 && h >= 1000 && h <= 100000 && p >= 10 && p <= 1000) {
        widthMil = w;
        heightMil = h;
        pinToPinMil = p;
        cur = s + 12;
        break;
      }
    }
  }

  const mmPerMil = 0.0254;
  // OrCAD Capture stores WireScalar/WireBus/PlacedInstance/Pin/Global/Junction coordinates in
  // 10-mil grid units (pinToPinMil=100 => 10 units per pin pitch => 1 unit = 10 mil = 0.254 mm),
  // while the page header stores widthMil/heightMil in mils (e.g. 15200 x 9700 mil = 1520 x 970 units).
  const dbuToMil = pinToPinMil >= 10 ? pinToPinMil / 10 : 10;
  const pageMaxX = widthMil / dbuToMil;
  const pageMaxY = heightMil / dbuToMil;
  const tx = (x) => roundNum(x * dbuToMil * mmPerMil);
  const ty = (y) => roundNum((heightMil - y * dbuToMil) * mmPerMil); // flip OrCAD Y-down -> viewer Y-up

  const drawPolys = [];
  const drawTexts = [];
  const rawHotspots = [];
  const rawWires = new Map();
  const rawPins = [];
  const schParts = Object.create(null);
  const schNetPins = Object.create(null);
  const netById = new Map(); // u32 netId -> netName

  // Draw sheet frame border
  drawPolys.push({
    pts: [[0, 0], [tx(pageMaxX), 0], [tx(pageMaxX), ty(0)], [0, ty(0)]],
    closed: true, filled: false, color: '#94A3B8', width: 0.3,
  });

  // Parse TitleBlock (0x41) if present before net table
  const tbSent = orcadFindSentinel(dv, cur, Math.min(end, 0x300));
  if (tbSent >= 0 && tbSent + 16 < end) {
    const tName = orcadReadLenStr(u8, dv, tbSent + 16, Math.min(end, tbSent + 256));
    if (tName && tName.str && /^[\x20-\x7E]{2,64}$/.test(tName.str)) {
      drawTexts.push({
        x: tx(pageMaxX * 0.72), y: ty(pageMaxY * 0.94), text: tName.str,
        height: 3.0, angle: 0, color: '#334155', align: 0, valign: 0, bold: true,
      });
    }
  }

  // Locate Page Net Table right before the first 0x14 WireScalar section (or scan for first 0x14 record)
  let firstWireOff = -1;
  for (let p = Math.min(cur, 0x80); p + 20 < end; p++) {
    if (u8[p] === 0x14 && dv.getUint32(p + 5, true) === 0) {
      const sz = dv.getUint32(p + 1, true);
      if (sz >= 32 && sz <= 4096 && p + 9 + sz <= end && u8[p + 9] === 0x14) {
        firstWireOff = p;
        break;
      }
    }
  }

  // Read net table entries preceding firstWireOff (back-scan u16 count + (len+str\0+u32 netId)*count)
  if (firstWireOff > 4) {
    const scanStart = Math.max(cur, firstWireOff - 32768);
    for (let o = scanStart; o + 2 <= firstWireOff - 2; o++) {
      const count = dv.getUint16(o, true);
      if (count < 1 || count > 20000) continue;
      let p = o + 2;
      const tmp = [];
      let ok = true;
      for (let i = 0; i < count; i++) {
        const s = orcadReadLenStr(u8, dv, p, firstWireOff - 2);
        if (!s || !s.str || s.next + 4 > firstWireOff - 2) { ok = false; break; }
        const nid = dv.getUint32(s.next, true);
        if (!isUnsafeKey(s.str)) tmp.push([nid, s.str]);
        p = s.next + 4;
      }
      if (ok && p === firstWireOff - 2) {
        for (const [nid, nm] of tmp) netById.set(nid, nm);
        break;
      }
    }
  }

  let pageObjects = 0;
  let skippedTags = 0;
  const wireEndNet = new Map(); // "x,y" in mil -> netName
  const rawWireMil = []; // { x1, y1, x2, y2, netName }
  const addWireSeg = (netName, x1, y1, x2, y2, isBus = false) => {
    if (x1 < -50 || y1 < -50 || x1 > pageMaxX + 50 || y1 > pageMaxY + 50) return;
    if (x2 < -50 || y2 < -50 || x2 > pageMaxX + 50 || y2 > pageMaxY + 50) return;
    const wx1 = tx(x1), wy1 = ty(y1), wx2 = tx(x2), wy2 = ty(y2);
    drawPolys.push({
      pts: [[wx1, wy1], [wx2, wy2]],
      closed: false, filled: false,
      color: isBus ? '#1D4ED8' : '#0F766E',
      width: isBus ? 0.55 : 0.25,
    });
    if (!isBus && netName && !isUnsafeKey(netName)) {
      if (!rawWires.has(netName)) rawWires.set(netName, []);
      rawWires.get(netName).push([wx1, wy1, wx2, wy2]);
      wireEndNet.set(`${Math.round(x1)},${Math.round(y1)}`, netName);
      wireEndNet.set(`${Math.round(x2)},${Math.round(y2)}`, netName);
      rawWireMil.push({ x1, y1, x2, y2, netName });
    }
  };
  const lookupPinNetByCoord = (px, py) => {
    const exact = wireEndNet.get(`${Math.round(px)},${Math.round(py)}`);
    if (exact) return exact;
    for (let i = 0; i < rawWireMil.length; i++) {
      const w = rawWireMil[i];
      const minX = Math.min(w.x1, w.x2) - 1, maxX = Math.max(w.x1, w.x2) + 1;
      const minY = Math.min(w.y1, w.y2) - 1, maxY = Math.max(w.y1, w.y2) + 1;
      if (px < minX || px > maxX || py < minY || py > maxY) continue;
      const dx = w.x2 - w.x1, dy = w.y2 - w.y1;
      const l2 = dx * dx + dy * dy;
      if (l2 < 1e-6) continue;
      const t = Math.max(0, Math.min(1, ((px - w.x1) * dx + (py - w.y1) * dy) / l2));
      if (Math.hypot(px - (w.x1 + t * dx), py - (w.y1 + t * dy)) <= 1) return w.netName;
    }
    return '';
  };

  // Parse WireScalar (0x14) / WireBus (0x15) section
  let pos = firstWireOff >= 2 ? firstWireOff - 2 : -1;
  if (pos >= 0 && pos + 2 <= end) {
    const wireCount = dv.getUint16(pos, true);
    pos += 2;
    for (let wi = 0; wi < wireCount && pos + 9 <= end && pageObjects < CADENCE_BUDGETS.MAX_PAGE_OBJECTS; wi++) {
      const tag = u8[pos];
      const sz = dv.getUint32(pos + 1, true);
      const recEnd = pos + 9 + sz;
      if (recEnd > end || (tag !== 0x14 && tag !== 0x15)) break;
      pageObjects++;
      const sOff = orcadFindSentinel(dv, pos + 9, recEnd);
      if (sOff >= 0 && sOff + 32 <= recEnd) {
        const netId = dv.getUint32(sOff + 12, true);
        const x1 = dv.getUint32(sOff + 20, true);
        const y1 = dv.getUint32(sOff + 24, true);
        const x2 = dv.getUint32(sOff + 28, true);
        const y2 = sOff + 36 <= recEnd ? dv.getUint32(sOff + 32, true) : y1;
        const netName = netById.get(netId) || '';
        addWireSeg(netName, x1, y1, x2, y2, tag === 0x15);
        // Check for optional Alias string embedded after coordinates
        if (sOff + 42 < recEnd && netName) {
          const lx = tx((x1 + x2) * 0.5), ly = ty((y1 + y2) * 0.5);
          if (Math.hypot(x2 - x1, y2 - y1) >= 40 && !isUnsafeKey(netName)) {
            drawTexts.push({
              x: lx, y: ly + 0.8, text: netName, height: 1.4, angle: 0,
              color: '#0F766E', align: 1, valign: 0, bold: false,
            });
            rawHotspots.push({ k: 'n', id: netName, x0: lx - 4, y0: ly - 1.5, x1: lx + 4, y1: ly + 2.5 });
          }
        }
      }
      pos = recEnd;
    }
  }

  // Parse PlacedInstance (0x0D) section
  const parsePlacedInstance = (recStart, recEnd) => {
    const sOff = orcadFindSentinel(dv, recStart + 9, recEnd);
    if (sOff < 0 || sOff + 20 > recEnd) return;
    const partNameInfo = orcadReadLenStr(u8, dv, sOff + 16, recEnd);
    const partName = partNameInfo ? partNameInfo.str.replace(/\.Normal$/i, '') : '';
    let x1 = 0, y1 = 0, x2 = 0, y2 = 0;
    let bodyOff = partNameInfo ? partNameInfo.next : sOff + 20;
    if (bodyOff + 12 <= recEnd) {
      // OrCAD 0x0D body layout after partName\0: u32 dbId, then u16 y1, u16 x1, u16 y2, u16 x2 (in 10-mil grid units)
      const cy1 = dv.getUint16(bodyOff + 4, true);
      const cx1 = dv.getUint16(bodyOff + 6, true);
      const cy2 = dv.getUint16(bodyOff + 8, true);
      const cx2 = dv.getUint16(bodyOff + 10, true);
      if (cx2 > cx1 && cy2 > cy1 && cx2 <= pageMaxX + 50 && cy2 <= pageMaxY + 50) {
        x1 = cx1; y1 = cy1; x2 = cx2; y2 = cy2;
      }
    }

    // Extract refdes (preceded by 0x30 0x45 0x01 0x00 0x18 or similar 0x18 marker inside 0x0D)
    let refdes = '';
    const refMarker = [0x01, 0x00, 0x18];
    const mPos = orcadFindBytes(u8, refMarker, recStart + 9, recEnd);
    if (mPos >= 0) {
      const rInfo = orcadReadLenStr(u8, dv, mPos + 3, recEnd);
      if (rInfo && rInfo.str && !isUnsafeKey(rInfo.str) && /^[A-Za-z0-9_]+$/.test(rInfo.str)) {
        refdes = rInfo.str;
      }
    }

    // Extract embedded 0x10 SymbolPin records
    const instPins = [];
    for (let p = recStart + 9; p + 20 <= recEnd; p++) {
      if (u8[p] === 0x10 && dv.getUint32(p + 1, true) === 0x24 && dv.getUint32(p + 5, true) === 0) {
        const ps = orcadFindSentinel(dv, p + 9, Math.min(recEnd, p + 45));
        if (ps >= 0 && ps + 18 <= recEnd) {
          const pinIdx = dv.getUint16(ps + 8, true);
          const px = dv.getUint16(ps + 10, true);
          const py = dv.getUint16(ps + 12, true);
          const netId = dv.getUint32(ps + 14, true);
          const netName = netById.get(netId) || lookupPinNetByCoord(px, py) || '';
          instPins.push({ pin: String(pinIdx), x: px, y: py, net: netName });
        }
        p += 40;
      }
    }

    // Compute fallback bbox from pins if header bbox missing
    if (!(x2 > x1 && y2 > y1) && instPins.length) {
      x1 = Infinity; y1 = Infinity; x2 = -Infinity; y2 = -Infinity;
      for (const ip of instPins) {
        if (ip.x < x1) x1 = ip.x; if (ip.x > x2) x2 = ip.x;
        if (ip.y < y1) y1 = ip.y; if (ip.y > y2) y2 = ip.y;
      }
      x1 -= 10; y1 -= 10; x2 += 10; y2 += 10;
    }
    if (!refdes) return;

    const wx0 = tx(x1), wy0 = ty(y2), wx1 = tx(x2), wy1 = ty(y1);
    drawPolys.push({
      pts: [[wx0, wy0], [wx1, wy0], [wx1, wy1], [wx0, wy1]],
      closed: true, filled: true, color: '#1E293B', fill: '#FEF9C3', fillAlpha: 0.75, width: 0.25,
    });
    const cx = (wx0 + wx1) * 0.5;
    drawTexts.push({ x: cx, y: wy1 + 1.2, text: refdes, height: 2.0, angle: 0, color: '#0369A1', align: 1, valign: 0, bold: true });
    if (partName) {
      drawTexts.push({ x: cx, y: wy0 - 2.0, text: partName, height: 1.4, angle: 0, color: '#475569', align: 1, valign: 0, bold: false });
    }
    rawHotspots.push({ k: 'c', id: refdes, x0: wx0 - 0.8, y0: wy0 - 0.8, x1: wx1 + 0.8, y1: wy1 + 0.8 });

    if (!Object.prototype.hasOwnProperty.call(schParts, refdes)) {
      schParts[refdes] = {
        value: partName, package: '', library: '', cell: partName, mpn: '', desc: '',
        tolerance: '', voltage: '', edif_pins: [],
      };
    }

    for (const ip of instPins) {
      const pwx = tx(ip.x), pwy = ty(ip.y);
      rawPins.push({ ref: refdes, pin: ip.pin, port: '', net: ip.net, x: pwx, y: pwy, bx: pwx, by: pwy });
      drawPolys.push({
        pts: makeCirclePts(pwx, pwy, 0.35, 8),
        closed: true, filled: true, color: '#0F172A', width: 0.1,
      });
      if (ip.net && !isUnsafeKey(ip.net)) {
        schParts[refdes].edif_pins.push({ pin: ip.pin, port: '', net: ip.net });
        if (!Object.prototype.hasOwnProperty.call(schNetPins, ip.net)) schNetPins[ip.net] = [];
        const pid = `${refdes}.${ip.pin}`;
        if (!schNetPins[ip.net].includes(pid)) schNetPins[ip.net].push(pid);
      }
    }
  };

  if (pos >= 0 && pos + 2 <= end) {
    const instCount = dv.getUint16(pos, true);
    pos += 2;
    for (let ii = 0; ii < instCount && pos + 9 <= end && pageObjects < CADENCE_BUDGETS.MAX_PAGE_OBJECTS; ii++) {
      const tag = u8[pos];
      const sz = dv.getUint32(pos + 1, true);
      const recEnd = pos + 9 + sz;
      if (recEnd > end || tag !== 0x0D) break;
      pageObjects++;
      parsePlacedInstance(pos, recEnd);
      pos = recEnd;
    }
  }

  // Remaining sections: Bus entries, Globals (0x25), OffPage (0x28), Ports (0x2C), Junctions (0x1B), Graphics (0x31)
  const scanLimit = Math.min(end, pos >= 0 ? pos : cur);
  const tailStart = Math.max(0, scanLimit);
  for (let p = tailStart; p + 9 < end && pageObjects < CADENCE_BUDGETS.MAX_PAGE_OBJECTS; p++) {
    const tag = u8[p];
    if (tag !== 0x25 && tag !== 0x28 && tag !== 0x2C && tag !== 0x1B && tag !== 0x31) continue;
    const sz = dv.getUint32(p + 1, true);
    if (dv.getUint32(p + 5, true) !== 0 || sz < 16 || sz > 65536 || p + 9 + sz > end) continue;
    const recEnd = p + 9 + sz;
    const sOff = orcadFindSentinel(dv, p + 9, recEnd);
    if (sOff < 0) continue;
    pageObjects++;

    if (tag === 0x25 || tag === 0x28 || tag === 0x2C) {
      // Global / Power / OffPage / Port
      const nInfo = orcadReadLenStr(u8, dv, sOff + 16, recEnd);
      const lbl = nInfo ? nInfo.str : '';
      let nid = 0, gx = 0, gy = 0;
      if (nInfo && nInfo.next + 8 <= recEnd) {
        nid = dv.getUint32(nInfo.next, true);
        gx = dv.getUint16(nInfo.next + 4, true);
        gy = dv.getUint16(nInfo.next + 6, true);
      }
      const netName = netById.get(nid) || lbl;
      if (lbl && gx >= 0 && gx <= pageMaxX + 50 && gy >= 0 && gy <= pageMaxY + 50) {
        const wx = tx(gx), wy = ty(gy);
        const col = tag === 0x25 ? '#7C3AED' : '#B91C1C';
        drawTexts.push({ x: wx, y: wy + 1.0, text: lbl, height: 1.5, angle: 0, color: col, align: 1, valign: 0, bold: true });
        if (netName && !isUnsafeKey(netName)) {
          rawHotspots.push({ k: 'n', id: netName, x0: wx - 4, y0: wy - 1.5, x1: wx + 4, y1: wy + 2.5 });
        }
      }
    } else if (tag === 0x1B && sOff + 16 <= recEnd) {
      const jx = dv.getUint32(sOff + 8, true);
      const jy = dv.getUint32(sOff + 12, true);
      if (jx <= pageMaxX + 50 && jy <= pageMaxY + 50) {
        drawPolys.push({
          pts: makeCirclePts(tx(jx), ty(jy), 0.5, 10),
          closed: true, filled: true, color: '#0F766E', width: 0.15,
        });
      }
    } else {
      skippedTags++;
    }
    p = recEnd - 1;
  }

  return {
    sheet: { title: pageName, drawPolys, drawTexts, rawHotspots, rawWires, rawPins },
    schParts,
    schNetPins,
    stats: {
      wires: rawWires.size,
      parts: Object.keys(schParts).length,
      pins: rawPins.length,
      nets: netById.size,
      pageObjects,
      skippedTags,
    },
  };
}

function parseOrcadSchBytes(bytes, fileName, _opts = {}) {
  const u8 = cadenceToUint8(bytes);
  const label = fileName || 'unknown.DSN';
  const cfb = parseOle2Cfb(u8, label, 'OrCAD OLE2 CFB');

  // Disambiguate non-OrCAD OLE2 formats cleanly
  if (cfb.hasStream('Root Entry/FileHeader') && !cfb.hasStream('Root Entry/Library')) {
    throw createUnsupportedBinaryCadError(
      `OLE2 file "${label}" appears to be an Altium Designer document (found FileHeader stream), not an OrCAD Capture .DSN. ` +
      `Please export EDIF 2.0.0 / PDF (schematic) or ODB++ / IPC-2581 (PCB).`
    );
  }

  const libBytes = cfb.readStream('Root Entry/Library');
  if (!libBytes || libBytes.byteLength < 0x34) {
    throw createUnsupportedBinaryCadError(
      `OrCAD Capture OLE2 file "${label}" is missing a valid Library stream (may be encrypted or post-v17.4 compressed format). ` +
      `Please export EDIF 2.0.0 or OrCAD XML instead.`
    );
  }
  const libMagic = cadenceDecodeLatin1(libBytes, 0, 20);
  if (libMagic !== 'OrCAD Windows Design') {
    throw createUnsupportedBinaryCadError(
      `OLE2 file "${label}" does not start with "OrCAD Windows Design" (got "${libMagic.replace(/[^\x20-\x7E]/g, '?')}"). ` +
      `Encrypted or unsupported OrCAD Capture versions require exporting EDIF 2.0.0 or OrCAD XML.`
    );
  }

  const libDv = new DataView(libBytes.buffer, libBytes.byteOffset, libBytes.byteLength);
  const verMajor = libDv.getUint16(0x20, true);
  const verMinor = libDv.getUint16(0x22, true);
  const fontCount = libDv.getUint16(0x30, true);
  const globalStringCount = 0x1C4B <= libBytes.byteLength ? libDv.getUint32(0x1C47, true) : 0;

  // Read Cache symbol count (if present)
  let cacheSymCount = 0;
  const cacheBytes = cfb.readStream('Root Entry/Cache');
  if (cacheBytes && cacheBytes.byteLength >= 4) {
    const cDv = new DataView(cacheBytes.buffer, cacheBytes.byteOffset, cacheBytes.byteLength);
    cacheSymCount = cDv.getUint16(2, true);
  }

  // Locate Schematic stream & page ordering
  const schStreamPath = cfb.streamNames.find((n) => /^Root Entry\/Views\/[^/]+\/Schematic$/i.test(n));
  const orderedPageNames = [];
  let schematicName = '';
  if (schStreamPath) {
    const schBytes = cfb.readStream(schStreamPath);
    if (schBytes && schBytes.byteLength > 24) {
      const sDv = new DataView(schBytes.buffer, schBytes.byteOffset, schBytes.byteLength);
      const sent = orcadFindSentinel(sDv, 0, Math.min(64, schBytes.byteLength));
      if (sent >= 0) {
        const snInfo = orcadReadLenStr(schBytes, sDv, sent + 8, schBytes.byteLength);
        if (snInfo) {
          schematicName = snInfo.str;
          let p = snInfo.next + 4; // skip u32 id/timestamp
          if (p + 2 <= schBytes.byteLength) {
            const pCount = sDv.getUint16(p, true);
            p += 2;
            for (let i = 0; i < pCount && i < 2000 && p + 2 <= schBytes.byteLength; i++) {
              const pn = orcadReadLenStr(schBytes, sDv, p, schBytes.byteLength);
              if (!pn) break;
              orderedPageNames.push(pn.str);
              p = pn.next;
            }
          }
        }
      }
    }
  }

  // Match page streams under Root Entry/Views/<Sch>/Pages/<Page>
  const pageStreamMap = new Map();
  for (const name of cfb.streamNames) {
    const m = name.match(/^Root Entry\/Views\/[^/]+\/Pages\/(.+)$/i);
    if (m) pageStreamMap.set(m[1], name);
  }

  let pageOrder = [];
  if (orderedPageNames.length) {
    // Schematic stream stores pages reverse-chronologically (e.g. P11..P01) -> reverse to natural P01..P11
    const rev = orderedPageNames.slice().reverse();
    for (const pn of rev) {
      if (pageStreamMap.has(pn)) {
        pageOrder.push({ title: pn, path: pageStreamMap.get(pn) });
      } else {
        // OrCAD encodes '/' in CFB stream names as STX (0x02) (or occasionally space)
        const stx = pn.replace(/\//g, '\x02');
        const spaced = pn.replace(/\//g, ' ');
        if (pageStreamMap.has(stx)) {
          pageOrder.push({ title: pn, path: pageStreamMap.get(stx) });
        } else if (pageStreamMap.has(spaced)) {
          pageOrder.push({ title: pn, path: pageStreamMap.get(spaced) });
        }
      }
    }
  }
  if (!pageOrder.length) {
    pageOrder = Array.from(pageStreamMap.entries())
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([title, path]) => ({ title, path }));
  }
  if (!pageOrder.length) {
    throw createUnsupportedBinaryCadError(
      `OrCAD Capture schematic "${label}" contains no readable schematic page streams. ` +
      `Please export EDIF 2.0.0 or OrCAD XML instead.`
    );
  }

  const sheets = [];
  const schParts = Object.create(null);
  const schNetPins = Object.create(null);
  let totalWires = 0;
  let totalPins = 0;
  let totalNets = 0;
  let totalSkippedTags = 0;

  for (const pg of pageOrder) {
    const pBytes = cfb.readStream(pg.path);
    if (!pBytes || !pBytes.byteLength) continue;
    const parsed = orcadParsePageStream(pBytes, pg.title);
    sheets.push(parsed.sheet);
    for (const [ref, meta] of Object.entries(parsed.schParts)) {
      if (isUnsafeKey(ref)) continue;
      if (!Object.prototype.hasOwnProperty.call(schParts, ref)) {
        schParts[ref] = meta;
      } else {
        schParts[ref].edif_pins.push(...meta.edif_pins);
      }
    }
    for (const [net, pids] of Object.entries(parsed.schNetPins)) {
      if (isUnsafeKey(net)) continue;
      if (!Object.prototype.hasOwnProperty.call(schNetPins, net)) schNetPins[net] = [];
      for (const pid of pids) {
        if (!schNetPins[net].includes(pid)) schNetPins[net].push(pid);
      }
    }
    totalWires += parsed.stats.wires;
    totalPins += parsed.stats.pins;
    totalNets += parsed.stats.nets;
    totalSkippedTags += parsed.stats.skippedTags;
  }

  const result = finalizeNativeSch(fileName, sheets, schParts, schNetPins);
  result.diagnostics = {
    version: `${verMajor}.${verMinor}`,
    schematicName,
    fontCount,
    globalStringCount,
    cacheSymbolCount: cacheSymCount,
    pageCount: sheets.length,
    partCount: Object.keys(schParts).length,
    wireNetGroups: totalWires,
    pinCount: totalPins,
    pageNetEntries: totalNets,
    skippedTags: totalSkippedTags,
  };
  return result;
}

registerNativeCadParser('specctra-dsn', {
  role: 'pcb',
  label: 'Specctra DSN',
  extensions: ['.dsn'],
  parseText: parseSpecctraDsnText,
});
registerNativeCadParser('allegro-pcb', {
  role: 'pcb',
  label: 'Cadence Allegro Binary PCB',
  extensions: ['.brd', '.mcm', '.dra'],
  parseBytes: parseAllegroPcbBytes,
});
registerNativeCadParser('orcad-sch', {
  role: 'sch',
  label: 'OrCAD Capture Binary Schematic',
  extensions: ['.dsn'],
  parseBytes: parseOrcadSchBytes,
});
