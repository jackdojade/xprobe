// ── KiCad Native CAD Parsers (6–10 S-expr + Legacy 4/5 .sch + .lib) ──────────

// ── Local KiCad Helpers ──────────────────────────────────────────────────────

function canonicalizeKicadNetName(name) {
  return String(name || '').replace(/~\{([^}]*)\}/g, '~$1');
}

function sanitizeKicadNetToken(raw) {
  return String(raw || '').trim().replace(/\s+/g, '_');
}

function parseKicadSexprEscapeSafe(text) {
  const maxDepth = (typeof NATIVE_CAD_BUDGETS !== 'undefined' && NATIVE_CAD_BUDGETS.MAX_TREE_DEPTH) || 64;
  const stack = [[]];
  let i = 0;
  const n = text.length;
  while (i < n) {
    const ch = text[i];
    if (ch <= ' ') {
      i++;
    } else if (ch === '(') {
      if (stack.length >= maxDepth) throw new Error('KiCad S-expression nesting depth exceeds limit');
      const node = [];
      stack[stack.length - 1].push(node);
      stack.push(node);
      i++;
    } else if (ch === ')') {
      if (stack.length === 1) throw new Error('Unmatched closing parenthesis in KiCad S-expression');
      stack.pop();
      i++;
    } else if (ch === '"') {
      let j = i + 1;
      let val = '';
      while (j < n && text[j] !== '"') {
        if (text[j] === '\\' && j + 1 < n) {
          const esc = text[j + 1];
          val += esc === 'n' ? '\n' : esc === 'r' ? '\r' : esc === 't' ? '\t' : esc;
          j += 2;
        } else {
          val += text[j++];
        }
      }
      stack[stack.length - 1].push(val);
      i = j < n ? j + 1 : n;
    } else {
      let j = i;
      while (j < n && text[j] > ' ' && text[j] !== '(' && text[j] !== ')' && text[j] !== '"') j++;
      stack[stack.length - 1].push(text.slice(i, j));
      i = j;
    }
  }
  if (stack.length !== 1 || !stack[0].length) throw new Error('Malformed KiCad S-expression');
  return stack[0][0];
}

function unescapeKicadText(raw) {
  return String(raw ?? '')
    .replace(/\\n/g, '\n')
    .replace(/\\t/g, '\t')
    .replace(/\\"/g, '"')
    .replace(/\\\\/g, '\\');
}

function kicadIsHidden(node) {
  if (!Array.isArray(node)) return false;
  for (let i = 1; i < node.length; i++) {
    const c = node[i];
    if (c === 'hide') return true;
    if (Array.isArray(c) && c[0] === 'hide') {
      const v = String(c[1] ?? 'yes').toLowerCase();
      if (v !== 'no' && v !== 'false' && v !== '0') return true;
    }
  }
  const eff = sexprChild(node, 'effects');
  if (eff) {
    for (let i = 1; i < eff.length; i++) {
      const c = eff[i];
      if (c === 'hide') return true;
      if (Array.isArray(c) && c[0] === 'hide') {
        const v = String(c[1] ?? 'yes').toLowerCase();
        if (v !== 'no' && v !== 'false' && v !== '0') return true;
      }
    }
  }
  return false;
}

function parseKicadTextEffects(node, defaultSize = 1.27) {
  let sizeX = defaultSize;
  let sizeY = defaultSize;
  let thickness = 0;
  let hAlign = 'center';
  let vAlign = 'center';
  let mirror = false;
  let bold = false;
  let italic = false;
  const eff = sexprChild(node, 'effects');
  if (eff) {
    const font = sexprChild(eff, 'font');
    if (font) {
      const sz = sexprChild(font, 'size');
      if (sz) {
        sizeX = Math.max(0.05, sexprNum(sz[1], defaultSize));
        sizeY = Math.max(0.05, sexprNum(sz[2], sizeX));
      }
      const th = sexprChild(font, 'thickness');
      if (th) thickness = Math.max(0, sexprNum(th[1], 0));
      for (let i = 1; i < font.length; i++) {
        if (font[i] === 'bold') bold = true;
        if (Array.isArray(font[i]) && font[i][0] === 'bold' && String(font[i][1] || '').toLowerCase() !== 'no') bold = true;
        if (font[i] === 'italic') italic = true;
        if (Array.isArray(font[i]) && font[i][0] === 'italic' && String(font[i][1] || '').toLowerCase() !== 'no') italic = true;
      }
    }
    const jst = sexprChild(eff, 'justify');
    if (jst) {
      for (let i = 1; i < jst.length; i++) {
        const tok = String(jst[i] || '').toLowerCase();
        if (tok === 'left' || tok === 'right') hAlign = tok;
        else if (tok === 'top' || tok === 'bottom') vAlign = tok;
        else if (tok === 'mirror') mirror = true;
      }
    }
  }
  if (!(thickness > 0)) thickness = Math.min(sizeX, sizeY) * (bold ? 0.2 : 0.125);
  return { sizeX, sizeY, thickness, hAlign, vAlign, mirror, bold, italic };
}

function kicadSubstituteTextVars(raw, props) {
  const s = unescapeKicadText(raw);
  if (!s.includes('${')) return s;
  return s.replace(/\$\{([^}]+)\}/g, (match, keyRaw) => {
    const key = String(keyRaw || '').trim();
    if (!key) return match;
    if (props && Object.prototype.hasOwnProperty.call(props, key)) return String(props[key] ?? '');
    const upper = key.toUpperCase();
    if (props && Object.prototype.hasOwnProperty.call(props, upper)) return String(props[upper] ?? '');
    return '';
  });
}

function kicadStrokeWidth(node, fallback = 0.2) {
  const st = sexprChild(node, 'stroke');
  const wN = sexprChild(node, 'width') || (st ? sexprChild(st, 'width') : null);
  const w = wN ? sexprNum(wN[1], fallback) : fallback;
  return w > 0 ? w : fallback;
}

function kicadFillInfo(node) {
  const fill = sexprChild(node, 'fill');
  if (!fill) return { filled: false, fillColor: '' };
  const fType = sexprChild(fill, 'type');
  const t = String(fType ? fType[1] : fill[1] || 'none').toLowerCase();
  if (t === 'none' || t === 'no' || t === '') return { filled: false, fillColor: '' };
  return { filled: true, fillColor: t === 'background' ? '#FEF9C3' : t === 'outline' ? '#E2E8F0' : '' };
}

function kicadPaperDims(tree) {
  const paper = sexprChild(tree, 'paper');
  if (!paper) return null;
  const p = String(paper[1] || '').toUpperCase();
  const sizes = {
    A5: [210, 148],
    A4: [297, 210],
    A3: [420, 297],
    A2: [594, 420],
    A1: [841, 594],
    A0: [1189, 841],
    A: [279.4, 215.9],
    B: [431.8, 279.4],
    C: [558.8, 431.8],
    D: [863.6, 558.8],
    E: [1117.6, 863.6],
  };
  let dims = null;
  if (p === 'USER' && paper.length >= 4) {
    dims = [sexprNum(paper[2], 297), sexprNum(paper[3], 210)];
  } else if (sizes[p]) {
    dims = sizes[p].slice();
  }
  if (!dims) return null;
  const isPortrait = paper.slice(2).some((tok) => String(tok || '').toLowerCase() === 'portrait');
  if (isPortrait && dims[0] > dims[1]) return [dims[1], dims[0]];
  return dims;
}

function drawKicadTitleBlock(tbMeta, paperW, paperH, drawPolys, drawTexts) {
  const rows = [];
  if (tbMeta.title) rows.push({ label: 'TITLE', text: tbMeta.title, bold: true, h: 2.2 });
  const metaParts = [];
  if (tbMeta.company) metaParts.push(tbMeta.company);
  if (tbMeta.rev) metaParts.push(`Rev ${tbMeta.rev}`);
  if (tbMeta.date) metaParts.push(tbMeta.date);
  if (metaParts.length) rows.push({ label: '', text: metaParts.join('  |  '), bold: false, h: 1.4 });
  for (const c of tbMeta.comments || []) {
    if (c) rows.push({ label: '', text: c, bold: false, h: 1.2 });
  }
  if (!rows.length) return;
  const margin = 10;
  const boxW = Math.min(100, Math.max(60, paperW * 0.34));
  const rowH = 4.6;
  const boxH = Math.max(14, rows.length * rowH + 3.5);
  const x1 = paperW - margin;
  const x0 = x1 - boxW;
  const y0 = -(paperH - margin);
  const y1 = y0 + boxH;
  drawPolys.push({
    pts: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
    closed: true,
    filled: true,
    color: '#334155',
    fill: '#F8FAFC',
    fillAlpha: 0.9,
    width: 0.25,
  });
  let cy = y1 - 1.8;
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (i > 0) {
      drawPolys.push({
        pts: [[x0, cy + 0.6], [x1, cy + 0.6]],
        closed: false,
        filled: false,
        color: '#CBD5E1',
        width: 0.15,
      });
    }
    cy -= r.h * 0.9 + 1.0;
    drawTexts.push({
      x: x0 + 2.0,
      y: cy,
      text: r.text,
      height: r.h,
      angle: 0,
      color: i === 0 ? '#0F172A' : '#475569',
      align: 0,
      valign: 2,
      bold: r.bold,
    });
    cy -= 1.1;
  }
}

function kicadSampleArcCenterAngle(cx, cy, sx, sy, dr) {
  const r = Math.hypot(sx - cx, sy - cy);
  if (r <= 1e-6 || Math.abs(dr) <= 1e-6) return [[sx, sy]];
  const a0 = Math.atan2(sy - cy, sx - cx);
  const n = Math.max(4, Math.min(48, Math.ceil((Math.abs(dr) * 180) / Math.PI / 10)));
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = a0 + (dr * i) / n;
    pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return pts;
}

