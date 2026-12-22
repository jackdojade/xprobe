// ── EasyEDA Native CAD Parsers (.esch, .epcb) ───────────────────────────────

// ── Adapter 5: EasyEDA Schematic (.esch — Standard JSON & Pro JSON-lines) ───

function parseEasyEdaSchSheetsInternal(text, fileName) {
  const trimmed = String(text || '').replace(/^\uFEFF/, '').trim();
  const EASY_TO_MM = 0.254; // EasyEDA 10-mil unit = 0.254 mm

  const sheetsOut = [];
  const schParts = Object.create(null);
  const netPinSets = new Map();

  const finalizeEasySheet = (title, drawPolys, drawTexts, rawHotspots, wireSegs, labels, pins, junctions) => {
    const { wireNetNames, pinNetNames } = solveSchematicConnectivity(wireSegs, labels, pins, 0.35, junctions);
    const rawWires = new Map();
    for (let i = 0; i < wireSegs.length; i++) {
      const net = wireNetNames[i];
      if (!net) continue;
      if (!rawWires.has(net)) rawWires.set(net, []);
      const w = wireSegs[i];
      rawWires.get(net).push([w.x1, w.y1, w.x2, w.y2]);
    }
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
    sheetsOut.push({ title, drawPolys, drawTexts, rawHotspots, rawWires, rawPins: pins });
  };

  if (trimmed.startsWith('[')) {
    // EasyEDA Pro JSON-lines (.esch)
    const drawPolys = [];
    const drawTexts = [];
    const rawHotspots = [];
    const wireSegs = [];
    const junctions = [];
    const labels = [];
    const pins = [];
    const lines = trimmed.split(/\r?\n/);
    const compById = new Map();
    const attrsByParent = new Map();
    const rawPinsPro = [];
    for (const ln of lines) {
      const s = ln.trim();
      if (!s || !s.startsWith('[')) continue;
      let rec;
      try { rec = JSON.parse(s); } catch (_) { continue; }
      if (!Array.isArray(rec) || !rec.length) continue;
      const kind = String(rec[0] || '').toUpperCase();
      if (kind === 'COMPONENT') {
        const id = String(rec[1] || '');
        const x = sexprNum(rec[3], 0) * EASY_TO_MM;
        const y = sexprNum(rec[4], 0) * EASY_TO_MM;
        compById.set(id, { id, x, y, ref: '', val: '', pkg: '' });
      } else if (kind === 'ATTR') {
        const parentId = String(rec[2] || '');
        const key = String(rec[3] || '');
        const val = String(rec[4] || '');
        if (!attrsByParent.has(parentId)) attrsByParent.set(parentId, {});
        attrsByParent.get(parentId)[key] = val;
      } else if (kind === 'PIN') {
        const parentId = String(rec[2] || '');
        const pinNum = String(rec[3] || '');
        const x = sexprNum(rec[4], 0) * EASY_TO_MM;
        const y = sexprNum(rec[5], 0) * EASY_TO_MM;
        const pinName = String(rec[7] || '');
        rawPinsPro.push({ parentId, pinNum, pinName, x, y });
      } else if (kind === 'WIRE') {
        const ptsArr = Array.isArray(rec[2]) ? rec[2] : [];
        for (const seg of ptsArr) {
          if (Array.isArray(seg) && seg.length >= 4) {
            const x1 = sexprNum(seg[0]) * EASY_TO_MM, y1 = sexprNum(seg[1]) * EASY_TO_MM;
            const x2 = sexprNum(seg[2]) * EASY_TO_MM, y2 = sexprNum(seg[3]) * EASY_TO_MM;
            wireSegs.push({ x1, y1, x2, y2 });
            drawPolys.push({ pts: [[x1, y1], [x2, y2]], closed: false, filled: false, color: '#0F766E', width: 0.25 });
          }
        }
      } else if (kind === 'JUNCTION') {
        const jx = sexprNum(rec[2], 0) * EASY_TO_MM;
        const jy = sexprNum(rec[3], 0) * EASY_TO_MM;
        junctions.push({ x: jx, y: jy });
        drawPolys.push({ pts: makeCirclePts(jx, jy, 0.45, 10), closed: true, filled: true, color: '#0F766E', width: 0.2 });
      } else if (kind === 'NET' || kind === 'NETFLAG' || kind === 'NETPORT') {
        const netName = String(rec[2] || '').trim();
        const lx = sexprNum(rec[3], 0) * EASY_TO_MM;
        const ly = sexprNum(rec[4], 0) * EASY_TO_MM;
        if (netName) {
          labels.push({ name: netName, x: lx, y: ly });
          drawTexts.push({ x: lx, y: ly + 0.6, text: netName, height: 1.27, angle: 0, color: '#0369A1', align: 0, valign: 0, bold: true });
          rawHotspots.push({ k: 'n', id: netName, x0: lx - 1, y0: ly - 1.2, x1: lx + Math.max(2.5, netName.length * 0.9), y1: ly + 2.2 });
        }
      }
    }
    for (const [id, comp] of compById.entries()) {
      const a = attrsByParent.get(id) || {};
      comp.ref = (a.Designator || a.Prefix || a.RefDes || id).trim();
      comp.val = (a.Value || a.Name || '').trim();
      comp.pkg = (a.Footprint || a.Package || '').trim();
      if (!comp.ref || isUnsafeKey(comp.ref)) continue;
      const cMinX = comp.x - 4, cMaxX = comp.x + 4, cMinY = comp.y - 3, cMaxY = comp.y + 3;
      drawPolys.push({ pts: [[cMinX, cMinY], [cMaxX, cMinY], [cMaxX, cMaxY], [cMinX, cMaxY]], closed: true, filled: true, color: '#1E293B', width: 0.25 });
      drawTexts.push({ x: comp.x, y: cMaxY + 1.2, text: comp.ref, height: 1.4, angle: 0, color: '#0F172A', align: 1, valign: 0, bold: true });
      if (comp.val) drawTexts.push({ x: comp.x, y: cMinY - 1.8, text: comp.val, height: 1.1, angle: 0, color: '#475569', align: 1, valign: 0, bold: false });
      rawHotspots.push({ k: 'c', id: comp.ref, x0: cMinX - 0.8, y0: cMinY - 0.8, x1: cMaxX + 0.8, y1: cMaxY + 0.8 });
      if (!Object.prototype.hasOwnProperty.call(schParts, comp.ref)) {
        schParts[comp.ref] = { value: comp.val, package: comp.pkg, mpn: a.MPN || '', desc: a.Description || '', library: 'EasyEDA', cell: comp.pkg, edif_pins: [] };
      }
    }
    for (const rp of rawPinsPro) {
      const comp = compById.get(rp.parentId);
      if (!comp || !comp.ref || isUnsafeKey(comp.ref)) continue;
      pins.push({ ref: comp.ref, pin: rp.pinNum || '1', port: rp.pinName || '', x: rp.x, y: rp.y, bx: comp.x, by: comp.y, net: '' });
      drawPolys.push({ pts: [[rp.x, rp.y], [comp.x, comp.y]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
    }
    finalizeEasySheet(String(fileName || 'Sheet 1').replace(/\.[^.]+$/, ''), drawPolys, drawTexts, rawHotspots, wireSegs, labels, pins, junctions);
  } else {
    // EasyEDA Standard JSON (.esch / .json) — supports single sheet and multi-sheet doc.schematics[]
    let doc;
    try {
      doc = JSON.parse(trimmed);
    } catch (err) {
      throw new Error(`Invalid EasyEDA schematic JSON in "${fileName}": ${err.message}`);
    }
    const shapeLists = [];
    if (Array.isArray(doc.shape)) {
      shapeLists.push({ title: doc.head?.c_para?.name || fileName.replace(/\.[^.]+$/, ''), shapes: doc.shape });
    } else if (Array.isArray(doc.schematics)) {
      for (let i = 0; i < doc.schematics.length; i++) {
        const sObj = doc.schematics[i];
        if (!sObj) continue;
        let ds = sObj;
        if (typeof sObj.dataStr === 'string') {
          try { ds = JSON.parse(sObj.dataStr); } catch (_) { ds = null; }
        } else if (sObj.dataStr) {
          ds = sObj.dataStr;
        }
        if (ds && Array.isArray(ds.shape)) {
          shapeLists.push({ title: sObj.title || ds.head?.c_para?.name || `Sheet ${i + 1}`, shapes: ds.shape });
        }
      }
    }
    if (!shapeLists.length) {
      shapeLists.push({ title: fileName.replace(/\.[^.]+$/, ''), shapes: [] });
    }

    for (const sheetSpec of shapeLists) {
      const drawPolys = [];
      const drawTexts = [];
      const rawHotspots = [];
      const wireSegs = [];
      const junctions = [];
      const labels = [];
      const pins = [];

      for (const raw of sheetSpec.shapes) {
        if (typeof raw !== 'string') continue;
        if (raw.startsWith('W~')) {
          const parts = raw.split('~');
          const nums = (parts[1] || '').trim().split(/\s+/).map(Number).filter(Number.isFinite);
          for (let i = 0; i + 3 < nums.length; i += 2) {
            const x1 = nums[i] * EASY_TO_MM, y1 = -nums[i + 1] * EASY_TO_MM;
            const x2 = nums[i + 2] * EASY_TO_MM, y2 = -nums[i + 3] * EASY_TO_MM;
            wireSegs.push({ x1, y1, x2, y2 });
            drawPolys.push({ pts: [[x1, y1], [x2, y2]], closed: false, filled: false, color: '#0F766E', width: 0.25 });
          }
        } else if (raw.startsWith('N~')) {
          // Net label: N~x~y~rot~color~netName~...
          const parts = raw.split('~');
          const lx = sexprNum(parts[1]) * EASY_TO_MM;
          const ly = -sexprNum(parts[2]) * EASY_TO_MM;
          const netName = String(parts[5] || '').trim();
          if (netName) {
            labels.push({ name: netName, x: lx, y: ly });
            drawTexts.push({ x: lx, y: ly + 0.6, text: netName, height: 1.27, angle: 0, color: '#0369A1', align: 0, valign: 0, bold: true });
            rawHotspots.push({ k: 'n', id: netName, x0: lx - 1, y0: ly - 1.2, x1: lx + Math.max(2.5, netName.length * 0.9), y1: ly + 2.2 });
          }
        } else if (raw.startsWith('J~')) {
          const parts = raw.split('~');
          const jx = sexprNum(parts[1]) * EASY_TO_MM, jy = -sexprNum(parts[2]) * EASY_TO_MM;
          junctions.push({ x: jx, y: jy });
          drawPolys.push({ pts: makeCirclePts(jx, jy, 0.45, 10), closed: true, filled: true, color: '#0F766E', width: 0.2 });
        } else if (raw.startsWith('F~')) {
          // Net flag (GND, VCC, +3V3): F~part_netLabel_...~x~y~rot~...^^x~y^^netName~...
          const subs = raw.split('^^');
          const hdr = (subs[0] || '').split('~');
          const fx = sexprNum(hdr[2]) * EASY_TO_MM;
          const fy = -sexprNum(hdr[3]) * EASY_TO_MM;
          let netName = '';
          for (let si = 1; si < subs.length; si++) {
            const sp = subs[si].split('~');
            if (sp[0] && !/^-?\d+(\.\d+)?$/.test(sp[0]) && sp[0].length < 40) {
              netName = sp[0].trim();
              break;
            }
          }
          if (!netName && hdr[1] && /gnd/i.test(hdr[1])) netName = 'GND';
          if (netName) {
            labels.push({ name: netName, x: fx, y: fy });
            drawTexts.push({ x: fx, y: fy + 1.2, text: netName, height: 1.27, angle: 0, color: '#7C3AED', align: 1, valign: 0, bold: true });
            rawHotspots.push({ k: 'n', id: netName, x0: fx - 2.5, y0: fy - 1.5, x1: fx + 2.5, y1: fy + 2.2 });
          }
        } else if (raw.startsWith('LIB~')) {
          // Component: LIB~x~y~attrStr~rot~...#@$subShape1#@$subShape2...
          const chunks = raw.split('#@$');
          const hdr = (chunks[0] || '').split('~');
          const cx = sexprNum(hdr[1]) * EASY_TO_MM;
          const cy = -sexprNum(hdr[2]) * EASY_TO_MM;
          const attrRaw = hdr[3] || '';
          const attrMap = Object.create(null);
          const attrToks = attrRaw.split('`');
          for (let ai = 0; ai + 1 < attrToks.length; ai += 2) {
            if (attrToks[ai] && !isUnsafeKey(attrToks[ai])) attrMap[attrToks[ai]] = attrToks[ai + 1] || '';
          }
          let ref = '';
          let val = attrMap.name || attrMap.Value || '';
          const pkg = attrMap.package || '';
          const compPins = [];
          let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
          const expandComp = (x, y) => {
            if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
            if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
          };

          for (let ci = 1; ci < chunks.length; ci++) {
            const sub = chunks[ci];
            if (sub.startsWith('T~')) {
              const tp = sub.split('~');
              const tType = tp[1];
              const tVal = String(tp[10] || '').trim();
              if (tType === 'P' && tVal) ref = tVal;
              else if (tType === 'N' && tVal && !val) val = tVal;
            } else if (sub.startsWith('P~')) {
              // Pin: P~show~elec~pinNum~x~y~rot~id~...^^x~y^^M x y h len^^...~pinName~...
              const segs = sub.split('^^');
              const pp = (segs[0] || '').split('~');
              const pNum = String(pp[3] || '').trim() || '1';
              const px = sexprNum(pp[4]) * EASY_TO_MM;
              const py = -sexprNum(pp[5]) * EASY_TO_MM;
              let pName = '';
              if (segs[3]) {
                const np = segs[3].split('~');
                pName = String(np[4] || '').trim();
              }
              expandComp(px, py);
              compPins.push({ pin: pNum, port: pName, x: px, y: py, bx: cx, by: cy });
              drawPolys.push({ pts: [[px, py], [cx, cy]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
            } else if (sub.startsWith('R~')) {
              const rp = sub.split('~');
              const rx = sexprNum(rp[1]) * EASY_TO_MM, ry = -sexprNum(rp[2]) * EASY_TO_MM;
              const rw = sexprNum(rp[5]) * EASY_TO_MM, rh = sexprNum(rp[6]) * EASY_TO_MM;
              expandComp(rx, ry); expandComp(rx + rw, ry - rh);
              drawPolys.push({ pts: [[rx, ry], [rx + rw, ry], [rx + rw, ry - rh], [rx, ry - rh]], closed: true, filled: true, color: '#1E293B', width: 0.25 });
            } else if (sub.startsWith('PL~')) {
              const plp = sub.split('~');
              const nums = (plp[1] || '').trim().split(/\s+/).map(Number).filter(Number.isFinite);
              const pts = [];
              for (let i = 0; i + 1 < nums.length; i += 2) {
                const x = nums[i] * EASY_TO_MM, y = -nums[i + 1] * EASY_TO_MM;
                pts.push([x, y]); expandComp(x, y);
              }
              if (pts.length >= 2) drawPolys.push({ pts, closed: false, filled: false, color: '#1E293B', width: 0.25 });
            }
          }

          if (!ref) ref = attrMap.pre || attrMap.Designator || '';
          if (!ref || isUnsafeKey(ref)) continue;
          if (!Number.isFinite(cMinX)) {
            cMinX = cx - 3; cMaxX = cx + 3; cMinY = cy - 3; cMaxY = cy + 3;
            drawPolys.push({ pts: [[cMinX, cMinY], [cMaxX, cMinY], [cMaxX, cMaxY], [cMinX, cMaxY]], closed: true, filled: true, color: '#1E293B', width: 0.25 });
          }
          drawTexts.push({ x: cx, y: cMaxY + 1.2, text: ref, height: 1.4, angle: 0, color: '#0F172A', align: 1, valign: 0, bold: true });
          if (val) drawTexts.push({ x: cx, y: cMinY - 1.8, text: val, height: 1.1, angle: 0, color: '#475569', align: 1, valign: 0, bold: false });
          rawHotspots.push({ k: 'c', id: ref, x0: cMinX - 0.8, y0: cMinY - 0.8, x1: cMaxX + 0.8, y1: cMaxY + 0.8 });
          for (const cp of compPins) {
            pins.push({ ref, pin: cp.pin, port: cp.port, x: cp.x, y: cp.y, bx: cp.bx, by: cp.by, net: '' });
          }
          if (!Object.prototype.hasOwnProperty.call(schParts, ref)) {
            schParts[ref] = {
              value: val,
              package: pkg,
              mpn: attrMap['Manufacturer Part'] || attrMap.MPN || '',
              desc: attrMap.Description || '',
              library: 'EasyEDA',
              cell: pkg,
              edif_pins: [],
            };
          }
        }
      }

      finalizeEasySheet(sheetSpec.title, drawPolys, drawTexts, rawHotspots, wireSegs, labels, pins, junctions);
    }
  }

  return { sheetsOut, schParts, schNetPins: finalizeMergedNetPins(netPinSets) };
}

function parseEasyEdaSchText(text, fileName) {
  const { sheetsOut, schParts, schNetPins } = parseEasyEdaSchSheetsInternal(text, fileName);
  return buildVectorSchematicResult(fileName, sheetsOut, schParts, schNetPins);
}

function parseEasyEdaSchBundle(entries, bundleName) {
  const list = Array.isArray(entries) ? entries.filter((e) => e && typeof e.text === 'string') : [];
  if (!list.length) throw new Error(`Empty EasyEDA schematic bundle "${bundleName}".`);
  if (list.length === 1) return parseEasyEdaSchText(list[0].text, list[0].name || bundleName);
  const sheetsOut = [];
  const mergedParts = Object.create(null);
  const netPinSets = new Map();
  for (const entry of list) {
    const parsed = parseEasyEdaSchSheetsInternal(entry.text, entry.name || bundleName);
    sheetsOut.push(...parsed.sheetsOut);
    mergeSchematicPartsAndNets(mergedParts, netPinSets, parsed.schParts, parsed.schNetPins);
  }
  return buildVectorSchematicResult(bundleName, sheetsOut, mergedParts, finalizeMergedNetPins(netPinSets));
}

// ── Adapter 6: EasyEDA PCB (.epcb — Standard JSON & Pro JSON-lines) ─────────

function parseEasyEdaPcbText(text, fileName) {
  const trimmed = String(text || '').replace(/^\uFEFF/, '').trim();
  const EASY_TO_MM = 0.254;

  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const easyCopperLayerIds = new Set([1, 2]);
  const getCopperBucket = (layerId) => {
    const n = parseInt(layerId, 10);
    if (n === 1 || n === 2 || (n >= 15 && n <= 52)) easyCopperLayerIds.add(n);
    const key = n === 1 ? 'TOP' : n === 2 ? 'BOTTOM' : `INNER_${n}`;
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const drillPads = [];
  const boardRawLines = [];
  const components = [];
  const odbBom = Object.create(null);

  const pendingVias = [];
  if (trimmed.startsWith('[')) {
    // EasyEDA Pro JSON-lines (.epcb)
    const lines = trimmed.split(/\r?\n/);
    const compMap = new Map();
    const attrsByParent = new Map();
    for (const ln of lines) {
      const s = ln.trim();
      if (!s || !s.startsWith('[')) continue;
      let rec;
      try { rec = JSON.parse(s); } catch (_) { continue; }
      if (!Array.isArray(rec) || !rec.length) continue;
      const kind = String(rec[0] || '').toUpperCase();
      if (kind === 'LINE' || kind === 'TRACK') {
        // ["LINE", id, _, netName, layerId, x1, y1, x2, y2, width]
        const netName = String(rec[3] || '').trim();
        const lyr = parseInt(rec[4] || '1', 10);
        const x1 = roundNum(sexprNum(rec[5]) * EASY_TO_MM), y1 = roundNum(sexprNum(rec[6]) * EASY_TO_MM);
        const x2 = roundNum(sexprNum(rec[7]) * EASY_TO_MM), y2 = roundNum(sexprNum(rec[8]) * EASY_TO_MM);
        const w = roundNum(sexprNum(rec[9], 1) * EASY_TO_MM);
        if (lyr === 11 || lyr === 10) {
          boardRawLines.push([x1, y1, x2, y2]);
        } else if (lyr === 3) {
          silkTop.lines.push([x1, y1, x2, y2, w || 0.12, 0]);
        } else if (lyr === 4) {
          silkBot.lines.push([x1, y1, x2, y2, w || 0.12, 0]);
        } else if (lyr === 1 || lyr === 2 || (lyr >= 15 && lyr <= 46)) {
          const netIdx = netName ? netReg.getOrAdd(netName) : 0;
          getCopperBucket(lyr).lines.push([x1, y1, x2, y2, w || 0.25, netIdx]);
        }
      } else if (kind === 'VIA') {
        const netName = String(rec[3] || '').trim();
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        const vx = sexprNum(rec[4]) * EASY_TO_MM, vy = sexprNum(rec[5]) * EASY_TO_MM;
        const drill = sexprNum(rec[6], 1.2) * EASY_TO_MM;
        const diam = sexprNum(rec[7], 2.4) * EASY_TO_MM;
        pendingVias.push({ vx, vy, diam, drill, netIdx });
      } else if (kind === 'COMPONENT') {
        const id = String(rec[1] || '');
        const lyr = parseInt(rec[3] || '1', 10);
        const x = roundNum(sexprNum(rec[4]) * EASY_TO_MM);
        const y = roundNum(sexprNum(rec[5]) * EASY_TO_MM);
        const rot = sexprNum(rec[6], 0);
        compMap.set(id, { id, side: lyr === 2 ? 'bot' : 'top', x, y, rot, pins: [], nets: [], minX: x - 1, maxX: x + 1, minY: y - 1, maxY: y + 1 });
      } else if (kind === 'ATTR') {
        const parentId = String(rec[2] || '');
        const k = String(rec[3] || '');
        const v = String(rec[4] || '');
        if (!attrsByParent.has(parentId)) attrsByParent.set(parentId, {});
        attrsByParent.get(parentId)[k] = v;
      } else if (kind === 'PAD') {
        const parentId = String(rec[2] || '');
        const netName = String(rec[3] || '').trim();
        const lyr = parseInt(rec[4] || '1', 10);
        const pinNum = String(rec[5] || '').trim();
        const px = roundNum(sexprNum(rec[6]) * EASY_TO_MM);
        const py = roundNum(sexprNum(rec[7]) * EASY_TO_MM);
        const pw = roundNum(sexprNum(rec[8], 4) * EASY_TO_MM);
        const ph = roundNum(sexprNum(rec[9], 4) * EASY_TO_MM);
        const drill = roundNum(sexprNum(rec[10], 0) * EASY_TO_MM);
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        const targetLyrs = lyr === 12 || lyr === 11 ? [1, 2] : [lyr === 2 ? 2 : 1];
        for (const tl of targetLyrs) getCopperBucket(tl).pads.push([px, py, 1, pw, ph, 0, netIdx, 0]);
        if (drill > 0) drillPads.push([px, py, 0, drill, drill, 0, netIdx, 0]);
        const comp = compMap.get(parentId);
        if (comp) {
          comp.pins.push({ pin: pinNum || String(comp.pins.length + 1), x: px, y: py, net: netName });
          if (netName && !comp.nets.includes(netName)) comp.nets.push(netName);
          comp.minX = Math.min(comp.minX, px - pw * 0.5); comp.maxX = Math.max(comp.maxX, px + pw * 0.5);
          comp.minY = Math.min(comp.minY, py - ph * 0.5); comp.maxY = Math.max(comp.maxY, py + ph * 0.5);
        }
      }
    }
    for (const [id, comp] of compMap.entries()) {
      const a = attrsByParent.get(id) || {};
      const refdes = (a.Designator || a.Prefix || id).trim();
      if (!refdes || isUnsafeKey(refdes)) continue;
      const val = a.Value || a.Name || '';
      const pkg = a.Footprint || a.Package || '';
      const poly = [[comp.minX, comp.minY], [comp.maxX, comp.minY], [comp.maxX, comp.maxY], [comp.minX, comp.maxY]];
      components.push({
        refdes, side: comp.side, x: comp.x, y: comp.y, rot: comp.rot, pkg, part: val,
        bbox: [comp.minX, comp.minY, comp.maxX, comp.maxY], poly, pins: comp.pins, nets: comp.nets,
      });
      odbBom[refdes] = {
        mpn: a.MPN || '', mfg: '', value: val, tolerance: '', voltage: '', dielectric: '', package: pkg,
        desc: a.Description || '', status: 'POPULATED', block: '', library: 'EasyEDA', cell: pkg,
        dxdb_lib: '', in_bom: false, in_odb: true, pin_count: comp.pins.length,
      };
    }
  } else {
    // EasyEDA Standard JSON (.epcb)
    let doc;
    try {
      doc = JSON.parse(trimmed);
    } catch (err) {
      throw new Error(`Invalid EasyEDA PCB JSON in "${fileName}": ${err.message}`);
    }
    const shapes = Array.isArray(doc.shape) ? doc.shape : [];

    const handlePad = (parts, compAccum) => {
      // PAD~shape~x~y~w~h~layerId~net~num~holeR~pts~rot~...
      const pShape = String(parts[1] || 'RECT').toUpperCase();
      const px = roundNum(sexprNum(parts[2]) * EASY_TO_MM);
      const py = roundNum(-sexprNum(parts[3]) * EASY_TO_MM);
      const pw = roundNum(Math.abs(sexprNum(parts[4], 4)) * EASY_TO_MM);
      const ph = roundNum(Math.abs(sexprNum(parts[5], 4)) * EASY_TO_MM);
      const lyr = parseInt(parts[6] || '1', 10);
      const netName = String(parts[7] || '').trim();
      const pinNum = String(parts[8] || '').trim();
      const holeR = Math.abs(sexprNum(parts[9], 0)) * EASY_TO_MM;
      const rot = roundNum(sexprNum(parts[11], 0), 1);
      const netIdx = netName ? netReg.getOrAdd(netName) : 0;
      const st = pShape === 'ELLIPSE' ? 0 : pShape === 'OVAL' ? 2 : 1;
      const targetLyrs = lyr === 11 ? [1, 2] : [lyr === 2 ? 2 : 1];
      for (const tl of targetLyrs) getCopperBucket(tl).pads.push([px, py, st, pw, ph, rot, netIdx, 0]);
      if (holeR > 0) drillPads.push([px, py, 0, roundNum(holeR * 2), roundNum(holeR * 2), 0, netIdx, 0]);
      if (compAccum) {
        compAccum.pins.push({ pin: pinNum || String(compAccum.pins.length + 1), x: px, y: py, net: netName });
        if (netName && !compAccum.nets.includes(netName)) compAccum.nets.push(netName);
        const r = Math.max(pw, ph) * 0.5;
        compAccum.minX = Math.min(compAccum.minX, px - r); compAccum.maxX = Math.max(compAccum.maxX, px + r);
        compAccum.minY = Math.min(compAccum.minY, py - r); compAccum.maxY = Math.max(compAccum.maxY, py + r);
      }
    };

    const handleTrack = (parts, compAccum) => {
      // TRACK~width~layerId~net~x1 y1 x2 y2 ...
      const w = roundNum(Math.abs(sexprNum(parts[1], 1)) * EASY_TO_MM);
      const lyr = parseInt(parts[2] || '1', 10);
      const netName = String(parts[3] || '').trim();
      const netIdx = netName ? netReg.getOrAdd(netName) : 0;
      const nums = (parts[4] || '').trim().split(/\s+/).map(Number).filter(Number.isFinite);
      for (let i = 0; i + 3 < nums.length; i += 2) {
        const x1 = roundNum(nums[i] * EASY_TO_MM), y1 = roundNum(-nums[i + 1] * EASY_TO_MM);
        const x2 = roundNum(nums[i + 2] * EASY_TO_MM), y2 = roundNum(-nums[i + 3] * EASY_TO_MM);
        if (compAccum) {
          compAccum.minX = Math.min(compAccum.minX, x1, x2); compAccum.maxX = Math.max(compAccum.maxX, x1, x2);
          compAccum.minY = Math.min(compAccum.minY, y1, y2); compAccum.maxY = Math.max(compAccum.maxY, y1, y2);
        }
        if (lyr === 10) boardRawLines.push([x1, y1, x2, y2]);
        else if (lyr === 3) silkTop.lines.push([x1, y1, x2, y2, w || 0.12, 0]);
        else if (lyr === 4) silkBot.lines.push([x1, y1, x2, y2, w || 0.12, 0]);
        else if (lyr === 1 || lyr === 2 || (lyr >= 21 && lyr <= 52)) {
          getCopperBucket(lyr).lines.push([x1, y1, x2, y2, w || 0.25, netIdx]);
        }
      }
    };

    for (const raw of shapes) {
      if (typeof raw !== 'string') continue;
      if (raw.startsWith('TRACK~')) {
        handleTrack(raw.split('~'), null);
      } else if (raw.startsWith('PAD~')) {
        handlePad(raw.split('~'), null);
      } else if (raw.startsWith('VIA~')) {
        // VIA~x~y~diam~net~holeR~...
        const vp = raw.split('~');
        const vx = sexprNum(vp[1]) * EASY_TO_MM, vy = -sexprNum(vp[2]) * EASY_TO_MM;
        const diam = Math.abs(sexprNum(vp[3], 2.4)) * EASY_TO_MM;
        const netName = String(vp[4] || '').trim();
        const drill = Math.abs(sexprNum(vp[5], 0.6)) * 2 * EASY_TO_MM;
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        pendingVias.push({ vx, vy, diam, drill, netIdx });
      } else if (raw.startsWith('SOLIDREGION~')) {
        // SOLIDREGION~layerId~net~pathStr~type~id~...
        const sp = raw.split('~');
        const lyr = parseInt(sp[1] || '1', 10);
        const netName = String(sp[2] || '').trim();
        const pathStr = sp[3] || '';
        const regionType = String(sp[4] || 'solid').trim().toLowerCase();
        if (regionType !== 'cutout' && regionType !== 'npth' && regionType !== 'keepout') {
          if (lyr === 1 || lyr === 2 || (lyr >= 21 && lyr <= 52)) {
            const netIdx = netName ? netReg.getOrAdd(netName) : 0;
            const polys = parseSvgPathToPolygons(pathStr, EASY_TO_MM, true);
            const bucket = getCopperBucket(lyr);
            for (const pts of polys) {
              bucket.polys.push({ n: netIdx, c: [{ i: 1, pts }] });
            }
          }
        }
      } else if (raw.startsWith('LIB~')) {
        const chunks = raw.split('#@$');
        const hdr = (chunks[0] || '').split('~');
        const cx = roundNum(sexprNum(hdr[1]) * EASY_TO_MM);
        const cy = roundNum(-sexprNum(hdr[2]) * EASY_TO_MM);
        const attrRaw = hdr[3] || '';
        const compRot = roundNum(((sexprNum(hdr[4], 0) % 360) + 360) % 360, 1);
        const attrMap = Object.create(null);
        const attrToks = attrRaw.split('`');
        for (let ai = 0; ai + 1 < attrToks.length; ai += 2) {
          if (attrToks[ai] && !isUnsafeKey(attrToks[ai])) attrMap[attrToks[ai]] = attrToks[ai + 1] || '';
        }
        const side = parseInt(hdr[6] || '1', 10) === 2 ? 'bot' : 'top';
        const compAccum = { pins: [], nets: [], minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity };
        let refdes = '';
        let value = attrMap.Value || attrMap.name || '';
        for (let ci = 1; ci < chunks.length; ci++) {
          const sub = chunks[ci];
          if (sub.startsWith('PAD~')) handlePad(sub.split('~'), compAccum);
          else if (sub.startsWith('TRACK~')) handleTrack(sub.split('~'), compAccum);
          else if (sub.startsWith('TEXT~')) {
            const tp = sub.split('~');
            const tType = tp[1];
            const tVal = String(tp[10] || '').trim();
            if (tType === 'P' && tVal) refdes = tVal;
            else if (tType === 'N' && tVal && !value) value = tVal;
          }
        }
        if (!refdes) refdes = attrMap.pre || attrMap.Designator || '';
        if (!refdes || isUnsafeKey(refdes)) continue;
        if (!Number.isFinite(compAccum.minX)) {
          compAccum.minX = cx - 1; compAccum.maxX = cx + 1; compAccum.minY = cy - 1; compAccum.maxY = cy + 1;
        }
        const pkg = attrMap.package || '';
        const poly = [
          [roundNum(compAccum.minX), roundNum(compAccum.minY)],
          [roundNum(compAccum.maxX), roundNum(compAccum.minY)],
          [roundNum(compAccum.maxX), roundNum(compAccum.maxY)],
          [roundNum(compAccum.minX), roundNum(compAccum.maxY)],
        ];
        components.push({
          refdes, side, x: cx, y: cy, rot: compRot, pkg, part: value,
          bbox: [roundNum(compAccum.minX), roundNum(compAccum.minY), roundNum(compAccum.maxX), roundNum(compAccum.maxY)],
          poly, pins: compAccum.pins, nets: compAccum.nets,
        });
        odbBom[refdes] = {
          mpn: attrMap['Manufacturer Part'] || attrMap.MPN || '', mfg: '', value, tolerance: '', voltage: '',
          dielectric: '', package: pkg, desc: '', status: 'POPULATED', block: '', library: 'EasyEDA',
          cell: pkg, dxdb_lib: '', in_bom: false, in_odb: true, pin_count: compAccum.pins.length,
        };
      }
    }
  }

  for (const pv of pendingVias) {
    emitNativeVia(getCopperBucket, drillPads, pv.vx, pv.vy, pv.diam, pv.drill, pv.netIdx, [1, 2], easyCopperLayerIds);
  }

  return finalizeNativePcb(
    fileName,
    'easyeda_pcb',
    routeLayers,
    { silkTop, silkBot },
    drillPads,
    boardRawLines,
    [],
    netReg,
    components,
    odbBom
  );
}

registerNativeCadParser('easyeda-sch', {
  role: 'sch',
  label: 'EasyEDA Schematic',
  extensions: ['.esch'],
  parseText: parseEasyEdaSchText,
  parseBundle: parseEasyEdaSchBundle,
});
registerNativeCadParser('easyeda-pcb', {
  role: 'pcb',
  label: 'EasyEDA PCB',
  extensions: ['.epcb'],
  parseText: parseEasyEdaPcbText,
});
