// ── EAGLE / Fusion XML Native CAD Parsers (.sch, .brd) ──────────────────────

function parseEagleRot(rotStr) {
  const s = String(rotStr || 'R0').toUpperCase();
  const mirrored = s.includes('M');
  const spin = s.includes('S');
  const m = s.match(/R(-?\d+(?:\.\d+)?)/);
  const angle = m ? parseFloat(m[1]) : 0;
  return { angle: Number.isFinite(angle) ? angle : 0, mirrored, spin };
}

function xformEaglePt(lx, ly, cx, cy, angleDeg, mirrored) {
  const mx = mirrored ? -lx : lx;
  const rad = (angleDeg * Math.PI) / 180;
  const c = Math.cos(rad), s = Math.sin(rad);
  return [roundNum(cx + mx * c - ly * s, 4), roundNum(cy + mx * s + ly * c, 4)];
}

function sampleEagleWirePts(x1, y1, x2, y2, c) {
  const cd = +c || 0;
  if (Math.abs(cd) < 0.01 || Math.abs(cd) >= 359.99) return [[x1, y1], [x2, y2]];
  const dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy);
  if (d < 1e-6) return [[x1, y1]];
  const r0 = (cd * Math.PI) / 180, th = Math.tan(r0 / 2);
  if (Math.abs(th) < 1e-6) return [[x1, y1], [x2, y2]];
  const h = d / 2 / th;
  const cx = (x1 + x2) / 2 - (dy / d) * h;
  const cy = (y1 + y2) / 2 + (dx / d) * h;
  const r = Math.hypot(x1 - cx, y1 - cy);
  const a0 = Math.atan2(y1 - cy, x1 - cx);
  const n = Math.max(4, Math.min(48, Math.ceil(Math.abs(cd) / 10)));
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = a0 + (r0 * i) / n;
    pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return pts;
}

function sampleEaglePolyPts(vertexNodes) {
  if (!Array.isArray(vertexNodes) || !vertexNodes.length) return [];
  const raw = vertexNodes.map((vx) => ({
    x: sexprNum(vx.attrs.x),
    y: sexprNum(vx.attrs.y),
    curve: sexprNum(vx.attrs.curve, 0),
  }));
  const pts = [];
  for (let i = 0; i < raw.length; i++) {
    const a = raw[i];
    const b = raw[(i + 1) % raw.length];
    if (Math.abs(a.curve) >= 0.01 && Math.abs(a.curve) < 359.99) {
      const arc = sampleEagleWirePts(a.x, a.y, b.x, b.y, a.curve);
      for (let j = 0; j < arc.length - 1; j++) {
        pts.push([roundNum(arc[j][0]), roundNum(arc[j][1])]);
      }
    } else {
      pts.push([roundNum(a.x), roundNum(a.y)]);
    }
  }
  return pts;
}

function eagleRectCorners(x1, y1, x2, y2, rotDeg) {
  const cx = (x1 + x2) * 0.5;
  const cy = (y1 + y2) * 0.5;
  const corners = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]];
  if (!rotDeg || Math.abs(rotDeg) < 0.001) return corners;
  const rad = (rotDeg * Math.PI) / 180;
  const c = Math.cos(rad), s = Math.sin(rad);
  return corners.map(([px, py]) => {
    const dx = px - cx, dy = py - cy;
    return [cx + dx * c - dy * s, cy + dx * s + dy * c];
  });
}

function eagleFramePolylines(frAttrs) {
  const x1 = sexprNum(frAttrs.x1), y1 = sexprNum(frAttrs.y1);
  const x2 = sexprNum(frAttrs.x2), y2 = sexprNum(frAttrs.y2);
  const lx = Math.min(x1, x2), rx = Math.max(x1, x2);
  const by = Math.min(y1, y2), ty = Math.max(y1, y2);
  const w = rx - lx, h = ty - by;
  const bLeft = String(frAttrs['border-left'] || 'yes').toLowerCase() !== 'no';
  const bRight = String(frAttrs['border-right'] || 'yes').toLowerCase() !== 'no';
  const bTop = String(frAttrs['border-top'] || 'yes').toLowerCase() !== 'no';
  const bBottom = String(frAttrs['border-bottom'] || 'yes').toLowerCase() !== 'no';
  const out = [];
  if (bBottom) out.push([[lx, by], [rx, by]]);
  if (bRight) out.push([[rx, by], [rx, ty]]);
  if (bTop) out.push([[rx, ty], [lx, ty]]);
  if (bLeft) out.push([[lx, ty], [lx, by]]);
  const inset = Math.min(3.81, w * 0.04, h * 0.04);
  if (inset > 0.2) {
    const ix1 = lx + (bLeft ? inset : 0), ix2 = rx - (bRight ? inset : 0);
    const iy1 = by + (bBottom ? inset : 0), iy2 = ty - (bTop ? inset : 0);
    if (ix2 > ix1 && iy2 > iy1) {
      out.push([[ix1, iy1], [ix2, iy1], [ix2, iy2], [ix1, iy2], [ix1, iy1]]);
      const cols = Math.max(0, Math.min(64, parseInt(frAttrs.columns || '0', 10) || 0));
      const rows = Math.max(0, Math.min(64, parseInt(frAttrs.rows || '0', 10) || 0));
      for (let i = 1; i < cols; i++) {
        const tx = ix1 + ((ix2 - ix1) * i) / cols;
        if (bTop) out.push([[tx, iy2], [tx, ty]]);
        if (bBottom) out.push([[tx, by], [tx, iy1]]);
      }
      for (let i = 1; i < rows; i++) {
        const tyPos = iy1 + ((iy2 - iy1) * i) / rows;
        if (bLeft) out.push([[lx, tyPos], [ix1, tyPos]]);
        if (bRight) out.push([[ix2, tyPos], [rx, tyPos]]);
      }
    }
  }
  return out;
}

function eagleDimensionSegs(dimAttrs) {
  const x1 = sexprNum(dimAttrs.x1), y1 = sexprNum(dimAttrs.y1);
  const x2 = sexprNum(dimAttrs.x2), y2 = sexprNum(dimAttrs.y2);
  const x3 = sexprNum(dimAttrs.x3), y3 = sexprNum(dimAttrs.y3);
  const dtype = String(dimAttrs.dtype || 'parallel').toLowerCase();
  if (dtype === 'horizontal') {
    return [
      [x1, y1, x1, y3],
      [x2, y2, x2, y3],
      [x1, y3, x2, y3],
    ];
  }
  if (dtype === 'vertical') {
    return [
      [x1, y1, x3, y1],
      [x2, y2, x3, y2],
      [x3, y1, x3, y2],
    ];
  }
  const dx = x2 - x1, dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  if (len < 1e-6) return [];
  const nx = -dy / len, ny = dx / len;
  const off = (x3 - x1) * nx + (y3 - y1) * ny;
  const p1x = x1 + nx * off, p1y = y1 + ny * off;
  const p2x = x2 + nx * off, p2y = y2 + ny * off;
  return [
    [x1, y1, p1x, p1y],
    [x2, y2, p2x, p2y],
    [p1x, p1y, p2x, p2y],
  ];
}

function parseEagleDrcMm(valStr, fallbackMm) {
  if (valStr == null || valStr === '') return fallbackMm;
  const s = String(valStr).trim().toLowerCase();
  const m = s.match(/^(-?\d+(?:\.\d+)?)\s*(mil|mm|inch|in|um)?$/);
  if (!m) return fallbackMm;
  const v = parseFloat(m[1]);
  if (!Number.isFinite(v) || v < 0) return fallbackMm;
  const unit = m[2] || 'mm';
  if (unit === 'mil') return v * 0.0254;
  if (unit === 'inch' || unit === 'in') return v * 25.4;
  if (unit === 'um') return v * 0.001;
  return v;
}

function parseEagleAlign(alignStr) {
  const s = String(alignStr || 'bottom-left').toLowerCase();
  let hAlign = 'left', alignIdx = 0;
  let vAlign = 'bottom', valignIdx = 0;
  if (s === 'center') {
    hAlign = 'center'; alignIdx = 1;
    vAlign = 'center'; valignIdx = 2;
  } else {
    if (s.includes('right')) { hAlign = 'right'; alignIdx = 2; }
    else if (s.endsWith('-center')) { hAlign = 'center'; alignIdx = 1; }
    if (s.startsWith('top')) { vAlign = 'top'; valignIdx = 1; }
    else if (s.startsWith('center')) { vAlign = 'center'; valignIdx = 2; }
  }
  return { hAlign, vAlign, alignIdx, valignIdx };
}

function substituteEagleText(raw, ctx) {
  if (!raw) return '';
  return String(raw)
    .replace(/>NAME/gi, ctx.name || '')
    .replace(/>VALUE/gi, ctx.value || '')
    .replace(/>DRAWING_NAME/gi, ctx.drawingName || '')
    .replace(/>SHEET/gi, ctx.sheet || '')
    .replace(/>LAST_DATE_TIME/gi, ctx.date || '');
}

function eaglePinLengthMm(lenStr) {
  const s = String(lenStr || 'middle').toLowerCase();
  if (s === 'point') return 0;
  if (s === 'short') return 2.54;
  if (s === 'long') return 7.62;
  return 5.08; // middle
}