function kicadSampleArc3Pts(x1, y1, xm, ym, x2, y2) {
  const d = 2 * (x1 * (ym - y2) + xm * (y2 - y1) + x2 * (y1 - ym));
  if (Math.abs(d) < 1e-6) return [[x1, y1], [xm, ym], [x2, y2]];
  const ux = ((x1 * x1 + y1 * y1) * (ym - y2) + (xm * xm + ym * ym) * (y2 - y1) + (x2 * x2 + y2 * y2) * (y1 - ym)) / d;
  const uy = ((x1 * x1 + y1 * y1) * (x2 - xm) + (xm * xm + ym * ym) * (x1 - x2) + (x2 * x2 + y2 * y2) * (xm - x1)) / d;
  const nm = (a) => ((a % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
  const a1 = Math.atan2(y1 - uy, x1 - ux);
  const ct = nm(Math.atan2(y2 - uy, x2 - ux) - a1);
  const cm = nm(Math.atan2(ym - uy, xm - ux) - a1);
  return kicadSampleArcCenterAngle(ux, uy, x1, y1, cm <= ct ? ct : ct - 2 * Math.PI);
}

// KiCad-aware 2D Schematic Connectivity Solver (priority labels, wire-to-wire T-junctions, explicit junctions, deterministic Net-() naming)
function solveKicadSchematicConnectivity(wireSegs, labels, pins, noConnectPts = [], tol = 0.2, junctions = []) {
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

  const cellSize = Math.max(tol * 2, 0.25);
  const grid = new Map();
  const points = [];
  const registerPoint = (x, y, nodeId) => {
    const cx = Math.floor(x / cellSize);
    const cy = Math.floor(y / cellSize);
    for (let dx = -1; dx <= 1; dx++) {
      for (let dy = -1; dy <= 1; dy++) {
        const list = grid.get(`${cx + dx},${cy + dy}`);
        if (!list) continue;
        for (let k = 0; k < list.length; k++) {
          const pt = points[list[k]];
          if (Math.hypot(pt.x - x, pt.y - y) <= tol) union(nodeId, pt.nodeId);
        }
      }
    }
    const idx = points.length;
    points.push({ x, y, nodeId });
    const key = `${cx},${cy}`;
    if (!grid.has(key)) grid.set(key, []);
    grid.get(key).push(idx);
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
  for (const jn of junctions || []) {
    if (!jn || !Number.isFinite(jn.x) || !Number.isFinite(jn.y)) continue;
    registerPoint(jn.x, jn.y, makeSet());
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

  // T-junctions: labels, pins, explicit junctions, and other wire endpoints on interior of wire segments
  for (let wi = 0; wi < wireSegs.length; wi++) {
    const w = wireSegs[wi];
    const wId = wireNodes[wi];
    const minCX = Math.floor((Math.min(w.x1, w.x2) - tol) / cellSize);
    const maxCX = Math.floor((Math.max(w.x1, w.x2) + tol) / cellSize);
    const minCY = Math.floor((Math.min(w.y1, w.y2) - tol) / cellSize);
    const maxCY = Math.floor((Math.max(w.y1, w.y2) + tol) / cellSize);
    if ((maxCX - minCX + 1) * (maxCY - minCY + 1) <= 256) {
      for (let cx = minCX; cx <= maxCX; cx++) {
        for (let cy = minCY; cy <= maxCY; cy++) {
          const list = grid.get(`${cx},${cy}`);
          if (!list) continue;
          for (let k = 0; k < list.length; k++) {
            const pt = points[list[k]];
            if (find(pt.nodeId) === find(wId)) continue;
            if (pointOnSeg(pt.x, pt.y, w.x1, w.y1, w.x2, w.y2)) union(wId, pt.nodeId);
          }
        }
      }
    } else {
      for (let k = 0; k < points.length; k++) {
        const pt = points[k];
        if (find(pt.nodeId) === find(wId)) continue;
        if (pointOnSeg(pt.x, pt.y, w.x1, w.y1, w.x2, w.y2)) union(wId, pt.nodeId);
      }
    }
  }

  // Merge same-named labels on the sheet (exact name, keeping canonical parity within sheet)
  const nameToNode = new Map();
  for (let li = 0; li < labels.length; li++) {
    const nm = String(labels[li].name || '').trim();
    if (!nm) continue;
    const key = canonicalizeKicadNetName(nm);
    if (nameToNode.has(key)) union(nameToNode.get(key), labelNodes[li]);
    else nameToNode.set(key, labelNodes[li]);
  }

  // Choose winning net name per connected component (power=3 > global=2 > hierarchical=1 > local=0)
  const rootBest = new Map(); // root -> { name, prio }
  for (let li = 0; li < labels.length; li++) {
    const lb = labels[li];
    const nm = String(lb.name || '').trim();
    if (!nm) continue;
    const prio = Number(lb.priority) || 0;
    const r = find(labelNodes[li]);
    const prev = rootBest.get(r);
    if (!prev || prio > prev.prio) rootBest.set(r, { name: nm, prio });
  }
  const rootToName = new Map();
  for (const [r, info] of rootBest.entries()) rootToName.set(r, info.name);

  // Mark no_connect roots
  const ncRoots = new Set();
  if (noConnectPts && noConnectPts.length) {
    for (let pi = 0; pi < pins.length; pi++) {
      const pn = pins[pi];
      for (let ni = 0; ni < noConnectPts.length; ni++) {
        if (Math.hypot(pn.x - noConnectPts[ni][0], pn.y - noConnectPts[ni][1]) <= tol) {
          ncRoots.add(find(pinNodes[pi]));
          break;
        }
      }
    }
  }

  // Deterministic KiCad auto-net naming for unnamed >=2-pin nets
  const rootPins = new Map();
  for (let pi = 0; pi < pins.length; pi++) {
    const r = find(pinNodes[pi]);
    if (!rootPins.has(r)) rootPins.set(r, []);
    rootPins.get(r).push(pins[pi]);
  }
  const cmpPin = (a, b) => {
    const ar = String(a.ref || ''), br = String(b.ref || '');
    if (ar !== br) return ar < br ? -1 : 1;
    const ap = String(a.pin || ''), bp = String(b.pin || '');
    if (ap !== bp) return ap < bp ? -1 : 1;
    return 0;
  };
  for (const [r, pList] of rootPins.entries()) {
    if (rootToName.has(r)) continue;
    const uniqueRefsPins = new Set(pList.map((p) => `${p.ref}.${p.pin}`));
    if (uniqueRefsPins.size < 2) continue;
    if (ncRoots.has(r) && uniqueRefsPins.size < 2) continue;
    const sorted = pList.slice().sort(cmpPin);
    const chosen = sorted[0];
    const pName = sanitizeKicadNetToken(chosen.port);
    const suffix = pName && pName !== '~' && pName !== chosen.pin ? pName : `Pad${chosen.pin}`;
    rootToName.set(r, `Net-(${chosen.ref}-${suffix})`);
  }

  const wireNetNames = wireNodes.map((id) => rootToName.get(find(id)) || '');
  const labelNetNames = labels.map((_, li) => rootToName.get(find(labelNodes[li])) || '');
  const pinNetNames = pinNodes.map((id) => rootToName.get(find(id)) || '');
  return { wireNetNames, labelNetNames, pinNetNames };
}

function parseLegacyKicadLibText(libText, libMap) {
  const lines = String(libText || '').replace(/^\uFEFF/, '').split(/\r?\n/);
  if (!lines.length || !/^EESchema-LIBRARY\b/i.test(lines[0].trim())) return 0;
  let added = 0;
  let cur = null;
  let inDraw = false;
  const registerKey = (k, def) => {
    const clean = String(k || '').trim();
    if (!clean) return;
    libMap.set(clean.toLowerCase(), def);
    if (clean.startsWith('~')) libMap.set(clean.slice(1).toLowerCase(), def);
  };
  const tokenizeLibLine = (raw) => {
    const out = [];
    let i = 0;
    const s = String(raw || '').trim();
    while (i < s.length) {
      while (i < s.length && /\s/.test(s[i])) i++;
      if (i >= s.length) break;
      if (s[i] === '"') {
        i++;
        let tok = '';
        while (i < s.length && s[i] !== '"') {
          if (s[i] === '\\' && i + 1 < s.length) { tok += s[i + 1]; i += 2; }
          else { tok += s[i++]; }
        }
        if (i < s.length) i++;
        out.push(tok);
      } else {
        let tok = '';
        while (i < s.length && !/\s/.test(s[i])) tok += s[i++];
        out.push(tok);
      }
    }
    return out;
  };

  for (let i = 0; i < lines.length; i++) {
    const l = lines[i].trim();
    if (!l || l.startsWith('#')) continue;
    if (l.startsWith('DEF ')) {
      const p = tokenizeLibLine(l);
      const rawName = p[1] || '';
      const optFlag = String(p[8] || 'N').toUpperCase();
      cur = {
        name: rawName.replace(/^~/, ''),
        isPower: optFlag === 'P',
        drawPinNum: String(p[4] || 'Y').toUpperCase() !== 'N',
        drawPinName: String(p[5] || 'Y').toUpperCase() !== 'N',
        items: [],
        pins: [],
      };
      inDraw = false;
      registerKey(rawName, cur);
      added++;
      continue;
    }
    if (!cur) continue;
    if (l === 'ENDDEF') {
      cur = null;
      inDraw = false;
      continue;
    }
    if (l.startsWith('ALIAS ')) {
      const p = tokenizeLibLine(l);
      for (let k = 1; k < p.length; k++) registerKey(p[k], cur);
      continue;
    }
    if (l === 'DRAW') { inDraw = true; continue; }
    if (l === 'ENDDRAW') { inDraw = false; continue; }
    if (!inDraw) continue;

    const p = tokenizeLibLine(l);
    const kind = p[0];
    if (kind === 'S' && p.length >= 9) {
      const x1 = sexprNum(p[1]), y1 = sexprNum(p[2]), x2 = sexprNum(p[3]), y2 = sexprNum(p[4]);
      const unit = parseInt(p[5], 10) || 0, dmg = parseInt(p[6], 10) || 0;
      const pen = sexprNum(p[7], 0), fill = p[8] || 'N';
      cur.items.push({ kind: 'S', unit, dmg, pen, fill, pts: [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], closed: true });
    } else if (kind === 'C' && p.length >= 8) {
      const cx = sexprNum(p[1]), cy = sexprNum(p[2]), r = Math.abs(sexprNum(p[3], 0));
      const unit = parseInt(p[4], 10) || 0, dmg = parseInt(p[5], 10) || 0;
      const pen = sexprNum(p[6], 0), fill = p[7] || 'N';
      cur.items.push({ kind: 'C', unit, dmg, pen, fill, pts: makeCirclePts(cx, cy, r, 16), closed: true });
    } else if (kind === 'A' && p.length >= 10) {
      const cx = sexprNum(p[1]), cy = sexprNum(p[2]), r = Math.abs(sexprNum(p[3], 0));
      const aStart = sexprNum(p[4], 0) / 10;
      const aEnd = sexprNum(p[5], 0) / 10;
      const unit = parseInt(p[6], 10) || 0, dmg = parseInt(p[7], 10) || 0;
      const pen = sexprNum(p[8], 0), fill = p[9] || 'N';
      let sx, sy;
      if (p.length >= 14) {
        sx = sexprNum(p[10]); sy = sexprNum(p[11]);
      } else {
        const sr = (aStart * Math.PI) / 180;
        sx = cx + r * Math.cos(sr);
        sy = cy + r * Math.sin(sr);
      }
      let dAng = aEnd - aStart;
      while (dAng > 180) dAng -= 360;
      while (dAng <= -180) dAng += 360;
      const pts = kicadSampleArcCenterAngle(cx, cy, sx, sy, (dAng * Math.PI) / 180);
      cur.items.push({ kind: 'A', unit, dmg, pen, fill, pts, closed: false });
    } else if (kind === 'P' && p.length >= 5) {
      const cnt = parseInt(p[1], 10) || 0;
      const unit = parseInt(p[2], 10) || 0, dmg = parseInt(p[3], 10) || 0;
      const pen = sexprNum(p[4], 0);
      const pts = [];
      for (let k = 0; k < cnt && 5 + k * 2 + 1 < p.length; k++) {
        pts.push([sexprNum(p[5 + k * 2]), sexprNum(p[6 + k * 2])]);
      }
      const fillIdx = 5 + cnt * 2;
      const fill = fillIdx < p.length ? p[fillIdx] : 'N';
      const closed = pts.length >= 3 && Math.hypot(pts[0][0] - pts[pts.length - 1][0], pts[0][1] - pts[pts.length - 1][1]) < 1e-3;
      if (pts.length >= 2) cur.items.push({ kind: 'P', unit, dmg, pen, fill, pts, closed });
    } else if (kind === 'T' && p.length >= 9) {
      const ang = sexprNum(p[1], 0) / 10;
      const tx = sexprNum(p[2]), ty = sexprNum(p[3]), sz = sexprNum(p[4], 50);
      const hidden = String(p[5] || '0') !== '0';
      const unit = parseInt(p[6], 10) || 0, dmg = parseInt(p[7], 10) || 0;
      const txt = String(p[8] || '').replace(/~/g, ' ').trim();
      if (!hidden && txt) {
        cur.items.push({ kind: 'T', unit, dmg, x: tx, y: ty, size: sz, angle: ang, text: txt });
      }
    } else if (kind === 'X' && p.length >= 12) {
      const name = String(p[1] || '').trim();
      const num = String(p[2] || '').trim();
      const px = sexprNum(p[3]), py = sexprNum(p[4]);
      const plen = sexprNum(p[5], 0);
      const orient = String(p[6] || 'R').toUpperCase();
      const unit = parseInt(p[9], 10) || 0, dmg = parseInt(p[10], 10) || 0;
      const shape = String(p[12] || '');
      let bx = px, by = py;
      if (orient === 'R') bx += plen;
      else if (orient === 'L') bx -= plen;
      else if (orient === 'U') by += plen;
      else if (orient === 'D') by -= plen;
      cur.pins.push({
        name: name === '~' ? '' : name,
        number: num === '~' ? '' : num,
        x: px,
        y: py,
        bx,
        by,
        unit,
        dmg,
        invisible: shape.startsWith('N'),
      });
    }
  }
  return added;
}

// ── Adapter 1: KiCad Schematic (.kicad_sch) ─────────────────────────────────

function parseKicadSchSheetInternal(text, fileName, opts = {}) {
  const tree = parseKicadSexprEscapeSafe(String(text || '').replace(/^\uFEFF/, ''));
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'kicad_sch') {
    throw new Error(`Invalid KiCad schematic "${fileName}": expected (kicad_sch ...) root.`);
  }

  const sheetPath = String(opts?.sheetPath || '').replace(/^\/+|\/+$/g, '');
  const localPrefix = sheetPath ? `/${sheetPath}/` : '/';
  const hierNetMap = opts?.hierNetMap instanceof Map ? opts.hierNetMap : null;

  // 1. Parse lib_symbols keeping unit/style buckets separate so multi-unit symbols do not duplicate
  const libSymbols = new Map();
  const collectSymGraphics = (uNode, target) => {
    for (const rect of sexprChildren(uNode, 'rectangle')) {
      const st = sexprChild(rect, 'start');
      const en = sexprChild(rect, 'end');
      if (st && en) {
        const x1 = sexprNum(st[1]), y1 = sexprNum(st[2]);
        const x2 = sexprNum(en[1]), y2 = sexprNum(en[2]);
        const { filled, fillColor } = kicadFillInfo(rect);
        target.polys.push({
          pts: [[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
          closed: true,
          filled,
          fillColor,
          width: kicadStrokeWidth(rect, 0.25),
        });
      }
    }
    for (const pl of sexprChildren(uNode, 'polyline')) {
      const ptsNode = sexprChild(pl, 'pts');
      if (!ptsNode) continue;
      const pts = sexprChildren(ptsNode, 'xy').map((xy) => [sexprNum(xy[1]), sexprNum(xy[2])]);
      const { filled, fillColor } = kicadFillInfo(pl);
      if (pts.length >= 2) {
        target.polys.push({ pts, closed: filled, filled, fillColor, width: kicadStrokeWidth(pl, 0.25) });
      }
    }
    for (const ar of sexprChildren(uNode, 'arc')) {
      const st = sexprChild(ar, 'start'), mid = sexprChild(ar, 'mid'), en = sexprChild(ar, 'end');
      if (!st || !mid || !en) continue;
      const pts = kicadSampleArc3Pts(
        sexprNum(st[1]), sexprNum(st[2]),
        sexprNum(mid[1]), sexprNum(mid[2]),
        sexprNum(en[1]), sexprNum(en[2])
      );
      if (pts.length >= 2) {
        target.polys.push({ pts, closed: false, filled: false, width: kicadStrokeWidth(ar, 0.25) });
      }
    }
    for (const cr of sexprChildren(uNode, 'circle')) {
      const ct = sexprChild(cr, 'center');
      const rd = sexprChild(cr, 'radius');
      if (ct && rd) {
        const { filled, fillColor } = kicadFillInfo(cr);
        target.polys.push({
          pts: makeCirclePts(sexprNum(ct[1]), sexprNum(ct[2]), Math.abs(sexprNum(rd[1])), 16),
          closed: true,
          filled,
          fillColor,
          width: kicadStrokeWidth(cr, 0.25),
        });
      }
    }
    for (const tx of sexprChildren(uNode, 'text')) {
      if (kicadIsHidden(tx)) continue;
      const at = sexprChild(tx, 'at');
      const txt = unescapeKicadText(tx[1] || '').trim();
      if (!at || !txt) continue;
      const eff = parseKicadTextEffects(tx, 1.27);
      target.texts.push({ x: sexprNum(at[1]), y: sexprNum(at[2]), angle: sexprNum(at[3], 0), text: txt, eff });
    }
    for (const pn of sexprChildren(uNode, 'pin')) {
      const at = sexprChild(pn, 'at');
      const lenN = sexprChild(pn, 'length');
      const nameN = sexprChild(pn, 'name');
      const numN = sexprChild(pn, 'number');
      if (!at) continue;
      const px = sexprNum(at[1]), py = sexprNum(at[2]), pang = sexprNum(at[3], 0);
      const plen = lenN ? sexprNum(lenN[1], 2.54) : 2.54;
      const rad = (pang * Math.PI) / 180;
      target.pins.push({
        number: numN ? String(numN[1] || '').trim() : '',
        name: nameN ? String(nameN[1] || '').trim() : '',
        x: px,
        y: py,
        bx: px + plen * Math.cos(rad),
        by: py + plen * Math.sin(rad),
      });
    }
  };

  const libSymsNode = sexprChild(tree, 'lib_symbols');
  if (libSymsNode) {
    for (const sym of sexprChildren(libSymsNode, 'symbol')) {
      const libId = String(sym[1] || '');
      if (!libId) continue;
      const def = {
        isPower: Boolean(sexprChild(sym, 'power')),
        isLocalPower: Boolean(sexprChild(sym, 'local_power')),
        shared: { polys: [], texts: [], pins: [] },
        subs: [],
      };
      // Support (extends "BaseSymbol") inheritance
      const extN = sexprChild(sym, 'extends');
      if (extN && extN[1]) {
        const baseName = String(extN[1]);
        const libPrefix = libId.includes(':') ? `${libId.split(':')[0]}:` : '';
        const parentDef = libSymbols.get(baseName) || libSymbols.get(libPrefix + baseName);
        if (parentDef) {
          def.isPower = def.isPower || parentDef.isPower;
          def.isLocalPower = def.isLocalPower || parentDef.isLocalPower;
          def.shared.polys.push(...parentDef.shared.polys);
          def.shared.texts.push(...parentDef.shared.texts);
          def.shared.pins.push(...parentDef.shared.pins);
          for (const ps of parentDef.subs) {
            def.subs.push({ unit: ps.unit, style: ps.style, polys: [...ps.polys], texts: [...ps.texts], pins: [...ps.pins] });
          }
        }
      }
      collectSymGraphics(sym, def.shared);
      for (const sub of sexprChildren(sym, 'symbol')) {
        const subName = String(sub[1] || '');
        const m = subName.match(/_(\d+)_(\d+)$/);
        const unit = m ? parseInt(m[1], 10) : 0;
        const style = m ? parseInt(m[2], 10) : 0;
        const bucket = { unit, style, polys: [], texts: [], pins: [] };
        collectSymGraphics(sub, bucket);
        def.subs.push(bucket);
      }
      libSymbols.set(libId, def);
    }
  }

  const drawPolys = [];
  const drawTexts = [];
  const rawHotspots = [];
  const wireSegs = [];
  const junctions = [];
  const labels = [];
  const pins = [];
  const sheetPinNodes = [];
  const sheetBlocks = [];
  const noConnectPts = [];
  const schParts = Object.create(null);

  // Title block metadata
  let sheetTitle = String(fileName || 'Schematic').replace(/\.[^.]+$/, '');
  const tbMeta = { title: '', date: '', rev: '', company: '', comments: [] };
  const tb = sexprChild(tree, 'title_block');
  if (tb) {
    const tNode = sexprChild(tb, 'title');
    if (tNode && tNode[1]) { tbMeta.title = String(tNode[1]).trim(); if (tbMeta.title) sheetTitle = tbMeta.title; }
    const dNode = sexprChild(tb, 'date');
    if (dNode && dNode[1]) tbMeta.date = String(dNode[1]).trim();
    const rNode = sexprChild(tb, 'rev');
    if (rNode && rNode[1]) tbMeta.rev = String(rNode[1]).trim();
    const cNode = sexprChild(tb, 'company');
    if (cNode && cNode[1]) tbMeta.company = String(cNode[1]).trim();
    for (const cm of sexprChildren(tb, 'comment')) {
      const txt = String(cm[2] ?? cm[1] ?? '').trim();
      if (txt) tbMeta.comments.push(txt);
    }
  }

  // 2. Wires, buses, bus entries, junctions, no_connect (Y-down -> negate Y for Y-up world)
  for (const w of sexprChildren(tree, 'wire')) {
    const ptsNode = sexprChild(w, 'pts');
    if (!ptsNode) continue;
    const xys = sexprChildren(ptsNode, 'xy');
    for (let i = 0; i < xys.length - 1; i++) {
      const x1 = sexprNum(xys[i][1]), y1 = -sexprNum(xys[i][2]);
      const x2 = sexprNum(xys[i + 1][1]), y2 = -sexprNum(xys[i + 1][2]);
      wireSegs.push({ x1, y1, x2, y2 });
      drawPolys.push({ pts: [[x1, y1], [x2, y2]], closed: false, filled: false, color: '#0F766E', width: 0.25 });
    }
  }
  for (const bs of sexprChildren(tree, 'bus')) {
    const ptsNode = sexprChild(bs, 'pts');
    if (!ptsNode) continue;
    const xys = sexprChildren(ptsNode, 'xy');
    for (let i = 0; i < xys.length - 1; i++) {
      const x1 = sexprNum(xys[i][1]), y1 = -sexprNum(xys[i][2]);
      const x2 = sexprNum(xys[i + 1][1]), y2 = -sexprNum(xys[i + 1][2]);
      drawPolys.push({ pts: [[x1, y1], [x2, y2]], closed: false, filled: false, color: '#1D4ED8', width: 0.55 });
    }
  }
  for (const be of sexprChildren(tree, 'bus_entry')) {
    const at = sexprChild(be, 'at'), sz = sexprChild(be, 'size');
    if (!at || !sz) continue;
    const x1 = sexprNum(at[1]), y1 = -sexprNum(at[2]);
    const x2 = x1 + sexprNum(sz[1]), y2 = y1 - sexprNum(sz[2]);
    drawPolys.push({ pts: [[x1, y1], [x2, y2]], closed: false, filled: false, color: '#1D4ED8', width: 0.35 });
  }
  for (const jn of sexprChildren(tree, 'junction')) {
    const at = sexprChild(jn, 'at');
    if (!at) continue;
    const jx = sexprNum(at[1]), jy = -sexprNum(at[2]);
    junctions.push({ x: jx, y: jy });
    drawPolys.push({ pts: makeCirclePts(jx, jy, 0.45, 10), closed: true, filled: true, color: '#0F766E', width: 0.2 });
  }
  for (const nc of sexprChildren(tree, 'no_connect')) {
    const at = sexprChild(nc, 'at');
    if (!at) continue;
    const nx = sexprNum(at[1]), ny = -sexprNum(at[2]), s = 0.635;
    noConnectPts.push([nx, ny]);
    drawPolys.push(
      { pts: [[nx - s, ny - s], [nx + s, ny + s]], closed: false, filled: false, color: '#1E40AF', width: 0.2 },
      { pts: [[nx - s, ny + s], [nx + s, ny - s]], closed: false, filled: false, color: '#1E40AF', width: 0.2 }
    );
  }

  // 2b. Sheet-level graphic primitives: rectangle, polyline, text, text_box
  for (const rect of sexprChildren(tree, 'rectangle')) {
    const st = sexprChild(rect, 'start'), en = sexprChild(rect, 'end');
    if (!st || !en) continue;
    const x1 = sexprNum(st[1]), y1 = -sexprNum(st[2]);
    const x2 = sexprNum(en[1]), y2 = -sexprNum(en[2]);
    const { filled, fillColor } = kicadFillInfo(rect);
    const poly = { pts: [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], closed: true, filled, color: '#64748B', width: kicadStrokeWidth(rect, 0.2) };
    if (fillColor) { poly.fill = fillColor; poly.fillAlpha = 0.4; }
    drawPolys.push(poly);
  }
  for (const pl of sexprChildren(tree, 'polyline')) {
    const ptsNode = sexprChild(pl, 'pts');
    if (!ptsNode) continue;
    const pts = sexprChildren(ptsNode, 'xy').map((xy) => [sexprNum(xy[1]), -sexprNum(xy[2])]);
    if (pts.length >= 2) {
      const { filled } = kicadFillInfo(pl);
      drawPolys.push({ pts, closed: filled, filled, color: '#475569', width: kicadStrokeWidth(pl, 0.2) });
    }
  }
  const emitSchText = (rawStr, x, y, angDeg, eff, color = '#334155') => {
    const lines = unescapeKicadText(rawStr).split(/\r?\n/);
    const align = eff.hAlign === 'left' ? 0 : eff.hAlign === 'right' ? 2 : 1;
    const valign = eff.vAlign === 'top' ? 1 : eff.vAlign === 'bottom' ? 0 : 2;
    const lh = eff.sizeY * 1.35;
    const angRad = (-angDeg * Math.PI) / 180;
    for (let li = 0; li < lines.length; li++) {
      const ln = lines[li];
      if (!ln) continue;
      drawTexts.push({
        x,
        y: y - li * lh,
        text: ln,
        height: eff.sizeY,
        angle: angRad,
        color,
        align,
        valign,
        bold: eff.bold,
      });
    }
  };
  for (const tx of sexprChildren(tree, 'text')) {
    if (kicadIsHidden(tx)) continue;
    const at = sexprChild(tx, 'at');
    const txt = String(tx[1] || '');
    if (!at || !txt) continue;
    const eff = parseKicadTextEffects(tx, 1.27);
    emitSchText(txt, sexprNum(at[1]), -sexprNum(at[2]), sexprNum(at[3], 0), eff, '#334155');
  }
  for (const tbNode of sexprChildren(tree, 'text_box')) {
    if (kicadIsHidden(tbNode)) continue;
    const at = sexprChild(tbNode, 'at'), sz = sexprChild(tbNode, 'size');
    if (!at || !sz) continue;
    const x1 = sexprNum(at[1]), y1 = -sexprNum(at[2]);
    const w = sexprNum(sz[1], 10), h = sexprNum(sz[2], 6);
    const { filled, fillColor } = kicadFillInfo(tbNode);
    const poly = { pts: [[x1, y1], [x1 + w, y1], [x1 + w, y1 - h], [x1, y1 - h]], closed: true, filled, color: '#64748B', width: kicadStrokeWidth(tbNode, 0.2) };
    if (fillColor) { poly.fill = fillColor; poly.fillAlpha = 0.5; }
    drawPolys.push(poly);
    const txt = String(tbNode[1] || '');
    if (txt) {
      const eff = parseKicadTextEffects(tbNode, 1.27);
      eff.hAlign = eff.hAlign || 'left';
      emitSchText(txt, x1 + 1.0, y1 - eff.sizeY - 0.6, sexprNum(at[3], 0), eff, '#1E293B');
    }
  }

  // 2c. Hierarchical sheet blocks & sheet pin anchors
  for (const shNode of sexprChildren(tree, 'sheet')) {
    const at = sexprChild(shNode, 'at'), sz = sexprChild(shNode, 'size');
    if (!at || !sz) continue;
    const sx = sexprNum(at[1]), sy = -sexprNum(at[2]);
    const sw = sexprNum(sz[1], 20), sh = sexprNum(sz[2], 15);
    const { filled, fillColor } = kicadFillInfo(shNode);
    const rectPoly = { pts: [[sx, sy], [sx + sw, sy], [sx + sw, sy - sh], [sx, sy - sh]], closed: true, filled: filled || true, color: '#475569', fill: fillColor || '#F1F5F9', fillAlpha: 0.55, width: kicadStrokeWidth(shNode, 0.25) };
    drawPolys.push(rectPoly);
    let shName = '', shFile = '';
    for (const pr of sexprChildren(shNode, 'property')) {
      const pk = String(pr[1] || '');
      const pv = String(pr[2] || '').trim();
      if (pk === 'Sheetname' || pk === 'Sheet name') shName = pv;
      else if (pk === 'Sheetfile' || pk === 'Sheet file') shFile = pv;
    }
    if (shName) drawTexts.push({ x: sx, y: sy + 1.2, text: shName, height: 1.4, angle: 0, color: '#0F172A', align: 0, valign: 0, bold: true });
    if (shFile) drawTexts.push({ x: sx, y: sy - sh - 1.6, text: shFile, height: 1.1, angle: 0, color: '#64748B', align: 0, valign: 0, bold: false });
    const blockPins = [];
    for (const sp of sexprChildren(shNode, 'pin')) {
      const pName = String(sp[1] || '').trim();
      const pAt = sexprChild(sp, 'at');
      if (!pName || !pAt) continue;
      const px = sexprNum(pAt[1]), py = -sexprNum(pAt[2]);
      const fullName = `${localPrefix}${pName}`;
      labels.push({ name: fullName, priority: -1, x: px, y: py });
      drawTexts.push({ x: px + (px > sx + sw * 0.5 ? -0.8 : 0.8), y: py, text: pName, height: 1.1, angle: 0, color: '#7C3AED', align: px > sx + sw * 0.5 ? 2 : 0, valign: 2, bold: false });
      rawHotspots.push({ k: 'n', id: fullName, x0: px - 2, y0: py - 1, x1: px + 2, y1: py + 1 });
      const pinEntry = { name: pName, x: px, y: py, net: '' };
      blockPins.push(pinEntry);
      sheetPinNodes.push({ pinEntry, labelIdx: labels.length - 1 });
    }
    sheetBlocks.push({ sheetName: shName, sheetFile: shFile, pins: blockPins });
  }

  // 3. Labels (local: sheet-path prefixed; global: bare; hierarchical: sheet-scoped or mapped from parent sheet pin)
  for (const tag of ['label', 'global_label', 'hierarchical_label']) {
    for (const lb of sexprChildren(tree, tag)) {
      const rawName = String(lb[1] || '').trim();
      const at = sexprChild(lb, 'at');
      if (!rawName || !at) continue;
      const lx = sexprNum(at[1]), ly = -sexprNum(at[2]), lang = sexprNum(at[3], 0);
      let netName = rawName;
      let priority = 0;
      if (tag === 'label') {
        netName = rawName.startsWith('/') ? rawName : `${localPrefix}${rawName}`;
        priority = 0;
      } else if (tag === 'global_label') {
        netName = rawName;
        priority = 2;
      } else {
        const bareKey = rawName.replace(/^\/+/, '');
        if (hierNetMap && (hierNetMap.has(rawName) || hierNetMap.has(bareKey))) {
          netName = hierNetMap.get(rawName) || hierNetMap.get(bareKey);
          priority = 2;
        } else {
          netName = sheetPath && !rawName.startsWith('/') ? `${localPrefix}${rawName}` : rawName;
          priority = 1;
        }
      }
      const color = tag === 'label' ? '#0369A1' : '#7C3AED';
      drawTexts.push({ x: lx, y: ly + 0.6, text: rawName, height: 1.27, angle: (-lang * Math.PI) / 180, color, align: 0, valign: 0, bold: true });
      const hw = Math.max(2.5, rawName.length * 0.9);
      labels.push({ name: netName, priority, x: lx, y: ly, hs: { x0: lx - 1, y0: ly - 1.2, x1: lx + hw, y1: ly + 2.2 } });
    }
  }

  // 4. Placed symbols (filtering lib_symbols sub-units by placed unit & convert)
  for (const sym of sexprChildren(tree, 'symbol')) {
    const libIdN = sexprChild(sym, 'lib_id');
    const atN = sexprChild(sym, 'at');
    if (!libIdN || !atN) continue;
    const libId = String(libIdN[1] || '');
    const sx = sexprNum(atN[1]), sy = sexprNum(atN[2]), srot = sexprNum(atN[3], 0);
    const mirN = sexprChild(sym, 'mirror');
    const mirAxis = mirN ? String(mirN[1] || '').toLowerCase() : '';
    const unitN = sexprChild(sym, 'unit');
    const convN = sexprChild(sym, 'convert');
    const placedUnit = unitN ? (parseInt(unitN[1], 10) || 1) : 1;
    const placedConvert = convN ? (parseInt(convN[1], 10) || 1) : 1;

    const props = Object.create(null);
    for (const pr of sexprChildren(sym, 'property')) {
      const pk = String(pr[1] || '').trim();
      const pv = String(pr[2] || '').trim();
      if (pk && !isUnsafeKey(pk)) props[pk] = pv;
    }

    let ref = props.Reference || '';
    const instN = sexprChild(sym, 'instances');
    if (instN) {
      for (const proj of sexprChildren(instN, 'project')) {
        for (const pth of sexprChildren(proj, 'path')) {
          const rN = sexprChild(pth, 'reference');
          if (rN && rN[1]) { ref = String(rN[1]).trim(); break; }
        }
      }
    }
    const val = props.Value || '';
    const fp = props.Footprint || '';
    const def = libSymbols.get(libId) || null;
    const isLocalPower = Boolean(def && def.isLocalPower);
    const isPower = Boolean((def && (def.isPower || def.isLocalPower)) || ref.startsWith('#PWR') || ref.startsWith('#FLG'));

    const placedPolys = [];
    const placedTexts = [];
    const placedPins = [];
    if (def) {
      placedPolys.push(...def.shared.polys);
      placedTexts.push(...def.shared.texts);
      placedPins.push(...def.shared.pins);
      for (const sub of def.subs) {
        const unitMatch = sub.unit === 0 || sub.unit === placedUnit;
        const styleMatch = sub.style === 0 || sub.style === placedConvert;
        if (unitMatch && styleMatch) {
          placedPolys.push(...sub.polys);
          placedTexts.push(...sub.texts);
          placedPins.push(...sub.pins);
        }
      }
    }

    const rad = (srot * Math.PI) / 180;
    const cosA = Math.cos(rad), sinA = Math.sin(rad);
    const xformLibPt = (lx, ly) => {
      let mx = lx, my = ly;
      if (mirAxis === 'x') my = -my;
      else if (mirAxis === 'y') mx = -mx;
      const rx = mx * cosA - my * sinA;
      const ry = mx * sinA + my * cosA;
      return [roundNum(sx + rx, 4), roundNum(-sy + ry, 4)];
    };

    let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
    const expandComp = (x, y) => {
      if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
      if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
    };

    for (const pl of placedPolys) {
      const wpts = pl.pts.map(([lx, ly]) => {
        const pt = xformLibPt(lx, ly);
        expandComp(pt[0], pt[1]);
        return pt;
      });
      const outPoly = {
        pts: wpts,
        closed: pl.closed,
        filled: pl.filled,
        color: isPower ? '#7C3AED' : '#1E293B',
        width: pl.width || 0.25,
      };
      if (pl.fillColor) { outPoly.fill = pl.fillColor; outPoly.fillAlpha = 0.45; }
      drawPolys.push(outPoly);
    }
    for (const tx of placedTexts) {
      const [wx, wy] = xformLibPt(tx.x, tx.y);
      drawTexts.push({
        x: wx,
        y: wy,
        text: tx.text,
        height: tx.eff.sizeY,
        angle: 0,
        color: '#475569',
        align: 1,
        valign: 2,
        bold: tx.eff.bold,
      });
    }

    if (isPower) {
      const rawPNet = val || libId.split(':').pop() || '';
      if (rawPNet) {
        const pNet = isLocalPower && !rawPNet.startsWith('/') ? `${localPrefix}${rawPNet}` : rawPNet;
        const anchor = placedPins.length ? xformLibPt(placedPins[0].x, placedPins[0].y) : [sx, -sy];
        labels.push({ name: pNet, priority: isLocalPower ? 0 : 3, x: anchor[0], y: anchor[1] });
        drawTexts.push({ x: sx, y: -sy + 1.5, text: rawPNet, height: 1.27, angle: 0, color: '#7C3AED', align: 1, valign: 0, bold: true });
        rawHotspots.push({ k: 'n', id: pNet, x0: sx - 2.5, y0: -sy - 2.0, x1: sx + 2.5, y1: -sy + 2.5 });
      }
      continue;
    }

    if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;

    for (const pn of placedPins) {
      const [px, py] = xformLibPt(pn.x, pn.y);
      const [bx, by] = xformLibPt(pn.bx, pn.by);
      expandComp(px, py);
      expandComp(bx, by);
      drawPolys.push({ pts: [[px, py], [bx, by]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
      pins.push({ ref, pin: pn.number || pn.name || '1', port: pn.name && pn.name !== '~' ? pn.name : '', x: px, y: py, bx, by, net: '' });
      if (pn.number) {
        drawTexts.push({ x: (px + bx) * 0.5, y: (py + by) * 0.5 + 0.4, text: pn.number, height: 0.9, angle: 0, color: '#64748B', align: 1, valign: 0, bold: false });
      }
    }

    if (!Number.isFinite(cMinX)) {
      cMinX = sx - 3; cMaxX = sx + 3; cMinY = -sy - 3; cMaxY = -sy + 3;
      drawPolys.push({ pts: [[cMinX, cMinY], [cMaxX, cMinY], [cMaxX, cMaxY], [cMinX, cMaxY]], closed: true, filled: true, color: '#1E293B', width: 0.25 });
    }
    drawTexts.push({ x: sx, y: cMaxY + 1.2, text: ref, height: 1.4, angle: 0, color: '#0F172A', align: 1, valign: 0, bold: true });
    if (val) {
      drawTexts.push({ x: sx, y: cMinY - 1.8, text: val, height: 1.1, angle: 0, color: '#475569', align: 1, valign: 0, bold: false });
    }
    rawHotspots.push({ k: 'c', id: ref, x0: cMinX - 0.8, y0: cMinY - 0.8, x1: cMaxX + 0.8, y1: cMaxY + 0.8 });

    const fpSplit = splitFootprintLib(fp);
    if (!Object.prototype.hasOwnProperty.call(schParts, ref)) {
      schParts[ref] = {
        value: val,
        package: fpSplit.pkg || fp,
        mpn: props.MPN || props.mpn || props['Part Number'] || '',
        desc: props.Description || props.ki_description || '',
        library: fpSplit.library || (libId.includes(':') ? libId.split(':')[0] : ''),
        cell: fpSplit.cell || (libId.includes(':') ? libId.split(':')[1] : libId),
        edif_pins: [],
      };
    }
  }

  // Render sheet border + title block if paper or title metadata exists
  const paperDims = kicadPaperDims(tree);
  if (paperDims) {
    const [pw, ph] = paperDims;
    drawPolys.unshift({ pts: [[0, -ph], [pw, -ph], [pw, 0], [0, 0]], closed: true, filled: false, color: '#94A3B8', width: 0.3 });
    drawKicadTitleBlock(tbMeta, pw, ph, drawPolys, drawTexts);
  } else if (tbMeta.title || tbMeta.rev || tbMeta.company || tbMeta.date) {
    drawKicadTitleBlock(tbMeta, 297, 210, drawPolys, drawTexts);
  }

  // 5. Solve connectivity across wires, explicit junctions, priority labels, power symbols, and pins
  const { wireNetNames, labelNetNames, pinNetNames } = solveKicadSchematicConnectivity(wireSegs, labels, pins, noConnectPts, 0.2, junctions);
  for (let si = 0; si < sheetPinNodes.length; si++) {
    const spn = sheetPinNodes[si];
    spn.pinEntry.net = labelNetNames[spn.labelIdx] || labels[spn.labelIdx]?.name || spn.pinEntry.name;
  }
  for (let li = 0; li < labels.length; li++) {
    const lb = labels[li];
    if (!lb.hs) continue;
    const resolved = labelNetNames[li] || lb.name;
    if (resolved && !isUnsafeKey(resolved)) {
      rawHotspots.push({ k: 'n', id: resolved, x0: lb.hs.x0, y0: lb.hs.y0, x1: lb.hs.x1, y1: lb.hs.y1 });
    }
  }
  const rawWires = new Map();
  for (let i = 0; i < wireSegs.length; i++) {
    const net = wireNetNames[i];
    if (!net || isUnsafeKey(net)) continue;
    if (!rawWires.has(net)) rawWires.set(net, []);
    const w = wireSegs[i];
    rawWires.get(net).push([w.x1, w.y1, w.x2, w.y2]);
  }

  const schNetPins = Object.create(null);
  const netPinSets = new Map();
  for (let i = 0; i < pins.length; i++) {
    const net = pinNetNames[i] || '';
    pins[i].net = net;
    if (Object.prototype.hasOwnProperty.call(schParts, pins[i].ref)) {
      schParts[pins[i].ref].edif_pins.push({ pin: pins[i].pin, port: pins[i].port, net });
    }
    if (net && !isUnsafeKey(net)) {
      if (!netPinSets.has(net)) netPinSets.set(net, new Set());
      netPinSets.get(net).add(`${pins[i].ref}.${pins[i].pin}`);
    }
  }
  for (const [net, set] of netPinSets.entries()) {
    schNetPins[net] = Array.from(set).sort();
  }

  return {
    sheet: { title: sheetTitle, drawPolys, drawTexts, rawHotspots, rawWires, rawPins: pins },
    schParts,
    schNetPins,
    sheetBlocks,
  };
}

function parseKicadSchText(text, fileName, opts = {}) {
  const parsed = parseKicadSchSheetInternal(text, fileName, opts);
  return buildVectorSchematicResult(fileName, [parsed.sheet], parsed.schParts, parsed.schNetPins);
}

function parseKicadSchBundle(entries, bundleName, opts = {}) {
  const list = Array.isArray(entries) ? entries.filter((e) => e && typeof e.text === 'string') : [];
  if (!list.length) throw new Error(`Empty KiCad schematic bundle "${bundleName}".`);
  if (list.length === 1) return parseKicadSchText(list[0].text, list[0].name || bundleName, opts);

  const normBase = (p) => String(p || '').replace(/\\/g, '/').split('/').pop().toLowerCase();
  const byBase = new Map();
  for (let i = 0; i < list.length; i++) {
    const key = normBase(list[i].path || list[i].name);
    if (key && !byBase.has(key)) byBase.set(key, i);
  }

  const referencedIndices = new Set();
  const parsedCache = new Map();
  for (let i = 0; i < list.length; i++) {
    const pre = parseKicadSchSheetInternal(list[i].text, list[i].name || `sheet_${i + 1}.kicad_sch`, opts);
    parsedCache.set(i, pre);
    for (const blk of pre.sheetBlocks) {
      const targetIdx = byBase.get(normBase(blk.sheetFile));
      if (targetIdx !== undefined && targetIdx !== i) referencedIndices.add(targetIdx);
    }
  }

  const rootIndices = [];
  for (let i = 0; i < list.length; i++) {
    if (!referencedIndices.has(i)) rootIndices.push(i);
  }
  if (!rootIndices.length) rootIndices.push(0);

  const sheetsOut = [];
  const mergedParts = Object.create(null);
  const netPinSets = new Map();
  const visited = new Set();

  const visitSheet = (idx, sheetPath = '', hierNetMap = null) => {
    if (visited.has(idx)) return;
    visited.add(idx);
    const hasOverride = Boolean(sheetPath) || Boolean(hierNetMap && hierNetMap.size);
    const parsed = hasOverride
      ? parseKicadSchSheetInternal(list[idx].text, list[idx].name || `sheet_${idx + 1}.kicad_sch`, { ...opts, sheetPath, hierNetMap })
      : parsedCache.get(idx);
    if (!parsed) return;
    sheetsOut.push(parsed.sheet);
    mergeSchematicPartsAndNets(mergedParts, netPinSets, parsed.schParts, parsed.schNetPins);
    for (const blk of parsed.sheetBlocks || []) {
      const targetIdx = byBase.get(normBase(blk.sheetFile));
      if (targetIdx !== undefined && !visited.has(targetIdx)) {
        const childMap = new Map();
        for (const bp of blk.pins || []) if (bp.name && bp.net) childMap.set(bp.name, bp.net);
        const childPath = sheetPath ? `${sheetPath}/${blk.sheetName}` : (blk.sheetName || '');
        visitSheet(targetIdx, childPath, childMap);
      }
    }
  };

  for (const rIdx of rootIndices) visitSheet(rIdx, '', null);
  for (let i = 0; i < list.length; i++) if (!visited.has(i)) visitSheet(i, '', null);

  return buildVectorSchematicResult(bundleName, sheetsOut, mergedParts, finalizeMergedNetPins(netPinSets));
}

// ── Adapter 2: KiCad PCB (.kicad_pcb) ───────────────────────────────────────

function parseKicadPcbText(text, fileName) {
  const tree = parseKicadSexprEscapeSafe(String(text || '').replace(/^\uFEFF/, ''));
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'kicad_pcb') {
    throw new Error(`Invalid KiCad PCB "${fileName}": expected (kicad_pcb ...) root.`);
  }

  // 1. Unified net registry (KiCad 6–9 net table + KiCad 10 inline nets)
  const netReg = createNetRegistry();
  const kicadNetIdToName = new Map();
  for (const nNode of sexprChildren(tree, 'net')) {
    const id = parseInt(nNode[1], 10);
    const name = String(nNode[2] || '').trim();
    if (!Number.isNaN(id)) {
      kicadNetIdToName.set(id, name);
      if (name) netReg.getOrAdd(name);
    }
  }
  const resolveKicadNetName = (netNode, netNameNode = null) => {
    if (netNode) {
      if (netNode.length >= 3) {
        const nm = String(netNode[2] || '').trim();
        if (nm) return nm;
      }
      const tok = String(netNode[1] ?? '').trim();
      if (tok) {
        if (kicadNetIdToName.size > 0 && /^\d+$/.test(tok)) {
          const id = parseInt(tok, 10);
          if (kicadNetIdToName.has(id)) return kicadNetIdToName.get(id);
          return '';
        }
        return tok;
      }
    }
    if (netNameNode && netNameNode[1]) return String(netNameNode[1] || '').trim();
    return '';
  };
  const resolveKicadNetIdx = (netNode, netNameNode = null) => {
    const rawName = resolveKicadNetName(netNode, netNameNode);
    return rawName ? netReg.getOrAdd(rawName) : 0;
  };

  // 2. Ordered copper layer table (stackup order: F.Cu/Top first, B.Cu/Bottom last, inner in declaration order)
  const copperEntries = [];
  const layersNode = sexprChild(tree, 'layers');
  if (layersNode) {
    for (let i = 1; i < layersNode.length; i++) {
      const l = layersNode[i];
      if (!Array.isArray(l) || l.length < 3) continue;
      const lId = parseInt(l[0], 10);
      const lName = String(l[1] || '');
      const lType = String(l[2] || '').toLowerCase();
      if (lType === 'signal' || lType === 'power' || lType === 'mixed' || /\.cu$/i.test(lName)) {
        copperEntries.push({ id: Number.isNaN(lId) ? 500 + i : lId, order: i, name: lName });
      }
    }
  }
  if (!copperEntries.length) {
    copperEntries.push({ id: 0, order: 0, name: 'F.Cu' }, { id: 31, order: 1, name: 'B.Cu' });
  }
  const isTopCopperName = (nm) => /^(f\.cu|top|l1|1)$/i.test(String(nm || ''));
  const isBotCopperName = (nm) => /^(b\.cu|bottom)$/i.test(String(nm || ''));
  const hasNamedBot = copperEntries.some((e) => isBotCopperName(e.name));
  copperEntries.sort((a, b) => {
    const aTop = isTopCopperName(a.name) ? 0 : 1;
    const bTop = isTopCopperName(b.name) ? 0 : 1;
    if (aTop !== bTop) return aTop - bTop;
    const aBot = (isBotCopperName(a.name) || (!hasNamedBot && a.id === 31)) ? 1 : 0;
    const bBot = (isBotCopperName(b.name) || (!hasNamedBot && b.id === 31)) ? 1 : 0;
    if (aBot !== bBot) return aBot - bBot;
    return a.order - b.order;
  });
  const copperOrder = copperEntries.map((e) => e.name);
  const copperLayerNames = new Set(copperOrder);
  const topCopperName = copperOrder[0] || 'F.Cu';
  const botCopperName = copperOrder.length >= 2 ? copperOrder[copperOrder.length - 1] : topCopperName;

  const routeLayers = new Map();
  const getCopperBucket = (name) => {
    const key = String(name || topCopperName);
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const extraLayerMap = new Map();
  const KICAD_EXTRA_META = {
    'f.mask': ['F.Mask', 'SOLDER_MASK', 'solder_mask', 'top', '#10B981'],
    'b.mask': ['B.Mask', 'SOLDER_MASK', 'solder_mask', 'bot', '#059669'],
    'f.paste': ['F.Paste', 'SOLDER_PASTE', 'solder_paste', 'top', '#CBD5E1'],
    'b.paste': ['B.Paste', 'SOLDER_PASTE', 'solder_paste', 'bot', '#94A3B8'],
    'f.fab': ['F.Fab', 'DOCUMENT', 'document', 'top', '#60A5FA'],
    'b.fab': ['B.Fab', 'DOCUMENT', 'document', 'bot', '#818CF8'],
    'f.crtyd': ['F.CrtYd', 'DOCUMENT', 'document', 'top', '#F472B6'],
    'b.crtyd': ['B.CrtYd', 'DOCUMENT', 'document', 'bot', '#22D3EE'],
    'f.adhes': ['F.Adhes', 'DOCUMENT', 'document', 'top', '#F59E0B'],
    'b.adhes': ['B.Adhes', 'DOCUMENT', 'document', 'bot', '#D97706'],
    'dwgs.user': ['Dwgs.User', 'DOCUMENT', 'document', 'both', '#94A3B8'],
    'cmts.user': ['Cmts.User', 'DOCUMENT', 'document', 'both', '#38BDF8'],
    'eco1.user': ['Eco1.User', 'DOCUMENT', 'document', 'both', '#A78BFA'],
    'eco2.user': ['Eco2.User', 'DOCUMENT', 'document', 'both', '#FBBF24'],
    margin: ['Margin', 'DOCUMENT', 'document', 'both', '#FB7185'],
  };
  const getExtraBucket = (r) => {
    const k = String(r || '').toLowerCase();
    const m = KICAD_EXTRA_META[k];
    if (!m) return null;
    if (!extraLayerMap.has(k)) {
      extraLayerMap.set(k, { name: m[0], label: m[0], type: m[1], group: m[2], side: m[3], color: m[4], pads: [], lines: [], arcs: [], polys: [] });
    }
    return extraLayerMap.get(k);
  };
  const drillPlatedPads = [];
  const drillNonPlatedPads = [];
  const boardRawLines = [];

  const isEdgeLayer = (l) => /^edge\.cuts$/i.test(String(l || ''));
  const isSilkTop = (l) => /^f\.silk/i.test(String(l || ''));
  const isSilkBot = (l) => /^b\.silk/i.test(String(l || ''));
  const isCopperLayer = (l) => copperLayerNames.has(l) || /\.cu$/i.test(String(l || ''));

  const pushGraphicSeg = (layer, x1, y1, x2, y2, w) => {
    if (isEdgeLayer(layer)) {
      boardRawLines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2)]);
    } else if (isSilkTop(layer)) {
      silkTop.lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), roundNum(w || 0.12), 0]);
    } else if (isSilkBot(layer)) {
      silkBot.lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), roundNum(w || 0.12), 0]);
    } else if (isCopperLayer(layer)) {
      getCopperBucket(layer).lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), roundNum(w || 0.2), 0]);
    } else {
      const ex = getExtraBucket(layer);
      if (ex) ex.lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), roundNum(w || 0.12), 0]);
    }
  };
  const pushGraphicPoly = (layer, pts, filled) => {
    if (!pts || pts.length < 3) return;
    if (filled && !isEdgeLayer(layer)) {
      const polyObj = { n: 0, c: [{ i: 1, pts: pts.map(([x, y]) => [roundNum(x), roundNum(y)]) }] };
      if (isSilkTop(layer)) { silkTop.polys.push(polyObj); return; }
      if (isSilkBot(layer)) { silkBot.polys.push(polyObj); return; }
      if (isCopperLayer(layer)) { getCopperBucket(layer).polys.push(polyObj); return; }
      const ex = getExtraBucket(layer);
      if (ex) { ex.polys.push(polyObj); return; }
    }
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      pushGraphicSeg(layer, a[0], a[1], b[0], b[1], 0.12);
    }
  };
  const emitStrokeTextOnLayer = (rawTxt, x, y, angleDeg, lyr, eff) => {
    if (!rawTxt || !lyr) return;
    const segs = renderStrokeTextSegments(rawTxt, x, y, {
      sizeX: eff.sizeX,
      sizeY: eff.sizeY,
      thickness: eff.thickness,
      angleDeg,
      mirror: eff.mirror,
      italic: eff.italic,
      hAlign: eff.hAlign,
      vAlign: eff.vAlign,
      netIdx: 0,
    });
    for (let i = 0; i < segs.length; i++) {
      const s = segs[i];
      pushGraphicSeg(lyr, s[0], s[1], s[2], s[3], s[4]);
    }
  };

  // Board-level graphics (gr_line, gr_arc, gr_rect, gr_circle, gr_poly, gr_text)
  for (const gl of sexprChildren(tree, 'gr_line')) {
    const st = sexprChild(gl, 'start'), en = sexprChild(gl, 'end'), lyr = sexprChild(gl, 'layer');
    if (st && en && lyr) {
      pushGraphicSeg(lyr[1], sexprNum(st[1]), -sexprNum(st[2]), sexprNum(en[1]), -sexprNum(en[2]), kicadStrokeWidth(gl, 0.12));
    }
  }
  for (const ga of sexprChildren(tree, 'gr_arc')) {
    const st = sexprChild(ga, 'start'), mid = sexprChild(ga, 'mid'), en = sexprChild(ga, 'end');
    const ang = sexprChild(ga, 'angle'), lyr = sexprChild(ga, 'layer');
    if (!st || !en || !lyr) continue;
    const w = kicadStrokeWidth(ga, 0.12);
    let pts = [];
    if (mid) {
      pts = kicadSampleArc3Pts(sexprNum(st[1]), -sexprNum(st[2]), sexprNum(mid[1]), -sexprNum(mid[2]), sexprNum(en[1]), -sexprNum(en[2]));
    } else if (ang) {
      // KiCad 4/5: (start cx cy) (end x1 y1) (angle deg); Y-flip negates angle
      pts = kicadSampleArcCenterAngle(sexprNum(st[1]), -sexprNum(st[2]), sexprNum(en[1]), -sexprNum(en[2]), (-sexprNum(ang[1]) * Math.PI) / 180);
    }
    for (let i = 0; i < pts.length - 1; i++) {
      pushGraphicSeg(lyr[1], pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w);
    }
  }
  for (const gr of sexprChildren(tree, 'gr_rect')) {
    const st = sexprChild(gr, 'start'), en = sexprChild(gr, 'end'), lyr = sexprChild(gr, 'layer');
    const fillN = sexprChild(gr, 'fill');
    const filled = fillN && String(fillN[1] || '').toLowerCase() !== 'none' && String(fillN[1] || '').toLowerCase() !== 'no';
    if (st && en && lyr) {
      const x1 = sexprNum(st[1]), y1 = -sexprNum(st[2]), x2 = sexprNum(en[1]), y2 = -sexprNum(en[2]);
      pushGraphicPoly(lyr[1], [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], filled);
    }
  }
  for (const gp of sexprChildren(tree, 'gr_poly')) {
    const ptsN = sexprChild(gp, 'pts'), lyr = sexprChild(gp, 'layer');
    const fillN = sexprChild(gp, 'fill');
    const filled = fillN && String(fillN[1] || '').toLowerCase() !== 'none' && String(fillN[1] || '').toLowerCase() !== 'no';
    if (!ptsN || !lyr) continue;
    const xys = sexprChildren(ptsN, 'xy').map((xy) => [sexprNum(xy[1]), -sexprNum(xy[2])]);
    pushGraphicPoly(lyr[1], xys, filled);
  }
  for (const gc of sexprChildren(tree, 'gr_circle')) {
    const ct = sexprChild(gc, 'center'), en = sexprChild(gc, 'end'), lyr = sexprChild(gc, 'layer');
    if (ct && en && lyr) {
      const cx = sexprNum(ct[1]), cy = -sexprNum(ct[2]);
      const r = Math.hypot(sexprNum(en[1]) - cx, -sexprNum(en[2]) - cy);
      const pts = makeCirclePts(cx, cy, r, 24);
      const w = kicadStrokeWidth(gc, 0.12);
      for (let i = 0; i < pts.length - 1; i++) {
        pushGraphicSeg(lyr[1], pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w);
      }
    }
  }
  for (const gt of sexprChildren(tree, 'gr_text')) {
    if (kicadIsHidden(gt)) continue;
    const at = sexprChild(gt, 'at'), lyr = sexprChild(gt, 'layer');
    if (!at || !lyr) continue;
    const txt = unescapeKicadText(gt[1] || '');
    if (!txt) continue;
    emitStrokeTextOnLayer(txt, sexprNum(at[1]), -sexprNum(at[2]), sexprNum(at[3], 0), String(lyr[1]), parseKicadTextEffects(gt, 1.0));
  }

  // Copper segments (traces)
  for (const seg of sexprChildren(tree, 'segment')) {
    const st = sexprChild(seg, 'start'), en = sexprChild(seg, 'end');
    const wN = sexprChild(seg, 'width'), lyr = sexprChild(seg, 'layer'), netN = sexprChild(seg, 'net');
    if (!st || !en || !lyr) continue;
    const netIdx = resolveKicadNetIdx(netN);
    getCopperBucket(lyr[1]).lines.push([
      roundNum(sexprNum(st[1])),
      roundNum(-sexprNum(st[2])),
      roundNum(sexprNum(en[1])),
      roundNum(-sexprNum(en[2])),
      roundNum(wN ? sexprNum(wN[1], 0.25) : 0.25),
      netIdx,
    ]);
  }

  // Copper arcs (smooth 3-point sampling)
  for (const arc of sexprChildren(tree, 'arc')) {
    const st = sexprChild(arc, 'start'), mid = sexprChild(arc, 'mid'), en = sexprChild(arc, 'end');
    const wN = sexprChild(arc, 'width'), lyr = sexprChild(arc, 'layer'), netN = sexprChild(arc, 'net');
    if (!st || !mid || !en || !lyr) continue;
    const netIdx = resolveKicadNetIdx(netN);
    const w = roundNum(wN ? sexprNum(wN[1], 0.25) : 0.25);
    const pts = kicadSampleArc3Pts(
      sexprNum(st[1]), -sexprNum(st[2]),
      sexprNum(mid[1]), -sexprNum(mid[2]),
      sexprNum(en[1]), -sexprNum(en[2])
    );
    const b = getCopperBucket(lyr[1]);
    for (let i = 0; i < pts.length - 1; i++) {
      b.lines.push([roundNum(pts[i][0]), roundNum(pts[i][1]), roundNum(pts[i + 1][0]), roundNum(pts[i + 1][1]), w, netIdx]);
    }
  }

  // Vias (span propagation across ordered copper layers + DRILL_PLATED)
  for (const via of sexprChildren(tree, 'via')) {
    const at = sexprChild(via, 'at'), sz = sexprChild(via, 'size'), dr = sexprChild(via, 'drill');
    const lyrs = sexprChild(via, 'layers'), netN = sexprChild(via, 'net');
    if (!at) continue;
    const vx = roundNum(sexprNum(at[1])), vy = roundNum(-sexprNum(at[2]));
    const d = roundNum(sz ? sexprNum(sz[1], 0.6) : 0.6);
    const drill = roundNum(dr ? sexprNum(dr[1], 0.3) : 0.3);
    const netIdx = resolveKicadNetIdx(netN);
    const rawLyrs = lyrs && lyrs.length > 1 ? lyrs.slice(1).map(String) : [topCopperName, botCopperName];
    const targetSet = new Set();
    if (rawLyrs.length === 2) {
      const i0 = copperOrder.indexOf(rawLyrs[0]);
      const i1 = copperOrder.indexOf(rawLyrs[1]);
      if (i0 >= 0 && i1 >= 0) {
        const lo = Math.min(i0, i1), hi = Math.max(i0, i1);
        for (let k = lo; k <= hi; k++) targetSet.add(copperOrder[k]);
      }
    }
    if (!targetSet.size) {
      for (const tl of rawLyrs) {
        if (tl === '*.Cu') {
          for (const ck of copperOrder) targetSet.add(ck);
        } else if (isCopperLayer(tl)) {
          targetSet.add(tl);
        }
      }
    }
    for (const tl of targetSet) {
      getCopperBucket(tl).pads.push([vx, vy, 0, d, d, 0, netIdx, 1]);
    }
    if (drill > 0) drillPlatedPads.push([vx, vy, 0, drill, drill, 0, netIdx, 1]);
  }

  const expandKicadZoneLayers = (rawList) => {
    const out = [];
    for (const tl of rawList) {
      const s = String(tl || '');
      const items = s === '*.Cu'
        ? copperOrder
        : /^f&b\.cu$/i.test(s)
          ? [topCopperName, botCopperName]
          : isCopperLayer(s) ? [s] : [];
      for (const ck of items) if (ck && !out.includes(ck)) out.push(ck);
    }
    return out;
  };

  // Zones (skip keepouts, prefer filled_polygon over polygon, multi-layer via (layers ...) or per-filled_polygon (layer ...))
  for (const zn of sexprChildren(tree, 'zone')) {
    if (sexprChild(zn, 'keepout')) continue;
    const lyr = sexprChild(zn, 'layer');
    const lyrs = sexprChild(zn, 'layers');
    const rawZoneLyrs = [
      ...(lyr && lyr[1] ? [lyr[1]] : []),
      ...(lyrs && lyrs.length > 1 ? lyrs.slice(1) : []),
    ];
    const zoneLayers = expandKicadZoneLayers(rawZoneLyrs);
    const netN = sexprChild(zn, 'net');
    const netNameN = sexprChild(zn, 'net_name');
    const netIdx = resolveKicadNetIdx(netN, netNameN);
    const filledPolys = sexprChildren(zn, 'filled_polygon');
    const polyNodes = filledPolys.length ? filledPolys : sexprChildren(zn, 'polygon');
    for (const pn of polyNodes) {
      const pnLyr = sexprChild(pn, 'layer');
      const targetLayers = pnLyr && pnLyr[1] ? expandKicadZoneLayers([pnLyr[1]]) : zoneLayers;
      if (!targetLayers.length) continue;
      const ptsN = sexprChild(pn, 'pts');
      if (!ptsN) continue;
      const pts = sexprChildren(ptsN, 'xy').map((xy) => [roundNum(sexprNum(xy[1])), roundNum(-sexprNum(xy[2]))]);
      if (pts.length >= 3) {
        for (const tl of targetLayers) {
          getCopperBucket(tl).polys.push({ n: netIdx, c: [{ i: 1, pts }] });
        }
      }
    }
  }

  // Footprints (KiCad 6-10) and Modules (KiCad 4/5)
  const components = [];
  const odbBom = Object.create(null);
  const fpNodes = [...sexprChildren(tree, 'footprint'), ...sexprChildren(tree, 'module')];
  for (const fp of fpNodes) {
    const fpNameRaw = String(fp[1] || '');
    const lyrN = sexprChild(fp, 'layer');
    const atN = sexprChild(fp, 'at');
    if (!atN) continue;
    const fx = sexprNum(atN[1]), fy = -sexprNum(atN[2]), frot = sexprNum(atN[3], 0);
    const lyrStr = lyrN ? String(lyrN[1] || '') : '';
    const side = (botCopperName !== topCopperName && lyrStr === botCopperName) || /^(b\.|bot)/i.test(lyrStr) ? 'bot' : 'top';

    const fpProps = Object.create(null);
    let refdes = '';
    let value = '';
    for (const pr of sexprChildren(fp, 'property')) {
      const k = String(pr[1] || '').trim();
      const v = String(pr[2] || '').trim();
      if (k && !isUnsafeKey(k)) {
        fpProps[k] = v;
        fpProps[k.toUpperCase()] = v;
      }
      if (k === 'Reference' && !refdes) refdes = v;
      else if (k === 'Value' && !value) value = v;
    }
    for (const ft of sexprChildren(fp, 'fp_text')) {
      const k = String(ft[1] || '').toLowerCase();
      const v = String(ft[2] || '').trim();
      if (k === 'reference' && !refdes) refdes = v;
      else if (k === 'value' && !value) value = v;
    }
    if (!refdes || isUnsafeKey(refdes)) continue;
    const pkgName = fpNameRaw.replace(/^[^:]+:/, '');
    fpProps.REFERENCE = fpProps.REFERENCE || refdes;
    fpProps.VALUE = fpProps.VALUE || value;
    fpProps.FOOTPRINT = fpProps.FOOTPRINT || pkgName;
    fpProps.LAYER = lyrStr || (side === 'bot' ? botCopperName : topCopperName);

    const rad = (frot * Math.PI) / 180;
    const cosA = Math.cos(rad), sinA = Math.sin(rad);
    const xformFp = (lx, ly) => {
      const uy = -ly;
      return [roundNum(fx + lx * cosA - uy * sinA), roundNum(fy + lx * sinA + uy * cosA)];
    };

    let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
    const expandComp = (x, y) => {
      if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
      if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
    };

    const defSilkLyr = side === 'bot' ? 'B.SilkS' : 'F.SilkS';
    for (const fl of sexprChildren(fp, 'fp_line')) {
      const st = sexprChild(fl, 'start'), en = sexprChild(fl, 'end'), flLyr = sexprChild(fl, 'layer');
      if (!st || !en) continue;
      const [x1, y1] = xformFp(sexprNum(st[1]), sexprNum(st[2]));
      const [x2, y2] = xformFp(sexprNum(en[1]), sexprNum(en[2]));
      expandComp(x1, y1); expandComp(x2, y2);
      pushGraphicSeg(flLyr ? String(flLyr[1]) : defSilkLyr, x1, y1, x2, y2, kicadStrokeWidth(fl, 0.12));
    }
    for (const fr of sexprChildren(fp, 'fp_rect')) {
      const st = sexprChild(fr, 'start'), en = sexprChild(fr, 'end'), frLyr = sexprChild(fr, 'layer');
      const fillN = sexprChild(fr, 'fill');
      const filled = fillN && String(fillN[1] || '').toLowerCase() !== 'none' && String(fillN[1] || '').toLowerCase() !== 'no';
      if (!st || !en) continue;
      const lx1 = sexprNum(st[1]), ly1 = sexprNum(st[2]), lx2 = sexprNum(en[1]), ly2 = sexprNum(en[2]);
      const pts = [xformFp(lx1, ly1), xformFp(lx2, ly1), xformFp(lx2, ly2), xformFp(lx1, ly2)];
      for (const pt of pts) expandComp(pt[0], pt[1]);
      pushGraphicPoly(frLyr ? String(frLyr[1]) : defSilkLyr, pts, filled);
    }
    for (const fc of sexprChildren(fp, 'fp_circle')) {
      const ct = sexprChild(fc, 'center'), en = sexprChild(fc, 'end'), fcLyr = sexprChild(fc, 'layer');
      if (!ct || !en) continue;
      const [cx, cy] = xformFp(sexprNum(ct[1]), sexprNum(ct[2]));
      const [ex, ey] = xformFp(sexprNum(en[1]), sexprNum(en[2]));
      const r = Math.hypot(ex - cx, ey - cy);
      const pts = makeCirclePts(cx, cy, r, 20);
      expandComp(cx - r, cy - r); expandComp(cx + r, cy + r);
      const targetLyr = fcLyr ? String(fcLyr[1]) : defSilkLyr;
      const w = kicadStrokeWidth(fc, 0.12);
      for (let i = 0; i < pts.length - 1; i++) {
        pushGraphicSeg(targetLyr, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w);
      }
    }
    for (const fa of sexprChildren(fp, 'fp_arc')) {
      const st = sexprChild(fa, 'start'), mid = sexprChild(fa, 'mid'), en = sexprChild(fa, 'end');
      const ang = sexprChild(fa, 'angle'), faLyr = sexprChild(fa, 'layer');
      if (!st || !en) continue;
      const targetLyr = faLyr ? String(faLyr[1]) : defSilkLyr;
      const w = kicadStrokeWidth(fa, 0.12);
      let pts = [];
      if (mid) {
        const [x1, y1] = xformFp(sexprNum(st[1]), sexprNum(st[2]));
        const [xm, ym] = xformFp(sexprNum(mid[1]), sexprNum(mid[2]));
        const [x2, y2] = xformFp(sexprNum(en[1]), sexprNum(en[2]));
        pts = kicadSampleArc3Pts(x1, y1, xm, ym, x2, y2);
      } else if (ang) {
        const [cx, cy] = xformFp(sexprNum(st[1]), sexprNum(st[2]));
        const [x1, y1] = xformFp(sexprNum(en[1]), sexprNum(en[2]));
        pts = kicadSampleArcCenterAngle(cx, cy, x1, y1, (-sexprNum(ang[1]) * Math.PI) / 180);
      }
      for (let i = 0; i < pts.length - 1; i++) {
        expandComp(pts[i][0], pts[i][1]);
        pushGraphicSeg(targetLyr, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w);
      }
    }
    for (const fpy of sexprChildren(fp, 'fp_poly')) {
      const ptsN = sexprChild(fpy, 'pts'), fpLyr = sexprChild(fpy, 'layer');
      const fillN = sexprChild(fpy, 'fill');
      const filled = fillN && String(fillN[1] || '').toLowerCase() !== 'none' && String(fillN[1] || '').toLowerCase() !== 'no';
      if (!ptsN) continue;
      const pts = sexprChildren(ptsN, 'xy').map((xy) => xformFp(sexprNum(xy[1]), sexprNum(xy[2])));
      for (const pt of pts) expandComp(pt[0], pt[1]);
      pushGraphicPoly(fpLyr ? String(fpLyr[1]) : defSilkLyr, pts, filled);
    }

    // Visible fp_text & KiCad 8-10 visible footprint property text
    for (const ft of sexprChildren(fp, 'fp_text')) {
      if (kicadIsHidden(ft)) continue;
      const at = sexprChild(ft, 'at'), ftLyr = sexprChild(ft, 'layer');
      if (!at) continue;
      const txt = kicadSubstituteTextVars(ft[2] || '', fpProps);
      if (!txt) continue;
      const [wx, wy] = xformFp(sexprNum(at[1]), sexprNum(at[2]));
      const ang = sexprNum(at[3], frot);
      emitStrokeTextOnLayer(txt, wx, wy, ang, ftLyr ? String(ftLyr[1]) : defSilkLyr, parseKicadTextEffects(ft, 1.0));
    }
    for (const pr of sexprChildren(fp, 'property')) {
      if (kicadIsHidden(pr)) continue;
      const at = sexprChild(pr, 'at'), prLyr = sexprChild(pr, 'layer');
      if (!at || !prLyr) continue;
      const txt = kicadSubstituteTextVars(pr[2] || '', fpProps);
      if (!txt) continue;
      const [wx, wy] = xformFp(sexprNum(at[1]), sexprNum(at[2]));
      const ang = sexprNum(at[3], frot);
      emitStrokeTextOnLayer(txt, wx, wy, ang, String(prLyr[1]), parseKicadTextEffects(pr, 1.0));
    }

    const pinsOut = [];
    const compNets = [];
    const defSmdLayer = side === 'bot' ? botCopperName : topCopperName;
    for (const pd of sexprChildren(fp, 'pad')) {
      const pNum = String(pd[1] || '').trim();
      const pType = String(pd[2] || 'smd').toLowerCase();
      const pShape = String(pd[3] || 'rect').toLowerCase();
      const pAt = sexprChild(pd, 'at');
      const pSize = sexprChild(pd, 'size');
      const pDrill = sexprChild(pd, 'drill');
      const pLyrs = sexprChild(pd, 'layers');
      const pNet = sexprChild(pd, 'net');
      if (!pAt) continue;

      const [wx, wy] = xformFp(sexprNum(pAt[1]), sexprNum(pAt[2]));
      const pw = roundNum(pSize ? sexprNum(pSize[1], 0.8) : 0.8);
      const ph = roundNum(pSize ? sexprNum(pSize[2], pw) : pw);
      const padRot = roundNum((-sexprNum(pAt[3], frot) % 360 + 360) % 360, 1);
      const st = pShape === 'circle' ? 0 : pShape === 'oval' || pShape === 'roundrect' ? 2 : 1;
      const netName = resolveKicadNetName(pNet);
      const netIdx = resolveKicadNetIdx(pNet);

      if (pNum) pinsOut.push({ pin: pNum, x: wx, y: wy, net: netName });
      if (netName && !compNets.includes(netName)) compNets.push(netName);

      const padR = Math.max(pw, ph) * 0.5;
      expandComp(wx - padR, wy - padR);
      expandComp(wx + padR, wy + padR);

      const lyrList = pLyrs ? pLyrs.slice(1).map(String) : (pType === 'thru_hole' ? ['*.Cu'] : [defSmdLayer]);
      if (pType !== 'np_thru_hole') {
        const targetCoppers = [];
        for (const tl of lyrList) {
          if (tl === '*.Cu') {
            for (const ck of copperOrder) targetCoppers.push(ck);
          } else if (isCopperLayer(tl)) {
            targetCoppers.push(tl);
          }
        }
        if (!targetCoppers.length) targetCoppers.push(defSmdLayer);
        for (const ck of targetCoppers) {
          getCopperBucket(ck).pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
        }
      }
      for (const tl of lyrList) {
        if (tl === '*.Mask') {
          getExtraBucket('F.Mask')?.pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
          getExtraBucket('B.Mask')?.pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
        } else if (tl === '*.Paste') {
          getExtraBucket('F.Paste')?.pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
          getExtraBucket('B.Paste')?.pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
        } else if (/^[fb]\.(mask|paste)$/i.test(tl)) {
          getExtraBucket(tl)?.pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
        }
      }

      if (pDrill) {
        const targetDrill = pType === 'np_thru_hole' ? drillNonPlatedPads : drillPlatedPads;
        if (String(pDrill[1] || '').toLowerCase() === 'oval') {
          const dx = sexprNum(pDrill[2], 0);
          const dy = sexprNum(pDrill[3], dx);
          if (dx > 0 || dy > 0) {
            targetDrill.push([wx, wy, 2, roundNum(dx), roundNum(dy), padRot, netIdx, 0]);
          }
        } else {
          const dVal = sexprNum(pDrill[1], 0);
          if (dVal > 0) {
            targetDrill.push([wx, wy, 0, roundNum(dVal), roundNum(dVal), 0, netIdx, 0]);
          }
        }
      }
    }

    if (!Number.isFinite(cMinX)) {
      cMinX = fx - 1; cMaxX = fx + 1; cMinY = fy - 1; cMaxY = fy + 1;
    }
    const poly = [
      [roundNum(cMinX), roundNum(cMinY)],
      [roundNum(cMaxX), roundNum(cMinY)],
      [roundNum(cMaxX), roundNum(cMaxY)],
      [roundNum(cMinX), roundNum(cMaxY)],
    ];
    components.push({
      refdes,
      side,
      x: roundNum(fx),
      y: roundNum(fy),
      rot: roundNum((-frot % 360 + 360) % 360, 1),
      pkg: pkgName,
      part: value,
      bbox: [roundNum(cMinX), roundNum(cMinY), roundNum(cMaxX), roundNum(cMaxY)],
      poly,
      pins: pinsOut,
      nets: compNets,
    });
    odbBom[refdes] = {
      mpn: fpProps.MPN || '',
      mfg: fpProps.MANUFACTURER || fpProps.MFG || '',
      value,
      tolerance: fpProps.TOLERANCE || '',
      voltage: fpProps.VOLTAGE || '',
      dielectric: '',
      package: pkgName,
      desc: fpProps.DESCRIPTION || '',
      status: 'POPULATED',
      block: '',
      library: fpNameRaw.includes(':') ? fpNameRaw.split(':')[0] : '',
      cell: pkgName,
      dxdb_lib: '',
      in_bom: false,
      in_odb: true,
      pin_count: pinsOut.length,
    };
  }

  const drillLayers = [];
  if (drillPlatedPads.length) {
    drillLayers.push({
      name: 'DRILL_PLATED',
      label: 'DRILL_PLATED (Plated Drill)',
      type: 'DRILL',
      group: 'drill',
      side: 'both',
      color: DRILL_COLORS[0],
      start_layer: topCopperName,
      end_layer: botCopperName,
      pads: drillPlatedPads,
      lines: [],
      arcs: [],
      polys: [],
    });
  }
  if (drillNonPlatedPads.length) {
    drillLayers.push({
      name: 'DRILL_NON-PLATED',
      label: 'DRILL_NON-PLATED (Non-Plated Drill)',
      type: 'DRILL',
      group: 'drill',
      side: 'both',
      color: DRILL_COLORS[1],
      start_layer: topCopperName,
      end_layer: botCopperName,
      pads: drillNonPlatedPads,
      lines: [],
      arcs: [],
      polys: [],
    });
  }

  const extraLayerOrder = ['f.paste', 'f.mask', 'b.paste', 'b.mask', 'f.fab', 'b.fab', 'f.crtyd', 'b.crtyd', 'f.adhes', 'b.adhes', 'dwgs.user', 'cmts.user', 'eco1.user', 'eco2.user', 'margin'];
  const extraLayers = [...drillLayers, ...extraLayerOrder.map((k) => extraLayerMap.get(k)).filter(Boolean)];

  return finalizeNativePcb(
    fileName,
    'kicad_pcb',
    routeLayers,
    { silkTop, silkBot, extraLayers },
    [],
    boardRawLines,
    [],
    netReg,
    components,
    odbBom
  );
}