// Convex polygon check + inward offset by insetMm (for DRC mdCopperDimension pullback).
// Returns null if polygon is concave, degenerate, or collapses under the inset.
function insetConvexPolygon(pts, insetMm) {
  if (!Array.isArray(pts) || pts.length < 3) return null;
  const c = pts.slice();
  if (c.length > 3 && Math.hypot(c[0][0] - c[c.length - 1][0], c[0][1] - c[c.length - 1][1]) < 1e-4) {
    c.pop();
  }
  if (c.length < 3) return null;
  let area2 = 0;
  for (let i = 0; i < c.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length];
    area2 += p[0] * q[1] - q[0] * p[1];
  }
  if (Math.abs(area2) <= 1e-4) return null;
  const sign = area2 >= 0 ? 1 : -1;
  for (let i = 0; i < c.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length], r = c[(i + 2) % c.length];
    if (sign * ((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])) < -1e-3) {
      return null; // concave
    }
  }
  if (!insetMm || insetMm <= 1e-6) return c;

  const lines = [];
  for (let i = 0; i < c.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length];
    const ex = q[0] - p[0], ey = q[1] - p[1];
    const len = Math.hypot(ex, ey);
    if (len < 1e-6) continue;
    const dx = ex / len, dy = ey / len;
    const nx = -dy * sign, ny = dx * sign; // inward unit normal
    lines.push({
      px: p[0] + nx * insetMm,
      py: p[1] + ny * insetMm,
      qx: q[0] + nx * insetMm,
      qy: q[1] + ny * insetMm,
      dx,
      dy,
    });
  }
  if (lines.length < 3) return null;

  const out = [];
  for (let i = 0; i < lines.length; i++) {
    const a = lines[(i + lines.length - 1) % lines.length];
    const b = lines[i];
    const cross = a.dx * b.dy - a.dy * b.dx;
    if (Math.abs(cross) < 1e-6) {
      out.push([roundNum((a.qx + b.px) * 0.5), roundNum((a.qy + b.py) * 0.5)]);
    } else {
      const rx = b.px - a.px, ry = b.py - a.py;
      const t = (rx * b.dy - ry * b.dx) / cross;
      out.push([roundNum(a.px + t * a.dx), roundNum(a.py + t * a.dy)]);
    }
  }
  let newArea2 = 0;
  for (let i = 0; i < out.length; i++) {
    const p = out[i], q = out[(i + 1) % out.length];
    newArea2 += p[0] * q[1] - q[0] * p[1];
  }
  if (newArea2 * sign <= 1e-3) return null;
  return out;
}

// Two-stage visually-lossless optimization for dense EAGLE silkscreen logo wire packages.
// Stage 1: exact collinear run-length merge + dedup (mathematically lossless).
// Stage 2: overdraw parallel-hatch thinning keeping pitch <= 0.45 * width (>2x overlap = zero gaps)
//          while preserving first & last scanline of every contiguous run and topology transitions.
function optimizeDenseEagleWires(wires) {
  if (!Array.isArray(wires) || wires.length <= 500) return wires;
  const straight = [];
  const curved = [];
  for (let i = 0; i < wires.length; i++) {
    const w = wires[i];
    if (Math.abs(w.curve || 0) >= 0.01 && Math.abs(w.curve || 0) < 359.99) curved.push(w);
    else straight.push(w);
  }
  if (straight.length <= 500) return wires;

  // Stage 1: exact collinear merge + dedup (fine 0.0005mm perp bin preserves true hatch spacing)
  const groups = new Map(); // "layer|wKey|aKey" -> { layer, width, ux, uy, nx, ny, lines: Map<pKey, ...> }
  for (let i = 0; i < straight.length; i++) {
    const seg = straight[i];
    const dx = seg.x2 - seg.x1, dy = seg.y2 - seg.y1;
    let angDeg = 0;
    if (Math.abs(dx) >= 1e-9 || Math.abs(dy) >= 1e-9) {
      angDeg = (Math.atan2(dy, dx) * 180) / Math.PI;
      if (angDeg < 0) angDeg += 180;
      if (angDeg >= 180) angDeg -= 180;
    }
    let aKey = Math.round(angDeg / 0.05);
    if (aKey >= 3600) aKey = 0;
    const wKey = Math.round((seg.width || 0) / 0.001);
    const gKey = `${seg.layer}|${wKey}|${aKey}`;
    let gMap = groups.get(gKey);
    if (!gMap) {
      const qRad = (aKey * 0.05 * Math.PI) / 180;
      gMap = { layer: seg.layer, width: seg.width, ux: Math.cos(qRad), uy: Math.sin(qRad), nx: -Math.sin(qRad), ny: Math.cos(qRad), lines: new Map() };
      groups.set(gKey, gMap);
    }
    const perp = ((seg.x1 * gMap.nx + seg.y1 * gMap.ny) + (seg.x2 * gMap.nx + seg.y2 * gMap.ny)) * 0.5;
    const tA = seg.x1 * gMap.ux + seg.y1 * gMap.uy;
    const tB = seg.x2 * gMap.ux + seg.y2 * gMap.uy;
    const t1 = Math.min(tA, tB), t2 = Math.max(tA, tB);
    const pKey = Math.round(perp / 0.0005);
    let entry = gMap.lines.get(pKey);
    if (!entry) {
      entry = { pSum: 0, pCnt: 0, ivs: [] };
      gMap.lines.set(pKey, entry);
    }
    entry.pSum += perp;
    entry.pCnt += 1;
    entry.ivs.push([t1, t2]);
  }

  const out = curved.slice();
  for (const g of groups.values()) {
    const scanlines = [];
    for (const entry of g.lines.values()) {
      const ivs = entry.ivs;
      ivs.sort((a, b) => a[0] - b[0]);
      const merged = [ivs[0]];
      for (let i = 1; i < ivs.length; i++) {
        const cur = merged[merged.length - 1];
        if (ivs[i][0] <= cur[1] + 0.01) {
          if (ivs[i][1] > cur[1]) cur[1] = ivs[i][1];
        } else {
          merged.push(ivs[i]);
        }
      }
      scanlines.push({ perp: entry.pSum / entry.pCnt, merged });
    }
    scanlines.sort((a, b) => a.perp - b.perp);

    // Stage 2: overdraw parallel-hatch thinning for thin uniform wires (w <= 0.05mm)
    let kept = scanlines;
    const maxPitch = 0.45 * g.width;
    if (g.width > 0 && g.width <= 0.05 && scanlines.length >= 3) {
      kept = [];
      let i = 0;
      while (i < scanlines.length) {
        let j = i;
        while (j + 1 < scanlines.length && (scanlines[j + 1].perp - scanlines[j].perp) <= maxPitch) {
          j++;
        }
        if (j - i < 2) {
          for (let k = i; k <= j; k++) kept.push(scanlines[k]);
        } else {
          let lastKept = scanlines[i];
          kept.push(lastKept);
          for (let k = i + 1; k < j; k++) {
            const cur = scanlines[k];
            const nxt = scanlines[k + 1];
            if ((nxt.perp - lastKept.perp) > maxPitch || cur.merged.length !== lastKept.merged.length) {
              kept.push(cur);
              lastKept = cur;
            }
          }
          kept.push(scanlines[j]);
        }
        i = j + 1;
      }
    }

    for (let i = 0; i < kept.length; i++) {
      const sc = kept[i];
      const px = sc.perp * g.nx, py = sc.perp * g.ny;
      for (let m = 0; m < sc.merged.length; m++) {
        const [t1, t2] = sc.merged[m];
        out.push({
          x1: px + t1 * g.ux,
          y1: py + t1 * g.uy,
          x2: px + t2 * g.ux,
          y2: py + t2 * g.uy,
          curve: 0,
          width: g.width,
          layer: g.layer,
        });
      }
    }
  }
  return out;
}

// ── Adapter 3: EAGLE / Fusion XML Schematic (.sch / .xml) ───────────────────

function parseEagleSchText(text, fileName) {
  const root = parseSimpleXml(String(text || '').replace(/^\uFEFF/, ''));
  if (!root || String(root.tag).toLowerCase() !== 'eagle') {
    throw new Error(`Invalid EAGLE schematic "${fileName}": expected <eagle> root.`);
  }
  const drawing = xmlChild(root, 'drawing') || root;
  const schEl = xmlChild(drawing, 'schematic');
  if (!schEl) {
    throw new Error(`Invalid EAGLE schematic "${fileName}": missing <schematic> section.`);
  }

  // 1. Parse libraries -> symbols & devicesets (gate->symbol, pin->pad mapping)
  const libSymbols = new Map(); // "lib|sym" -> { polys, texts, pins }
  const gateSymbolMap = new Map(); // "lib|deviceset|gate" -> symName
  const pinToPadMap = new Map(); // "lib|deviceset|device|gate|pin" -> padName

  const libsEl = xmlChild(schEl, 'libraries');
  for (const lib of xmlChildren(libsEl, 'library')) {
    const libName = lib.attrs.name || '';
    const symsEl = xmlChild(lib, 'symbols');
    for (const sym of xmlChildren(symsEl, 'symbol')) {
      const symName = sym.attrs.name || '';
      const def = { polys: [], texts: [], pins: [] };
      for (const w of xmlChildren(sym, 'wire')) {
        const lyr = parseInt(w.attrs.layer || '94', 10);
        if (lyr >= 200) continue;
        const pts = sampleEagleWirePts(
          sexprNum(w.attrs.x1),
          sexprNum(w.attrs.y1),
          sexprNum(w.attrs.x2),
          sexprNum(w.attrs.y2),
          sexprNum(w.attrs.curve, 0)
        );
        def.polys.push({
          pts,
          closed: false,
          filled: false,
          color: lyr === 97 ? '#475569' : '#1E293B',
          width: lyr === 97 ? 0.16 : Math.max(0.12, sexprNum(w.attrs.width, 0.25)),
        });
      }
      for (const r of xmlChildren(sym, 'rectangle')) {
        const lyr = parseInt(r.attrs.layer || '94', 10);
        if (lyr >= 200) continue;
        const rot = parseEagleRot(r.attrs.rot).angle;
        const pts = eagleRectCorners(sexprNum(r.attrs.x1), sexprNum(r.attrs.y1), sexprNum(r.attrs.x2), sexprNum(r.attrs.y2), rot);
        def.polys.push({ pts, closed: true, filled: true, color: lyr === 97 ? '#64748B' : '#1E293B', width: 0.2 });
      }
      for (const c of xmlChildren(sym, 'circle')) {
        const lyr = parseInt(c.attrs.layer || '94', 10);
        if (lyr >= 200) continue;
        const cw = sexprNum(c.attrs.width, 0.2);
        def.polys.push({
          pts: makeCirclePts(sexprNum(c.attrs.x), sexprNum(c.attrs.y), Math.abs(sexprNum(c.attrs.radius)), 20),
          closed: true,
          filled: cw === 0,
          color: lyr === 97 ? '#475569' : '#1E293B',
          width: cw > 0 ? Math.max(0.12, cw) : 0.2,
        });
      }
      for (const pg of xmlChildren(sym, 'polygon')) {
        const lyr = parseInt(pg.attrs.layer || '94', 10);
        if (lyr >= 200) continue;
        const pts = sampleEaglePolyPts(xmlChildren(pg, 'vertex'));
        if (pts.length >= 3) {
          def.polys.push({ pts, closed: true, filled: true, color: lyr === 97 ? '#64748B' : '#1E293B', width: 0.2 });
        }
      }
      for (const fr of xmlChildren(sym, 'frame')) {
        const lyr = parseInt(fr.attrs.layer || '94', 10);
        if (lyr >= 200) continue;
        for (const plPts of eagleFramePolylines(fr.attrs)) {
          def.polys.push({ pts: plPts, closed: false, filled: false, color: '#334155', width: 0.22 });
        }
      }
      for (const t of xmlChildren(sym, 'text')) {
        const lyr = parseInt(t.attrs.layer || '94', 10);
        if (lyr >= 200 || !t.text) continue;
        const { angle, mirrored } = parseEagleRot(t.attrs.rot);
        const { alignIdx, valignIdx } = parseEagleAlign(t.attrs.align);
        def.texts.push({
          x: sexprNum(t.attrs.x),
          y: sexprNum(t.attrs.y),
          text: t.text,
          size: sexprNum(t.attrs.size, 1.5),
          angle,
          mirrored,
          layer: lyr,
          align: alignIdx,
          valign: valignIdx,
        });
      }
      for (const pn of xmlChildren(sym, 'pin')) {
        const px = sexprNum(pn.attrs.x), py = sexprNum(pn.attrs.y);
        const { angle } = parseEagleRot(pn.attrs.rot);
        const plen = eaglePinLengthMm(pn.attrs.length);
        const rad = (angle * Math.PI) / 180;
        def.pins.push({
          name: pn.attrs.name || '',
          x: px,
          y: py,
          bx: px + plen * Math.cos(rad),
          by: py + plen * Math.sin(rad),
        });
      }
      libSymbols.set(`${libName}|${symName}`, def);
    }

    const dsetsEl = xmlChild(lib, 'devicesets');
    for (const ds of xmlChildren(dsetsEl, 'deviceset')) {
      const dsName = ds.attrs.name || '';
      const gatesEl = xmlChild(ds, 'gates');
      for (const g of xmlChildren(gatesEl, 'gate')) {
        gateSymbolMap.set(`${libName}|${dsName}|${g.attrs.name || ''}`, g.attrs.symbol || '');
      }
      const devsEl = xmlChild(ds, 'devices');
      for (const dv of xmlChildren(devsEl, 'device')) {
        const dvName = dv.attrs.name || '';
        const connsEl = xmlChild(dv, 'connects');
        for (const cn of xmlChildren(connsEl, 'connect')) {
          const pads = String(cn.attrs.pad || '').trim().split(/\s+/).filter(Boolean);
          if (pads.length) {
            pinToPadMap.set(`${libName}|${dsName}|${dvName}|${cn.attrs.gate || ''}|${cn.attrs.pin || ''}`, pads);
          }
        }
      }
    }
  }

  // 2. Parse <parts>
  const partsMap = new Map();
  const schParts = Object.create(null);
  const partsEl = xmlChild(schEl, 'parts');
  for (const pt of xmlChildren(partsEl, 'part')) {
    const name = (pt.attrs.name || '').trim();
    if (!name || isUnsafeKey(name)) continue;
    const lib = pt.attrs.library || '';
    const deviceset = pt.attrs.deviceset || '';
    const device = pt.attrs.device || '';
    const value = pt.attrs.value || deviceset;
    const attrs = Object.create(null);
    for (const a of xmlChildren(pt, 'attribute')) {
      if (a.attrs.name && !isUnsafeKey(a.attrs.name)) attrs[a.attrs.name.toUpperCase()] = a.attrs.value || '';
    }
    const info = { name, lib, deviceset, device, value, mpn: attrs.MPN || attrs.PARTNUMBER || '', desc: attrs.DESCRIPTION || '' };
    partsMap.set(name, info);
    schParts[name] = {
      value,
      package: device,
      mpn: info.mpn,
      desc: info.desc,
      library: lib,
      cell: deviceset,
      edif_pins: [],
    };
  }

  const isBoilerplateDocText = (txt) => {
    const s = String(txt || '').trim();
    if (!s || s.length <= 3) return true;
    if (/^prototyped\s+by\s*:/i.test(s)) return true;
    if (/^a\d+[a-z]?$/i.test(s)) return true;
    if (/^[0-9./-]+$/.test(s)) return true;
    if (/^[A-Z0-9_-]{3,}$/.test(s) && /nologo|logo|rev|ver/i.test(s)) return true;
    return false;
  };

  // 3. Parse <sheets>
  const sheetsOut = [];
  const schNetPins = Object.create(null);
  const netPinSets = new Map();
  const sheetsEl = xmlChild(schEl, 'sheets');
  const sheetNodes = xmlChildren(sheetsEl, 'sheet');

  for (let sIdx = 0; sIdx < sheetNodes.length; sIdx++) {
    const sh = sheetNodes[sIdx];
    const drawPolys = [];
    const drawTexts = [];
    const rawHotspots = [];
    const rawWires = new Map();
    const rawPins = [];
    const plainTextsForTitle = [];
    const docfieldBoxes = [];
    const modlistSignals = [];

    // Explicit EAGLE <nets> -> <net name> -> <segment> -> <pinref> & <wire> & <label>
    const pinRefNet = new Map(); // "part|gate|pin" -> netName
    const netsEl = xmlChild(sh, 'nets');
    for (const netEl of xmlChildren(netsEl, 'net')) {
      const netName = (netEl.attrs.name || '').trim();
      if (!netName || isUnsafeKey(netName)) continue;
      if (!rawWires.has(netName)) rawWires.set(netName, []);
      for (const seg of xmlChildren(netEl, 'segment')) {
        for (const w of xmlChildren(seg, 'wire')) {
          const x1 = sexprNum(w.attrs.x1), y1 = sexprNum(w.attrs.y1);
          const x2 = sexprNum(w.attrs.x2), y2 = sexprNum(w.attrs.y2);
          const curve = sexprNum(w.attrs.curve, 0);
          const pts = sampleEagleWirePts(x1, y1, x2, y2, curve);
          for (let i = 0; i < pts.length - 1; i++) {
            rawWires.get(netName).push([pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]]);
          }
          drawPolys.push({ pts, closed: false, filled: false, color: '#0F766E', width: 0.25 });
        }
        for (const jn of xmlChildren(seg, 'junction')) {
          drawPolys.push({ pts: makeCirclePts(sexprNum(jn.attrs.x), sexprNum(jn.attrs.y), 0.5, 10), closed: true, filled: true, color: '#0F766E', width: 0.2 });
        }
        for (const lb of xmlChildren(seg, 'label')) {
          const lx = sexprNum(lb.attrs.x), ly = sexprNum(lb.attrs.y);
          const { angle } = parseEagleRot(lb.attrs.rot);
          drawTexts.push({ x: lx, y: ly + 0.6, text: netName, height: 1.27, angle: (angle * Math.PI) / 180, color: '#0369A1', align: 0, valign: 0, bold: true });
          const hw = Math.max(2.5, netName.length * 0.9);
          rawHotspots.push({ k: 'n', id: netName, x0: lx - 1, y0: ly - 1.2, x1: lx + hw, y1: ly + 2.2 });
        }
        for (const pr of xmlChildren(seg, 'pinref')) {
          const pPart = pr.attrs.part || '';
          const pGate = pr.attrs.gate || '';
          const pPin = pr.attrs.pin || '';
          pinRefNet.set(`${pPart}|${pGate}|${pPin}`, netName);
        }
      }
    }

    // Plain sheet graphics (skip bitmap layers >= 200)
    const plainEl = xmlChild(sh, 'plain');
    for (const w of xmlChildren(plainEl, 'wire')) {
      const lyr = parseInt(w.attrs.layer || '94', 10);
      if (lyr >= 200) continue;
      const pts = sampleEagleWirePts(
        sexprNum(w.attrs.x1),
        sexprNum(w.attrs.y1),
        sexprNum(w.attrs.x2),
        sexprNum(w.attrs.y2),
        sexprNum(w.attrs.curve, 0)
      );
      drawPolys.push({
        pts,
        closed: false,
        filled: false,
        color: lyr === 97 ? '#475569' : '#64748B',
        width: Math.max(0.14, sexprNum(w.attrs.width, 0.18)),
      });
    }
    for (const r of xmlChildren(plainEl, 'rectangle')) {
      const lyr = parseInt(r.attrs.layer || '94', 10);
      if (lyr >= 200) continue;
      const rot = parseEagleRot(r.attrs.rot).angle;
      const pts = eagleRectCorners(sexprNum(r.attrs.x1), sexprNum(r.attrs.y1), sexprNum(r.attrs.x2), sexprNum(r.attrs.y2), rot);
      drawPolys.push({ pts, closed: true, filled: true, color: '#64748B', width: 0.18 });
    }
    for (const c of xmlChildren(plainEl, 'circle')) {
      const lyr = parseInt(c.attrs.layer || '94', 10);
      if (lyr >= 200) continue;
      const cw = sexprNum(c.attrs.width, 0.18);
      drawPolys.push({
        pts: makeCirclePts(sexprNum(c.attrs.x), sexprNum(c.attrs.y), Math.abs(sexprNum(c.attrs.radius)), 20),
        closed: true,
        filled: cw === 0,
        color: '#64748B',
        width: cw > 0 ? Math.max(0.12, cw) : 0.18,
      });
    }
    for (const fr of xmlChildren(plainEl, 'frame')) {
      const lyr = parseInt(fr.attrs.layer || '94', 10);
      if (lyr >= 200) continue;
      for (const plPts of eagleFramePolylines(fr.attrs)) {
        drawPolys.push({ pts: plPts, closed: false, filled: false, color: '#475569', width: 0.22 });
      }
    }
    for (const t of xmlChildren(plainEl, 'text')) {
      const lyr = parseInt(t.attrs.layer || '94', 10);
      if (lyr >= 200 || !t.text) continue;
      const tx = sexprNum(t.attrs.x), ty = sexprNum(t.attrs.y);
      const sz = sexprNum(t.attrs.size, 1.5);
      const { angle } = parseEagleRot(t.attrs.rot);
      const { alignIdx, valignIdx } = parseEagleAlign(t.attrs.align);
      drawTexts.push({
        x: tx,
        y: ty,
        text: t.text,
        height: sz,
        angle: (angle * Math.PI) / 180,
        color: lyr === 97 ? '#334155' : '#475569',
        align: alignIdx,
        valign: valignIdx,
        bold: false,
      });
      plainTextsForTitle.push({ x: tx, y: ty, size: sz, layer: lyr, text: t.text });
    }

    // Placed instances
    const instsEl = xmlChild(sh, 'instances');
    for (const inst of xmlChildren(instsEl, 'instance')) {
      const partName = (inst.attrs.part || '').trim();
      const gateName = (inst.attrs.gate || '').trim();
      if (!partName || isUnsafeKey(partName)) continue;
      const part = partsMap.get(partName);
      const ix = sexprNum(inst.attrs.x), iy = sexprNum(inst.attrs.y);
      const { angle, mirrored } = parseEagleRot(inst.attrs.rot);
      const symName = part ? (gateSymbolMap.get(`${part.lib}|${part.deviceset}|${gateName}`) || '') : '';
      const def = part ? libSymbols.get(`${part.lib}|${symName}`) : null;
      const isFrameInst = /frame/i.test(partName) || (part && /frame/i.test(part.deviceset));
      const isDocfield = /docfield/i.test(symName) || (part && /docfield/i.test(part.deviceset));
      const isModlist = /modlist/i.test(symName) || (part && /modlist/i.test(part.deviceset));
      const isNonElecSym = isFrameInst || isDocfield || isModlist;

      let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
      const expandComp = (x, y) => {
        if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
        if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
      };

      if (def) {
        for (const pl of def.polys) {
          const wpts = pl.pts.map(([lx, ly]) => {
            const pt = xformEaglePt(lx, ly, ix, iy, angle, mirrored);
            expandComp(pt[0], pt[1]);
            return pt;
          });
          drawPolys.push({ pts: wpts, closed: pl.closed, filled: pl.filled, color: pl.color || '#1E293B', width: pl.width || 0.25 });
        }
        const subCtx = {
          name: partName,
          value: part ? part.value : '',
          drawingName: String(fileName || '').replace(/\.(sch|xml)$/i, ''),
          sheet: `${sIdx + 1}/${sheetNodes.length}`,
          date: '',
        };
        for (const st of def.texts) {
          const txt = substituteEagleText(st.text, subCtx);
          if (!txt) continue;
          const [wx, wy] = xformEaglePt(st.x, st.y, ix, iy, angle, mirrored);
          const effAngle = mirrored ? ((-st.angle + angle) % 360) : ((st.angle + angle) % 360);
          expandComp(wx, wy);
          drawTexts.push({
            x: wx,
            y: wy,
            text: txt,
            height: st.size,
            angle: (effAngle * Math.PI) / 180,
            color: st.layer === 97 ? '#334155' : st.layer === 95 ? '#0F172A' : '#475569',
            align: st.align,
            valign: st.valign,
            bold: st.layer === 97 || st.layer === 95,
          });
        }
        for (const pn of def.pins) {
          const [px, py] = xformEaglePt(pn.x, pn.y, ix, iy, angle, mirrored);
          const [bx, by] = xformEaglePt(pn.bx, pn.by, ix, iy, angle, mirrored);
          expandComp(px, py); expandComp(bx, by);
          drawPolys.push({ pts: [[px, py], [bx, by]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
          const netName = pinRefNet.get(`${partName}|${gateName}|${pn.name}`) || '';
          const mappedPads = part ? pinToPadMap.get(`${part.lib}|${part.deviceset}|${part.device}|${gateName}|${pn.name}`) : null;
          const padList = mappedPads && mappedPads.length ? mappedPads : [pn.name];
          for (const padNum of padList) {
            rawPins.push({ ref: partName, pin: padNum, port: pn.name, net: netName, x: px, y: py, bx, by });
            if (Object.prototype.hasOwnProperty.call(schParts, partName)) {
              schParts[partName].edif_pins.push({ pin: padNum, port: pn.name, net: netName });
            }
            if (netName && !isUnsafeKey(netName)) {
              if (!netPinSets.has(netName)) netPinSets.set(netName, new Set());
              netPinSets.get(netName).add(`${partName}.${padNum}`);
            }
          }
        }
      }

      if (Number.isFinite(cMinX)) {
        if (isDocfield) docfieldBoxes.push({ minX: cMinX, minY: cMinY, maxX: cMaxX, maxY: cMaxY });
        if (isModlist) modlistSignals.push({ x: (cMinX + cMaxX) * 0.5, y: (cMinY + cMaxY) * 0.5 });
      }

      if (!Number.isFinite(cMinX)) {
        cMinX = ix - 3; cMaxX = ix + 3; cMinY = iy - 3; cMaxY = iy + 3;
        drawPolys.push({ pts: [[cMinX, cMinY], [cMaxX, cMinY], [cMaxX, cMaxY], [cMinX, cMaxY]], closed: true, filled: true, color: '#1E293B', width: 0.25 });
      }
      if (!isNonElecSym) {
        drawTexts.push({ x: ix, y: cMaxY + 1.2, text: partName, height: 1.4, angle: 0, color: '#0F172A', align: 1, valign: 0, bold: true });
        if (part && part.value) {
          drawTexts.push({ x: ix, y: cMinY - 1.8, text: part.value, height: 1.1, angle: 0, color: '#475569', align: 1, valign: 0, bold: false });
        }
        rawHotspots.push({ k: 'c', id: partName, x0: cMinX - 0.8, y0: cMinY - 0.8, x1: cMaxX + 0.8, y1: cMaxY + 0.8 });
      }
    }

    // Detect multi-frame single <sheet> (e.g. PocketBeagle FRAME1..FRAME7)
    const rf = [];
    for (const inst of xmlChildren(instsEl, 'instance')) {
      const pn = (inst.attrs.part || '').trim();
      const gn = (inst.attrs.gate || '').trim();
      const pt = partsMap.get(pn);
      if (!pt) continue;
      const sn = gateSymbolMap.get(`${pt.lib}|${pt.deviceset}|${gn}`) || '';
      const df = libSymbols.get(`${pt.lib}|${sn}`);
      if (!df?.polys.length) continue;
      let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
      const ix = sexprNum(inst.attrs.x), iy = sexprNum(inst.attrs.y);
      const { angle, mirrored } = parseEagleRot(inst.attrs.rot);
      for (const pl of df.polys) {
        for (const [lx, ly] of pl.pts) {
          const [wx, wy] = xformEaglePt(lx, ly, ix, iy, angle, mirrored);
          if (wx < a) a = wx; if (wx > c) c = wx;
          if (wy < b) b = wy; if (wy > d) d = wy;
        }
      }
      if (c - a >= 150 && d - b >= 100 && /frame/i.test(pt.deviceset + sn + pn)) {
        rf.push({ partName: pn, minX: a, minY: b, maxX: c, maxY: d });
      }
    }

    const baseTitle = (xmlChild(sh, 'description')?.text) || `Sheet ${sIdx + 1}`;
    if (rf.length >= 2) {
      rf.sort((a, b) => a.partName.localeCompare(b.partName, undefined, { numeric: true }));
      const af = (x, y) => {
        for (let k = 0; k < rf.length; k++) {
          const f = rf[k];
          if (x >= f.minX - 3 && x <= f.maxX + 3 && y >= f.minY - 3 && y <= f.maxY + 3) return k;
        }
        let bi = 0, bd = Infinity;
        for (let k = 0; k < rf.length; k++) {
          const f = rf[k];
          const dd = Math.hypot(x - (f.minX + f.maxX) * 0.5, y - (f.minY + f.maxY) * 0.5);
          if (dd < bd) { bd = dd; bi = k; }
        }
        return bi;
      };

      const frameTitles = rf.map((f, k) => {
        // Prefer DOCFIELD plain text inside this frame (excluding boilerplate)
        const dfInside = docfieldBoxes.find((d) => af((d.minX + d.maxX) * 0.5, (d.minY + d.maxY) * 0.5) === k);
        const searchMinX = dfInside ? dfInside.minX - 2 : f.maxX - 115;
        const searchMaxX = dfInside ? dfInside.maxX + 2 : f.maxX + 2;
        const searchMinY = dfInside ? dfInside.minY - 2 : f.minY - 2;
        const searchMaxY = dfInside ? dfInside.maxY + 2 : f.minY + 42;
        const candidates = [];
        for (const pt of plainTextsForTitle) {
          if (af(pt.x, pt.y) !== k) continue;
          if (pt.x < searchMinX || pt.x > searchMaxX || pt.y < searchMinY || pt.y > searchMaxY) continue;
          const clean = String(pt.text || '').replace(/\s+/g, ' ').trim();
          if (!isBoilerplateDocText(clean)) candidates.push({ text: clean, size: pt.size, y: pt.y });
        }
        if (candidates.length) {
          candidates.sort((a, b) => (b.size - a.size) || (b.text.length - a.text.length));
          return `${f.partName} — ${candidates[0].text}`;
        }
        const hasModlist = modlistSignals.some((m) => af(m.x, m.y) === k);
        if (hasModlist) return `${f.partName} — Revision History`;
        // Also detect L97 REV/DATE revision tables even if symbol name is generic
        const hasRevText = drawTexts.some((t) => af(t.x, t.y) === k && /^(rev|description|date|by)$/i.test(String(t.text || '').trim()));
        if (hasRevText) return `${f.partName} — Revision History`;
        return `${f.partName} (Page ${k + 1})`;
      });

      const bk = rf.map((f, k) => ({ title: frameTitles[k], drawPolys: [], drawTexts: [], rawHotspots: [], rawWires: new Map(), rawPins: [] }));
      for (const pl of drawPolys) {
        if (!pl.pts?.length) continue;
        let sx = 0, sy = 0;
        for (const pt of pl.pts) { sx += pt[0]; sy += pt[1]; }
        bk[af(sx / pl.pts.length, sy / pl.pts.length)].drawPolys.push(pl);
      }
      for (const t of drawTexts) bk[af(t.x, t.y)].drawTexts.push(t);
      for (const hs of rawHotspots) bk[af((hs.x0 + hs.x1) * 0.5, (hs.y0 + hs.y1) * 0.5)].rawHotspots.push(hs);
      for (const [nm, sg] of rawWires.entries()) {
        for (const s of sg) {
          const b = bk[af((s[0] + s[2]) * 0.5, (s[1] + s[3]) * 0.5)];
          if (!b.rawWires.has(nm)) b.rawWires.set(nm, []);
          b.rawWires.get(nm).push(s);
        }
      }
      for (const pn of rawPins) bk[af(pn.x, pn.y)].rawPins.push(pn);
      sheetsOut.push(...bk);
    } else {
      sheetsOut.push({ title: baseTitle, drawPolys, drawTexts, rawHotspots, rawWires, rawPins });
    }
  }

  for (const [net, set] of netPinSets.entries()) {
    schNetPins[net] = Array.from(set).sort();
  }

  return buildVectorSchematicResult(fileName, sheetsOut, schParts, schNetPins);
}

// ── Adapter 4: EAGLE / Fusion XML PCB (.brd / .xml) ─────────────────────────

function parseEaglePcbText(text, fileName) {
  const root = parseSimpleXml(String(text || '').replace(/^\uFEFF/, ''));
  if (!root || String(root.tag).toLowerCase() !== 'eagle') {
    throw new Error(`Invalid EAGLE board "${fileName}": expected <eagle> root.`);
  }
  const drawing = xmlChild(root, 'drawing') || root;
  const brdEl = xmlChild(drawing, 'board');
  if (!brdEl) {
    throw new Error(`Invalid EAGLE board "${fileName}": missing <board> section.`);
  }

  // 0. Parse <layers> table & <designrules> DRC parameters
  const layerNames = new Map();
  const activeCopperNums = new Set([1, 16]);
  const layersEl = xmlChild(drawing, 'layers');
  for (const ly of xmlChildren(layersEl, 'layer')) {
    const num = parseInt(ly.attrs.number || '', 10);
    if (!Number.isFinite(num)) continue;
    const nm = String(ly.attrs.name || '').trim();
    if (nm) layerNames.set(num, nm);
    if (num >= 1 && num <= 16 && String(ly.attrs.active || 'yes').toLowerCase() !== 'no') {
      activeCopperNums.add(num);
    }
  }

  const drcParams = Object.create(null);
  const drcEl = xmlChild(brdEl, 'designrules');
  for (const p of xmlChildren(drcEl, 'param')) {
    const pn = String(p.attrs.name || '').trim();
    if (pn && !isUnsafeKey(pn)) drcParams[pn] = p.attrs.value;
  }
  const mdCopperDimMm = parseEagleDrcMm(drcParams.mdCopperDimension, 0.254); // 10mil default
  const mlMinStopFrame = parseEagleDrcMm(drcParams.mlMinStopFrame, 0.1016); // 4mil default
  const mlMaxStopFrame = parseEagleDrcMm(drcParams.mlMaxStopFrame, 0.1016);
  const mvStopFrame = parseFloat(drcParams.mvStopFrame);
  const mvStopPct = Number.isFinite(mvStopFrame) && mvStopFrame >= 0 ? mvStopFrame : 1;
  const mlViaStopLimit = parseEagleDrcMm(drcParams.mlViaStopLimit, 1.016); // 40mil default
  const mlMinCreamFrame = parseEagleDrcMm(drcParams.mlMinCreamFrame, 0);
  const mlMaxCreamFrame = parseEagleDrcMm(drcParams.mlMaxCreamFrame, 0);
  const mvCreamFrame = parseFloat(drcParams.mvCreamFrame);
  const mvCreamPct = Number.isFinite(mvCreamFrame) && mvCreamFrame >= 0 ? mvCreamFrame : 0;

  const computeStopFrame = (minDim) => {
    const raw = (minDim * mvStopPct) / 100;
    return Math.max(mlMinStopFrame, Math.min(mlMaxStopFrame, raw));
  };
  const computeCreamFrame = (minDim) => {
    const raw = (minDim * mvCreamPct) / 100;
    return Math.max(mlMinCreamFrame, Math.min(mlMaxCreamFrame, raw));
  };

  const copperLayerKey = (layerNum) => {
    const n = parseInt(layerNum, 10);
    if (n === 1) return 'TOP';
    if (n === 16) return 'BOTTOM';
    const raw = layerNames.get(n) || '';
    if (raw && !/^route\d+$/i.test(raw)) {
      const safe = raw.replace(/[^A-Za-z0-9_.-]+/g, '_').replace(/^_+|_+$/g, '');
      if (safe) return `L${n}_${safe}`;
    }
    return `L${n}`;
  };

  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const rankedCopperPolys = new Map(); // layerNum -> [{ rank, polyObj }]
  const getCopperBucket = (layerNum) => {
    const n = parseInt(layerNum, 10);
    const key = copperLayerKey(n);
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };

  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const drillPads = [];
  const npthPads = [];
  const boardRawLines = [];

  const extraMeta = {
    SOLDERMASK_TOP: { name: 'SOLDERMASK_TOP', label: 'SOLDERMASK_TOP (Solder Mask)', type: 'SOLDER_MASK', group: 'solder_mask', side: 'top', color: '#10B981' },
    SOLDERMASK_BOTTOM: { name: 'SOLDERMASK_BOTTOM', label: 'SOLDERMASK_BOTTOM (Solder Mask)', type: 'SOLDER_MASK', group: 'solder_mask', side: 'bot', color: '#059669' },
    PASTE_TOP: { name: 'PASTE_TOP', label: 'PASTE_TOP (Solder Paste)', type: 'SOLDER_PASTE', group: 'solder_paste', side: 'top', color: '#CBD5E1' },
    PASTE_BOTTOM: { name: 'PASTE_BOTTOM', label: 'PASTE_BOTTOM (Solder Paste)', type: 'SOLDER_PASTE', group: 'solder_paste', side: 'bot', color: '#94A3B8' },
    FAB_TOP: { name: 'FAB_TOP', label: 'FAB_TOP (Assembly/Docu)', type: 'DOCUMENT', group: 'document', side: 'top', color: '#60A5FA' },
    FAB_BOTTOM: { name: 'FAB_BOTTOM', label: 'FAB_BOTTOM (Assembly/Docu)', type: 'DOCUMENT', group: 'document', side: 'bot', color: '#818CF8' },
    DOCUMENT: { name: 'DOCUMENT', label: 'DOCUMENT (Measures/Reference)', type: 'DOCUMENT', group: 'document', side: 'both', color: '#94A3B8' },
    MILLING: { name: 'MILLING', label: 'MILLING (L46 Milling)', type: 'DOCUMENT', group: 'document', side: 'both', color: '#F97316' },
    NPTH: { name: 'NPTH', label: 'NPTH (Non-Plated Holes)', type: 'DRILL', group: 'drill', side: 'both', color: DRILL_COLORS[1] || '#C2255C' },
  };
  const extraBuckets = new Map();
  const getExtraBucket = (name) => {
    if (!extraBuckets.has(name)) {
      const m = extraMeta[name];
      extraBuckets.set(name, { ...m, pads: [], lines: [], arcs: [], polys: [] });
    }
    return extraBuckets.get(name);
  };

  // Route an EAGLE layer number (optionally flipped for mirrored packages) to target bucket.
  const resolveLayerTarget = (rawLyr, mirrored) => {
    const l = parseInt(rawLyr, 10);
    if (!Number.isFinite(l) || l >= 200) return null;
    if (l >= 1 && l <= 16) {
      const eff = mirrored ? (l === 1 ? 16 : l === 16 ? 1 : l) : l;
      return { kind: 'copper', lyr: eff, bucket: getCopperBucket(eff) };
    }
    if (l === 20) return { kind: 'outline', bucket: null };
    if (l === 46) return { kind: 'extra', bucket: getExtraBucket('MILLING') };
    if (l === 21 || l === 25) return { kind: 'silk', bucket: mirrored ? silkBot : silkTop };
    if (l === 22 || l === 26) return { kind: 'silk', bucket: mirrored ? silkTop : silkBot };
    if (l === 29) return { kind: 'extra', bucket: getExtraBucket(mirrored ? 'SOLDERMASK_BOTTOM' : 'SOLDERMASK_TOP') };
    if (l === 30) return { kind: 'extra', bucket: getExtraBucket(mirrored ? 'SOLDERMASK_TOP' : 'SOLDERMASK_BOTTOM') };
    if (l === 31) return { kind: 'extra', bucket: getExtraBucket(mirrored ? 'PASTE_BOTTOM' : 'PASTE_TOP') };
    if (l === 32) return { kind: 'extra', bucket: getExtraBucket(mirrored ? 'PASTE_TOP' : 'PASTE_BOTTOM') };
    if (l === 51) return { kind: 'extra', bucket: getExtraBucket(mirrored ? 'FAB_BOTTOM' : 'FAB_TOP') };
    if (l === 52) return { kind: 'extra', bucket: getExtraBucket(mirrored ? 'FAB_TOP' : 'FAB_BOTTOM') };
    if (l === 47 || l === 48 || l === 49) return { kind: 'extra', bucket: getExtraBucket('DOCUMENT') };
    // Ignore 27/28 (hidden values), 37..43 (test/keepout/restrict), 44/45 (drill metadata), 50, >=200
    return null;
  };

  const pushTextToTarget = (target, text, x, y, size, ratio, angleDeg, mirrored, alignStr, spin = false) => {
    if (!target || !target.bucket || !text) return;
    let { hAlign, vAlign } = parseEagleAlign(alignStr);
    let effAngle = ((Number(angleDeg) || 0) % 360 + 360) % 360;
    // EAGLE keeps text readable upright unless the S (spin) flag is set.
    if (!spin && effAngle > 90 && effAngle <= 270) {
      effAngle = (effAngle + 180) % 360;
      if (hAlign === 'left') hAlign = 'right';
      else if (hAlign === 'right') hAlign = 'left';
      if (vAlign === 'top') vAlign = 'bottom';
      else if (vAlign === 'bottom') vAlign = 'top';
    }
    const sz = Math.max(0.15, size || 1.27);
    const thick = Math.max(0.04, sz * ((ratio || 10) / 100));
    // Autodesk EAGLE's built-in Vector Font is proprietary (not bundled).
    // Render text using KiCad's CC0-1.0 Newstroke single-stroke font fallback.
    const segs = renderStrokeTextSegments(text, x, y, {
      size: sz,
      thickness: thick,
      angleDeg: effAngle,
      mirror: mirrored,
      hAlign,
      vAlign,
      netIdx: 0,
    });
    for (let i = 0; i < segs.length; i++) target.bucket.lines.push(segs[i]);
  };

  // Parse via/pad extent string (e.g. "1-16") to active copper layer list.
  const parseExtentLayers = (extentStr) => {
    const all = Array.from(activeCopperNums).sort((a, b) => a - b);
    const m = String(extentStr || '1-16').match(/^\s*(\d+)\s*-\s*(\d+)\s*$/);
    if (!m) return all;
    const a = parseInt(m[1], 10), b = parseInt(m[2], 10);
    const lo = Math.min(a, b), hi = Math.max(a, b);
    const matched = all.filter((n) => n >= lo && n <= hi);
    return matched.length ? matched : [1, 16];
  };

  // 1. Parse libraries -> packages
  const pkgMap = new Map();
  const libsEl = xmlChild(brdEl, 'libraries');
  for (const lib of xmlChildren(libsEl, 'library')) {
    const libName = lib.attrs.name || '';
    const pkgsEl = xmlChild(lib, 'packages');
    for (const pkg of xmlChildren(pkgsEl, 'package')) {
      const pkgName = pkg.attrs.name || '';
      const def = { smds: [], pads: [], holes: [], wires: [], circles: [], rects: [], polys: [], dims: [], texts: [] };
      for (const smd of xmlChildren(pkg, 'smd')) {
        def.smds.push({
          name: smd.attrs.name || '',
          x: sexprNum(smd.attrs.x),
          y: sexprNum(smd.attrs.y),
          dx: Math.abs(sexprNum(smd.attrs.dx, 0.8)),
          dy: Math.abs(sexprNum(smd.attrs.dy, 0.8)),
          layer: parseInt(smd.attrs.layer || '1', 10),
          rot: parseEagleRot(smd.attrs.rot).angle,
          roundness: sexprNum(smd.attrs.roundness, 0),
          stop: String(smd.attrs.stop || 'yes').toLowerCase() !== 'no',
          cream: String(smd.attrs.cream || 'yes').toLowerCase() !== 'no',
        });
      }
      for (const pad of xmlChildren(pkg, 'pad')) {
        const drill = Math.abs(sexprNum(pad.attrs.drill, 0.8));
        const diam = Math.abs(sexprNum(pad.attrs.diameter, 0)) || drill * 1.65;
        def.pads.push({
          name: pad.attrs.name || '',
          x: sexprNum(pad.attrs.x),
          y: sexprNum(pad.attrs.y),
          drill,
          diam,
          shape: String(pad.attrs.shape || 'round').toLowerCase(),
          rot: parseEagleRot(pad.attrs.rot).angle,
          stop: String(pad.attrs.stop || 'yes').toLowerCase() !== 'no',
        });
      }
      for (const h of xmlChildren(pkg, 'hole')) {
        const drill = Math.abs(sexprNum(h.attrs.drill, 0));
        if (drill > 0) {
          def.holes.push({ x: sexprNum(h.attrs.x), y: sexprNum(h.attrs.y), drill });
        }
      }
      const rawWires = [];
      for (const w of xmlChildren(pkg, 'wire')) {
        const lyr = parseInt(w.attrs.layer || '21', 10);
        if (lyr >= 200) continue;
        rawWires.push({
          x1: sexprNum(w.attrs.x1),
          y1: sexprNum(w.attrs.y1),
          x2: sexprNum(w.attrs.x2),
          y2: sexprNum(w.attrs.y2),
          curve: sexprNum(w.attrs.curve, 0),
          width: sexprNum(w.attrs.width, 0.12),
          layer: lyr,
        });
      }
      def.wires = optimizeDenseEagleWires(rawWires);
      for (const c of xmlChildren(pkg, 'circle')) {
        const lyr = parseInt(c.attrs.layer || '21', 10);
        if (lyr >= 200) continue;
        def.circles.push({
          x: sexprNum(c.attrs.x),
          y: sexprNum(c.attrs.y),
          radius: Math.abs(sexprNum(c.attrs.radius, 0)),
          width: Math.max(0, sexprNum(c.attrs.width, 0)),
          layer: lyr,
        });
      }
      for (const r of xmlChildren(pkg, 'rectangle')) {
        const lyr = parseInt(r.attrs.layer || '21', 10);
        if (lyr >= 200) continue;
        def.rects.push({
          x1: sexprNum(r.attrs.x1),
          y1: sexprNum(r.attrs.y1),
          x2: sexprNum(r.attrs.x2),
          y2: sexprNum(r.attrs.y2),
          rot: parseEagleRot(r.attrs.rot).angle,
          layer: lyr,
        });
      }
      for (const pg of xmlChildren(pkg, 'polygon')) {
        const lyr = parseInt(pg.attrs.layer || '21', 10);
        if (lyr >= 200) continue;
        const pts = sampleEaglePolyPts(xmlChildren(pg, 'vertex'));
        if (pts.length >= 3) def.polys.push({ pts, layer: lyr });
      }
      for (const dm of xmlChildren(pkg, 'dimension')) {
        const lyr = parseInt(dm.attrs.layer || '47', 10);
        if (lyr >= 200) continue;
        def.dims.push({ segs: eagleDimensionSegs(dm.attrs), layer: lyr });
      }
      for (const t of xmlChildren(pkg, 'text')) {
        const lyr = parseInt(t.attrs.layer || '25', 10);
        if (lyr >= 200 || !t.text) continue;
        const { angle, mirrored, spin } = parseEagleRot(t.attrs.rot);
        def.texts.push({
          x: sexprNum(t.attrs.x),
          y: sexprNum(t.attrs.y),
          size: sexprNum(t.attrs.size, 1.0),
          ratio: sexprNum(t.attrs.ratio, 10),
          angle,
          mirrored,
          spin,
          align: t.attrs.align || 'bottom-left',
          layer: lyr,
          text: t.text,
        });
      }
      pkgMap.set(`${libName}|${pkgName}`, def);
    }
  }

  // 2. Plain board graphics (outline, silkscreen, circles, rects, polys, holes, frames, dimensions, texts)
  const plainEl = xmlChild(brdEl, 'plain');
  for (const w of xmlChildren(plainEl, 'wire')) {
    const target = resolveLayerTarget(w.attrs.layer || '20', false);
    if (!target) continue;
    const pts = sampleEagleWirePts(
      sexprNum(w.attrs.x1),
      sexprNum(w.attrs.y1),
      sexprNum(w.attrs.x2),
      sexprNum(w.attrs.y2),
      sexprNum(w.attrs.curve, 0)
    );
    const lw = roundNum(sexprNum(w.attrs.width, 0.12));
    for (let i = 0; i < pts.length - 1; i++) {
      const x1 = roundNum(pts[i][0]), y1 = roundNum(pts[i][1]);
      const x2 = roundNum(pts[i + 1][0]), y2 = roundNum(pts[i + 1][1]);
      if (target.kind === 'outline') boardRawLines.push([x1, y1, x2, y2]);
      else target.bucket.lines.push([x1, y1, x2, y2, lw, 0]);
    }
  }
  for (const c of xmlChildren(plainEl, 'circle')) {
    const target = resolveLayerTarget(c.attrs.layer || '21', false);
    if (!target) continue;
    const cx = sexprNum(c.attrs.x), cy = sexprNum(c.attrs.y);
    const r = Math.abs(sexprNum(c.attrs.radius, 0));
    const cw = Math.max(0, sexprNum(c.attrs.width, 0));
    if (r <= 0) continue;
    const pts = makeCirclePts(cx, cy, r, 24);
    if (target.kind === 'outline') {
      for (let i = 0; i < pts.length - 1; i++) {
        boardRawLines.push([roundNum(pts[i][0]), roundNum(pts[i][1]), roundNum(pts[i + 1][0]), roundNum(pts[i + 1][1])]);
      }
    } else if (cw === 0) {
      target.bucket.polys.push({ n: 0, c: [{ i: 1, pts }] });
    } else {
      const lw = roundNum(cw);
      for (let i = 0; i < pts.length - 1; i++) {
        target.bucket.lines.push([roundNum(pts[i][0]), roundNum(pts[i][1]), roundNum(pts[i + 1][0]), roundNum(pts[i + 1][1]), lw, 0]);
      }
    }
  }
  for (const r of xmlChildren(plainEl, 'rectangle')) {
    const target = resolveLayerTarget(r.attrs.layer || '21', false);
    if (!target || !target.bucket) continue;
    const pts = eagleRectCorners(sexprNum(r.attrs.x1), sexprNum(r.attrs.y1), sexprNum(r.attrs.x2), sexprNum(r.attrs.y2), parseEagleRot(r.attrs.rot).angle)
      .map(([x, y]) => [roundNum(x), roundNum(y)]);
    target.bucket.polys.push({ n: 0, c: [{ i: 1, pts }] });
  }
  for (const pg of xmlChildren(plainEl, 'polygon')) {
    const target = resolveLayerTarget(pg.attrs.layer || '21', false);
    if (!target || !target.bucket) continue;
    const pts = sampleEaglePolyPts(xmlChildren(pg, 'vertex'));
    if (pts.length >= 3) target.bucket.polys.push({ n: 0, c: [{ i: 1, pts }] });
  }
  for (const h of xmlChildren(plainEl, 'hole')) {
    const drill = roundNum(Math.abs(sexprNum(h.attrs.drill, 0)));
    if (drill > 0) npthPads.push([roundNum(sexprNum(h.attrs.x)), roundNum(sexprNum(h.attrs.y)), 0, drill, drill, 0, 0, 0]);
  }
  for (const fr of xmlChildren(plainEl, 'frame')) {
    const target = resolveLayerTarget(fr.attrs.layer || '48', false);
    if (!target || !target.bucket) continue;
    for (const plPts of eagleFramePolylines(fr.attrs)) {
      for (let i = 0; i < plPts.length - 1; i++) {
        target.bucket.lines.push([roundNum(plPts[i][0]), roundNum(plPts[i][1]), roundNum(plPts[i + 1][0]), roundNum(plPts[i + 1][1]), 0.15, 0]);
      }
    }
  }
  for (const dm of xmlChildren(plainEl, 'dimension')) {
    const target = resolveLayerTarget(dm.attrs.layer || '47', false);
    if (!target || !target.bucket) continue;
    for (const [x1, y1, x2, y2] of eagleDimensionSegs(dm.attrs)) {
      target.bucket.lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), 0.12, 0]);
    }
  }
  for (const t of xmlChildren(plainEl, 'text')) {
    const target = resolveLayerTarget(t.attrs.layer || '21', false);
    if (!target || !target.bucket || !t.text) continue;
    const { angle, mirrored, spin } = parseEagleRot(t.attrs.rot);
    pushTextToTarget(
      target,
      t.text,
      sexprNum(t.attrs.x),
      sexprNum(t.attrs.y),
      sexprNum(t.attrs.size, 1.27),
      sexprNum(t.attrs.ratio, 10),
      angle,
      mirrored,
      t.attrs.align,
      spin
    );
  }

  // 3. Signals -> contactref map, copper wires, vias, ranked polygons
  const contactNetMap = new Map();
  let hasCopperPolys = false;
  const signalsEl = xmlChild(brdEl, 'signals');
  for (const sig of xmlChildren(signalsEl, 'signal')) {
    const netName = (sig.attrs.name || '').trim();
    const netIdx = netName ? netReg.getOrAdd(netName) : 0;
    for (const cr of xmlChildren(sig, 'contactref')) {
      contactNetMap.set(`${cr.attrs.element || ''}|${cr.attrs.pad || ''}`, netName);
    }
    for (const w of xmlChildren(sig, 'wire')) {
      const lyr = parseInt(w.attrs.layer || '1', 10);
      if (lyr >= 1 && lyr <= 16) {
        activeCopperNums.add(lyr);
        const pts = sampleEagleWirePts(
          sexprNum(w.attrs.x1),
          sexprNum(w.attrs.y1),
          sexprNum(w.attrs.x2),
          sexprNum(w.attrs.y2),
          sexprNum(w.attrs.curve, 0)
        );
        const lw = roundNum(sexprNum(w.attrs.width, 0.25));
        for (let i = 0; i < pts.length - 1; i++) {
          getCopperBucket(lyr).lines.push([
            roundNum(pts[i][0]),
            roundNum(pts[i][1]),
            roundNum(pts[i + 1][0]),
            roundNum(pts[i + 1][1]),
            lw,
            netIdx,
          ]);
        }
      }
    }
    for (const v of xmlChildren(sig, 'via')) {
      const vx = roundNum(sexprNum(v.attrs.x)), vy = roundNum(sexprNum(v.attrs.y));
      const drill = roundNum(Math.abs(sexprNum(v.attrs.drill, 0.3)));
      const diam = roundNum(Math.abs(sexprNum(v.attrs.diameter, 0)) || drill * 1.8);
      const extLayers = parseExtentLayers(v.attrs.extent);
      for (const lyr of extLayers) {
        getCopperBucket(lyr).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 1]);
      }
      if (drill > 0) drillPads.push([vx, vy, 0, drill, drill, 0, netIdx, 1]);
      const alwaysStop = String(v.attrs.alwaysstop || 'no').toLowerCase() === 'yes';
      if (alwaysStop || drill > mlViaStopLimit) {
        const stopF = computeStopFrame(diam);
        const sd = roundNum(diam + 2 * stopF);
        if (extLayers.includes(1)) getExtraBucket('SOLDERMASK_TOP').pads.push([vx, vy, 0, sd, sd, 0, netIdx, 0]);
        if (extLayers.includes(16)) getExtraBucket('SOLDERMASK_BOTTOM').pads.push([vx, vy, 0, sd, sd, 0, netIdx, 0]);
      }
    }
    for (const pg of xmlChildren(sig, 'polygon')) {
      const lyr = parseInt(pg.attrs.layer || '1', 10);
      if (lyr < 1 || lyr > 16) continue;
      activeCopperNums.add(lyr);
      const pts = sampleEaglePolyPts(xmlChildren(pg, 'vertex'));
      if (pts.length >= 3) {
        hasCopperPolys = true;
        const rank = parseInt(pg.attrs.rank || '1', 10);
        const normRank = Number.isFinite(rank) ? rank : 1;
        if (!rankedCopperPolys.has(lyr)) rankedCopperPolys.set(lyr, []);
        rankedCopperPolys.get(lyr).push({ rank: normRank, poly: { n: netIdx, c: [{ i: 1, pts }] } });
      }
    }
  }

  // Build convex board outline inset by DRC mdCopperDimension and clip copper pours BEFORE finalizeNativePcb.
  let insetOutline = null;
  if (boardRawLines.length >= 3) {
    const segPolylines = boardRawLines.map((seg) => [[seg[0], seg[1]], [seg[2], seg[3]]]);
    const contours = chainProfileSegments(segPolylines, 0.15);
    if (contours.length === 1 && contours[0].pts?.length >= 3) {
      insetOutline = insetConvexPolygon(contours[0].pts, mdCopperDimMm);
    }
  }
  for (const [lyr, items] of rankedCopperPolys.entries()) {
    // Sort by descending rank (rank 3 drawn first, rank 1 on top)
    items.sort((a, b) => b.rank - a.rank);
    const bucket = getCopperBucket(lyr);
    for (const item of items) {
      if (insetOutline) {
        const clipped = clipPolygonToConvex(item.poly.c[0].pts, insetOutline);
        if (clipped.length >= 3) bucket.polys.push({ n: item.poly.n, c: [{ i: 1, pts: clipped }] });
      } else {
        bucket.polys.push(item.poly);
      }
    }
  }

  // 4. Elements (placed components)
  const components = [];
  const odbBom = Object.create(null);
  const allCopperList = Array.from(activeCopperNums).sort((a, b) => a - b);
  const elemsEl = xmlChild(brdEl, 'elements');
  for (const el of xmlChildren(elemsEl, 'element')) {
    const refdes = (el.attrs.name || '').trim();
    if (!refdes || isUnsafeKey(refdes)) continue;
    const libName = el.attrs.library || '';
    const pkgName = el.attrs.package || '';
    const value = el.attrs.value || '';
    const ex = sexprNum(el.attrs.x), ey = sexprNum(el.attrs.y);
    const { angle, mirrored } = parseEagleRot(el.attrs.rot);
    const side = mirrored ? 'bot' : 'top';
    const def = pkgMap.get(`${libName}|${pkgName}`);

    let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
    const expandComp = (x, y) => {
      if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
      if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
    };

    const pinsOut = [];
    const compNets = [];

    if (def) {
      for (const w of def.wires) {
        const target = resolveLayerTarget(w.layer, mirrored);
        if (!target) continue;
        const pts = sampleEagleWirePts(w.x1, w.y1, w.x2, w.y2, w.curve || 0);
        const lw = roundNum(w.width || 0.12);
        const trackBbox = target.kind === 'silk' || (target.bucket && (target.bucket.name === 'FAB_TOP' || target.bucket.name === 'FAB_BOTTOM'));
        for (let i = 0; i < pts.length - 1; i++) {
          const [x1, y1] = xformEaglePt(pts[i][0], pts[i][1], ex, ey, angle, mirrored);
          const [x2, y2] = xformEaglePt(pts[i + 1][0], pts[i + 1][1], ex, ey, angle, mirrored);
          if (trackBbox) { expandComp(x1, y1); expandComp(x2, y2); }
          if (target.kind === 'outline') boardRawLines.push([x1, y1, x2, y2]);
          else target.bucket.lines.push([x1, y1, x2, y2, lw, 0]);
        }
      }
      for (const c of def.circles) {
        const target = resolveLayerTarget(c.layer, mirrored);
        if (!target || c.radius <= 0) continue;
        const pts = makeCirclePts(c.x, c.y, c.radius, 20).map(([lx, ly]) => xformEaglePt(lx, ly, ex, ey, angle, mirrored));
        if (target.kind === 'silk') {
          for (const [wx, wy] of pts) expandComp(wx, wy);
        }
        if (target.kind === 'outline') {
          for (let i = 0; i < pts.length - 1; i++) boardRawLines.push([pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]]);
        } else if (c.width === 0) {
          target.bucket.polys.push({ n: 0, c: [{ i: 1, pts }] });
        } else {
          const lw = roundNum(c.width);
          for (let i = 0; i < pts.length - 1; i++) {
            target.bucket.lines.push([pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], lw, 0]);
          }
        }
      }
      for (const r of def.rects) {
        const target = resolveLayerTarget(r.layer, mirrored);
        if (!target || !target.bucket) continue;
        const pts = eagleRectCorners(r.x1, r.y1, r.x2, r.y2, r.rot).map(([lx, ly]) => xformEaglePt(lx, ly, ex, ey, angle, mirrored));
        if (target.kind === 'silk' || target.bucket.name === 'FAB_TOP' || target.bucket.name === 'FAB_BOTTOM') {
          for (const [wx, wy] of pts) expandComp(wx, wy);
        }
        target.bucket.polys.push({ n: 0, c: [{ i: 1, pts }] });
      }
      for (const pg of def.polys) {
        const target = resolveLayerTarget(pg.layer, mirrored);
        if (!target || !target.bucket) continue;
        const pts = pg.pts.map(([lx, ly]) => xformEaglePt(lx, ly, ex, ey, angle, mirrored));
        target.bucket.polys.push({ n: 0, c: [{ i: 1, pts }] });
      }
      for (const dm of def.dims) {
        const target = resolveLayerTarget(dm.layer, mirrored);
        if (!target || !target.bucket) continue;
        for (const [lx1, ly1, lx2, ly2] of dm.segs) {
          const [x1, y1] = xformEaglePt(lx1, ly1, ex, ey, angle, mirrored);
          const [x2, y2] = xformEaglePt(lx2, ly2, ex, ey, angle, mirrored);
          target.bucket.lines.push([x1, y1, x2, y2, 0.12, 0]);
        }
      }
      for (const h of def.holes) {
        const [wx, wy] = xformEaglePt(h.x, h.y, ex, ey, angle, mirrored);
        const drill = roundNum(h.drill);
        npthPads.push([wx, wy, 0, drill, drill, 0, 0, 0]);
        const hr = drill * 0.5;
        expandComp(wx - hr, wy - hr); expandComp(wx + hr, wy + hr);
      }
      for (const t of def.texts) {
        const target = resolveLayerTarget(t.layer, mirrored);
        if (!target || !target.bucket) continue;
        const txt = substituteEagleText(t.text, { name: refdes, value });
        if (!txt) continue;
        const [wx, wy] = xformEaglePt(t.x, t.y, ex, ey, angle, mirrored);
        const effAngle = mirrored ? ((angle - t.angle) % 360) : ((angle + t.angle) % 360);
        pushTextToTarget(target, txt, wx, wy, t.size, t.ratio, effAngle, mirrored !== t.mirrored, t.align, Boolean(t.spin));
      }
      for (const smd of def.smds) {
        const [wx, wy] = xformEaglePt(smd.x, smd.y, ex, ey, angle, mirrored);
        const netName = contactNetMap.get(`${refdes}|${smd.name}`) || '';
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        pinsOut.push({ pin: smd.name, x: wx, y: wy, net: netName });
        if (netName && !compNets.includes(netName)) compNets.push(netName);
        const effLyr = mirrored ? (smd.layer === 1 ? 16 : 1) : smd.layer;
        const st = smd.roundness >= 90 ? 0 : smd.roundness > 0 ? 2 : 1;
        const padCwRot = roundNum(
          mirrored ? (((smd.rot - angle) % 360) + 360) % 360 : (((-(angle + smd.rot)) % 360) + 360) % 360,
          1
        );
        getCopperBucket(effLyr).pads.push([wx, wy, st, roundNum(smd.dx), roundNum(smd.dy), padCwRot, netIdx, 0]);
        if (smd.stop) {
          const stopF = computeStopFrame(Math.min(smd.dx, smd.dy));
          const maskName = effLyr === 16 ? 'SOLDERMASK_BOTTOM' : 'SOLDERMASK_TOP';
          getExtraBucket(maskName).pads.push([wx, wy, st, roundNum(smd.dx + 2 * stopF), roundNum(smd.dy + 2 * stopF), padCwRot, netIdx, 0]);
        }
        if (smd.cream) {
          const creamF = computeCreamFrame(Math.min(smd.dx, smd.dy));
          const px = Math.max(0.01, smd.dx - 2 * creamF);
          const py = Math.max(0.01, smd.dy - 2 * creamF);
          const pasteName = effLyr === 16 ? 'PASTE_BOTTOM' : 'PASTE_TOP';
          getExtraBucket(pasteName).pads.push([wx, wy, st, roundNum(px), roundNum(py), padCwRot, netIdx, 0]);
        }
        const r = Math.max(smd.dx, smd.dy) * 0.5;
        expandComp(wx - r, wy - r); expandComp(wx + r, wy + r);
      }
      for (const pad of def.pads) {
        const [wx, wy] = xformEaglePt(pad.x, pad.y, ex, ey, angle, mirrored);
        const netName = contactNetMap.get(`${refdes}|${pad.name}`) || '';
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        pinsOut.push({ pin: pad.name, x: wx, y: wy, net: netName });
        if (netName && !compNets.includes(netName)) compNets.push(netName);
        const st = pad.shape === 'square' ? 1 : pad.shape === 'long' ? 2 : 0;
        const pw = roundNum(pad.shape === 'long' ? pad.diam * 1.5 : pad.diam);
        const ph = roundNum(pad.diam);
        const padCwRot = roundNum(
          mirrored ? (((pad.rot - angle) % 360) + 360) % 360 : (((-(angle + pad.rot)) % 360) + 360) % 360,
          1
        );
        for (const lyr of allCopperList) {
          getCopperBucket(lyr).pads.push([wx, wy, st, pw, ph, padCwRot, netIdx, 0]);
        }
        if (pad.stop) {
          const stopF = computeStopFrame(Math.min(pw, ph));
          const mw = roundNum(pw + 2 * stopF), mh = roundNum(ph + 2 * stopF);
          getExtraBucket('SOLDERMASK_TOP').pads.push([wx, wy, st, mw, mh, padCwRot, netIdx, 0]);
          getExtraBucket('SOLDERMASK_BOTTOM').pads.push([wx, wy, st, mw, mh, padCwRot, netIdx, 0]);
        }
        if (pad.drill > 0) drillPads.push([wx, wy, 0, roundNum(pad.drill), roundNum(pad.drill), 0, netIdx, 0]);
        const r = Math.max(pw, ph) * 0.5;
        expandComp(wx - r, wy - r); expandComp(wx + r, wy + r);
      }
    }

    if (!Number.isFinite(cMinX)) {
      cMinX = ex - 1; cMaxX = ex + 1; cMinY = ey - 1; cMaxY = ey + 1;
    }
    const poly = [
      [roundNum(cMinX), roundNum(cMinY)],
      [roundNum(cMaxX), roundNum(cMinY)],
      [roundNum(cMaxX), roundNum(cMaxY)],
      [roundNum(cMinX), roundNum(cMaxY)],
    ];
    // ODB++ CW mirror-parity formula: mirror_Y = R(180°) ∘ mirror_X
    const compRot = roundNum(
      mirrored ? (((angle - 180) % 360) + 360) % 360 : (((-angle) % 360) + 360) % 360,
      1
    );
    components.push({
      refdes,
      side,
      x: roundNum(ex),
      y: roundNum(ey),
      rot: compRot,
      pkg: pkgName,
      part: value,
      bbox: [roundNum(cMinX), roundNum(cMinY), roundNum(cMaxX), roundNum(cMaxY)],
      poly,
      pins: pinsOut,
      nets: compNets,
    });
    odbBom[refdes] = {
      mpn: '',
      mfg: '',
      value,
      tolerance: '',
      voltage: '',
      dielectric: '',
      package: pkgName,
      desc: '',
      status: 'POPULATED',
      block: '',
      library: libName,
      cell: pkgName,
      dxdb_lib: '',
      in_bom: false,
      in_odb: true,
      pin_count: pinsOut.length,
    };
  }

  if (npthPads.length) {
    getExtraBucket('NPTH').pads.push(...npthPads);
  }
  const extraOrder = [
    'NPTH',
    'SOLDERMASK_TOP',
    'SOLDERMASK_BOTTOM',
    'PASTE_TOP',
    'PASTE_BOTTOM',
    'FAB_TOP',
    'FAB_BOTTOM',
    'MILLING',
    'DOCUMENT',
  ];
  const extraLayers = extraOrder.map((k) => extraBuckets.get(k)).filter(Boolean);

  const result = finalizeNativePcb(
    fileName,
    'eagle_board',
    routeLayers,
    { silkTop, silkBot, extraLayers },
    drillPads,
    boardRawLines,
    [],
    netReg,
    components,
    odbBom
  );
  if (hasCopperPolys) {
    const notice = 'EAGLE XML stores raw copper pour boundaries; dynamic Ratsnest clearance voids, thermal reliefs, and orphan removal are not present in the file. Pours are clipped to the board outline inset by DRC mdCopperDimension and sorted by descending rank.';
    result.warnings = [notice];
    result.notice = notice;
  }
  return result;
}

registerNativeCadParser('eagle-sch', {
  role: 'sch',
  label: 'EAGLE / Fusion XML Schematic',
  extensions: ['.sch', '.xml'],
  parseText: parseEagleSchText,
});
registerNativeCadParser('eagle-pcb', {
  role: 'pcb',
  label: 'EAGLE / Fusion XML PCB',
  extensions: ['.brd', '.xml'],
  parseText: parseEaglePcbText,
});