// ── Adapter 2b: KiCad Legacy Schematic (.sch, EESchema Version 2–5) ─────────

function parseLegacyKicadSchText(text, fileName, opts = {}) {
  const lines = String(text || '').replace(/^\uFEFF/, '').split(/\r?\n/);
  if (!lines.length || !/^EESchema Schematic File Version\b/i.test(lines[0].trim())) {
    throw new Error(`Invalid legacy KiCad schematic "${fileName}".`);
  }

  const sheetPath = String(opts?.sheetPath || '').replace(/^\/+|\/+$/g, '');
  const localPrefix = sheetPath ? `/${sheetPath}/` : '/';

  // Parse optional companion .lib / -cache.lib files
  const libMap = new Map();
  let libSymbolCount = 0;
  const companionList = Array.isArray(opts?.companionLibTexts) ? opts.companionLibTexts : [];
  for (const item of companionList) {
    const libText = typeof item === 'string' ? item : (item && typeof item.text === 'string' ? item.text : '');
    if (libText) libSymbolCount += parseLegacyKicadLibText(libText, libMap);
  }
  const lookupLibSym = (rawLib) => {
    const s = String(rawLib || '').trim();
    if (!s || !libMap.size) return null;
    const lower = s.toLowerCase();
    if (libMap.has(lower)) return libMap.get(lower);
    const bare = lower.includes(':') ? lower.split(':').slice(1).join(':') : lower;
    if (libMap.has(bare)) return libMap.get(bare);
    if (bare.startsWith('~') && libMap.has(bare.slice(1))) return libMap.get(bare.slice(1));
    return null;
  };

  const M = 0.0254;
  const tx = (v) => roundNum(sexprNum(v) * M);
  const ty = (v) => roundNum(-sexprNum(v) * M);
  const uq = (s) => {
    const t = String(s || '').trim();
    return t.length >= 2 && t[0] === '"' && t[t.length - 1] === '"'
      ? t.slice(1, -1).replace(/\\"/g, '"').replace(/\\\\/g, '\\')
      : t;
  };
  const pf = (l) => {
    const m = l.match(/^F\s+(\d+)\s+"((?:\\.|[^"\\])*)"\s+([HV])\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)/);
    if (!m) return null;
    const flagVal = parseInt(m[7], 16);
    const hidden = Number.isNaN(flagVal) ? m[7].endsWith('1') : (flagVal & 1) !== 0;
    return {
      idx: +m[1],
      text: m[2].replace(/\\"/g, '"').replace(/\\\\/g, '\\'),
      orient: m[3],
      x: tx(m[4]),
      y: ty(m[5]),
      size: Math.max(0.6, sexprNum(m[6], 50) * M),
      hidden,
      halign: m[8],
    };
  };

  let sw = 297, sh = 210, title = '';
  const tbMeta = { title: '', date: '', rev: '', company: '', comments: [] };
  const drawPolys = [];
  const drawTexts = [];
  const rawHotspots = [];
  const wireSegs = [];
  const labels = [];
  const pins = [];
  const noConnectPts = [];
  const schParts = Object.create(null);

  let i = 0;
  while (i < lines.length) {
    const l = lines[i].trim();
    if (!l) { i++; continue; }
    if (l.startsWith('$Descr ')) {
      const p = l.split(/\s+/);
      if (p.length >= 4) {
        const dw = sexprNum(p[2], 11693) * M;
        const dh = sexprNum(p[3], 8268) * M;
        if (dw > 10 && dh > 10) { sw = dw; sh = dh; }
      }
      i++;
      while (i < lines.length && lines[i].trim() !== '$EndDescr') {
        const dl = lines[i].trim();
        const tm = dl.match(/^(Title|Date|Rev|Comp|Comment\d)\s+"((?:\\.|[^"\\])*)"/);
        if (tm && tm[2]) {
          const k = tm[1], v = tm[2].replace(/\\"/g, '"').trim();
          if (k === 'Title') { title = v; tbMeta.title = v; }
          else if (k === 'Date') tbMeta.date = v;
          else if (k === 'Rev') tbMeta.rev = v;
          else if (k === 'Comp') tbMeta.company = v;
          else if (k.startsWith('Comment') && v) tbMeta.comments.push(v);
        }
        i++;
      }
      i++;
      continue;
    }
    if (l.startsWith('Wire Wire Line') || l.startsWith('Wire Notes Line') || l.startsWith('Wire Bus Line') || l.startsWith('Entry Wire Line') || l.startsWith('Entry Bus Line')) {
      const isWire = l.startsWith('Wire Wire Line') || l.startsWith('Entry Wire Line');
      const isBus = l.startsWith('Wire Bus Line') || l.startsWith('Entry Bus Line');
      const c = (lines[i + 1] || '').trim().split(/\s+/);
      if (c.length >= 4) {
        const x1 = tx(c[0]), y1 = ty(c[1]), x2 = tx(c[2]), y2 = ty(c[3]);
        drawPolys.push({ pts: [[x1, y1], [x2, y2]], width: isBus ? 0.55 : isWire ? 0.3 : 0.2, color: isWire ? '#0F766E' : isBus ? '#1D4ED8' : '#64748B', closed: false, filled: false });
        if (isWire) wireSegs.push({ x1, y1, x2, y2 });
      }
      i += 2;
      continue;
    }
    if (l.startsWith('Connection ')) {
      const p = l.split(/\s+/);
      if (p.length >= 4) {
        drawPolys.push({ pts: makeCirclePts(tx(p[2]), ty(p[3]), 0.45, 10), width: 0.1, color: '#0F766E', fill: '#0F766E', closed: true, filled: true });
      }
      i++;
      continue;
    }
    if (l.startsWith('NoConn ')) {
      const p = l.split(/\s+/);
      if (p.length >= 4) {
        const x = tx(p[2]), y = ty(p[3]), s = 0.635;
        noConnectPts.push([x, y]);
        drawPolys.push(
          { pts: [[x - s, y - s], [x + s, y + s]], width: 0.2, color: '#1E40AF', closed: false, filled: false },
          { pts: [[x - s, y + s], [x + s, y - s]], width: 0.2, color: '#1E40AF', closed: false, filled: false }
        );
      }
      i++;
      continue;
    }
    if (l.startsWith('Text ')) {
      const p = l.split(/\s+/);
      const t = p[1] || 'Notes';
      const x = tx(p[2]), y = ty(p[3]);
      const o = +p[4] || 0;
      const isNetLabel = t === 'Label' || t === 'GLabel' || t === 'HLabel';
      const sz = Math.max(isNetLabel ? 1.5 : 1.3, sexprNum(p[5], 50) * M);
      const rt = String(lines[i + 1] || '').replace(/\\n/g, '\n').trim();
      if (rt) {
        const ang = o === 1 ? -Math.PI / 2 : o === 3 ? Math.PI / 2 : 0;
        const align = o === 2 ? 2 : 0;
        const color = t === 'GLabel' ? '#B91C1C' : t === 'HLabel' ? '#7C3AED' : isNetLabel ? '#0369A1' : '#475569';
        drawTexts.push({ text: rt, x, y, height: sz, angle: ang, color, bold: isNetLabel, align, valign: 2 });
        if (isNetLabel && !isUnsafeKey(rt)) {
          let netName = rt;
          let priority = 0;
          if (t === 'Label') {
            netName = rt.startsWith('/') ? rt : `${localPrefix}${rt}`;
            priority = 0;
          } else if (t === 'GLabel') {
            netName = rt;
            priority = 2;
          } else {
            netName = sheetPath && !rt.startsWith('/') ? `${localPrefix}${rt}` : rt;
            priority = 1;
          }
          const ew = Math.max(2, rt.length * sz * 0.65);
          const x0 = o === 2 ? x - ew : x;
          labels.push({ x, y, name: netName, priority, hs: { x0, y0: y - sz * 0.8, x1: x0 + ew, y1: y + sz * 0.8 } });
        }
      }
      i += 2;
      continue;
    }
    if (l === '$Sheet') {
      i++;
      let sx = 0, sy = 0, boxW = 20, boxH = 15, shName = '', shFile = '';
      while (i < lines.length && lines[i].trim() !== '$EndSheet') {
        const sl = lines[i].trim();
        if (sl.startsWith('S ')) {
          const p = sl.split(/\s+/);
          if (p.length >= 5) { sx = tx(p[1]); sy = ty(p[2]); boxW = sexprNum(p[3]) * M; boxH = sexprNum(p[4]) * M; }
        } else if (sl.startsWith('F0 ')) {
          const m = sl.match(/^F0\s+"((?:\\.|[^"\\])*)"/);
          if (m) shName = m[1];
        } else if (sl.startsWith('F1 ')) {
          const m = sl.match(/^F1\s+"((?:\\.|[^"\\])*)"/);
          if (m) shFile = m[1];
        } else if (/^F\d+\s+/.test(sl)) {
          const pm = sl.match(/^F\d+\s+"((?:\\.|[^"\\])*)"\s+\S+\s+(\S+)\s+(-?\d+)\s+(-?\d+)/);
          if (pm && pm[1]) {
            const pName = pm[1].trim();
            const px = tx(pm[3]), py = ty(pm[4]);
            const fullName = `${localPrefix}${pName}`;
            labels.push({ x: px, y: py, name: fullName, priority: 1 });
            drawTexts.push({ x: px + (pm[2] === 'R' ? -0.8 : 0.8), y: py, text: pName, height: 1.1, angle: 0, color: '#7C3AED', align: pm[2] === 'R' ? 2 : 0, valign: 2, bold: false });
            rawHotspots.push({ k: 'n', id: fullName, x0: px - 2, y0: py - 1, x1: px + 2, y1: py + 1 });
          }
        }
        i++;
      }
      i++;
      drawPolys.push({
        pts: [[sx, sy], [sx + boxW, sy], [sx + boxW, sy - boxH], [sx, sy - boxH]],
        width: 0.25, color: '#475569', fill: '#F1F5F9', fillAlpha: 0.55, closed: true, filled: true,
      });
      if (shName) drawTexts.push({ x: sx, y: sy + 1.2, text: shName, height: 1.4, angle: 0, color: '#0F172A', align: 0, valign: 0, bold: true });
      if (shFile) drawTexts.push({ x: sx, y: sy - boxH - 1.5, text: shFile, height: 1.1, angle: 0, color: '#64748B', align: 0, valign: 0, bold: false });
      continue;
    }
    if (l === '$Comp') {
      i++;
      let lib = '', ref = '', arRef = '', val = '', fp = '';
      let cxMil = 0, cyMil = 0, compUnit = 1, compConvert = 1;
      let matA = 1, matB = 0, matC = 0, matD = -1;
      const vf = [];
      while (i < lines.length && lines[i].trim() !== '$EndComp') {
        const cl = lines[i].trim();
        if (cl.startsWith('L ')) {
          const p = cl.split(/\s+/);
          lib = p[1] || '';
          if (p[2]) ref = uq(p[2]);
        } else if (cl.startsWith('U ')) {
          const p = cl.split(/\s+/);
          compUnit = parseInt(p[1], 10) || 1;
          compConvert = parseInt(p[2], 10) || 1;
        } else if (cl.startsWith('P ')) {
          const p = cl.split(/\s+/);
          cxMil = sexprNum(p[1]); cyMil = sexprNum(p[2]);
        } else if (cl.startsWith('AR ')) {
          const rm = cl.match(/Ref="([^"]+)"/);
          if (rm && rm[1] && !rm[1].includes('?')) arRef = rm[1].trim();
        } else if (cl.startsWith('F ')) {
          const f = pf(cl);
          if (f) {
            if (f.idx === 0 && f.text) ref = f.text;
            else if (f.idx === 1) val = f.text;
            else if (f.idx === 2) fp = f.text;
            if (!f.hidden && f.text && f.text !== '~') vf.push(f);
          }
        } else if (/^\d+\s+-?\d+\s+-?\d+$/.test(cl)) {
          const p = cl.split(/\s+/);
          cxMil = sexprNum(p[1]); cyMil = sexprNum(p[2]);
        } else if (/^-?[01]\s+-?[01]\s+-?[01]\s+-?[01]$/.test(cl)) {
          const p = cl.split(/\s+/);
          matA = parseInt(p[0], 10); matB = parseInt(p[1], 10);
          matC = parseInt(p[2], 10); matD = parseInt(p[3], 10);
        }
        i++;
      }
      i++;

      if ((!ref || ref.includes('?')) && arRef) ref = arRef;
      const cx = roundNum(cxMil * M), cy = roundNum(-cyMil * M);
      const libDef = lookupLibSym(lib);
      const isPower = Boolean(ref.startsWith('#') || /^power:/i.test(lib) || (libDef && libDef.isPower));
      const xformLibPt = (lx, ly) => {
        const sx = cxMil + matA * lx + matB * ly;
        const sy = cyMil + matC * lx + matD * ly;
        return [roundNum(sx * M), roundNum(-sy * M)];
      };

      if (libDef) {
        let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
        const expandComp = (x, y) => {
          if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
          if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
        };
        for (const it of libDef.items) {
          if ((it.unit !== 0 && it.unit !== compUnit) || (it.dmg !== 0 && it.dmg !== compConvert)) continue;
          if (it.kind === 'T') {
            const [wx, wy] = xformLibPt(it.x, it.y);
            drawTexts.push({ text: it.text, x: wx, y: wy, height: Math.max(0.9, it.size * M), angle: 0, color: '#475569', align: 1, valign: 2, bold: false });
          } else {
            const wpts = it.pts.map(([lx, ly]) => {
              const pt = xformLibPt(lx, ly);
              expandComp(pt[0], pt[1]);
              return pt;
            });
            const filled = it.fill === 'F' || it.fill === 'f';
            const poly = {
              pts: wpts,
              closed: it.closed,
              filled,
              width: Math.max(0.18, it.pen * M),
              color: isPower ? '#7C3AED' : '#1E293B',
            };
            if (it.fill === 'f') { poly.fill = '#FEF9C3'; poly.fillAlpha = 0.55; }
            drawPolys.push(poly);
          }
        }
        const matchedPins = libDef.pins.filter((pn) => (pn.unit === 0 || pn.unit === compUnit) && (pn.dmg === 0 || pn.dmg === compConvert));
        if (isPower) {
          const pNet = val && val !== '~' ? val : (lib.split(':').pop() || '');
          if (pNet) {
            const anchor = matchedPins.length ? xformLibPt(matchedPins[0].x, matchedPins[0].y) : [cx, cy];
            labels.push({ x: anchor[0], y: anchor[1], name: pNet, priority: 3 });
            for (const f of vf) drawTexts.push({ text: f.text, x: f.x, y: f.y, height: Math.max(1.2, f.size), angle: f.orient === 'V' ? -Math.PI / 2 : 0, color: '#7C3AED', bold: true, align: f.halign === 'C' ? 1 : f.halign === 'R' ? 2 : 0, valign: 2 });
            rawHotspots.push({ k: 'n', id: pNet, x0: cx - 2.5, y0: cy - 2.0, x1: cx + 2.5, y1: cy + 2.5 });
          }
          continue;
        }
        if (ref && !isUnsafeKey(ref)) {
          for (const pn of matchedPins) {
            const [px, py] = xformLibPt(pn.x, pn.y);
            const [bx, by] = xformLibPt(pn.bx, pn.by);
            expandComp(px, py); expandComp(bx, by);
            if (!pn.invisible) {
              drawPolys.push({ pts: [[px, py], [bx, by]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
              if (libDef.drawPinNum && pn.number) {
                drawTexts.push({ x: (px + bx) * 0.5, y: (py + by) * 0.5 + 0.4, text: pn.number, height: 0.9, angle: 0, color: '#64748B', align: 1, valign: 0, bold: false });
              }
            }
            pins.push({ ref, pin: pn.number || pn.name || '1', port: pn.name || '', x: px, y: py, bx, by, net: '' });
          }
          if (!Number.isFinite(cMinX)) { cMinX = cx - 4.2; cMaxX = cx + 4.2; cMinY = cy - 2.6; cMaxY = cy + 2.6; }
          if (vf.length) {
            for (const f of vf) drawTexts.push({ text: f.text, x: f.x, y: f.y, height: Math.max(f.idx === 0 ? 1.6 : 1.2, f.size), angle: f.orient === 'V' ? -Math.PI / 2 : 0, color: f.idx === 0 ? '#0369A1' : '#334155', bold: f.idx === 0, align: f.halign === 'C' ? 1 : f.halign === 'R' ? 2 : 0, valign: 2 });
          } else {
            drawTexts.push({ text: ref, x: cx, y: cMaxY + 1.2, height: 1.6, angle: 0, color: '#0369A1', bold: true, align: 1, valign: 0 });
          }
          rawHotspots.push({ k: 'c', id: ref, x0: cMinX - 0.8, y0: cMinY - 0.8, x1: cMaxX + 0.8, y1: cMaxY + 0.8 });
          if (!Object.prototype.hasOwnProperty.call(schParts, ref)) {
            const fpSplit = splitFootprintLib(fp);
            schParts[ref] = {
              value: val && val !== '~' ? val : '',
              package: fpSplit.pkg || fp,
              library: fpSplit.library || lib,
              cell: fpSplit.cell || lib,
              mpn: '',
              desc: '',
              tolerance: '',
              voltage: '',
              edif_pins: [],
            };
          }
        }
        continue;
      }

      // Fallback when companion .lib / -cache.lib is absent
      if (isPower) {
        const pNet = val && val !== '~' ? val : (lib.split(':').pop() || '');
        if (pNet) {
          labels.push({ x: cx, y: cy, name: pNet, priority: 3 });
          drawTexts.push({ text: pNet, x: cx, y: cy + 1.0, height: 1.2, angle: 0, color: '#7C3AED', bold: true, align: 1, valign: 0 });
          rawHotspots.push({ k: 'n', id: pNet, x0: cx - 2.0, y0: cy - 1.5, x1: cx + 2.0, y1: cy + 2.0 });
        }
        continue;
      }

      if (ref && !isUnsafeKey(ref)) {
        const x0 = cx - 4.2, x1 = cx + 4.2, y0 = cy - 2.6, y1 = cy + 2.6;
        drawPolys.push({ pts: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], width: 0.3, color: '#1E293B', fill: '#FEF3C7', fillAlpha: 0.65, closed: true, filled: true });
        if (vf.length) {
          for (const f of vf) drawTexts.push({ text: f.text, x: f.x, y: f.y, height: Math.max(f.idx === 0 ? 1.9 : 1.4, f.size), angle: f.orient === 'V' ? -Math.PI / 2 : 0, color: f.idx === 0 ? '#0369A1' : '#334155', bold: f.idx === 0, align: f.halign === 'C' ? 1 : f.halign === 'R' ? 2 : 0, valign: 2 });
        } else {
          drawTexts.push({ text: ref, x: cx, y: cy + 0.4, height: 1.8, angle: 0, color: '#0369A1', bold: true, align: 1, valign: 2 });
          if (val && val !== '~') drawTexts.push({ text: val, x: cx, y: cy - 0.9, height: 1.4, angle: 0, color: '#334155', bold: false, align: 1, valign: 2 });
        }
        rawHotspots.push({ k: 'c', id: ref, x0, y0, x1, y1 });
        if (!Object.prototype.hasOwnProperty.call(schParts, ref)) {
          const fpSplit = splitFootprintLib(fp);
          schParts[ref] = {
            value: val && val !== '~' ? val : '',
            package: fpSplit.pkg || fp,
            library: fpSplit.library || lib,
            cell: fpSplit.cell || lib,
            mpn: '',
            desc: '',
            tolerance: '',
            voltage: '',
            edif_pins: [],
          };
        }
      }
      continue;
    }
    i++;
  }

  drawPolys.unshift({ pts: [[0, -sh], [sw, -sh], [sw, 0], [0, 0]], width: 0.3, color: '#94A3B8', closed: true, filled: false });
  drawKicadTitleBlock(tbMeta, sw, sh, drawPolys, drawTexts);

  const { wireNetNames, labelNetNames, pinNetNames } = solveKicadSchematicConnectivity(wireSegs, labels, pins, noConnectPts, 0.25);
  for (let li = 0; li < labels.length; li++) {
    const lb = labels[li];
    if (!lb.hs) continue;
    const resolved = labelNetNames[li] || lb.name;
    if (resolved && !isUnsafeKey(resolved)) {
      rawHotspots.push({ k: 'n', id: resolved, x0: lb.hs.x0, y0: lb.hs.y0, x1: lb.hs.x1, y1: lb.hs.y1 });
    }
  }
  const rawWires = new Map();
  for (let wi = 0; wi < wireSegs.length; wi++) {
    const nm = wireNetNames[wi] || '';
    if (!nm || isUnsafeKey(nm)) continue;
    if (!rawWires.has(nm)) rawWires.set(nm, []);
    rawWires.get(nm).push([wireSegs[wi].x1, wireSegs[wi].y1, wireSegs[wi].x2, wireSegs[wi].y2]);
  }

  const schNetPins = Object.create(null);
  const netPinSets = new Map();
  for (let pi = 0; pi < pins.length; pi++) {
    const net = pinNetNames[pi] || '';
    pins[pi].net = net;
    if (Object.prototype.hasOwnProperty.call(schParts, pins[pi].ref)) {
      schParts[pins[pi].ref].edif_pins.push({ pin: pins[pi].pin, port: pins[pi].port, net });
    }
    if (net && !isUnsafeKey(net)) {
      if (!netPinSets.has(net)) netPinSets.set(net, new Set());
      netPinSets.get(net).add(`${pins[pi].ref}.${pins[pi].pin}`);
    }
  }
  for (const [net, set] of netPinSets.entries()) {
    schNetPins[net] = Array.from(set).sort();
  }

  const hasCompanionLib = companionList.length > 0;
  const legacyNotice = hasCompanionLib
    ? ''
    : 'Legacy KiCad .sch loaded without companion -cache.lib/.lib — showing symbol placeholders; drop *-cache.lib for full symbols & pin connectivity.';
  return finalizeNativeSch(
    fileName,
    [{ title: title || String(fileName || 'Schematic').replace(/\.sch$/i, ''), drawPolys, drawTexts, rawHotspots, rawWires, rawPins: pins }],
    schParts,
    schNetPins,
    legacyNotice ? { notice: legacyNotice, warnings: [legacyNotice] } : null
  );
}

registerNativeCadParser('kicad-sch', {
  role: 'sch',
  label: 'KiCad Schematic',
  extensions: ['.kicad_sch'],
  parseText: parseKicadSchText,
  parseBundle: parseKicadSchBundle,
});
registerNativeCadParser('kicad-sch-legacy', {
  role: 'sch',
  label: 'KiCad Legacy Schematic',
  extensions: ['.sch'],
  parseText: parseLegacyKicadSchText,
});
registerNativeCadParser('kicad-pcb', {
  role: 'pcb',
  label: 'KiCad PCB',
  extensions: ['.kicad_pcb'],
  parseText: parseKicadPcbText,
});
