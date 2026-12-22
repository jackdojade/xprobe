/*
 * Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.7.0
 * © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
 */

/**
 * Offline Browser Processor for xprobe Standalone PWA.
 *
 * Supports offline workflows (zero server, zero cloud upload):
 *   A. Siemens VisECAD:
 *        - Full Cross-Probe: *_SCH.ccz + *_PCB.ccz (optional: BOM .xlsx, netlist)
 *        - SCH-only mode:    *_SCH.ccz (optional: BOM .xlsx, netlist)
 *        - PCB-only mode:    *_PCB.ccz (optional: BOM .xlsx, netlist)
 *   B. Generic / Original CAD set:
 *        - Full Cross-Probe: SCH .pdf + ODB++ + BOM .xlsx + netlist
 *        - SCH-only mode:    SCH .pdf + netlist (BOM .xlsx optional; visual PDF alone also supported)
 *        - PCB-only mode:    ODB++ (BOM .xlsx & netlist optional)
 *
 * Produces the exact dataset schema consumed by window.__CP_API__.loadDataset().
 */

(function (global) {
'use strict';

const INCH_TO_MM = 25.4;

const MAX_DECOMPRESSED_BYTES = 256 * 1024 * 1024;
const MAX_ARCHIVE_ENTRIES = 25000;
const MAX_PDF_DECOMPRESSED_STREAMS = 512;
const MAX_REFDES_RANGE = 5000;
const MAX_TOTAL_REFDES = 50000;
const MAX_SEXPR_DEPTH = 256;
const MAX_PDF_PAGES = 250;
const MAX_XLSX_COLS = 16384;
const MAX_XLSX_ROWS = 100000;
const MAX_XLSX_CELLS = 500000;
const MAX_3D_VERTICES = 2000000;
const MAX_3D_ACCESSOR_ELEMENTS = 6000000;
const MAX_3D_RECURSION_DEPTH = 128;
const MAX_3D_NODE_VISITS = 50000;
const MAX_3D_MATRIX_POWER = 1024;

function createResourceLimitError(message) {
  const err = new Error(message);
  err.isResourceLimitError = true;
  return err;
}

function isResourceLimitError(err) {
  return Boolean(err && err.isResourceLimitError);
}

function formatBudgetLimitMb(limit) {
  return Math.max(1, Math.round(limit / (1024 * 1024)));
}

function createDecompressionBudget(limit = MAX_DECOMPRESSED_BYTES) {
  return {
    used: 0,
    limit,
    consume(byteLength, label = 'Archive') {
      if (!Number.isFinite(byteLength) || byteLength < 0) return;
      this.used += byteLength;
      if (this.used > this.limit) {
        throw createResourceLimitError(
          `${label} exceeds maximum allowed decompressed size (${formatBudgetLimitMb(this.limit)} MB).`
        );
      }
    },
  };
}

function isDecompressionBudgetExhausted(budget) {
  if (!budget) return false;
  if (typeof budget.remaining === 'number') return budget.remaining <= 0;
  if (typeof budget.used === 'number') {
    const lim = typeof budget.limit === 'number' ? budget.limit : MAX_DECOMPRESSED_BYTES;
    return budget.used >= lim;
  }
  return false;
}

function consumeDecompressionBudget(budget, byteLength, label = 'Archive') {
  if (!budget || !Number.isFinite(byteLength) || byteLength < 0) return;
  if (typeof budget.consume === 'function') {
    budget.consume(byteLength, label);
    return;
  }
  if (typeof budget.remaining === 'number') {
    budget.remaining -= byteLength;
    if (budget.remaining < 0) {
      const lim = typeof budget.limit === 'number' ? budget.limit : MAX_DECOMPRESSED_BYTES;
      throw createResourceLimitError(
        `${label} exceeds maximum allowed decompressed size (${formatBudgetLimitMb(lim)} MB).`
      );
    }
    return;
  }
  if (typeof budget.used === 'number') {
    budget.used += byteLength;
    const lim = typeof budget.limit === 'number' ? budget.limit : MAX_DECOMPRESSED_BYTES;
    if (budget.used > lim) {
      throw createResourceLimitError(
        `${label} exceeds maximum allowed decompressed size (${formatBudgetLimitMb(lim)} MB).`
      );
    }
  }
}

function isUnsafeKey(k) {
  return k === '__proto__' || k === 'constructor' || k === 'prototype';
}

const COPPER_COLORS = [
  '#E03131', // Top Copper (KiCad Red)
  '#2F9E44', // In1 (Emerald)
  '#F08C00', // In2 (Amber)
  '#7950F2', // In3 (Violet)
  '#1098AD', // In4 (Cyan)
  '#1C7ED6', // Bottom Copper (KiCad Blue)
  '#D6336C',
  '#5C940D',
];

const DRILL_COLORS = [
  '#E8590C',
  '#C2255C',
  '#9C36B5',
  '#099268',
  '#6741D9',
  '#0B7285',
];

const MISC_LAYER_COLORS = {
  smt: '#74B816',
  smb: '#15AABF',
  'f.mask': '#74B816',
  'b.mask': '#15AABF',
  spt: '#FAB005',
  spb: '#FF6B6B',
  'f.paste': '#FAB005',
  'b.paste': '#FF6B6B',
  sst: '#FDE047',
  ssb: '#A3B86C',
  'f.silkscreen': '#FDE047',
  'b.silkscreen': '#A3B86C',
  'f.silks': '#FDE047',
  'b.silks': '#A3B86C',
  ast: '#94A3B8',
  asb: '#64748B',
  'f.fab': '#94A3B8',
  'b.fab': '#64748B',
  'f.courtyard': '#E879F9',
  'b.courtyard': '#22D3EE',
  'edge.cuts': '#EAB308',
  'tenting_front': '#A78BFA',
  'tenting_back': '#818CF8',
  'user.drawings': '#84CC16',
  'user.comments': '#FB923C',
  'user.eco1': '#38BDF8',
  'user.eco2': '#2DD4BF',
  'comp_+_top': '#F76707',
  'comp_+_bot': '#339AF0',
};

const DOC_LAYER_PALETTE = [
  '#94A3B8',
  '#A78BFA',
  '#F472B6',
  '#38BDF8',
  '#4ADE80',
  '#FBBF24',
  '#FB923C',
  '#2DD4BF',
];

function roundNum(v, ndigits = 4) {
  const f = Math.pow(10, ndigits);
  return Math.round(Number(v) * f) / f;
}

// ─────────────────────────────────────────────────────────────────────────────
// 1. Multi-Format File Discovery & Validation (VisECAD CCZ or Original 4-File Set)
// ─────────────────────────────────────────────────────────────────────────────

function guessCczRoleFromName(name) {
  const low = String(name || '').toLowerCase();
  if (/(?:^|[^a-z0-9])(sch|schematic)(?:[^a-z0-9]|$)/i.test(low)) return 'schCcz';
  if (/(?:^|[^a-z0-9])(pcb|brd|board|lay|layout)(?:[^a-z0-9]|$)/i.test(low)) return 'pcbCcz';
  return null;
}

function isGerberFileName(name) {
  return /\.(gbr|ger|gtl|gbl|gts|gbs|gto|gbo|gtp|gbp|gta|gba|gko|gml|gm\d+|gp\d+|gl\d+|g\d+|drl|xln|exc)$/i.test(String(name || ''));
}

function isPnpFileName(name) {
  const s = String(name || '').toLowerCase();
  if (/\.(pos|cpl|xy)$/i.test(s)) return true;
  if (!/\.csv$/i.test(s)) return false;
  if (/(?:^|[^a-z0-9])(bom|bill.?of.?materials|netlist)(?:[^a-z0-9]|$)/i.test(s)) return false;
  return /(?:^|[^a-z0-9])(pnp|pos|cpl|pick|place|placement|centroid|xy)(?:[^a-z0-9]|$)/i.test(s);
}

function isIgnoredDesignFile(file) {
  if (!file || !file.name) return true;
  if (file.name.startsWith('~$') || file.name.startsWith('.')) return true;
  const rel = String(file.webkitRelativePath || file.name).replace(/\\/g, '/');
  const parts = rel.split('/').filter(Boolean);
  return parts.some((p) => p === '__MACOSX' || p.startsWith('.') || p.startsWith('~$'));
}

function isGencadFileName(name) {
  return /\.(cad|gcd)$/i.test(String(name || ''));
}

function isIpc2581FileName(name) {
  return /\.(xml|cvg)$/i.test(String(name || ''));
}

function isLikelyPnpFileName(name) {
  const low = String(name || '').toLowerCase();
  if (/\.(pos|cpl|xy|xyrs)$/i.test(low)) return true;
  return /(?:^|[^a-z0-9])(pnp|cpl|pos|position|positions|placement|centroid|pick[-_\s]*(?:and[-_\s]*)?place|xy|xyrs)(?:[^a-z0-9]|$)/i.test(low);
}

function isBomFileName(name) {
  const low = String(name || '').toLowerCase();
  if (low.endsWith('.xlsx')) return true;
  if (low.endsWith('.csv') || low.endsWith('.tsv')) {
    return !isLikelyPnpFileName(low);
  }
  return false;
}

function isNativeSchFileName(name) {
  return /\.(kicad_sch|esch|sch)$/i.test(String(name || ''));
}

function isNativePcbFileName(name) {
  return /\.(kicad_pcb|epcb|brd|dsn)$/i.test(String(name || ''));
}

function isNativeCadFileName(name) {
  return isNativeSchFileName(name) || isNativePcbFileName(name);
}

function is3dModelFileName(name) {
  return /\.(glb|gltf|step|stp|stpz|stl|ply|wrl|vrml|brep|brp|xao|emn|u3d)$/i.test(String(name || ''));
}

function is3dLibFileName(name) {
  return /\.emp$/i.test(String(name || ''));
}

function isLikely3dPdfName(name) {
  return /(?:^|[^a-z0-9])3d(?:[^a-z0-9]|$)/i.test(String(name || '')) && /\.pdf$/i.test(String(name || ''));
}

async function is3dPdfFile(file) {
  if (!file || !/\.pdf$/i.test(String(file.name || ''))) return false;
  try {
    const headLen = Math.min(file.size || 0, 512 * 1024);
    const sliceBuf = typeof file.slice === 'function'
      ? await file.slice(0, headLen).arrayBuffer()
      : await file.arrayBuffer();
    const text = new TextDecoder('latin1').decode(new Uint8Array(sliceBuf));
    return /\/Subtype\s*\/(?:U3D|PRC)\b/i.test(text) || /\/Type\s*\/3D(?:View|Stream|Ref)\b/i.test(text);
  } catch (_) {
    return false;
  }
}

function discoverDesignFiles(fileList) {
  const allFiles = Array.from(fileList || []);
  if (!allFiles.length) {
    return {
      ok: false,
      mode: 'empty',
      rootFolder: '',
      directCount: 0,
      omittedCount: 0,
      files: { sch: null, odb: null, bom: null, netlist: null, schCcz: null, pcbCcz: null, model3d: null, model3dLib: null },
      cczUnknown: [],
      cceFiles: [],
      missing: ['SCH (Schematic PDF)', 'PCB (Fabrication output file)', 'BOM (.xlsx / .csv / .tsv)', 'NETLIST (Netlist file)'],
    };
  }

  const firstRel = (allFiles[0].webkitRelativePath || allFiles[0].name).replace(/\\/g, '/');
  const rootFolder = firstRel.includes('/') ? firstRel.split('/')[0] : firstRel;

  // Traverse all nested export folders while omitting hidden files/dirs, __MACOSX, and Office lockfiles
  const files = allFiles.filter((f) => !isIgnoredDesignFile(f));
  const omittedCount = allFiles.length - files.length;

  const isPowerTree = (name) => {
    const low = name.toLowerCase();
    return low.includes('powertree') || low.includes('power_tree') || low.includes('power-tree');
  };

  const nativeSchCandidates = files.filter((f) => isNativeSchFileName(f.name));
  const pdfCandidates = files.filter((f) => f.name.toLowerCase().endsWith('.pdf') && !isPowerTree(f.name));
  const pdf3dCandidate = pdfCandidates.find((f) => isLikely3dPdfName(f.name)) || null;
  const non3dPdfs = pdfCandidates.filter((f) => f !== pdf3dCandidate);
  const sch =
    nativeSchCandidates[0] ||
    non3dPdfs.find((f) => /(?:^|[^a-z])(schematic|sch)(?:[^a-z]|$)/i.test(f.name)) ||
    non3dPdfs[0] ||
    null;

  // Optional 3D model file (prefer rich named-component formats first if multiple are dropped together)
  const model3dPriority = (name) => {
    const low = String(name || '').toLowerCase();
    if (low.endsWith('.glb') || low.endsWith('.gltf')) return 1;
    if (low.endsWith('.step') || low.endsWith('.stp') || low.endsWith('.stpz')) return 2;
    if (low.endsWith('.u3d')) return 3;
    if (low.endsWith('.pdf')) return 4;
    if (low.endsWith('.wrl') || low.endsWith('.vrml')) return 5;
    if (low.endsWith('.ply')) return 6;
    if (low.endsWith('.stl')) return 7;
    if (low.endsWith('.brep') || low.endsWith('.brp') || low.endsWith('.xao')) return 8;
    if (low.endsWith('.emn')) return 9;
    return 10;
  };
  const model3dCandidates = files.filter((f) => is3dModelFileName(f.name));
  if (pdf3dCandidate) model3dCandidates.push(pdf3dCandidate);
  model3dCandidates.sort((a, b) => model3dPriority(a.name) - model3dPriority(b.name));
  const model3d = model3dCandidates[0] || null;
  const model3dLib = files.find((f) => is3dLibFileName(f.name)) || null;

  // PCB / Fabrication output file: native open EDA PCB (.kicad_pcb, .brd, .epcb, .dsn), unambiguous ODB++ archives,
  // GenCAD, or loose Gerber/Excellon + PnP set.
  // .zip and .xml/.cvg candidates are classified by content sniffing via sniffNativeCadFormat() / detectFabricationFormat().
  const isLikelyNetlistXmlName = (name) =>
    /\.xml$/i.test(String(name || '')) &&
    /(?:netlist|kicad|schematic|sch)/i.test(String(name || '')) &&
    !/(?:ipc|2581|pcb|board|brd)/i.test(String(name || ''));
  let odb =
    files.find((f) => isNativePcbFileName(f.name)) ||
    files.find((f) => /\.(tgz|tar\.gz|tar|odb)$/i.test(f.name)) ||
    files.find((f) => isGencadFileName(f.name)) ||
    null;

  if (!odb) {
    const gerberLoose = files.filter((f) => isGerberFileName(f.name));
    if (gerberLoose.length > 0) {
      const pnpLoose = files.filter((f) => !isGerberFileName(f.name) && isPnpFileName(f.name));
      const combinedLoose = pnpLoose.length ? [...gerberLoose, ...pnpLoose] : gerberLoose;
      if (combinedLoose.length === 1) {
        odb = combinedLoose[0];
      } else {
        odb = {
          name: `${rootFolder || 'gerber'}_gerber_set (${combinedLoose.length} files)`,
          isGerberSet: true,
          files: combinedLoose,
          size: combinedLoose.reduce((acc, gf) => acc + (gf.size || 0), 0),
        };
      }
    }
  }

  const bomCandidates = files.filter((f) => isBomFileName(f.name));
  const bomPriority = (name) => {
    const low = String(name || '').toLowerCase();
    const isXlsx = low.endsWith('.xlsx');
    const hasBomName = low.includes('bom');
    if (isXlsx && hasBomName) return 1;
    if (!isXlsx && hasBomName) return 2;
    if (isXlsx) return 3;
    return 4;
  };
  bomCandidates.sort((a, b) => bomPriority(a.name) - bomPriority(b.name));
  const bom = bomCandidates[0] || null;

  const allegroDatFiles = files.filter((f) => /^pstx?(?:net|prt|chip)\.dat$/i.test(f.name));
  let netlist = null;
  if (allegroDatFiles.length > 1) {
    netlist = {
      name: `${rootFolder || 'allegro'}_dat_bundle (${allegroDatFiles.length} files)`,
      isNetlistBundle: true,
      format: 'allegro_dat',
      files: allegroDatFiles,
      size: allegroDatFiles.reduce((acc, df) => acc + (df.size || 0), 0),
    };
  } else if (allegroDatFiles.length === 1) {
    netlist = allegroDatFiles[0];
  } else {
    netlist =
      files.find((f) => /\.(edn|edf|net|frp|asc|tel|d356|356|ipc|cir|sp|spi)$/i.test(f.name)) ||
      files.find((f) => f !== odb && isLikelyNetlistXmlName(f.name)) ||
      null;
  }

  const cczCandidates = files.filter((f) => /\.(ccz|cc)$/i.test(f.name));
  let schCcz = null;
  let pcbCcz = null;
  const cczUnknown = [];
  for (const f of cczCandidates) {
    const role = guessCczRoleFromName(f.name);
    if (role === 'schCcz' && !schCcz) schCcz = f;
    else if (role === 'pcbCcz' && !pcbCcz) pcbCcz = f;
    else cczUnknown.push(f);
  }

  const cceFiles = files.filter((f) => /\.cce$/i.test(f.name));

  const isNativeSch = Boolean(sch && isNativeSchFileName(sch.name));
  const isNativePcb = Boolean(odb && isNativePcbFileName(odb.name));
  const isVisecad = Boolean(schCcz || pcbCcz || cczUnknown.length);
  const missing = [];
  if (isVisecad) {
    if (!schCcz) missing.push('SCH CCZ (*_SCH.ccz)');
    if (!pcbCcz) missing.push('PCB CCZ (*_PCB.ccz)');
  } else {
    if (!sch) missing.push('SCH (KiCad / EAGLE / EasyEDA / PDF)');
    if (!odb) missing.push('PCB (KiCad / EAGLE / EasyEDA / Specctra / Fabrication output)');
    if (!sch && !odb) {
      if (!bom) missing.push('BOM (*.xlsx, *.csv, *.tsv)');
      if (!netlist) missing.push('NETLIST (Netlist file)');
    } else if (sch && !odb && !netlist && !isNativeSch) {
      missing.push('NETLIST (Netlist file)');
    }
  }

  let singleMode = null;
  if (isVisecad) {
    if (schCcz && !pcbCcz) singleMode = 'visecad-sch';
    else if (pcbCcz && !schCcz) singleMode = 'visecad-pcb';
  } else {
    if (sch && !odb) {
      if (isNativeSch) singleMode = 'native-sch';
      else if (netlist) singleMode = 'original-sch';
    } else if (odb && !sch) singleMode = isNativePcb ? 'native-pcb' : 'original-pcb';
    else if (model3d && !sch && !odb) singleMode = 'model-3d';
  }

  return {
    ok: missing.length === 0,
    isFullCrossProbe: missing.length === 0,
    singleMode,
    hasSch: Boolean(schCcz || sch),
    hasPcb: Boolean(pcbCcz || odb),
    has3d: Boolean(model3d),
    isNativeSch,
    isNativePcb,
    mode: isVisecad ? 'visecad' : (isNativeSch || isNativePcb ? 'native' : 'original'),
    rootFolder,
    directCount: files.length,
    omittedCount,
    files: { sch, odb, bom, netlist, schCcz, pcbCcz, model3d, model3dLib },
    cczUnknown,
    cceFiles,
    missing,
  };
}

function inferDesignId(schName, edifName, bomName, pcbName = '', model3dName = '') {
  const stripExt = (n) => String(n || '').replace(/\.[^.]+$/, '');
  const candidates = [
    [stripExt(schName), /^(?:SCHEMATIC|SCH)[-_]+|[-_]+(?:SCHEMATIC|SCH)$/gi],
    [stripExt(pcbName), /^(?:PCB|BRD|BOARD|ODB)[-_]+|[-_]+(?:PCB|BRD|BOARD|ODB)$/gi],
    [stripExt(edifName), /^(?:NETLIST|NET|EDIF)[-_]+/i],
    [stripExt(bomName), /^BOM[-_]+/i],
    [stripExt(model3dName), /^(?:3D)[-_]+|[-_]+(?:3D)$/gi],
  ];
  for (const [stem, re] of candidates) {
    const cleaned = stem.replace(re, '').replace(/^[-_\s]+|[-_\s]+$/g, '');
    if (cleaned) return cleaned;
  }
  return stripExt(schName) || stripExt(pcbName) || stripExt(model3dName) || 'DESIGN';
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. Native Browser Decompression Helpers (GZIP + TAR + ZIP)
// ─────────────────────────────────────────────────────────────────────────────

async function decompressStreamBytes(uint8, format, budget = null, label = 'Archive') {
  if (typeof DecompressionStream === 'undefined') {
    throw new Error('This browser does not support DecompressionStream. Please use a modern Chromium/Edge/Safari/Firefox browser.');
  }
  if (budget && uint8 && uint8.byteLength > 0 && isDecompressionBudgetExhausted(budget)) {
    const lim = typeof budget.limit === 'number' ? budget.limit : MAX_DECOMPRESSED_BYTES;
    throw createResourceLimitError(
      `${label} exceeds maximum allowed decompressed size (${formatBudgetLimitMb(lim)} MB).`
    );
  }
  const ds = new DecompressionStream(format);
  const writer = ds.writable.getWriter();
  writer.write(uint8).catch(() => {});
  writer.close().catch(() => {});
  const chunks = [];
  const reader = ds.readable.getReader();
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (budget) {
      try {
        consumeDecompressionBudget(budget, value.byteLength, label);
      } catch (err) {
        await reader.cancel().catch(() => {});
        await writer.abort().catch(() => {});
        throw err;
      }
    } else if (total > MAX_DECOMPRESSED_BYTES) {
      await reader.cancel().catch(() => {});
      await writer.abort().catch(() => {});
      throw createResourceLimitError(`${label} exceeds maximum allowed decompressed size (256 MB).`);
    }
    chunks.push(value);
  }
  const out = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    out.set(c, offset);
    offset += c.byteLength;
  }
  return out;
}

function isZlibHeader(b) {
  return Boolean(b && b.length >= 2 && (b[0] & 0x0f) === 0x08 && (b[0] >> 4) <= 7 && (((b[0] << 8) | b[1]) % 31) === 0);
}

function decompressUnixLzw(bytes, budget = null, label = 'Archive') {
  if (!bytes || bytes.length < 3 || bytes[0] !== 0x1f || bytes[1] !== 0x9d) throw new Error(`${label}: Invalid .Z LZW header.`);
  if (budget && bytes.byteLength > 0 && isDecompressionBudgetExhausted(budget)) {
    throw createResourceLimitError(`${label} exceeds maximum allowed decompressed size (${formatBudgetLimitMb(typeof budget.limit === 'number' ? budget.limit : MAX_DECOMPRESSED_BYTES)} MB).`);
  }
  const fl = bytes[2], maxBits = fl & 0x1f, blk = (fl & 0x80) !== 0;
  if ((fl & 0x60) !== 0 || maxBits < 9 || maxBits > 16) throw new Error(`${label}: Unsupported .Z LZW flags.`);
  if (bytes.length === 3) return new Uint8Array(0);
  const maxMax = 1 << maxBits, pref = new Int32Array(maxMax), suff = new Uint8Array(maxMax), stk = new Uint8Array(maxMax);
  for (let i = 0; i < 256; i++) suff[i] = i;
  let nb = 9, mc = 511, fe = blk ? 257 : 256, cf = false, pos = 3, bo = 0, bs = 0;
  const len = bytes.length, gb = new Uint8Array(16);
  const getCode = () => {
    if (cf || bo >= bs || fe > mc) {
      if (fe > mc) { nb++; mc = nb === maxBits ? maxMax : ((1 << nb) - 1); }
      if (cf) { nb = 9; mc = 511; cf = false; }
      if (pos >= len) return -1;
      const av = Math.min(nb, len - pos);
      for (let i = 0; i < av; i++) gb[i] = bytes[pos + i];
      pos += av; bo = 0; bs = (av << 3) - (nb - 1);
      if (bs <= 0) return -1;
    }
    let r = bo, b = nb, bp = r >> 3;
    r &= 7;
    let c = gb[bp++] >> r, sh = 8 - r;
    b -= sh;
    if (b >= 8) { c |= gb[bp++] << sh; sh += 8; b -= 8; }
    if (b > 0) c |= (gb[bp] & ((1 << b) - 1)) << sh;
    bo += nb;
    return c;
  };
  const CH = 65536, chunks = [];
  let cur = new Uint8Array(CH), cp = 0, tot = 0;
  const flush = () => {
    if (!cp) return;
    const sl = cp === CH ? cur : cur.subarray(0, cp);
    if (budget) consumeDecompressionBudget(budget, sl.byteLength, label);
    else if (tot > MAX_DECOMPRESSED_BYTES) throw createResourceLimitError(`${label} exceeds maximum allowed decompressed size (256 MB).`);
    chunks.push(sl); cur = new Uint8Array(CH); cp = 0;
  };
  const emit = (b) => {
    cur[cp++] = b;
    if (++tot && cp === CH) flush();
    else if (!budget && tot > MAX_DECOMPRESSED_BYTES) throw createResourceLimitError(`${label} exceeds maximum allowed decompressed size (256 MB).`);
  };
  let old = getCode();
  if (old < 0) return new Uint8Array(0);
  if (old >= 256) throw new Error(`${label}: Corrupt .Z LZW stream.`);
  let fin = old;
  emit(fin);
  while (true) {
    let code = getCode();
    if (code < 0) break;
    if (code === 256 && blk) { pref.fill(0, 0, 256); cf = true; fe = 256; code = getCode(); if (code < 0) break; }
    const inc = code;
    let sp = 0;
    if (code >= fe) {
      if (code > fe) throw new Error(`${label}: Corrupt .Z LZW code.`);
      stk[sp++] = fin; code = old;
    }
    while (code >= 256) {
      if (sp >= maxMax) throw new Error(`${label}: Corrupt .Z LZW cycle.`);
      stk[sp++] = suff[code]; code = pref[code];
    }
    fin = suff[code]; stk[sp++] = fin;
    while (sp > 0) emit(stk[--sp]);
    if (fe < maxMax) { pref[fe] = old; suff[fe] = fin; fe++; }
    old = inc;
  }
  flush();
  const out = new Uint8Array(tot);
  let off = 0;
  for (const c of chunks) { out.set(c, off); off += c.byteLength; }
  return out;
}

async function decompressOdbMemberBytes(bytes, memberName, budget = null) {
  if (!bytes || !bytes.byteLength) return bytes;
  const label = `ODB++ member "${memberName}"`;
  if (bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b) return await decompressStreamBytes(bytes, 'gzip', budget, label);
  if (bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x9d) return decompressUnixLzw(bytes, budget, label);
  if (isZlibHeader(bytes)) return await decompressStreamBytes(bytes, 'deflate', budget, label);
  if (/\.z$/i.test(memberName)) {
    try { return await decompressStreamBytes(bytes, 'gzip', budget, label); } catch (err) { if (isResourceLimitError(err)) throw err; }
  }
  return bytes;
}

function readAscii(bytes, start, len) {
  let end = start;
  const max = Math.min(start + len, bytes.length);
  while (end < max && bytes[end] !== 0) end++;
  let s = '';
  for (let i = start; i < end; i++) s += String.fromCharCode(bytes[i]);
  return s;
}

function parseTar(bytes) {
  const entries = new Map();
  let offset = 0;
  const n = bytes.length;
  let paxPath = null;
  let gnuLongName = null;

  while (offset + 512 <= n) {
    // Check for empty 512-byte EOF block
    let allZero = true;
    for (let i = 0; i < 512; i++) {
      if (bytes[offset + i] !== 0) {
        allZero = false;
        break;
      }
    }
    if (allZero) break;

    const nameRaw = readAscii(bytes, offset, 100);
    const sizeStr = readAscii(bytes, offset + 124, 12).trim();
    if (sizeStr && !/^[0-7]+$/.test(sizeStr)) {
      throw new Error('Invalid TAR entry size');
    }
    const typeFlag = String.fromCharCode(bytes[offset + 156]);
    const prefix = readAscii(bytes, offset + 345, 155);
    const size = sizeStr ? parseInt(sizeStr, 8) : 0;
    if (!Number.isFinite(size) || size < 0) {
      throw new Error('Invalid TAR entry size');
    }
    const dataStart = offset + 512;
    if (dataStart > n || size > n - dataStart) {
      throw new Error('Truncated or out-of-bounds TAR entry');
    }
    const dataEnd = dataStart + size;

    if (typeFlag === 'L') {
      gnuLongName = new TextDecoder('utf-8').decode(bytes.subarray(dataStart, dataEnd)).replace(/\0+$/, '');
    } else if (typeFlag === 'x') {
      const paxText = new TextDecoder('utf-8').decode(bytes.subarray(dataStart, dataEnd));
      const m = paxText.match(/\d+\s+path=([^\n]+)/);
      if (m) paxPath = m[1];
    } else if (typeFlag === '0' || typeFlag === '\0' || typeFlag === '') {
      let fullName = paxPath || gnuLongName || (prefix ? `${prefix}/${nameRaw}` : nameRaw);
      paxPath = null;
      gnuLongName = null;
      fullName = normalizeMemberPath(fullName);
      if (fullName) {
        if (entries.size >= MAX_ARCHIVE_ENTRIES) {
          throw new Error(`Archive exceeds maximum entry count (${MAX_ARCHIVE_ENTRIES}).`);
        }
        entries.set(fullName, bytes.subarray(dataStart, dataEnd));
      }
    } else {
      paxPath = null;
      gnuLongName = null;
    }

    const padded = Math.ceil(size / 512) * 512;
    const nextOffset = dataStart + padded;
    if (nextOffset <= offset) {
      throw new Error('Invalid TAR offset progression');
    }
    offset = nextOffset;
  }
  return entries;
}

async function parseZip(buffer) {
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  const n = bytes.length;

  // Locate End of Central Directory (0x06054b50)
  let eocd = -1;
  const minPos = Math.max(0, n - 65557);
  for (let i = n - 22; i >= minPos; i--) {
    if (
      bytes[i] === 0x50 &&
      bytes[i + 1] === 0x4b &&
      bytes[i + 2] === 0x05 &&
      bytes[i + 3] === 0x06
    ) {
      eocd = i;
      break;
    }
  }
  if (eocd < 0) throw new Error('Invalid ZIP file (EOCD header not found)');

  const cdEntries = view.getUint16(eocd + 10, true);
  if (cdEntries > MAX_ARCHIVE_ENTRIES) {
    throw createResourceLimitError(`ZIP archive exceeds maximum entry count (${MAX_ARCHIVE_ENTRIES}).`);
  }
  let cdOffset = view.getUint32(eocd + 16, true);
  const decoder = new TextDecoder('utf-8');
  const entries = new Map();
  const memberRanges = [];
  const seenLocalHeaders = new Set();

  for (let idx = 0; idx < cdEntries; idx++) {
    if (cdOffset + 46 > n) break;
    if (view.getUint32(cdOffset, true) !== 0x02014b50) break;
    const method = view.getUint16(cdOffset + 10, true);
    const compSize = view.getUint32(cdOffset + 20, true);
    const nameLen = view.getUint16(cdOffset + 28, true);
    const extraLen = view.getUint16(cdOffset + 30, true);
    const commentLen = view.getUint16(cdOffset + 32, true);
    const localHeaderOffset = view.getUint32(cdOffset + 42, true);

    if (cdOffset + 46 + nameLen > n) {
      throw new Error('Truncated ZIP central directory entry');
    }
    const name = decoder.decode(bytes.subarray(cdOffset + 46, cdOffset + 46 + nameLen));
    cdOffset += 46 + nameLen + extraLen + commentLen;

    if (name.endsWith('/')) continue;

    // Read local file header to find exact data start
    if (localHeaderOffset + 30 > n) continue;
    if (view.getUint32(localHeaderOffset, true) !== 0x04034b50) continue;
    const lhNameLen = view.getUint16(localHeaderOffset + 26, true);
    const lhExtraLen = view.getUint16(localHeaderOffset + 28, true);
    const dataStart = localHeaderOffset + 30 + lhNameLen + lhExtraLen;
    if (dataStart > n || compSize > n - dataStart) {
      throw new Error(`Truncated ZIP member: ${name}`);
    }
    const dataEnd = dataStart + compSize;
    if (seenLocalHeaders.has(localHeaderOffset)) {
      throw createResourceLimitError(
        `Invalid ZIP archive: overlapping member entries reuse local header offset ${localHeaderOffset} ("${name}").`
      );
    }
    seenLocalHeaders.add(localHeaderOffset);
    memberRanges.push({ start: localHeaderOffset, end: dataEnd, name });
    const compBytes = bytes.subarray(dataStart, dataEnd);

    const norm = normalizeMemberPath(name);
    entries.set(norm, { method, compBytes });
  }

  // Reject any overlapping [localHeaderOffset, dataEnd) member byte ranges
  if (memberRanges.length > 1) {
    memberRanges.sort((a, b) => a.start - b.start || a.end - b.end);
    for (let i = 1; i < memberRanges.length; i++) {
      if (memberRanges[i].start < memberRanges[i - 1].end) {
        throw createResourceLimitError(
          `Invalid ZIP archive: overlapping member byte ranges ("${memberRanges[i - 1].name}" and "${memberRanges[i].name}").`
        );
      }
    }
  }

  const budget = createDecompressionBudget(MAX_DECOMPRESSED_BYTES);

  return {
    names: Array.from(entries.keys()),
    async readBytes(normName) {
      const e = entries.get(normName);
      if (!e) return null;
      if (e.method === 0) {
        budget.consume(e.compBytes.byteLength, 'ZIP archive');
        return e.compBytes;
      }
      if (e.method === 8) {
        return await decompressStreamBytes(e.compBytes, 'deflate-raw', budget, 'ZIP archive');
      }
      throw new Error(`Unsupported ZIP compression method ${e.method} for ${normName}`);
    },
    async readText(normName) {
      const b = await this.readBytes(normName);
      return b ? decoder.decode(b) : null;
    },
  };
}

const ZIP_DECOMPRESS_CONCURRENCY = 8;

async function mapWithConcurrency(items, limit, worker) {
  const len = items.length;
  if (!len) return [];
  const concurrency = Math.min(len, Math.max(1, Math.floor(limit) || ZIP_DECOMPRESS_CONCURRENCY));
  const results = new Array(len);
  let nextIdx = 0;
  let failed = false;
  const runWorker = async () => {
    while (!failed) {
      const idx = nextIdx++;
      if (idx >= len) break;
      try {
        results[idx] = await worker(items[idx], idx);
      } catch (err) {
        failed = true;
        throw err;
      }
    }
  };
  const workers = new Array(concurrency);
  for (let i = 0; i < concurrency; i++) workers[i] = runWorker();
  await Promise.all(workers);
  return results;
}

// ─────────────────────────────────────────────────────────────────────────────
// 3. ODB++ Parser (JS port of scripts/toolkit/odb_parser.py)
// ─────────────────────────────────────────────────────────────────────────────

function normalizeMemberPath(name) {
  let norm = String(name || '').replace(/\\/g, '/').trim();
  while (norm.startsWith('./')) norm = norm.slice(2);
  return norm.replace(/^\/+/, '');
}

// Returns arc points strictly after (xs, ys) up to and including (xe, ye).
// Standalone callers that do not already hold [xs, ys] must prepend it.
function interpolateArc(xs, ys, xe, ye, xc, yc, cw, maxSegDeg = 12.0) {
  const r = Math.hypot(xs - xc, ys - yc);
  if (r < 1e-6) return [[roundNum(xe), roundNum(ye)]];
  const a0 = Math.atan2(ys - yc, xs - xc);
  const a1 = Math.atan2(ye - yc, xe - xc);
  let sweep;
  if (cw) {
    sweep = a0 - a1;
    if (sweep <= 1e-9) sweep += 2 * Math.PI;
    if (Math.hypot(xs - xe, ys - ye) < 1e-5) sweep = 2 * Math.PI;
    const steps = Math.max(2, Math.ceil(((sweep * 180) / Math.PI) / maxSegDeg));
    const pts = [];
    for (let i = 1; i <= steps; i++) {
      const ang = a0 - sweep * (i / steps);
      pts.push([roundNum(xc + r * Math.cos(ang)), roundNum(yc + r * Math.sin(ang))]);
    }
    return pts;
  }
  sweep = a1 - a0;
  if (sweep <= 1e-9) sweep += 2 * Math.PI;
  if (Math.hypot(xs - xe, ys - ye) < 1e-5) sweep = 2 * Math.PI;
  const steps = Math.max(2, Math.ceil(((sweep * 180) / Math.PI) / maxSegDeg));
  const pts = [];
  for (let i = 1; i <= steps; i++) {
    const ang = a0 + sweep * (i / steps);
    pts.push([roundNum(xc + r * Math.cos(ang)), roundNum(yc + r * Math.sin(ang))]);
  }
  return pts;
}

function detectOdbUnitsIsMm(lines) {
  const limit = Math.min(40, lines.length);
  for (let i = 0; i < limit; i++) {
    const t = lines[i].trim().toUpperCase();
    if (t === 'U MM' || t === 'UNITS=MM') return true;
    if (t === 'U INCH' || t === 'UNITS=INCH') return false;
  }
  return false;
}

function sampleArcPoints(r, a0, a1, maxSegDeg = 12.0) {
  const sw = a1 - a0, n = Math.max(2, Math.ceil((Math.abs(sw) * 180) / Math.PI / maxSegDeg)), pts = [];
  for (let i = 0; i <= n; i++) { const a = a0 + sw * (i / n); pts.push([roundNum(r * Math.cos(a)), roundNum(r * Math.sin(a))]); }
  return pts;
}

function buildRectPoints(hw, hh) {
  const x0 = roundNum(-hw), x1 = roundNum(hw), y0 = roundNum(-hh), y1 = roundNum(hh);
  return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]];
}

function buildObroundPoints(w, h, segs = 16) {
  const pts = [], hz = w >= h, r = (hz ? h : w) * 0.5, c = (hz ? w : h) * 0.5 - r;
  for (let s = 0; s < 2; s++) {
    const a0 = hz ? (s ? Math.PI * 0.5 : -Math.PI * 0.5) : (s ? Math.PI : 0), off = s ? -c : c;
    for (let i = 0; i <= segs; i++) {
      const a = a0 + (Math.PI * i) / segs, cx = r * Math.cos(a), sy = r * Math.sin(a);
      pts.push(hz ? [roundNum(off + cx), roundNum(sy)] : [roundNum(cx), roundNum(off + sy)]);
    }
  }
  if (pts.length) pts.push([pts[0][0], pts[0][1]]);
  return pts;
}

function squareCornersBetween(a0, a1) {
  const cs = [], q = Math.PI * 0.25, h = Math.PI * 0.5;
  for (let k = Math.ceil((a0 - q) / h); k <= Math.floor((a1 - q) / h); k++) { const a = q + k * h; if (a > a0 + 1e-6 && a < a1 - 1e-6) cs.push(a); }
  return cs;
}

function buildThermalSurfaces(od, id, angDeg, spokes, gap, outSq, inRnd) {
  const ro = od * 0.5, ri = id * 0.5;
  if (ro <= 0 || ri <= 0 || ri >= ro) return [];
  const n = Math.max(1, Math.round(spokes)), step = (2 * Math.PI) / n, base = (angDeg * Math.PI) / 180;
  const gO = gap > 0 ? Math.asin(Math.min(0.999, (gap * 0.5) / ro)) : 0;
  const gI = gap > 0 ? Math.asin(Math.min(0.999, (gap * 0.5) / ri)) : 0;
  const sq = (a, h) => { const c = Math.cos(a), s = Math.sin(a), r = h / Math.max(Math.abs(c), Math.abs(s)); return [roundNum(r * c), roundNum(r * s)]; };
  const sfs = [];
  for (let k = 0; k < n; k++) {
    const a0 = base + k * step + gO, a1 = base + (k + 1) * step - gO;
    if (a1 <= a0 + 1e-5) continue;
    const b0 = base + k * step + gI, b1 = base + (k + 1) * step - gI;
    const pts = outSq ? [a0, ...squareCornersBetween(a0, a1), a1].map((a) => sq(a, ro)) : sampleArcPoints(ro, a0, a1);
    if (b1 <= b0 + 1e-5) { const m = (a0 + a1) * 0.5; pts.push(inRnd ? [roundNum(ri * Math.cos(m)), roundNum(ri * Math.sin(m))] : sq(m, ri)); }
    else if (inRnd) for (const p of sampleArcPoints(ri, b1, b0)) pts.push(p);
    else for (const b of [b0, ...squareCornersBetween(b0, b1), b1].reverse()) pts.push(sq(b, ri));
    pts.push([pts[0][0], pts[0][1]]);
    sfs.push([{ i: 1, pts }]);
  }
  return sfs;
}

function parseStandardSymbol(name, isMm) {
  const sc = isMm ? 0.001 : INCH_TO_MM / 1000.0, s = name.trim(), R = roundNum;
  let m;
  const F = (i) => parseFloat(m[i]) * sc;
  if ((m = s.match(/^r(\d+(?:\.\d+)?)$/i))) { const d = R(F(1)); return { t: 'c', w: d, h: d }; }
  if ((m = s.match(/^s(\d+(?:\.\d+)?)$/i))) { const w = R(F(1)); return { t: 'r', w, h: w }; }
  if ((m = s.match(/^rect(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)(?:x[rc]\d+(?:\.\d+)?(?:x\d+)?)?$/i))) return { t: 'r', w: R(F(1)), h: R(F(2)) };
  if ((m = s.match(/^oval(?:_[hv])?(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)$/i))) return { t: 'o', w: R(F(1)), h: R(F(2)) };
  if ((m = s.match(/^donut_[rs](\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)$/i))) {
    const od = F(1), id = F(2);
    return id > 0 && id < od ? { t: 'd', w: R(od), h: R(id) } : { t: 'c', w: R(od), h: R(od) };
  }
  if ((m = s.match(/^(thr|ths|s_tho|s_ths|sr_ths)(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)x(-?\d+(?:\.\d+)?)x(\d+)x(\d+(?:\.\d+)?)$/i))) {
    const k = m[1].toLowerCase(), od = F(2), id = F(3), ang = parseFloat(m[4]), sp = parseInt(m[5], 10), gap = F(6);
    if (sp <= 0 || gap <= 0) return id > 0 && id < od ? { t: 'd', w: R(od), h: R(id) } : { t: 'c', w: R(od), h: R(od) };
    const isR = k === 'thr' || k === 'ths';
    const surfaces = buildThermalSurfaces(od, id, ang, sp, gap, !isR, isR || k === 'sr_ths');
    return surfaces.length ? { t: 'poly', w: R(od), h: R(od), surfaces } : { t: 'd', w: R(od), h: R(Math.max(0, Math.min(id, od))) };
  }
  if ((m = s.match(/^(oct|hex_l|hex_s)(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)$/i))) {
    const k = m[1].toLowerCase(), w = F(2), h = F(3), hw = w * 0.5, hh = h * 0.5, r = F(4);
    const c = k === 'oct' ? Math.min(r, hw, hh) : Math.min(r, k === 'hex_l' ? hw : hh);
    const raw = k === 'oct'
      ? [[-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c], [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c], [-hw + c, -hh]]
      : k === 'hex_l'
        ? [[-hw, 0], [-hw + c, -hh], [hw - c, -hh], [hw, 0], [hw - c, hh], [-hw + c, hh], [-hw, 0]]
        : [[0, -hh], [hw, -hh + c], [hw, hh - c], [0, hh], [-hw, hh - c], [-hw, -hh + c], [0, -hh]];
    return { t: 'poly', w: R(w), h: R(h), surfaces: [[{ i: 1, pts: raw.map(([x, y]) => [R(x), R(y)]) }]] };
  }
  if ((m = s.match(/^(tri|el)(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)$/i))) {
    const w = F(2), h = F(3), hw = w * 0.5, hh = h * 0.5;
    let pts;
    if (m[1].toLowerCase() === 'tri') pts = [[R(-hw), R(-hh)], [R(hw), R(-hh)], [0, R(hh)], [R(-hw), R(-hh)]];
    else { pts = []; for (let i = 0; i <= 32; i++) { const a = (2 * Math.PI * i) / 32; pts.push([R(hw * Math.cos(a)), R(hh * Math.sin(a))]); } }
    return { t: 'poly', w: R(w), h: R(h), surfaces: [[{ i: 1, pts }]] };
  }
  if ((m = s.match(/^(bfr|bfs)(\d+(?:\.\d+)?)$/i))) {
    const d = F(2), r = d * 0.5, isR = m[1].toLowerCase() === 'bfr', rr = R(r);
    const q1 = isR ? [[0, 0], ...sampleArcPoints(r, 0, Math.PI * 0.5), [0, 0]] : [[0, 0], [rr, 0], [rr, rr], [0, rr], [0, 0]];
    const q3 = isR ? [[0, 0], ...sampleArcPoints(r, Math.PI, Math.PI * 1.5), [0, 0]] : [[0, 0], [-rr, 0], [-rr, -rr], [0, -rr], [0, 0]];
    return { t: 'poly', w: R(d), h: R(d), surfaces: [[{ i: 1, pts: q1 }], [{ i: 1, pts: q3 }]] };
  }
  if ((m = s.match(/^(rc_donut|donut_rc|oval_donut|donut_o)(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)(?:x[rc]\d+(?:\.\d+)?(?:x\d+)?)?$/i))) {
    const isO = !m[1].toLowerCase().includes('rc'), ow = F(2), oh = F(3), lw = F(4);
    const mk = (w, h) => (isO ? buildObroundPoints(w, h) : buildRectPoints(w * 0.5, h * 0.5));
    const cs = [{ i: 1, pts: mk(ow, oh) }];
    if (ow - 2 * lw > 1e-5 && oh - 2 * lw > 1e-5) cs.push({ i: 0, pts: mk(ow - 2 * lw, oh - 2 * lw) });
    return { t: 'poly', w: R(ow), h: R(oh), surfaces: [cs] };
  }
  return { t: 'custom', name: s };
}

function parseSurfaceContours(lines, startIdx, unitScale) {
  const contours = [];
  let curPts = null;
  let curIsland = true;
  let i = startIdx + 1;
  const n = lines.length;
  while (i < n) {
    const ln = lines[i].trim();
    if (ln === 'SE') return [contours, i];
    if (ln.startsWith('OB ')) {
      const parts = ln.split(/\s+/);
      const x = parseFloat(parts[1]) * unitScale;
      const y = parseFloat(parts[2]) * unitScale;
      curIsland = parts.length < 4 || parts[3] === 'I';
      curPts = [[roundNum(x), roundNum(y)]];
    } else if (ln.startsWith('OS ') && curPts !== null) {
      const parts = ln.split(/\s+/);
      curPts.push([roundNum(parseFloat(parts[1]) * unitScale), roundNum(parseFloat(parts[2]) * unitScale)]);
    } else if (ln.startsWith('OC ') && curPts !== null) {
      const parts = ln.split(/\s+/);
      const xe = parseFloat(parts[1]) * unitScale;
      const ye = parseFloat(parts[2]) * unitScale;
      const xc = parseFloat(parts[3]) * unitScale;
      const yc = parseFloat(parts[4]) * unitScale;
      const cw = parts[5] === 'Y';
      const [xs, ys] = curPts[curPts.length - 1];
      const arcPts = interpolateArc(xs, ys, xe, ye, xc, yc, cw);
      for (const p of arcPts) curPts.push(p);
    } else if (ln === 'OE' && curPts !== null) {
      if (curPts.length >= 3) {
        contours.push({ i: curIsland ? 1 : 0, pts: curPts });
      }
      curPts = null;
    }
    i++;
  }
  return [contours, i];
}

function isCenteredAxisRectContour(cs) {
  if (!cs || cs.length !== 1 || cs[0].i !== 1) return false;
  const raw = cs[0].pts;
  if (!raw || raw.length < 4 || raw.length > 5) return false;
  const pts = raw.length === 5 && Math.abs(raw[0][0] - raw[4][0]) < 1e-4 && Math.abs(raw[0][1] - raw[4][1]) < 1e-4 ? raw.slice(0, 4) : raw;
  if (pts.length !== 4) return false;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of pts) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (Math.abs(x0 + x1) > 1e-3 || Math.abs(y0 + y1) > 1e-3 || x1 - x0 <= 1e-4 || y1 - y0 <= 1e-4) return false;
  return pts.every(([x, y]) => (Math.abs(x - x0) < 1e-3 || Math.abs(x - x1) < 1e-3) && (Math.abs(y - y0) < 1e-3 || Math.abs(y - y1) < 1e-3));
}

function transformContoursLocal(cs, ox, oy, rot, mx) {
  return cs.map((c) => ({ i: c.i, pts: c.pts.map(([lx, ly]) => { const [rx, ry] = rotatePoint(lx, ly, rot, mx); return [roundNum(ox + rx), roundNum(oy + ry)]; }) }));
}

function parseCustomSymbol(text) {
  const lines = text.split(/\r?\n/), isMm = detectOdbUnitsIsMm(lines), sc = isMm ? 1.0 : INCH_TO_MM;
  const st = new Map(), surfaces = [], pads = [], segs = [], arcs = [];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const exp = (x, y, r = 0) => {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    if (x - r < x0) x0 = x - r; if (x + r > x1) x1 = x + r;
    if (y - r < y0) y0 = y - r; if (y + r > y1) y1 = y + r;
  };
  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i].trim();
    if (!ln) continue;
    const semi = ln.indexOf(';'), h = (semi >= 0 ? ln.slice(0, semi) : ln).trim().split(/\s+/);
    const F = (k) => parseFloat(h[k]) * sc;
    if (ln[0] === '$' && h.length >= 2) {
      const idx = parseInt(h[0].slice(1), 10);
      if (!Number.isNaN(idx)) st.set(idx, parseStandardSymbol(h[1], isMm));
    } else if (ln.startsWith('S ')) {
      const [cs, nextI] = parseSurfaceContours(lines, i, sc);
      i = nextI;
      if ((h.length <= 1 || h[1] === 'P') && cs.length) {
        surfaces.push(cs);
        for (const c of cs) for (const [px, py] of c.pts) exp(px, py);
      }
    } else if (ln.startsWith('P ') && h.length >= 7 && h[4] === 'P') {
      const px = F(1), py = F(2), [rot, mx] = parseOrient(h.slice(6));
      const sym = st.get(parseInt(h[3], 10)) || { t: 'c', w: 0.2, h: 0.2 };
      if (sym.t === 'poly' && sym.surfaces) {
        for (const sf of sym.surfaces) {
          const xf = transformContoursLocal(sf, px, py, rot, mx);
          surfaces.push(xf);
          for (const c of xf) for (const [cx, cy] of c.pts) exp(cx, cy);
        }
      } else if (sym.t !== 'custom') {
        pads.push({ x: px, y: py, t: sym.t, w: sym.w, h: sym.h, rot, mirrorX: mx });
        exp(px, py, Math.max(sym.w, sym.h) * 0.5);
      }
    } else if (ln.startsWith('L ') && h.length >= 7 && h[6] === 'P') {
      const xs = F(1), ys = F(2), xe = F(3), ye = F(4), w = (st.get(parseInt(h[5], 10)) || { w: 0.1 }).w || 0.1;
      segs.push({ xs, ys, xe, ye, w }); exp(xs, ys, w * 0.5); exp(xe, ye, w * 0.5);
    } else if (ln.startsWith('A ') && h.length >= 10 && h[8] === 'P') {
      const xs = F(1), ys = F(2), xe = F(3), ye = F(4), xc = F(5), yc = F(6);
      const cw = h.length > 10 && h[10] === 'Y' ? 1 : 0, w = (st.get(parseInt(h[7], 10)) || { w: 0.1 }).w || 0.1;
      arcs.push({ xs, ys, xe, ye, xc, yc, cw, w }); exp(xs, ys, w * 0.5); exp(xe, ye, w * 0.5);
      for (const [ax, ay] of interpolateArc(xs, ys, xe, ye, xc, yc, cw === 1)) exp(ax, ay, w * 0.5);
    }
  }
  if ((surfaces.length || pads.length || segs.length || arcs.length) && Number.isFinite(x0)) {
    const isCenteredRect = surfaces.length === 1 && !pads.length && !segs.length && !arcs.length && isCenteredAxisRectContour(surfaces[0]);
    return { t: 'custom_geom', w: roundNum(Math.max(x1 - x0, 0.05)), h: roundNum(Math.max(y1 - y0, 0.05)), surfaces, pads, lines: segs, arcs, isCenteredRect };
  }
  return { t: 'c', w: 0.2, h: 0.2 };
}

function parseOrient(tokens) {
  if (!tokens.length) return [0.0, false];
  const code = parseInt(tokens[0], 10);
  if (code >= 0 && code <= 3) return [code * 90.0, false];
  if (code >= 4 && code <= 7) return [(code - 4) * 90.0, true];
  if (code === 8 && tokens.length > 1) return [parseFloat(tokens[1]), false];
  if (code === 9 && tokens.length > 1) return [parseFloat(tokens[1]), true];
  return [0.0, false];
}

function rotatePoint(x, y, cwDeg, mirrorX = false) {
  let rx = mirrorX ? -x : x;
  const rad = (-cwDeg * Math.PI) / 180.0;
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return [rx * c - y * s, rx * s + y * c];
}

function normalizeDeg(deg) {
  let d = deg % 360;
  if (d < 0) d += 360;
  return d;
}

function parseMatrix(text) {
  const steps = [];
  const layers = [];
  let curType = null;
  let cur = {};
  let layerOrder = 0;
  for (const raw of text.split(/\r?\n/)) {
    const ln = raw.trim();
    if (ln.startsWith('STEP {')) {
      curType = 'STEP';
      cur = {};
    } else if (ln.startsWith('LAYER {')) {
      curType = 'LAYER';
      cur = {};
    } else if (ln === '}' && curType) {
      if (curType === 'STEP' && cur.NAME) steps.push(cur.NAME);
      else if (curType === 'LAYER' && cur.NAME) {
        const parsedRow = cur.ROW !== undefined ? Number(cur.ROW) : NaN;
        layers.push({
          layer: cur,
          row: Number.isFinite(parsedRow) ? parsedRow : Infinity,
          order: layerOrder++,
        });
      }
      curType = null;
      cur = {};
    } else if (curType && ln.includes('=')) {
      const idx = ln.indexOf('=');
      cur[ln.slice(0, idx).trim()] = ln.slice(idx + 1).trim();
    }
  }
  layers.sort((a, b) => (a.row !== b.row ? a.row - b.row : a.order - b.order));
  return [steps, layers.map((entry) => entry.layer)];
}

const MAX_STEP_REPEAT_DEPTH = 8;
const MAX_STEP_REPEAT_INSTANCES = 4096;

function parseStepHdr(text) {
  const lines = String(text || '').split(/\r?\n/), scale = detectOdbUnitsIsMm(lines) ? 1.0 : INCH_TO_MM;
  let xDatum = 0, yDatum = 0, cur = null;
  const stepRepeats = [];
  for (const raw of lines) {
    const ln = raw.trim();
    if (!ln || ln[0] === '#') continue;
    if (ln.startsWith('STEP-REPEAT {')) { cur = {}; continue; }
    if (ln === '}' && cur) {
      if (cur.NAME) {
        const nx = cur.NX !== undefined ? parseInt(cur.NX, 10) : 1;
        const ny = cur.NY !== undefined ? parseInt(cur.NY, 10) : 1;
        stepRepeats.push({
          name: cur.NAME, x: (parseFloat(cur.X) || 0) * scale, y: (parseFloat(cur.Y) || 0) * scale,
          dx: (parseFloat(cur.DX) || 0) * scale, dy: (parseFloat(cur.DY) || 0) * scale,
          nx: Number.isFinite(nx) ? nx : 1, ny: Number.isFinite(ny) ? ny : 1,
          angle: parseFloat(cur.ANGLE) || 0,
          mirror: String(cur.MIRROR || '').toUpperCase() === 'YES',
          flip: String(cur.FLIP || '').toUpperCase() === 'YES',
        });
      }
      cur = null;
    } else if (ln.includes('=')) {
      const idx = ln.indexOf('='), k = ln.slice(0, idx).trim().toUpperCase(), v = ln.slice(idx + 1).trim();
      if (cur) cur[k] = v;
      else if (k === 'X_DATUM' && Number.isFinite(parseFloat(v))) xDatum = parseFloat(v) * scale;
      else if (k === 'Y_DATUM' && Number.isFinite(parseFloat(v))) yDatum = parseFloat(v) * scale;
    }
  }
  return { xDatum, yDatum, stepRepeats };
}

function makeIdentityTransform() {
  return { a: 1, b: 0, c: 0, d: 1, tx: 0, ty: 0, rotDeg: 0, mirrorX: false, flip: false, isIdentity: true };
}

function makeStepRepeatTransform(px, py, ang, mx, fl, dx0, dy0) {
  const rad = (-ang * Math.PI) / 180.0, cos = Math.cos(rad), sin = Math.sin(rad), sx = mx ? -1 : 1;
  const a = sx * cos, b = -sin, c = sx * sin, d = cos;
  return { a, b, c, d, tx: px - (a * dx0 + b * dy0), ty: py - (c * dx0 + d * dy0), rotDeg: normalizeDeg(ang), mirrorX: Boolean(mx), flip: Boolean(fl), isIdentity: false };
}

function composeStepTransforms(p, l) {
  if (p.isIdentity) return l;
  if (l.isIdentity) return p;
  const a = p.a * l.a + p.b * l.c, b = p.a * l.b + p.b * l.d, c = p.c * l.a + p.d * l.c, d = p.c * l.b + p.d * l.d;
  const mx = (a * d - b * c) < 0;
  return {
    a, b, c, d, tx: p.a * l.tx + p.b * l.ty + p.tx, ty: p.c * l.tx + p.d * l.ty + p.ty,
    rotDeg: normalizeDeg((-(mx ? Math.atan2(-c, -a) : Math.atan2(c, a)) * 180.0) / Math.PI),
    mirrorX: mx, flip: p.flip !== l.flip, isIdentity: false,
  };
}

function applyStepTransformPt(m, x, y) {
  return [roundNum(m.a * x + m.b * y + m.tx), roundNum(m.c * x + m.d * y + m.ty)];
}

function parseEdaData(text) {
  const lines = text.split(/\r?\n/);
  const isMm = detectOdbUnitsIsMm(lines);
  const scale = isMm ? 1.0 : INCH_TO_MM;

  let lyrNames = [];
  const netNames = [];
  const featToNetByLayer = new Map(); // layerName (lower) -> Array<number> (featIdx -> netIdx)
  const featViaByLayer = new Map();   // layerName (lower) -> Set<number> (featIdx of VIAs)
  let featNetArrByIdx = [];
  let featViaSetByIdx = [];
  const packages = [];

  let curNetIdx = -1;
  let curIsVia = false;
  let curPkg = null;
  let curPkgSawPin = false;
  let inPkgCt = false;
  let ctMinX = Infinity, ctMinY = Infinity, ctMaxX = -Infinity, ctMaxY = -Infinity;

  const flushPkgCt = () => {
    if (curPkg && Number.isFinite(ctMinX) && ctMaxX > ctMinX && ctMaxY > ctMinY) {
      curPkg.xmin = ctMinX;
      curPkg.ymin = ctMinY;
      curPkg.xmax = ctMaxX;
      curPkg.ymax = ctMaxY;
    }
    inPkgCt = false;
    ctMinX = Infinity; ctMinY = Infinity; ctMaxX = -Infinity; ctMaxY = -Infinity;
  };

  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i];
    if (!raw) continue;
    let start = 0;
    while (start < raw.length && raw.charCodeAt(start) <= 32) start++;
    if (start >= raw.length) continue;
    const ch0 = raw.charCodeAt(start);
    if (ch0 === 35) continue; // '#'

    if (ch0 === 70 && raw.startsWith('FID ', start)) { // 'F' - hottest path
      if (curNetIdx < 0) continue;
      const parts = raw.slice(start).split(/\s+/);
      if (parts.length >= 4) {
        const lyrIdx = parseInt(parts[2], 10);
        const featIdx = parseInt(parts[3], 10);
        if (lyrIdx >= 0 && lyrIdx < featNetArrByIdx.length && featIdx >= 0) {
          featNetArrByIdx[lyrIdx][featIdx] = curNetIdx;
          if (curIsVia) featViaSetByIdx[lyrIdx].add(featIdx);
        }
      }
    } else if (ch0 === 83 && raw.startsWith('SNT ', start)) { // 'S'
      const sp = raw.indexOf(' ', start + 4);
      const tok = (sp >= 0 ? raw.slice(start + 4, sp) : raw.slice(start + 4)).trim();
      curIsVia = tok === 'VIA' || tok === 'via' || tok.toUpperCase() === 'VIA';
    } else if (ch0 === 78 && raw.startsWith('NET ', start)) { // 'N'
      const parts = raw.slice(start).split(/\s+/);
      curNetIdx = netNames.length;
      netNames.push(parts[1] || '');
      curIsVia = false;
    } else if (ch0 === 76 && raw.startsWith('LYR ', start)) { // 'L'
      lyrNames = raw.slice(start).trim().split(/\s+/).slice(1);
      featNetArrByIdx = new Array(lyrNames.length);
      featViaSetByIdx = new Array(lyrNames.length);
      for (let li = 0; li < lyrNames.length; li++) {
        const lname = lyrNames[li].toLowerCase();
        let arr = featToNetByLayer.get(lname);
        if (!arr) { arr = []; featToNetByLayer.set(lname, arr); }
        let vset = featViaByLayer.get(lname);
        if (!vset) { vset = new Set(); featViaByLayer.set(lname, vset); }
        featNetArrByIdx[li] = arr;
        featViaSetByIdx[li] = vset;
      }
    } else if (ch0 === 80 && raw.startsWith('PKG ', start)) { // 'P'
      flushPkgCt();
      const parts = raw.slice(start).trim().split(/\s+/);
      if (parts.length >= 7) {
        curPkg = {
          name: parts[1],
          xmin: parseFloat(parts[3]) * scale,
          ymin: parseFloat(parts[4]) * scale,
          xmax: parseFloat(parts[5]) * scale,
          ymax: parseFloat(parts[6]) * scale,
        };
      } else {
        curPkg = {
          name: parts[1] || '',
          xmin: -0.5,
          ymin: -0.5,
          xmax: 0.5,
          ymax: 0.5,
        };
      }
      packages.push(curPkg);
      curPkgSawPin = false;
    } else if (curPkg && !curPkgSawPin) {
      if (ch0 === 80 && raw.startsWith('PIN ', start)) {
        flushPkgCt();
        curPkgSawPin = true;
      } else if (ch0 === 67 && (raw.startsWith('CT', start) && (start + 2 === raw.length || raw.charCodeAt(start + 2) <= 32))) {
        inPkgCt = true;
      } else if (inPkgCt && ch0 === 67 && (raw.startsWith('CE', start) && (start + 2 === raw.length || raw.charCodeAt(start + 2) <= 32))) {
        flushPkgCt();
      } else if (inPkgCt && ch0 === 79 && (raw.startsWith('OB ', start) || raw.startsWith('OS ', start) || raw.startsWith('OC ', start))) {
        const parts = raw.slice(start).split(/\s+/);
        const px = parseFloat(parts[1]) * scale;
        const py = parseFloat(parts[2]) * scale;
        if (Number.isFinite(px) && Number.isFinite(py)) {
          if (px < ctMinX) ctMinX = px;
          if (px > ctMaxX) ctMaxX = px;
          if (py < ctMinY) ctMinY = py;
          if (py > ctMaxY) ctMaxY = py;
        }
      }
    }
  }
  flushPkgCt();
  return { lyrNames, netNames, featToNetByLayer, featViaByLayer, packages };
}

function parseOdbComponents(text, side, packages, netNames, odbBomOut = null) {
  const lines = text.split(/\r?\n/);
  const isMm = detectOdbUnitsIsMm(lines);
  const scale = isMm ? 1.0 : INCH_TO_MM;
  let noPopAttrIdx = null;
  for (const raw of lines) {
    const ln = raw.trim();
    if (ln.startsWith('@')) {
      const m = ln.match(/^@(\d+)\s+\.no_pop\b/i);
      if (m) {
        noPopAttrIdx = m[1];
        break;
      }
    } else if (ln.startsWith('CMP ')) {
      break;
    }
  }
  const comps = [];
  let cur = null;
  let curPrp = null;

  const cleanProp = (v) => (v && v !== '~' && v !== 'N/A' ? v : '');
  const flushBom = () => {
    if (!odbBomOut || !cur || !cur.refdes || isUnsafeKey(cur.refdes)) return;
    const p = curPrp || {};
    const prev = Object.prototype.hasOwnProperty.call(odbBomOut, cur.refdes) ? odbBomOut[cur.refdes] : null;
    const dsUrl = p.DATASHEET && /^https?:\/\//i.test(p.DATASHEET) ? p.DATASHEET : (prev?.pdf || '');
    odbBomOut[cur.refdes] = {
      mpn: cleanProp(p.GENERIC_PART_NUMBER) || cleanProp(p.MPN) || cleanProp(p.PART_NO) || cleanProp(p.PARTNUMBER) || prev?.mpn || cleanProp(cur.part) || '',
      mfg: p.MFG || cleanProp(p.MANUFACTURER) || prev?.mfg || '',
      value: cleanProp(p.VALUE) || prev?.value || '',
      tolerance: cleanProp(p.TOLER) || cleanProp(p.TOLERANCE) || prev?.tolerance || '',
      voltage: cleanProp(p.MAX_VOLTAGE) || cleanProp(p.VOLTAGE) || prev?.voltage || '',
      dielectric: cleanProp(p.DIELECTRIC) || prev?.dielectric || '',
      package: cur.pkg || prev?.package || '',
      desc: p.ENGINEERING_DESCRIPTION || cleanProp(p.DESCRIPTION) || prev?.desc || '',
      status: cur._noPop ? 'DNP' : (prev?.status || 'POPULATED'),
      block: p.SSHEET || prev?.block || '',
      library: p.DXDB_LIBNAME || prev?.library || '',
      cell: cur.pkg || prev?.cell || '',
      dxdb_lib: p.DXDB_LIBNAME || prev?.dxdb_lib || '',
      ...(dsUrl ? { pdf: dsUrl } : {}),
      in_bom: false,
      in_odb: true,
      pin_count: cur.pins.length || prev?.pin_count || 0,
    };
  };

  for (const raw of lines) {
    const ln = raw.trim();
    if (ln.startsWith('CMP ')) {
      flushBom();
      const semiIdx = ln.indexOf(';');
      const headStr = semiIdx >= 0 ? ln.slice(0, semiIdx) : ln;
      const attrStr = semiIdx >= 0 ? ln.slice(semiIdx + 1) : '';
      const head = headStr.trim().split(/\s+/);
      if (head.length < 7) {
        cur = null;
        curPrp = null;
        continue;
      }
      const pkgRef = parseInt(head[1], 10);
      const cx = parseFloat(head[2]) * scale;
      const cy = parseFloat(head[3]) * scale;
      const rot = parseFloat(head[4]);
      const mirror = head[5].toUpperCase() === 'M';
      const refdes = head[6];
      const partName = head.length > 7 ? head[7] : '';
      const isNoPop =
        noPopAttrIdx !== null &&
        attrStr
          .split(',')
          .map((t) => t.trim())
          .some((t) => t === noPopAttrIdx || t === `${noPopAttrIdx}=1` || t === `${noPopAttrIdx}=Y`);

      const pkg =
        pkgRef >= 0 && pkgRef < packages.length
          ? packages[pkgRef]
          : { name: '', xmin: -0.4, ymin: -0.4, xmax: 0.4, ymax: 0.4 };
      const corners = [
        [pkg.xmin, pkg.ymin],
        [pkg.xmax, pkg.ymin],
        [pkg.xmax, pkg.ymax],
        [pkg.xmin, pkg.ymax],
      ];
      const mirrorX = mirror || side === 'bot';
      const poly = corners.map(([lx, ly]) => {
        const [rx, ry] = rotatePoint(lx, ly, rot, mirrorX);
        return [roundNum(cx + rx), roundNum(cy + ry)];
      });
      const xs = poly.map((p) => p[0]);
      const ys = poly.map((p) => p[1]);
      cur = {
        refdes,
        side,
        x: roundNum(cx),
        y: roundNum(cy),
        rot: roundNum(rot, 2),
        pkg: pkg.name,
        part: partName,
        bbox: [roundNum(Math.min(...xs)), roundNum(Math.min(...ys)), roundNum(Math.max(...xs)), roundNum(Math.max(...ys))],
        poly,
        pins: [],
        nets: [],
      };
      if (isNoPop) Object.defineProperty(cur, '_noPop', { value: true, enumerable: false });
      curPrp = Object.create(null);
      comps.push(cur);
    } else if (ln.startsWith('PRP ') && cur !== null && curPrp !== null) {
      const m = ln.match(/^PRP\s+([^\s']+)\s+'([^']*)'/) || ln.match(/^PRP\s+(\S+)\s+(.+)$/);
      if (m && !isUnsafeKey(m[1])) {
        curPrp[m[1].toUpperCase()] = m[2].trim();
      }
    } else if (ln.startsWith('TOP ') && cur !== null) {
      const parts = ln.split(/\s+/);
      if (parts.length >= 8) {
        const px = parseFloat(parts[2]) * scale;
        const py = parseFloat(parts[3]) * scale;
        const netNum = parseInt(parts[6], 10);
        const pinName = parts.length > 8 ? parts[8] : parts[1];
        const netName = netNum >= 0 && netNum < netNames.length ? netNames[netNum] : '';
        cur.pins.push({
          pin: pinName,
          x: roundNum(px),
          y: roundNum(py),
          net: netName !== '$NONE$' ? netName : '',
        });
        if (netName && netName !== '$NONE$' && !cur.nets.includes(netName)) {
          cur.nets.push(netName);
        }
      }
    }
  }
  flushBom();
  return comps;
}

function normalizeLayerPolarity(raw) {
  return String(raw || 'P').trim().toUpperCase().startsWith('N') ? 'N' : 'P';
}

function createPolarityStepTracker() {
  const steps = [];
  let hasNegative = false;
  const ensureStep = (pol) => {
    const p = pol === 'N' ? 'N' : 'P';
    if (p === 'N') hasNegative = true;
    const last = steps.length ? steps[steps.length - 1] : null;
    if (last && last.polarity === p) return last;
    const next = { polarity: p, pads: [], lines: [], arcs: [], polys: [] };
    steps.push(next);
    return next;
  };
  return {
    addPad(pol, pad, posPads) {
      const p = pol === 'N' ? 'N' : 'P';
      if (p !== 'N' && posPads) posPads.push(pad);
      ensureStep(p).pads.push(pad);
    },
    addLine(pol, line, posLines) {
      const p = pol === 'N' ? 'N' : 'P';
      if (p !== 'N' && posLines) posLines.push(line);
      ensureStep(p).lines.push(line);
    },
    addArc(pol, arc, posArcs) {
      const p = pol === 'N' ? 'N' : 'P';
      if (p !== 'N' && posArcs) posArcs.push(arc);
      ensureStep(p).arcs.push(arc);
    },
    addPoly(pol, poly, posPolys) {
      const p = pol === 'N' ? 'N' : 'P';
      if (p !== 'N' && posPolys) posPolys.push(poly);
      ensureStep(p).polys.push(poly);
    },
    getBucketFor(pol, posBucket) {
      const p = pol === 'N' ? 'N' : 'P';
      const self = this;
      return {
        pads: { push(v) { self.addPad(p, v, posBucket ? posBucket.pads : null); } },
        lines: { push(v) { self.addLine(p, v, posBucket ? posBucket.lines : null); } },
        arcs: { push(v) { self.addArc(p, v, posBucket ? posBucket.arcs : null); } },
        polys: { push(v) { self.addPoly(p, v, posBucket ? posBucket.polys : null); } },
      };
    },
    finish() {
      return hasNegative ? steps : null;
    },
  };
}

function parseLayerFeatures(text, layerName, layerType, featToNetArr, featViaSet, customSymbols, customSymbolsLower = null) {
  const lines = text.split(/\r?\n/);
  const isMm = detectOdbUnitsIsMm(lines);
  const scale = isMm ? 1.0 : INCH_TO_MM;

  const symTable = new Map();
  let padUsageAttrIdx = null;
  let padUsageToken = null;

  const pads = [];
  const segs = [];
  const arcs = [];
  const polys = [];
  const tracker = createPolarityStepTracker();
  const isDrillLayer = layerType.toUpperCase() === 'DRILL';

  let featIdx = 0;
  let i = 0;
  const n = lines.length;
  while (i < n) {
    const raw = lines[i];
    if (!raw) { i++; continue; }
    const ln = raw.trim();
    if (!ln) { i++; continue; }
    const c0 = ln.charCodeAt(0);
    if (c0 === 36) { // '$' symbol definition
      const parts = ln.split(/\s+/);
      if (parts.length >= 2) {
        const idx = parseInt(parts[0].slice(1), 10);
        let parsed = parseStandardSymbol(parts[1], isMm);
        if (parsed.t === 'custom') {
          parsed =
            customSymbols.get(parts[1]) ||
            (customSymbolsLower ? customSymbolsLower.get(parts[1].toLowerCase()) : null) ||
            { t: 'c', w: 0.25, h: 0.25 };
        }
        symTable.set(idx, parsed);
      }
      i++;
      continue;
    }
    if (c0 === 64) { // '@' attribute definition
      const parts = ln.split(/\s+/);
      if (parts.length >= 2 && parts[1] === '.pad_usage') {
        const v = parseInt(parts[0].slice(1), 10);
        if (!Number.isNaN(v)) {
          padUsageAttrIdx = v;
          padUsageToken = `${v}=1`;
        }
      }
      i++;
      continue;
    }
    if (c0 === 35 || c0 === 38 || c0 === 85) { // '#', '&', 'U'
      i++;
      continue;
    }

    if (c0 === 80 && ln.charCodeAt(1) === 32) { // 'P '
      const netIdx = (featToNetArr && featToNetArr[featIdx] !== undefined) ? featToNetArr[featIdx] : 0;
      const semi = ln.indexOf(';');
      const headStr = semi >= 0 ? ln.slice(0, semi) : ln;
      const attrStr = semi >= 0 ? ln.slice(semi + 1) : '';
      const head = headStr.trim().split(/\s+/);
      if (head.length >= 7) {
        const pol = head[4];
        if (pol === 'P' || pol === 'N') {
          const x = parseFloat(head[1]) * scale;
          const y = parseFloat(head[2]) * scale;
          const symIdx = parseInt(head[3], 10);
          const [rotDeg, mirrorX] = parseOrient(head.slice(6));
          const sym = symTable.get(symIdx) || { t: 'c', w: 0.2, h: 0.2 };
          let isVia = isDrillLayer || (featViaSet !== null && featViaSet.has(featIdx));
          if (!isVia && padUsageToken !== null && attrStr && attrStr.includes(padUsageToken)) {
            const attrTokens = attrStr.split(',');
            for (let a = 0; a < attrTokens.length; a++) {
              if (attrTokens[a].trim() === padUsageToken) { isVia = true; break; }
            }
          }
          const effNet = pol === 'P' ? netIdx : 0;
          const via = pol === 'P' && isVia ? 1 : 0;
          if (sym.t === 'poly' && sym.surfaces) {
            for (const sf of sym.surfaces) tracker.addPoly(pol, { n: effNet, c: transformContoursLocal(sf, x, y, rotDeg, mirrorX) }, polys);
          } else if (sym.t === 'custom_geom') {
            const rp = (lx, ly) => { const [rx, ry] = rotatePoint(lx, ly, rotDeg, mirrorX); return [roundNum(x + rx), roundNum(y + ry)]; };
            for (const sf of sym.surfaces) tracker.addPoly(pol, { n: effNet, c: transformContoursLocal(sf, x, y, rotDeg, mirrorX) }, polys);
            for (const cp of sym.pads) {
              const [px, py] = rp(cp.x, cp.y), er = normalizeDeg(mirrorX ? (rotDeg - cp.rot) : (rotDeg + cp.rot));
              tracker.addPad(pol, [px, py, cp.t === 'c' ? 0 : cp.t === 'r' ? 1 : cp.t === 'd' ? 3 : 2, cp.w, cp.h, roundNum(er, 1), effNet, via], pads);
            }
            for (const cl of sym.lines) tracker.addLine(pol, [...rp(cl.xs, cl.ys), ...rp(cl.xe, cl.ye), cl.w, effNet], segs);
            for (const ca of sym.arcs) tracker.addArc(pol, [...rp(ca.xs, ca.ys), ...rp(ca.xe, ca.ye), ...rp(ca.xc, ca.yc), mirrorX ? (ca.cw ? 0 : 1) : ca.cw, ca.w, effNet], arcs);
            if (sym.isCenteredRect) tracker.addPad(pol, [roundNum(x), roundNum(y), 1, sym.w, sym.h, roundNum(rotDeg, 1), effNet, via], pads);
          } else {
            const st = sym.t === 'c' ? 0 : sym.t === 'r' ? 1 : sym.t === 'd' ? 3 : 2;
            tracker.addPad(pol, [roundNum(x), roundNum(y), st, sym.w, sym.h, roundNum(rotDeg, 1), effNet, via], pads);
          }
        }
      }
      featIdx++;
    } else if (c0 === 76 && ln.charCodeAt(1) === 32) { // 'L '
      const netIdx = (featToNetArr && featToNetArr[featIdx] !== undefined) ? featToNetArr[featIdx] : 0;
      const semi = ln.indexOf(';');
      const head = (semi >= 0 ? ln.slice(0, semi) : ln).trim().split(/\s+/);
      if (head.length >= 7 && (head[6] === 'P' || head[6] === 'N')) {
        const pol = head[6];
        const xs = parseFloat(head[1]) * scale;
        const ys = parseFloat(head[2]) * scale;
        const xe = parseFloat(head[3]) * scale;
        const ye = parseFloat(head[4]) * scale;
        const symIdx = parseInt(head[5], 10);
        const sym = symTable.get(symIdx) || { t: 'c', w: 0.1, h: 0.1 };
        const seg = [roundNum(xs), roundNum(ys), roundNum(xe), roundNum(ye), sym.w, pol === 'P' ? netIdx : 0];
        tracker.addLine(pol, seg, segs);
      }
      featIdx++;
    } else if (c0 === 65 && ln.charCodeAt(1) === 32) { // 'A '
      const netIdx = (featToNetArr && featToNetArr[featIdx] !== undefined) ? featToNetArr[featIdx] : 0;
      const semi = ln.indexOf(';');
      const head = (semi >= 0 ? ln.slice(0, semi) : ln).trim().split(/\s+/);
      if (head.length >= 10 && (head[8] === 'P' || head[8] === 'N')) {
        const pol = head[8];
        const xs = parseFloat(head[1]) * scale;
        const ys = parseFloat(head[2]) * scale;
        const xe = parseFloat(head[3]) * scale;
        const ye = parseFloat(head[4]) * scale;
        const xc = parseFloat(head[5]) * scale;
        const yc = parseFloat(head[6]) * scale;
        const symIdx = parseInt(head[7], 10);
        const cw = head.length > 10 && head[10] === 'Y' ? 1 : 0;
        const sym = symTable.get(symIdx) || { t: 'c', w: 0.1, h: 0.1 };
        const arc = [roundNum(xs), roundNum(ys), roundNum(xe), roundNum(ye), roundNum(xc), roundNum(yc), cw, sym.w, pol === 'P' ? netIdx : 0];
        tracker.addArc(pol, arc, arcs);
      }
      featIdx++;
    } else if (c0 === 83 && ln.charCodeAt(1) === 32) { // 'S '
      const netIdx = (featToNetArr && featToNetArr[featIdx] !== undefined) ? featToNetArr[featIdx] : 0;
      const semi = ln.indexOf(';');
      const head = (semi >= 0 ? ln.slice(0, semi) : ln).trim().split(/\s+/);
      const pol = head.length > 1 ? head[1] : 'P';
      const [contours, nextI] = parseSurfaceContours(lines, i, scale);
      i = nextI;
      if ((pol === 'P' || pol === 'N') && contours.length) {
        tracker.addPoly(pol, { n: pol === 'P' ? netIdx : 0, c: contours }, polys);
      }
      featIdx++;
    } else if ((c0 === 84 || c0 === 66) && ln.charCodeAt(1) === 32) { // 'T ' text or 'B ' barcode
      featIdx++;
    }
    i++;
  }
  const polaritySteps = tracker.finish();
  return polaritySteps ? { pads, lines: segs, arcs, polys, polarity_steps: polaritySteps } : { pads, lines: segs, arcs, polys };
}

function inferMiscSide(layerName, matrixPos, firstCopperPos, lastCopperPos, context = '') {
  const low = layerName.toLowerCase();
  if (
    low.startsWith('f.') || low.startsWith('f_') || low.includes('top') ||
    low.includes('front') || ['smt', 'spt', 'sst', 'ast'].includes(low)
  ) return 'top';
  if (
    low.startsWith('b.') || low.startsWith('b_') || low.includes('bot') ||
    low.includes('back') || ['smb', 'spb', 'ssb', 'asb'].includes(low)
  ) return 'bot';
  if (
    String(context || '').toUpperCase() === 'MISC' ||
    ['edge', 'outline', 'margin', 'user', 'keep', 'rout', 'mech'].some((t) => low.includes(t))
  ) return 'both';
  if (firstCopperPos !== null && matrixPos < firstCopperPos) return 'top';
  if (lastCopperPos !== null && matrixPos > lastCopperPos) return 'bot';
  return 'both';
}

function inferComponentSide(layerName, matrixPos, firstCopperPos, lastCopperPos) {
  const low = layerName.toLowerCase();
  if (low.includes('top') || low.startsWith('f.') || low.startsWith('f_')) return 'top';
  if (low.includes('bot') || low.startsWith('b.') || low.startsWith('b_')) return 'bot';
  if (firstCopperPos !== null && matrixPos <= firstCopperPos) return 'top';
  if (lastCopperPos !== null && matrixPos >= lastCopperPos) return 'bot';
  return 'top';
}

async function isOdbZipFile(file) {
  try {
    const buf = await file.arrayBuffer();
    const bytes = new Uint8Array(buf);
    if (bytes.length < 4 || bytes[0] !== 0x50 || bytes[1] !== 0x4b || bytes[2] !== 0x03 || bytes[3] !== 0x04) {
      return false;
    }
    const zip = await parseZip(buf);
    return zip.names.some((n) => /^(?:.*\/)?matrix\/matrix(?:\.z)?$/i.test(n));
  } catch (err) {
    if (isResourceLimitError(err)) throw err;
    return false;
  }
}

async function parseOdbFile(file) {
  const buf = await file.arrayBuffer();
  const low = file.name.toLowerCase();
  const decoder = new TextDecoder('utf-8');
  const odbBudget = createDecompressionBudget(MAX_DECOMPRESSED_BYTES);

  let memberNames = [];
  let readMember;

  if (low.endsWith('.zip')) {
    const zip = await parseZip(buf);
    memberNames = zip.names;
    readMember = async (name) => {
      const b = await zip.readBytes(name);
      if (!b) return null;
      const out = /\.z$/i.test(name) ? await decompressOdbMemberBytes(b, name, odbBudget) : b;
      return decoder.decode(out);
    };
  } else {
    const raw = new Uint8Array(buf);
    const isGzip = raw.length >= 2 && raw[0] === 0x1f && raw[1] === 0x8b;
    const isUnixZ = raw.length >= 2 && raw[0] === 0x1f && raw[1] === 0x9d;
    const tarBytes = isGzip
      ? await decompressStreamBytes(raw, 'gzip', odbBudget, file.name)
      : isUnixZ
        ? decompressUnixLzw(raw, odbBudget, file.name)
        : raw;
    const tarMap = parseTar(tarBytes);
    memberNames = Array.from(tarMap.keys());
    readMember = async (name) => {
      const b = tarMap.get(name);
      if (!b) return null;
      const out = /\.z$/i.test(name) ? await decompressOdbMemberBytes(b, name, odbBudget) : b;
      return decoder.decode(out);
    };
  }

  const normSet = new Set(memberNames);
  const normLowerMap = new Map();
  for (const m of memberNames) {
    const ml = m.toLowerCase();
    if (!normLowerMap.has(ml)) normLowerMap.set(ml, m);
  }
  let suffixMap = null;
  let suffixLowerMap = null;
  const ensureSuffixMap = () => {
    if (suffixMap) return;
    suffixMap = new Map();
    for (const m of memberNames) {
      let slashIdx = m.indexOf('/');
      while (slashIdx >= 0) {
        const sub = m.slice(slashIdx + 1);
        if (!suffixMap.has(sub)) suffixMap.set(sub, m);
        slashIdx = m.indexOf('/', slashIdx + 1);
      }
    }
  };
  const ensureSuffixLowerMap = () => {
    if (suffixLowerMap) return;
    suffixLowerMap = new Map();
    for (const m of memberNames) {
      let slashIdx = m.indexOf('/');
      if (slashIdx < 0) continue;
      const ml = m.toLowerCase();
      const sameLen = ml.length === m.length;
      while (slashIdx >= 0) {
        const subLow = sameLen ? ml.slice(slashIdx + 1) : m.slice(slashIdx + 1).toLowerCase();
        if (!suffixLowerMap.has(subLow)) suffixLowerMap.set(subLow, m);
        slashIdx = m.indexOf('/', slashIdx + 1);
      }
    }
  };
  const findExactPath = (rel) => {
    if (normSet.has(rel)) return rel;
    ensureSuffixMap();
    const exactSuffix = suffixMap.get(rel);
    if (exactSuffix !== undefined) return exactSuffix;
    const relLow = rel.toLowerCase();
    const exactLower = normLowerMap.get(relLow);
    if (exactLower !== undefined) return exactLower;
    ensureSuffixLowerMap();
    const lowerSuffix = suffixLowerMap.get(relLow);
    if (lowerSuffix !== undefined) return lowerSuffix;
    return null;
  };
  const findPath = (relPath) => {
    const rel = normalizeMemberPath(relPath);
    return findExactPath(rel) || findExactPath(`${rel}.z`) || findExactPath(`${rel}.Z`);
  };
  const readRel = async (relPath) => {
    const hit = findPath(relPath);
    return hit ? await readMember(hit) : null;
  };

  const matrixTxt = await readRel('matrix/matrix');
  if (!matrixTxt) throw new Error(`No matrix/matrix found inside ODB++ archive ${file.name}`);
  const [steps, matrixLayers] = parseMatrix(matrixTxt);

  const symbolEntries = [];
  for (const m of memberNames) {
    const ml = m.toLowerCase();
    if ((ml.startsWith('symbols/') || ml.includes('/symbols/')) && (ml.endsWith('/features') || ml.endsWith('/features.z'))) {
      const symName = m.slice(ml.indexOf('symbols/') + 8).split('/')[0];
      symbolEntries.push({ member: m, symName });
    }
  }
  const symbolTexts = await mapWithConcurrency(
    symbolEntries,
    ZIP_DECOMPRESS_CONCURRENCY,
    (entry) => readMember(entry.member)
  );
  const customSymbols = new Map();
  const customSymbolsLower = new Map();
  for (let i = 0; i < symbolEntries.length; i++) {
    const txt = symbolTexts[i];
    if (txt) {
      const parsedSym = parseCustomSymbol(txt);
      customSymbols.set(symbolEntries[i].symName, parsedSym);
      customSymbolsLower.set(symbolEntries[i].symName.toLowerCase(), parsedSym);
    }
  }

  const stepHdrTexts = await mapWithConcurrency(steps, ZIP_DECOMPRESS_CONCURRENCY, (s) => readRel(`steps/${s}/stephdr`));
  const stepHdrByLower = new Map(), stepCanonicalByLower = new Map(), refSteps = new Set(), srSteps = [];
  for (let i = 0; i < steps.length; i++) {
    const s = steps[i], low = s.toLowerCase(), h = stepHdrTexts[i] ? parseStepHdr(stepHdrTexts[i]) : { xDatum: 0, yDatum: 0, stepRepeats: [] };
    stepHdrByLower.set(low, h); stepCanonicalByLower.set(low, s);
    if (h.stepRepeats.length) { srSteps.push(s); for (const sr of h.stepRepeats) refSteps.add(sr.name.toLowerCase()); }
  }
  const boardStep = srSteps.length
    ? (srSteps.find((s) => !refSteps.has(s.toLowerCase())) || srSteps[0])
    : (steps.find((s) => !s.toLowerCase().startsWith('panel')) || steps[0] || '');

  const copperTypes = new Set(['SIGNAL', 'POWER_GROUND', 'MIXED']);
  const copperPositions = [];
  matrixLayers.forEach((ml, idx) => {
    if (copperTypes.has((ml.TYPE || '').toUpperCase())) copperPositions.push(idx);
  });
  const firstCopperPos = copperPositions.length ? copperPositions[0] : null;
  const lastCopperPos = copperPositions.length ? copperPositions[copperPositions.length - 1] : null;
  const skippedTypes = new Set(['COMPONENT', 'DIELECTRIC']);

  const stepDataCache = new Map();
  const loadStepData = async (stepName) => {
    const key = String(stepName || '').toLowerCase();
    if (stepDataCache.has(key)) return stepDataCache.get(key);
    const canon = stepCanonicalByLower.get(key) || stepName;
    const sp = canon ? `steps/${canon}/` : '';
    let hdr = stepHdrByLower.get(key);
    if (!hdr) {
      const ht = canon ? await readRel(`${sp}stephdr`) : null;
      hdr = ht ? parseStepHdr(ht) : { xDatum: 0, yDatum: 0, stepRepeats: [] };
      stepHdrByLower.set(key, hdr);
    }
    const pTxt = await readRel(`${sp}profile`);
    const sProf = [];
    if (pTxt) {
      const pl = pTxt.split(/\r?\n/), ps = detectOdbUnitsIsMm(pl) ? 1.0 : INCH_TO_MM;
      for (let i = 0; i < pl.length; i++) {
        if (pl[i].trim().startsWith('S ')) {
          const [cs, ni] = parseSurfaceContours(pl, i, ps);
          for (const c of cs) sProf.push(c);
          i = ni;
        }
      }
    }
    const { netNames: rawNets, featToNetByLayer, featViaByLayer, packages } = parseEdaData((await readRel(`${sp}eda/data`)) || '');
    const sNets = rawNets.length ? rawNets : ['$NONE$'];
    const sComps = [], sBom = Object.create(null), seenC = new Set();
    for (const [sl, side] of [['comp_+_top', 'top'], ['comp_+_bot', 'bot']]) {
      const ct = await readRel(`${sp}layers/${sl}/components`);
      if (ct) { seenC.add(sl); sComps.push(...parseOdbComponents(ct, side, packages, sNets, sBom)); }
    }
    for (let mi = 0; mi < matrixLayers.length; mi++) {
      const ml = matrixLayers[mi], ln = ml.NAME || '';
      if ((ml.TYPE || '').toUpperCase() !== 'COMPONENT' || !ln || seenC.has(ln.toLowerCase())) continue;
      const ct = await readRel(`${sp}layers/${ln}/components`);
      if (ct) { seenC.add(ln.toLowerCase()); sComps.push(...parseOdbComponents(ct, inferComponentSide(ln, mi, firstCopperPos, lastCopperPos), packages, sNets, sBom)); }
    }
    const cands = [];
    for (let mi = 0; mi < matrixLayers.length; mi++) {
      const ml = matrixLayers[mi], lt = (ml.TYPE || '').toUpperCase(), ln = ml.NAME || '';
      if (!ln || skippedTypes.has(lt)) continue;
      const fp = findPath(`${sp}layers/${ln}/features`);
      if (fp) cands.push({ mi, lt, ln, low: ln.toLowerCase(), fp });
    }
    const pGeoms = await mapWithConcurrency(cands, ZIP_DECOMPRESS_CONCURRENCY, async (c) => {
      const ft = await readMember(c.fp);
      return ft ? parseLayerFeatures(ft, c.ln, c.lt, featToNetByLayer.get(c.low) || null, featViaByLayer.get(c.low) || null, customSymbols, customSymbolsLower) : null;
    });
    const geoms = new Map();
    for (let i = 0; i < cands.length; i++) if (pGeoms[i]) geoms.set(cands[i].mi, pGeoms[i]);
    const data = { hdr, profile: sProf, rawNetNames: rawNets, netNames: sNets, components: sComps, odbBom: sBom, geoms };
    stepDataCache.set(key, data);
    return data;
  };

  const rootData = await loadStepData(boardStep);
  const netNames = rootData.rawNetNames.length ? rootData.rawNetNames.slice() : ['$NONE$'];
  const netMap = new Map();
  for (let i = 0; i < netNames.length; i++) if (!netMap.has(netNames[i])) netMap.set(netNames[i], i);
  const internNet = (nm) => {
    const k = nm || '$NONE$', ex = netMap.get(k);
    if (ex !== undefined) return ex;
    const idx = netNames.length;
    netNames.push(k); netMap.set(k, idx);
    return idx;
  };

  const profileContours = [], components = [], odbBom = Object.create(null);
  const layerBuckets = matrixLayers.map(() => ({ pads: [], lines: [], arcs: [], polys: [], tracker: createPolarityStepTracker(), seen: false }));
  let instCount = 0;
  const pushAll = (dst, src) => { for (let k = 0; k < src.length; k++) dst.push(src[k]); };
  const flattenStep = async (stepName, tf, depth, stack) => {
    if (depth > MAX_STEP_REPEAT_DEPTH) throw createResourceLimitError(`ODB++ STEP-REPEAT recursion depth exceeds maximum (${MAX_STEP_REPEAT_DEPTH}).`);
    const key = String(stepName || '').toLowerCase();
    if (stack.has(key)) throw new Error(`Cyclic ODB++ STEP-REPEAT reference detected for step "${stepName}".`);
    if (++instCount > MAX_STEP_REPEAT_INSTANCES) throw createResourceLimitError(`ODB++ STEP-REPEAT instance count exceeds maximum (${MAX_STEP_REPEAT_INSTANCES}).`);
    stack.add(key);
    try {
      const sd = await loadStepData(stepName);
      const nMap = new Array(sd.netNames.length);
      let idNet = true;
      for (let i = 0; i < sd.netNames.length; i++) { const g = internNet(sd.netNames[i]); nMap[i] = g; if (g !== i) idNet = false; }
      const mNet = (ni) => (ni >= 0 && ni < nMap.length ? nMap[ni] : 0);
      const xp = (x, y) => applyStepTransformPt(tf, x, y);
      const id = tf.isIdentity;
      const xfPad = (p) => {
        if (id && idNet) return p;
        const [nx, ny] = id ? [p[0], p[1]] : xp(p[0], p[1]);
        return [nx, ny, p[2], p[3], p[4], id ? p[5] : roundNum(normalizeDeg(tf.mirrorX ? (tf.rotDeg - p[5]) : (tf.rotDeg + p[5])), 1), mNet(p[6]), p[7]];
      };
      const xfLine = (s) => {
        if (id && idNet) return s;
        const [xs, ys] = id ? [s[0], s[1]] : xp(s[0], s[1]), [xe, ye] = id ? [s[2], s[3]] : xp(s[2], s[3]);
        return [xs, ys, xe, ye, s[4], mNet(s[5])];
      };
      const xfArc = (a) => {
        if (id && idNet) return a;
        const [xs, ys] = id ? [a[0], a[1]] : xp(a[0], a[1]), [xe, ye] = id ? [a[2], a[3]] : xp(a[2], a[3]), [xc, yc] = id ? [a[4], a[5]] : xp(a[4], a[5]);
        return [xs, ys, xe, ye, xc, yc, tf.mirrorX ? (a[6] ? 0 : 1) : a[6], a[7], mNet(a[8])];
      };
      const xfPoly = (po) => (id && idNet)
        ? po
        : { n: mNet(po.n), c: id ? po.c : po.c.map((ct) => ({ i: ct.i, pts: ct.pts.map(([x, y]) => xp(x, y)) })) };

      if (id) pushAll(profileContours, sd.profile);
      else for (const c of sd.profile) profileContours.push({ i: c.i, pts: c.pts.map(([x, y]) => xp(x, y)) });

      for (const ref of Object.keys(sd.odbBom)) if (!isUnsafeKey(ref) && !Object.prototype.hasOwnProperty.call(odbBom, ref)) odbBom[ref] = sd.odbBom[ref];

      if (id) pushAll(components, sd.components);
      else for (const co of sd.components) {
        const [nx, ny] = xp(co.x, co.y), np = co.poly.map(([x, y]) => xp(x, y));
        let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
        for (const [x, y] of np) { if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y; }
        components.push({
          refdes: co.refdes, side: tf.flip ? (co.side === 'top' ? 'bot' : 'top') : co.side,
          x: nx, y: ny, rot: roundNum(normalizeDeg(tf.mirrorX ? (tf.rotDeg - co.rot) : (tf.rotDeg + co.rot)), 2),
          pkg: co.pkg, part: co.part, bbox: [roundNum(bx0), roundNum(by0), roundNum(bx1), roundNum(by1)],
          poly: np, pins: co.pins.map((pn) => { const [px, py] = xp(pn.x, pn.y); return { pin: pn.pin, x: px, y: py, net: pn.net }; }),
          nets: co.nets.slice(),
        });
      }

      for (const [mi, g] of sd.geoms.entries()) {
        const bk = layerBuckets[mi];
        bk.seen = true;
        if (Array.isArray(g.polarity_steps) && g.polarity_steps.length > 0) {
          for (const st of g.polarity_steps) {
            const pol = st.polarity;
            for (const p of st.pads) bk.tracker.addPad(pol, xfPad(p), bk.pads);
            for (const s of st.lines) bk.tracker.addLine(pol, xfLine(s), bk.lines);
            for (const a of st.arcs) bk.tracker.addArc(pol, xfArc(a), bk.arcs);
            for (const po of st.polys) bk.tracker.addPoly(pol, xfPoly(po), bk.polys);
          }
        } else {
          for (const p of g.pads) bk.tracker.addPad('P', xfPad(p), bk.pads);
          for (const s of g.lines) bk.tracker.addLine('P', xfLine(s), bk.lines);
          for (const a of g.arcs) bk.tracker.addArc('P', xfArc(a), bk.arcs);
          for (const po of g.polys) bk.tracker.addPoly('P', xfPoly(po), bk.polys);
        }
      }

      for (const sr of sd.hdr.stepRepeats) {
        if (sr.nx <= 0 || sr.ny <= 0) continue;
        if (sr.nx * sr.ny > MAX_STEP_REPEAT_INSTANCES) throw createResourceLimitError(`ODB++ STEP-REPEAT grid exceeds maximum instances (${MAX_STEP_REPEAT_INSTANCES}).`);
        const ch = (await loadStepData(sr.name)).hdr;
        for (let iy = 0; iy < sr.ny; iy++) for (let ix = 0; ix < sr.nx; ix++) {
          await flattenStep(sr.name, composeStepTransforms(tf, makeStepRepeatTransform(sr.x + ix * sr.dx, sr.y + iy * sr.dy, sr.angle, sr.mirror, sr.flip, ch.xDatum, ch.yDatum)), depth + 1, stack);
        }
      }
    } finally {
      stack.delete(key);
    }
  };

  await flattenStep(boardStep, makeIdentityTransform(), 0, new Set());
  for (let mIdx = 0; mIdx < layerBuckets.length; mIdx++) {
    const bk = layerBuckets[mIdx];
    const ps = bk.tracker.finish();
    if (ps) bk.polarity_steps = ps;
    delete bk.tracker;
  }

  const parseableCopperNames = [];
  for (let mIdx = 0; mIdx < matrixLayers.length; mIdx++) {
    const ml = matrixLayers[mIdx];
    const ltype = (ml.TYPE || '').toUpperCase();
    const lname = ml.NAME || '';
    if (!lname || skippedTypes.has(ltype)) continue;
    const geom = layerBuckets[mIdx];
    const layerPolarity = normalizeLayerPolarity(ml.POLARITY);
    const hasSteps = Array.isArray(geom.polarity_steps) && geom.polarity_steps.length > 0;
    const hasGeom = geom.pads.length > 0 || geom.lines.length > 0 || geom.arcs.length > 0 || geom.polys.length > 0 || hasSteps || (geom.seen && layerPolarity === 'N');
    if (copperTypes.has(ltype) && hasGeom) {
      parseableCopperNames.push(lname);
    }
  }
  const topCopperName = parseableCopperNames[0] || '';
  const botCopperName = parseableCopperNames.length >= 2 ? parseableCopperNames[parseableCopperNames.length - 1] : '';

  const layersOut = [];
  let copperIdx = 0;
  let drillIdx = 0;
  let docColorIdx = 0;

  for (let mIdx = 0; mIdx < matrixLayers.length; mIdx++) {
    const ml = matrixLayers[mIdx];
    const ltype = (ml.TYPE || '').toUpperCase();
    const lname = ml.NAME || '';
    if (!lname || skippedTypes.has(ltype)) continue;
    const geom = layerBuckets[mIdx];
    const layerPolarity = normalizeLayerPolarity(ml.POLARITY);
    const hasSteps = Array.isArray(geom.polarity_steps) && geom.polarity_steps.length > 0;
    const hasGeom = geom.pads.length > 0 || geom.lines.length > 0 || geom.arcs.length > 0 || geom.polys.length > 0 || hasSteps || (geom.seen && layerPolarity === 'N');
    if (!hasGeom) continue;
    const lnameLow = lname.toLowerCase();

    let color, group, label, side;
    if (copperTypes.has(ltype)) {
      color = COPPER_COLORS[copperIdx % COPPER_COLORS.length];
      copperIdx++;
      group = 'copper';
      label = `${lname} (Copper L${copperIdx})`;
      side = lname === topCopperName ? 'top' : lname === botCopperName ? 'bot' : 'inner';
    } else if (ltype === 'DRILL') {
      color = DRILL_COLORS[drillIdx % DRILL_COLORS.length];
      drillIdx++;
      group = 'drill';
      const span = ml.START_NAME ? ` ${ml.START_NAME}–${ml.END_NAME || ''}` : '';
      label = `${lname} (Drill${span})`;
      side = 'both';
    } else {
      if (Object.prototype.hasOwnProperty.call(MISC_LAYER_COLORS, lnameLow)) {
        color = MISC_LAYER_COLORS[lnameLow];
      } else {
        color = DOC_LAYER_PALETTE[docColorIdx % DOC_LAYER_PALETTE.length];
        docColorIdx++;
      }
      if (ltype === 'SOLDER_MASK' || ltype === 'SOLDER_RESIST') group = 'solder_mask';
      else if (ltype === 'SOLDER_PASTE' || ltype === 'PASTE_MASK') group = 'solder_paste';
      else if (ltype === 'SILK_SCREEN' || ltype === 'SILKSCREEN') group = 'silk_screen';
      else group = ltype.toLowerCase() || 'document';
      const pretty = ltype.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
      label = `${lname} (${pretty})`;
      side = inferMiscSide(lname, mIdx, firstCopperPos, lastCopperPos, ml.CONTEXT || '');
    }

    const layerObj = {
      name: lname,
      label,
      type: ltype,
      group,
      side,
      color,
      polarity: layerPolarity,
      start_layer: ml.START_NAME || '',
      end_layer: ml.END_NAME || '',
      pads: geom.pads,
      lines: geom.lines,
      arcs: geom.arcs,
      polys: geom.polys,
    };
    if (hasSteps) layerObj.polarity_steps = geom.polarity_steps;
    layersOut.push(layerObj);
  }

  const allX = [];
  const allY = [];
  for (const c of profileContours) {
    for (const [px, py] of c.pts) {
      allX.push(px);
      allY.push(py);
    }
  }
  if (!allX.length) {
    const bboxLayers = layersOut.filter((l) => l.group === 'copper' || l.group === 'drill');
    const scanLayers = bboxLayers.length ? bboxLayers : layersOut;
    for (const lyr of scanLayers) {
      for (const p of lyr.pads) {
        allX.push(p[0]);
        allY.push(p[1]);
      }
      for (const s of lyr.lines) {
        allX.push(s[0], s[2]);
        allY.push(s[1], s[3]);
      }
      for (const a of lyr.arcs) {
        allX.push(a[0], a[2]);
        allY.push(a[1], a[3]);
      }
      for (const po of lyr.polys) {
        for (const c of po.c) {
          for (const [px, py] of c.pts) {
            allX.push(px);
            allY.push(py);
          }
        }
      }
    }
  }
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (let i = 0; i < allX.length; i++) {
    const x = allX[i];
    const y = allY[i];
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  const bbox = [
    roundNum(allX.length ? minX : 0.0),
    roundNum(allY.length ? minY : 0.0),
    roundNum(allX.length ? maxX : 10.0),
    roundNum(allY.length ? maxY : 10.0),
  ];

  const pcb = {
    source: file.name,
    step: boardStep,
    bbox,
    top_copper: topCopperName,
    bot_copper: botCopperName,
    profile: profileContours,
    nets: netNames,
    layers: layersOut,
    components,
  };
  return { pcb, odbBom };
}

// ─────────────────────────────────────────────────────────────────────────────
// 3b. Shared Geometry Helpers for GenCAD, IPC-2581, and Gerber Parsers
// ─────────────────────────────────────────────────────────────────────────────

function chainProfileSegments(rawPolylines, tol = 0.05) {
  const segs = [];
  for (const pl of rawPolylines || []) {
    if (!pl || pl.length < 2) continue;
    const pts = pl.map(([x, y]) => [roundNum(x), roundNum(y)]);
    const first = pts[0];
    const last = pts[pts.length - 1];
    if (pts.length >= 3 && Math.hypot(first[0] - last[0], first[1] - last[1]) <= tol) {
      segs.push({ pts, closed: true });
    } else {
      segs.push({ pts, closed: false });
    }
  }
  const contours = [];
  const open = [];
  for (const s of segs) {
    if (s.closed) contours.push({ i: 1, pts: s.pts });
    else open.push(s.pts);
  }
  const used = new Uint8Array(open.length);
  for (let i = 0; i < open.length; i++) {
    if (used[i]) continue;
    used[i] = 1;
    const chain = open[i].slice();
    let extended = true;
    while (extended) {
      extended = false;
      const tail = chain[chain.length - 1];
      let bestIdx = -1;
      let bestRev = false;
      let bestDist = tol;
      for (let j = 0; j < open.length; j++) {
        if (used[j]) continue;
        const cand = open[j];
        const dStart = Math.hypot(tail[0] - cand[0][0], tail[1] - cand[0][1]);
        if (dStart <= bestDist) {
          bestDist = dStart;
          bestIdx = j;
          bestRev = false;
        }
        const dEnd = Math.hypot(tail[0] - cand[cand.length - 1][0], tail[1] - cand[cand.length - 1][1]);
        if (dEnd <= bestDist) {
          bestDist = dEnd;
          bestIdx = j;
          bestRev = true;
        }
      }
      if (bestIdx >= 0) {
        used[bestIdx] = 1;
        const add = bestRev ? open[bestIdx].slice().reverse() : open[bestIdx];
        for (let k = 1; k < add.length; k++) chain.push(add[k]);
        extended = true;
      }
    }
    if (chain.length >= 3) {
      const head = chain[0];
      const tail = chain[chain.length - 1];
      if (Math.hypot(head[0] - tail[0], head[1] - tail[1]) > tol) {
        chain.push([head[0], head[1]]);
      }
      contours.push({ i: 1, pts: chain });
    }
  }
  if (contours.length > 1) {
    const contourAbsArea = (pts) => {
      let a = 0;
      const n = pts.length;
      for (let i = 0, j = n - 1; i < n; j = i++) {
        a += (pts[j][0] + pts[i][0]) * (pts[j][1] - pts[i][1]);
      }
      return Math.abs(a) * 0.5;
    };
    const pointInContour = (px, py, pts) => {
      let inside = false;
      const n = pts.length;
      for (let i = 0, j = n - 1; i < n; j = i++) {
        const xi = pts[i][0], yi = pts[i][1];
        const xj = pts[j][0], yj = pts[j][1];
        if (((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / (yj - yi) + xi)) {
          inside = !inside;
        }
      }
      return inside;
    };
    const meta = contours.map((c) => {
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (const [x, y] of c.pts) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
      return { area: contourAbsArea(c.pts), minX, minY, maxX, maxY };
    });
    for (let k = 0; k < contours.length; k++) {
      const pts = contours[k].pts;
      if (!pts.length) continue;
      const [tx, ty] = pts[0];
      const ak = meta[k].area;
      let depth = 0;
      for (let m = 0; m < contours.length; m++) {
        if (m === k) continue;
        const mm = meta[m];
        if (mm.area <= ak + 1e-6) continue;
        if (tx < mm.minX || tx > mm.maxX || ty < mm.minY || ty > mm.maxY) continue;
        if (pointInContour(tx, ty, contours[m].pts)) depth++;
      }
      contours[k].i = (depth % 2 === 1) ? 0 : 1;
    }
  }
  return contours;
}

function computePcbBbox(profileContours, layersOut) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  const pushPt = (x, y) => {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  };
  for (const c of profileContours || []) {
    for (const [px, py] of c.pts || []) pushPt(px, py);
  }
  if (!Number.isFinite(minX)) {
    const bboxLayers = (layersOut || []).filter((l) => l.group === 'copper' || l.group === 'drill');
    const scanLayers = bboxLayers.length ? bboxLayers : (layersOut || []);
    for (const lyr of scanLayers) {
      for (const p of lyr.pads || []) pushPt(p[0], p[1]);
      for (const s of lyr.lines || []) {
        pushPt(s[0], s[1]);
        pushPt(s[2], s[3]);
      }
      for (const a of lyr.arcs || []) {
        pushPt(a[0], a[1]);
        pushPt(a[2], a[3]);
      }
      for (const poly of lyr.polys || []) {
        for (const c of poly.c || []) {
          for (const [px, py] of c.pts || []) pushPt(px, py);
        }
      }
    }
  }
  if (!Number.isFinite(minX)) return [0, 0, 10, 10];
  return [roundNum(minX), roundNum(minY), roundNum(maxX), roundNum(maxY)];
}

function createNetRegistry() {
  const netNames = ['$NONE$'];
  const netToIdx = new Map([['$NONE$', 0], ['', 0]]);
  const getOrAdd = (rawName) => {
    const name = String(rawName || '').trim();
    if (!name || name === '$NONE$') return 0;
    const existing = netToIdx.get(name);
    if (existing !== undefined) return existing;
    const idx = netNames.length;
    netNames.push(name);
    netToIdx.set(name, idx);
    return idx;
  };
  return { netNames, netToIdx, getOrAdd };
}

function rotatePointCcw(x, y, ccwDeg, mirrorX = false) {
  const lx = mirrorX ? -x : x;
  if (!ccwDeg) return [lx, y];
  const rad = (ccwDeg * Math.PI) / 180.0;
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return [lx * c - y * s, lx * s + y * c];
}

// ─────────────────────────────────────────────────────────────────────────────
// 3c. GenCAD 1.4 Parser
// ─────────────────────────────────────────────────────────────────────────────

async function isGencadFile(file) {
  try {
    const headBuf = file.slice ? await file.slice(0, 2048).arrayBuffer() : await file.arrayBuffer();
    const head = new TextDecoder('latin1').decode(new Uint8Array(headBuf, 0, Math.min(headBuf.byteLength, 2048)));
    return /\$HEADER\b/i.test(head) && /\bGENCAD\b/i.test(head);
  } catch (_) {
    return false;
  }
}

function transformGencadPoint(x, y, ccwDeg, mirrorX = false, mirrorY = false) {
  const lx = mirrorX ? -x : x;
  const ly = mirrorY ? -y : y;
  if (!ccwDeg) return [lx, ly];
  const rad = (ccwDeg * Math.PI) / 180.0;
  const c = Math.cos(rad);
  const s = Math.sin(rad);
  return [lx * c - ly * s, lx * s + ly * c];
}

function parseGencadMirrorFlags(rawTok) {
  const t = String(rawTok || '').trim().toUpperCase();
  if (!t || t === '0' || t === 'NO' || t === 'NONE' || t === 'N') {
    return { mirrorX: false, mirrorY: false, explicit: false };
  }
  if (t === 'MIRRORX' || t === '1' || t === 'X') {
    return { mirrorX: true, mirrorY: false, explicit: true };
  }
  if (t === 'MIRRORY' || t === '2' || t === 'Y') {
    return { mirrorX: false, mirrorY: true, explicit: true };
  }
  if (t === 'MIRRORXY' || t === 'MIRRORYX' || t === 'BOTH' || t === '3' || t === 'XY') {
    return { mirrorX: true, mirrorY: true, explicit: true };
  }
  return { mirrorX: false, mirrorY: false, explicit: false };
}

function interpolateGencadArc(xs, ys, xe, ye, xc, yc, cw = false, maxSegDeg = 12.0) {
  return [[roundNum(xs), roundNum(ys)], ...interpolateArc(xs, ys, xe, ye, xc, yc, cw, maxSegDeg)];
}

function resolveGencadScale(toks) {
  if (!toks || toks.length < 2) return null;
  const u = String(toks[1] || '').trim().toUpperCase();
  if (u === 'MM' || u === 'MILLIMETER' || u === 'MILLIMETERS') return 1.0;
  if (u === 'MM100') return 0.01;
  if (u === 'INCH' || u === 'INCHES') return INCH_TO_MM;
  if (u === 'THOU' || u === 'MIL' || u === 'MILS') return 0.0254;
  if (u === 'CM') return 10.0;
  if (u === 'USER' && toks.length >= 3) {
    const denom = parseFloat(toks[2]);
    if (Number.isFinite(denom) && denom > 0) return INCH_TO_MM / denom;
  }
  if ((u === 'USERM' || u === 'USERMM') && toks.length >= 3) {
    const denom = parseFloat(toks[2]);
    if (Number.isFinite(denom) && denom > 0) return 1.0 / denom;
  }
  return null;
}

function inferGencadNonCopperSide(name) {
  if (
    /(?:^|[._-])(BOT|BOTTOM|BACK|B)(?:$|[._-])/.test(name) ||
    name === 'SMB' ||
    name === 'SPB' ||
    name === 'SSB' ||
    name === 'ASB' ||
    name.startsWith('B.')
  ) {
    return 'bot';
  }
  if (
    /(?:^|[._-])(TOP|FRONT|F|COMP)(?:$|[._-])/.test(name) ||
    name === 'SMT' ||
    name === 'SPT' ||
    name === 'SST' ||
    name === 'AST' ||
    name.startsWith('F.')
  ) {
    return 'top';
  }
  return 'top';
}

function classifyGencadLayer(rawName) {
  const name = String(rawName || '').trim().toUpperCase();
  if (!name) return { kind: 'ignore', name: '' };

  if (name === 'ALL' || name === 'ALL_LAYERS' || name === 'ALLCOPPER' || name === 'ALL_COPPER') {
    return { kind: 'wildcard', target: 'ALL', name };
  }
  if (
    name === 'INNER' ||
    name === 'INNERS' ||
    name === 'INNER_LAYERS' ||
    name === 'ALL_INNER' ||
    name === 'INTERNAL' ||
    name === 'INTERNAL_LAYERS'
  ) {
    return { kind: 'wildcard', target: 'INNER', name };
  }
  if (name === 'NONE' || name === 'DRILL' || name === 'DRILLS' || name === 'HOLE' || name === 'HOLES' || name === 'NC_DRILL') {
    return { kind: 'ignore', name };
  }

  if (
    /(?:^|[._-])(SOLDER_?MASK|SOLD_?MASK|MASK|SMT|SMB)(?:$|[._-])/.test(name) ||
    name === 'SOLDERMASK' ||
    name === 'SOLDER_MASK'
  ) {
    return { kind: 'non_copper', name, type: 'SOLDER_MASK', group: 'solder_mask', side: inferGencadNonCopperSide(name) };
  }
  if (
    /(?:^|[._-])(SOLDER_?PASTE|PASTE_?MASK|PASTE|SPT|SPB)(?:$|[._-])/.test(name) ||
    name === 'SOLDERPASTE' ||
    name === 'SOLDER_PASTE'
  ) {
    return { kind: 'non_copper', name, type: 'SOLDER_PASTE', group: 'solder_paste', side: inferGencadNonCopperSide(name) };
  }
  if (/(?:^|[._-])(SILK_?SCREEN|SILK|SILKS|SST|SSB)(?:$|[._-])/.test(name)) {
    return { kind: 'non_copper', name, type: 'SILK_SCREEN', group: 'silk_screen', side: inferGencadNonCopperSide(name) };
  }
  if (
    /(?:^|[._-])(ASSEMBLY|ASSY|AST|ASB|FAB|COURTYARD|CRTYD|KEEPOUT|DOC|DOCUMENT|MECH|MECHANICAL|OUTLINE|EDGE|BOARD|DIELECTRIC|ADHESIVE|GLUE)(?:$|[._-])/.test(
      name
    )
  ) {
    return { kind: 'non_copper', name, type: 'DOCUMENT', group: 'document', side: inferGencadNonCopperSide(name) };
  }

  return { kind: 'copper', name };
}

function flipGencadLayerSide(rawName, stackupTop, stackupBot) {
  const name = String(rawName || '').trim().toUpperCase();
  if (!name) return name;
  const cls = classifyGencadLayer(name);
  if (cls.kind === 'wildcard' || cls.kind === 'ignore') return name;
  if (cls.kind === 'copper') {
    if (name === stackupTop || name === 'TOP') return stackupBot;
    if (name === stackupBot || name === 'BOTTOM' || name === 'BOT') return stackupTop;
    return name;
  }
  // Flip top/bottom on non-copper layers (mask, paste, silkscreen, document)
  if (name === 'SMT') return 'SMB';
  if (name === 'SMB') return 'SMT';
  if (name === 'SPT') return 'SPB';
  if (name === 'SPB') return 'SPT';
  if (name === 'SST') return 'SSB';
  if (name === 'SSB') return 'SST';
  if (name === 'AST') return 'ASB';
  if (name === 'ASB') return 'AST';
  if (name.startsWith('F.')) return 'B.' + name.slice(2);
  if (name.startsWith('B.')) return 'F.' + name.slice(2);
  if (/(?:^|[._-])TOP(?:$|[._-])/.test(name)) {
    return name.replace(/(^|[._-])TOP($|[._-])/, '$1BOTTOM$2');
  }
  if (/(?:^|[._-])(BOTTOM|BOT)(?:$|[._-])/.test(name)) {
    return name.replace(/(^|[._-])(BOTTOM|BOT)($|[._-])/, '$1TOP$3');
  }
  return name;
}

function buildGencadCopperStackup(discoveredCopper) {
  const isTopLike = (k) => k === 'TOP' || k === 'F.CU' || k === 'L1' || k === 'TOP_COPPER' || k === 'COMPONENT' || k === 'COMP';
  const isBotLike = (k) => k === 'BOTTOM' || k === 'BOT' || k === 'B.CU' || k === 'BOTTOM_COPPER' || k === 'SOLDER';

  const orderIdx = new Map();
  let topLayer = '';
  let botLayer = '';
  const innerList = [];

  for (const raw of discoveredCopper) {
    const k = String(raw || '').trim().toUpperCase();
    if (!k || orderIdx.has(k)) continue;
    orderIdx.set(k, orderIdx.size);
    if (isTopLike(k)) {
      if (!topLayer) topLayer = k;
    } else if (isBotLike(k)) {
      if (!botLayer) botLayer = k;
    } else {
      innerList.push(k);
    }
  }

  if (!topLayer) topLayer = botLayer === 'B.CU' ? 'F.CU' : 'TOP';
  if (!botLayer) botLayer = topLayer === 'F.CU' ? 'B.CU' : 'BOTTOM';

  innerList.sort((a, b) => {
    const ma = a.match(/(\d+)/);
    const mb = b.match(/(\d+)/);
    const ra = ma ? parseInt(ma[1], 10) : 500;
    const rb = mb ? parseInt(mb[1], 10) : 500;
    if (ra !== rb) return ra - rb;
    return (orderIdx.get(a) || 0) - (orderIdx.get(b) || 0);
  });

  const stackup = [topLayer, ...innerList, botLayer];
  return { stackup, topLayer, botLayer, innerLayers: innerList };
}

async function parseGencadFile(file) {
  let text = '';
  const lowName = String(file.name || '').toLowerCase();
  if (lowName.endsWith('.zip')) {
    const buf = await file.arrayBuffer();
    const z = await parseZip(buf);
    for (const k of z.names) {
      if (k.includes('__MACOSX') || k.endsWith('/')) continue;
      const base = k.split('/').pop() || '';
      if (base.startsWith('.')) continue;
      if (isGencadFileName(k)) {
        const bytes = await z.readBytes(k);
        if (bytes) {
          const head = new TextDecoder('latin1').decode(bytes.subarray(0, 2048));
          if (/\$HEADER\b/i.test(head) && /\bGENCAD\b/i.test(head)) {
            text = new TextDecoder('utf-8').decode(bytes);
            break;
          }
        }
      }
    }
    if (!text) {
      throw new Error(`No valid GenCAD (.cad/.gcd) file found inside "${file.name}".`);
    }
  } else {
    text = typeof file.text === 'function' ? await file.text() : new TextDecoder('utf-8').decode(await file.arrayBuffer());
  }
  const lines = text.split(/\r?\n/);

  // ── PASS 1: Collect raw definitions, units, and discover copper stackup ───
  let scale = INCH_TO_MM;
  let boardStep = String(file.name || 'gencad').replace(/\.[^.]+$/, '');
  const rawBoardItems = [];
  const rawPads = [];
  const rawPadstacks = [];
  const rawShapes = [];
  const devices = new Map();
  const rawTrackWidths = new Map();
  const netReg = createNetRegistry();
  const compPinNet = new Map(); // `${ref}\0${pin}` -> netName
  const rawComponents = [];
  const rawRouteItems = [];
  const discoveredCopper = [];
  const discoveredCopperSet = new Set();

  const recordDiscoveredLayer = (rawLyr) => {
    const cls = classifyGencadLayer(rawLyr);
    if (cls.kind === 'copper' && !discoveredCopperSet.has(cls.name)) {
      discoveredCopperSet.add(cls.name);
      discoveredCopper.push(cls.name);
    }
  };

  let sec = '';
  let curPad = null;
  let curPadstack = null;
  let curShape = null;
  let curComp = null;
  let curDev = null;
  let curSignal = '';

  const flushRawPad = () => {
    if (curPad) {
      rawPads.push(curPad);
      curPad = null;
    }
  };

  for (let i = 0; i < lines.length; i++) {
    const ln = lines[i].trim();
    if (!ln || ln.startsWith('#') || ln.startsWith(';')) continue;
    if (ln.startsWith('$END')) {
      if (sec === '$PADS') flushRawPad();
      sec = '';
      curPadstack = null;
      curShape = null;
      curComp = null;
      curDev = null;
      continue;
    }
    if (ln.startsWith('$')) {
      if (sec === '$PADS') flushRawPad();
      sec = ln.split(/\s+/)[0].toUpperCase();
      continue;
    }
    const toks = tokenizeQuotedLine(ln);
    if (!toks.length) continue;
    const kw = toks[0].toUpperCase();

    if (sec === '$HEADER') {
      if (kw === 'UNITS' && toks.length >= 2) {
        const resolved = resolveGencadScale(toks);
        if (resolved !== null) scale = resolved;
      } else if (kw === 'DRAWING' && toks.length >= 2) {
        const d = toks[1].replace(/\\/g, '/').split('/').pop().replace(/\.[^.]+$/, '');
        if (d) boardStep = d;
      }
    } else if (sec === '$BOARD') {
      if (kw === 'LINE' && toks.length >= 5) {
        rawBoardItems.push({
          kw: 'LINE',
          x1: parseFloat(toks[1]),
          y1: parseFloat(toks[2]),
          x2: parseFloat(toks[3]),
          y2: parseFloat(toks[4]),
        });
      } else if (kw === 'ARC' && toks.length >= 7) {
        rawBoardItems.push({
          kw: 'ARC',
          xs: parseFloat(toks[1]),
          ys: parseFloat(toks[2]),
          xe: parseFloat(toks[3]),
          ye: parseFloat(toks[4]),
          xc: parseFloat(toks[5]),
          yc: parseFloat(toks[6]),
        });
      } else if (kw === 'CIRCLE' && toks.length >= 4) {
        rawBoardItems.push({
          kw: 'CIRCLE',
          cx: parseFloat(toks[1]),
          cy: parseFloat(toks[2]),
          r: Math.abs(parseFloat(toks[3]) || 0),
        });
      }
    } else if (sec === '$PADS') {
      if (kw === 'PAD' && toks.length >= 3) {
        flushRawPad();
        curPad = {
          name: toks[1],
          kind: (toks[2] || '').toUpperCase(),
          drill: parseFloat(toks[3] || '0') || 0,
          hasCircle: false,
          hasRect: false,
          hasArc: false,
          cx: 0,
          cy: 0,
          r: 0,
          rx: 0,
          ry: 0,
          rw: 0,
          rh: 0,
          minX: Infinity,
          minY: Infinity,
          maxX: -Infinity,
          maxY: -Infinity,
        };
      } else if (curPad) {
        if (kw === 'CIRCLE' && toks.length >= 4) {
          curPad.hasCircle = true;
          curPad.cx = parseFloat(toks[1]) || 0;
          curPad.cy = parseFloat(toks[2]) || 0;
          curPad.r = Math.abs(parseFloat(toks[3]) || 0);
        } else if (kw === 'RECTANGLE' && toks.length >= 5) {
          curPad.hasRect = true;
          curPad.rx = parseFloat(toks[1]) || 0;
          curPad.ry = parseFloat(toks[2]) || 0;
          curPad.rw = parseFloat(toks[3]) || 0;
          curPad.rh = parseFloat(toks[4]) || 0;
        } else if ((kw === 'LINE' || kw === 'ARC') && toks.length >= 5) {
          if (kw === 'ARC') curPad.hasArc = true;
          const x1 = parseFloat(toks[1]), y1 = parseFloat(toks[2]);
          const x2 = parseFloat(toks[3]), y2 = parseFloat(toks[4]);
          if (Number.isFinite(x1) && Number.isFinite(y1)) {
            curPad.minX = Math.min(curPad.minX, x1, x2);
            curPad.maxX = Math.max(curPad.maxX, x1, x2);
            curPad.minY = Math.min(curPad.minY, y1, y2);
            curPad.maxY = Math.max(curPad.maxY, y1, y2);
          }
        }
      }
    } else if (sec === '$PADSTACKS') {
      if (kw === 'PADSTACK' && toks.length >= 2) {
        curPadstack = { name: toks[1], rawDrill: parseFloat(toks[2] || '0') || 0, pads: [] };
        rawPadstacks.push(curPadstack);
      } else if (kw === 'PAD' && curPadstack && toks.length >= 3) {
        const lyr = toks[2].toUpperCase();
        recordDiscoveredLayer(lyr);
        curPadstack.pads.push({
          padName: toks[1],
          layer: lyr,
          rot: parseFloat(toks[3] || '0') || 0,
          mirror: toks[4] || '0',
        });
      }
    } else if (sec === '$SHAPES') {
      if (kw === 'SHAPE' && toks.length >= 2) {
        curShape = { name: toks[1], lines: [], arcs: [], circles: [], pins: [] };
        rawShapes.push(curShape);
      } else if (curShape) {
        if (kw === 'LINE' && toks.length >= 5) {
          curShape.lines.push([parseFloat(toks[1]), parseFloat(toks[2]), parseFloat(toks[3]), parseFloat(toks[4])]);
        } else if (kw === 'CIRCLE' && toks.length >= 4) {
          curShape.circles.push([parseFloat(toks[1]), parseFloat(toks[2]), Math.abs(parseFloat(toks[3]) || 0)]);
        } else if (kw === 'ARC' && toks.length >= 7) {
          curShape.arcs.push([
            parseFloat(toks[1]),
            parseFloat(toks[2]),
            parseFloat(toks[3]),
            parseFloat(toks[4]),
            parseFloat(toks[5]),
            parseFloat(toks[6]),
          ]);
        } else if (kw === 'PIN' && toks.length >= 6) {
          const lyr = (toks[5] || 'TOP').toUpperCase();
          recordDiscoveredLayer(lyr);
          curShape.pins.push({
            pin: toks[1],
            padRef: toks[2],
            x: parseFloat(toks[3]),
            y: parseFloat(toks[4]),
            layer: lyr,
            rot: parseFloat(toks[6] || '0') || 0,
            mirror: toks[7] || '0',
          });
        }
      }
    } else if (sec === '$DEVICES') {
      if (kw === 'DEVICE' && toks.length >= 2) {
        curDev = { name: toks[1], part: '', pkg: '', desc: '' };
        devices.set(curDev.name, curDev);
      } else if (curDev) {
        if (kw === 'PART' && toks.length >= 2) curDev.part = toks[1];
        else if (kw === 'PACKAGE' && toks.length >= 2) curDev.pkg = toks[1];
        else if ((kw === 'DESC' || kw === 'DESCRIPTION') && toks.length >= 2) curDev.desc = toks[1];
      }
    } else if (sec === '$SIGNALS') {
      if (kw === 'SIGNAL' && toks.length >= 2) {
        curSignal = toks[1];
        netReg.getOrAdd(curSignal);
      } else if (kw === 'NODE' && toks.length >= 3 && curSignal) {
        compPinNet.set(`${toks[1]}\0${toks[2]}`, curSignal);
      }
    } else if (sec === '$COMPONENTS') {
      if (kw === 'COMPONENT' && toks.length >= 2) {
        curComp = {
          refdes: toks[1],
          device: '',
          x: 0,
          y: 0,
          layer: 'TOP',
          rot: 0,
          shapeName: '',
          mirrorX: false,
          mirrorY: false,
          mirrorExplicit: false,
          flip: false,
          value: '',
        };
        rawComponents.push(curComp);
      } else if (curComp) {
        if (kw === 'DEVICE' && toks.length >= 2) curComp.device = toks[1];
        else if (kw === 'PLACE' && toks.length >= 3) {
          curComp.x = parseFloat(toks[1]) || 0;
          curComp.y = parseFloat(toks[2]) || 0;
        } else if (kw === 'LAYER' && toks.length >= 2) {
          curComp.layer = toks[1].toUpperCase();
          recordDiscoveredLayer(curComp.layer);
        } else if (kw === 'ROTATION' && toks.length >= 2) {
          curComp.rot = parseFloat(toks[1]) || 0;
        } else if (kw === 'SHAPE' && toks.length >= 2) {
          curComp.shapeName = toks[1];
          const mf = parseGencadMirrorFlags(toks[2]);
          const fTok = (toks[3] || '').toUpperCase();
          curComp.mirrorX = mf.mirrorX;
          curComp.mirrorY = mf.mirrorY;
          curComp.mirrorExplicit = mf.explicit;
          curComp.flip = fTok === 'FLIP' || fTok === '1';
        } else if (kw === 'SHEET' && toks.length >= 2) {
          const vm = toks[1].match(/Value:\s*(.+)$/i);
          if (vm) curComp.value = vm[1].trim();
        }
      }
    } else if (sec === '$TRACKS') {
      if (kw === 'TRACK' && toks.length >= 3) {
        rawTrackWidths.set(toks[1], Math.abs(parseFloat(toks[2]) || 0));
      }
    } else if (sec === '$ROUTES') {
      if (kw === 'LAYER' && toks.length >= 2) {
        recordDiscoveredLayer(toks[1]);
      } else if (kw === 'PLANE' && toks.length >= 3 && !Number.isFinite(parseFloat(toks[2]))) {
        recordDiscoveredLayer(toks[2]);
      }
      rawRouteItems.push({ kw, toks });
    }
  }
  flushRawPad();

  // ── PASS 2: Resolve units, canonical stackup, and emit geometry ───────────
  const { stackup: copperStackup, topLayer: stackupTop, botLayer: stackupBot, innerLayers: innerCopperLayers } =
    buildGencadCopperStackup(discoveredCopper);

  const copperBuckets = new Map(); // copperLayerName -> { name, pads, lines, arcs, polys }
  const nonCopperBuckets = new Map(); // nonCopperLayerName -> { name, type, group, side, pads, lines, arcs, polys }
  const drillPads = [];

  const getCopperBucket = (name) => {
    const key = String(name || stackupTop).trim().toUpperCase();
    let b = copperBuckets.get(key);
    if (!b) {
      b = { name: key, pads: [], lines: [], arcs: [], polys: [] };
      copperBuckets.set(key, b);
    }
    return b;
  };

  const getNonCopperBucket = (name, type, group, side) => {
    const key = String(name || '').trim().toUpperCase();
    let b = nonCopperBuckets.get(key);
    if (!b) {
      b = { name: key, type, group, side, pads: [], lines: [], arcs: [], polys: [] };
      nonCopperBuckets.set(key, b);
    }
    return b;
  };

  const resolveLayerBuckets = (rawLyr) => {
    const cls = classifyGencadLayer(rawLyr);
    if (cls.kind === 'ignore') return [];
    if (cls.kind === 'wildcard') {
      const targets = cls.target === 'ALL' ? copperStackup : innerCopperLayers;
      return targets.map((name) => getCopperBucket(name));
    }
    if (cls.kind === 'non_copper') {
      return [getNonCopperBucket(cls.name, cls.type, cls.group, cls.side)];
    }
    return [getCopperBucket(cls.name)];
  };

  // Finalize scaled pad definitions
  const padDefs = new Map();
  for (const rp of rawPads) {
    if (rp.hasCircle) {
      padDefs.set(rp.name, {
        t: 'c',
        w: roundNum(rp.r * 2 * scale),
        h: roundNum(rp.r * 2 * scale),
        drill: roundNum(rp.drill * scale),
        ox: roundNum(rp.cx * scale),
        oy: roundNum(rp.cy * scale),
      });
    } else if (rp.hasRect) {
      padDefs.set(rp.name, {
        t: 'r',
        w: roundNum(Math.abs(rp.rw) * scale),
        h: roundNum(Math.abs(rp.rh) * scale),
        drill: roundNum(rp.drill * scale),
        ox: roundNum((rp.rx + rp.rw * 0.5) * scale),
        oy: roundNum((rp.ry + rp.rh * 0.5) * scale),
      });
    } else if (Number.isFinite(rp.minX)) {
      const w = (rp.maxX - rp.minX) * scale;
      const h = (rp.maxY - rp.minY) * scale;
      const t = rp.hasArc ? 'o' : 'r';
      padDefs.set(rp.name, {
        t,
        w: roundNum(Math.max(w, 0.05)),
        h: roundNum(Math.max(h, 0.05)),
        drill: roundNum(rp.drill * scale),
        ox: roundNum(((rp.minX + rp.maxX) * 0.5) * scale),
        oy: roundNum(((rp.minY + rp.maxY) * 0.5) * scale),
      });
    } else {
      const d = Math.max(rp.drill * scale, 0.3);
      padDefs.set(rp.name, { t: 'c', w: roundNum(d), h: roundNum(d), drill: roundNum(rp.drill * scale), ox: 0, oy: 0 });
    }
  }

  // Finalize scaled padstacks
  const padstacks = new Map();
  for (const rps of rawPadstacks) {
    padstacks.set(rps.name, {
      name: rps.name,
      drill: rps.rawDrill * scale,
      pads: rps.pads,
    });
  }

  // Finalize scaled track widths
  const trackWidths = new Map();
  for (const [tname, rw] of rawTrackWidths.entries()) {
    trackWidths.set(tname, rw * scale);
  }

  // Finalize scaled shapes (preserving arc start points)
  const shapes = new Map();
  for (const rs of rawShapes) {
    const sh = {
      name: rs.name,
      lines: [],
      circles: [],
      pins: [],
      minX: Infinity,
      minY: Infinity,
      maxX: -Infinity,
      maxY: -Infinity,
    };
    const expandBox = (x, y) => {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return;
      if (x < sh.minX) sh.minX = x;
      if (x > sh.maxX) sh.maxX = x;
      if (y < sh.minY) sh.minY = y;
      if (y > sh.maxY) sh.maxY = y;
    };
    for (const [rx1, ry1, rx2, ry2] of rs.lines) {
      const x1 = rx1 * scale, y1 = ry1 * scale, x2 = rx2 * scale, y2 = ry2 * scale;
      sh.lines.push([x1, y1, x2, y2]);
      expandBox(x1, y1);
      expandBox(x2, y2);
    }
    for (const [rcx, rcy, rr] of rs.circles) {
      const cx = rcx * scale, cy = rcy * scale, r = rr * scale;
      sh.circles.push([cx, cy, r]);
      expandBox(cx - r, cy - r);
      expandBox(cx + r, cy + r);
    }
    for (const [rxs, rys, rxe, rye, rxc, ryc] of rs.arcs) {
      const pts = interpolateGencadArc(
        rxs * scale,
        rys * scale,
        rxe * scale,
        rye * scale,
        rxc * scale,
        ryc * scale,
        false,
        15.0
      );
      for (let k = 0; k < pts.length - 1; k++) {
        sh.lines.push([pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]]);
        expandBox(pts[k][0], pts[k][1]);
      }
      if (pts.length) expandBox(pts[pts.length - 1][0], pts[pts.length - 1][1]);
    }
    for (const rp of rs.pins) {
      const px = rp.x * scale;
      const py = rp.y * scale;
      sh.pins.push({
        pin: rp.pin,
        padRef: rp.padRef,
        x: px,
        y: py,
        layer: rp.layer,
        rot: rp.rot,
        mirror: rp.mirror,
      });
      expandBox(px, py);
    }
    shapes.set(sh.name, sh);
  }

  // Finalize scaled $BOARD outline (preserving arc start points)
  const boardRawLines = [];
  for (const bi of rawBoardItems) {
    if (bi.kw === 'LINE') {
      boardRawLines.push([
        [bi.x1 * scale, bi.y1 * scale],
        [bi.x2 * scale, bi.y2 * scale],
      ]);
    } else if (bi.kw === 'ARC') {
      boardRawLines.push(
        interpolateGencadArc(
          bi.xs * scale,
          bi.ys * scale,
          bi.xe * scale,
          bi.ye * scale,
          bi.xc * scale,
          bi.yc * scale,
          false,
          12.0
        )
      );
    } else if (bi.kw === 'CIRCLE' && bi.r > 0) {
      const cx = bi.cx * scale;
      const cy = bi.cy * scale;
      const r = bi.r * scale;
      boardRawLines.push(interpolateGencadArc(cx + r, cy, cx + r, cy, cx, cy, false, 12.0));
    }
  }

  // Resolve $ROUTES (traces, arcs, vias, copper planes & polygon pours)
  let curRouteNetIdx = 0;
  let curRouteWidth = 0.2;
  let curRouteLayer = stackupTop;
  let curPlane = null;

  const flushPlaneVerts = (plane) => {
    if (!plane || plane.curVerts.length < 3) {
      if (plane) plane.curVerts = [];
      return;
    }
    const pts = plane.curVerts.slice();
    const first = pts[0];
    const last = pts[pts.length - 1];
    if (Math.hypot(first[0] - last[0], first[1] - last[1]) > 0.08) {
      pts.push([first[0], first[1]]);
    }
    if (plane.inHole) plane.holeSegs.push(pts);
    else plane.outerSegs.push(pts);
    plane.curVerts = [];
  };

  const flushActivePlane = () => {
    if (!curPlane) return;
    flushPlaneVerts(curPlane);
    const outerContours = chainProfileSegments(curPlane.outerSegs, 0.08);
    const holeContours = chainProfileSegments(curPlane.holeSegs, 0.08).map((c) => ({ i: 0, pts: c.pts }));
    const contours = [...outerContours, ...holeContours];
    if (contours.length) {
      const buckets = resolveLayerBuckets(curPlane.layer);
      for (const b of buckets) {
        b.polys.push({ n: curPlane.netIdx, c: contours });
      }
    }
    curPlane = null;
  };

  const startPlane = (layerName, netIdx) => {
    flushActivePlane();
    curPlane = {
      layer: layerName,
      netIdx,
      outerSegs: [],
      holeSegs: [],
      inHole: false,
      curVerts: [],
    };
  };

  const parseInlinePolygonPts = (toks) => {
    // Supports "POLYGON x1 y1 x2 y2 x3 y3 ..." or "POLYGON <name> x1 y1 x2 y2 x3 y3 ..."
    let startIdx = 1;
    if (toks.length >= 2 && !Number.isFinite(parseFloat(toks[1]))) {
      startIdx = 2;
    }
    const coords = [];
    for (let k = startIdx; k < toks.length; k++) {
      const v = parseFloat(toks[k]);
      if (!Number.isFinite(v)) return null;
      coords.push(v * scale);
    }
    if (coords.length < 6 || coords.length % 2 !== 0) return null;
    const pts = [];
    for (let k = 0; k < coords.length; k += 2) {
      pts.push([roundNum(coords[k]), roundNum(coords[k + 1])]);
    }
    const first = pts[0];
    const last = pts[pts.length - 1];
    if (Math.hypot(first[0] - last[0], first[1] - last[1]) > 0.08) {
      pts.push([first[0], first[1]]);
    }
    return pts;
  };

  for (const item of rawRouteItems) {
    const { kw, toks } = item;
    if (kw === 'ROUTE' && toks.length >= 2) {
      flushActivePlane();
      curRouteNetIdx = netReg.getOrAdd(toks[1]);
    } else if (kw === 'TRACK' && toks.length >= 2) {
      flushActivePlane();
      const tw = trackWidths.get(toks[1]);
      if (tw && tw > 0) curRouteWidth = tw;
    } else if (kw === 'LAYER' && toks.length >= 2) {
      const nextLayer = toks[1].toUpperCase();
      if (curPlane && curPlane.outerSegs.length === 0 && curPlane.holeSegs.length === 0 && curPlane.curVerts.length === 0) {
        curPlane.layer = nextLayer;
      } else {
        flushActivePlane();
      }
      curRouteLayer = nextLayer;
    } else if (kw === 'ENDPLANE' || kw === 'ENDPOLYGON' || kw === 'ENDAREA' || kw === 'ENDPOUR' || kw === 'END') {
      flushActivePlane();
    } else if (kw === 'PLANE' || kw === 'AREA' || kw === 'POUR' || kw === 'COPPER' || kw === 'REGION' || kw === 'FILLED') {
      let planeLayer = curRouteLayer;
      let planeNetIdx = curRouteNetIdx;
      if (toks.length >= 3 && !Number.isFinite(parseFloat(toks[2]))) {
        planeLayer = toks[2].toUpperCase();
      }
      if (planeNetIdx === 0 && toks.length >= 2 && netReg.netToIdx.has(toks[1])) {
        planeNetIdx = netReg.netToIdx.get(toks[1]);
      }
      startPlane(planeLayer, planeNetIdx);
    } else if (kw === 'POLYGON' || kw === 'POLY') {
      const inlinePts = parseInlinePolygonPts(toks);
      if (inlinePts) {
        if (curPlane) {
          flushPlaneVerts(curPlane);
          if (curPlane.inHole) curPlane.holeSegs.push(inlinePts);
          else curPlane.outerSegs.push(inlinePts);
        } else {
          const buckets = resolveLayerBuckets(curRouteLayer);
          for (const b of buckets) {
            b.polys.push({ n: curRouteNetIdx, c: [{ i: 1, pts: inlinePts }] });
          }
        }
      } else {
        let planeLayer = curRouteLayer;
        if (toks.length >= 3 && !Number.isFinite(parseFloat(toks[2]))) {
          planeLayer = toks[2].toUpperCase();
        }
        startPlane(planeLayer, curRouteNetIdx);
      }
    } else if (curPlane && (kw === 'NET' || kw === 'SIGNAL') && toks.length >= 2) {
      curPlane.netIdx = netReg.getOrAdd(toks[1]);
    } else if (curPlane && (kw === 'CUTOUT' || kw === 'VOID' || kw === 'HOLE' || kw === 'ANTIPAD')) {
      flushPlaneVerts(curPlane);
      curPlane.inHole = true;
    } else if (curPlane && (kw === 'OUTLINE' || kw === 'BORDER' || kw === 'ISLAND' || kw === 'CONTOUR')) {
      flushPlaneVerts(curPlane);
      curPlane.inHole = false;
    } else if (curPlane && kw === 'VERTEX' && toks.length >= 3) {
      curPlane.curVerts.push([roundNum(parseFloat(toks[1]) * scale), roundNum(parseFloat(toks[2]) * scale)]);
    } else if (kw === 'RECTANGLE' && toks.length >= 5) {
      const rx = parseFloat(toks[1]) * scale;
      const ry = parseFloat(toks[2]) * scale;
      const rw = parseFloat(toks[3]) * scale;
      const rh = parseFloat(toks[4]) * scale;
      const rectPts = [
        [roundNum(rx), roundNum(ry)],
        [roundNum(rx + rw), roundNum(ry)],
        [roundNum(rx + rw), roundNum(ry + rh)],
        [roundNum(rx), roundNum(ry + rh)],
        [roundNum(rx), roundNum(ry)],
      ];
      if (curPlane) {
        flushPlaneVerts(curPlane);
        if (curPlane.inHole) curPlane.holeSegs.push(rectPts);
        else curPlane.outerSegs.push(rectPts);
      } else {
        const buckets = resolveLayerBuckets(curRouteLayer);
        for (const b of buckets) {
          b.polys.push({ n: curRouteNetIdx, c: [{ i: 1, pts: rectPts }] });
        }
      }
    } else if (curPlane && kw === 'CIRCLE' && toks.length >= 4) {
      const cx = parseFloat(toks[1]) * scale;
      const cy = parseFloat(toks[2]) * scale;
      const r = Math.abs(parseFloat(toks[3]) || 0) * scale;
      if (r > 0) {
        flushPlaneVerts(curPlane);
        const circlePts = interpolateGencadArc(cx + r, cy, cx + r, cy, cx, cy, false, 15.0);
        if (curPlane.inHole) curPlane.holeSegs.push(circlePts);
        else curPlane.outerSegs.push(circlePts);
      }
    } else if (kw === 'LINE' && toks.length >= 5) {
      const x1 = parseFloat(toks[1]) * scale;
      const y1 = parseFloat(toks[2]) * scale;
      const x2 = parseFloat(toks[3]) * scale;
      const y2 = parseFloat(toks[4]) * scale;
      if (curPlane) {
        flushPlaneVerts(curPlane);
        const seg = [
          [roundNum(x1), roundNum(y1)],
          [roundNum(x2), roundNum(y2)],
        ];
        if (curPlane.inHole) curPlane.holeSegs.push(seg);
        else curPlane.outerSegs.push(seg);
      } else {
        const buckets = resolveLayerBuckets(curRouteLayer);
        for (const b of buckets) {
          b.lines.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), roundNum(curRouteWidth), curRouteNetIdx]);
        }
      }
    } else if (kw === 'ARC' && toks.length >= 7) {
      const xs = parseFloat(toks[1]) * scale;
      const ys = parseFloat(toks[2]) * scale;
      const xe = parseFloat(toks[3]) * scale;
      const ye = parseFloat(toks[4]) * scale;
      const xc = parseFloat(toks[5]) * scale;
      const yc = parseFloat(toks[6]) * scale;
      if (curPlane) {
        flushPlaneVerts(curPlane);
        const arcPts = interpolateGencadArc(xs, ys, xe, ye, xc, yc, false, 12.0);
        if (curPlane.inHole) curPlane.holeSegs.push(arcPts);
        else curPlane.outerSegs.push(arcPts);
      } else {
        const buckets = resolveLayerBuckets(curRouteLayer);
        for (const b of buckets) {
          b.arcs.push([
            roundNum(xs),
            roundNum(ys),
            roundNum(xe),
            roundNum(ye),
            roundNum(xc),
            roundNum(yc),
            0, // GenCAD arcs are CCW
            roundNum(curRouteWidth),
            curRouteNetIdx,
          ]);
        }
      }
    } else if (kw === 'VIA' && toks.length >= 4) {
      flushActivePlane();
      const psName = toks[1];
      const vx = parseFloat(toks[2]) * scale;
      const vy = parseFloat(toks[3]) * scale;
      const drillD = roundNum((parseFloat(toks[5] || '0') || 0) * scale);
      const ps = padstacks.get(psName);
      if (ps && ps.pads.length) {
        for (const pp of ps.pads) {
          const pdef = padDefs.get(pp.padName) || {
            t: 'c',
            w: roundNum(Math.max(drillD * 1.6, 0.4)),
            h: roundNum(Math.max(drillD * 1.6, 0.4)),
            ox: 0,
            oy: 0,
          };
          const st = pdef.t === 'c' ? 0 : pdef.t === 'r' ? 1 : 2;
          const ppMirror = parseGencadMirrorFlags(pp.mirror);
          const [odx, ody] = transformGencadPoint(pdef.ox || 0, pdef.oy || 0, pp.rot || 0, ppMirror.mirrorX, ppMirror.mirrorY);
          const px = roundNum(vx + odx);
          const py = roundNum(vy + ody);
          const padCwRot = roundNum((-(pp.rot || 0) % 360 + 360) % 360, 1);
          const buckets = resolveLayerBuckets(pp.layer);
          for (const b of buckets) {
            b.pads.push([px, py, st, pdef.w, pdef.h, padCwRot, curRouteNetIdx, 1]);
          }
        }
        const d = drillD > 0 ? drillD : roundNum(ps.drill);
        if (d > 0) drillPads.push([roundNum(vx), roundNum(vy), 0, d, d, 0, curRouteNetIdx, 1]);
      } else {
        const pdef = padDefs.get(psName);
        const pd = pdef ? pdef.w : Math.max(drillD * 1.6, 0.45);
        const ph = pdef ? pdef.h : pd;
        const st = pdef ? (pdef.t === 'c' ? 0 : pdef.t === 'r' ? 1 : 2) : 0;
        const px = roundNum(vx + (pdef?.ox || 0));
        const py = roundNum(vy + (pdef?.oy || 0));
        for (const ck of copperStackup) {
          getCopperBucket(ck).pads.push([px, py, st, roundNum(pd), roundNum(ph), 0, curRouteNetIdx, 1]);
        }
        const d = drillD > 0 ? drillD : roundNum(pdef?.drill || 0);
        if (d > 0) drillPads.push([roundNum(vx), roundNum(vy), 0, d, d, 0, curRouteNetIdx, 1]);
      }
    }
  }
  flushActivePlane();

  // Silkscreen buckets (shared with any SILKSCREEN_TOP / SILKSCREEN_BOTTOM non-copper references)
  const silkTop = getNonCopperBucket('SILKSCREEN_TOP', 'SILK_SCREEN', 'silk_screen', 'top');
  const silkBot = getNonCopperBucket('SILKSCREEN_BOTTOM', 'SILK_SCREEN', 'silk_screen', 'bot');

  const components = [];
  const odbBom = Object.create(null);

  for (const rc of rawComponents) {
    const cxWorld = rc.x * scale;
    const cyWorld = rc.y * scale;
    const side = rc.layer.includes('BOT') || rc.flip ? 'bot' : 'top';
    const shape = shapes.get(rc.shapeName) || null;
    const dev = devices.get(rc.device) || null;
    const mirrorX = rc.mirrorExplicit ? rc.mirrorX : side === 'bot';
    const mirrorY = rc.mirrorExplicit ? rc.mirrorY : false;
    const ccwRot = rc.rot || 0;
    const cwRot = roundNum((-ccwRot % 360 + 360) % 360, 2);

    const pinsOut = [];
    const compNets = [];
    let pMinX = Infinity, pMinY = Infinity, pMaxX = -Infinity, pMaxY = -Infinity;

    if (shape) {
      // Emit shape silkscreen geometry
      const silkBucket = side === 'bot' ? silkBot : silkTop;
      for (const [x1, y1, x2, y2] of shape.lines) {
        const [rx1, ry1] = transformGencadPoint(x1, y1, ccwRot, mirrorX, mirrorY);
        const [rx2, ry2] = transformGencadPoint(x2, y2, ccwRot, mirrorX, mirrorY);
        silkBucket.lines.push([
          roundNum(cxWorld + rx1),
          roundNum(cyWorld + ry1),
          roundNum(cxWorld + rx2),
          roundNum(cyWorld + ry2),
          0.12,
          0,
        ]);
      }
      for (const [cx, cy, r] of shape.circles) {
        const [rx, ry] = transformGencadPoint(cx, cy, ccwRot, mirrorX, mirrorY);
        const pts = interpolateGencadArc(
          cxWorld + rx + r,
          cyWorld + ry,
          cxWorld + rx + r,
          cyWorld + ry,
          cxWorld + rx,
          cyWorld + ry,
          false,
          20.0
        );
        for (let k = 0; k < pts.length - 1; k++) {
          silkBucket.lines.push([roundNum(pts[k][0]), roundNum(pts[k][1]), roundNum(pts[k + 1][0]), roundNum(pts[k + 1][1]), 0.12, 0]);
        }
      }

      for (const sp of shape.pins) {
        const [rx, ry] = transformGencadPoint(sp.x, sp.y, ccwRot, mirrorX, mirrorY);
        const wx = roundNum(cxWorld + rx);
        const wy = roundNum(cyWorld + ry);
        const netName = compPinNet.get(`${rc.refdes}\0${sp.pin}`) || '';
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        pinsOut.push({ pin: sp.pin, x: wx, y: wy, net: netName });
        if (netName && !compNets.includes(netName)) compNets.push(netName);

        const spMirror = parseGencadMirrorFlags(sp.mirror);
        const ps = padstacks.get(sp.padRef);
        const emitOnePad = (pdef, lyrRaw, padRot, padMirrorRaw) => {
          if (!pdef) return;
          let targetLyr = String(lyrRaw || sp.layer || stackupTop).toUpperCase();
          if (side === 'bot') {
            targetLyr = flipGencadLayerSide(targetLyr, stackupTop, stackupBot);
          }
          const buckets = resolveLayerBuckets(targetLyr);
          if (!buckets.length) return;

          // Transform local pad (ox, oy) -> padstack -> pin -> shape -> component world
          const ppMirror = parseGencadMirrorFlags(padMirrorRaw);
          const [p1x, p1y] = transformGencadPoint(pdef.ox || 0, pdef.oy || 0, padRot || 0, ppMirror.mirrorX, ppMirror.mirrorY);
          const [p2x, p2y] = transformGencadPoint(p1x, p1y, sp.rot || 0, spMirror.mirrorX, spMirror.mirrorY);
          const [prx, pry] = transformGencadPoint(sp.x + p2x, sp.y + p2y, ccwRot, mirrorX, mirrorY);
          const padWx = roundNum(cxWorld + prx);
          const padWy = roundNum(cyWorld + pry);

          const st = pdef.t === 'c' ? 0 : pdef.t === 'r' ? 1 : 2;
          const localRot = (sp.rot || 0) + (padRot || 0);
          const totalCcw = ccwRot + (mirrorX !== mirrorY ? -localRot : localRot);
          const padCwRot = roundNum((-totalCcw % 360 + 360) % 360, 1);

          for (const b of buckets) {
            b.pads.push([padWx, padWy, st, pdef.w, pdef.h, padCwRot, netIdx, 0]);
          }
          const hw = pdef.w * 0.5;
          const hh = pdef.h * 0.5;
          const padR = Math.max(hw, hh);
          pMinX = Math.min(pMinX, padWx - padR);
          pMaxX = Math.max(pMaxX, padWx + padR);
          pMinY = Math.min(pMinY, padWy - padR);
          pMaxY = Math.max(pMaxY, padWy + padR);
        };

        if (ps) {
          for (const pp of ps.pads) {
            emitOnePad(padDefs.get(pp.padName), pp.layer, pp.rot, pp.mirror);
          }
          if (ps.drill > 0) {
            drillPads.push([wx, wy, 0, roundNum(ps.drill), roundNum(ps.drill), 0, netIdx, 0]);
          }
        } else {
          const pdef = padDefs.get(sp.padRef);
          if (pdef) {
            emitOnePad(pdef, sp.layer, 0, '0');
            if (pdef.drill > 0) {
              drillPads.push([wx, wy, 0, roundNum(pdef.drill), roundNum(pdef.drill), 0, netIdx, 0]);
            }
          }
        }
      }
    }

    let poly;
    if (shape && Number.isFinite(shape.minX)) {
      const padMargin = 0.25;
      const corners = [
        [shape.minX - padMargin, shape.minY - padMargin],
        [shape.maxX + padMargin, shape.minY - padMargin],
        [shape.maxX + padMargin, shape.maxY + padMargin],
        [shape.minX - padMargin, shape.maxY + padMargin],
      ];
      poly = corners.map(([lx, ly]) => {
        const [rx, ry] = transformGencadPoint(lx, ly, ccwRot, mirrorX, mirrorY);
        return [roundNum(cxWorld + rx), roundNum(cyWorld + ry)];
      });
    } else if (Number.isFinite(pMinX)) {
      poly = [
        [roundNum(pMinX), roundNum(pMinY)],
        [roundNum(pMaxX), roundNum(pMinY)],
        [roundNum(pMaxX), roundNum(pMaxY)],
        [roundNum(pMinX), roundNum(pMaxY)],
      ];
    } else {
      poly = [
        [roundNum(cxWorld - 0.5), roundNum(cyWorld - 0.5)],
        [roundNum(cxWorld + 0.5), roundNum(cyWorld - 0.5)],
        [roundNum(cxWorld + 0.5), roundNum(cyWorld + 0.5)],
        [roundNum(cxWorld - 0.5), roundNum(cyWorld + 0.5)],
      ];
    }
    const xs = poly.map((p) => p[0]);
    const ys = poly.map((p) => p[1]);
    const pkgName = (dev?.pkg || rc.shapeName || '').replace(/^[^:]+:/, '');
    const partVal = rc.value || dev?.part || '';

    components.push({
      refdes: rc.refdes,
      side,
      x: roundNum(cxWorld),
      y: roundNum(cyWorld),
      rot: cwRot,
      pkg: pkgName,
      part: partVal,
      bbox: [roundNum(Math.min(...xs)), roundNum(Math.min(...ys)), roundNum(Math.max(...xs)), roundNum(Math.max(...ys))],
      poly,
      pins: pinsOut,
      nets: compNets,
    });

    if (rc.refdes && !isUnsafeKey(rc.refdes)) {
      odbBom[rc.refdes] = {
        mpn: partVal,
        mfg: '',
        value: partVal,
        tolerance: '',
        voltage: '',
        dielectric: '',
        package: pkgName,
        desc: dev?.desc || '',
        status: 'POPULATED',
        block: '',
        library: '',
        cell: pkgName,
        dxdb_lib: '',
        in_bom: false,
        in_odb: true,
        pin_count: pinsOut.length,
      };
    }
  }

  // Emit layers in canonical stackup order:
  // Top non-copper -> Copper stackup -> Bottom non-copper -> Other document -> Drill
  const hasGeom = (b) => b && (b.pads.length || b.lines.length || b.arcs.length || b.polys.length);
  const emittedCopperKeys = copperStackup.filter((ck) => hasGeom(copperBuckets.get(ck)));
  const topCopperName = emittedCopperKeys[0] || '';
  const botCopperName = emittedCopperKeys.length >= 2 ? emittedCopperKeys[emittedCopperKeys.length - 1] : '';

  const layersOut = [];
  let docColorIdx = 0;

  const pushNonCopperLayer = (b) => {
    if (!hasGeom(b)) return;
    let color;
    let labelSuffix;
    if (b.group === 'solder_mask') {
      color = b.side === 'bot' ? (MISC_LAYER_COLORS.smb || '#15AABF') : (MISC_LAYER_COLORS.smt || '#74B816');
      labelSuffix = 'Solder Mask';
    } else if (b.group === 'solder_paste') {
      color = b.side === 'bot' ? (MISC_LAYER_COLORS.spb || '#FF6B6B') : (MISC_LAYER_COLORS.spt || '#FAB005');
      labelSuffix = 'Solder Paste';
    } else if (b.group === 'silk_screen') {
      color = b.side === 'bot' ? (MISC_LAYER_COLORS.silk_bottom || '#94a3b8') : (MISC_LAYER_COLORS.silk_top || '#e2e8f0');
      labelSuffix = 'Silk Screen';
    } else {
      color = DOC_LAYER_PALETTE[docColorIdx % DOC_LAYER_PALETTE.length];
      docColorIdx++;
      labelSuffix = 'Document';
    }
    layersOut.push({
      name: b.name,
      label: `${b.name} (${labelSuffix})`,
      type: b.type,
      group: b.group,
      side: b.side,
      color,
      start_layer: '',
      end_layer: '',
      pads: b.pads,
      lines: b.lines,
      arcs: b.arcs,
      polys: b.polys,
    });
  };

  const nonCopperList = Array.from(nonCopperBuckets.values()).filter(hasGeom);
  const topNonCopperOrder = { solder_paste: 0, solder_mask: 1, silk_screen: 2, document: 3 };
  const botNonCopperOrder = { silk_screen: 0, solder_mask: 1, solder_paste: 2, document: 3 };

  nonCopperList
    .filter((b) => b.side === 'top')
    .sort((a, b) => (topNonCopperOrder[a.group] ?? 9) - (topNonCopperOrder[b.group] ?? 9))
    .forEach(pushNonCopperLayer);

  let copperIdx = 0;
  for (const ck of emittedCopperKeys) {
    const b = copperBuckets.get(ck);
    const color = COPPER_COLORS[copperIdx % COPPER_COLORS.length];
    copperIdx++;
    const side = ck === stackupTop ? 'top' : ck === stackupBot ? 'bot' : 'inner';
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

  nonCopperList
    .filter((b) => b.side === 'bot')
    .sort((a, b) => (botNonCopperOrder[a.group] ?? 9) - (botNonCopperOrder[b.group] ?? 9))
    .forEach(pushNonCopperLayer);

  nonCopperList
    .filter((b) => b.side !== 'top' && b.side !== 'bot')
    .forEach(pushNonCopperLayer);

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

  const profileContours = chainProfileSegments(boardRawLines, 0.08);
  const bbox = computePcbBbox(profileContours, layersOut);

  return {
    pcb: {
      source: file.name,
      step: boardStep,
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

// ─────────────────────────────────────────────────────────────────────────────
// 3d. IPC-2581 (Rev A / B / C) Parser — Pure-JS XML (Web Worker Safe)
// ─────────────────────────────────────────────────────────────────────────────

function decodeXmlEntities(str) {
  if (!str || !str.includes('&')) return str;
  return str
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&#(\d+);/g, (_, d) => String.fromCharCode(parseInt(d, 10)))
    .replace(/&#x([0-9a-fA-F]+);/g, (_, h) => String.fromCharCode(parseInt(h, 16)));
}

function parseSimpleXml(xmlText, opts = null) {
  const captureText = !(opts && opts.captureText === false);
  const root = { tag: '#root', attrs: {}, children: [], text: '' };
  const stack = [root];
  const n = xmlText.length;
  let pos = 0;

  while (pos < n) {
    const lt = xmlText.indexOf('<', pos);
    if (lt < 0) {
      if (captureText && pos < n && stack.length > 1) {
        const tail = xmlText.slice(pos).trim();
        if (tail) stack[stack.length - 1].text += decodeXmlEntities(tail);
      }
      break;
    }
    if (captureText && lt > pos && stack.length > 1) {
      const seg = xmlText.slice(pos, lt).trim();
      if (seg) {
        const cur = stack[stack.length - 1];
        cur.text = cur.text ? `${cur.text} ${decodeXmlEntities(seg)}` : decodeXmlEntities(seg);
      }
    }
    pos = lt + 1;
    if (pos >= n) break;
    const ch = xmlText.charCodeAt(pos);

    if (ch === 63) { // '<?' processing instruction
      const end = xmlText.indexOf('?>', pos + 1);
      pos = end < 0 ? n : end + 2;
      continue;
    }
    if (ch === 33) { // '<!--' comment or '<!DOCTYPE' or '<![CDATA['
      if (xmlText.startsWith('!--', pos)) {
        const end = xmlText.indexOf('-->', pos + 3);
        pos = end < 0 ? n : end + 3;
      } else if (xmlText.startsWith('![CDATA[', pos)) {
        const end = xmlText.indexOf(']]>', pos + 8);
        if (captureText) {
          const cdata = end < 0 ? xmlText.slice(pos + 8) : xmlText.slice(pos + 8, end);
          stack[stack.length - 1].text += cdata;
        }
        pos = end < 0 ? n : end + 3;
      } else {
        const end = xmlText.indexOf('>', pos + 1);
        pos = end < 0 ? n : end + 1;
      }
      continue;
    }
    if (ch === 47) { // '</tag>'
      const gt = xmlText.indexOf('>', pos + 1);
      if (stack.length > 1) stack.pop();
      pos = gt < 0 ? n : gt + 1;
      continue;
    }

    // Read tag name
    let nameEnd = pos;
    while (nameEnd < n) {
      const c = xmlText.charCodeAt(nameEnd);
      if (c <= 32 || c === 62 || c === 47) break;
      nameEnd++;
    }
    let rawTag = xmlText.slice(pos, nameEnd);
    const colonIdx = rawTag.indexOf(':');
    const tag = colonIdx >= 0 ? rawTag.slice(colonIdx + 1) : rawTag;
    pos = nameEnd;

    const attrs = Object.create(null);
    let selfClosing = false;

    while (pos < n) {
      while (pos < n && xmlText.charCodeAt(pos) <= 32) pos++;
      if (pos >= n) break;
      const c = xmlText.charCodeAt(pos);
      if (c === 62) { // '>'
        pos++;
        break;
      }
      if (c === 47) { // '/>'
        selfClosing = true;
        pos += 2;
        break;
      }
      const aStart = pos;
      while (pos < n) {
        const ac = xmlText.charCodeAt(pos);
        if (ac === 61 || ac <= 32 || ac === 62 || ac === 47) break;
        pos++;
      }
      const aName = xmlText.slice(aStart, pos);
      while (pos < n && xmlText.charCodeAt(pos) <= 32) pos++;
      if (pos < n && xmlText.charCodeAt(pos) === 61) {
        pos++;
        while (pos < n && xmlText.charCodeAt(pos) <= 32) pos++;
        if (pos < n) {
          const q = xmlText.charCodeAt(pos);
          if (q === 34 || q === 39) {
            pos++;
            const vStart = pos;
            const vEnd = xmlText.indexOf(q === 34 ? '"' : "'", pos);
            const rawVal = vEnd < 0 ? xmlText.slice(vStart) : xmlText.slice(vStart, vEnd);
            if (aName && !isUnsafeKey(aName)) attrs[aName] = decodeXmlEntities(rawVal);
            pos = vEnd < 0 ? n : vEnd + 1;
          }
        }
      }
    }

    const node = { tag, attrs, children: [], text: '' };
    stack[stack.length - 1].children.push(node);
    if (!selfClosing) stack.push(node);
  }
  return root.children[0] || root;
}

function xmlChild(node, tagName) {
  if (!node || !node.children) return null;
  for (let i = 0; i < node.children.length; i++) {
    if (node.children[i].tag === tagName) return node.children[i];
  }
  return null;
}

function xmlChildren(node, tagName) {
  if (!node || !node.children) return [];
  const out = [];
  for (let i = 0; i < node.children.length; i++) {
    if (node.children[i].tag === tagName) out.push(node.children[i]);
  }
  return out;
}

function ipcUnitsScale(u) {
  const up = String(u || 'MILLIMETER').toUpperCase();
  if (up === 'INCH') return INCH_TO_MM;
  if (up === 'MICRON') return 0.001;
  return 1.0;
}

async function isIpc2581File(file) {
  try {
    const headBuf = file.slice ? await file.slice(0, 2048).arrayBuffer() : await file.arrayBuffer();
    const head = new TextDecoder('utf-8').decode(new Uint8Array(headBuf, 0, Math.min(headBuf.byteLength, 2048)));
    return /<IPC-2581\b/i.test(head);
  } catch (_) {
    return false;
  }
}

async function parseIpc2581File(file) {
  let xmlText = '';
  const lowName = String(file.name || '').toLowerCase();
  if (lowName.endsWith('.zip')) {
    const buf = await file.arrayBuffer();
    const z = await parseZip(buf);
    for (const k of z.names) {
      if (/\.(xml|cvg)$/i.test(k) && !k.includes('__MACOSX')) {
        xmlText = (await z.readText(k)) || '';
        break;
      }
    }
  } else {
    xmlText = typeof file.text === 'function' ? await file.text() : new TextDecoder('utf-8').decode(await file.arrayBuffer());
  }

  const root = parseSimpleXml(xmlText);
  if (!root || !/IPC-2581/i.test(root.tag)) {
    throw new Error(`Unsupported XML root "${root?.tag || ''}" in "${file.name}" (expected <IPC-2581>).`);
  }

  const contentEl = xmlChild(root, 'Content');
  const logisticHeaderEl = xmlChild(root, 'LogisticHeader');
  const ecadEl = xmlChild(root, 'Ecad');
  const bomEl = xmlChild(root, 'Bom');
  const avlEls = xmlChildren(root, 'Avl');
  if (!ecadEl) throw new Error(`No <Ecad> section found in IPC-2581 file "${file.name}".`);

  const cadHeader = xmlChild(ecadEl, 'CadHeader');
  const cadScale = ipcUnitsScale(cadHeader?.attrs?.units);
  const cadData = xmlChild(ecadEl, 'CadData');
  if (!cadData) throw new Error(`No <CadData> section found in IPC-2581 file "${file.name}".`);

  // ── Pass 1: Global Dictionaries, Enterprises, AVL, and BOM ────────────────
  const lineDescMap = new Map();
  const stdPrimMap = new Map();
  const userPrimMap = new Map();
  const contentStepRefs = [];

  if (contentEl) {
    for (const sr of xmlChildren(contentEl, 'StepRef')) {
      if (sr.attrs.name) contentStepRefs.push(sr.attrs.name);
    }
    const dLine = xmlChild(contentEl, 'DictionaryLineDesc');
    if (dLine) {
      const s = ipcUnitsScale(dLine.attrs.units || cadHeader?.attrs?.units);
      for (const ent of xmlChildren(dLine, 'EntryLineDesc')) {
        const ld = xmlChild(ent, 'LineDesc');
        if (ent.attrs.id && ld) {
          lineDescMap.set(ent.attrs.id, (parseFloat(ld.attrs.lineWidth || '0') || 0) * s);
        }
      }
    }
    const dStd = xmlChild(contentEl, 'DictionaryStandard');
    if (dStd) {
      const s = ipcUnitsScale(dStd.attrs.units || cadHeader?.attrs?.units);
      for (const ent of xmlChildren(dStd, 'EntryStandard')) {
        if (ent.attrs.id && ent.children.length) {
          stdPrimMap.set(ent.attrs.id, { node: ent.children[0], scale: s });
        }
      }
    }
    const dUsr = xmlChild(contentEl, 'DictionaryUser');
    if (dUsr) {
      const s = ipcUnitsScale(dUsr.attrs.units || cadHeader?.attrs?.units);
      for (const ent of xmlChildren(dUsr, 'EntryUser')) {
        if (ent.attrs.id && ent.children.length) {
          userPrimMap.set(ent.attrs.id, { node: ent.children[0], scale: s });
        }
      }
    }
  }

  // Enterprise lookup from <LogisticHeader><Enterprise>
  const enterpriseMap = new Map();
  if (logisticHeaderEl) {
    for (const ent of xmlChildren(logisticHeaderEl, 'Enterprise')) {
      const eid = ent.attrs.id || '';
      const ename = ent.attrs.name || ent.attrs.code || eid;
      if (eid && ename) enterpriseMap.set(eid, ename);
      if (ent.attrs.code && ename && !enterpriseMap.has(ent.attrs.code)) {
        enterpriseMap.set(ent.attrs.code, ename);
      }
    }
  }

  // Parse <Avl> to map OEMDesignNumber -> { mfg, mpn }
  const avlMap = new Map();
  for (const avlEl of avlEls) {
    for (const item of xmlChildren(avlEl, 'AvlItem')) {
      const oem = item.attrs.OEMDesignNumber || item.attrs.OEMDesignNumberRef || '';
      if (!oem) continue;
      let bestCandidate = null;
      for (const vmpn of xmlChildren(item, 'AvlVmpn')) {
        const chosen = String(vmpn.attrs.chosen || '').toLowerCase() === 'true';
        const qualified = String(vmpn.attrs.qualified || 'true').toLowerCase() !== 'false';
        const mpnEls = xmlChildren(vmpn, 'AvlMpn');
        const vendorEls = xmlChildren(vmpn, 'AvlVendor');

        let mpnName = vmpn.attrs.evplMpn || '';
        let rank = Number.POSITIVE_INFINITY;
        for (const me of mpnEls) {
          const r = me.attrs.rank !== undefined ? parseFloat(me.attrs.rank) : Number.POSITIVE_INFINITY;
          const rVal = Number.isFinite(r) ? r : Number.POSITIVE_INFINITY;
          if (!mpnName || rVal < rank) {
            if (me.attrs.name) mpnName = me.attrs.name;
            rank = rVal;
          }
        }

        let mfgName = '';
        for (const ve of vendorEls) {
          const ref = ve.attrs.enterpriseRef || '';
          const resolved = (ref && enterpriseMap.get(ref)) || ve.attrs.name || ve.attrs.code || ref;
          if (resolved) {
            mfgName = resolved;
            break;
          }
        }
        if (!mfgName && vmpn.attrs.evplVendor) {
          mfgName = enterpriseMap.get(vmpn.attrs.evplVendor) || vmpn.attrs.evplVendor;
        }
        if (!mpnName && !mfgName) continue;

        const score = (chosen ? 4 : 0) + (qualified ? 2 : 0);
        if (
          !bestCandidate ||
          score > bestCandidate.score ||
          (score === bestCandidate.score && rank < bestCandidate.rank)
        ) {
          bestCandidate = { mfg: mfgName, mpn: mpnName, score, rank };
        }
      }
      if (bestCandidate && !avlMap.has(oem)) {
        avlMap.set(oem, { mfg: bestCandidate.mfg, mpn: bestCandidate.mpn });
      }
    }
  }

  // Extract BOM metadata from <Bom>, enriched with <Avl>
  const odbBom = Object.create(null);
  if (bomEl) {
    for (const item of xmlChildren(bomEl, 'BomItem')) {
      const oem = item.attrs.OEMDesignNumberRef || '';
      const avlEntry = oem ? avlMap.get(oem) : null;
      const desc = item.attrs.description || '';
      const pinCnt = parseInt(item.attrs.pinCount || '0', 10) || 0;
      for (const rd of xmlChildren(item, 'RefDes')) {
        const ref = rd.attrs.name || '';
        if (!ref || isUnsafeKey(ref)) continue;
        const pop = String(rd.attrs.populate || 'true').toLowerCase() !== 'false';
        odbBom[ref] = {
          mpn: (avlEntry && avlEntry.mpn) || oem,
          mfg: (avlEntry && avlEntry.mfg) || '',
          value: oem.split('_').pop() || '',
          tolerance: '',
          voltage: '',
          dielectric: '',
          package: rd.attrs.packageRef || '',
          desc,
          status: pop ? 'POPULATED' : 'DNP',
          block: '',
          library: '',
          cell: rd.attrs.packageRef || '',
          dxdb_lib: '',
          in_bom: false,
          in_odb: true,
          pin_count: pinCnt,
        };
      }
    }
  }

  // ── Pass 2: Layer Metadata, <Span>, <Stackup>, and <Step> Indexing ────────
  const layerMeta = new Map();
  const layerOrder = [];
  const layerSpans = new Map();
  const skipFuncs = new Set(['DIELPREG', 'DIELCORE', 'DIELBASE', 'DIELADH', 'COATINGNONCOND', 'COATINGCOND']);
  const copperFuncs = new Set(['CONDUCTOR', 'SIGNAL', 'PLANE', 'MIXED', 'POWER_GROUND', 'CONDFILM']);

  for (const lEl of xmlChildren(cadData, 'Layer')) {
    const lname = lEl.attrs.name || '';
    if (!lname) continue;
    const func = (lEl.attrs.layerFunction || 'DOCUMENT').toUpperCase();
    const rawSide = (lEl.attrs.side || 'NONE').toUpperCase();
    const polarity = normalizeLayerPolarity(lEl.attrs.polarity);
    layerMeta.set(lname, { name: lname, func, side: rawSide, polarity });
    layerOrder.push(lname);
    const spanEl = xmlChild(lEl, 'Span');
    if (spanEl) {
      const fromL = spanEl.attrs.fromLayer || '';
      const toL = spanEl.attrs.toLayer || '';
      if (fromL || toL) {
        layerSpans.set(lname, { start_layer: fromL, end_layer: toL });
      }
    }
  }

  // Also support direct <Span> children under <CadData> if present
  for (const spEl of xmlChildren(cadData, 'Span')) {
    const targetLayer = spEl.attrs.layerRef || spEl.attrs.drillLayerRef || spEl.attrs.name || '';
    const fromL = spEl.attrs.fromLayer || '';
    const toL = spEl.attrs.toLayer || '';
    if (targetLayer && (fromL || toL) && !layerSpans.has(targetLayer)) {
      layerSpans.set(targetLayer, { start_layer: fromL, end_layer: toL });
    }
  }

  // Parse <Stackup> for canonical top-to-bottom physical layer ordering
  const stackupOrder = [];
  const stackupSeen = new Set();
  const collectStackupLayers = (node) => {
    if (!node || !node.children) return;
    const directLayers = [];
    for (let i = 0; i < node.children.length; i++) {
      const ch = node.children[i];
      if (ch.tag === 'StackupLayer') {
        const seqRaw = ch.attrs.sequence;
        const seqNum = seqRaw !== undefined ? parseFloat(seqRaw) : NaN;
        directLayers.push({
          ref: ch.attrs.layerOrGroupRef || ch.attrs.name || '',
          seq: Number.isFinite(seqNum) ? seqNum : null,
          idx: i,
        });
      }
    }
    if (directLayers.length) {
      const hasSeq = directLayers.some((d) => d.seq !== null);
      if (hasSeq) {
        directLayers.sort((a, b) => {
          const sa = a.seq !== null ? a.seq : Number.POSITIVE_INFINITY;
          const sb = b.seq !== null ? b.seq : Number.POSITIVE_INFINITY;
          return sa !== sb ? sa - sb : a.idx - b.idx;
        });
      }
      for (const d of directLayers) {
        if (d.ref && !stackupSeen.has(d.ref)) {
          stackupSeen.add(d.ref);
          stackupOrder.push(d.ref);
        }
      }
    }
    for (const ch of node.children) {
      if (ch.tag === 'StackupGroup') collectStackupLayers(ch);
    }
  };
  for (const suEl of xmlChildren(cadData, 'Stackup')) {
    collectStackupLayers(suEl);
  }

  const canonicalLayerOrder = [
    ...stackupOrder,
    ...layerOrder.filter((k) => !stackupSeen.has(k)),
  ];
  const canonicalLayerRank = new Map();
  for (let i = 0; i < canonicalLayerOrder.length; i++) {
    canonicalLayerRank.set(canonicalLayerOrder[i], i);
  }
  const canonicalCopperOrder = canonicalLayerOrder.filter((k) => {
    const lm = layerMeta.get(k);
    return lm && copperFuncs.has(lm.func);
  });
  const canonicalTopCopper = canonicalCopperOrder[0] || '';
  const canonicalBotCopper =
    canonicalCopperOrder.length >= 2
      ? canonicalCopperOrder[canonicalCopperOrder.length - 1]
      : canonicalTopCopper;

  // Index all <Step> elements under <CadData>
  const allSteps = xmlChildren(cadData, 'Step');
  if (!allSteps.length) throw new Error(`No <Step> section found in IPC-2581 file "${file.name}".`);
  const stepMap = new Map();
  const referencedSteps = new Set();
  for (const sEl of allSteps) {
    const sName = sEl.attrs.name || '';
    if (sName && !stepMap.has(sName)) stepMap.set(sName, sEl);
    for (const sr of xmlChildren(sEl, 'StepRepeat')) {
      if (sr.attrs.stepRef) referencedSteps.add(sr.attrs.stepRef);
    }
  }

  // Select root <Step>: prefer top-level step containing <StepRepeat>, then <Content><StepRef>, then first unreferenced <Step>
  let rootStepEl = null;
  for (const sEl of allSteps) {
    const sName = sEl.attrs.name || '';
    if (!referencedSteps.has(sName) && xmlChildren(sEl, 'StepRepeat').length > 0) {
      rootStepEl = sEl;
      break;
    }
  }
  if (!rootStepEl) {
    for (const srName of contentStepRefs) {
      if (stepMap.has(srName) && !referencedSteps.has(srName)) {
        rootStepEl = stepMap.get(srName);
        break;
      }
    }
  }
  if (!rootStepEl) {
    rootStepEl = allSteps.find((sEl) => !referencedSteps.has(sEl.attrs.name || '')) || allSteps[0];
  }
  const boardStep = rootStepEl.attrs.name || String(file.name || 'ipc2581').replace(/\.[^.]+$/, '');

  // ── Geometry & Transform Helpers ──────────────────────────────────────────
  const composeXform = (parent, child) => {
    const [rx, ry] = rotatePointCcw(child.tx, child.ty, parent.rot, parent.mirror);
    const rot = parent.mirror ? parent.rot - child.rot : parent.rot + child.rot;
    const mirror = parent.mirror ? !child.mirror : child.mirror;
    return {
      tx: parent.tx + rx,
      ty: parent.ty + ry,
      rot: ((rot % 360) + 360) % 360,
      mirror,
    };
  };

  const readPolyPoints = (polyNode, scale, tx = 0, ty = 0, ccwRot = 0, mirrorX = false) => {
    const pts = [];
    let curX = 0, curY = 0;
    const xform = (lx, ly) => {
      const [rx, ry] = rotatePointCcw(lx * scale, ly * scale, ccwRot, mirrorX);
      return [roundNum(tx + rx), roundNum(ty + ry)];
    };
    for (const ch of polyNode.children) {
      if (ch.tag === 'PolyBegin') {
        curX = parseFloat(ch.attrs.x || '0') || 0;
        curY = parseFloat(ch.attrs.y || '0') || 0;
        pts.push(xform(curX, curY));
      } else if (ch.tag === 'PolyStepSegment') {
        curX = parseFloat(ch.attrs.x || '0') || 0;
        curY = parseFloat(ch.attrs.y || '0') || 0;
        pts.push(xform(curX, curY));
      } else if (ch.tag === 'PolyStepCurve') {
        const nx = parseFloat(ch.attrs.x || '0') || 0;
        const ny = parseFloat(ch.attrs.y || '0') || 0;
        const cx = parseFloat(ch.attrs.centerX || '0') || 0;
        const cy = parseFloat(ch.attrs.centerY || '0') || 0;
        const cw = String(ch.attrs.clockwise || 'false').toLowerCase() === 'true';
        const arcPts = interpolateArc(curX, curY, nx, ny, cx, cy, cw, 15.0);
        for (let k = 0; k < arcPts.length; k++) pts.push(xform(arcPts[k][0], arcPts[k][1]));
        curX = nx;
        curY = ny;
      }
    }
    return pts;
  };

  // Pre-index <Package> (outline + <Pin>) and <PadStackDef> across steps & CadData
  const parsePackageNode = (pkgEl) => {
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    const outlineEl = xmlChild(pkgEl, 'Outline');
    if (outlineEl) {
      const polyEl = xmlChild(outlineEl, 'Polygon');
      if (polyEl) {
        const pts = readPolyPoints(polyEl, cadScale);
        for (const [px, py] of pts) {
          if (px < minX) minX = px;
          if (px > maxX) maxX = px;
          if (py < minY) minY = py;
          if (py > maxY) maxY = py;
        }
      }
    }
    const pins = [];
    for (const pinEl of xmlChildren(pkgEl, 'Pin')) {
      const pinName = pinEl.attrs.number || pinEl.attrs.name || pinEl.attrs.cadPin || '';
      if (!pinName) continue;
      const locEl = xmlChild(pinEl, 'Location');
      const px = (parseFloat(locEl?.attrs?.x || '0') || 0) * cadScale;
      const py = (parseFloat(locEl?.attrs?.y || '0') || 0) * cadScale;
      pins.push({ pin: pinName, x: px, y: py });
      if (!Number.isFinite(minX)) {
        // Track pin extent only if outline is absent later
      }
    }
    if (!Number.isFinite(minX) && pins.length) {
      for (const p of pins) {
        if (p.x < minX) minX = p.x;
        if (p.x > maxX) maxX = p.x;
        if (p.y < minY) minY = p.y;
        if (p.y > maxY) maxY = p.y;
      }
      minX -= 0.25;
      minY -= 0.25;
      maxX += 0.25;
      maxY += 0.25;
    }
    return {
      bbox: Number.isFinite(minX) ? { minX, minY, maxX, maxY } : null,
      pins,
    };
  };

  const parsePadStackDefNode = (psdEl) => {
    const pads = [];
    const holes = [];
    for (const ch of psdEl.children) {
      if (ch.tag === 'PadstackPadDef' || ch.tag === 'PadStackPadDef') {
        const layerRef = ch.attrs.layerRef || '';
        const padUse = (ch.attrs.padUse || 'REGULAR').toUpperCase();
        if (!layerRef || padUse === 'ANTIPAD') continue;
        const locEl = xmlChild(ch, 'Location');
        const xfEl = xmlChild(ch, 'Xform');
        const lx = (parseFloat(locEl?.attrs?.x || '0') || 0) * cadScale;
        const ly = (parseFloat(locEl?.attrs?.y || '0') || 0) * cadScale;
        const rot = parseFloat(xfEl?.attrs?.rotation || '0') || 0;
        const mirror = String(xfEl?.attrs?.mirror || 'false').toLowerCase() === 'true';
        const geomNodes = ch.children.filter((c) => c.tag !== 'Location' && c.tag !== 'Xform');
        pads.push({ layerRef, padUse, lx, ly, rot, mirror, geomNodes });
      } else if (ch.tag === 'PadstackHoleDef' || ch.tag === 'PadStackHoleDef') {
        const diameter = (parseFloat(ch.attrs.diameter || '0') || 0) * cadScale;
        if (diameter <= 0) continue;
        const hx = (parseFloat(ch.attrs.x || '0') || 0) * cadScale;
        const hy = (parseFloat(ch.attrs.y || '0') || 0) * cadScale;
        const platingStatus = (ch.attrs.platingStatus || 'PLATED').toUpperCase();
        const spanEl = xmlChild(ch, 'Span');
        const fromLayer = spanEl?.attrs?.fromLayer || ch.attrs.fromLayer || '';
        const toLayer = spanEl?.attrs?.toLayer || ch.attrs.toLayer || '';
        holes.push({
          name: ch.attrs.name || '',
          diameter,
          x: hx,
          y: hy,
          platingStatus,
          fromLayer,
          toLayer,
        });
      }
    }
    return { name: psdEl.attrs.name || '', pads, holes };
  };

  const globalPkgMap = new Map();
  const stepPkgMaps = new Map();
  const globalPadStackDefMap = new Map();
  const stepPadStackDefMaps = new Map();

  for (const psdEl of xmlChildren(cadData, 'PadStackDef')) {
    const pname = psdEl.attrs.name || '';
    if (pname) globalPadStackDefMap.set(pname, parsePadStackDefNode(psdEl));
  }
  for (const sEl of allSteps) {
    const sPkgs = new Map();
    for (const pkgEl of xmlChildren(sEl, 'Package')) {
      const pname = pkgEl.attrs.name || '';
      if (!pname) continue;
      const parsed = parsePackageNode(pkgEl);
      sPkgs.set(pname, parsed);
      if (!globalPkgMap.has(pname)) globalPkgMap.set(pname, parsed);
    }
    stepPkgMaps.set(sEl, sPkgs);

    const sPsds = new Map();
    for (const psdEl of xmlChildren(sEl, 'PadStackDef')) {
      const pname = psdEl.attrs.name || '';
      if (!pname) continue;
      const parsed = parsePadStackDefNode(psdEl);
      sPsds.set(pname, parsed);
      if (!globalPadStackDefMap.has(pname)) globalPadStackDefMap.set(pname, parsed);
    }
    stepPadStackDefMaps.set(sEl, sPsds);
  }

  // ── Pass 3: Shared Output Containers & Geometry Emitters ──────────────────
  const profileContours = [];
  const rootHasProfile = Boolean(xmlChild(rootStepEl, 'Profile'));
  const compMap = new Map();
  const components = [];
  const netReg = createNetRegistry();
  const pinNetMap = new Map();
  const phyNetPointMap = new Map();
  const layerBuckets = new Map();

  const getOrCreateBucket = (lRef) => {
    let bucket = layerBuckets.get(lRef);
    if (!bucket) {
      bucket = { name: lRef, pads: [], lines: [], arcs: [], polys: [], tracker: createPolarityStepTracker() };
      layerBuckets.set(lRef, bucket);
    }
    return bucket;
  };

  const lookupPhyNet = (lRef, x, y) => {
    const rx = roundNum(x);
    const ry = roundNum(y);
    return phyNetPointMap.get(`${lRef}\0${rx}\0${ry}`) || phyNetPointMap.get(`*\0${rx}\0${ry}`) || '';
  };

  const resolveDrillLayerForHole = (holeDef, psd) => {
    let fromL = holeDef.fromLayer || '';
    let toL = holeDef.toLayer || '';
    if (!fromL || !toL) {
      // Infer copper span from PadstackPadDef copper layers in canonical stackup order
      const padCopperLayers = [];
      const seen = new Set();
      for (const p of psd.pads) {
        const lm = layerMeta.get(p.layerRef);
        if (lm && copperFuncs.has(lm.func) && !seen.has(p.layerRef)) {
          seen.add(p.layerRef);
          padCopperLayers.push(p.layerRef);
        }
      }
      if (padCopperLayers.length >= 2) {
        padCopperLayers.sort((a, b) => {
          const ra = canonicalLayerRank.has(a) ? canonicalLayerRank.get(a) : Number.POSITIVE_INFINITY;
          const rb = canonicalLayerRank.has(b) ? canonicalLayerRank.get(b) : Number.POSITIVE_INFINITY;
          return ra - rb;
        });
        fromL = fromL || padCopperLayers[0];
        toL = toL || padCopperLayers[padCopperLayers.length - 1];
      } else if (padCopperLayers.length === 1) {
        fromL = fromL || padCopperLayers[0];
        toL = toL || padCopperLayers[0];
      } else {
        fromL = fromL || canonicalTopCopper;
        toL = toL || canonicalBotCopper;
      }
    }

    // Try to match an existing declared DRILL layer with the exact same span
    let fallbackUnspannedDrill = '';
    for (const lname of canonicalLayerOrder) {
      const lm = layerMeta.get(lname);
      if (!lm || lm.func !== 'DRILL') continue;
      const sp = layerSpans.get(lname);
      if (sp && sp.start_layer && sp.end_layer) {
        if (
          (sp.start_layer === fromL && sp.end_layer === toL) ||
          (sp.start_layer === toL && sp.end_layer === fromL)
        ) {
          return lname;
        }
      } else if (!fallbackUnspannedDrill) {
        fallbackUnspannedDrill = lname;
      }
    }

    // If full-board through-hole (or no distinct blind/buried span), reuse an unspanned DRILL layer
    const isFullSpan =
      (!fromL && !toL) ||
      (fromL === canonicalTopCopper && toL === canonicalBotCopper) ||
      (fromL === canonicalBotCopper && toL === canonicalTopCopper);
    if (isFullSpan && fallbackUnspannedDrill) {
      if (fromL && toL && !layerSpans.has(fallbackUnspannedDrill)) {
        layerSpans.set(fallbackUnspannedDrill, { start_layer: fromL, end_layer: toL });
      }
      return fallbackUnspannedDrill;
    }

    // Otherwise create or reuse a span-tagged drill layer
    const drillName =
      fromL && toL
        ? fromL === toL
          ? `DRILL_${fromL}`
          : `DRILL_${fromL}_${toL}`
        : 'DRILL';
    if (!layerMeta.has(drillName)) {
      layerMeta.set(drillName, { name: drillName, func: 'DRILL', side: 'ALL', polarity: 'P' });
      layerOrder.push(drillName);
    }
    if ((fromL || toL) && !layerSpans.has(drillName)) {
      layerSpans.set(drillName, { start_layer: fromL, end_layer: toL });
    }
    return drillName;
  };

  const getLineWidth = (node, scale) => {
    const refEl = xmlChild(node, 'LineDescRef');
    if (refEl && lineDescMap.has(refEl.attrs.id)) return lineDescMap.get(refEl.attrs.id);
    const ldEl = xmlChild(node, 'LineDesc');
    if (ldEl) return (parseFloat(ldEl.attrs.lineWidth || '0') || 0) * scale;
    return 0.1;
  };

  const IPC2581_MAX_VISITS_PER_FILE = 500000;
  const IPC2581_MAX_PRIMITIVES_PER_FILE = 250000;
  const IPC2581_MAX_EXPANSION_VISITS = 10000;
  const IPC2581_MAX_EXPANSION_PRIMITIVES = 10000;
  const IPC2581_MAX_STEP_REPEAT_DEPTH = 8;
  let totalGeomVisits = 0;
  let totalEmittedPrimitives = 0;
  let fileBudgetExceeded = false;
  let expansionBudgetExceededCount = 0;
  let cycleSkippedCount = 0;
  let stepCycleSkippedCount = 0;

  const canEmitPrimitive = (expState, depth) => {
    if (fileBudgetExceeded) return false;
    if (totalEmittedPrimitives >= IPC2581_MAX_PRIMITIVES_PER_FILE) {
      fileBudgetExceeded = true;
      return false;
    }
    if (expState && depth > 0) {
      if (expState.exceeded) return false;
      if (expState.primitives >= IPC2581_MAX_EXPANSION_PRIMITIVES) {
        expState.exceeded = true;
        expansionBudgetExceededCount++;
        return false;
      }
    }
    return true;
  };

  const recordEmittedPrimitive = (expState, depth) => {
    totalEmittedPrimitives++;
    if (totalEmittedPrimitives >= IPC2581_MAX_PRIMITIVES_PER_FILE) {
      fileBudgetExceeded = true;
    }
    if (expState && depth > 0) {
      expState.primitives++;
      if (expState.primitives >= IPC2581_MAX_EXPANSION_PRIMITIVES && !expState.exceeded) {
        expState.exceeded = true;
        expansionBudgetExceededCount++;
      }
    }
  };

  const emitStandardPrim = (primNode, scale, bucket, wx, wy, ccwRot, mirrorX, netIdx, isVia, expState = null, depth = 0) => {
    if (!primNode || !canEmitPrimitive(expState, depth)) return;
    const t = primNode.tag;
    const cwRot = roundNum((-ccwRot % 360 + 360) % 360, 1);
    if (t === 'Circle') {
      const d = (parseFloat(primNode.attrs.diameter || '0') || 0) * scale;
      if (d > 0) {
        bucket.pads.push([roundNum(wx), roundNum(wy), 0, roundNum(d), roundNum(d), 0, netIdx, isVia ? 1 : 0]);
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'RectCenter') {
      const w = (parseFloat(primNode.attrs.width || '0') || 0) * scale;
      const h = (parseFloat(primNode.attrs.height || '0') || 0) * scale;
      if (w > 0 && h > 0) {
        bucket.pads.push([roundNum(wx), roundNum(wy), 1, roundNum(w), roundNum(h), cwRot, netIdx, isVia ? 1 : 0]);
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'RectRound' || t === 'Oval' || t === 'RectCham') {
      const w = (parseFloat(primNode.attrs.width || '0') || 0) * scale;
      const h = (parseFloat(primNode.attrs.height || '0') || 0) * scale;
      if (w > 0 && h > 0) {
        bucket.pads.push([roundNum(wx), roundNum(wy), 2, roundNum(w), roundNum(h), cwRot, netIdx, isVia ? 1 : 0]);
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'RectCorner') {
      const x1 = (parseFloat(primNode.attrs.lowerLeftX || '0') || 0) * scale;
      const y1 = (parseFloat(primNode.attrs.lowerLeftY || '0') || 0) * scale;
      const x2 = (parseFloat(primNode.attrs.upperRightX || '0') || 0) * scale;
      const y2 = (parseFloat(primNode.attrs.upperRightY || '0') || 0) * scale;
      const w = Math.abs(x2 - x1), h = Math.abs(y2 - y1);
      const [rx, ry] = rotatePointCcw((x1 + x2) * 0.5, (y1 + y2) * 0.5, ccwRot, mirrorX);
      if (w > 0 && h > 0) {
        bucket.pads.push([roundNum(wx + rx), roundNum(wy + ry), 1, roundNum(w), roundNum(h), cwRot, netIdx, isVia ? 1 : 0]);
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'Donut') {
      const od = (parseFloat(primNode.attrs.outerDiameter || '0') || 0) * scale;
      const id = (parseFloat(primNode.attrs.innerDiameter || '0') || 0) * scale;
      if (od > 0) {
        bucket.pads.push([roundNum(wx), roundNum(wy), 3, roundNum(od), roundNum(id), 0, netIdx, isVia ? 1 : 0]);
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'Diamond' || t === 'Octagon') {
      const w = (parseFloat(primNode.attrs.width || primNode.attrs.length || '0') || 0) * scale;
      const h = (parseFloat(primNode.attrs.height || primNode.attrs.width || '0') || 0) * scale;
      if (w > 0) {
        bucket.pads.push([roundNum(wx), roundNum(wy), 0, roundNum(w), roundNum(h || w), cwRot, netIdx, isVia ? 1 : 0]);
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'Contour') {
      const contours = [];
      for (const ch of primNode.children) {
        if (ch.tag === 'Polygon') {
          const pts = readPolyPoints(ch, scale, wx, wy, ccwRot, mirrorX);
          if (pts.length >= 3) contours.push({ i: 1, pts });
        } else if (ch.tag === 'Cutout') {
          const pts = readPolyPoints(ch, scale, wx, wy, ccwRot, mirrorX);
          if (pts.length >= 3) contours.push({ i: 0, pts });
        }
      }
      if (contours.length) {
        bucket.polys.push({ n: netIdx, c: contours });
        recordEmittedPrimitive(expState, depth);
      }
    } else if (t === 'Polygon') {
      const pts = readPolyPoints(primNode, scale, wx, wy, ccwRot, mirrorX);
      if (pts.length >= 3) {
        bucket.polys.push({ n: netIdx, c: [{ i: 1, pts }] });
        recordEmittedPrimitive(expState, depth);
      }
    }
  };

  const emitGeometryNode = (
    node,
    scale,
    bucket,
    ox,
    oy,
    ccwRot,
    mirrorX,
    netIdx,
    isVia,
    depth = 0,
    activeUserPrims = new Set(),
    expState = null
  ) => {
    if (!node || depth > 8 || fileBudgetExceeded) return;
    if (totalGeomVisits >= IPC2581_MAX_VISITS_PER_FILE || totalEmittedPrimitives >= IPC2581_MAX_PRIMITIVES_PER_FILE) {
      fileBudgetExceeded = true;
      return;
    }
    const localExp = expState || { visits: 0, primitives: 0, exceeded: false };
    if (depth > 0) {
      if (localExp.exceeded) return;
      if (
        localExp.visits >= IPC2581_MAX_EXPANSION_VISITS ||
        localExp.primitives >= IPC2581_MAX_EXPANSION_PRIMITIVES
      ) {
        localExp.exceeded = true;
        expansionBudgetExceededCount++;
        return;
      }
      localExp.visits++;
    }
    totalGeomVisits++;

    const t = node.tag;
    if (t === 'UserSpecial') {
      for (const ch of node.children) {
        if (fileBudgetExceeded || localExp.exceeded) break;
        emitGeometryNode(ch, scale, bucket, ox, oy, ccwRot, mirrorX, netIdx, isVia, depth + 1, activeUserPrims, localExp);
      }
    } else if (t === 'UserPrimitiveRef') {
      const refId = node.attrs.id;
      if (refId && activeUserPrims.has(refId)) {
        cycleSkippedCount++;
        return;
      }
      const entry = userPrimMap.get(refId);
      if (entry) {
        if (refId) activeUserPrims.add(refId);
        try {
          emitGeometryNode(entry.node, entry.scale, bucket, ox, oy, ccwRot, mirrorX, netIdx, isVia, depth + 1, activeUserPrims, localExp);
        } finally {
          if (refId) activeUserPrims.delete(refId);
        }
      }
    } else if (t === 'StandardPrimitiveRef') {
      const entry = stdPrimMap.get(node.attrs.id);
      if (entry) emitStandardPrim(entry.node, entry.scale, bucket, ox, oy, ccwRot, mirrorX, netIdx, isVia, localExp, depth);
    } else if (t === 'Line') {
      if (!canEmitPrimitive(localExp, depth)) return;
      const lw = Math.max(getLineWidth(node, scale), 0.02);
      const [rx1, ry1] = rotatePointCcw((parseFloat(node.attrs.startX || '0') || 0) * scale, (parseFloat(node.attrs.startY || '0') || 0) * scale, ccwRot, mirrorX);
      const [rx2, ry2] = rotatePointCcw((parseFloat(node.attrs.endX || '0') || 0) * scale, (parseFloat(node.attrs.endY || '0') || 0) * scale, ccwRot, mirrorX);
      bucket.lines.push([roundNum(ox + rx1), roundNum(oy + ry1), roundNum(ox + rx2), roundNum(oy + ry2), roundNum(lw), netIdx]);
      recordEmittedPrimitive(localExp, depth);
    } else if (t === 'Arc') {
      if (!canEmitPrimitive(localExp, depth)) return;
      const lw = Math.max(getLineWidth(node, scale), 0.02);
      const [rxs, rys] = rotatePointCcw((parseFloat(node.attrs.startX || '0') || 0) * scale, (parseFloat(node.attrs.startY || '0') || 0) * scale, ccwRot, mirrorX);
      const [rxe, rye] = rotatePointCcw((parseFloat(node.attrs.endX || '0') || 0) * scale, (parseFloat(node.attrs.endY || '0') || 0) * scale, ccwRot, mirrorX);
      const [rxc, ryc] = rotatePointCcw((parseFloat(node.attrs.centerX || '0') || 0) * scale, (parseFloat(node.attrs.centerY || '0') || 0) * scale, ccwRot, mirrorX);
      let cw = String(node.attrs.clockwise || 'false').toLowerCase() === 'true' ? 1 : 0;
      if (mirrorX) cw = cw ? 0 : 1;
      bucket.arcs.push([roundNum(ox + rxs), roundNum(oy + rys), roundNum(ox + rxe), roundNum(oy + rye), roundNum(ox + rxc), roundNum(oy + ryc), cw, roundNum(lw), netIdx]);
      recordEmittedPrimitive(localExp, depth);
    } else if (t === 'Polyline') {
      const lw = Math.max(getLineWidth(node, scale), 0.02);
      const pts = readPolyPoints(node, scale, ox, oy, ccwRot, mirrorX);
      for (let k = 0; k < pts.length - 1; k++) {
        if (!canEmitPrimitive(localExp, depth)) break;
        bucket.lines.push([pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], roundNum(lw), netIdx]);
        recordEmittedPrimitive(localExp, depth);
      }
    } else if (t === 'Contour') {
      if (!canEmitPrimitive(localExp, depth)) return;
      const contours = [];
      for (const ch of node.children) {
        if (ch.tag === 'Polygon') {
          const pts = readPolyPoints(ch, scale, ox, oy, ccwRot, mirrorX);
          if (pts.length >= 3) contours.push({ i: 1, pts });
        } else if (ch.tag === 'Cutout') {
          const pts = readPolyPoints(ch, scale, ox, oy, ccwRot, mirrorX);
          if (pts.length >= 3) contours.push({ i: 0, pts });
        }
      }
      if (contours.length) {
        bucket.polys.push({ n: netIdx, c: contours });
        recordEmittedPrimitive(localExp, depth);
      }
    } else if (t === 'Polygon') {
      if (!canEmitPrimitive(localExp, depth)) return;
      const pts = readPolyPoints(node, scale, ox, oy, ccwRot, mirrorX);
      if (pts.length >= 3) {
        bucket.polys.push({ n: netIdx, c: [{ i: 1, pts }] });
        recordEmittedPrimitive(localExp, depth);
      }
    } else {
      emitStandardPrim(node, scale, bucket, ox, oy, ccwRot, mirrorX, netIdx, isVia, localExp, depth);
    }
  };

  // Recursive <Step> & <StepRepeat> semantic resolver
  const processStep = (stepEl, stepXform, depth, activeSteps, refdesSuffix) => {
    if (!stepEl || fileBudgetExceeded) return;
    if (depth > IPC2581_MAX_STEP_REPEAT_DEPTH) {
      stepCycleSkippedCount++;
      return;
    }
    const stepName = stepEl.attrs.name || `#step_${depth}`;
    if (activeSteps.has(stepName)) {
      stepCycleSkippedCount++;
      return;
    }
    activeSteps.add(stepName);

    try {
      const mapRefDes = (rawRef) => (refdesSuffix ? `${rawRef}${refdesSuffix}` : rawRef);
      const localPkgMap = stepPkgMaps.get(stepEl) || globalPkgMap;
      const localPsdMap = stepPadStackDefMaps.get(stepEl) || globalPadStackDefMap;

      // 3a. Nets: <LogicalNet> + <PhyNetGroup>
      for (const lnEl of xmlChildren(stepEl, 'LogicalNet')) {
        const nName = lnEl.attrs.name || '';
        if (!nName) continue;
        netReg.getOrAdd(nName);
        for (const pr of xmlChildren(lnEl, 'PinRef')) {
          if (pr.attrs.componentRef && pr.attrs.pin) {
            pinNetMap.set(`${mapRefDes(pr.attrs.componentRef)}\0${pr.attrs.pin}`, nName);
          }
        }
      }

      for (const pngEl of xmlChildren(stepEl, 'PhyNetGroup')) {
        for (const pnEl of xmlChildren(pngEl, 'PhyNet')) {
          const nName = pnEl.attrs.name || '';
          if (!nName) continue;
          netReg.getOrAdd(nName);
          for (const pr of xmlChildren(pnEl, 'PinRef')) {
            if (pr.attrs.componentRef && pr.attrs.pin) {
              pinNetMap.set(`${mapRefDes(pr.attrs.componentRef)}\0${pr.attrs.pin}`, nName);
            }
          }
          for (const ptEl of xmlChildren(pnEl, 'PhyNetPoint')) {
            const pRefEl = xmlChild(ptEl, 'PinRef');
            const compRef = ptEl.attrs.componentRef || pRefEl?.attrs?.componentRef || '';
            const pinName = ptEl.attrs.pin || pRefEl?.attrs?.pin || '';
            if (compRef && pinName) {
              pinNetMap.set(`${mapRefDes(compRef)}\0${pinName}`, nName);
            }
            if (ptEl.attrs.x !== undefined && ptEl.attrs.y !== undefined) {
              const lx = (parseFloat(ptEl.attrs.x) || 0) * cadScale;
              const ly = (parseFloat(ptEl.attrs.y) || 0) * cadScale;
              const [rx, ry] = rotatePointCcw(lx, ly, stepXform.rot, stepXform.mirror);
              const wx = roundNum(stepXform.tx + rx);
              const wy = roundNum(stepXform.ty + ry);
              const lRef = ptEl.attrs.layerRef || '';
              if (lRef) phyNetPointMap.set(`${lRef}\0${wx}\0${wy}`, nName);
              phyNetPointMap.set(`*\0${wx}\0${wy}`, nName);
            }
          }
        }
      }

      // 3b. <Profile>
      if (depth === 0 || !rootHasProfile) {
        const profileEl = xmlChild(stepEl, 'Profile');
        if (profileEl) {
          for (const polyEl of xmlChildren(profileEl, 'Polygon')) {
            const pts = readPolyPoints(polyEl, cadScale, stepXform.tx, stepXform.ty, stepXform.rot, stepXform.mirror);
            if (pts.length >= 3) profileContours.push({ i: 1, pts });
          }
          for (const cutEl of xmlChildren(profileEl, 'Cutout')) {
            const pts = readPolyPoints(cutEl, cadScale, stepXform.tx, stepXform.ty, stepXform.rot, stepXform.mirror);
            if (pts.length >= 3) profileContours.push({ i: 0, pts });
          }
        }
      }

      // 3c. <Component> + <Package><Pin> expansion
      for (const cEl of xmlChildren(stepEl, 'Component')) {
        const rawRefdes = cEl.attrs.refDes || '';
        if (!rawRefdes) continue;
        let refdes = mapRefDes(rawRefdes);
        if (compMap.has(refdes)) {
          let dupIdx = 2;
          while (compMap.has(`${refdes}_${dupIdx}`)) dupIdx++;
          refdes = `${refdes}_${dupIdx}`;
        }
        const pkgRef = cEl.attrs.packageRef || '';
        const part = cEl.attrs.part || '';
        const lRef = cEl.attrs.layerRef || '';
        const locEl = xmlChild(cEl, 'Location');
        const xfEl = xmlChild(cEl, 'Xform');
        const cx = (parseFloat(locEl?.attrs?.x || '0') || 0) * cadScale;
        const cy = (parseFloat(locEl?.attrs?.y || '0') || 0) * cadScale;
        const ccwRot = parseFloat(xfEl?.attrs?.rotation || '0') || 0;
        const mirror = String(xfEl?.attrs?.mirror || 'false').toLowerCase() === 'true';
        const compXform = composeXform(stepXform, { tx: cx, ty: cy, rot: ccwRot, mirror });

        const lm = layerMeta.get(lRef);
        const side = lm?.side === 'BOTTOM' || compXform.mirror || /^b[._]/i.test(lRef) ? 'bot' : 'top';
        const cwRot = roundNum((-compXform.rot % 360 + 360) % 360, 2);

        const pkgInfo = localPkgMap.get(pkgRef) || globalPkgMap.get(pkgRef) || null;
        const pb = pkgInfo?.bbox || { minX: -0.5, minY: -0.5, maxX: 0.5, maxY: 0.5 };
        const corners = [
          [pb.minX, pb.minY],
          [pb.maxX, pb.minY],
          [pb.maxX, pb.maxY],
          [pb.minX, pb.maxY],
        ];
        const poly = corners.map(([lx, ly]) => {
          const [rx, ry] = rotatePointCcw(lx, ly, compXform.rot, compXform.mirror);
          return [roundNum(compXform.tx + rx), roundNum(compXform.ty + ry)];
        });
        const xs = poly.map((p) => p[0]);
        const ys = poly.map((p) => p[1]);

        const compObj = {
          refdes,
          side,
          x: roundNum(compXform.tx),
          y: roundNum(compXform.ty),
          rot: cwRot,
          pkg: pkgRef,
          part,
          bbox: [roundNum(Math.min(...xs)), roundNum(Math.min(...ys)), roundNum(Math.max(...xs)), roundNum(Math.max(...ys))],
          poly,
          pins: [],
          nets: [],
        };
        Object.defineProperty(compObj, '_pinMap', { value: new Map(), enumerable: false });
        Object.defineProperty(compObj, '_layerRef', { value: lRef, enumerable: false });
        components.push(compObj);
        compMap.set(refdes, compObj);

        // Expand <Package><Pin> definitions into compObj._pinMap
        if (pkgInfo && pkgInfo.pins.length) {
          for (const pp of pkgInfo.pins) {
            const [rx, ry] = rotatePointCcw(pp.x, pp.y, compXform.rot, compXform.mirror);
            const wx = roundNum(compXform.tx + rx);
            const wy = roundNum(compXform.ty + ry);
            const pNet =
              pinNetMap.get(`${refdes}\0${pp.pin}`) ||
              lookupPhyNet(lRef, wx, wy) ||
              '';
            const cleanNet = pNet && pNet !== '$NONE$' ? pNet : '';
            compObj._pinMap.set(pp.pin, {
              pin: pp.pin,
              x: wx,
              y: wy,
              net: cleanNet,
              _copper: false,
            });
            if (cleanNet && !compObj.nets.includes(cleanNet)) {
              compObj.nets.push(cleanNet);
            }
          }
        }

        // Populate/clone odbBom entry (preserving AVL metadata for disambiguated StepRepeat components)
        if (!isUnsafeKey(refdes) && !Object.prototype.hasOwnProperty.call(odbBom, refdes)) {
          if (refdes !== rawRefdes && !isUnsafeKey(rawRefdes) && Object.prototype.hasOwnProperty.call(odbBom, rawRefdes)) {
            odbBom[refdes] = { ...odbBom[rawRefdes] };
          } else {
            const avlEntry = part ? avlMap.get(part) : null;
            odbBom[refdes] = {
              mpn: (avlEntry && avlEntry.mpn) || part,
              mfg: (avlEntry && avlEntry.mfg) || '',
              value: part.split('_').pop() || '',
              tolerance: '',
              voltage: '',
              dielectric: '',
              package: pkgRef,
              desc: '',
              status: 'POPULATED',
              block: '',
              library: '',
              cell: pkgRef,
              dxdb_lib: '',
              in_bom: false,
              in_odb: true,
              pin_count: 0,
            };
          }
        }
      }

      // 3d. <PadStackInstance> expansion
      for (const ch of stepEl.children) {
        if (ch.tag !== 'PadStackInstance' && ch.tag !== 'PadstackInstance') continue;
        if (fileBudgetExceeded) break;
        const psdRef = ch.attrs.padstackDefRef || ch.attrs.padStackDefRef || '';
        const psd = localPsdMap.get(psdRef) || globalPadStackDefMap.get(psdRef);
        if (!psd) continue;

        const loc = xmlChild(ch, 'Location');
        const xf = xmlChild(ch, 'Xform');
        const ix = (parseFloat(loc?.attrs?.x || '0') || 0) * cadScale;
        const iy = (parseFloat(loc?.attrs?.y || '0') || 0) * cadScale;
        const irot = parseFloat(xf?.attrs?.rotation || '0') || 0;
        const imir = String(xf?.attrs?.mirror || 'false').toLowerCase() === 'true';
        const instXform = composeXform(stepXform, { tx: ix, ty: iy, rot: irot, mirror: imir });

        const pinRef = xmlChild(ch, 'PinRef');
        const mappedCompRef = pinRef && pinRef.attrs.componentRef ? mapRefDes(pinRef.attrs.componentRef) : '';
        const pinName = pinRef?.attrs?.pin || '';
        let instNet = ch.attrs.net || '';
        if (!instNet && mappedCompRef && pinName) {
          instNet = pinNetMap.get(`${mappedCompRef}\0${pinName}`) || '';
        }
        if (!instNet) {
          instNet = lookupPhyNet('', instXform.tx, instXform.ty) || '';
        }
        const netIdx = netReg.getOrAdd(instNet);
        const hasViaHole = psd.holes.some((h) => h.platingStatus === 'VIA');
        const hasPlatedHole = psd.holes.some((h) => h.platingStatus !== 'NONPLATED');
        const isVia = hasViaHole || (!pinRef && hasPlatedHole);

        // Emit <PadstackPadDef> geometry onto referenced layers
        for (const padDef of psd.pads) {
          const lm = layerMeta.get(padDef.layerRef);
          if (lm && skipFuncs.has(lm.func)) continue;
          const bucket = getOrCreateBucket(padDef.layerRef);
          const targetBucket = bucket.tracker.getBucketFor('P', bucket);
          const padXform = composeXform(instXform, {
            tx: padDef.lx,
            ty: padDef.ly,
            rot: padDef.rot,
            mirror: padDef.mirror,
          });
          for (const gNode of padDef.geomNodes) {
            emitGeometryNode(gNode, cadScale, targetBucket, padXform.tx, padXform.ty, padXform.rot, padXform.mirror, netIdx, isVia, 0);
          }
        }

        // Emit <PadstackHoleDef> drills onto matching or span-tagged drill layers
        for (const holeDef of psd.holes) {
          if (!canEmitPrimitive(null, 0)) break;
          const drillLayerName = resolveDrillLayerForHole(holeDef, psd);
          const drillBucket = getOrCreateBucket(drillLayerName);
          const targetDrillBucket = drillBucket.tracker.getBucketFor('P', drillBucket);
          const [rhx, rhy] = rotatePointCcw(holeDef.x, holeDef.y, instXform.rot, instXform.mirror);
          const hVia = holeDef.platingStatus === 'VIA' ? 1 : 0;
          targetDrillBucket.pads.push([
            roundNum(instXform.tx + rhx),
            roundNum(instXform.ty + rhy),
            0,
            roundNum(holeDef.diameter),
            roundNum(holeDef.diameter),
            0,
            netIdx,
            hVia,
          ]);
          recordEmittedPrimitive(null, 0);
        }

        // Link <PinRef> to component if present
        if (mappedCompRef && pinName) {
          const comp = compMap.get(mappedCompRef);
          if (comp) {
            const cleanNet = instNet && instNet !== '$NONE$' ? instNet : '';
            const existing = comp._pinMap.get(pinName);
            if (!existing || !existing._copper || (!existing.net && cleanNet)) {
              comp._pinMap.set(pinName, {
                pin: pinName,
                x: roundNum(instXform.tx),
                y: roundNum(instXform.ty),
                net: cleanNet || existing?.net || '',
                _copper: true,
              });
            }
            if (cleanNet && !comp.nets.includes(cleanNet)) {
              comp.nets.push(cleanNet);
            }
          }
        }
      }

      // 3e. <LayerFeature>
      for (const lf of xmlChildren(stepEl, 'LayerFeature')) {
        const lRef = lf.attrs.layerRef || '';
        if (!lRef) continue;
        const lm = layerMeta.get(lRef);
        if (lm && skipFuncs.has(lm.func)) continue;
        const isCopper = lm ? copperFuncs.has(lm.func) : false;
        const bucket = getOrCreateBucket(lRef);

        for (const setEl of xmlChildren(lf, 'Set')) {
          const setPol = normalizeLayerPolarity(setEl.attrs.polarity);
          const isPositiveSet = setPol !== 'N';
          const setNetName = isPositiveSet ? (setEl.attrs.net || '') : '';
          const setNetIdx = isPositiveSet ? netReg.getOrAdd(setNetName) : 0;
          const isVia = isPositiveSet && String(setEl.attrs.padUsage || '').toUpperCase() === 'VIA';
          const targetBucket = bucket.tracker.getBucketFor(setPol, bucket);

          for (const ch of setEl.children) {
            if (ch.tag === 'Pad') {
              const loc = xmlChild(ch, 'Location');
              const xf = xmlChild(ch, 'Xform');
              const px = (parseFloat(loc?.attrs?.x || '0') || 0) * cadScale;
              const py = (parseFloat(loc?.attrs?.y || '0') || 0) * cadScale;
              const prot = parseFloat(xf?.attrs?.rotation || '0') || 0;
              const pmir = String(xf?.attrs?.mirror || 'false').toLowerCase() === 'true';
              const padXform = composeXform(stepXform, { tx: px, ty: py, rot: prot, mirror: pmir });

              let effNetName = setNetName;
              let effNetIdx = setNetIdx;
              if (isPositiveSet && !effNetName) {
                const recovered = lookupPhyNet(lRef, padXform.tx, padXform.ty);
                if (recovered) {
                  effNetName = recovered;
                  effNetIdx = netReg.getOrAdd(recovered);
                }
              }

              for (const pc of ch.children) {
                if (pc.tag === 'Location' || pc.tag === 'Xform' || pc.tag === 'PinRef') continue;
                emitGeometryNode(pc, cadScale, targetBucket, padXform.tx, padXform.ty, padXform.rot, padXform.mirror, effNetIdx, isVia, 0);
              }

              if (isPositiveSet) {
                const pinRef = xmlChild(ch, 'PinRef');
                if (pinRef && pinRef.attrs.componentRef && pinRef.attrs.pin) {
                  const comp = compMap.get(mapRefDes(pinRef.attrs.componentRef));
                  if (comp) {
                    const pinName = pinRef.attrs.pin;
                    const pNet =
                      effNetName ||
                      pinNetMap.get(`${comp.refdes}\0${pinName}`) ||
                      lookupPhyNet(lRef, padXform.tx, padXform.ty) ||
                      '';
                    const cleanNet = pNet && pNet !== '$NONE$' ? pNet : '';
                    const existing = comp._pinMap.get(pinName);
                    if (!existing || (isCopper && !existing._copper) || (!existing.net && cleanNet)) {
                      comp._pinMap.set(pinName, {
                        pin: pinName,
                        x: roundNum(padXform.tx),
                        y: roundNum(padXform.ty),
                        net: cleanNet || existing?.net || '',
                        _copper: isCopper || Boolean(existing?._copper),
                      });
                    }
                    if (cleanNet && !comp.nets.includes(cleanNet)) {
                      comp.nets.push(cleanNet);
                    }
                  }
                }
              }
            } else if (ch.tag === 'Hole') {
              if (canEmitPrimitive(null, 0)) {
                const hx = (parseFloat(ch.attrs.x || '0') || 0) * cadScale;
                const hy = (parseFloat(ch.attrs.y || '0') || 0) * cadScale;
                const hd = (parseFloat(ch.attrs.diameter || '0') || 0) * cadScale;
                const hVia = isPositiveSet && String(ch.attrs.platingStatus || '').toUpperCase() === 'VIA' ? 1 : 0;
                if (hd > 0) {
                  const [rhx, rhy] = rotatePointCcw(hx, hy, stepXform.rot, stepXform.mirror);
                  const wx = stepXform.tx + rhx;
                  const wy = stepXform.ty + rhy;
                  let hNetIdx = setNetIdx;
                  if (isPositiveSet && !setNetName) {
                    const recovered = lookupPhyNet(lRef, wx, wy);
                    if (recovered) hNetIdx = netReg.getOrAdd(recovered);
                  }
                  targetBucket.pads.push([roundNum(wx), roundNum(wy), 0, roundNum(hd), roundNum(hd), 0, hNetIdx, hVia]);
                  recordEmittedPrimitive(null, 0);
                }
              }
            } else if (ch.tag === 'Features') {
              const loc = xmlChild(ch, 'Location');
              const xf = xmlChild(ch, 'Xform');
              const fx = (parseFloat(loc?.attrs?.x || '0') || 0) * cadScale;
              const fy = (parseFloat(loc?.attrs?.y || '0') || 0) * cadScale;
              const frot = parseFloat(xf?.attrs?.rotation || '0') || 0;
              const fmir = String(xf?.attrs?.mirror || 'false').toLowerCase() === 'true';
              const featXform = composeXform(stepXform, { tx: fx, ty: fy, rot: frot, mirror: fmir });
              for (const fc of ch.children) {
                if (fc.tag === 'Location' || fc.tag === 'Xform') continue;
                emitGeometryNode(fc, cadScale, targetBucket, featXform.tx, featXform.ty, featXform.rot, featXform.mirror, setNetIdx, isVia, 0);
              }
            }
          }
        }
      }

      // 3f. Recursive <StepRepeat> expansion
      const stepRepeats = xmlChildren(stepEl, 'StepRepeat');
      if (stepRepeats.length) {
        let totalPlacements = 0;
        for (const sr of stepRepeats) {
          const nx = Math.max(1, parseInt(sr.attrs.nx || '1', 10) || 1);
          const ny = Math.max(1, parseInt(sr.attrs.ny || '1', 10) || 1);
          totalPlacements += nx * ny;
        }
        const needDisambiguation = totalPlacements > 1 || Boolean(refdesSuffix);
        let instCounter = 0;

        for (const sr of stepRepeats) {
          if (fileBudgetExceeded) break;
          const targetRef = sr.attrs.stepRef || '';
          const targetStep = stepMap.get(targetRef);
          if (!targetStep) continue;
          const baseX = (parseFloat(sr.attrs.x || '0') || 0) * cadScale;
          const baseY = (parseFloat(sr.attrs.y || '0') || 0) * cadScale;
          const nx = Math.max(1, parseInt(sr.attrs.nx || '1', 10) || 1);
          const ny = Math.max(1, parseInt(sr.attrs.ny || '1', 10) || 1);
          const dx = (parseFloat(sr.attrs.dx || '0') || 0) * cadScale;
          const dy = (parseFloat(sr.attrs.dy || '0') || 0) * cadScale;
          const angle = parseFloat(sr.attrs.angle || sr.attrs.rotation || '0') || 0;
          const mirror = String(sr.attrs.mirror || 'false').toLowerCase() === 'true';

          for (let ix = 0; ix < nx; ix++) {
            for (let iy = 0; iy < ny; iy++) {
              if (fileBudgetExceeded) break;
              instCounter++;
              const childXform = composeXform(stepXform, {
                tx: baseX + ix * dx,
                ty: baseY + iy * dy,
                rot: angle,
                mirror,
              });
              const childSuffix = needDisambiguation
                ? refdesSuffix
                  ? `${refdesSuffix}_${instCounter}`
                  : `#${instCounter}`
                : '';
              processStep(targetStep, childXform, depth + 1, activeSteps, childSuffix);
            }
          }
        }
      }
    } finally {
      activeSteps.delete(stepName);
    }
  };

  processStep(rootStepEl, { tx: 0, ty: 0, rot: 0, mirror: false }, 0, new Set(), '');

  if (cycleSkippedCount > 0 || stepCycleSkippedCount > 0 || fileBudgetExceeded || expansionBudgetExceededCount > 0) {
    const reasons = [];
    if (cycleSkippedCount > 0) reasons.push(`skipped ${cycleSkippedCount} cyclic UserPrimitiveRef reference(s)`);
    if (stepCycleSkippedCount > 0) reasons.push(`skipped ${stepCycleSkippedCount} cyclic or overly deep StepRepeat reference(s)`);
    if (fileBudgetExceeded) {
      reasons.push(
        `reached file expansion budget (${totalGeomVisits}/${IPC2581_MAX_VISITS_PER_FILE} visits, ${totalEmittedPrimitives}/${IPC2581_MAX_PRIMITIVES_PER_FILE} primitives)`
      );
    }
    if (expansionBudgetExceededCount > 0) {
      reasons.push(`truncated ${expansionBudgetExceededCount} overly complex nested primitive expansion(s)`);
    }
    console.warn(`[xprobe] IPC-2581 geometry truncated in "${file.name}": ${reasons.join('; ')}.`);
  }

  // ── Pass 4: Finalize Component Pins, BOM Counts, and Ordered Layers ───────
  for (const c of components) {
    for (const p of c._pinMap.values()) {
      if (!p.net) {
        const resolved =
          pinNetMap.get(`${c.refdes}\0${p.pin}`) ||
          lookupPhyNet(c._layerRef || '', p.x, p.y) ||
          '';
        if (resolved && resolved !== '$NONE$') p.net = resolved;
      }
      if (p.net && !c.nets.includes(p.net)) c.nets.push(p.net);
    }
    c.pins = Array.from(c._pinMap.values()).map(({ pin, x, y, net }) => ({ pin, x, y, net }));
    if (odbBom[c.refdes] && !odbBom[c.refdes].pin_count) {
      odbBom[c.refdes].pin_count = c.pins.length;
    }
  }

  // Assemble ordered layers using canonical <Stackup> order first, then <Layer> order, then extra buckets
  const orderedNames = [
    ...stackupOrder,
    ...layerOrder.filter((k) => !stackupSeen.has(k)),
    ...Array.from(layerBuckets.keys()).filter((k) => !layerMeta.has(k) && !stackupSeen.has(k)),
  ];
  const finishedStepsByName = new Map();
  for (const [k, b] of layerBuckets.entries()) {
    const steps = b.tracker ? b.tracker.finish() : null;
    if (steps && steps.length) finishedStepsByName.set(k, steps);
  }
  const hasLayerContent = (k) => {
    const lm = layerMeta.get(k);
    const b = layerBuckets.get(k);
    const steps = finishedStepsByName.get(k);
    if (b && (b.pads.length || b.lines.length || b.arcs.length || b.polys.length || (steps && steps.length))) return true;
    return Boolean(lm && lm.polarity === 'N' && copperFuncs.has(lm.func));
  };
  const copperNames = orderedNames.filter((k) => {
    const lm = layerMeta.get(k);
    return lm && copperFuncs.has(lm.func) && hasLayerContent(k);
  });
  const topCopperName = copperNames[0] || canonicalTopCopper || '';
  const botCopperName =
    copperNames.length >= 2
      ? copperNames[copperNames.length - 1]
      : canonicalBotCopper || '';

  const layersOut = [];
  let copperIdx = 0;
  let drillIdx = 0;
  let docColorIdx = 0;

  for (const lname of orderedNames) {
    if (!hasLayerContent(lname)) continue;
    const b = layerBuckets.get(lname) || { name: lname, pads: [], lines: [], arcs: [], polys: [] };
    const steps = finishedStepsByName.get(lname) || null;
    const lm = layerMeta.get(lname) || { name: lname, func: 'DOCUMENT', side: 'NONE', polarity: 'P' };
    const func = lm.func;
    if (skipFuncs.has(func)) continue;

    let color, group, label, side, ltype;
    let startLayer = '';
    let endLayer = '';
    if (copperFuncs.has(func)) {
      color = COPPER_COLORS[copperIdx % COPPER_COLORS.length];
      copperIdx++;
      group = 'copper';
      ltype = 'SIGNAL';
      label = `${lname} (Copper L${copperIdx})`;
      side = lname === topCopperName ? 'top' : lname === botCopperName ? 'bot' : 'inner';
    } else if (func === 'DRILL' || func === 'ROUT') {
      color = DRILL_COLORS[drillIdx % DRILL_COLORS.length];
      drillIdx++;
      group = 'drill';
      ltype = 'DRILL';
      label = `${lname} (Drill)`;
      side = 'both';
      const sp = layerSpans.get(lname);
      startLayer = sp?.start_layer || topCopperName;
      endLayer = sp?.end_layer || botCopperName || topCopperName;
    } else {
      const low = lname.toLowerCase();
      if (Object.prototype.hasOwnProperty.call(MISC_LAYER_COLORS, low)) color = MISC_LAYER_COLORS[low];
      else {
        color = DOC_LAYER_PALETTE[docColorIdx % DOC_LAYER_PALETTE.length];
        docColorIdx++;
      }
      if (func === 'SOLDERMASK') { group = 'solder_mask'; ltype = 'SOLDER_MASK'; }
      else if (func === 'SOLDERPASTE') { group = 'solder_paste'; ltype = 'SOLDER_PASTE'; }
      else if (func === 'SILKSCREEN' || func === 'LEGEND') { group = 'silk_screen'; ltype = 'SILK_SCREEN'; }
      else { group = 'document'; ltype = 'DOCUMENT'; }
      const pretty = func.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
      label = `${lname} (${pretty})`;
      side = lm.side === 'TOP' ? 'top' : lm.side === 'BOTTOM' ? 'bot' : 'both';
    }

    const layerObj = {
      name: lname,
      label,
      type: ltype,
      group,
      side,
      color,
      polarity: lm.polarity || 'P',
      start_layer: startLayer,
      end_layer: endLayer,
      pads: b.pads,
      lines: b.lines,
      arcs: b.arcs,
      polys: b.polys,
    };
    if (steps && steps.length) layerObj.polarity_steps = steps;
    layersOut.push(layerObj);
  }

  const bbox = computePcbBbox(profileContours, layersOut);
  return {
    pcb: {
      source: file.name,
      step: boardStep,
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

// ─────────────────────────────────────────────────────────────────────────────
// 3e. Gerber (RS-274X / X2) + Excellon Drill Parser
// ─────────────────────────────────────────────────────────────────────────────

function looksLikeExcellon(text, fileName = '') {
  if (/\.(drl|xln|exc)$/i.test(fileName)) return true;
  const head = text.slice(0, 1200);
  return /(?:^|\n)\s*M48\b/.test(head) && /(?:^|\n)\s*T\d+C[\d.]+/i.test(head);
}

function looksLikeGerber(text, fileName = '') {
  if (isGerberFileName(fileName) && !/\.(drl|xln|exc)$/i.test(fileName)) return true;
  const head = text.slice(0, 2048);
  return /%FS[LT][AI]X\d+Y\d+\*%/i.test(head) || /%ADD\d+/i.test(head) || /TF\.FileFunction/i.test(head);
}

async function isGerberZipFile(file) {
  try {
    const buf = await file.arrayBuffer();
    const z = await parseZip(buf);
    let hits = 0;
    for (const k of z.names) {
      if (k.includes('__MACOSX') || k.endsWith('/')) continue;
      if (isGerberFileName(k)) hits++;
    }
    return hits >= 1;
  } catch (err) {
    if (isResourceLimitError(err)) throw err;
    return false;
  }
}

function evalGerberExpr(expr, params) {
  let s = String(expr || '').trim().replace(/\$(\d+)/g, (_, idx) => {
    const v = params[parseInt(idx, 10) - 1];
    return Number.isFinite(v) ? String(v) : '0';
  });
  s = s.replace(/[xX]/g, '*');
  if (!/^[\d.+\-*/()\s]+$/.test(s)) return parseFloat(s) || 0;
  try {
    // Simple safe recursive-descent arithmetic evaluator (no eval/Function)
    const toks = s.match(/\d*\.?\d+|[+\-*/()]/g) || [];
    let p = 0;
    const parseAdd = () => {
      let left = parseMul();
      while (p < toks.length && (toks[p] === '+' || toks[p] === '-')) {
        const op = toks[p++];
        const right = parseMul();
        left = op === '+' ? left + right : left - right;
      }
      return left;
    };
    const parseMul = () => {
      let left = parseUnary();
      while (p < toks.length && (toks[p] === '*' || toks[p] === '/')) {
        const op = toks[p++];
        const right = parseUnary();
        left = op === '*' ? left * right : right !== 0 ? left / right : 0;
      }
      return left;
    };
    const parseUnary = () => {
      if (toks[p] === '-') { p++; return -parseUnary(); }
      if (toks[p] === '+') { p++; return parseUnary(); }
      if (toks[p] === '(') { p++; const v = parseAdd(); if (toks[p] === ')') p++; return v; }
      return parseFloat(toks[p++] || '0') || 0;
    };
    const res = parseAdd();
    return Number.isFinite(res) ? res : 0;
  } catch (_) {
    return parseFloat(s) || 0;
  }
}

function evaluateGerberMacro(macroLines, params, scale) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  let hasCircle = false;
  let hasPoly = false;
  const vars = Array.isArray(params) ? params.slice() : [];
  const expand = (x, y) => {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  };
  const rotPoint = (x, y, deg) => {
    if (!deg) return [x, y];
    const r = (deg * Math.PI) / 180, c = Math.cos(r), s = Math.sin(r);
    return [x * c - y * s, x * s + y * c];
  };
  const rotExpand = (x, y, deg) => {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const [rx, ry] = rotPoint(x, y, deg);
    expand(rx, ry);
  };
  for (const raw of macroLines) {
    const ln = raw.trim();
    if (!ln || ln.startsWith('0 ') || ln === '0') continue;
    const varMatch = ln.match(/^\$(\d+)\s*=\s*(.+)$/);
    if (varMatch) {
      const idx = parseInt(varMatch[1], 10) - 1;
      if (idx >= 0 && idx < 256) vars[idx] = evalGerberExpr(varMatch[2], vars);
      continue;
    }
    const parts = ln.split(',').map((t) => t.trim());
    const code = parseInt(parts[0], 10);
    const ev = (i) => (i < parts.length ? evalGerberExpr(parts[i], vars) : 0);
    const expRect = (x0, y0, x1, y1, rot) => {
      rotExpand(x0, y0, rot); rotExpand(x1, y0, rot);
      rotExpand(x1, y1, rot); rotExpand(x0, y1, rot);
    };
    if (code === 1 && parts.length >= 5) { // Circle: 1,exp,diam,cx,cy[,rot]
      if (ev(1) === 0) continue;
      hasCircle = true;
      const r = Math.abs(ev(2)) * 0.5;
      const [rcx, rcy] = rotPoint(ev(3), ev(4), ev(5));
      expand(rcx - r, rcy - r); expand(rcx + r, rcy + r);
    } else if (code === 4 && parts.length >= 6) { // Outline
      if (ev(1) === 0) continue;
      hasPoly = true;
      const nv = Math.min(Math.max(parseInt(ev(2), 10) || 0, 0), 4096);
      const rot = ev(3 + (nv + 1) * 2);
      for (let k = 0; k <= nv && 4 + k * 2 < parts.length; k++) rotExpand(ev(3 + k * 2), ev(4 + k * 2), rot);
    } else if (code === 5 && parts.length >= 6) { // Polygon
      if (ev(1) === 0) continue;
      hasPoly = true;
      const nv = Math.min(Math.max(parseInt(ev(2), 10) || 3, 3), 256);
      const cx = ev(3), cy = ev(4), r = Math.abs(ev(5)) * 0.5, rot = ev(6);
      for (let k = 0; k < nv; k++) {
        const ang = (2 * Math.PI * k) / nv;
        rotExpand(cx + r * Math.cos(ang), cy + r * Math.sin(ang), rot);
      }
    } else if (code === 6 && parts.length >= 9) { // Moire
      hasCircle = true;
      const cx = ev(1), cy = ev(2), r = Math.abs(ev(3)) * 0.5, chT = Math.abs(ev(7)) * 0.5, chL = Math.abs(ev(8)) * 0.5, rot = ev(9);
      const [rcx, rcy] = rotPoint(cx, cy, rot);
      expand(rcx - r, rcy - r); expand(rcx + r, rcy + r);
      if (chL > 0) { expRect(cx - chL, cy - chT, cx + chL, cy + chT, rot); expRect(cx - chT, cy - chL, cx + chT, cy + chL, rot); }
    } else if (code === 7 && parts.length >= 6) { // Thermal
      hasCircle = true;
      const r = Math.abs(ev(3)) * 0.5;
      const [rcx, rcy] = rotPoint(ev(1), ev(2), ev(6));
      expand(rcx - r, rcy - r); expand(rcx + r, rcy + r);
    } else if (code === 20 && parts.length >= 7) { // Vector line
      if (ev(1) === 0) continue;
      hasPoly = true;
      const hw = Math.abs(ev(2)) * 0.5, x1 = ev(3), y1 = ev(4), x2 = ev(5), y2 = ev(6), rot = ev(7);
      const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
      if (len > 1e-9) {
        const nx = (-dy / len) * hw, ny = (dx / len) * hw;
        rotExpand(x1 + nx, y1 + ny, rot); rotExpand(x1 - nx, y1 - ny, rot);
        rotExpand(x2 + nx, y2 + ny, rot); rotExpand(x2 - nx, y2 - ny, rot);
      } else {
        expRect(x1 - hw, y1 - hw, x1 + hw, y1 + hw, rot);
      }
    } else if (code === 21 && parts.length >= 6) { // Center rect
      if (ev(1) === 0) continue;
      hasPoly = true;
      const hw = Math.abs(ev(2)) * 0.5, hh = Math.abs(ev(3)) * 0.5, cx = ev(4), cy = ev(5);
      expRect(cx - hw, cy - hh, cx + hw, cy + hh, ev(6));
    } else if (code === 22 && parts.length >= 6) { // Lower-left rect
      if (ev(1) === 0) continue;
      hasPoly = true;
      const w = Math.abs(ev(2)), h = Math.abs(ev(3)), lx = ev(4), ly = ev(5);
      expRect(lx, ly, lx + w, ly + h, ev(6));
    }
  }
  if (!Number.isFinite(minX) || !Number.isFinite(maxX) || !Number.isFinite(minY) || !Number.isFinite(maxY)) {
    return { st: 0, w: 0.3, h: 0.3, ox: 0, oy: 0 };
  }
  const M = 500;
  const clampD = (v) => roundNum(Number.isFinite(v) ? Math.min(Math.max(v, 0.05), M) : 0.3);
  const clampO = (v) => (Number.isFinite(v) ? roundNum(Math.min(Math.max(v, -M), M)) : 0);
  const w = clampD((maxX - minX) * scale), h = clampD((maxY - minY) * scale);
  const ox = clampO(((minX + maxX) * 0.5) * scale), oy = clampO(((minY + maxY) * 0.5) * scale);
  return { st: hasCircle && hasPoly ? 2 : hasCircle && !hasPoly ? 0 : 1, w, h, ox, oy };
}

function classifyGerberLayer(fileName, tfFunction) {
  const base = fileName.replace(/\\/g, '/').split('/').pop();
  const low = base.toLowerCase();
  const tf = String(tfFunction || '').trim();

  if (tf) {
    const parts = tf.split(',').map((s) => s.trim());
    const f0 = (parts[0] || '').toLowerCase();
    const f1 = (parts[1] || '').toLowerCase();
    const f2 = (parts[2] || '').toLowerCase();
    if (f0 === 'copper') {
      const m = f1.match(/l(\d+)/);
      const lNum = m ? parseInt(m[1], 10) : 1;
      const side = f2 === 'top' ? 'top' : f2 === 'bot' ? 'bot' : 'inner';
      return { group: 'copper', type: 'SIGNAL', side, order: lNum, isProfile: false };
    }
    if (f0 === 'profile') return { group: 'document', type: 'DOCUMENT', side: 'both', order: 900, isProfile: true };
    if (f0 === 'soldermask') return { group: 'solder_mask', type: 'SOLDER_MASK', side: f1 === 'bot' ? 'bot' : 'top', order: f1 === 'bot' ? 210 : -10, isProfile: false };
    if (f0 === 'paste') return { group: 'solder_paste', type: 'SOLDER_PASTE', side: f1 === 'bot' ? 'bot' : 'top', order: f1 === 'bot' ? 220 : -20, isProfile: false };
    if (f0 === 'legend') return { group: 'silk_screen', type: 'SILK_SCREEN', side: f1 === 'bot' ? 'bot' : 'top', order: f1 === 'bot' ? 230 : -30, isProfile: false };
    if (f0 === 'component') {
      const side = f2 === 'bot' || (!f2 && f1 === 'bot') ? 'bot' : 'top';
      return { group: 'component', type: 'COMPONENT', side, order: side === 'bot' ? 240 : -40, isProfile: false };
    }
    if (f0 === 'plated' || f0 === 'nonplated') {
      const mFrom = (parts[1] || '').match(/^l?(\d+)$/i);
      const mTo = (parts[2] || '').match(/^l?(\d+)$/i);
      const spanFrom = mFrom ? parseInt(mFrom[1], 10) : 0;
      const spanTo = mTo ? parseInt(mTo[1], 10) : 0;
      return {
        group: 'drill',
        type: 'DRILL',
        side: 'both',
        order: 500,
        isProfile: false,
        spanFrom: spanFrom > 0 ? spanFrom : 0,
        spanTo: spanTo > 0 ? spanTo : 0,
      };
    }
    const side = f1 === 'top' ? 'top' : f1 === 'bot' ? 'bot' : 'both';
    return { group: 'document', type: 'DOCUMENT', side, order: 700, isProfile: false };
  }

  // Fallback to filename / extension heuristics
  if (/\.(drl|xln|exc)$/.test(low) || /drill|pth|npth/.test(low)) return { group: 'drill', type: 'DRILL', side: 'both', order: 500, isProfile: false };
  if (/\.(gm1|gko|gml)$/.test(low) || /edge.?cuts|outline|profile|board.?edge/.test(low)) return { group: 'document', type: 'DOCUMENT', side: 'both', order: 900, isProfile: true };
  if (/\.gtl$/.test(low) || /(?:^|[-_.])(f_cu|top|l1)(?:[-_.]|$)/.test(low)) return { group: 'copper', type: 'SIGNAL', side: 'top', order: 1, isProfile: false };
  if (/\.gbl$/.test(low) || /(?:^|[-_.])(b_cu|bot|bottom)(?:[-_.]|$)/.test(low)) return { group: 'copper', type: 'SIGNAL', side: 'bot', order: 99, isProfile: false };
  const inMatch = low.match(/\.(?:g|gl|gp)(\d+)$/) || low.match(/in(\d+)_cu/);
  if (inMatch) return { group: 'copper', type: 'SIGNAL', side: 'inner', order: parseInt(inMatch[1], 10) + 1, isProfile: false };
  if (/\.gts$/.test(low) || /f_mask|top.*mask/.test(low)) return { group: 'solder_mask', type: 'SOLDER_MASK', side: 'top', order: 10, isProfile: false };
  if (/\.gbs$/.test(low) || /b_mask|bot.*mask/.test(low)) return { group: 'solder_mask', type: 'SOLDER_MASK', side: 'bot', order: 210, isProfile: false };
  if (/\.gto$/.test(low) || /f_silk|top.*silk/.test(low)) return { group: 'silk_screen', type: 'SILK_SCREEN', side: 'top', order: 5, isProfile: false };
  if (/\.gbo$/.test(low) || /b_silk|bot.*silk/.test(low)) return { group: 'silk_screen', type: 'SILK_SCREEN', side: 'bot', order: 230, isProfile: false };
  if (/\.gtp$/.test(low) || /f_paste|top.*paste/.test(low)) return { group: 'solder_paste', type: 'SOLDER_PASTE', side: 'top', order: 20, isProfile: false };
  if (/\.gbp$/.test(low) || /b_paste|bot.*paste/.test(low)) return { group: 'solder_paste', type: 'SOLDER_PASTE', side: 'bot', order: 220, isProfile: false };
  return { group: 'document', type: 'DOCUMENT', side: 'both', order: 700, isProfile: false };
}

function parseExcellonDrill(text) {
  const lines = text.split(/\r?\n/);
  let scale = 1.0; // default mm if METRIC
  let hasUnits = false;
  let trailingZero = true;
  let intDigits = 2;
  let decDigits = 4;
  let absMode = true;
  let tfFunc = '';
  const tools = new Map();
  let curTool = null;
  let nextAperIsVia = false;
  const pads = [];
  const segs = [];
  const arcs = [];
  let inHeader = true;

  // Modal position & routing state machine (G00/G01/G02/G03/G05, M15/M16/M17)
  let routeMode = false;
  let interpMode = 0; // 0 = rapid (G00), 1 = linear (G01), 2 = CW arc (G02), 3 = CCW arc (G03)
  let toolDown = false;
  let curX = 0;
  let curY = 0;

  const parseCoord = (raw) => {
    if (!raw) return NaN;
    if (raw.includes('.')) return parseFloat(raw) * scale;
    const sign = raw.startsWith('-') ? -1 : 1;
    const digits = raw.replace(/^[+-]/, '');
    if (!digits) return 0;
    if (trailingZero) {
      return sign * (parseInt(digits, 10) / Math.pow(10, decDigits)) * scale;
    }
    const padded = digits.padEnd(intDigits + decDigits, '0');
    return sign * (parseInt(padded, 10) / Math.pow(10, decDigits)) * scale;
  };

  const applyUnits = (newScale, defaultInt, defaultDec, ln) => {
    if (!hasUnits) {
      for (const t of tools.values()) {
        t.d = roundNum(t.rawD * newScale);
      }
    }
    scale = newScale;
    hasUnits = true;
    const fmt = ln.match(/(0+)\.(0+)/);
    intDigits = fmt ? fmt[1].length : defaultInt;
    decDigits = fmt ? fmt[2].length : defaultDec;
    if (ln.includes('LZ')) trailingZero = false;
    else if (ln.includes('TZ')) trailingZero = true;
  };

  for (const raw of lines) {
    const ln = raw.trim();
    if (!ln) continue;
    if (ln.startsWith(';')) {
      const tfm = ln.match(/TF\.FileFunction,([^\r\n*]+)/i);
      if (tfm) tfFunc = tfm[1].trim();
      if (/TA\.AperFunction,.*ViaDrill/i.test(ln)) nextAperIsVia = true;
      const ffm = ln.match(/FILE_FORMAT\s*=\s*(\d+)\s*:\s*(\d+)/i);
      if (ffm) { intDigits = Math.max(1, +ffm[1]); decDigits = Math.max(0, +ffm[2]); }
      continue;
    }
    if (ln === 'M48') { inHeader = true; continue; }
    if (ln === '%' || ln === 'M95') { inHeader = false; continue; }
    if (/^M30\b/i.test(ln)) break;

    if (/^METRIC\b/i.test(ln) || /^M71\b/i.test(ln)) {
      applyUnits(1.0, 3, 3, ln);
      continue;
    }
    if (/^INCH\b/i.test(ln) || /^M72\b/i.test(ln)) {
      applyUnits(INCH_TO_MM, 2, 4, ln);
      continue;
    }
    if (/^G90\b/i.test(ln)) { absMode = true; continue; }
    if (/^G91\b/i.test(ln)) { absMode = false; continue; }

    const tDef = ln.match(/^T(\d+)[A-Z0-9.]*C([\d.]+)/i);
    if (tDef) {
      const rawD = parseFloat(tDef[2]) || 0;
      const d = rawD * (hasUnits ? scale : 1.0);
      tools.set(parseInt(tDef[1], 10), { d: roundNum(d), rawD, isVia: nextAperIsVia });
      nextAperIsVia = false;
      continue;
    }
    if (inHeader) continue;

    if (/^M15\b/i.test(ln)) { toolDown = true; continue; }
    if (/^M1[67]\b/i.test(ln)) { toolDown = false; continue; }

    const tSel = ln.match(/^T(\d+)(?:[FS][\d.]+)*\s*$/i);
    if (tSel) {
      curTool = tools.get(parseInt(tSel[1], 10)) || null;
      continue;
    }

    // G85 canned linear slot: [X1][Y1]G85[X2][Y2]
    if (/G85/i.test(ln)) {
      const [leftPart, rightPart = ''] = ln.split(/G85/i);
      const lx = leftPart.match(/X([+-]?[\d.]+)/i);
      const ly = leftPart.match(/Y([+-]?[\d.]+)/i);
      const x1 = lx ? (absMode ? parseCoord(lx[1]) : curX + parseCoord(lx[1])) : curX;
      const y1 = ly ? (absMode ? parseCoord(ly[1]) : curY + parseCoord(ly[1])) : curY;
      const rx = rightPart.match(/X([+-]?[\d.]+)/i);
      const ry = rightPart.match(/Y([+-]?[\d.]+)/i);
      const x2 = rx ? (absMode ? parseCoord(rx[1]) : x1 + parseCoord(rx[1])) : x1;
      const y2 = ry ? (absMode ? parseCoord(ry[1]) : y1 + parseCoord(ry[1])) : y1;
      if (Number.isFinite(x1) && Number.isFinite(y1) && Number.isFinite(x2) && Number.isFinite(y2)) {
        if (curTool && curTool.d > 0) {
          segs.push([roundNum(x1), roundNum(y1), roundNum(x2), roundNum(y2), curTool.d, 0]);
        }
        curX = x2;
        curY = y2;
      }
      continue;
    }

    // Routing / drill mode G-codes (may stand alone or prefix coordinates)
    let work = ln;
    const gMatch = work.match(/^(G0?[01235])(?![0-9])/i);
    if (gMatch) {
      const gc = gMatch[1].toUpperCase();
      if (gc === 'G00' || gc === 'G0') { routeMode = true; interpMode = 0; }
      else if (gc === 'G01' || gc === 'G1') { routeMode = true; interpMode = 1; }
      else if (gc === 'G02' || gc === 'G2') { routeMode = true; interpMode = 2; }
      else if (gc === 'G03' || gc === 'G3') { routeMode = true; interpMode = 3; }
      else if (gc === 'G05' || gc === 'G5') { routeMode = false; toolDown = false; interpMode = 0; }
      work = work.slice(gc.length).trim();
    }
    if (!work) continue;

    const xm = work.match(/X([+-]?[\d.]+)/i);
    const ym = work.match(/Y([+-]?[\d.]+)/i);
    if (!xm && !ym) continue;

    const dx = xm ? parseCoord(xm[1]) : NaN;
    const dy = ym ? parseCoord(ym[1]) : NaN;
    const nx = Number.isFinite(dx) ? (absMode ? dx : curX + dx) : curX;
    const ny = Number.isFinite(dy) ? (absMode ? dy : curY + dy) : curY;

    if (Number.isFinite(nx) && Number.isFinite(ny)) {
      if (routeMode) {
        if (toolDown && curTool && curTool.d > 0) {
          if (interpMode === 1) {
            if (Math.hypot(nx - curX, ny - curY) > 1e-6) {
              segs.push([roundNum(curX), roundNum(curY), roundNum(nx), roundNum(ny), curTool.d, 0]);
            }
          } else if (interpMode === 2 || interpMode === 3) {
            const cw = interpMode === 2 ? 1 : 0;
            const am = work.match(/A([+-]?[\d.]+)/i);
            const im = work.match(/I([+-]?[\d.]+)/i);
            const jm = work.match(/J([+-]?[\d.]+)/i);
            let xc = NaN;
            let yc = NaN;
            if (im || jm) {
              const offI = im ? parseCoord(im[1]) : 0;
              const offJ = jm ? parseCoord(jm[1]) : 0;
              xc = curX + offI;
              yc = curY + offJ;
            } else if (am) {
              const rad = parseCoord(am[1]);
              const vx = nx - curX;
              const vy = ny - curY;
              const chord = Math.hypot(vx, vy);
              if (chord > 1e-6 && Number.isFinite(rad) && Math.abs(rad) > 1e-6) {
                const absR = Math.max(Math.abs(rad), chord * 0.5);
                const h = Math.sqrt(Math.max(0, absR * absR - (chord * 0.5) * (chord * 0.5)));
                const mx = (curX + nx) * 0.5;
                const my = (curY + ny) * 0.5;
                // CW minor arc center is to the right of (cur -> next); CCW minor arc center is to the left
                const sideSign = (cw ? 1 : -1) * (rad >= 0 ? 1 : -1);
                xc = mx + sideSign * (vy / chord) * h;
                yc = my - sideSign * (vx / chord) * h;
              }
            }
            if (Number.isFinite(xc) && Number.isFinite(yc)) {
              arcs.push([roundNum(curX), roundNum(curY), roundNum(nx), roundNum(ny), roundNum(xc), roundNum(yc), cw, curTool.d, 0]);
            } else if (Math.hypot(nx - curX, ny - curY) > 1e-6) {
              segs.push([roundNum(curX), roundNum(curY), roundNum(nx), roundNum(ny), curTool.d, 0]);
            }
          }
        }
      } else if (curTool && curTool.d > 0) {
        pads.push([roundNum(nx), roundNum(ny), 0, curTool.d, curTool.d, 0, 0, curTool.isVia ? 1 : 0]);
      }
      curX = nx;
      curY = ny;
    }
  }
  return { tfFunc, pads, lines: segs, arcs, polys: [] };
}

function resolveGerberArcCenter(sx, sy, ex, ey, offI, offJ, cw, isMultiQuad) {
  if (isMultiQuad) return [sx + offI, sy + offJ];
  const ai = Math.abs(offI), aj = Math.abs(offJ);
  const cands = [[sx + ai, sy + aj], [sx + ai, sy - aj], [sx - ai, sy + aj], [sx - ai, sy - aj]];
  let best = cands[0], bQ = false, bErr = Infinity, bSw = Infinity;
  for (let k = 0; k < 4; k++) {
    const [cx, cy] = cands[k];
    const rErr = Math.abs(Math.hypot(sx - cx, sy - cy) - Math.hypot(ex - cx, ey - cy));
    const a0 = Math.atan2(sy - cy, sx - cx), a1 = Math.atan2(ey - cy, ex - cx);
    let sw = cw ? a0 - a1 : a1 - a0;
    while (sw < -1e-6) sw += 2 * Math.PI;
    while (sw >= 2 * Math.PI - 1e-6) sw -= 2 * Math.PI;
    const inQ = sw <= Math.PI * 0.5 + 1e-3;
    if ((inQ && !bQ) || (inQ === bQ && (rErr < bErr - 1e-6 || (Math.abs(rErr - bErr) <= 1e-6 && sw < bSw)))) {
      best = cands[k]; bQ = inQ; bErr = rErr; bSw = sw;
    }
  }
  return best;
}

function parseSingleGerber(text, netReg, x2CompMap = null) {
  let scale = 1.0; // default mm
  let xInt = 4, xDec = 6, yInt = 4, yDec = 6;
  let zeroMode = 'L'; // L = omit leading zeros, T = omit trailing zeros
  let absMode = true;
  let layerPolarity = 'P';

  // Gerber X2/X3 attribute dictionaries: file (TF), aperture (TA), and object (TO)
  const fileAttrs = new Map();
  const aperAttrs = new Map();
  const objAttrs = new Map();
  const layerComps = x2CompMap || new Map();

  const macros = new Map();
  const apertures = new Map();
  let curAper = null;
  let darkPolarity = true;
  let polarityFlip = false;
  let aperMirrorX = false;
  let aperMirrorY = false;
  let aperRotDeg = 0;
  let aperScale = 1.0;
  let curMat = [1, 0, 0, 1, 0, 0]; // [a, b, c, d, tx, ty]
  let isIdentityMat = true;
  let matScale = 1.0;
  let matRot = 0;
  let matNegDet = false;
  let interpMode = 1; // 1 = linear, 2 = CW arc, 3 = CCW arc
  let multiQuad = false;
  let inRegion = false;
  let regionPts = [];

  let curX = 0, curY = 0;
  let lastD = 2;
  let curNetIdx = 0;
  let curNetNames = [];
  let curObjComp = '';
  let curObjPin = '';
  let curObjCompDirect = '';

  const pads = [];
  const segs = [];
  const arcs = [];
  const polys = [];
  const tracker = createPolarityStepTracker();
  const profileRaw = [];

  const MAX_APER = 500, MAX_AB_DEPTH = 8, MAX_SR = 4096, MAX_PRIMS = 250000;
  let nPrims = 0, abDepth = 0;
  const matMul = (a, b) => [
    a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1],
    a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
    a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5],
  ];
  const matApply = (m, x, y) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
  const matScaleMag = (m) => { const s = Math.hypot(m[0], m[1]); return Number.isFinite(s) && s > 1e-6 ? s : 1; };
  const matDet = (m) => m[0] * m[3] - m[1] * m[2];
  const matRotDeg = (m) => (Math.atan2(m[1], m[0]) * 180) / Math.PI;
  const isEffDark = () => (polarityFlip ? !darkPolarity : darkPolarity);
  const clampAperDim = (v, minV = 0) => (Number.isFinite(v) ? roundNum(Math.min(Math.max(Math.abs(v), minV), MAX_APER)) : minV);
  const setCurMat = (m) => {
    curMat = m;
    isIdentityMat = m[0] === 1 && m[1] === 0 && m[2] === 0 && m[3] === 1 && m[4] === 0 && m[5] === 0;
    matScale = isIdentityMat ? 1.0 : matScaleMag(m);
    matRot = isIdentityMat ? 0 : matRotDeg(m);
    matNegDet = isIdentityMat ? false : matDet(m) < 0;
  };

  const parseGerberCoord = (raw, intD, decD) => {
    if (!raw) return NaN;
    const sign = raw.startsWith('-') ? -1 : 1;
    const digits = raw.replace(/^[+-]/, '');
    if (!digits) return 0;
    if (zeroMode === 'T') {
      const total = intD + decD;
      const padded = digits.padEnd(total, '0');
      return sign * (parseInt(padded, 10) / Math.pow(10, decD)) * scale;
    }
    return sign * (parseInt(digits, 10) / Math.pow(10, decD)) * scale;
  };

  const parseNetList = (rawVal) => {
    if (!rawVal) return [];
    const out = [];
    for (const part of String(rawVal).split(',')) {
      const name = part.trim();
      if (!name || name === '$NONE$' || name.toUpperCase() === 'N/C') continue;
      if (!out.includes(name)) out.push(name);
    }
    return out;
  };

  const syncDerivedObjState = () => {
    const nAttr = objAttrs.get('.N');
    curNetNames = nAttr ? nAttr.names : [];
    curNetIdx = nAttr ? nAttr.firstIdx : 0;
    const pAttr = objAttrs.get('.P');
    const cAttr = objAttrs.get('.C') || '';
    curObjCompDirect = cAttr;
    curObjComp = (pAttr && pAttr.comp) || cAttr;
    curObjPin = (pAttr && pAttr.pin) || '';
  };

  const ensureLayerComp = (refdes) => {
    if (!refdes || isUnsafeKey(refdes)) return null;
    let cObj = layerComps.get(refdes);
    if (!cObj) {
      cObj = {
        refdes,
        pins: new Map(),
        nets: new Set(),
        minX: Infinity,
        minY: Infinity,
        maxX: -Infinity,
        maxY: -Infinity,
        hasCentroid: false,
        cx: NaN,
        cy: NaN,
        firstFlashX: NaN,
        firstFlashY: NaN,
        rot: null,
        mfr: '',
        mpn: '',
        val: '',
        mnt: '',
        ftp: '',
        hgt: '',
        sup: '',
      };
      layerComps.set(refdes, cObj);
    }
    return cObj;
  };

  const applyCompObjAttrs = (cObj) => {
    const rotRaw = objAttrs.get('.CRot');
    if (rotRaw !== undefined && rotRaw !== '') {
      const rotVal = parseFloat(rotRaw);
      if (Number.isFinite(rotVal)) cObj.rot = roundNum(rotVal, 2);
    }
    const mfr = objAttrs.get('.CMfr');
    if (mfr) cObj.mfr = mfr;
    const mpn = objAttrs.get('.CMPN');
    if (mpn) cObj.mpn = mpn;
    const val = objAttrs.get('.CVal');
    if (val) cObj.val = val;
    const mnt = objAttrs.get('.CMnt');
    if (mnt) cObj.mnt = mnt;
    const ftp = objAttrs.get('.CFtp');
    if (ftp) cObj.ftp = ftp;
    const hgt = objAttrs.get('.CHgt');
    if (hgt) cObj.hgt = hgt;
    const sup = objAttrs.get('.CSup');
    if (sup) cObj.sup = sup;
  };

  const handleAttr = (attrStr) => {
    const s = attrStr.replace(/\*$/, '').trim();
    if (!s) return;
    const prefix = s.slice(0, 2);
    if (prefix === 'TD') {
      const key = s.slice(2).trim();
      if (!key) {
        aperAttrs.clear();
        objAttrs.clear();
      } else {
        aperAttrs.delete(key);
        objAttrs.delete(key);
      }
      syncDerivedObjState();
      return;
    }

    const commaIdx = s.indexOf(',');
    const key = (commaIdx >= 0 ? s.slice(2, commaIdx) : s.slice(2)).trim();
    const val = commaIdx >= 0 ? s.slice(commaIdx + 1).trim() : '';
    if (!key) return;

    if (prefix === 'TF') {
      fileAttrs.set(key, val);
      if (key === '.FilePolarity') {
        layerPolarity = normalizeLayerPolarity(val);
      }
    } else if (prefix === 'TA') {
      aperAttrs.set(key, val);
    } else if (prefix === 'TO') {
      if (key === '.N') {
        const names = parseNetList(val);
        let firstIdx = 0;
        for (let i = 0; i < names.length; i++) {
          const idx = netReg ? netReg.getOrAdd(names[i]) : 0;
          if (!firstIdx && idx > 0) firstIdx = idx;
        }
        objAttrs.set('.N', { names, firstIdx });
      } else if (key === '.P') {
        const pParts = val.split(',');
        objAttrs.set('.P', {
          comp: (pParts[0] || '').trim(),
          pin: (pParts[1] || '').trim(),
        });
      } else {
        objAttrs.set(key, val);
      }
      syncDerivedObjState();
    }
  };

  const addCompPts = (pts, doRound) => {
    if (!curObjCompDirect) return;
    const cObj = ensureLayerComp(curObjCompDirect);
    if (!cObj) return;
    applyCompObjAttrs(cObj);
    for (let k = 0; k < pts.length; k++) {
      const px = doRound ? roundNum(pts[k][0]) : pts[k][0];
      const py = doRound ? roundNum(pts[k][1]) : pts[k][1];
      if (px < cObj.minX) cObj.minX = px;
      if (px > cObj.maxX) cObj.maxX = px;
      if (py < cObj.minY) cObj.minY = py;
      if (py > cObj.maxY) cObj.maxY = py;
    }
    for (let k = 0; k < curNetNames.length; k++) cObj.nets.add(curNetNames[k]);
  };

  const flushRegion = () => {
    if (regionPts.length >= 3 && nPrims < MAX_PRIMS) {
      const effDark = isEffDark();
      const pol = effDark ? 'P' : 'N';
      tracker.addPoly(pol, { n: effDark ? curNetIdx : 0, c: [{ i: 1, pts: regionPts }] }, polys);
      nPrims++;
      if (effDark) addCompPts(regionPts, false);
    }
    regionPts = [];
  };

  const saveState = () => [curAper, darkPolarity, polarityFlip, aperMirrorX, aperMirrorY, aperRotDeg, aperScale, curMat, isIdentityMat, matScale, matRot, matNegDet, interpMode, multiQuad, inRegion, regionPts, curX, curY, lastD];
  const restoreState = (s) => { [curAper, darkPolarity, polarityFlip, aperMirrorX, aperMirrorY, aperRotDeg, aperScale, curMat, isIdentityMat, matScale, matRot, matNegDet, interpMode, multiQuad, inRegion, regionPts, curX, curY, lastD] = s; };
  const replayTokens = (toks) => {
    for (let i = 0; i < toks.length && nPrims < MAX_PRIMS; i++) {
      const t = toks[i];
      if (t.k === 0) handleExtended(t.v);
      else if (handleCmd(t.v) === false) break;
    }
  };

  const handleExtended = (block) => {
    const t = block.trim();
    if (t.startsWith('FS')) {
      const m = t.match(/^FS([LT])?([AI])?X(\d)(\d)Y(\d)(\d)/i);
      if (m) {
        if (m[1]) zeroMode = m[1].toUpperCase();
        if (m[2]) absMode = m[2].toUpperCase() !== 'I';
        xInt = +m[3]; xDec = +m[4]; yInt = +m[5]; yDec = +m[6];
      }
    } else if (t.startsWith('MOMM')) scale = 1.0;
    else if (t.startsWith('MOIN')) scale = INCH_TO_MM;
    else if (t.startsWith('LPD')) darkPolarity = true;
    else if (t.startsWith('LPC')) darkPolarity = false;
    else if (t.startsWith('LM')) {
      const m = t.match(/^LM(XY|YX|X|Y|N)/i);
      if (m) { const md = m[1].toUpperCase(); aperMirrorX = md.includes('X'); aperMirrorY = md.includes('Y'); }
    } else if (t.startsWith('LR')) {
      const m = t.match(/^LR([+-]?[\d.]+)/i), d = m ? parseFloat(m[1]) : NaN;
      if (Number.isFinite(d)) aperRotDeg = d;
    } else if (t.startsWith('LS')) {
      const m = t.match(/^LS([+-]?[\d.]+)/i), s = m ? parseFloat(m[1]) : NaN;
      if (Number.isFinite(s) && s > 0) aperScale = Math.min(Math.max(s, 1e-4), 100);
    } else if (t.startsWith('AM')) {
      const ps = t.slice(2).split('*').map((p) => p.trim()).filter(Boolean);
      if (ps.length >= 2) macros.set(ps[0], ps.slice(1));
    } else if (t.startsWith('ADD')) {
      const m = t.match(/^ADD(\d+)([A-Za-z_][A-Za-z0-9_.-]*)(?:,([^*]+))?/);
      if (m) {
        const dc = +m[1], tn = m[2], rp = m[3] ? m[3].split(/[xX]/).map(parseFloat) : [];
        const af = aperAttrs.get('.AperFunction') || '', iv = /^ViaPad\b/i.test(af);
        const mkA = (st, w, h, ox = 0, oy = 0) => ({ st, w, h, ox, oy, isVia: iv, aperFunc: af });
        let ap;
        if (tn === 'C' || tn === 'P') { const d = clampAperDim((rp[0] || 0) * scale); ap = mkA(0, d, d); }
        else if (tn === 'R' || tn === 'O') ap = mkA(tn === 'R' ? 1 : 2, clampAperDim((rp[0] || 0) * scale), clampAperDim((rp[1] || rp[0] || 0) * scale));
        else if (macros.has(tn)) { const ev = evaluateGerberMacro(macros.get(tn), rp, scale); ap = mkA(ev.st, clampAperDim(ev.w, 0.05), clampAperDim(ev.h, 0.05), ev.ox || 0, ev.oy || 0); }
        else { const d = clampAperDim((rp[0] || 0.2) * scale, 0.05); ap = mkA(0, d, d); }
        apertures.set(dc, ap);
      }
    } else if (/^(TF|TA|TO|TD)\b/.test(t)) handleAttr(t);
    else if (t.includes('IPNEG') || t.includes('IPPOS')) {
      const ipTokens = t.split('*');
      for (let ti = 0; ti < ipTokens.length; ti++) {
        const tk = ipTokens[ti].trim();
        if (tk === 'IPNEG') layerPolarity = 'N';
        else if (tk === 'IPPOS') layerPolarity = 'P';
      }
    }
  };

  const handleCmd = (cmd) => {
    if (!cmd) return true;
    if (cmd.startsWith('G04')) {
      const x2Idx = cmd.indexOf('#@!');
      if (x2Idx >= 0) handleAttr(cmd.slice(x2Idx + 3).trim());
      return true;
    }
    if (cmd === 'M02' || cmd === 'M00') return false;
    if (cmd === 'G36') { inRegion = true; regionPts = []; return true; }
    if (cmd === 'G37') { flushRegion(); inRegion = false; return true; }
    if (cmd === 'G74') { multiQuad = false; return true; }
    if (cmd === 'G75') { multiQuad = true; return true; }
    if (cmd === 'G70') { scale = INCH_TO_MM; return true; }
    if (cmd === 'G71') { scale = 1.0; return true; }

    let work = cmd;
    // Strip leading G-codes that can prefix coordinate commands (G01, G02, G03, G54, G74, G75)
    const gMatch = work.match(/^(G0?[123]|G54|G74|G75)/);
    if (gMatch) {
      const gc = gMatch[1];
      if (gc === 'G01' || gc === 'G1') interpMode = 1;
      else if (gc === 'G02' || gc === 'G2') interpMode = 2;
      else if (gc === 'G03' || gc === 'G3') interpMode = 3;
      else if (gc === 'G74') multiQuad = false;
      else if (gc === 'G75') multiQuad = true;
      work = work.slice(gc.length);
    }
    if (!work) return true;

    // Aperture selection D10+
    const dSel = work.match(/^D(\d+)$/);
    if (dSel) {
      const dc = parseInt(dSel[1], 10);
      if (dc >= 10) curAper = apertures.get(dc) || curAper;
      else lastD = dc;
      return true;
    }

    // Coordinates X, Y, I, J and operation D01/D02/D03
    const xm = work.match(/X([+-]?\d+)/);
    const ym = work.match(/Y([+-]?\d+)/);
    const im = work.match(/I([+-]?\d+)/);
    const jm = work.match(/J([+-]?\d+)/);
    const dm = work.match(/D0?([123])$/);

    if (!xm && !ym && !im && !jm && !dm) return true;

    const dx = xm ? parseGerberCoord(xm[1], xInt, xDec) : NaN;
    const dy = ym ? parseGerberCoord(ym[1], yInt, yDec) : NaN;
    const nx = Number.isFinite(dx) ? (absMode ? dx : curX + dx) : curX;
    const ny = Number.isFinite(dy) ? (absMode ? dy : curY + dy) : curY;
    const offI = im ? parseGerberCoord(im[1], xInt, xDec) : 0;
    const offJ = jm ? parseGerberCoord(jm[1], yInt, yDec) : 0;
    const op = dm ? parseInt(dm[1], 10) : lastD;
    if (dm) lastD = op;

    if (inRegion) {
      if (op === 2) {
        flushRegion();
        if (isIdentityMat) {
          regionPts.push([roundNum(nx), roundNum(ny)]);
        } else {
          regionPts.push([roundNum(curMat[0] * nx + curMat[2] * ny + curMat[4]), roundNum(curMat[1] * nx + curMat[3] * ny + curMat[5])]);
        }
      } else if (op === 1) {
        if (!regionPts.length) {
          if (isIdentityMat) {
            regionPts.push([roundNum(curX), roundNum(curY)]);
          } else {
            regionPts.push([roundNum(curMat[0] * curX + curMat[2] * curY + curMat[4]), roundNum(curMat[1] * curX + curMat[3] * curY + curMat[5])]);
          }
        }
        if (interpMode === 1 || (!im && !jm)) {
          if (isIdentityMat) {
            regionPts.push([roundNum(nx), roundNum(ny)]);
          } else {
            regionPts.push([roundNum(curMat[0] * nx + curMat[2] * ny + curMat[4]), roundNum(curMat[1] * nx + curMat[3] * ny + curMat[5])]);
          }
        } else {
          const cw = interpMode === 2;
          const [xc, yc] = resolveGerberArcCenter(curX, curY, nx, ny, offI, offJ, cw, multiQuad);
          const aPts = interpolateArc(curX, curY, nx, ny, xc, yc, cw, 15.0);
          if (isIdentityMat) {
            for (let k = 0; k < aPts.length; k++) {
              regionPts.push([roundNum(aPts[k][0]), roundNum(aPts[k][1])]);
            }
          } else {
            const m0 = curMat[0], m1 = curMat[1], m2 = curMat[2], m3 = curMat[3], m4 = curMat[4], m5 = curMat[5];
            for (let k = 0; k < aPts.length; k++) {
              const ax = aPts[k][0], ay = aPts[k][1];
              regionPts.push([roundNum(m0 * ax + m2 * ay + m4), roundNum(m1 * ax + m3 * ay + m5)]);
            }
          }
        }
      }
    } else if (op === 3 && curAper && curAper.isBlock) {
      if (abDepth < MAX_AB_DEPTH && nPrims < MAX_PRIMS) {
        const sx = aperMirrorX ? -aperScale : aperScale, sy = aperMirrorY ? -aperScale : aperScale;
        const r = (aperRotDeg * Math.PI) / 180, cs = Math.cos(r), sn = Math.sin(r);
        const nextMat = matMul(curMat, [cs * sx, sn * sx, -sn * sy, cs * sy, nx, ny]);
        const nextFlip = !isEffDark(), saved = saveState();
        abDepth++;
        try {
          setCurMat(nextMat); polarityFlip = nextFlip; darkPolarity = true;
          aperMirrorX = aperMirrorY = inRegion = false; aperRotDeg = curX = curY = 0; aperScale = 1; regionPts = []; lastD = 2;
          replayTokens(curAper.tokens);
          if (inRegion) flushRegion();
        } finally {
          abDepth--;
          restoreState(saved);
        }
      }
    } else if (nPrims < MAX_PRIMS) {
      const effDark = isEffDark();
      const pol = effDark ? 'P' : 'N';
      if (op === 1) {
        const lw = curAper ? (isIdentityMat ? Math.max(curAper.w, 0.05) : clampAperDim(Math.max(curAper.w * matScale, 0.05), 0.05)) : 0.1;
        if (interpMode === 1 || (!im && !jm)) {
          let x1, y1, x2, y2;
          if (isIdentityMat) {
            x1 = roundNum(curX); y1 = roundNum(curY); x2 = roundNum(nx); y2 = roundNum(ny);
          } else {
            x1 = roundNum(curMat[0] * curX + curMat[2] * curY + curMat[4]);
            y1 = roundNum(curMat[1] * curX + curMat[3] * curY + curMat[5]);
            x2 = roundNum(curMat[0] * nx + curMat[2] * ny + curMat[4]);
            y2 = roundNum(curMat[1] * nx + curMat[3] * ny + curMat[5]);
          }
          tracker.addLine(pol, [x1, y1, x2, y2, lw, effDark ? curNetIdx : 0], segs);
          nPrims++;
          if (effDark) {
            profileRaw.push([[x1, y1], [x2, y2]]);
            if (curObjCompDirect) addCompPts([[x1, y1], [x2, y2]], false);
          }
        } else {
          const cwL = interpMode === 2;
          const [xc, yc] = resolveGerberArcCenter(curX, curY, nx, ny, offI, offJ, cwL, multiQuad);
          let tsx, tsy, tex, tey, tcx, tcy, cwW;
          if (isIdentityMat) {
            tsx = curX; tsy = curY; tex = nx; tey = ny; tcx = xc; tcy = yc; cwW = cwL;
          } else {
            const m0 = curMat[0], m1 = curMat[1], m2 = curMat[2], m3 = curMat[3], m4 = curMat[4], m5 = curMat[5];
            tsx = m0 * curX + m2 * curY + m4; tsy = m1 * curX + m3 * curY + m5;
            tex = m0 * nx + m2 * ny + m4; tey = m1 * nx + m3 * ny + m5;
            tcx = m0 * xc + m2 * yc + m4; tcy = m1 * xc + m3 * yc + m5;
            cwW = matNegDet ? !cwL : cwL;
          }
          const x1 = roundNum(tsx), y1 = roundNum(tsy);
          tracker.addArc(pol, [x1, y1, roundNum(tex), roundNum(tey), roundNum(tcx), roundNum(tcy), cwW ? 1 : 0, lw, effDark ? curNetIdx : 0], arcs);
          nPrims++;
          if (effDark) {
            const arcPts = interpolateArc(tsx, tsy, tex, tey, tcx, tcy, cwW, 15.0);
            profileRaw.push([[x1, y1], ...arcPts]);
            if (curObjCompDirect) addCompPts([[x1, y1], ...arcPts], true);
          }
        }
      } else if (op === 3 && curAper) {
        let px, py, pw, ph, totalRot;
        const ox = curAper.ox || 0, oy = curAper.oy || 0;
        if (isIdentityMat && aperRotDeg === 0 && aperScale === 1.0 && !aperMirrorX && !aperMirrorY && ox === 0 && oy === 0) {
          px = roundNum(nx); py = roundNum(ny); pw = curAper.w; ph = curAper.h; totalRot = 0;
        } else {
          const sx = aperMirrorX ? -aperScale : aperScale, sy = aperMirrorY ? -aperScale : aperScale;
          let lx = nx, ly = ny;
          if (ox !== 0 || oy !== 0) {
            if (aperRotDeg === 0) { lx += ox * sx; ly += oy * sy; }
            else {
              const r = (aperRotDeg * Math.PI) / 180, cs = Math.cos(r), sn = Math.sin(r);
              lx += cs * ox * sx - sn * oy * sy;
              ly += sn * ox * sx + cs * oy * sy;
            }
          }
          if (isIdentityMat) {
            px = roundNum(lx); py = roundNum(ly);
          } else {
            px = roundNum(curMat[0] * lx + curMat[2] * ly + curMat[4]);
            py = roundNum(curMat[1] * lx + curMat[3] * ly + curMat[5]);
          }
          const sc = aperScale * matScale;
          pw = sc === 1.0 ? curAper.w : clampAperDim(curAper.w * sc);
          ph = sc === 1.0 ? curAper.h : clampAperDim(curAper.h * sc);
          const rawRot = aperRotDeg + matRot;
          totalRot = rawRot === 0 ? 0 : roundNum(((rawRot % 360) + 360) % 360, 2);
        }
        tracker.addPad(pol, [px, py, curAper.st, pw, ph, totalRot, effDark ? curNetIdx : 0, effDark && curAper.isVia ? 1 : 0], pads);
        nPrims++;
        if (effDark && curObjComp) {
          const cObj = ensureLayerComp(curObjComp);
          if (cObj) {
            applyCompObjAttrs(cObj);
            if (cObj.rot === null && totalRot !== 0) cObj.rot = totalRot;
            if (/^ComponentMain\b/i.test(curAper.aperFunc || '')) { cObj.hasCentroid = true; cObj.cx = px; cObj.cy = py; }
            else if (!curObjPin && !Number.isFinite(cObj.firstFlashX)) { cObj.firstFlashX = px; cObj.firstFlashY = py; }
            cObj.minX = Math.min(cObj.minX, px - pw * 0.5); cObj.maxX = Math.max(cObj.maxX, px + pw * 0.5);
            cObj.minY = Math.min(cObj.minY, py - ph * 0.5); cObj.maxY = Math.max(cObj.maxY, py + ph * 0.5);
            for (let k = 0; k < curNetNames.length; k++) cObj.nets.add(curNetNames[k]);
            if (curObjPin) cObj.pins.set(curObjPin, { pin: curObjPin, x: px, y: py, net: curNetNames[0] || '' });
          }
        }
      }
    }

    curX = nx;
    curY = ny;
    return true;
  };

  const abStack = [];
  let srActive = null;
  const flushSr = () => {
    if (!srActive) return;
    const sr = srActive, saved = saveState();
    srActive = null;
    let sc = 0;
    for (let ix = 0; ix < sr.nx && sc < MAX_SR && nPrims < MAX_PRIMS; ix++) {
      for (let iy = 0; iy < sr.ny && sc < MAX_SR && nPrims < MAX_PRIMS; iy++) {
        sc++; restoreState(saved);
        setCurMat(matMul(curMat, [1, 0, 0, 1, ix * sr.si, iy * sr.sj]));
        inRegion = false; regionPts = [];
        replayTokens(sr.toks);
        if (inRegion) flushRegion();
      }
    }
    restoreState(saved);
  };

  const n = text.length;
  let pos = 0;
  while (pos < n) {
    while (pos < n && text.charCodeAt(pos) <= 32) pos++;
    if (pos >= n) break;
    if (text.charCodeAt(pos) === 37) {
      const end = text.indexOf('%', pos + 1);
      if (end < 0) break;
      const blk = text.slice(pos + 1, end), tr = blk.trim();
      pos = end + 1;
      const c0 = tr.charCodeAt(0);
      if (c0 === 65 || c0 === 97) { // 'A' / 'a'
        const c1 = tr.charCodeAt(1);
        if (c1 === 66 || c1 === 98) { // 'AB'
          const abO = tr.match(/^ABD(\d+)\*?$/i);
          if (abO) {
            if (abStack.length < MAX_AB_DEPTH) abStack.push({ d: parseInt(abO[1], 10), t: [], v: /^ViaPad\b/i.test(aperAttrs.get('.AperFunction') || '') });
            continue;
          }
          if (/^AB\*?$/i.test(tr)) {
            if (abStack.length) { const f = abStack.pop(); apertures.set(f.d, { isBlock: true, tokens: f.t, isVia: f.v }); }
            continue;
          }
        }
      }
      if (abStack.length) { abStack[abStack.length - 1].t.push({ k: 0, v: blk }); continue; }
      if ((c0 === 83 || c0 === 115) && (tr.charCodeAt(1) === 82 || tr.charCodeAt(1) === 114)) { // 'SR'
        if (srActive) flushSr();
        const xm = tr.match(/X(\d+)/i), ym = tr.match(/Y(\d+)/i), im = tr.match(/I([+-]?[\d.]+)/i), jm = tr.match(/J([+-]?[\d.]+)/i);
        if (xm || ym || im || jm) {
          const si = (im ? parseFloat(im[1]) : 0) * scale, sj = (jm ? parseFloat(jm[1]) : 0) * scale;
          srActive = { nx: Math.min(Math.max(1, xm ? parseInt(xm[1], 10) : 1), MAX_SR), ny: Math.min(Math.max(1, ym ? parseInt(ym[1], 10) : 1), MAX_SR), si: Number.isFinite(si) ? si : 0, sj: Number.isFinite(sj) ? sj : 0, toks: [] };
        }
        continue;
      }
      if (srActive) { srActive.toks.push({ k: 0, v: blk }); continue; }
      handleExtended(blk);
      continue;
    }
    const star = text.indexOf('*', pos);
    if (star < 0) break;
    const cmd = text.slice(pos, star).trim();
    pos = star + 1;
    if (!cmd) continue;
    if (abStack.length) { abStack[abStack.length - 1].t.push({ k: 1, v: cmd }); continue; }
    if (srActive) {
      if (cmd === 'M02' || cmd === 'M00') { flushSr(); break; }
      srActive.toks.push({ k: 1, v: cmd });
      continue;
    }
    if (handleCmd(cmd) === false) break;
  }

  if (srActive) flushSr();
  if (inRegion) flushRegion();

  const polaritySteps = tracker.finish();
  const out = {
    tfFunc: fileAttrs.get('.FileFunction') || '',
    fileAttrs,
    compMap: layerComps,
    polarity: layerPolarity,
    pads,
    lines: segs,
    arcs,
    polys,
    profileRaw,
  };
  if (polaritySteps) out.polarity_steps = polaritySteps;
  return out;
}

function splitCsvLineSimple(ln, delim = ',') {
  const out = [];
  let cur = '';
  let inQ = false;
  for (let i = 0; i < ln.length; i++) {
    const ch = ln[i];
    if (ch === '"') {
      if (inQ && ln[i + 1] === '"') { cur += '"'; i++; }
      else inQ = !inQ;
    } else if (ch === delim && !inQ) {
      out.push(cur.trim());
      cur = '';
    } else {
      cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

function looksLikePnp(text, fileName = '') {
  const low = String(fileName || '').toLowerCase();
  if (/\.(pos|cpl|xy)$/i.test(low)) return true;
  if (/\.csv$/i.test(low)) {
    const sample = String(text || '').replace(/^\uFEFF/, '').slice(0, 4096);
    const lines = sample.split(/\r?\n/).slice(0, 15);
    for (const raw of lines) {
      const ln = raw.trim();
      if (!ln || ln.startsWith('#')) continue;
      const delim = ln.includes(',') ? ',' : (ln.includes(';') ? ';' : null);
      if (!delim) continue;
      const hdr = splitCsvLineSimple(ln, delim).map((h) => h.toLowerCase().replace(/\([^)]*\)/g, '').replace(/[^a-z0-9]/g, ''));
      const hasRef = hdr.some((h) => h === 'ref' || h === 'designator' || h === 'refdes' || h === 'reference');
      const hasX = hdr.some((h) => /^(posx|midx|centerx|x)(?:mm|mil|in|inch|um)?$/.test(h));
      const hasY = hdr.some((h) => /^(posy|midy|centery|y)(?:mm|mil|in|inch|um)?$/.test(h));
      if (hasRef && hasX && hasY) return true;
      break;
    }
    return false;
  }
  return /###\s*Footprint positions/i.test(String(text || '').slice(0, 300));
}

async function readFileHeadText(file, maxBytes = 8192) {
  if (!file) return '';
  try {
    const headBuf = typeof file.slice === 'function'
      ? await file.slice(0, maxBytes).arrayBuffer()
      : await file.arrayBuffer();
    return new TextDecoder('utf-8').decode(new Uint8Array(headBuf, 0, Math.min(headBuf.byteLength, maxBytes)));
  } catch (_) {
    try {
      const txt = typeof file.text === 'function' ? await file.text() : '';
      return txt.slice(0, maxBytes);
    } catch (_e) {
      return '';
    }
  }
}

async function isPnpFile(file) {
  if (!file || !file.name) return false;
  if (/\.(pos|cpl|xy)$/i.test(file.name)) return true;
  if (/\.csv$/i.test(file.name)) {
    const head = await readFileHeadText(file, 4096);
    return looksLikePnp(head, file.name);
  }
  return false;
}

async function isBomCsvFile(file) {
  if (!file || !/\.(csv|tsv)$/i.test(String(file.name || ''))) return false;
  const head = await readFileHeadText(file, 8192);
  if (!head) return false;
  if (looksLikePnp(head, file.name)) return false;
  const delim = detectBomDelimiter(head, file.name);
  const rows = parseDelimitedRows(head, delim, 25);
  return findBomHeaderSpec(rows) !== null;
}

function looksLikeIpcD356(text, fileName = '') {
  const low = String(fileName || '').toLowerCase();
  if (/\.(d356|356|ipc)$/i.test(low)) return true;
  const head = text.slice(0, 2000);
  return /^P\s+VER\s+IPC-D-356/im.test(head) || (/^P\s+UNITS\s+CUST/im.test(head) && /^(?:317|327)/m.test(head));
}

function parsePnpText(rawText) {
  const text = String(rawText || '').replace(/^\uFEFF/, '');
  const lines = text.split(/\r?\n/);
  let unitScale = 1.0; // mm
  for (const raw of lines.slice(0, 20)) {
    if (/Unit\s*=\s*in/i.test(raw)) { unitScale = INCH_TO_MM; break; }
    if (/Unit\s*=\s*mm/i.test(raw)) { unitScale = 1.0; break; }
  }

  const items = [];
  let csvCols = null;

  const parseCsvRow = (ln) => {
    const out = [];
    let cur = '';
    let inQ = false;
    for (let i = 0; i < ln.length; i++) {
      const ch = ln[i];
      if (ch === '"') {
        if (inQ && ln[i + 1] === '"') { cur += '"'; i++; }
        else inQ = !inQ;
      } else if (ch === ',' && !inQ) {
        out.push(cur.trim());
        cur = '';
      } else {
        cur += ch;
      }
    }
    out.push(cur.trim());
    return out;
  };

  const parseNumUnit = (s, colScale = null) => {
    const str = String(s || '').trim();
    const fallbackScale = colScale !== null && colScale !== undefined ? colScale : unitScale;
    const m = str.match(/^([+-]?\d*\.?\d+)(mm|mil|mils|in|inch|inches)?$/i);
    if (!m) return parseFloat(str) * fallbackScale;
    const v = parseFloat(m[1]);
    const u = (m[2] || '').toLowerCase();
    if (u === 'in' || u === 'inch' || u === 'inches') return v * INCH_TO_MM;
    if (u === 'mil' || u === 'mils') return v * 0.0254;
    if (u === 'mm') return v;
    return v * fallbackScale;
  };

  const normalizePnpHeader = (rawHdr) => {
    const str = String(rawHdr || '').trim();
    let sc = null, st = str;
    const um = str.match(/(?:\(|\[|\s)\s*(mm|mils?|in(?:ch(?:es)?)?)\s*(?:\)|\])?\s*$/i);
    if (um) {
      const u = um[1].toLowerCase();
      sc = u === 'mm' ? 1.0 : u.startsWith('mil') ? 0.0254 : INCH_TO_MM;
      st = str.slice(0, um.index).trim();
    }
    return { key: st.toLowerCase().replace(/[^a-z0-9]/g, ''), scale: sc };
  };

  for (const raw of lines) {
    const ln = raw.trim();
    if (!ln || ln.startsWith('##')) continue;
    if (ln.startsWith('#')) {
      // KiCad .pos header comment line — skip
      continue;
    }
    // CSV detection on first non-comment line
    if (!csvCols && ln.includes(',')) {
      const parsedHdrs = parseCsvRow(ln).map(normalizePnpHeader);
      const hdr = parsedHdrs.map((h) => h.key);
      const refIdx = hdr.findIndex((h) => h === 'ref' || h === 'designator' || h === 'refdes' || h === 'reference');
      const xIdx = hdr.findIndex((h) => h === 'posx' || h === 'midx' || h === 'centerx' || h === 'x');
      const yIdx = hdr.findIndex((h) => h === 'posy' || h === 'midy' || h === 'centery' || h === 'y');
      if (refIdx >= 0 && xIdx >= 0 && yIdx >= 0) {
        csvCols = {
          ref: refIdx,
          val: hdr.findIndex((h) => h === 'val' || h === 'value' || h === 'comment'),
          pkg: hdr.findIndex((h) => h === 'package' || h === 'footprint' || h === 'pkg'),
          x: xIdx,
          y: yIdx,
          xScale: parsedHdrs[xIdx].scale,
          yScale: parsedHdrs[yIdx].scale,
          rot: hdr.findIndex((h) => h === 'rot' || h === 'rotation'),
          side: hdr.findIndex((h) => h === 'side' || h === 'layer'),
        };
        continue;
      }
    }

    if (csvCols) {
      const cols = parseCsvRow(ln);
      const refdes = cols[csvCols.ref] || '';
      if (!refdes || isUnsafeKey(refdes)) continue;
      const x = parseNumUnit(cols[csvCols.x], csvCols.xScale);
      const y = parseNumUnit(cols[csvCols.y], csvCols.yScale);
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      const rot = csvCols.rot >= 0 ? (parseFloat(cols[csvCols.rot]) || 0) : 0;
      const rawSide = csvCols.side >= 0 ? String(cols[csvCols.side] || '').toLowerCase() : 'top';
      const side = rawSide.startsWith('b') ? 'bot' : 'top';
      items.push({
        refdes,
        val: csvCols.val >= 0 ? (cols[csvCols.val] || '') : '',
        pkg: csvCols.pkg >= 0 ? (cols[csvCols.pkg] || '') : '',
        x: roundNum(x),
        y: roundNum(y),
        rot: roundNum(rot, 2),
        side,
      });
    } else {
      // Whitespace-separated KiCad .pos format: Ref Val Package PosX PosY Rot Side
      const toks = tokenizeQuotedLine(ln);
      if (toks.length >= 7) {
        const sideTok = toks[toks.length - 1].toLowerCase();
        const rot = parseFloat(toks[toks.length - 2]);
        const y = parseFloat(toks[toks.length - 3]) * unitScale;
        const x = parseFloat(toks[toks.length - 4]) * unitScale;
        const refdes = toks[0];
        if (!refdes || isUnsafeKey(refdes) || !Number.isFinite(x) || !Number.isFinite(y)) continue;
        const pkg = toks[toks.length - 5] || '';
        const val = toks.slice(1, toks.length - 5).join(' ');
        items.push({
          refdes,
          val,
          pkg,
          x: roundNum(x),
          y: roundNum(y),
          rot: Number.isFinite(rot) ? roundNum(rot, 2) : 0,
          side: sideTok.startsWith('b') ? 'bot' : 'top',
        });
      }
    }
  }
  return items;
}

function parseIpcD356Text(rawText) {
  const text = String(rawText || '').replace(/^\uFEFF/, '');
  const lines = text.split(/\r?\n/);
  let coordScale = 0.00254; // CUST 0 = 0.0001 inch = 0.00254 mm
  const nnameMap = new Map();
  const ipc356Pads = [];
  const partsMap = Object.create(null);
  const pinIndexMap = new Map();
  const netConnMap = new Map();

  for (const raw of lines) {
    if (!raw || raw.length < 3) continue;
    if (raw.startsWith('999')) break;
    if (/^P\s/.test(raw)) {
      const mUnits = raw.match(/^P\s+UNITS\s+CUST\s*(\d)?/i);
      if (mUnits) {
        const code = mUnits[1] || '0';
        if (code === '1') coordScale = 0.001; // 0.001 mm
        else if (code === '2') coordScale = 0.000254; // 0.00001 in
        else coordScale = 0.00254; // 0.0001 in
        continue;
      }
      if (/^P\s+UNITS\s+MM/i.test(raw)) { coordScale = 0.001; continue; }
      if (/^P\s+UNITS\s+IN/i.test(raw)) { coordScale = 0.00254; continue; }
      const mAlias = raw.match(/^P\s+(NNAME\S+)\s+(.+)$/i);
      if (mAlias) {
        const aliasKey = mAlias[1].trim();
        const aliasVal = mAlias[2].trim();
        nnameMap.set(aliasKey, aliasVal);
        nnameMap.set(aliasKey.toUpperCase(), aliasVal);
      }
      continue;
    }

    const rec = raw.slice(0, 3);
    if (rec !== '317' && rec !== '327' && rec !== '367') continue;

    const rawNet = raw.slice(3, 17).trim();
    let netName = nnameMap.get(rawNet) || nnameMap.get(rawNet.toUpperCase()) || rawNet;
    if (!netName || netName === 'N/C' || netName === 'NC') netName = '';

    const rawRef = raw.slice(20, 26).trim();
    const rawPin = raw.slice(27, 31).trim();
    const isVia = rawRef.toUpperCase() === 'VIA' || (!rawPin && rec === '317');

    // Parse access code, X/Y coords, pad W/H, rotation from col 31 onward
    const tail = raw.slice(31);
    const mAcc = tail.match(/A(\d\d)/);
    const access = mAcc ? parseInt(mAcc[1], 10) : (rec === '317' ? 0 : 1);
    const mCoord = tail.match(/X([+-]?\d{5,7})Y([+-]?\d{5,7})/);
    if (!mCoord) continue;
    const x = roundNum(parseInt(mCoord[1], 10) * coordScale);
    const y = roundNum(parseInt(mCoord[2], 10) * coordScale);

    // Optional pad size after the coordinate match
    const afterCoord = tail.slice(mCoord.index + mCoord[0].length);
    const mSize = afterCoord.match(/X(\d{4})Y(\d{4})/);
    const w = mSize ? roundNum(parseInt(mSize[1], 10) * coordScale) : 0;
    const h = mSize ? roundNum(parseInt(mSize[2], 10) * coordScale) : 0;
    const mRot = afterCoord.match(/R(\d{3})/);
    const rot = mRot ? parseInt(mRot[1], 10) : 0;

    ipc356Pads.push({
      rec,
      net: netName,
      refdes: isVia ? 'VIA' : rawRef,
      pin: rawPin,
      isVia,
      access,
      x,
      y,
      w,
      h,
      rot,
    });

    if (!isVia && rawRef && !isUnsafeKey(rawRef) && rec !== '367') {
      addNetlistPin(partsMap, pinIndexMap, netConnMap, rawRef, rawPin, netName, '');
    }
  }

  const res = finalizeNetlistMaps(partsMap, netConnMap, 'ipcd356');
  res.ipc356Pads = ipc356Pads;
  return res;
}

function pointInPoly2D(px, py, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = pts[i][0], yi = pts[i][1];
    const xj = pts[j][0], yj = pts[j][1];
    const intersect = (yi > py) !== (yj > py) && px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-12) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function pointToSegDistSq(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;
  if (lenSq < 1e-12) return (px - x1) * (px - x1) + (py - y1) * (py - y1);
  let t = ((px - x1) * dx + (py - y1) * dy) / lenSq;
  if (t < 0) t = 0;
  else if (t > 1) t = 1;
  const nx = x1 + t * dx;
  const ny = y1 + t * dy;
  return (px - nx) * (px - nx) + (py - ny) * (py - ny);
}

function buildPolyYSlabs(pts, minY, maxY, maxSlabs, slabCounts, slabOffsets, slabCursor) {
  const vLen = pts.length;
  let edgeCount = 0;
  for (let i = 0, j = vLen - 1; i < vLen; j = i++) {
    if (pts[i][1] !== pts[j][1]) edgeCount++;
  }
  if (edgeCount === 0) return null;

  const eXi = new Float64Array(edgeCount);
  const eYi = new Float64Array(edgeCount);
  const eYj = new Float64Array(edgeCount);
  const eInvSlope = new Float64Array(edgeCount);
  let ei = 0;
  for (let i = 0, j = vLen - 1; i < vLen; j = i++) {
    const yi = pts[i][1];
    const yj = pts[j][1];
    if (yi === yj) continue;
    const xi = pts[i][0];
    const xj = pts[j][0];
    eXi[ei] = xi;
    eYi[ei] = yi;
    eYj[ei] = yj;
    eInvSlope[ei] = (xj - xi) / (yj - yi + 1e-12);
    ei++;
  }

  const numSlabs = edgeCount <= 8 ? 1 : Math.min(maxSlabs, Math.max(1, edgeCount >> 1));
  const slabInvH = numSlabs / (maxY - minY);
  let slabEdgeIds;
  if (numSlabs === 1) {
    slabOffsets[0] = 0;
    slabOffsets[1] = edgeCount;
    slabEdgeIds = new Int32Array(edgeCount);
    for (let e = 0; e < edgeCount; e++) slabEdgeIds[e] = e;
  } else {
    slabCounts.fill(0, 0, numSlabs);
    for (let e = 0; e < edgeCount; e++) {
      const yi = eYi[e];
      const yj = eYj[e];
      const eMinY = yi < yj ? yi : yj;
      const eMaxY = yi > yj ? yi : yj;
      let s0 = Math.floor((eMinY - minY) * slabInvH);
      let s1 = Math.floor((eMaxY - minY) * slabInvH);
      if (s0 < 0) s0 = 0; else if (s0 >= numSlabs) s0 = numSlabs - 1;
      if (s1 < 0) s1 = 0; else if (s1 >= numSlabs) s1 = numSlabs - 1;
      for (let s = s0; s <= s1; s++) slabCounts[s]++;
    }
    slabOffsets[0] = 0;
    for (let s = 0; s < numSlabs; s++) {
      slabOffsets[s + 1] = slabOffsets[s] + slabCounts[s];
      slabCursor[s] = slabOffsets[s];
    }
    slabEdgeIds = new Int32Array(slabOffsets[numSlabs]);
    for (let e = 0; e < edgeCount; e++) {
      const yi = eYi[e];
      const yj = eYj[e];
      const eMinY = yi < yj ? yi : yj;
      const eMaxY = yi > yj ? yi : yj;
      let s0 = Math.floor((eMinY - minY) * slabInvH);
      let s1 = Math.floor((eMaxY - minY) * slabInvH);
      if (s0 < 0) s0 = 0; else if (s0 >= numSlabs) s0 = numSlabs - 1;
      if (s1 < 0) s1 = 0; else if (s1 >= numSlabs) s1 = numSlabs - 1;
      for (let s = s0; s <= s1; s++) slabEdgeIds[slabCursor[s]++] = e;
    }
  }
  return { eXi, eYi, eYj, eInvSlope, slabEdgeIds, numSlabs, slabInvH };
}

function pointInPolyYSlabs(lx, ly, minY, slabInvH, numSlabs, slabOffsets, slabEdgeIds, eXi, eYi, eYj, eInvSlope) {
  let si = numSlabs === 1 ? 0 : Math.floor((ly - minY) * slabInvH);
  if (si < 0) si = 0; else if (si >= numSlabs) si = numSlabs - 1;
  const sStart = slabOffsets[si];
  const sEnd = slabOffsets[si + 1];
  let inside = false;
  for (let k = sStart; k < sEnd; k++) {
    const e = slabEdgeIds[k];
    const yi = eYi[e];
    const yj = eYj[e];
    if ((yi > ly) !== (yj > ly) && lx < eInvSlope[e] * (ly - yi) + eXi[e]) {
      inside = !inside;
    }
  }
  return inside;
}

function pointInPad2D(x, y, pad) {
  const px = pad[0], py = pad[1], st = pad[2], w = pad[3], h = pad[4], rotDeg = pad[5] || 0;
  let dx = x - px;
  let dy = y - py;
  const maxR = Math.max(w, h) * 0.5;
  if (dx < -maxR || dx > maxR || dy < -maxR || dy > maxR) return false;
  if (rotDeg) {
    const rad = (rotDeg * Math.PI) / 180;
    const c = Math.cos(rad), s = Math.sin(rad);
    const rx = dx * c - dy * s;
    const ry = dx * s + dy * c;
    dx = rx;
    dy = ry;
  }
  const hw = w * 0.5;
  const hh = h * 0.5;
  if (st === 0) {
    return dx * dx + dy * dy <= hw * hw;
  }
  if (st === 1) {
    return Math.abs(dx) <= hw && Math.abs(dy) <= hh;
  }
  if (st === 3) {
    const r2 = dx * dx + dy * dy;
    return r2 <= hw * hw && r2 >= hh * hh;
  }
  // st === 2: oblong / stadium
  if (w >= h) {
    const halfSeg = (w - h) * 0.5;
    const clx = Math.max(-halfSeg, Math.min(halfSeg, dx));
    const ex = dx - clx;
    return ex * ex + dy * dy <= hh * hh;
  }
  const halfSeg = (h - w) * 0.5;
  const cly = Math.max(-halfSeg, Math.min(halfSeg, dy));
  const ey = dy - cly;
  return dx * dx + ey * ey <= hw * hw;
}

function pointNearArc2D(x, y, arc) {
  const xs = arc[0], ys = arc[1], xe = arc[2], ye = arc[3], xc = arc[4], yc = arc[5], cw = arc[6], w = arc[7];
  const hw = (w || 0.1) * 0.5;
  const r = Math.hypot(xs - xc, ys - yc);
  const d = Math.hypot(x - xc, y - yc);
  if (Math.abs(d - r) > hw) return false;
  if (Math.hypot(xs - xe, ys - ye) < 1e-6) return true; // full circle
  const twoPi = Math.PI * 2;
  const norm = (a) => ((a % twoPi) + twoPi) % twoPi;
  const sa = norm(Math.atan2(ys - yc, xs - xc));
  const ea = norm(Math.atan2(ye - yc, xe - xc));
  const pa = norm(Math.atan2(y - yc, x - xc));
  const inSweep = cw
    ? (sa >= ea ? (pa <= sa && pa >= ea) : (pa <= sa || pa >= ea))
    : (ea >= sa ? (pa >= sa && pa <= ea) : (pa >= sa || pa <= ea));
  if (inSweep) return true;
  const d1Sq = (x - xs) * (x - xs) + (y - ys) * (y - ys);
  const d2Sq = (x - xe) * (x - xe) + (y - ye) * (y - ye);
  return d1Sq <= hw * hw || d2Sq <= hw * hw;
}

function pointInPolyContours2D(x, y, contours) {
  let inside = false;
  for (let ci = 0; ci < contours.length; ci++) {
    const c = contours[ci];
    if (!c.pts || c.pts.length < 3) continue;
    if (pointInPoly2D(x, y, c.pts)) {
      inside = c.i === 1 ? !inside : false;
    }
  }
  return inside;
}

function buildClearStepCache(step) {
  const polys = [];
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  const expand = (x0, y0, x1, y1) => {
    if (x0 < minX) minX = x0;
    if (y0 < minY) minY = y0;
    if (x1 > maxX) maxX = x1;
    if (y1 > maxY) maxY = y1;
  };
  for (let i = 0; i < (step.polys ? step.polys.length : 0); i++) {
    const poly = step.polys[i];
    if (!poly.c || !poly.c.length) continue;
    let px0 = Infinity, py0 = Infinity, px1 = -Infinity, py1 = -Infinity;
    for (let ci = 0; ci < poly.c.length; ci++) {
      const pts = poly.c[ci].pts;
      if (!pts) continue;
      for (let k = 0; k < pts.length; k++) {
        const vx = pts[k][0], vy = pts[k][1];
        if (vx < px0) px0 = vx;
        if (vx > px1) px1 = vx;
        if (vy < py0) py0 = vy;
        if (vy > py1) py1 = vy;
      }
    }
    if (px1 >= px0 && py1 >= py0) {
      polys.push({ c: poly.c, minX: px0, minY: py0, maxX: px1, maxY: py1 });
      expand(px0, py0, px1, py1);
    }
  }
  for (let i = 0; i < (step.pads ? step.pads.length : 0); i++) {
    const p = step.pads[i];
    const r = Math.max(p[3], p[4]) * 0.5;
    expand(p[0] - r, p[1] - r, p[0] + r, p[1] + r);
  }
  for (let i = 0; i < (step.lines ? step.lines.length : 0); i++) {
    const s = step.lines[i];
    const hw = (s[4] || 0.1) * 0.5;
    expand(Math.min(s[0], s[2]) - hw, Math.min(s[1], s[3]) - hw, Math.max(s[0], s[2]) + hw, Math.max(s[1], s[3]) + hw);
  }
  for (let i = 0; i < (step.arcs ? step.arcs.length : 0); i++) {
    const a = step.arcs[i];
    const r = Math.hypot(a[0] - a[4], a[1] - a[5]) + (a[7] || 0.1) * 0.5;
    expand(a[4] - r, a[5] - r, a[4] + r, a[5] + r);
  }
  return { step, polys, minX, minY, maxX, maxY };
}

function pointHitsClearStepCache(x, y, cache) {
  if (x < cache.minX || x > cache.maxX || y < cache.minY || y > cache.maxY) return false;
  const polys = cache.polys;
  for (let i = 0; i < polys.length; i++) {
    const p = polys[i];
    if (x < p.minX || x > p.maxX || y < p.minY || y > p.maxY) continue;
    if (pointInPolyContours2D(x, y, p.c)) return true;
  }
  const pads = cache.step.pads;
  if (pads) {
    for (let i = 0; i < pads.length; i++) {
      if (pointInPad2D(x, y, pads[i])) return true;
    }
  }
  const lines = cache.step.lines;
  if (lines) {
    for (let i = 0; i < lines.length; i++) {
      const s = lines[i];
      const hw = (s[4] || 0.1) * 0.5;
      if (pointToSegDistSq(x, y, s[0], s[1], s[2], s[3]) <= hw * hw) return true;
    }
  }
  const arcs = cache.step.arcs;
  if (arcs) {
    for (let i = 0; i < arcs.length; i++) {
      if (pointNearArc2D(x, y, arcs[i])) return true;
    }
  }
  return false;
}

function assignLayerPolygonNets(lyr) {
  if (!lyr.polys || !lyr.polys.length) return;
  let hasUnlabeledPoly = false;
  for (let i = 0; i < lyr.polys.length; i++) {
    if (!(lyr.polys[i].n > 0)) { hasUnlabeledPoly = true; break; }
  }
  if (!hasUnlabeledPoly) return;

  // Map dark polygons to their step index and precompute clear step caches if polarity_steps exist
  let polyStepIdxMap = null;
  let clearCaches = null;
  if (Array.isArray(lyr.polarity_steps) && lyr.polarity_steps.length > 0) {
    polyStepIdxMap = new Map();
    clearCaches = [];
    let darkPolyCursor = 0;
    for (let si = 0; si < lyr.polarity_steps.length; si++) {
      const step = lyr.polarity_steps[si];
      if (step.polarity === 'N') {
        const cache = buildClearStepCache(step);
        if (cache.maxX >= cache.minX) clearCaches.push({ stepIdx: si, cache });
      } else if (step.polys) {
        for (let pi = 0; pi < step.polys.length; pi++) {
          polyStepIdxMap.set(step.polys[pi], si);
          if (darkPolyCursor < lyr.polys.length) {
            polyStepIdxMap.set(lyr.polys[darkPolyCursor], si);
          }
          darkPolyCursor++;
        }
      }
    }
    if (!clearCaches.length) clearCaches = null;
  }

  const ptX = [];
  const ptY = [];
  const ptNet = [];
  let ptsMinX = Infinity, ptsMinY = Infinity, ptsMaxX = -Infinity, ptsMaxY = -Infinity;
  for (let i = 0; i < lyr.pads.length; i++) {
    const p = lyr.pads[i];
    if (p[6] > 0) {
      const x = p[0], y = p[1];
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      ptX.push(x); ptY.push(y); ptNet.push(p[6]);
      if (x < ptsMinX) ptsMinX = x;
      if (x > ptsMaxX) ptsMaxX = x;
      if (y < ptsMinY) ptsMinY = y;
      if (y > ptsMaxY) ptsMaxY = y;
    }
  }
  for (let i = 0; i < lyr.lines.length; i++) {
    const s = lyr.lines[i];
    if (s[5] > 0) {
      const x = (s[0] + s[2]) * 0.5, y = (s[1] + s[3]) * 0.5;
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      ptX.push(x); ptY.push(y); ptNet.push(s[5]);
      if (x < ptsMinX) ptsMinX = x;
      if (x > ptsMaxX) ptsMaxX = x;
      if (y < ptsMinY) ptsMinY = y;
      if (y > ptsMaxY) ptsMaxY = y;
    }
  }

  const ptCount = ptX.length;
  if (ptCount === 0) return;

  const MAX_GRID_DIM = 128;
  const spanX = ptsMaxX - ptsMinX;
  const spanY = ptsMaxY - ptsMinY;
  const targetCells = Math.max(1, ptCount / 8);
  let cols = 1;
  let rows = 1;
  if (spanX > 0 && spanY > 0) {
    const rawAspect = spanX / spanY;
    const aspect = rawAspect > 8 ? 8 : (rawAspect < 0.125 ? 0.125 : rawAspect);
    cols = Math.min(MAX_GRID_DIM, Math.max(1, Math.ceil(Math.sqrt(targetCells * aspect))));
    rows = Math.min(MAX_GRID_DIM, Math.max(1, Math.ceil(Math.sqrt(targetCells / aspect))));
  } else if (spanX > 0) {
    cols = Math.min(MAX_GRID_DIM, Math.max(1, Math.ceil(Math.sqrt(targetCells))));
  } else if (spanY > 0) {
    rows = Math.min(MAX_GRID_DIM, Math.max(1, Math.ceil(Math.sqrt(targetCells))));
  }

  const invCellW = spanX > 0 ? cols / spanX : 0;
  const invCellH = spanY > 0 ? rows / spanY : 0;
  const numCells = cols * rows;
  const cellCounts = new Int32Array(numCells);
  const ptCell = new Int32Array(ptCount);

  for (let k = 0; k < ptCount; k++) {
    let cx = invCellW > 0 ? Math.floor((ptX[k] - ptsMinX) * invCellW) : 0;
    if (cx < 0) cx = 0; else if (cx >= cols) cx = cols - 1;
    let cy = invCellH > 0 ? Math.floor((ptY[k] - ptsMinY) * invCellH) : 0;
    if (cy < 0) cy = 0; else if (cy >= rows) cy = rows - 1;
    const cellIdx = cy * cols + cx;
    ptCell[k] = cellIdx;
    cellCounts[cellIdx]++;
  }

  const cellOffsets = new Int32Array(numCells + 1);
  for (let c = 0; c < numCells; c++) {
    cellOffsets[c + 1] = cellOffsets[c] + cellCounts[c];
  }
  const cellCursor = new Int32Array(cellOffsets.subarray(0, numCells));
  const gridX = new Float64Array(ptCount);
  const gridY = new Float64Array(ptCount);
  const gridNet = new Int32Array(ptCount);
  const gridOrigIdx = new Int32Array(ptCount);

  for (let k = 0; k < ptCount; k++) {
    const dst = cellCursor[ptCell[k]]++;
    gridX[dst] = ptX[k];
    gridY[dst] = ptY[k];
    gridNet[dst] = ptNet[k];
    gridOrigIdx[dst] = k;
  }

  const MAX_Y_SLABS = 64;
  const slabCounts = new Int32Array(MAX_Y_SLABS);
  const slabOffsets = new Int32Array(MAX_Y_SLABS + 1);
  const slabCursor = new Int32Array(MAX_Y_SLABS);
  const netVotes = new Map();

  for (let pi = 0; pi < lyr.polys.length; pi++) {
    const poly = lyr.polys[pi];
    if (poly.n > 0) continue;
    const outer = poly.c && poly.c.find((c) => c.i === 1 && c.pts && c.pts.length >= 3);
    if (!outer) continue;
    const pts = outer.pts;
    const vLen = pts.length;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (let i = 0; i < vLen; i++) {
      const px = pts[i][0], py = pts[i][1];
      if (px < minX) minX = px;
      if (px > maxX) maxX = px;
      if (py < minY) minY = py;
      if (py > maxY) maxY = py;
    }
    if (!(maxY > minY) || !(maxX > minX)) continue;
    if (maxX < ptsMinX || minX > ptsMaxX || maxY < ptsMinY || minY > ptsMaxY) continue;

    // Collect hole contours (c.i === 0) with bboxes if present;
    // also note if a later island contour (c.i === 1) could re-enter a hole.
    let holes = null;
    let hasNestedIsland = false;
    if (poly.c.length > 1) {
      let seenHole = false;
      for (let ci = 0; ci < poly.c.length; ci++) {
        const hc = poly.c[ci];
        if (!hc.pts || hc.pts.length < 3) continue;
        if (hc.i === 1) {
          if (seenHole) hasNestedIsland = true;
          continue;
        }
        if (hc.i !== 0) continue;
        seenHole = true;
        let hMinX = Infinity, hMinY = Infinity, hMaxX = -Infinity, hMaxY = -Infinity;
        for (let hi = 0; hi < hc.pts.length; hi++) {
          const hx = hc.pts[hi][0], hy = hc.pts[hi][1];
          if (hx < hMinX) hMinX = hx;
          if (hx > hMaxX) hMaxX = hx;
          if (hy < hMinY) hMinY = hy;
          if (hy > hMaxY) hMaxY = hy;
        }
        if (hMaxX > hMinX && hMaxY > hMinY) {
          if (!holes) holes = [];
          holes.push({ pts: hc.pts, minX: hMinX, minY: hMinY, maxX: hMaxX, maxY: hMaxY });
        }
      }
    }

    // Collect later clear steps overlapping this polygon's bbox
    let laterClearCaches = null;
    if (clearCaches) {
      const polyStepIdx = polyStepIdxMap.has(poly) ? polyStepIdxMap.get(poly) : -1;
      for (let ci = 0; ci < clearCaches.length; ci++) {
        const cc = clearCaches[ci];
        if (cc.stepIdx <= polyStepIdx) continue;
        if (cc.cache.maxX < minX || cc.cache.minX > maxX || cc.cache.maxY < minY || cc.cache.minY > maxY) continue;
        if (!laterClearCaches) laterClearCaches = [];
        laterClearCaches.push(cc.cache);
      }
    }

    let gx0 = invCellW > 0 ? Math.floor((minX - ptsMinX) * invCellW) : 0;
    let gx1 = invCellW > 0 ? Math.floor((maxX - ptsMinX) * invCellW) : 0;
    if (gx0 < 0) gx0 = 0; else if (gx0 >= cols) gx0 = cols - 1;
    if (gx1 < 0) gx1 = 0; else if (gx1 >= cols) gx1 = cols - 1;

    let gy0 = invCellH > 0 ? Math.floor((minY - ptsMinY) * invCellH) : 0;
    let gy1 = invCellH > 0 ? Math.floor((maxY - ptsMinY) * invCellH) : 0;
    if (gy0 < 0) gy0 = 0; else if (gy0 >= rows) gy0 = rows - 1;
    if (gy1 < 0) gy1 = 0; else if (gy1 >= rows) gy1 = rows - 1;

    // Lazily build Y-slab edge index on first candidate point inside polygon bbox
    let slabData = null;
    let slabsBuilt = false;
    netVotes.clear();

    for (let cy = gy0; cy <= gy1; cy++) {
      const rowOffset = cy * cols;
      for (let cx = gx0; cx <= gx1; cx++) {
        const cellIdx = rowOffset + cx;
        const start = cellOffsets[cellIdx];
        const end = cellOffsets[cellIdx + 1];
        for (let idx = start; idx < end; idx++) {
          const lx = gridX[idx];
          const ly = gridY[idx];
          if (lx < minX || lx > maxX || ly < minY || ly > maxY) continue;

          if (!slabsBuilt) {
            slabsBuilt = true;
            slabData = buildPolyYSlabs(pts, minY, maxY, MAX_Y_SLABS, slabCounts, slabOffsets, slabCursor);
          }
          if (!slabData) continue;

          if (pointInPolyYSlabs(
            lx, ly, minY, slabData.slabInvH, slabData.numSlabs,
            slabOffsets, slabData.slabEdgeIds,
            slabData.eXi, slabData.eYi, slabData.eYj, slabData.eInvSlope
          )) {
            if (holes) {
              let inHole = false;
              for (let hi = 0; hi < holes.length; hi++) {
                const h = holes[hi];
                if (lx < h.minX || lx > h.maxX || ly < h.minY || ly > h.maxY) continue;
                if (pointInPoly2D(lx, ly, h.pts)) { inHole = true; break; }
              }
              if (inHole && (!hasNestedIsland || !pointInPolyContours2D(lx, ly, poly.c))) continue;
            }
            if (laterClearCaches) {
              let inClear = false;
              for (let ci = 0; ci < laterClearCaches.length; ci++) {
                if (pointHitsClearStepCache(lx, ly, laterClearCaches[ci])) { inClear = true; break; }
              }
              if (inClear) continue;
            }
            const nIdx = gridNet[idx];
            const origIdx = gridOrigIdx[idx];
            const rec = netVotes.get(nIdx);
            if (rec === undefined) {
              netVotes.set(nIdx, [1, origIdx]);
            } else {
              rec[0]++;
              if (origIdx < rec[1]) rec[1] = origIdx;
            }
          }
        }
      }
    }

    let bestNet = 0;
    let bestCount = 0;
    let bestFirstIdx = Infinity;
    for (const [nIdx, rec] of netVotes.entries()) {
      const cnt = rec[0];
      const firstIdx = rec[1];
      if (cnt > bestCount || (cnt === bestCount && firstIdx < bestFirstIdx)) {
        bestCount = cnt;
        bestNet = nIdx;
        bestFirstIdx = firstIdx;
      }
    }
    if (bestNet > 0) poly.n = bestNet;
  }
}

function propagateCopperLayerNets(copperLayers, drillLayers = []) {
  if (!copperLayers || !copperLayers.length) return;
  const CELL = 2.0; // 2 mm spatial hash cell
  const MAX_COORD_MM = 10000; // ±10 m physical board bound
  const MAX_APER_MM = 500; // 500 mm max pad/trace width
  const MAX_BFS_RADIUS_MM = 64; // bounded BFS neighborhood radius (up to 128 mm diameter)
  const MAX_CELLS_PER_ITEM = 4096;
  const MAX_GRID_CELLS = 200000;
  const MAX_GRID_ENTRIES = 1000000;
  const MAX_BFS_QUERY_CELLS = 4096;
  const MAX_CELL_INDEX = Math.ceil(MAX_COORD_MM / CELL);
  const cellKey = (cx, cy) => `${cx},${cy}`;

  let warned = false;
  const warnOnce = (reason) => {
    if (!warned && typeof console !== 'undefined' && console.warn) {
      warned = true;
      console.warn('[xprobe] Gerber spatial grid limit reached:', reason);
    }
  };
  const isValidCoord = (v) => Number.isFinite(v) && Math.abs(v) <= MAX_COORD_MM;
  const clampCoord = (v) => Math.min(Math.max(v, -MAX_COORD_MM), MAX_COORD_MM);
  const clampDim = (v) => (Number.isFinite(v) ? Math.min(Math.max(Math.abs(v), 0), MAX_APER_MM) : 0);

  const gridEntries = new WeakMap();
  const addToGrid = (grid, minX, minY, maxX, maxY, idx) => {
    if (!Number.isFinite(minX) || !Number.isFinite(minY) || !Number.isFinite(maxX) || !Number.isFinite(maxY)) {
      warnOnce('non-finite primitive bounds');
      return;
    }
    if (maxX < -MAX_COORD_MM || minX > MAX_COORD_MM || maxY < -MAX_COORD_MM || minY > MAX_COORD_MM) {
      warnOnce('out-of-range primitive bounds');
      return;
    }
    const cMinX = clampCoord(Math.min(minX, maxX));
    const cMaxX = clampCoord(Math.max(minX, maxX));
    const cMinY = clampCoord(Math.min(minY, maxY));
    const cMaxY = clampCoord(Math.max(minY, maxY));
    const x0 = Math.floor(cMinX / CELL);
    const x1 = Math.floor(cMaxX / CELL);
    const y0 = Math.floor(cMinY / CELL);
    const y1 = Math.floor(cMaxY / CELL);
    const cellCount = (x1 - x0 + 1) * (y1 - y0 + 1);
    if (!Number.isFinite(cellCount) || cellCount <= 0 || cellCount > MAX_CELLS_PER_ITEM) {
      warnOnce(`item spans ${cellCount} cells (limit ${MAX_CELLS_PER_ITEM})`);
      return;
    }
    let entries = gridEntries.get(grid) || 0;
    if (entries + cellCount > MAX_GRID_ENTRIES || grid.size >= MAX_GRID_CELLS) {
      warnOnce('total grid cell budget exceeded');
      return;
    }
    for (let cx = x0; cx <= x1; cx++) {
      for (let cy = y0; cy <= y1; cy++) {
        const k = cellKey(cx, cy);
        let arr = grid.get(k);
        if (!arr) {
          if (grid.size >= MAX_GRID_CELLS) {
            gridEntries.set(grid, entries);
            warnOnce('total grid cell budget exceeded');
            return;
          }
          arr = [];
          grid.set(k, arr);
        }
        arr.push(idx);
        entries++;
      }
    }
    gridEntries.set(grid, entries);
  };

  const pGrid = new Map(), pPts = [];
  for (const dl of drillLayers || []) {
    if (!dl || !Array.isArray(dl.pads) || /(?:^|[^a-z0-9])(npth|non[-_]?plated)(?:[^a-z0-9]|$)/i.test(String(dl.name || dl.label || ''))) continue;
    for (const dp of dl.pads) {
      if (!isValidCoord(dp[0]) || !isValidCoord(dp[1])) continue;
      addToGrid(pGrid, dp[0] - 0.1, dp[1] - 0.1, dp[0] + 0.1, dp[1] + 0.1, pPts.length);
      pPts.push([dp[0], dp[1], dp[6] || 0]);
    }
  }
  const hasPlatedDrillAt = (x, y) => {
    const cs = pPts.length && pGrid.get(cellKey(Math.floor(x / CELL), Math.floor(y / CELL)));
    if (!cs) return false;
    for (let i = 0; i < cs.length; i++) if (Math.hypot(x - pPts[cs[i]][0], y - pPts[cs[i]][1]) <= 0.08) return true;
    return false;
  };
  const viaGrid = new Map(), viaPoints = [];
  for (const dp of pPts) if (dp[2] > 0) { addToGrid(viaGrid, dp[0] - 0.1, dp[1] - 0.1, dp[0] + 0.1, dp[1] + 0.1, viaPoints.length); viaPoints.push(dp); }
  for (const lyr of copperLayers) {
    for (const p of lyr.pads) {
      if (p[6] > 0) {
        if (!isValidCoord(p[0]) || !isValidCoord(p[1])) {
          warnOnce('out-of-range via pad coordinate');
          continue;
        }
        if (p[7] !== 1 && !hasPlatedDrillAt(p[0], p[1])) continue;
        const idx = viaPoints.length;
        viaPoints.push([p[0], p[1], p[6]]);
        addToGrid(viaGrid, p[0] - 0.1, p[1] - 0.1, p[0] + 0.1, p[1] + 0.1, idx);
      }
    }
  }
  for (const lyr of copperLayers) {
    for (const p of lyr.pads) {
      if (p[6] > 0) continue;
      if (!isValidCoord(p[0]) || !isValidCoord(p[1])) continue;
      const cx = Math.floor(p[0] / CELL);
      const cy = Math.floor(p[1] / CELL);
      const cands = viaGrid.get(cellKey(cx, cy));
      if (!cands) continue;
      for (let i = 0; i < cands.length; i++) {
        const vp = viaPoints[cands[i]];
        if (Math.hypot(p[0] - vp[0], p[1] - vp[1]) <= 0.08) {
          p[6] = vp[2];
          break;
        }
      }
    }
  }

  for (const lyr of copperLayers) {
    const lineGrid = new Map();
    const arcGrid = new Map();
    const padGrid = new Map();

    for (let i = 0; i < lyr.lines.length; i++) {
      const s = lyr.lines[i];
      if (!isValidCoord(s[0]) || !isValidCoord(s[1]) || !isValidCoord(s[2]) || !isValidCoord(s[3])) {
        warnOnce('out-of-range copper line coordinate');
        continue;
      }
      const hw = clampDim(s[4]) * 0.5 + 0.05;
      addToGrid(lineGrid, Math.min(s[0], s[2]) - hw, Math.min(s[1], s[3]) - hw, Math.max(s[0], s[2]) + hw, Math.max(s[1], s[3]) + hw, i);
    }
    for (let i = 0; i < lyr.arcs.length; i++) {
      const a = lyr.arcs[i];
      if (!isValidCoord(a[0]) || !isValidCoord(a[1]) || !isValidCoord(a[2]) || !isValidCoord(a[3])) {
        warnOnce('out-of-range copper arc coordinate');
        continue;
      }
      const hw = clampDim(a[7]) * 0.5 + 0.05;
      addToGrid(arcGrid, Math.min(a[0], a[2]) - hw, Math.min(a[1], a[3]) - hw, Math.max(a[0], a[2]) + hw, Math.max(a[1], a[3]) + hw, i);
    }
    for (let i = 0; i < lyr.pads.length; i++) {
      const p = lyr.pads[i];
      if (!isValidCoord(p[0]) || !isValidCoord(p[1])) {
        warnOnce('out-of-range copper pad coordinate');
        continue;
      }
      const r = Math.max(clampDim(p[3]), clampDim(p[4])) * 0.5 + 0.05;
      addToGrid(padGrid, p[0] - r, p[1] - r, p[0] + r, p[1] + r, i);
    }

    // BFS queue of seed points [x, y, radius, netIdx]
    const queue = [];
    for (let i = 0; i < lyr.pads.length; i++) {
      const p = lyr.pads[i];
      if (p[6] > 0 && isValidCoord(p[0]) && isValidCoord(p[1])) {
        const r = Math.min(Math.max(clampDim(p[3]), clampDim(p[4])) * 0.5 + 0.04, MAX_BFS_RADIUS_MM);
        queue.push([p[0], p[1], r, p[6]]);
      }
    }
    for (let i = 0; i < lyr.lines.length; i++) {
      const s = lyr.lines[i];
      if (s[5] > 0 && isValidCoord(s[0]) && isValidCoord(s[1]) && isValidCoord(s[2]) && isValidCoord(s[3])) {
        const r = Math.min(clampDim(s[4]) * 0.5 + 0.04, MAX_BFS_RADIUS_MM);
        queue.push([s[0], s[1], r, s[5]]);
        queue.push([s[2], s[3], r, s[5]]);
      }
    }
    for (let i = 0; i < lyr.arcs.length; i++) {
      const a = lyr.arcs[i];
      if (a[8] > 0 && isValidCoord(a[0]) && isValidCoord(a[1]) && isValidCoord(a[2]) && isValidCoord(a[3])) {
        const r = Math.min(clampDim(a[7]) * 0.5 + 0.04, MAX_BFS_RADIUS_MM);
        queue.push([a[0], a[1], r, a[8]]);
        queue.push([a[2], a[3], r, a[8]]);
      }
    }

    let qHead = 0;
    while (qHead < queue.length) {
      const [qx, qy, rawQr, netIdx] = queue[qHead++];
      if (!isValidCoord(qx) || !isValidCoord(qy) || !Number.isFinite(rawQr)) continue;
      const qr = Math.min(Math.max(rawQr, 0), MAX_BFS_RADIUS_MM);
      const x0 = Math.max(-MAX_CELL_INDEX, Math.floor((qx - qr) / CELL));
      const x1 = Math.min(MAX_CELL_INDEX, Math.floor((qx + qr) / CELL));
      const y0 = Math.max(-MAX_CELL_INDEX, Math.floor((qy - qr) / CELL));
      const y1 = Math.min(MAX_CELL_INDEX, Math.floor((qy + qr) / CELL));
      const qCells = (x1 - x0 + 1) * (y1 - y0 + 1);
      if (qCells <= 0 || qCells > MAX_BFS_QUERY_CELLS) {
        warnOnce(`BFS query spans ${qCells} cells (limit ${MAX_BFS_QUERY_CELLS})`);
        continue;
      }

      for (let cx = x0; cx <= x1; cx++) {
        for (let cy = y0; cy <= y1; cy++) {
          const k = cellKey(cx, cy);
          const lCands = lineGrid.get(k);
          if (lCands) {
            for (let j = 0; j < lCands.length; j++) {
              const li = lCands[j];
              const s = lyr.lines[li];
              if (s[5] > 0) continue;
              const tol = qr + clampDim(s[4]) * 0.5 + 0.03;
              if (pointToSegDistSq(qx, qy, s[0], s[1], s[2], s[3]) <= tol * tol) {
                s[5] = netIdx;
                const sr = Math.min(clampDim(s[4]) * 0.5 + 0.04, MAX_BFS_RADIUS_MM);
                queue.push([s[0], s[1], sr, netIdx]);
                queue.push([s[2], s[3], sr, netIdx]);
              }
            }
          }
          const aCands = arcGrid.get(k);
          if (aCands) {
            for (let j = 0; j < aCands.length; j++) {
              const ai = aCands[j];
              const a = lyr.arcs[ai];
              if (a[8] > 0) continue;
              const tol = qr + clampDim(a[7]) * 0.5 + 0.04;
              const d1 = (qx - a[0]) * (qx - a[0]) + (qy - a[1]) * (qy - a[1]);
              const d2 = (qx - a[2]) * (qx - a[2]) + (qy - a[3]) * (qy - a[3]);
              if (d1 <= tol * tol || d2 <= tol * tol) {
                a[8] = netIdx;
                const ar = Math.min(clampDim(a[7]) * 0.5 + 0.04, MAX_BFS_RADIUS_MM);
                queue.push([a[0], a[1], ar, netIdx]);
                queue.push([a[2], a[3], ar, netIdx]);
              }
            }
          }
          const pCands = padGrid.get(k);
          if (pCands) {
            for (let j = 0; j < pCands.length; j++) {
              const pi = pCands[j];
              const p = lyr.pads[pi];
              if (p[6] > 0) continue;
              const tol = qr + Math.max(clampDim(p[3]), clampDim(p[4])) * 0.5 + 0.03;
              const dSq = (qx - p[0]) * (qx - p[0]) + (qy - p[1]) * (qy - p[1]);
              if (dSq <= tol * tol) {
                p[6] = netIdx;
                queue.push([p[0], p[1], Math.min(Math.max(clampDim(p[3]), clampDim(p[4])) * 0.5 + 0.04, MAX_BFS_RADIUS_MM), netIdx]);
              }
            }
          }
        }
      }
    }

    // Assign unlabeled copper polygons (zones/pours) by checking labeled pads & trace endpoints inside them
    assignLayerPolygonNets(lyr);
  }
}

function enrichGerberPcb(pcb, odbBom, pnpItems = [], ipc356Pads = [], edifPartsOut = null, edifNetPinsOut = null) {
  if (!pcb) return;
  const netToIdx = new Map();
  if (!Array.isArray(pcb.nets) || !pcb.nets.length) pcb.nets = ['$NONE$'];
  for (let i = 0; i < pcb.nets.length; i++) netToIdx.set(pcb.nets[i], i);
  const getOrAddNet = (rawName) => {
    const name = String(rawName || '').trim();
    if (!name || name === '$NONE$') return 0;
    const ex = netToIdx.get(name);
    if (ex !== undefined) return ex;
    const idx = pcb.nets.length;
    pcb.nets.push(name);
    netToIdx.set(name, idx);
    return idx;
  };

  // Index PnP components for exact and 6-char truncated IPC-D-356 refdes resolution
  const pnpByRef = new Map();
  for (const item of pnpItems || []) {
    if (item && item.refdes && !isUnsafeKey(item.refdes)) {
      pnpByRef.set(item.refdes, item);
    }
  }

  const resolveRefdes = (rawRef, px, py) => {
    if (!rawRef) return '';
    if (pnpByRef.has(rawRef)) return rawRef;
    // IPC-D-356A truncates component refdes to 6 characters (e.g. "CAM/DI" -> "CAM/DISP0" / "CAM/DISP1")
    if (rawRef.length === 6 && pnpItems && pnpItems.length) {
      let bestRef = rawRef;
      let bestDist = Infinity;
      for (const item of pnpItems) {
        if (item.refdes.startsWith(rawRef)) {
          const d = Math.hypot(item.x - px, item.y - py);
          if (d < bestDist) {
            bestDist = d;
            bestRef = item.refdes;
          }
        }
      }
      if (bestDist < Infinity) return bestRef;
    }
    return rawRef;
  };

  // Index existing components (e.g. from Gerber X2 TO.C/TO.P)
  const compMap = new Map();
  for (const c of pcb.components || []) {
    compMap.set(c.refdes, c);
  }

  const ensureComp = (refdes, pnp = null) => {
    let c = compMap.get(refdes);
    if (!c) {
      const side = pnp ? pnp.side : 'top';
      const x = pnp ? pnp.x : 0;
      const y = pnp ? pnp.y : 0;
      const rot = pnp ? roundNum((-pnp.rot % 360 + 360) % 360, 2) : 0;
      c = {
        refdes,
        side,
        x,
        y,
        rot,
        pkg: pnp ? pnp.pkg : '',
        part: pnp ? pnp.val : '',
        bbox: [roundNum(x - 0.5), roundNum(y - 0.5), roundNum(x + 0.5), roundNum(y + 0.5)],
        poly: [
          [roundNum(x - 0.5), roundNum(y - 0.5)],
          [roundNum(x + 0.5), roundNum(y - 0.5)],
          [roundNum(x + 0.5), roundNum(y + 0.5)],
          [roundNum(x - 0.5), roundNum(y + 0.5)],
        ],
        pins: [],
        nets: [],
      };
      pcb.components.push(c);
      compMap.set(refdes, c);
    } else if (pnp) {
      if (!c.pkg && pnp.pkg) c.pkg = pnp.pkg;
      if (!c.part && pnp.val) c.part = pnp.val;
      if (!c._x3Side && pnp.side) c.side = pnp.side;
      if (!c._x3Centroid && Number.isFinite(pnp.x) && Number.isFinite(pnp.y)) { c.x = pnp.x; c.y = pnp.y; }
      if (!c._x3Rot && Number.isFinite(pnp.rot)) c.rot = roundNum((-pnp.rot % 360 + 360) % 360, 2);
    }
    return c;
  };

  // Seed all PnP components & BOM metadata
  for (const item of pnpItems || []) {
    ensureComp(item.refdes, item);
    if (odbBom && !isUnsafeKey(item.refdes)) {
      const prev = Object.prototype.hasOwnProperty.call(odbBom, item.refdes) ? odbBom[item.refdes] : null;
      odbBom[item.refdes] = {
        mpn: prev?.mpn || item.val || '',
        mfg: prev?.mfg || '',
        value: prev?.value || item.val || '',
        tolerance: prev?.tolerance || '',
        voltage: prev?.voltage || '',
        dielectric: prev?.dielectric || '',
        package: prev?.package || item.pkg || '',
        desc: prev?.desc || '',
        status: prev?.status || 'POPULATED',
        block: prev?.block || '',
        library: prev?.library || '',
        cell: prev?.cell || item.pkg || '',
        dxdb_lib: prev?.dxdb_lib || '',
        in_bom: prev?.in_bom || false,
        in_odb: true,
        pin_count: prev?.pin_count || 0,
      };
    }
  }

  // Apply IPC-D-356 pads: attach pins to components, map nets to Gerber copper & drill pads
  if (ipc356Pads && ipc356Pads.length) {
    const copperLayers = pcb.layers.filter((l) => l.group === 'copper');
    const drillLayers = pcb.layers.filter((l) => l.group === 'drill');
    const topLyr = copperLayers.find((l) => l.side === 'top') || copperLayers[0] || null;
    const botLyr = copperLayers.find((l) => l.side === 'bot') || (copperLayers.length >= 2 ? copperLayers[copperLayers.length - 1] : null);
    let maxAccess = 1;
    for (const p of ipc356Pads) {
      if (p.access > maxAccess) maxAccess = p.access;
    }

    // Build spatial hash for Gerber copper & drill pads for O(1) matching
    const PCELL = 1.0;
    const MAX_PAD_COORD_MM = 10000;
    const padGrids = new Map();
    for (const lyr of [...copperLayers, ...drillLayers]) {
      const g = new Map();
      for (let i = 0; i < lyr.pads.length; i++) {
        const p = lyr.pads[i];
        if (!Number.isFinite(p[0]) || !Number.isFinite(p[1]) || Math.abs(p[0]) > MAX_PAD_COORD_MM || Math.abs(p[1]) > MAX_PAD_COORD_MM) {
          continue;
        }
        const k = `${Math.floor(p[0] / PCELL)},${Math.floor(p[1] / PCELL)}`;
        let arr = g.get(k);
        if (!arr) { arr = []; g.set(k, arr); }
        arr.push(i);
      }
      padGrids.set(lyr, g);
    }

    const assignPadNetOnLayers = (targetLayers, px, py, netIdx) => {
      if (!netIdx || !Number.isFinite(px) || !Number.isFinite(py) || Math.abs(px) > MAX_PAD_COORD_MM || Math.abs(py) > MAX_PAD_COORD_MM) return;
      const cx = Math.floor(px / PCELL);
      const cy = Math.floor(py / PCELL);
      for (const lyr of targetLayers) {
        if (!lyr) continue;
        const g = padGrids.get(lyr);
        if (!g) continue;
        for (let dx = -1; dx <= 1; dx++) {
          for (let dy = -1; dy <= 1; dy++) {
            const cands = g.get(`${cx + dx},${cy + dy}`);
            if (!cands) continue;
            for (let i = 0; i < cands.length; i++) {
              const gp = lyr.pads[cands[i]];
              if (gp[6] === 0 && Math.hypot(gp[0] - px, gp[1] - py) <= 0.12) {
                gp[6] = netIdx;
              }
            }
          }
        }
      }
    };

    const compBounds = new Map(); // refdes -> { minX, minY, maxX, maxY, pinMap }
    for (const c of pcb.components) {
      const pm = new Map();
      for (const pin of c.pins || []) pm.set(String(pin.pin), pin);
      compBounds.set(c.refdes, { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity, pinMap: pm });
    }

    // Also rebuild resolved netlist maps if requested (fixes 6-char truncated refdes like CAM/DI -> CAM/DISP0)
    const rebuildNetlist = Boolean(edifPartsOut && edifNetPinsOut);
    const resolvedParts = rebuildNetlist ? Object.create(null) : null;
    const resolvedPinIdx = rebuildNetlist ? new Map() : null;
    const resolvedNetConn = rebuildNetlist ? new Map() : null;

    for (const ip of ipc356Pads) {
      const netIdx = ip.net ? getOrAddNet(ip.net) : 0;

      // Determine target copper layers from IPC-D-356 access code
      let targetLayers;
      if (ip.access === 0 || ip.rec === '317') {
        targetLayers = [...copperLayers, ...drillLayers];
      } else if (ip.access === 1) {
        targetLayers = topLyr ? [topLyr] : copperLayers;
      } else if (ip.access === maxAccess && maxAccess > 1 && botLyr) {
        targetLayers = [botLyr];
      } else {
        targetLayers = copperLayers;
      }
      if (netIdx > 0) assignPadNetOnLayers(targetLayers, ip.x, ip.y, netIdx);

      if (!ip.isVia && ip.refdes && ip.rec !== '367') {
        const fullRef = resolveRefdes(ip.refdes, ip.x, ip.y);
        if (!fullRef || isUnsafeKey(fullRef)) continue;
        const pnp = pnpByRef.get(fullRef) || null;
        const comp = ensureComp(fullRef, pnp);
        if (!pnp && !comp._x3Side && ip.access === maxAccess && maxAccess > 1) comp.side = 'bot';

        let cb = compBounds.get(fullRef);
        if (!cb) {
          cb = { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity, pinMap: new Map() };
          compBounds.set(fullRef, cb);
        }
        const hw = Math.max(ip.w * 0.5, 0.25);
        const hh = Math.max(ip.h * 0.5, 0.25);
        cb.minX = Math.min(cb.minX, ip.x - hw);
        cb.maxX = Math.max(cb.maxX, ip.x + hw);
        cb.minY = Math.min(cb.minY, ip.y - hh);
        cb.maxY = Math.max(cb.maxY, ip.y + hh);

        if (ip.pin) {
          const exPin = cb.pinMap.get(ip.pin);
          if (!exPin) {
            const pObj = { pin: ip.pin, x: ip.x, y: ip.y, net: ip.net || '' };
            cb.pinMap.set(ip.pin, pObj);
            comp.pins.push(pObj);
          } else if (!exPin.net && ip.net) {
            exPin.net = ip.net;
          }
        }
        if (ip.net && !comp.nets.includes(ip.net)) comp.nets.push(ip.net);
        if (rebuildNetlist) {
          addNetlistPin(resolvedParts, resolvedPinIdx, resolvedNetConn, fullRef, ip.pin, ip.net, '');
          if (pnp && resolvedParts[fullRef]) {
            if (pnp.val && !resolvedParts[fullRef].value) resolvedParts[fullRef].value = pnp.val;
            if (pnp.pkg && !resolvedParts[fullRef].package) resolvedParts[fullRef].package = pnp.pkg;
          }
        }
      }
    }

    // Update component bounding boxes & polygons from their pins (and center if no PnP)
    for (const c of pcb.components) {
      const cb = compBounds.get(c.refdes);
      if (cb && Number.isFinite(cb.minX)) {
        const pad = 0.2;
        const x0 = roundNum(cb.minX - pad);
        const y0 = roundNum(cb.minY - pad);
        const x1 = roundNum(cb.maxX + pad);
        const y1 = roundNum(cb.maxY + pad);
        c.bbox = [x0, y0, x1, y1];
        c.poly = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
        if (!pnpByRef.has(c.refdes) && !c._x3Centroid) {
          c.x = roundNum((x0 + x1) * 0.5);
          c.y = roundNum((y0 + y1) * 0.5);
        }
      }
      if (odbBom && !isUnsafeKey(c.refdes)) {
        if (!Object.prototype.hasOwnProperty.call(odbBom, c.refdes)) {
          odbBom[c.refdes] = {
            mpn: c.part || '', mfg: '', value: c.part || '', tolerance: '', voltage: '', dielectric: '',
            package: c.pkg || '', desc: '', status: 'POPULATED', block: '', library: '', cell: c.pkg || '',
            dxdb_lib: '', in_bom: false, in_odb: true, pin_count: c.pins.length,
          };
        } else {
          odbBom[c.refdes].pin_count = c.pins.length || odbBom[c.refdes].pin_count;
        }
      }
    }

    if (rebuildNetlist) {
      const fin = finalizeNetlistMaps(resolvedParts, resolvedNetConn, 'ipcd356');
      for (const k of Object.keys(edifPartsOut)) delete edifPartsOut[k];
      Object.assign(edifPartsOut, fin.edifParts);
      for (const k of Object.keys(edifNetPinsOut)) delete edifNetPinsOut[k];
      Object.assign(edifNetPinsOut, fin.edifNetPins);
    }

    // Propagate pad/via nets across connected Gerber copper traces, arcs, and polygon pours!
    propagateCopperLayerNets(copperLayers, drillLayers);
  }
}

async function parseGerberFile(file) {
  const rawItems = []; // { name, text }
  const pnpItems = [];
  const ipc356Pads = [];
  const lowName = String(file.name || '').toLowerCase();

  const classifyEntry = (name, txt) => {
    if (looksLikeIpcD356(txt, name)) {
      const parsed = parseIpcD356Text(txt);
      if (parsed.ipc356Pads && parsed.ipc356Pads.length) ipc356Pads.push(...parsed.ipc356Pads);
    } else if (looksLikePnp(txt, name)) {
      pnpItems.push(...parsePnpText(txt));
    } else if (looksLikeExcellon(txt, name) || looksLikeGerber(txt, name)) {
      rawItems.push({ name, text: txt });
    }
  };

  if (file.isGerberSet && Array.isArray(file.files)) {
    for (const f of file.files) {
      const txt = typeof f.text === 'function' ? await f.text() : new TextDecoder('latin1').decode(await f.arrayBuffer());
      classifyEntry(f.name, txt);
    }
  } else if (lowName.endsWith('.zip')) {
    const buf = await file.arrayBuffer();
    const z = await parseZip(buf);
    const validEntries = [];
    for (const k of z.names) {
      if (k.includes('__MACOSX') || k.endsWith('/')) continue;
      const base = k.split('/').pop();
      if (!base || base.startsWith('.')) continue;
      validEntries.push({ key: k, base });
    }
    const latin1Decoder = new TextDecoder('latin1');
    const decodedTexts = await mapWithConcurrency(
      validEntries,
      ZIP_DECOMPRESS_CONCURRENCY,
      async (entry) => {
        const bytes = await z.readBytes(entry.key);
        return bytes ? latin1Decoder.decode(bytes) : null;
      }
    );
    for (let i = 0; i < validEntries.length; i++) {
      const txt = decodedTexts[i];
      if (txt !== null) classifyEntry(validEntries[i].base, txt);
    }
  } else {
    const txt = typeof file.text === 'function' ? await file.text() : new TextDecoder('latin1').decode(await file.arrayBuffer());
    classifyEntry(file.name, txt);
  }

  if (!rawItems.length) {
    throw new Error(`No Gerber or Excellon drill files found in "${file.name}".`);
  }

  const netReg = createNetRegistry();
  const layerCompEntries = [];
  const parsedLayers = [];
  const profileSegments = [];

  for (const item of rawItems) {
    const isDrill = looksLikeExcellon(item.text, item.name);
    const geom = isDrill ? parseExcellonDrill(item.text) : parseSingleGerber(item.text, netReg);
    const cls = classifyGerberLayer(item.name, geom.tfFunc);
    if (geom.compMap && geom.compMap.size > 0) {
      layerCompEntries.push({ cls, compMap: geom.compMap });
    }
    if (cls.isProfile && geom.profileRaw && geom.profileRaw.length) {
      profileSegments.push(...geom.profileRaw);
    }
    const hasSteps = Array.isArray(geom.polarity_steps) && geom.polarity_steps.length > 0;
    const layerPolarity = geom.polarity || 'P';
    if (!geom.pads.length && !geom.lines.length && !geom.arcs.length && !geom.polys.length && !hasSteps && layerPolarity !== 'N') continue;
    const cleanName = item.name.replace(/\.[^.]+$/, '');
    parsedLayers.push({ name: cleanName, cls, geom });
  }

  parsedLayers.sort((a, b) => a.cls.order - b.cls.order || a.name.localeCompare(b.name));

  const copperList = parsedLayers.filter((p) => p.cls.group === 'copper');
  const topCopperName = copperList.find((p) => p.cls.side === 'top')?.name || copperList[0]?.name || '';
  const botCopperName = copperList.find((p) => p.cls.side === 'bot')?.name || (copperList.length >= 2 ? copperList[copperList.length - 1].name : '');

  const layersOut = [];
  let copperIdx = 0;
  let drillIdx = 0;
  let docColorIdx = 0;

  const resolveDrillSpanLayer = (idx) => {
    if (!(idx >= 1)) return '';
    if (copperList.length > 0) {
      return idx <= copperList.length ? copperList[idx - 1].name : '';
    }
    return `L${idx}`;
  };

  for (const item of parsedLayers) {
    const { cls, geom } = item;
    let color, label;
    let startLayer = '';
    let endLayer = '';
    if (cls.group === 'copper') {
      color = COPPER_COLORS[copperIdx % COPPER_COLORS.length];
      copperIdx++;
      label = `${item.name} (Copper L${copperIdx})`;
    } else if (cls.group === 'drill') {
      color = DRILL_COLORS[drillIdx % DRILL_COLORS.length];
      drillIdx++;
      label = `${item.name} (Drill)`;
      if (cls.spanFrom > 0 && cls.spanTo > 0) {
        const lo = Math.min(cls.spanFrom, cls.spanTo);
        const hi = Math.max(cls.spanFrom, cls.spanTo);
        startLayer = resolveDrillSpanLayer(lo);
        endLayer = resolveDrillSpanLayer(hi);
      }
    } else {
      const low = item.name.toLowerCase();
      if (cls.group === 'silk_screen') color = cls.side === 'bot' ? (MISC_LAYER_COLORS.silk_bottom || '#94a3b8') : (MISC_LAYER_COLORS.silk_top || '#e2e8f0');
      else if (cls.group === 'solder_mask') color = cls.side === 'bot' ? '#15803d' : '#22c55e';
      else if (cls.group === 'solder_paste') color = '#a855f7';
      else if (Object.prototype.hasOwnProperty.call(MISC_LAYER_COLORS, low)) color = MISC_LAYER_COLORS[low];
      else {
        color = DOC_LAYER_PALETTE[docColorIdx % DOC_LAYER_PALETTE.length];
        docColorIdx++;
      }
      const pretty = cls.type.replace(/_/g, ' ').toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
      label = `${item.name} (${pretty})`;
    }
    const hasSteps = Array.isArray(geom.polarity_steps) && geom.polarity_steps.length > 0;
    const rawPolarity = geom.polarity || 'P';
    // Gerber X2 exporters (e.g. KiCad) mark solder mask opening files as
    // TF.FilePolarity,Negative even though their dark %LPD*% flashes denote
    // mask openings (matching ODB++ POSITIVE mask layers) with no %LPC* cutouts.
    const layerPolarity = (cls.group === 'solder_mask' && rawPolarity === 'N' && !hasSteps) ? 'P' : rawPolarity;
    const layerObj = {
      name: item.name,
      label,
      type: cls.type,
      group: cls.group,
      side: cls.side,
      color,
      polarity: layerPolarity,
      start_layer: startLayer,
      end_layer: endLayer,
      pads: geom.pads,
      lines: geom.lines,
      arcs: geom.arcs,
      polys: geom.polys,
    };
    if (hasSteps) layerObj.polarity_steps = geom.polarity_steps;
    layersOut.push(layerObj);
  }

  // Two-phase merge of per-layer Gerber X2/X3 component records:
  // Component layers supply authoritative side, centroid, rotation, and part metadata,
  // while copper layers contribute pin locations, pad bounds, and nets.
  const mergedComps = new Map();
  const ensureMergedComp = (refdes) => {
    let m = mergedComps.get(refdes);
    if (!m) {
      m = {
        refdes,
        side: '',
        sideFromCompLayer: false,
        hasCentroid: false,
        cx: NaN,
        cy: NaN,
        rot: null,
        rotFromCompLayer: false,
        mfr: '',
        mpn: '',
        val: '',
        mnt: '',
        ftp: '',
        hgt: '',
        sup: '',
        minX: Infinity,
        minY: Infinity,
        maxX: -Infinity,
        maxY: -Infinity,
        pins: new Map(),
        nets: new Set(),
      };
      mergedComps.set(refdes, m);
    }
    return m;
  };

  // Process Gerber X3 Component layers first, then copper/other layers
  const orderedCompEntries = [
    ...layerCompEntries.filter((e) => e.cls.group === 'component'),
    ...layerCompEntries.filter((e) => e.cls.group !== 'component'),
  ];
  for (const { cls, compMap } of orderedCompEntries) {
    const isCompLayer = cls.group === 'component';
    const isCopperLayer = cls.group === 'copper';
    const layerSide = cls.side === 'top' || cls.side === 'bot' ? cls.side : '';
    for (const c of compMap.values()) {
      if (!c.refdes || isUnsafeKey(c.refdes)) continue;
      const m = ensureMergedComp(c.refdes);
      if (isCompLayer) {
        if (layerSide) {
          m.side = layerSide;
          m.sideFromCompLayer = true;
        }
        if (c.hasCentroid && Number.isFinite(c.cx) && Number.isFinite(c.cy)) {
          m.hasCentroid = true;
          m.cx = c.cx;
          m.cy = c.cy;
        } else if (!m.hasCentroid && Number.isFinite(c.firstFlashX) && Number.isFinite(c.firstFlashY)) {
          m.hasCentroid = true;
          m.cx = c.firstFlashX;
          m.cy = c.firstFlashY;
        }
        if (c.rot !== null) {
          m.rot = c.rot;
          m.rotFromCompLayer = true;
        }
        if (c.mfr) m.mfr = c.mfr;
        if (c.mpn) m.mpn = c.mpn;
        if (c.val) m.val = c.val;
        if (c.mnt) m.mnt = c.mnt;
        if (c.ftp) m.ftp = c.ftp;
        if (c.hgt) m.hgt = c.hgt;
        if (c.sup) m.sup = c.sup;
      } else {
        if (!m.sideFromCompLayer && !m.side && layerSide) {
          m.side = layerSide;
        }
        if (!m.rotFromCompLayer && m.rot === null && c.rot !== null) {
          m.rot = c.rot;
        }
        if (!m.mfr && c.mfr) m.mfr = c.mfr;
        if (!m.mpn && c.mpn) m.mpn = c.mpn;
        if (!m.val && c.val) m.val = c.val;
        if (!m.mnt && c.mnt) m.mnt = c.mnt;
        if (!m.ftp && c.ftp) m.ftp = c.ftp;
        if (!m.hgt && c.hgt) m.hgt = c.hgt;
        if (!m.sup && c.sup) m.sup = c.sup;
      }

      if (Number.isFinite(c.minX) && Number.isFinite(c.maxX) && Number.isFinite(c.minY) && Number.isFinite(c.maxY)) {
        m.minX = Math.min(m.minX, c.minX);
        m.maxX = Math.max(m.maxX, c.maxX);
        m.minY = Math.min(m.minY, c.minY);
        m.maxY = Math.max(m.maxY, c.maxY);
      }
      for (const nm of c.nets) m.nets.add(nm);
      for (const [pinKey, pinObj] of c.pins.entries()) {
        const existing = m.pins.get(pinKey);
        if (!existing) {
          m.pins.set(pinKey, {
            pin: pinObj.pin,
            x: pinObj.x,
            y: pinObj.y,
            net: pinObj.net || '',
            _fromCopper: isCopperLayer,
          });
        } else {
          if (isCopperLayer && !existing._fromCopper) {
            existing.x = pinObj.x;
            existing.y = pinObj.y;
            existing._fromCopper = true;
          }
          if (!existing.net && pinObj.net) {
            existing.net = pinObj.net;
          }
        }
      }
    }
  }

  const components = [];
  const odbBom = Object.create(null);
  for (const c of mergedComps.values()) {
    const hasBounds = Number.isFinite(c.minX) && Number.isFinite(c.maxX) && Number.isFinite(c.minY) && Number.isFinite(c.maxY);
    const cx = c.hasCentroid ? roundNum(c.cx) : (hasBounds ? roundNum((c.minX + c.maxX) * 0.5) : 0);
    const cy = c.hasCentroid ? roundNum(c.cy) : (hasBounds ? roundNum((c.minY + c.maxY) * 0.5) : 0);
    let minX = hasBounds ? roundNum(c.minX) : roundNum(cx - 0.5);
    let minY = hasBounds ? roundNum(c.minY) : roundNum(cy - 0.5);
    let maxX = hasBounds ? roundNum(c.maxX) : roundNum(cx + 0.5);
    let maxY = hasBounds ? roundNum(c.maxY) : roundNum(cy + 0.5);
    if (minX === maxX && minY === maxY) {
      minX = roundNum(cx - 0.5);
      minY = roundNum(cy - 0.5);
      maxX = roundNum(cx + 0.5);
      maxY = roundNum(cy + 0.5);
    }
    const poly = [
      [minX, minY],
      [maxX, minY],
      [maxX, maxY],
      [minX, maxY],
    ];
    const pinsArr = Array.from(c.pins.values()).map(({ pin, x, y, net }) => ({ pin, x, y, net }));
    const compObj = {
      refdes: c.refdes,
      side: c.side || 'top',
      x: cx,
      y: cy,
      rot: c.rot !== null ? c.rot : 0,
      pkg: c.ftp || '',
      part: c.mpn || c.val || '',
      bbox: [minX, minY, maxX, maxY],
      poly,
      pins: pinsArr,
      nets: Array.from(c.nets),
    };
    if (c.sideFromCompLayer) Object.defineProperty(compObj, '_x3Side', { value: true, enumerable: false });
    if (c.hasCentroid) Object.defineProperty(compObj, '_x3Centroid', { value: true, enumerable: false });
    if (c.rot !== null) Object.defineProperty(compObj, '_x3Rot', { value: true, enumerable: false });
    components.push(compObj);

    if (!isUnsafeKey(c.refdes)) {
      odbBom[c.refdes] = {
        mpn: c.mpn || c.val || '',
        mfg: c.mfr || '',
        value: c.val || '',
        tolerance: '',
        voltage: '',
        dielectric: '',
        package: c.ftp || '',
        desc: '',
        status: 'POPULATED',
        block: '',
        library: '',
        cell: c.ftp || '',
        dxdb_lib: '',
        in_bom: false,
        in_odb: true,
        pin_count: pinsArr.length,
      };
    }
  }

  const profileContours = chainProfileSegments(profileSegments, 0.08);
  const bbox = computePcbBbox(profileContours, layersOut);
  const boardStep = String(file.name || 'gerber').replace(/\.[^.]+$/, '');

  const pcb = {
    source: file.name,
    step: boardStep,
    bbox,
    top_copper: topCopperName,
    bot_copper: botCopperName,
    profile: profileContours,
    nets: netReg.netNames,
    layers: layersOut,
    components,
  };

  // Enrich with bundled Pick & Place and/or IPC-D-356 (works alongside or without Gerber X2/X3 TO.* attributes)
  if (pnpItems.length || ipc356Pads.length) {
    enrichGerberPcb(pcb, odbBom, pnpItems, ipc356Pads);
  }
  if (!ipc356Pads.length && netReg.netNames.length > 1) {
    propagateCopperLayerNets(layersOut.filter((l) => l.group === 'copper'));
  }

  return { pcb, odbBom, _isGerber: true, _pnpItems: pnpItems };
}

// ─────────────────────────────────────────────────────────────────────────────
// 3f. Unified Fabrication Output Dispatcher (ODB++, GenCAD, IPC-2581, Gerber)
// ─────────────────────────────────────────────────────────────────────────────

async function detectFabricationFormat(file) {
  if (!file) return null;
  if (file.isGerberSet) return 'gerber';
  const low = String(file.name || '').toLowerCase();
  if (isNativePcbFileName(low)) {
    const sniff = await sniffNativeCadFormat(file);
    if (sniff && sniff.kind === 'unsupported-binary') {
      throw createUnsupportedBinaryCadError(sniff.message);
    }
    if (sniff && sniff.role === 'pcb') return sniff.format;
    return null;
  }
  if (/\.(tgz|tar\.gz|tar|odb)$/.test(low)) return 'odb';
  if (isGencadFileName(low)) {
    return (await isGencadFile(file)) ? 'gencad' : null;
  }
  if (isIpc2581FileName(low)) {
    if (await isIpc2581File(file)) return 'ipc2581';
    const sniff = await sniffNativeCadFormat(file);
    if (sniff && sniff.role === 'pcb') return sniff.format;
    return null;
  }
  if (isGerberFileName(low)) return 'gerber';
  if (low.endsWith('.zip')) {
    if (await isOdbZipFile(file)) return 'odb';
    if (await isGerberZipFile(file)) return 'gerber';
    // Check if zip contains an IPC-2581 XML or GenCAD (.cad/.gcd)
    try {
      const z = await parseZip(await file.arrayBuffer());
      for (const k of z.names) {
        if (k.includes('__MACOSX') || k.endsWith('/')) continue;
        const base = k.split('/').pop() || '';
        if (base.startsWith('.')) continue;
        if (/\.(xml|cvg)$/i.test(k)) {
          const bytes = await z.readBytes(k);
          const head = bytes ? new TextDecoder('utf-8').decode(bytes.subarray(0, 2048)) : '';
          if (/<IPC-2581\b/i.test(head)) return 'ipc2581';
        } else if (isGencadFileName(k)) {
          const bytes = await z.readBytes(k);
          const head = bytes ? new TextDecoder('latin1').decode(bytes.subarray(0, 2048)) : '';
          if (/\$HEADER\b/i.test(head) && /\bGENCAD\b/i.test(head)) return 'gencad';
        }
      }
    } catch (err) {
      if (isResourceLimitError(err)) throw err;
    }
    return null;
  }
  // Sniff unknown extensions
  if (await isIpc2581File(file)) return 'ipc2581';
  if (await isGencadFile(file)) return 'gencad';
  const sniff = await sniffNativeCadFormat(file);
  if (sniff && sniff.role === 'pcb') return sniff.format;
  return null;
}

async function parseFabricationFile(file) {
  const fmt = await detectFabricationFormat(file);
  if (fmt && NATIVE_CAD_PARSERS.has(fmt)) {
    return await parseNativeCadFile(file, { format: fmt, expectedRole: 'pcb' });
  }
  if (fmt === 'gencad') return await parseGencadFile(file);
  if (fmt === 'ipc2581') return await parseIpc2581File(file);
  if (fmt === 'gerber') return await parseGerberFile(file);
  if (fmt === 'odb') return await parseOdbFile(file);
  throw new Error(`Unsupported or unrecognized PCB fabrication format for "${file?.name || 'unknown file'}".`);
}

// ─────────────────────────────────────────────────────────────────────────────
// 4. EDIF 2.0.0 Parser (JS port of scripts/toolkit/edif_parser.py)
// ─────────────────────────────────────────────────────────────────────────────

function decodeEdifString(val) {
  return val.replace(/%(\d+)%/g, (_, code) => String.fromCharCode(parseInt(code, 10)));
}

function parseSexpr(text) {
  const stack = [[]];
  let i = 0;
  const n = text.length;
  while (i < n) {
    const ch = text[i];
    if (ch <= ' ') {
      i++;
    } else if (ch === '(') {
      if (stack.length >= MAX_SEXPR_DEPTH) {
        throw new Error('EDIF nesting depth exceeds limit');
      }
      const node = [];
      stack[stack.length - 1].push(node);
      stack.push(node);
      i++;
    } else if (ch === ')') {
      if (stack.length === 1) throw new Error('Unmatched closing parenthesis in EDIF');
      stack.pop();
      i++;
    } else if (ch === '"') {
      let j = i + 1;
      while (j < n && text[j] !== '"') j++;
      stack[stack.length - 1].push(decodeEdifString(text.slice(i + 1, j)));
      i = j + 1;
    } else {
      let j = i;
      while (j < n && text[j] > ' ' && text[j] !== '(' && text[j] !== ')' && text[j] !== '"') j++;
      stack[stack.length - 1].push(text.slice(i, j));
      i = j;
    }
  }
  if (stack.length !== 1 || stack[0].length !== 1) {
    throw new Error('Malformed EDIF top-level structure');
  }
  return stack[0][0];
}

function resolveEdifName(node) {
  if (Array.isArray(node) && node.length >= 3 && node[0] === 'rename') {
    return [String(node[2]), String(node[1])];
  }
  const id = String(node ?? '');
  return [id, id];
}

function parseEdifProperty(propNode) {
  const [name] = resolveEdifName(propNode[1]);
  const valNode = propNode[2];
  if (Array.isArray(valNode) && valNode.length >= 2) {
    const kind = valNode[0];
    const raw = valNode[1];
    if (kind === 'string') return [name, String(raw)];
    if (kind === 'integer') return [name, parseInt(raw, 10)];
    if (kind === 'boolean') {
      if (Array.isArray(raw) && raw.length) return [name, raw[0] === 'true'];
      return [name, String(raw).toLowerCase() === 'true'];
    }
    return [name, raw];
  }
  return [name, valNode];
}

async function parseEdifText(text, fileName = 'netlist.edn') {
  const tree = parseSexpr(text);
  if (!Array.isArray(tree) || tree[0] !== 'edif') {
    throw new Error(`Invalid EDIF netlist: ${fileName}`);
  }

  const libPorts = new Map();
  const libCellNames = new Map();
  const libraries = new Map();
  let designCellRef = null;

  for (let idx = 2; idx < tree.length; idx++) {
    const item = tree[idx];
    if (!Array.isArray(item) || !item.length) continue;
    if (item[0] === 'library') {
      const [, libId] = resolveEdifName(item[1]);
      libraries.set(libId, item);
      for (let j = 2; j < item.length; j++) {
        const sub = item[j];
        if (!Array.isArray(sub) || sub[0] !== 'cell') continue;
        const [cellName, cellId] = resolveEdifName(sub[1]);
        libCellNames.set(`${libId}|${cellId}`, cellName);
        for (let k = 2; k < sub.length; k++) {
          const v = sub[k];
          if (!Array.isArray(v) || v[0] !== 'view') continue;
          const [, viewId] = resolveEdifName(v[1]);
          const portsMap = new Map();
          for (let m = 2; m < v.length; m++) {
            const vsub = v[m];
            if (Array.isArray(vsub) && vsub[0] === 'interface') {
              for (let p = 1; p < vsub.length; p++) {
                const isub = vsub[p];
                if (Array.isArray(isub) && isub[0] === 'port') {
                  const [portName, portId] = resolveEdifName(isub[1]);
                  const pinfo = { port: portName, id: portId };
                  for (let q = 2; q < isub.length; q++) {
                    const psub = isub[q];
                    if (Array.isArray(psub) && psub.length >= 2) {
                      if (psub[0] === 'designator') pinfo.pin = String(psub[1]);
                      else if (psub[0] === 'direction') pinfo.direction = String(psub[1]);
                    }
                  }
                  portsMap.set(portId, pinfo);
                }
              }
            }
          }
          libPorts.set(`${libId}|${cellId}|${viewId}`, portsMap);
        }
      }
    } else if (item[0] === 'design') {
      for (let j = 2; j < item.length; j++) {
        const sub = item[j];
        if (Array.isArray(sub) && sub[0] === 'cellRef') {
          const [, cellId] = resolveEdifName(sub[1]);
          let libId = '';
          for (let k = 2; k < sub.length; k++) {
            const csub = sub[k];
            if (Array.isArray(csub) && csub[0] === 'libraryRef') {
              [, libId] = resolveEdifName(csub[1]);
            }
          }
          designCellRef = [libId, cellId];
        }
      }
    }
  }

  if (!designCellRef) throw new Error('No (design ...) block found in EDIF');
  const [designLibId, designCellId] = designCellRef;
  const designLib = libraries.get(designLibId);
  let contentsNode = null;
  const viewMaps = [];
  if (designLib) {
    for (let j = 2; j < designLib.length; j++) {
      const sub = designLib[j];
      if (Array.isArray(sub) && sub[0] === 'cell') {
        const [, cid] = resolveEdifName(sub[1]);
        if (cid === designCellId) {
          for (let k = 2; k < sub.length; k++) {
            const v = sub[k];
            if (!Array.isArray(v)) continue;
            if (v[0] === 'viewMap') {
              viewMaps.push(v);
            } else if (v[0] === 'view') {
              for (let m = 2; m < v.length; m++) {
                const vsub = v[m];
                if (Array.isArray(vsub) && vsub[0] === 'contents') {
                  contentsNode = vsub;
                } else if (Array.isArray(vsub) && vsub[0] === 'viewMap') {
                  viewMaps.push(vsub);
                }
              }
            }
          }
        }
      }
    }
  }
  if (!contentsNode) throw new Error('No (contents ...) block found in EDIF');

  const partsByEdifId = new Map();
  const partsList = [];
  const rawNets = [];

  for (let idx = 1; idx < contentsNode.length; idx++) {
    const node = contentsNode[idx];
    if (!Array.isArray(node) || !node.length) continue;
    if (node[0] === 'instance') {
      const [instName, instEdifId] = resolveEdifName(node[1]);
      let designator = '', libName = '', libId = '', cellName = '', cellId = '', viewName = '', viewId = '';
      const properties = Object.create(null);
      const pinMap = new Map();

      for (let j = 2; j < node.length; j++) {
        const sub = node[j];
        if (!Array.isArray(sub) || !sub.length) continue;
        const tag = sub[0];
        if (tag === 'viewRef') {
          [viewName, viewId] = resolveEdifName(sub[1]);
          for (let k = 2; k < sub.length; k++) {
            const vsub = sub[k];
            if (Array.isArray(vsub) && vsub[0] === 'cellRef') {
              [cellName, cellId] = resolveEdifName(vsub[1]);
              for (let m = 2; m < vsub.length; m++) {
                const csub = vsub[m];
                if (Array.isArray(csub) && csub[0] === 'libraryRef') {
                  [libName, libId] = resolveEdifName(csub[1]);
                }
              }
              const mappedCell = libCellNames.get(`${libId}|${cellId}`);
              if (mappedCell) cellName = mappedCell;
            }
          }
        } else if (tag === 'designator') {
          designator = String(sub[1] ?? '');
        } else if (tag === 'property') {
          const [pname, pval] = parseEdifProperty(sub);
          if (!isUnsafeKey(pname)) properties[pname] = pval;
        } else if (tag === 'portInstance') {
          const [portName, portId] = resolveEdifName(sub[1]);
          let pinNum = '';
          for (let k = 2; k < sub.length; k++) {
            const psub = sub[k];
            if (Array.isArray(psub) && psub[0] === 'designator') pinNum = String(psub[1] ?? '');
          }
          pinMap.set(portId, { port: portName, id: portId, pin: pinNum, net: '' });
        }
      }

      const cellPortMeta = libPorts.get(`${libId}|${cellId}|${viewId}`);
      if (cellPortMeta) {
        for (const [portId, meta] of cellPortMeta.entries()) {
          if (!pinMap.has(portId)) {
            pinMap.set(portId, { port: meta.port || portId, id: portId, pin: meta.pin || '', net: '' });
          } else {
            const existing = pinMap.get(portId);
            if (!existing.pin && meta.pin) existing.pin = meta.pin;
            if ((!existing.port || existing.port === portId) && meta.port) existing.port = meta.port;
          }
        }
      }
      for (const entry of pinMap.values()) {
        if (!entry.pin && entry.port) entry.pin = entry.port;
      }

      const partEntry = {
        id: instName,
        edif_id: instEdifId,
        designator,
        library: libName,
        cell: cellName,
        view: viewName,
        properties,
        pins: Array.from(pinMap.values()),
        _pinIndex: pinMap,
      };
      partsByEdifId.set(instEdifId, partEntry);
      partsList.push(partEntry);
    } else if (node[0] === 'net') {
      rawNets.push(node);
    }
  }

  // Apply viewMap instanceBackAnnotate (e.g. Siemens Xpedition back-annotated designators)
  for (const vmNode of viewMaps) {
    for (let i = 1; i < vmNode.length; i++) {
      const ba = vmNode[i];
      if (!Array.isArray(ba) || ba[0] !== 'instanceBackAnnotate') continue;
      let instId = '';
      let newDes = '';
      const baProps = [];
      for (let j = 1; j < ba.length; j++) {
        const s = ba[j];
        if (!Array.isArray(s) || !s.length) continue;
        if (s[0] === 'instanceRef') {
          [, instId] = resolveEdifName(s[1]);
        } else if (s[0] === 'designator') {
          newDes = String(s[1] ?? '');
        } else if (s[0] === 'property') {
          baProps.push(parseEdifProperty(s));
        }
      }
      const target = instId ? partsByEdifId.get(instId) : null;
      if (target) {
        if (newDes) target.designator = newDes;
        for (const [pname, pval] of baProps) {
          if (!isUnsafeKey(pname) && target.properties[pname] === undefined) {
            target.properties[pname] = pval;
          }
        }
      }
    }
  }

  const edifNetPins = Object.create(null);
  for (const node of rawNets) {
    const [netName] = resolveEdifName(node[1]);
    if (!netName || isUnsafeKey(netName)) continue;
    const connSet = new Set();
    for (let j = 2; j < node.length; j++) {
      const sub = node[j];
      if (!Array.isArray(sub) || sub[0] !== 'joined') continue;
      for (let k = 1; k < sub.length; k++) {
        const pref = sub[k];
        if (!Array.isArray(pref) || pref[0] !== 'portRef') continue;
        const portTarget = Array.isArray(pref[1]) && pref[1][0] === 'member' ? pref[1][1] : pref[1];
        const [portName, portId] = resolveEdifName(portTarget);
        let instEdifId = '';
        for (let m = 2; m < pref.length; m++) {
          const psub = pref[m];
          if (Array.isArray(psub) && psub[0] === 'instanceRef') {
            [, instEdifId] = resolveEdifName(psub[1]);
          }
        }
        const part = partsByEdifId.get(instEdifId);
        if (part) {
          const pinEntry = part._pinIndex.get(portId) || part._pinIndex.get(portName);
          const pinNum = pinEntry ? (pinEntry.pin || pinEntry.port) : '';
          if (pinEntry) pinEntry.net = netName;
          if (part.designator && !part.designator.includes('?')) {
            connSet.add(pinNum ? `${part.designator}.${pinNum}` : part.designator);
          }
        }
      }
    }
    if (connSet.size) {
      edifNetPins[netName] = Array.from(connSet).sort();
    }
  }

  const edifParts = Object.create(null);
  for (const p of partsList) {
    const ref = p.designator;
    if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;
    const props = p.properties || {};
    const dxdb = props.DXDB_LIBNAME || '';
    const kwParts = [dxdb, props['Part Category'] || '', props['Cap Case Size'] || '', props.Capacitance || ''];
    const newPins = p.pins.map((pn) => ({
      pin: String(pn.pin || ''),
      port: String(pn.port || ''),
      net: String(pn.net || ''),
    }));
    const mpn = String(
      props['Generic Part Number'] || props.MPN || props['Part Number'] || props.PARTNUMBER || props.PARTNO || ''
    ).trim();
    const value = String(
      props.Value || props.Resistance || props.Capacitance || props['Nom Inductance'] || props['Nom Freq'] || ''
    ).trim();
    const tolerance = String(props.Tolerance || props['Pos Tolerance'] || '').trim();
    const voltage = String(props['Max Voltage'] || props['Max. Supply Voltage (V)'] || '').trim();
    const pkgName = String(props['Cell Name'] || props.PKG_TYPE || '').trim();
    const desc = String(props['Engineering Description'] || '').trim();
    if (!Object.prototype.hasOwnProperty.call(edifParts, ref)) {
      edifParts[ref] = {
        view: p.view || '',
        library: p.library || '',
        cell: p.cell || '',
        dxdb_lib: dxdb,
        mpn,
        value,
        tolerance,
        voltage,
        package: pkgName,
        desc,
        keywords: kwParts.filter(Boolean).join(', '),
        edif_pins: newPins,
      };
    } else {
      // Merge multi-part schematic symbols (e.g. U7 1/3..3/3, Q1 A/B)
      const existing = edifParts[ref];
      const byKey = new Map();
      for (const ep of existing.edif_pins) byKey.set(ep.pin || ep.port, ep);
      for (const np of newPins) {
        const k = np.pin || np.port;
        if (!k) continue;
        if (!byKey.has(k)) {
          byKey.set(k, np);
          existing.edif_pins.push(np);
        } else {
          const cur = byKey.get(k);
          if (!cur.net && np.net) cur.net = np.net;
          if (!cur.port && np.port) cur.port = np.port;
        }
      }
    }
  }

  return { edifParts, edifNetPins, format: 'edif' };
}

// ─────────────────────────────────────────────────────────────────────────────
// 4b. Multi-Format Netlist Parsers (KiCad, OrcadPCB2, Allegro, CadStar, PADS)
// ─────────────────────────────────────────────────────────────────────────────

function createEmptyNetlistPart() {
  return {
    view: '',
    library: '',
    cell: '',
    dxdb_lib: '',
    mpn: '',
    value: '',
    tolerance: '',
    voltage: '',
    package: '',
    desc: '',
    keywords: '',
    edif_pins: [],
  };
}

function splitFootprintLib(fp) {
  const raw = String(fp || '').trim();
  if (!raw) return { library: '', pkg: '', cell: '' };
  const colonIdx = raw.indexOf(':');
  if (colonIdx > 0) {
    return {
      library: raw.slice(0, colonIdx).trim(),
      pkg: raw.slice(colonIdx + 1).trim(),
      cell: '',
    };
  }
  const atIdx = raw.indexOf('@');
  if (atIdx > 0) {
    return {
      library: '',
      cell: raw.slice(0, atIdx).trim(),
      pkg: raw.slice(atIdx + 1).trim(),
    };
  }
  return { library: '', pkg: raw, cell: '' };
}

function addNetlistPin(partsMap, pinIndexMap, netConnMap, ref, pin, net, port = '') {
  const r = String(ref || '').trim();
  const p = String(pin || '').trim();
  const n = String(net || '').trim();
  if (!r || r.includes('?') || isUnsafeKey(r)) return;
  if (!Object.prototype.hasOwnProperty.call(partsMap, r)) {
    partsMap[r] = createEmptyNetlistPart();
  }
  let pIdx = pinIndexMap.get(r);
  if (!pIdx) {
    pIdx = new Map();
    pinIndexMap.set(r, pIdx);
  }
  const cleanNet = n && n !== '?' && n !== '$NONE$' && !isUnsafeKey(n) ? n : '';
  const pinKey = p || port;
  if (pinKey) {
    const existing = pIdx.get(pinKey);
    if (!existing) {
      const entry = { pin: p, port: String(port || '').trim(), net: cleanNet };
      pIdx.set(pinKey, entry);
      partsMap[r].edif_pins.push(entry);
    } else {
      if (cleanNet && !existing.net) existing.net = cleanNet;
      if (port && !existing.port) existing.port = String(port).trim();
    }
  }
  if (cleanNet) {
    let connSet = netConnMap.get(cleanNet);
    if (!connSet) {
      connSet = new Set();
      netConnMap.set(cleanNet, connSet);
    }
    connSet.add(p ? `${r}.${p}` : r);
  }
}

function finalizeNetlistMaps(partsMap, netConnMap, format, warnings = null) {
  const edifNetPins = Object.create(null);
  for (const [netName, connSet] of netConnMap.entries()) {
    if (!netName || isUnsafeKey(netName) || !connSet.size) continue;
    edifNetPins[netName] = Array.from(connSet).sort();
  }
  const res = { edifParts: partsMap, edifNetPins, format };
  if (Array.isArray(warnings) && warnings.length) {
    res.warnings = warnings;
  }
  return res;
}

function unquoteToken(s) {
  const t = String(s || '').trim();
  if (t.length >= 2) {
    const first = t[0];
    const last = t[t.length - 1];
    if ((first === '"' && last === '"') || (first === "'" && last === "'")) {
      return t.slice(1, -1);
    }
  }
  return t;
}

function tokenizeQuotedLine(line) {
  const tokens = [];
  let i = 0;
  const n = line.length;
  while (i < n) {
    while (i < n && line[i] <= ' ') i++;
    if (i >= n) break;
    if (line[i] === '"' || line[i] === "'") {
      const q = line[i];
      let j = i + 1;
      let val = '';
      while (j < n && line[j] !== q) {
        if (line[j] === '\\' && j + 1 < n) {
          val += line[j + 1];
          j += 2;
        } else {
          val += line[j++];
        }
      }
      tokens.push(val);
      i = j < n ? j + 1 : n;
    } else {
      let j = i;
      while (j < n && line[j] > ' ') j++;
      tokens.push(line.slice(i, j));
      i = j;
    }
  }
  return tokens;
}

function applyPartFootprint(entry, fp) {
  if (!fp) return;
  const { library, pkg, cell } = splitFootprintLib(fp);
  if (library && !entry.library) entry.library = library;
  if (pkg && !entry.package) entry.package = pkg;
  if (cell && !entry.cell) entry.cell = cell;
}

function applyPartProperty(entry, pname, pval) {
  const k = String(pname || '').trim().toUpperCase();
  const v = String(pval || '').trim();
  if (!k || !v || v === '~') return;
  if (/^(?:JEDEC_TYPE|PACKAGE|FOOTPRINT)$/.test(k) && !entry.package) entry.package = v;
  else if (k === 'VALUE' && !entry.value) entry.value = v;
  else if (/^(?:MPN|PART[ _]?NUMBER|PARTNO|MFR PART #|MANUFACTURER PART NUMBER)$/.test(k) && !entry.mpn) entry.mpn = v;
  else if (/^(?:TOL|TOLERANCE)$/.test(k) && !entry.tolerance) entry.tolerance = v;
  else if (/^(?:VOLTAGE|MAX VOLTAGE|VOLTAGE RATING)$/.test(k) && !entry.voltage) entry.voltage = v;
  else if (/^(?:DESCRIPTION|DESC)$/.test(k) && !entry.desc) entry.desc = v;
}

function ensureNetlistPart(partsMap, ref) {
  return Object.prototype.hasOwnProperty.call(partsMap, ref) ? partsMap[ref] : (partsMap[ref] = createEmptyNetlistPart());
}

function stripXmlProlog(text) {
  let s = String(text || '').replace(/^\uFEFF/, ''), pos = 0, n = s.length;
  while (pos < n) {
    while (pos < n && s.charCodeAt(pos) <= 32) pos++;
    if (s.startsWith('<?', pos)) { const e = s.indexOf('?>', pos + 2); if (e < 0) break; pos = e + 2; }
    else if (s.startsWith('<!--', pos)) { const e = s.indexOf('-->', pos + 4); if (e < 0) break; pos = e + 3; }
    else if (/^<!DOCTYPE\b/i.test(s.slice(pos, pos + 16))) { const e = s.indexOf('>', pos + 9); if (e < 0) break; pos = e + 1; }
    else break;
  }
  return s.slice(pos);
}

function isKicadXmlText(rawText) {
  const body = stripXmlProlog(rawText);
  return /^<export(?:\s|>|\/)/i.test(body) && !/^<IPC-2581\b/i.test(body);
}

function isProtelNetlistText(trimmed) {
  const m = trimmed.match(/(?:^|\r?\n)\[\s*\r?\n([^\r\n]+)\r?\n[\s\S]*?\r?\n\]\s*(?:\r?\n|$)/);
  if (m) {
    const f = m[1].trim();
    if (f && !f.startsWith('{') && !f.startsWith('"') && !f.includes(':')) return true;
  }
  return /^\(\s*\r?\n\s*[^\s()]+\s*\r?\n\s*[A-Za-z_][A-Za-z0-9_]*-[A-Za-z0-9_]+/m.test(trimmed);
}

function isAllegroDatText(trimmed) {
  return (
    /^\s*FILE_TYPE\s*=\s*(?:EXPANDEDNETLIST|EXPANDEDPARTLIST|LIBRARY_PARTS)\b/im.test(trimmed) ||
    (/^\s*NET_NAME\b/m.test(trimmed) && /^\s*NODE_NAME\b/m.test(trimmed)) ||
    (/^\s*PART_NAME\b/m.test(trimmed) && /^\s*SECTION_NUMBER\b/m.test(trimmed)) ||
    (/^\s*primitive\s+['"][^'"]+['"]/im.test(trimmed) && /^\s*end_primitive\b/im.test(trimmed))
  );
}

function isSpiceNetlistText(trimmed, fileName = '') {
  if (/^\s*\.subckt\b/im.test(trimmed) && /^\s*\.ends\b/im.test(trimmed)) return true;
  const hasDir = /^\s*\.(?:subckt|ends|end|model|tran|ac|dc|op|param|include|lib|ic|nodeset|options|global|temp|meas|step|func)\b/im.test(trimmed);
  const lines = trimmed.split(/\r?\n/);
  let cards = 0, numCards = 0;
  for (let i = 0; i < lines.length && i < 300; i++) {
    const l = lines[i].trim();
    if (!l || /^[*.;+]/.test(l)) continue;
    const toks = l.split(/[;$]/)[0].trim().split(/\s+/).filter(Boolean);
    if (toks.length < 3) continue;
    const r = toks[0];
    const ok =
      (/^[RCLDVIGEFHBKTWSU][A-Za-z0-9_.-]*$/i.test(r) && toks.length >= 4) ||
      (/^[QJM][A-Za-z0-9_.-]*$/i.test(r) && toks.length >= 5) ||
      (/^X[A-Za-z0-9_.-]*$/i.test(r) && toks.length >= 3);
    if (ok) {
      cards++;
      if (/^[A-Za-z]\d/.test(r)) numCards++;
    }
  }
  return (
    (hasDir && cards >= 1) ||
    (/\.(cir|sp|spi)$/i.test(String(fileName || '')) && cards >= 1) ||
    (numCards >= 2 && (/^\s*\*/m.test(trimmed) || /\b0\b/.test(trimmed)))
  );
}

function findUnquotedChar(str, targetCh) {
  let q = '';
  for (let i = 0; i < str.length; i++) {
    const ch = str[i];
    if (q) { if (ch === '\\' && i + 1 < str.length) { i++; continue; } if (ch === q) q = ''; }
    else if (ch === '"' || ch === "'") q = ch;
    else if (ch === targetCh) return i;
  }
  return -1;
}

function parseKicadSexprTree(text) {
  const stack = [[]];
  let i = 0;
  const n = text.length;
  while (i < n) {
    const ch = text[i];
    if (ch <= ' ') {
      i++;
    } else if (ch === '(') {
      if (stack.length >= MAX_SEXPR_DEPTH) {
        throw new Error('KiCad netlist nesting depth exceeds limit');
      }
      const node = [];
      stack[stack.length - 1].push(node);
      stack.push(node);
      i++;
    } else if (ch === ')') {
      if (stack.length === 1) throw new Error('Unmatched closing parenthesis in KiCad netlist');
      stack.pop();
      i++;
    } else if (ch === '"') {
      let j = i + 1;
      let val = '';
      while (j < n && text[j] !== '"') {
        if (text[j] === '\\' && j + 1 < n) {
          val += text[j + 1];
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
  if (stack.length !== 1 || !stack[0].length) {
    throw new Error('Malformed KiCad S-expression netlist');
  }
  return stack[0][0];
}

function parseKicadSexprNetlist(text) {
  const tree = parseKicadSexprTree(text.replace(/^\uFEFF/, ''));
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'export') {
    throw new Error('Invalid KiCad netlist: expected (export ...) root');
  }

  const partsMap = Object.create(null);
  const pinIndexMap = new Map();
  const netConnMap = new Map();

  const findChild = (node, tag) => {
    for (let i = 1; i < node.length; i++) {
      if (Array.isArray(node[i]) && node[i][0] === tag) return node[i];
    }
    return null;
  };
  const findChildren = (node, tag) => {
    const res = [];
    for (let i = 1; i < node.length; i++) {
      if (Array.isArray(node[i]) && node[i][0] === tag) res.push(node[i]);
    }
    return res;
  };
  const childStr = (node, tag) => {
    const c = findChild(node, tag);
    return c && c.length >= 2 && typeof c[1] === 'string' ? c[1].trim() : '';
  };

  const compsNode = findChild(tree, 'components');
  if (compsNode) {
    for (const comp of findChildren(compsNode, 'comp')) {
      const ref = childStr(comp, 'ref');
      if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;
      const entry = ensureNetlistPart(partsMap, ref);
      const val = childStr(comp, 'value');
      if (val && !entry.value) entry.value = val;
      applyPartFootprint(entry, childStr(comp, 'footprint'));
      const desc = childStr(comp, 'description');
      if (desc && !entry.desc) entry.desc = desc;
      const libsrc = findChild(comp, 'libsource');
      if (libsrc) {
        const llib = childStr(libsrc, 'lib'), lpart = childStr(libsrc, 'part'), ldesc = childStr(libsrc, 'description');
        if (llib && !entry.library) entry.library = llib;
        if (lpart && !entry.cell) entry.cell = lpart;
        if (ldesc && !entry.desc) entry.desc = ldesc;
      }
      const fieldsNode = findChild(comp, 'fields');
      if (fieldsNode) {
        for (const fld of findChildren(fieldsNode, 'field')) {
          applyPartProperty(entry, childStr(fld, 'name'), fld.length >= 3 && typeof fld[2] === 'string' ? fld[2] : '');
        }
      }
      for (const prop of findChildren(comp, 'property')) {
        applyPartProperty(entry, childStr(prop, 'name'), childStr(prop, 'value'));
      }
    }
  }

  const netsNode = findChild(tree, 'nets');
  if (netsNode) {
    for (const netNode of findChildren(netsNode, 'net')) {
      const netName = childStr(netNode, 'name');
      if (!netName || isUnsafeKey(netName)) continue;
      for (const nd of findChildren(netNode, 'node')) {
        const ref = childStr(nd, 'ref');
        const pin = childStr(nd, 'pin');
        const pinFn = childStr(nd, 'pinfunction');
        addNetlistPin(partsMap, pinIndexMap, netConnMap, ref, pin, netName, pinFn);
      }
    }
  }

  return finalizeNetlistMaps(partsMap, netConnMap, 'kicad');
}

function stripOrcadComments(text) {
  let out = '', quote = '', inComment = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inComment) { if (ch === '}') { inComment = false; out += ' '; } continue; }
    if (quote) {
      if (ch === '\\' && i + 1 < text.length) { out += ch + text[++i]; continue; }
      if (ch === quote) quote = '';
      out += ch;
    } else if (ch === '"' || ch === "'") { quote = ch; out += ch; }
    else if (ch === '{') inComment = true;
    else out += ch;
  }
  return out;
}

function parseOrcadSexprTree(text) {
  const stack = [[]];
  let i = 0;
  const n = text.length;
  while (i < n) {
    const ch = text[i];
    if (ch <= ' ') i++;
    else if (ch === '(') {
      if (stack.length >= MAX_SEXPR_DEPTH) throw new Error('OrCAD netlist nesting depth exceeds limit');
      const node = [];
      stack[stack.length - 1].push(node);
      stack.push(node);
      i++;
    } else if (ch === ')') { if (stack.length > 1) stack.pop(); i++; }
    else if (ch === '"' || ch === "'") {
      let j = i + 1, val = '';
      while (j < n && text[j] !== ch) val += text[j] === '\\' && j + 1 < n ? text[++j] : text[j], j++;
      stack[stack.length - 1].push(val);
      i = j < n ? j + 1 : n;
    } else {
      let j = i;
      while (j < n && text[j] > ' ' && !'()"\''.includes(text[j])) j++;
      const tok = text.slice(i, j);
      if (tok !== '*' || stack.length > 1) stack[stack.length - 1].push(tok);
      i = j;
    }
  }
  return stack[0][0] || [];
}

function parseOrcadPcb2Netlist(rawText) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map();
  const root = parseOrcadSexprTree(stripOrcadComments(String(rawText || '').replace(/^\uFEFF/, '')));
  if (!Array.isArray(root)) return finalizeNetlistMaps(partsMap, netConnMap, 'orcadpcb2');
  for (const compNode of root) {
    if (!Array.isArray(compNode) || !compNode.length) continue;
    const hdr = [], pinBlocks = [];
    for (const item of compNode) {
      if (Array.isArray(item)) pinBlocks.push(item);
      else if (typeof item === 'string' && item !== '*') hdr.push(item);
    }
    const hasTs = hdr.length >= 3 && (hdr[0].startsWith('/') || (/^[0-9A-Fa-f]{8,}$/.test(hdr[0]) && hdr.length >= 4));
    const off = hasTs ? 1 : 0;
    const fp = hdr[off] || '', ref = hdr[off + 1] || '', val = hdr.slice(off + 2).join(' ').trim();
    if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;
    const e = ensureNetlistPart(partsMap, ref);
    applyPartFootprint(e, fp);
    if (val && !e.value) e.value = val;
    for (const pinNode of pinBlocks) {
      const toks = pinNode.filter((t) => typeof t === 'string').map((t) => t.trim()).filter(Boolean);
      if (toks.length) addNetlistPin(partsMap, pinIndexMap, netConnMap, ref, toks[0], toks.slice(1).join(' ').trim(), '');
    }
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'orcadpcb2');
}

function parseAllegroDeviceFile(text) {
  const meta = { pkg: '', value: '', tolerance: '', mpn: '', desc: '', pins: [] };
  const pinSet = new Set();
  const DIR_KW = /^(?:FUNCTION|PACKAGE|PACKAGEPROP|CLASS|PINCOUNT|PINORDER|PINUSE|PINSWAP|SWAPINFO|POWER|GROUND|NC|ALT_SYMBOLS|TEXT|END|GATE|SLOT)$/i;
  const addPin = (tok) => {
    const clean = unquoteToken(tok).replace(/,+$/, '').trim();
    if (!clean || pinSet.has(clean) || !/^[A-Za-z0-9][A-Za-z0-9_+-]{0,7}$/.test(clean) || DIR_KW.test(clean)) return;
    pinSet.add(clean);
    meta.pins.push(clean);
  };
  let inFn = false;
  for (const raw of String(text || '').split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line[0] === '(' || line[0] === '*') continue;
    if (/^END\b/i.test(line)) { inFn = false; continue; }
    if (/^PACKAGE\s+/i.test(line)) { inFn = false; meta.pkg = unquoteToken(line.replace(/^PACKAGE\s+/i, '')); continue; }
    if (/^PACKAGEPROP\s+/i.test(line)) {
      inFn = false;
      const rest = line.replace(/^PACKAGEPROP\s+/i, '').trim(), sp = rest.search(/\s/);
      if (sp > 0) {
        const k = rest.slice(0, sp).trim().toUpperCase(), v = unquoteToken(rest.slice(sp + 1));
        if (k === 'VALUE' && v && !meta.value) meta.value = v;
        else if ((k === 'TOL' || k === 'TOLERANCE') && v && !meta.tolerance) meta.tolerance = v;
        else if (/^(?:PART_?NUMBER|MPN|PARTNO)$/.test(k) && v && !meta.mpn) meta.mpn = v;
        else if ((k === 'DESCRIPTION' || k === 'DESC') && v && !meta.desc) meta.desc = v;
      }
      continue;
    }
    if (/^FUNCTION\s+/i.test(line)) {
      const hasCont = /[,\s]*[,\\]\s*$/.test(line);
      const toks = tokenizeQuotedLine(line.replace(/[,\\]+$/g, '').replace(/,/g, ' '));
      if (toks.length >= 4) { for (let t = 3; t < toks.length; t++) addPin(toks[t]); inFn = hasCont; }
      else inFn = true;
      continue;
    }
    if (DIR_KW.test(line.split(/\s+/)[0])) { inFn = false; continue; }
    if (inFn) {
      if (line.includes('=') || line.includes(';')) { inFn = false; continue; }
      const hasCont = /[,\\]\s*$/.test(line), before = pinSet.size;
      for (const tok of tokenizeQuotedLine(line.replace(/[,\\]+$/g, '').replace(/,/g, ' '))) addPin(tok);
      if (!hasCont || pinSet.size === before) inFn = false;
    }
  }
  return meta;
}

function parseAllegroNetlist(rawText, deviceFilesMap = null) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map(), devMeta = new Map();
  if (deviceFilesMap) for (const [k, v] of deviceFilesMap.entries()) devMeta.set(k.toLowerCase(), parseAllegroDeviceFile(v));
  let section = '';
  const pkgStmts = [], netStmts = [];
  for (const raw of String(rawText || '').replace(/^\uFEFF/, '').split(/\r?\n/)) {
    const t = raw.trim();
    if (!t) continue;
    if (t[0] === '$') { section = t.split(/\s+/)[0].toUpperCase(); if (section === '$END') break; continue; }
    const arr = section === '$PACKAGES' ? pkgStmts : section === '$NETS' ? netStmts : null;
    if (!arr) continue;
    const prev = arr.length ? arr[arr.length - 1] : null;
    const lineSemi = findUnquotedChar(t, ';') >= 0, prevSemi = prev !== null && findUnquotedChar(prev, ';') >= 0;
    const isCont = prev !== null && (/,\s*$/.test(prev) || !prevSemi || (section === '$NETS' ? !lineSemi : /^\s+/.test(raw) && !t.startsWith('!') && !lineSemi));
    if (isCont) arr[arr.length - 1] += ' ' + t;
    else arr.push(t);
  }
  for (const stmt of pkgStmts) {
    const semi = findUnquotedChar(stmt, ';');
    if (semi < 0) continue;
    const f = stmt.slice(0, semi).split('!').map(unquoteToken);
    const pkg = f[0] === '' ? '' : f[0] || '', devName = f[1] || '', val = f[2] || '', tol = f[3] || '';
    const dm = devName ? devMeta.get(devName.toLowerCase()) : null;
    for (const ref of stmt.slice(semi + 1).split(/[,\s]+/).map(unquoteToken).filter(Boolean)) {
      if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;
      const e = ensureNetlistPart(partsMap, ref), rPkg = pkg || dm?.pkg || devName;
      if (rPkg && !e.package) e.package = rPkg;
      if ((val || dm?.value) && !e.value) e.value = val || dm.value;
      if ((tol || dm?.tolerance) && !e.tolerance) e.tolerance = tol || dm.tolerance;
      if (dm?.mpn && !e.mpn) e.mpn = dm.mpn;
      if (dm?.desc && !e.desc) e.desc = dm.desc;
      if (dm?.pins?.length) for (const p of dm.pins) addNetlistPin(partsMap, pinIndexMap, netConnMap, ref, p, '', '');
    }
  }
  for (const stmt of netStmts) {
    const semi = findUnquotedChar(stmt, ';');
    if (semi < 0) continue;
    const netName = unquoteToken(stmt.slice(0, semi));
    if (!netName || isUnsafeKey(netName)) continue;
    for (const node of stmt.slice(semi + 1).split(/[,\s]+/).map(unquoteToken).filter(Boolean)) {
      const d = node.indexOf('.');
      if (d > 0) addNetlistPin(partsMap, pinIndexMap, netConnMap, node.slice(0, d).trim(), node.slice(d + 1).trim(), netName, '');
    }
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'allegro');
}

function parseCadstarNetlist(rawText) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map();
  let currentNet = '';
  for (const raw of String(rawText || '').replace(/^\uFEFF/, '').split(/\r?\n/)) {
    const t = raw.trim();
    if (!t) continue;
    if (t.startsWith('.END')) break;
    if (t.startsWith('.ADD_COM')) {
      currentNet = '';
      const toks = tokenizeQuotedLine(t), ref = toks[1] || '';
      if (ref && !ref.includes('?') && !isUnsafeKey(ref)) {
        const e = ensureNetlistPart(partsMap, ref);
        if (toks[2] && !e.value) e.value = toks[2];
        applyPartFootprint(e, toks[3] || '');
      }
    } else if (t.startsWith('.ADD_TER')) {
      const toks = tokenizeQuotedLine(t);
      currentNet = toks[3] || '';
      if (toks[1] && toks[2] && currentNet) addNetlistPin(partsMap, pinIndexMap, netConnMap, toks[1], toks[2], currentNet, '');
    } else if (t.startsWith('.TER')) {
      const toks = tokenizeQuotedLine(t);
      if (toks[1] && toks[2] && currentNet) addNetlistPin(partsMap, pinIndexMap, netConnMap, toks[1], toks[2], currentNet, '');
    } else if (!t.startsWith('.') && currentNet) {
      const toks = tokenizeQuotedLine(t);
      for (let j = 0; j + 1 < toks.length; j += 2) addNetlistPin(partsMap, pinIndexMap, netConnMap, toks[j], toks[j + 1], currentNet, '');
    }
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'cadstar');
}

function parsePadsNetlist(rawText) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map();
  let section = '', currentNet = '';
  for (const raw of String(rawText || '').replace(/^\uFEFF/, '').split(/\r?\n/)) {
    const t = raw.trim();
    if (!t) continue;
    if (t[0] === '*') {
      const u = t.toUpperCase();
      if (u.startsWith('*END*')) break;
      if (u.startsWith('*PART*')) { section = 'PART'; currentNet = ''; }
      else if (u.startsWith('*NET*')) { section = 'NET'; currentNet = ''; }
      else if (u.startsWith('*SIGNAL*')) { section = 'NET'; currentNet = unquoteToken(t.slice(8).trim()); }
      else if (!u.startsWith('*PADS-PCB*') && !/^\*REMARK\b/.test(u)) { section = 'OTHER'; currentNet = ''; }
      continue;
    }
    if (section === 'PART') {
      const toks = tokenizeQuotedLine(t), ref = toks[0] || '';
      if (ref && !ref.includes('?') && !isUnsafeKey(ref)) applyPartFootprint(ensureNetlistPart(partsMap, ref), toks[1] || '');
    } else if (section === 'NET' && currentNet) {
      for (const tok of t.split(/\s+/).filter(Boolean)) {
        const d = tok.indexOf('.');
        if (d > 0) addNetlistPin(partsMap, pinIndexMap, netConnMap, tok.slice(0, d).trim(), tok.slice(d + 1).trim(), currentNet, '');
      }
    }
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'pads');
}

function parseProtelNetlist(rawText) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map();
  const lines = String(rawText || '').replace(/^\uFEFF/, '').split(/\r?\n/);
  let mode = '', blk = [];
  for (const raw of lines) {
    const t = raw.trim();
    if (!mode) { if (t === '[') { mode = 'P'; blk = []; } else if (t === '(') { mode = 'N'; blk = []; } }
    else if (mode === 'P') {
      if (t === ']') {
        const ref = (blk[0] || '').trim();
        if (ref && !ref.includes('?') && !isUnsafeKey(ref)) {
          const e = ensureNetlistPart(partsMap, ref);
          applyPartFootprint(e, (blk[1] || '').trim());
          const val = (blk[2] || '').trim(), desc = (blk[3] || '').trim();
          if (val && !e.value) e.value = val;
          if (desc && !e.desc) e.desc = desc;
        }
        mode = ''; blk = [];
      } else blk.push(raw);
    } else if (t === ')') {
      const ne = blk.map((l) => l.trim()).filter(Boolean);
      const net = ne.length ? unquoteToken(ne[0]) : '';
      if (net && !isUnsafeKey(net)) {
        for (let j = 1; j < ne.length; j++) {
          const tok = unquoteToken(ne[j].split(/\s+/)[0] || '');
          let d = tok.lastIndexOf('-');
          if (d > 0 && !Object.prototype.hasOwnProperty.call(partsMap, tok.slice(0, d))) {
            const fd = tok.indexOf('-');
            if (fd > 0) d = fd;
          }
          if (d > 0) addNetlistPin(partsMap, pinIndexMap, netConnMap, tok.slice(0, d), tok.slice(d + 1), net, '');
        }
      }
      mode = ''; blk = [];
    } else blk.push(raw);
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'protel');
}

function parseKicadXmlNetlist(rawText) {
  const root = parseSimpleXml(String(rawText || '').replace(/^\uFEFF/, ''), { captureText: true });
  if (!root || String(root.tag || '').toLowerCase() !== 'export') {
    throw new Error('Invalid KiCad XML netlist: expected <export> root element');
  }
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map();
  const cText = (nd, tag) => { const c = xmlChild(nd, tag); return c && typeof c.text === 'string' ? c.text.trim() : ''; };
  const compsNode = xmlChild(root, 'components');
  if (compsNode) {
    for (const comp of xmlChildren(compsNode, 'comp')) {
      const ref = String(comp.attrs?.ref || '').trim();
      if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;
      const e = ensureNetlistPart(partsMap, ref);
      const val = cText(comp, 'value'), desc = cText(comp, 'description');
      if (val && !e.value) e.value = val;
      applyPartFootprint(e, cText(comp, 'footprint'));
      if (desc && !e.desc) e.desc = desc;
      const ls = xmlChild(comp, 'libsource');
      if (ls && ls.attrs) {
        if (ls.attrs.lib && !e.library) e.library = String(ls.attrs.lib).trim();
        if (ls.attrs.part && !e.cell) e.cell = String(ls.attrs.part).trim();
        if (ls.attrs.description && !e.desc) e.desc = String(ls.attrs.description).trim();
      }
      const flds = xmlChild(comp, 'fields');
      if (flds) for (const f of xmlChildren(flds, 'field')) applyPartProperty(e, f.attrs?.name, f.text);
      for (const p of xmlChildren(comp, 'property')) applyPartProperty(e, p.attrs?.name, p.attrs?.value || p.text);
    }
  }
  const netsNode = xmlChild(root, 'nets');
  if (netsNode) {
    for (const netNode of xmlChildren(netsNode, 'net')) {
      const netName = String(netNode.attrs?.name || '').trim();
      if (!netName || isUnsafeKey(netName)) continue;
      for (const nd of xmlChildren(netNode, 'node')) {
        addNetlistPin(partsMap, pinIndexMap, netConnMap, nd.attrs?.ref, nd.attrs?.pin, netName, nd.attrs?.pinfunction || '');
      }
    }
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'kicad_xml');
}

function parseSpiceNetlist(rawText) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map();
  const logical = [];
  for (const raw of String(rawText || '').replace(/^\uFEFF/, '').split(/\r?\n/)) {
    const t = raw.trim();
    if (!t || t[0] === '*' || t[0] === ';') continue;
    if (t[0] === '+' && logical.length) logical[logical.length - 1] += ' ' + t.slice(1).trim();
    else logical.push(t);
  }
  const subcktPorts = new Map(), topCards = [];
  let subDepth = 0;
  for (let i = 0; i < logical.length; i++) {
    let line = logical[i];
    const si = findUnquotedChar(line, ';');
    if (si >= 0) line = line.slice(0, si).trim();
    const di = line.search(/\s\$/);
    if (di >= 0) line = line.slice(0, di).trim();
    if (!line) continue;
    const low = line.toLowerCase();
    if (low === '.end' || /^\.end\s/.test(low)) break;
    if (/^\.subckt\b/.test(low)) {
      subDepth++;
      const toks = tokenizeQuotedLine(line);
      if (toks.length >= 2) {
        const ports = [];
        for (let t = 2; t < toks.length && !/^params:/i.test(toks[t]) && !toks[t].includes('='); t++) ports.push(toks[t]);
        subcktPorts.set(toks[1].toLowerCase(), ports);
      }
      continue;
    }
    if (/^\.ends\b/.test(low)) { if (subDepth > 0) subDepth--; continue; }
    if (line[0] === '.' || subDepth > 0) continue;
    topCards.push({ line, isFirst: i === 0 });
  }
  for (const { line, isFirst } of topCards) {
    const toks = tokenizeQuotedLine(line);
    if (toks.length < 3) continue;
    const ref = toks[0];
    if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;
    const kind = ref[0].toUpperCase(), pos = [];
    for (let t = 1; t < toks.length && !/^params:/i.test(toks[t]); t++) if (!toks[t].includes('=')) pos.push(toks[t]);
    let nodes = [], ports = [], val = '', cell = '';
    if (kind === 'R' || kind === 'C' || kind === 'L') { if (pos.length < 3) continue; nodes = pos.slice(0, 2); val = pos.slice(2).join(' '); }
    else if (kind === 'D') { if (pos.length < 3) continue; nodes = pos.slice(0, 2); ports = ['A', 'K']; val = cell = pos[2]; }
    else if (kind === 'V' || kind === 'I') { if (pos.length < (isFirst ? 3 : 2)) continue; nodes = pos.slice(0, 2); ports = ['+', '-']; val = pos.slice(2).join(' '); }
    else if (kind === 'Q') { if (pos.length < 4) continue; const k = pos.length >= 5 && !/^[0-9.]/.test(pos[4]) ? 4 : 3; nodes = pos.slice(0, k); ports = k === 4 ? ['C', 'B', 'E', 'S'] : ['C', 'B', 'E']; val = cell = pos[k] || ''; }
    else if (kind === 'J') { if (pos.length < 4) continue; nodes = pos.slice(0, 3); ports = ['D', 'G', 'S']; val = cell = pos[3] || ''; }
    else if (kind === 'M') { if (pos.length < 4) continue; const k = pos.length >= 5 ? 4 : 3; nodes = pos.slice(0, k); ports = k === 4 ? ['D', 'G', 'S', 'B'] : ['D', 'G', 'S']; val = cell = pos[k] || ''; }
    else if ('EGSWT'.includes(kind)) { if (pos.length < 5) continue; nodes = pos.slice(0, 4); val = pos.slice(4).join(' '); }
    else if (kind === 'X') { if (pos.length < 2) continue; const sn = pos[pos.length - 1]; nodes = pos.slice(0, -1); ports = subcktPorts.get(sn.toLowerCase()) || []; cell = val = sn; }
    else continue;
    const e = ensureNetlistPart(partsMap, ref);
    if (val && !e.value) e.value = val;
    if (cell && !e.cell) e.cell = cell;
    for (let p = 0; p < nodes.length; p++) addNetlistPin(partsMap, pinIndexMap, netConnMap, ref, String(p + 1), nodes[p], ports[p] || '');
  }
  return finalizeNetlistMaps(partsMap, netConnMap, 'spice');
}

function parseAllegroDatNetlist(textOrBundle) {
  const partsMap = Object.create(null), pinIndexMap = new Map(), netConnMap = new Map(), warnings = [];
  let pstxnetText = '', pstxprtText = '', pstchipText = '';
  const assign = (name, raw) => {
    const t = String(raw || '').replace(/^\uFEFF/, '');
    if (!t.trim()) return;
    const low = String(name || '').toLowerCase();
    if (/^\s*FILE_TYPE\s*=\s*EXPANDEDNETLIST\b/im.test(t) || low.endsWith('pstxnet.dat') || (/^\s*NET_NAME\b/m.test(t) && /^\s*NODE_NAME\b/m.test(t))) pstxnetText = t;
    else if (/^\s*FILE_TYPE\s*=\s*EXPANDEDPARTLIST\b/im.test(t) || low.endsWith('pstxprt.dat') || /^\s*PART_NAME\b/m.test(t)) pstxprtText = t;
    else if (/^\s*FILE_TYPE\s*=\s*LIBRARY_PARTS\b/im.test(t) || low.endsWith('pstchip.dat') || /^\s*primitive\s+['"]/im.test(t)) pstchipText = t;
  };
  if (typeof textOrBundle === 'string') assign('', textOrBundle);
  else if (textOrBundle instanceof Map) for (const [k, v] of textOrBundle.entries()) assign(k, v);
  else if (textOrBundle && typeof textOrBundle === 'object') for (const [k, v] of Object.entries(textOrBundle)) assign(k, v);

  const chipPrims = new Map();
  if (pstchipText) {
    let cur = null, sec = '', curPort = '';
    for (const raw of stripOrcadComments(pstchipText).split(/\r?\n/)) {
      const l = raw.trim();
      if (!l) continue;
      if (/^END\.\s*$/i.test(l)) break;
      const mp = l.match(/^primitive\s+['"]([^'"]+)['"]\s*;?/i);
      if (mp) { cur = Object.assign(createEmptyNetlistPart(), { pins: [] }); chipPrims.set(mp[1].trim().toLowerCase(), cur); sec = curPort = ''; continue; }
      if (/^end_primitive\b/i.test(l)) { cur = null; sec = curPort = ''; continue; }
      if (!cur) continue;
      if (/^pin\b/i.test(l)) { sec = 'pin'; curPort = ''; continue; }
      if (/^end_pin\b/i.test(l)) { sec = curPort = ''; continue; }
      if (/^body\b/i.test(l)) { sec = 'body'; continue; }
      if (/^end_body\b/i.test(l)) { sec = ''; continue; }
      if (sec === 'pin') {
        const mPort = l.match(/^['"]([^'"]+)['"]\s*:/);
        if (mPort) { curPort = mPort[1].trim(); continue; }
        const mNum = l.match(/^PIN_NUMBER\s*=\s*['"]\(?([^)'"]+)\)?['"]/i);
        if (mNum) for (const pn of mNum[1].split(/[,\s]+/).filter(Boolean)) cur.pins.push({ pin: pn, port: curPort });
      } else if (sec === 'body') {
        const mkv = l.match(/^([A-Za-z0-9_]+)\s*=\s*['"]([^'"]*)['"]/);
        if (mkv) applyPartProperty(cur, mkv[1], mkv[2]);
      }
    }
  }

  const registerDatPart = (lineText) => {
    const toks = tokenizeQuotedLine(lineText.replace(/:$/, ''));
    const ref = toks[0] || '', primName = (toks[1] || '').replace(/:$/, '');
    if (!ref || ref.includes('?') || isUnsafeKey(ref)) return '';
    const e = ensureNetlistPart(partsMap, ref);
    if (primName && !e.cell) e.cell = primName;
    const prim = primName ? chipPrims.get(primName.toLowerCase()) : null;
    if (prim) {
      if (prim.package && !e.package) e.package = prim.package;
      if (prim.value && !e.value) e.value = prim.value;
      if (prim.mpn && !e.mpn) e.mpn = prim.mpn;
      if (prim.tolerance && !e.tolerance) e.tolerance = prim.tolerance;
      if (prim.desc && !e.desc) e.desc = prim.desc;
      for (const p of prim.pins) addNetlistPin(partsMap, pinIndexMap, netConnMap, ref, p.pin, '', p.port);
    }
    return ref;
  };

  if (pstxprtText) {
    let expectPart = false, curRef = '';
    for (const raw of stripOrcadComments(pstxprtText).split(/\r?\n/)) {
      const l = raw.trim();
      if (!l) continue;
      if (/^END\.\s*$/i.test(l)) break;
      if (/^PART_NAME\b/i.test(l)) {
        const rest = l.replace(/^PART_NAME\b/i, '').trim();
        if (rest) { curRef = registerDatPart(rest); expectPart = false; } else expectPart = true;
        continue;
      }
      if (expectPart) { expectPart = false; curRef = registerDatPart(l); continue; }
      if (curRef && Object.prototype.hasOwnProperty.call(partsMap, curRef)) {
        const mkv = l.match(/^([A-Za-z0-9_]+)\s*=\s*['"]([^'"]*)['"]/);
        if (mkv) applyPartProperty(partsMap[curRef], mkv[1], mkv[2]);
      }
    }
  }

  if (pstxnetText) {
    let curNet = '', expectNet = false, pending = null;
    const flush = () => {
      if (pending && curNet) addNetlistPin(partsMap, pinIndexMap, netConnMap, pending.ref, pending.pin, curNet, pending.port);
      pending = null;
    };
    for (const raw of stripOrcadComments(pstxnetText).split(/\r?\n/)) {
      const l = raw.trim();
      if (!l) continue;
      if (/^END\.\s*$/i.test(l)) { flush(); break; }
      if (/^NET_NAME\b/i.test(l)) {
        flush();
        const rest = l.replace(/^NET_NAME\b/i, '').trim();
        if (rest) { curNet = unquoteToken(rest.replace(/[:;]$/, '')); expectNet = false; } else expectNet = true;
        continue;
      }
      if (expectNet) { expectNet = false; curNet = unquoteToken(l.replace(/[:;]$/, '')); continue; }
      if (/^NODE_NAME\b/i.test(l)) {
        flush();
        const toks = tokenizeQuotedLine(l.replace(/^NODE_NAME\b/i, '').trim());
        if (toks.length >= 2) pending = { ref: toks[0], pin: toks[1], port: '' };
        continue;
      }
      if (pending) {
        const mp = l.match(/^['"]([^'"]+)['"]\s*:\s*;?/);
        if (mp && !pending.port) pending.port = mp[1].trim();
        if (l.endsWith(';')) flush();
      }
    }
    flush();
  }

  if (!pstxnetText) warnings.push({ code: 'ALLEGRO_DAT_MISSING_NET', message: 'Allegro .dat bundle missing pstxnet.dat.' });
  if (!pstxprtText && !pstchipText) warnings.push({ code: 'ALLEGRO_DAT_MISSING_META', message: 'Allegro .dat input missing pstxprt.dat/pstchip.dat.' });
  return finalizeNetlistMaps(partsMap, netConnMap, 'allegro_dat', warnings);
}

const NETLIST_PARSER_REGISTRY = Object.freeze([
  {
    id: 'edif',
    label: 'EDIF 2.0.0',
    extensions: ['.edn', '.edf'],
    detect: (trimmed) => /^\(\s*edif\b/i.test(trimmed),
    parse: async (text, ctx) => await parseEdifText(text, ctx?.fileName || 'netlist.edn'),
  },
  {
    id: 'kicad',
    label: 'KiCad S-Expression',
    extensions: ['.net'],
    detect: (trimmed) => /^\(\s*export\b/i.test(trimmed),
    parse: (text) => parseKicadSexprNetlist(text),
  },
  {
    id: 'kicad_xml',
    label: 'KiCad XML',
    extensions: ['.xml'],
    detect: (trimmed) => isKicadXmlText(trimmed),
    parse: (text) => parseKicadXmlNetlist(text),
  },
  {
    id: 'pads',
    label: 'PADS ASCII',
    extensions: ['.asc', '.net'],
    detect: (trimmed) =>
      /^\*PADS-PCB\*/im.test(trimmed) || (/^\*PART\*/im.test(trimmed) && /^\*NET\*/im.test(trimmed)),
    parse: (text) => parsePadsNetlist(text),
  },
  {
    id: 'cadstar',
    label: 'CADSTAR',
    extensions: ['.frp', '.net'],
    detect: (trimmed) =>
      /^\.HEA\b/m.test(trimmed) || (/^\.ADD_COM\b/m.test(trimmed) && /^\.ADD_TER\b/m.test(trimmed)),
    parse: (text) => parseCadstarNetlist(text),
  },
  {
    id: 'allegro_dat',
    label: 'Cadence Allegro .dat',
    extensions: ['.dat'],
    detect: (trimmed) => isAllegroDatText(trimmed),
    parse: (text, ctx) => parseAllegroDatNetlist(ctx?.bundleFiles || text),
  },
  {
    id: 'allegro',
    label: 'Allegro Third-Party',
    extensions: ['.tel', '.txt', '.net'],
    detect: (trimmed) => /^\$PACKAGES\b/m.test(trimmed) || /^\$NETS\b/m.test(trimmed),
    parse: (text, ctx) => parseAllegroNetlist(text, ctx?.deviceFilesMap || null),
  },
  {
    id: 'ipcd356',
    label: 'IPC-D-356',
    extensions: ['.d356', '.356', '.ipc'],
    detect: (trimmed) =>
      /^P\s+VER\s+IPC-D-356/im.test(trimmed) ||
      (/^P\s+(?:UNITS\s+CUST|JOB|CODE|NNAME)/im.test(trimmed) && /^(?:317|327|367)/m.test(trimmed)) ||
      (/^3[126]7.{24,}/m.test(trimmed) && /^999\b/m.test(trimmed)),
    parse: (text) => parseIpcD356Text(text),
  },
  {
    id: 'protel',
    label: 'Protel / Altium ASCII',
    extensions: ['.net', '.asc', '.txt'],
    detect: (trimmed) => isProtelNetlistText(trimmed),
    parse: (text) => parseProtelNetlist(text),
  },
  {
    id: 'orcadpcb2',
    label: 'OrCAD PCB II',
    extensions: ['.net'],
    detect: (trimmed) => /^\(\s*(?:\{[^}]*\}\s*)?\(/s.test(trimmed),
    parse: (text) => parseOrcadPcb2Netlist(text),
  },
  {
    id: 'spice',
    label: 'SPICE',
    extensions: ['.cir', '.sp', '.spi'],
    detect: (trimmed, fileName) => isSpiceNetlistText(trimmed, fileName),
    parse: (text) => parseSpiceNetlist(text),
  },
]);

const NETLIST_PARSER_BY_ID = new Map(NETLIST_PARSER_REGISTRY.map((entry) => [entry.id, entry]));

function detectNetlistFormat(rawText, fileName = '') {
  const text = String(rawText || '').replace(/^\uFEFF/, '');
  const trimmed = text.trimStart();
  if (!trimmed) return null;
  for (let i = 0; i < NETLIST_PARSER_REGISTRY.length; i++) {
    const entry = NETLIST_PARSER_REGISTRY[i];
    if (entry.detect(trimmed, fileName)) return entry.id;
  }
  return null;
}

async function inspectNetlistZip(buf) {
  const bytes = new Uint8Array(buf);
  if (bytes.length < 4 || bytes[0] !== 0x50 || bytes[1] !== 0x4b || bytes[2] !== 0x03 || bytes[3] !== 0x04) {
    return null;
  }
  const zip = await parseZip(buf);
  const validNames = zip.names.filter(
    (n) => n && !n.endsWith('/') && !n.startsWith('__MACOSX/') && !n.includes('/._') && !n.startsWith('._')
  );
  // Skip ODB++ archives
  if (validNames.some((n) => n.toLowerCase() === 'matrix/matrix' || n.toLowerCase().endsWith('/matrix/matrix'))) {
    return null;
  }

  // Check for Cadence Allegro .dat triptych (pstxnet.dat, pstxprt.dat, pstchip.dat)
  const datNames = validNames.filter((n) => /\.dat$/i.test(n));
  if (datNames.length) {
    const bundleFiles = new Map();
    let primaryName = '';
    let primaryText = '';
    for (const dn of datNames) {
      const text = await zip.readText(dn);
      if (detectNetlistFormat(text, dn) === 'allegro_dat') {
        const base = dn.split('/').pop().toLowerCase();
        bundleFiles.set(base, text);
        if (!primaryName || base === 'pstxnet.dat') {
          primaryName = dn;
          primaryText = text;
        }
      }
    }
    if (bundleFiles.size > 0) {
      return { format: 'allegro_dat', text: primaryText, entryName: primaryName, bundleFiles };
    }
  }

  // Prefer top-level text/netlist files outside devices/
  const candidates = validNames.filter((n) => {
    const low = n.toLowerCase();
    if (low.includes('devices/')) return false;
    return /\.(txt|tel|edn|edf|net|frp|asc|d356|356|ipc|xml|cir|sp|spi|dat)$/i.test(low);
  });
  for (const name of candidates) {
    const text = await zip.readText(name);
    const fmt = detectNetlistFormat(text, name);
    if (fmt) {
      let deviceFilesMap = null;
      if (fmt === 'allegro') {
        deviceFilesMap = new Map();
        for (const dn of validNames) {
          const low = dn.toLowerCase();
          if (low.includes('devices/') && low.endsWith('.txt')) {
            const base = dn.split('/').pop().replace(/\.txt$/i, '').toLowerCase();
            if (base) {
              const dtext = await zip.readText(dn);
              if (dtext) deviceFilesMap.set(base, dtext);
            }
          }
        }
      }
      return { format: fmt, text, entryName: name, deviceFilesMap };
    }
  }
  return null;
}

async function isNetlistFile(file) {
  if (!file) return false;
  if (file.isNetlistBundle && Array.isArray(file.files) && file.files.length > 0) return true;
  if (!file.name) return false;
  try {
    const low = file.name.toLowerCase();
    if (low.endsWith('.zip')) {
      const buf = await file.arrayBuffer();
      return Boolean(await inspectNetlistZip(buf));
    }
    if (/\.(edn|edf|net|frp|asc|tel|d356|356|ipc|cir|sp|spi)$/i.test(low)) return true;
    if (/\.(txt|xml|dat)$/i.test(low)) {
      const text = await file.text();
      return detectNetlistFormat(text, file.name) !== null;
    }
    return false;
  } catch (err) {
    if (isResourceLimitError(err)) throw err;
    return false;
  }
}

async function parseNetlistFile(file) {
  const fileName = file?.name || 'netlist';
  if (file && file.isNetlistBundle && Array.isArray(file.files)) {
    const bundleFiles = new Map();
    for (const f of file.files) {
      if (!f || typeof f.text !== 'function') continue;
      const base = String(f.name || '').split('/').pop().toLowerCase();
      bundleFiles.set(base || `file_${bundleFiles.size}`, await f.text());
    }
    const fmt = file.format || 'allegro_dat';
    const adapter = NETLIST_PARSER_BY_ID.get(fmt);
    if (!adapter) throw new Error(`Unsupported netlist bundle format: ${fmt}`);
    return await adapter.parse('', { fileName, bundleFiles });
  }

  const low = fileName.toLowerCase();
  if (low.endsWith('.zip')) {
    const buf = await file.arrayBuffer();
    const inspected = await inspectNetlistZip(buf);
    if (!inspected) {
      throw new Error(`No supported netlist found in archive: ${fileName}`);
    }
    const adapter = NETLIST_PARSER_BY_ID.get(inspected.format);
    if (adapter) {
      return await adapter.parse(inspected.text, {
        fileName: inspected.entryName || fileName,
        deviceFilesMap: inspected.deviceFilesMap || null,
        bundleFiles: inspected.bundleFiles || null,
      });
    }
  }

  const text = await file.text();
  const fmt = detectNetlistFormat(text, fileName);
  const adapter = fmt ? NETLIST_PARSER_BY_ID.get(fmt) : null;
  if (adapter) {
    return await adapter.parse(text, { fileName });
  }
  throw new Error(`Unsupported or unrecognized netlist format: ${fileName}`);
}

const parseEdifFile = parseNetlistFile;

// ─────────────────────────────────────────────────────────────────────────────
// 5. BOM XLSX Parser (JS port of load_bom_from_xlsx in crossprobe.py)
// ─────────────────────────────────────────────────────────────────────────────

function expandRefdesList(spec) {
  const out = [];
  for (const part of String(spec || '').split(/[,;\s]+/)) {
    const token = part.trim();
    if (!token) continue;
    const m = token.match(/^([A-Za-z_]+)(\d+)-([A-Za-z_]+)?(\d+)$/);
    if (m) {
      const p1 = m[1];
      const p2 = m[3] || p1;
      if (p1 === p2) {
        const n1 = parseInt(m[2], 10);
        const n2 = parseInt(m[4], 10);
        const lo = Math.min(n1, n2);
        const hi = Math.max(n1, n2);
        if (hi - lo > MAX_REFDES_RANGE) {
          throw new Error(`BOM RefDes range exceeds safety limit (${MAX_REFDES_RANGE}).`);
        }
        if (out.length + (hi - lo + 1) > MAX_TOTAL_REFDES) {
          throw new Error(`BOM RefDes count exceeds safety limit (${MAX_TOTAL_REFDES}).`);
        }
        for (let idx = lo; idx <= hi; idx++) out.push(`${p1}${idx}`);
        continue;
      }
    }
    if (out.length + 1 > MAX_TOTAL_REFDES) {
      throw new Error(`BOM RefDes count exceeds safety limit (${MAX_TOTAL_REFDES}).`);
    }
    out.push(token);
  }
  return out;
}

function colIdxFromRef(cellRef) {
  const m = String(cellRef || '').match(/^([A-Za-z]+)/);
  if (!m) return 0;
  const letters = m[1].toUpperCase();
  if (letters.length > 3) {
    throw new Error(`BOM XLSX column reference "${letters.slice(0, 16)}" exceeds safety limit (${MAX_XLSX_COLS} columns).`);
  }
  let acc = 0;
  for (let i = 0; i < letters.length; i++) {
    acc = acc * 26 + (letters.charCodeAt(i) - 64);
  }
  const idx = acc - 1;
  if (idx < 0 || idx >= MAX_XLSX_COLS) {
    throw new Error(`BOM XLSX column reference "${letters}" exceeds safety limit (${MAX_XLSX_COLS} columns).`);
  }
  return idx;
}

function isBomRefHeader(norm, compact) {
  if (!norm) return false;
  if (norm.includes('designator')) return true;
  if (norm.includes('refdes') || compact === 'refdes' || compact === 'refdesig') return true;
  if (!norm.includes('cross') && /\breference(?:s|\s*designators?)?\b/i.test(norm)) return true;
  if (/^ref\.?$/i.test(norm) || compact === 'ref' || compact === 'refs') return true;
  return false;
}

function isBomDnpHeader(norm, compact) {
  if (!norm) return false;
  return (
    compact === 'dnp' ||
    compact === 'dni' ||
    compact === 'nm' ||
    compact === 'nostuff' ||
    compact === 'status' ||
    norm.includes('do not populate') ||
    norm.includes('do not place') ||
    norm.includes('do not install') ||
    norm.includes('no mount') ||
    norm.includes('no stuff') ||
    norm.includes('dnp') ||
    norm.includes('dni') ||
    norm.includes('populat') ||
    norm.includes('fitted') ||
    compact === 'fit' ||
    norm.includes('mount') ||
    norm.includes('install') ||
    norm.includes('stuff') ||
    norm.includes('exclude')
  );
}

function parseBomStatusValue(headerNorm, rawVal) {
  const v = String(rawVal || '').trim().toLowerCase();
  if (!v) return '';
  const isNegativeHeader =
    headerNorm.includes('dnp') ||
    headerNorm.includes('dni') ||
    headerNorm.includes('do not') ||
    headerNorm.includes('no mount') ||
    headerNorm.includes('no stuff') ||
    headerNorm.includes('nostuff') ||
    headerNorm.includes('unpop') ||
    headerNorm.includes('exclude') ||
    headerNorm.includes('omit') ||
    headerNorm === 'nm';

  const explicitDnpVals = new Set([
    'dnp', 'dni', 'nm', 'nf', 'nc', 'nostuff', 'no stuff',
    'do not populate', 'do not place', 'do not install',
    'not populated', 'not fitted', 'not mounted', 'not installed',
    'unpopulated', 'unstuffed', 'omit', 'exclude', 'excluded',
  ]);
  const explicitPopVals = new Set([
    'populated', 'pop', 'fitted', 'fit', 'mounted', 'mount',
    'installed', 'stuffed', 'std', 'standard', 'ok',
  ]);
  const truthyVals = new Set(['yes', 'y', 'true', '1', 'x']);
  const falsyVals = new Set(['no', 'n', 'false', '0']);

  if (explicitDnpVals.has(v)) return 'DNP';
  if (explicitPopVals.has(v)) return 'POPULATED';
  if (isNegativeHeader) {
    if (truthyVals.has(v)) return 'DNP';
    if (falsyVals.has(v)) return 'POPULATED';
  } else {
    if (falsyVals.has(v)) return 'DNP';
    if (truthyVals.has(v)) return 'POPULATED';
  }
  return '';
}

function findBomHeaderSpec(rows) {
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    let hasHeader = false;
    for (const val of row.values()) {
      const norm = String(val || '').trim().toLowerCase();
      const compact = norm.replace(/[^a-z0-9]/g, '');
      if (isBomRefHeader(norm, compact)) {
        hasHeader = true;
        break;
      }
    }
    if (hasHeader) {
      const colMap = {};
      let dnpHeaderNorm = '';
      const sortedCols = Array.from(row.keys()).sort((a, b) => a - b);
      for (const ci of sortedCols) {
        const norm = String(row.get(ci) || '').trim().toLowerCase();
        const compact = norm.replace(/[^a-z0-9]/g, '');
        if (colMap.refdes === undefined && isBomRefHeader(norm, compact)) {
          colMap.refdes = ci;
        } else if (
          colMap.mpn === undefined &&
          (norm.includes('generic') ||
            norm.includes('mpn') ||
            norm.includes('mfr part') ||
            norm.includes('mfg part') ||
            norm.includes('manufacturer part'))
        ) {
          colMap.mpn = ci;
        } else if (
          colMap.partNum === undefined &&
          !norm.includes('generic') &&
          (norm.includes('part number') || norm.includes('part no') || compact === 'partnum' || compact === 'pn')
        ) {
          colMap.partNum = ci;
        } else if (
          colMap.mfg === undefined &&
          !norm.includes('part') &&
          (norm.includes('manufacturer') || norm.includes('mfg') || norm.includes('mfr'))
        ) {
          colMap.mfg = ci;
        } else if (colMap.desc === undefined && (norm.includes('description') || compact === 'desc')) {
          colMap.desc = ci;
        } else if (colMap.value === undefined && (norm.includes('value') || compact === 'val' || norm === 'comment')) {
          colMap.value = ci;
        } else if (
          colMap.pkg === undefined &&
          (norm.includes('footprint') || norm.includes('package') || compact === 'pkg' || norm.includes('case'))
        ) {
          colMap.pkg = ci;
        } else if (colMap.dnp === undefined && isBomDnpHeader(norm, compact)) {
          colMap.dnp = ci;
          dnpHeaderNorm = norm;
        }
      }
      if (colMap.refdes !== undefined) return { headerIdx: i, colMap, dnpHeaderNorm };
    }
  }
  return null;
}

function parseBomRows(rows) {
  const spec = findBomHeaderSpec(rows);
  if (!spec) return null;
  const { headerIdx, colMap, dnpHeaderNorm } = spec;

  const out = Object.create(null);
  for (let i = headerIdx + 1; i < rows.length; i++) {
    const row = rows[i];
    const refdesVal = row.get(colMap.refdes);
    if (!refdesVal) continue;
    const refs = expandRefdesList(refdesVal);
    if (!refs.length) continue;
    const partNum = colMap.partNum !== undefined ? (row.get(colMap.partNum) || '') : '';
    let mpn = colMap.mpn !== undefined ? (row.get(colMap.mpn) || '') : '';
    if (!mpn && partNum) mpn = partNum;
    const val = colMap.value !== undefined ? (row.get(colMap.value) || '') : '';
    const desc = colMap.desc !== undefined ? (row.get(colMap.desc) || '') : '';
    const mfg = colMap.mfg !== undefined ? (row.get(colMap.mfg) || '') : '';
    const explicitPkg = colMap.pkg !== undefined ? (row.get(colMap.pkg) || '') : '';
    const rawDnp = colMap.dnp !== undefined ? (row.get(colMap.dnp) || '') : '';
    const parsedStatus = colMap.dnp !== undefined ? parseBomStatusValue(dnpHeaderNorm, rawDnp) : '';
    const tolM = desc.match(/\b(\d+(?:\.\d+)?%)(?=\s|$|[,;)])/);
    const voltM = desc.match(/\b(\d+(?:\.\d+)?V)\b/i);
    const pkgM = desc.match(/\b(0201|0402|0603|0805|1206|SOT\d+|WSON-\d+|SC\d+)\b/i);

    for (const ref of refs) {
      if (isUnsafeKey(ref)) continue;
      out[ref] = {
        mpn,
        mfg,
        value: val,
        tolerance: tolM ? tolM[1] : '',
        voltage: voltM ? voltM[1].toUpperCase() : '',
        dielectric: '',
        package: explicitPkg || (pkgM ? pkgM[1].toUpperCase() : ''),
        desc,
        status: parsedStatus || 'POPULATED',
        block: '',
        library: '',
        cell: '',
        in_bom: true,
        in_edif: false,
        pin_count: 0,
      };
    }
  }
  return out;
}

function detectBomDelimiter(text, fileName = '') {
  const lowName = String(fileName || '').toLowerCase();
  if (lowName.endsWith('.tsv')) return '\t';
  const sample = String(text || '').split(/\r?\n/).slice(0, 10).join('\n');
  const commas = (sample.match(/,/g) || []).length;
  const tabs = (sample.match(/\t/g) || []).length;
  const semis = (sample.match(/;/g) || []).length;
  if (tabs > commas && tabs >= semis) return '\t';
  if (commas === 0 && semis > 0) return ';';
  return ',';
}

function parseDelimitedRows(rawText, delimiter, maxRows = MAX_XLSX_ROWS) {
  const text = String(rawText || '').replace(/^\uFEFF/, '');
  const rows = [];
  let rowMap = new Map();
  let colIdx = 0;
  let cur = '';
  let inQuote = false;
  let totalCells = 0;
  const truncateAtLimit = maxRows < MAX_XLSX_ROWS;

  const pushCell = () => {
    totalCells++;
    if (totalCells > MAX_XLSX_CELLS) {
      throw new Error(`BOM delimited cell count exceeds safety limit (${MAX_XLSX_CELLS}).`);
    }
    const trimmed = cur.trim();
    if (trimmed !== '') {
      rowMap.set(colIdx, trimmed);
    }
    colIdx++;
    cur = '';
  };

  const pushRow = () => {
    if (rowMap.size) {
      rows.push(rowMap);
      if (truncateAtLimit && rows.length >= maxRows) {
        rowMap = new Map();
        colIdx = 0;
        return true;
      }
      if (rows.length > MAX_XLSX_ROWS) {
        throw new Error(`BOM delimited row count exceeds safety limit (${MAX_XLSX_ROWS}).`);
      }
    }
    rowMap = new Map();
    colIdx = 0;
    return false;
  };

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuote) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuote = false;
        }
      } else {
        cur += ch;
      }
    } else if (ch === '"' && cur.length === 0) {
      inQuote = true;
    } else if (ch === delimiter) {
      pushCell();
    } else if (ch === '\r' || ch === '\n') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      pushCell();
      if (pushRow()) break;
    } else {
      cur += ch;
    }
  }
  if ((cur.length > 0 || colIdx > 0) && (!truncateAtLimit || rows.length < maxRows)) {
    pushCell();
    pushRow();
  }
  return rows;
}

async function parseBomDelimitedFile(file) {
  const buf = await file.arrayBuffer();
  const text = decodeCczBytes(new Uint8Array(buf)).replace(/^\uFEFF/, '');
  const delimiter = detectBomDelimiter(text, file?.name);
  const rows = parseDelimitedRows(text, delimiter);
  return parseBomRows(rows) || {};
}

async function parseBomCsvFile(file) {
  return await parseBomDelimitedFile(file);
}

async function parseBomXlsxFile(file) {
  const lowName = String(file?.name || '').toLowerCase();
  if (lowName.endsWith('.csv') || lowName.endsWith('.tsv')) {
    return await parseBomDelimitedFile(file);
  }
  const buf = await file.arrayBuffer();
  const zip = await parseZip(buf);
  const parser = new DOMParser();

  const shared = [];
  const ssXml = await zip.readText('xl/sharedStrings.xml');
  if (ssXml) {
    const doc = parser.parseFromString(ssXml, 'application/xml');
    const sis = doc.getElementsByTagName('si');
    for (let i = 0; i < sis.length; i++) {
      const ts = sis[i].getElementsByTagName('t');
      let txt = '';
      for (let j = 0; j < ts.length; j++) txt += ts[j].textContent || '';
      shared.push(txt);
    }
  }

  const sheetNames = zip.names
    .filter((n) => n.startsWith('xl/worksheets/') && n.endsWith('.xml'))
    .sort((a, b) => {
      const ma = a.match(/sheet(\d+)\.xml$/i);
      const mb = b.match(/sheet(\d+)\.xml$/i);
      if (ma && mb) return parseInt(ma[1], 10) - parseInt(mb[1], 10);
      if (ma) return -1;
      if (mb) return 1;
      return a.localeCompare(b);
    });
  if (!sheetNames.length) return {};

  for (const sheetName of sheetNames) {
    const sheetXml = await zip.readText(sheetName);
    if (!sheetXml) continue;
    const sdoc = parser.parseFromString(sheetXml, 'application/xml');
    const rowEls = sdoc.getElementsByTagName('row');
    if (rowEls.length > MAX_XLSX_ROWS) {
      throw new Error(`BOM XLSX row count exceeds safety limit (${MAX_XLSX_ROWS}).`);
    }
    const rows = [];
    let totalCells = 0;

    for (let i = 0; i < rowEls.length; i++) {
      const rowMap = new Map();
      const cEls = rowEls[i].getElementsByTagName('c');
      totalCells += cEls.length;
      if (totalCells > MAX_XLSX_CELLS) {
        throw new Error(`BOM XLSX cell count exceeds safety limit (${MAX_XLSX_CELLS}).`);
      }
      for (let j = 0; j < cEls.length; j++) {
        const c = cEls[j];
        const idx = colIdxFromRef(c.getAttribute('r') || '');
        const t = c.getAttribute('t');
        const vEl = c.getElementsByTagName('v')[0];
        const isEl = c.getElementsByTagName('is')[0];
        let val = '';
        if (vEl && vEl.textContent !== null) {
          val = t === 's' ? (shared[parseInt(vEl.textContent, 10)] || '') : vEl.textContent;
        } else if (isEl) {
          const ts = isEl.getElementsByTagName('t');
          for (let k = 0; k < ts.length; k++) val += ts[k].textContent || '';
        }
        rowMap.set(idx, val.trim());
      }
      if (rowMap.size) {
        rows.push(rowMap);
      }
    }

    const parsed = parseBomRows(rows);
    if (parsed && Object.keys(parsed).length > 0) {
      return parsed;
    }
  }
  return {};
}

async function parseBomFile(file) {
  if (!file) return {};
  const lowName = String(file.name || '').toLowerCase();
  if (lowName.endsWith('.csv') || lowName.endsWith('.tsv')) {
    return await parseBomDelimitedFile(file);
  }
  return await parseBomXlsxFile(file);
}

// ─────────────────────────────────────────────────────────────────────────────
// 6. Schematic PDF Renderer & Hotspot Extractor (vendored offline pdf.js)
// ─────────────────────────────────────────────────────────────────────────────

function normalizeNetKey(name) {
  return String(name || '').replace(/[^A-Za-z0-9]/g, '').toUpperCase();
}

function loadClassicScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src;
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error(`Failed to load script: ${src}`));
    document.head.appendChild(s);
  });
}

let pdfjsPromise = null;
async function loadPdfJs() {
  if (!pdfjsPromise) {
    const isEmbeddedOrFile =
      (global.__PDFJS_LIB_SRC__ && global.__PDFJS_WORKER_SRC__) ||
      (typeof location !== 'undefined' &&
        (location.protocol === 'file:' || location.protocol === 'data:' || location.protocol === 'blob:'));
    if (isEmbeddedOrFile) {
      pdfjsPromise = (async () => {
        if (!global.__PDFJS_LIB_SRC__ || !global.__PDFJS_WORKER_SRC__) {
          await loadClassicScript('./vendor/pdf.filemode.js');
        }
        const workerBlobUrl = URL.createObjectURL(
          new Blob([global.__PDFJS_WORKER_SRC__], { type: 'text/javascript' })
        );
        const workerMod = await import(workerBlobUrl);
        globalThis.pdfjsWorker = workerMod;
        const libBlobUrl = URL.createObjectURL(
          new Blob([global.__PDFJS_LIB_SRC__], { type: 'text/javascript' })
        );
        const mod = await import(libBlobUrl);
        mod.GlobalWorkerOptions.workerSrc = workerBlobUrl;
        return mod;
      })();
    } else {
      const baseUrl = typeof location !== 'undefined' ? location.href : '';
      const libUrl = new URL('./vendor/pdf.min.mjs', baseUrl).href;
      const workerUrl = new URL('./vendor/pdf.worker.min.mjs', baseUrl).href;
      pdfjsPromise = import(libUrl).then((mod) => {
        mod.GlobalWorkerOptions.workerSrc = workerUrl;
        return mod;
      });
    }
  }
  return pdfjsPromise;
}

// ─────────────────────────────────────────────────────────────────────────────
// 6b. Offline Vector Schematic Analyzer (Wires, Hidden Nets & Component Pins)
// ─────────────────────────────────────────────────────────────────────────────

function mulPdfMat(m1, m2) {
  return [
    m1[0] * m2[0] + m1[2] * m2[1],
    m1[1] * m2[0] + m1[3] * m2[1],
    m1[0] * m2[2] + m1[2] * m2[3],
    m1[1] * m2[2] + m1[3] * m2[3],
    m1[0] * m2[4] + m1[2] * m2[5] + m1[4],
    m1[1] * m2[4] + m1[3] * m2[5] + m1[5],
  ];
}

function applyPdfMat(m, x, y) {
  return [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
}

function schPointToSegDist(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const l2 = dx * dx + dy * dy;
  if (l2 < 1e-9) return Math.hypot(px - x1, py - y1);
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / l2));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function isPowerNetToken(tok) {
  return /^(?:[AP]?[AD]?GND|VSS|VCC|VDD|VEE|VBAT|VBUS|VIN|VOUT|VSYS|\d+V\d*(?:_[A-Z0-9_]+)?)$/i.test(String(tok || '').trim());
}

function resolveCompRefToken(rawTok, compUpper) {
  const ru = String(rawTok || '').toUpperCase();
  if (!ru) return null;
  if (compUpper.has(ru)) return compUpper.get(ru);
  const m = ru.match(/^([A-Z]{1,5}\d+(?:_\d+)?)[._-]?([A-Z])$/);
  if (m && compUpper.has(m[1])) return compUpper.get(m[1]);
  return null;
}

function tokenizeSchText(str, netExact, netUpper, netNorm) {
  const wsParts = str.split(/[\s,[\]{}:="'<>]+/).filter(Boolean);
  const out = [];
  for (let i = 0; i < wsParts.length; i++) {
    const part = wsParts[i];
    if (part.includes('(') || part.includes(')')) {
      const cleaned = part.replace(/^[.,;:]+|[.,;:]+$/g, '');
      const cu = cleaned.toUpperCase();
      if (cleaned && (
        (netExact && netExact.has(cleaned)) ||
        (netUpper && netUpper.has(cu)) ||
        (netNorm && normalizeNetKey(cleaned).length >= 4 && netNorm.has(normalizeNetKey(cleaned)))
      )) {
        out.push(part);
        continue;
      }
    }
    const sub = part.split(/[()]+/).filter(Boolean);
    for (let j = 0; j < sub.length; j++) out.push(sub[j]);
  }
  return out;
}

function classifySchToken(raw, compUpper, netExact, netUpper, netNorm, singlePinComps) {
  const ru = raw.toUpperCase();
  const exactComp = compUpper.has(ru) ? compUpper.get(ru) : null;
  const exactNet = netExact.has(raw) ? netExact.get(raw) : (netUpper.has(ru) ? netUpper.get(ru) : null);

  if (exactComp && exactNet) {
    if (isPowerNetToken(raw) && (!singlePinComps || singlePinComps.has(exactComp))) {
      return { kind: 'net', canonical: exactNet };
    }
    return { kind: 'comp', canonical: exactComp };
  }
  if (exactComp) return { kind: 'comp', canonical: exactComp };
  if (exactNet) return { kind: 'net', canonical: exactNet };

  const unitComp = resolveCompRefToken(raw, compUpper);
  if (unitComp) return { kind: 'comp', canonical: unitComp };

  const rn = normalizeNetKey(raw);
  if (rn.length >= 4 && netNorm.has(rn)) {
    return { kind: 'net', canonical: netNorm.get(rn) };
  }
  return null;
}

function buildSchLookupMaps(validComponents, validNets, compPinsMap) {
  const compUpper = new Map();
  for (const c of validComponents || []) {
    if (c) compUpper.set(c.toUpperCase(), c);
  }
  const singlePinComps = new Set();
  if (compPinsMap) {
    for (const [ref, pins] of compPinsMap.entries()) {
      if (!pins || pins.length <= 1) singlePinComps.add(ref);
    }
  }
  const netExact = new Map();
  const netUpper = new Map();
  const netNorm = new Map();
  const validNetSet = new Set();
  const overbarPrefixes = new Map(); // prefix (before ~{...}) -> canonical net, or null if ambiguous
  for (const n of validNets || []) {
    if (n && n !== '$NONE$') {
      validNetSet.add(n);
      netExact.set(n, n);
      netUpper.set(n.toUpperCase(), n);
      const stripped = n.startsWith('/') && n.length > 1 ? n.replace(/^\/+/, '') : '';
      if (stripped) {
        if (!netExact.has(stripped)) netExact.set(stripped, n);
        if (!netUpper.has(stripped.toUpperCase())) netUpper.set(stripped.toUpperCase(), n);
      }
      if (n.length >= 4) {
        const nk = normalizeNetKey(n);
        if (nk.length >= 4 && !netNorm.has(nk)) netNorm.set(nk, n);
      }
      // KiCad splits overbar tokens like "/(U1.A8)AIN0~{1.8V}" into "(U1.A8)AIN0" + "1.8V" in PDF text.
      const tildeIdx = (stripped || n).indexOf('~{');
      if (tildeIdx >= 4) {
        const prefix = (stripped || n).slice(0, tildeIdx);
        const pk = prefix.toUpperCase();
        if (!overbarPrefixes.has(pk)) overbarPrefixes.set(pk, n);
        else if (overbarPrefixes.get(pk) !== n) overbarPrefixes.set(pk, null);
      }
    }
  }
  for (const [pk, canon] of overbarPrefixes.entries()) {
    if (canon && !netUpper.has(pk)) {
      netUpper.set(pk, canon);
    }
  }
  return { compUpper, netExact, netUpper, netNorm, validNetSet, singlePinComps };
}

function buildPdfPageMatrix(pw, ph, vpTransform) {
  if (Array.isArray(vpTransform) && vpTransform.length === 6) {
    // vpTransform maps PDF user space -> top-left viewport space [0..pw] x [0..ph].
    // Flip Y into bottom-up viewport space [0..pw] x [0..ph] so schematic heuristics
    // and normX/normY align with the rendered PDF canvas for any /Rotate or CropBox.
    return mulPdfMat([1, 0, 0, -1, 0, ph], vpTransform);
  }
  return [1, 0, 0, 1, 0, 0];
}

function computePdfTextGeometry(item, str, pageMat) {
  const m = mulPdfMat(pageMat, item.transform);
  const uxLen = Math.hypot(m[0], m[1]);
  const uyLen = Math.hypot(m[2], m[3]);
  const pageScale = Math.hypot(pageMat[0], pageMat[1]) || 1;
  const fontH = uyLen || (Math.abs(item.height) * pageScale) || 8;
  const itemW = (Math.abs(item.width) * pageScale) || (fontH * str.length * 0.55);
  const ux0 = uxLen > 1e-6 ? m[0] / uxLen : 1;
  const ux1 = uxLen > 1e-6 ? m[1] / uxLen : 0;
  const uy0 = uyLen > 1e-6 ? m[2] / uyLen : -ux1;
  const uy1 = uyLen > 1e-6 ? m[3] / uyLen : ux0;
  const isVertical = Math.abs(ux1) > Math.abs(ux0);
  const ox = m[4];
  const oy = m[5];

  const boxForSpan = (f0, f1) => {
    const x0 = ox + ux0 * itemW * f0;
    const y0 = oy + ux1 * itemW * f0;
    const x1 = ox + ux0 * itemW * f1;
    const y1 = oy + ux1 * itemW * f1;
    const x2 = x0 + uy0 * fontH;
    const y2 = y0 + uy1 * fontH;
    const x3 = x1 + uy0 * fontH;
    const y3 = y1 + uy1 * fontH;
    return {
      l: Math.min(x0, x1, x2, x3),
      r: Math.max(x0, x1, x2, x3),
      b: Math.min(y0, y1, y2, y3),
      t: Math.max(y0, y1, y2, y3),
    };
  };

  const full = boxForSpan(0, 1);
  return { ...full, fontH, isVertical, boxForSpan };
}

function extractSchematicVectorGeometry(opList, OPS, pw, ph, vpTransform = null) {
  if (!Number.isFinite(pw) || !Number.isFinite(ph) || pw <= 0 || ph <= 0) {
    return { rawSegs: [], rawDiagSegs: [], rects: [], openRects: [], smallRects: [], junctions: [], hasGreenWirePalette: false };
  }
  const pageMat = buildPdfPageMatrix(pw, ph, vpTransform);
  const ctmStack = [pageMat.slice()];
  let ctm = pageMat.slice();
  const colorStack = [];
  let strokeColorClass = 0; // 0=neutral/unknown, 1=green(wire), 2=red(symbol), 3=blue(graphic/bus)
  let fillColorClass = 0;
  let isDashed = false;

  const parsePdfColorClass = (args) => {
    if (!args || !args.length) return 0;
    let r = 0, g = 0, b = 0;
    const a0 = args[0];
    if (typeof a0 === 'string' && a0[0] === '#' && a0.length >= 7) {
      r = parseInt(a0.slice(1, 3), 16);
      g = parseInt(a0.slice(3, 5), 16);
      b = parseInt(a0.slice(5, 7), 16);
    } else if (a0 && typeof a0 === 'object' && typeof a0.length === 'number' && a0.length >= 3) {
      r = Number(a0[0]); g = Number(a0[1]); b = Number(a0[2]);
    } else if (args.length >= 3) {
      r = Number(args[0]); g = Number(args[1]); b = Number(args[2]);
    } else {
      return 0;
    }
    if (!Number.isFinite(r) || !Number.isFinite(g) || !Number.isFinite(b)) return 0;
    if (Math.max(r, g, b) <= 1.0 && (r % 1 !== 0 || g % 1 !== 0 || b % 1 !== 0)) {
      r *= 255; g *= 255; b *= 255;
    }
    if (g > r + 40 && g > b + 40 && g >= 60) return 1;
    if (r > g + 40 && r > b + 40 && r >= 60) return 2;
    if (b > r + 40 && b > g + 40 && b >= 60) return 3;
    return 0;
  };

  const rawSegs = [];
  const rawDiagSegs = [];
  const rects = [];
  const smallRects = [];
  const junctions = [];
  const seenSeg = new Map();

  // Liang-Barsky exact clipping of a segment to page bounds [0, pw] x [0, ph]
  const clipSegToPage = (x1, y1, x2, y2) => {
    if (!Number.isFinite(x1) || !Number.isFinite(y1) || !Number.isFinite(x2) || !Number.isFinite(y2)) {
      return null;
    }
    let t0 = 0;
    let t1 = 1;
    const dx = x2 - x1;
    const dy = y2 - y1;
    const p = [-dx, dx, -dy, dy];
    const q = [x1, pw - x1, y1, ph - y1];
    for (let i = 0; i < 4; i++) {
      if (p[i] === 0) {
        if (q[i] < 0) return null;
      } else {
        const t = q[i] / p[i];
        if (p[i] < 0) {
          if (t > t1) return null;
          if (t > t0) t0 = t;
        } else {
          if (t < t0) return null;
          if (t < t1) t1 = t;
        }
      }
    }
    return [x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy];
  };

  const addSeg = (rawX1, rawY1, rawX2, rawY2) => {
    const clipped = clipSegToPage(rawX1, rawY1, rawX2, rawY2);
    if (!clipped) return;
    const [x1, y1, x2, y2] = clipped;
    const len = Math.hypot(x2 - x1, y2 - y1);
    if (!Number.isFinite(len) || len < 0.8) return;
    const margin = Math.min(32, Math.min(pw, ph) * 0.02);
    if (
      (x1 < margin && x2 < margin) || (x1 > pw - margin && x2 > pw - margin) ||
      (y1 < margin && y2 < margin) || (y1 > ph - margin && y2 > ph - margin)
    ) return;
    if (x1 > pw * 0.85 && x2 > pw * 0.85 && y1 < ph * 0.08 && y2 < ph * 0.08) return;

    let ax = x1, ay = y1, bx = x2, by = y2;
    if (ax > bx + 1e-3 || (Math.abs(ax - bx) <= 1e-3 && ay > by)) {
      ax = x2; ay = y2; bx = x1; by = y1;
    }
    const key = `${Math.round(ax * 2)},${Math.round(ay * 2)},${Math.round(bx * 2)},${Math.round(by * 2)}`;
    const prev = seenSeg.get(key);
    if (prev !== undefined) {
      if (prev.kind === 'raw') {
        if (strokeColorClass === 1 && !isDashed) {
          rawSegs[prev.idx].colorClass = 1;
          rawSegs[prev.idx].isDashed = false;
        } else if (prev.colorClass === 0 && strokeColorClass !== 0) {
          rawSegs[prev.idx].colorClass = strokeColorClass;
        }
      }
      return;
    }

    const dx = Math.abs(bx - ax);
    const dy = Math.abs(by - ay);
    const isH = dy < 0.6 && dx >= 1.5;
    const isV = dx < 0.6 && dy >= 1.5;
    if (isH || isV) {
      const idx = rawSegs.length;
      rawSegs.push({ x1: ax, y1: ay, x2: bx, y2: by, isH, isV, len, colorClass: strokeColorClass, isDashed });
      seenSeg.set(key, { kind: 'raw', idx, colorClass: strokeColorClass });
    } else {
      const idx = rawDiagSegs.length;
      rawDiagSegs.push({ x1: ax, y1: ay, x2: bx, y2: by, len, colorClass: strokeColorClass, isDashed });
      seenSeg.set(key, { kind: 'diag', idx, colorClass: strokeColorClass });
    }
  };

  for (let i = 0; i < opList.fnArray.length; i++) {
    const fn = opList.fnArray[i];
    if (fn === OPS.save) {
      ctmStack.push(ctm.slice());
      colorStack.push([strokeColorClass, fillColorClass, isDashed]);
    } else if (fn === OPS.restore) {
      ctm = ctmStack.pop() || pageMat.slice();
      const st = colorStack.pop();
      if (st) [strokeColorClass, fillColorClass, isDashed] = st;
    } else if (fn === OPS.transform) {
      ctm = mulPdfMat(ctm, opList.argsArray[i]);
    } else if (OPS.setStrokeRGBColor !== undefined && fn === OPS.setStrokeRGBColor) {
      strokeColorClass = parsePdfColorClass(opList.argsArray[i]);
    } else if (OPS.setFillRGBColor !== undefined && fn === OPS.setFillRGBColor) {
      fillColorClass = parsePdfColorClass(opList.argsArray[i]);
    } else if (
      (OPS.setStrokeGray !== undefined && fn === OPS.setStrokeGray) ||
      (OPS.setStrokeCMYKColor !== undefined && fn === OPS.setStrokeCMYKColor)
    ) {
      strokeColorClass = 0;
    } else if (
      (OPS.setFillGray !== undefined && fn === OPS.setFillGray) ||
      (OPS.setFillCMYKColor !== undefined && fn === OPS.setFillCMYKColor)
    ) {
      fillColorClass = 0;
    } else if (OPS.setDash !== undefined && fn === OPS.setDash) {
      const da = opList.argsArray[i]?.[0];
      isDashed = Array.isArray(da) && da.length > 0 && da.some((v) => Number(v) > 0);
    } else if (fn === OPS.constructPath) {
      const ops = opList.argsArray[i][0];
      const coords = opList.argsArray[i][1];
      const nextFn = opList.fnArray[i + 1];
      const isPaint = (
        nextFn === OPS.stroke || nextFn === OPS.closeStroke ||
        nextFn === OPS.fill || nextFn === OPS.eoFill ||
        nextFn === OPS.fillStroke || nextFn === OPS.eoFillStroke ||
        nextFn === OPS.closeFillStroke || nextFn === OPS.closeEOFillStroke
      );
      if (!isPaint) continue;
      const isFilled = (
        nextFn === OPS.fill || nextFn === OPS.eoFill ||
        nextFn === OPS.fillStroke || nextFn === OPS.eoFillStroke ||
        nextFn === OPS.closeFillStroke || nextFn === OPS.closeEOFillStroke
      );

      let ci = 0, cx = 0, cy = 0, sx = 0, sy = 0;
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      let nCurves = 0;
      const localSegs = [];
      const track = (x, y) => {
        if (x < minX) minX = x; if (x > maxX) maxX = x;
        if (y < minY) minY = y; if (y > maxY) maxY = y;
      };

      for (let j = 0; j < ops.length; j++) {
        const op = ops[j];
        if (op === OPS.moveTo) {
          [cx, cy] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          sx = cx; sy = cy; track(cx, cy);
        } else if (op === OPS.lineTo) {
          const [nx, ny] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          localSegs.push([cx, cy, nx, ny]);
          cx = nx; cy = ny; track(cx, cy);
        } else if (op === OPS.curveTo) {
          const [x1, y1] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          const [x2, y2] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          const [x3, y3] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          track(x1, y1); track(x2, y2); track(x3, y3);
          nCurves++; cx = x3; cy = y3;
        } else if (op === OPS.curveTo2 || op === OPS.curveTo3) {
          const [x1, y1] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          const [x2, y2] = applyPdfMat(ctm, coords[ci++], coords[ci++]);
          track(x1, y1); track(x2, y2);
          nCurves++; cx = x2; cy = y2;
        } else if (op === OPS.rectangle) {
          const rx = coords[ci++], ry = coords[ci++], rw = coords[ci++], rh = coords[ci++];
          const [p1x, p1y] = applyPdfMat(ctm, rx, ry);
          const [p2x, p2y] = applyPdfMat(ctm, rx + rw, ry);
          const [p3x, p3y] = applyPdfMat(ctm, rx + rw, ry + rh);
          const [p4x, p4y] = applyPdfMat(ctm, rx, ry + rh);
          const x0 = Math.min(p1x, p2x, p3x, p4x), x1 = Math.max(p1x, p2x, p3x, p4x);
          const y0 = Math.min(p1y, p2y, p3y, p4y), y1 = Math.max(p1y, p2y, p3y, p4y);
          const w = x1 - x0, h = y1 - y0;
          const minDim = Math.min(w, h), maxDim = Math.max(w, h);
          const inPage = Number.isFinite(x0) && Number.isFinite(y0) && Number.isFinite(x1) && Number.isFinite(y1) &&
            x1 >= 0 && x0 <= pw && y1 >= 0 && y0 <= ph;
          const inTitleBlock = x0 > pw * 0.70 && y1 < ph * 0.18;
          if (inPage && !inTitleBlock && w < pw * 0.8 && h < ph * 0.8) {
            if ((w >= 12 && h >= 12) || (maxDim >= 24 && minDim >= 6.5)) {
              rects.push({ x0, y0, x1, y1, w, h });
            } else if (minDim >= 4.0 && minDim <= 12.0 && maxDim >= 10.0 && maxDim <= 28.0 && maxDim / minDim >= 1.5) {
              smallRects.push({ x0, y0, x1, y1, w, h });
            }
          }
        } else if (op === OPS.closePath) {
          if (Math.hypot(cx - sx, cy - sy) > 0.5) localSegs.push([cx, cy, sx, sy]);
          cx = sx; cy = sy;
        }
      }

      if (nCurves > 0 && minX < Infinity) {
        const bw = maxX - minX, bh = maxY - minY;
        const bcx = (minX + maxX) * 0.5, bcy = (minY + maxY) * 0.5;
        if (
          isFilled && Number.isFinite(bcx) && Number.isFinite(bcy) &&
          bcx >= 0 && bcx <= pw && bcy >= 0 && bcy <= ph &&
          bw >= 1.5 && bw <= 9.0 && bh >= 1.5 && bh <= 9.0 && bw / bh > 0.6 && bw / bh < 1.67
        ) {
          junctions.push({ x: bcx, y: bcy, r: Math.max(bw, bh) * 0.5, colorClass: fillColorClass });
        }
      }
      for (const [ax, ay, bx, by] of localSegs) addSeg(ax, ay, bx, by);
    }
  }

  // Detect whether the page uses CAD green-wire vs red-symbol color separation (e.g. KiCad / Eagle)
  let greenWireCount = 0;
  let redSymbolCount = 0;
  for (let i = 0; i < rawSegs.length; i++) {
    const s = rawSegs[i];
    if (s.isDashed) continue;
    if (s.colorClass === 1) greenWireCount++;
    else if (s.colorClass === 2) redSymbolCount++;
  }
  const hasGreenWirePalette = greenWireCount >= 5 && redSymbolCount >= 5;

  // Detect 4-line rectangles (including sides split into collinear segments by internal dividers).
  // Indexed by quantized X span & X coordinate to avoid O(H^2 * V) blowup on dense sheets.
  const TOL_R = 2.0;
  const mergeCollinearSides = (segs, isHoriz) => {
    const sorted = segs.slice().sort((a, b) =>
      isHoriz ? (a.y1 - b.y1) || (a.x1 - b.x1) : (a.x1 - b.x1) || (a.y1 - b.y1)
    );
    const merged = [];
    for (let i = 0; i < sorted.length; i++) {
      const s = sorted[i];
      const p = isHoriz ? s.y1 : s.x1;
      const c0 = isHoriz ? s.x1 : s.y1;
      const c1 = isHoriz ? s.x2 : s.y2;
      const prev = merged.length ? merged[merged.length - 1] : null;
      if (prev && Math.abs(prev.p - p) <= 0.8 && c0 <= prev.c1 + 1.5) {
        if (c1 > prev.c1) prev.c1 = c1;
      } else {
        merged.push({ p, c0, c1 });
      }
    }
    const maxLen = isHoriz ? pw * 0.6 : ph * 0.6;
    const out = [];
    for (let i = 0; i < merged.length; i++) {
      const m = merged[i];
      const len = m.c1 - m.c0;
      if (len >= 12 && len < maxLen) {
        out.push(
          isHoriz
            ? { x1: m.c0, y1: m.p, x2: m.c1, y2: m.p, len }
            : { x1: m.p, y1: m.c0, x2: m.p, y2: m.c1, len }
        );
      }
    }
    return out;
  };
  const rectEligible = (s) => !s.isDashed && (!hasGreenWirePalette || s.colorClass !== 1);
  const hSegs = mergeCollinearSides(rawSegs.filter((s) => s.isH && rectEligible(s)), true);
  const vSegs = mergeCollinearSides(rawSegs.filter((s) => s.isV && rectEligible(s)), false);
  const hBuckets = new Map();
  for (let i = 0; i < hSegs.length; i++) {
    const s = hSegs[i];
    const bx1 = Math.floor(s.x1 / TOL_R);
    const bx2 = Math.floor(s.x2 / TOL_R);
    const key = bx1 * 65536 + bx2;
    let list = hBuckets.get(key);
    if (!list) { list = []; hBuckets.set(key, list); }
    list.push(i);
  }
  const vBuckets = new Map();
  for (let i = 0; i < vSegs.length; i++) {
    const v = vSegs[i];
    const bx = Math.floor(v.x1 / TOL_R);
    let list = vBuckets.get(bx);
    if (!list) { list = []; vBuckets.set(bx, list); }
    list.push(v);
  }
  const hasVertSide = (xTarget, y0, y1) => {
    const bx = Math.floor(xTarget / TOL_R);
    for (let dx = -1; dx <= 1; dx++) {
      const list = vBuckets.get(bx + dx);
      if (!list) continue;
      for (let k = 0; k < list.length; k++) {
        const v = list[k];
        if (Math.abs(v.x1 - xTarget) <= TOL_R && Math.abs(v.y1 - y0) <= TOL_R && Math.abs(v.y2 - y1) <= TOL_R) {
          return true;
        }
      }
    }
    return false;
  };
  for (let i = 0; i < hSegs.length; i++) {
    const bot = hSegs[i];
    const bx1 = Math.floor(bot.x1 / TOL_R);
    const bx2 = Math.floor(bot.x2 / TOL_R);
    for (let d1 = -1; d1 <= 1; d1++) {
      for (let d2 = -1; d2 <= 1; d2++) {
        const cand = hBuckets.get((bx1 + d1) * 65536 + (bx2 + d2));
        if (!cand) continue;
        for (let ci = 0; ci < cand.length; ci++) {
          const j = cand[ci];
          if (j <= i) continue;
          const top = hSegs[j];
          if (Math.abs(bot.x1 - top.x1) > TOL_R || Math.abs(bot.x2 - top.x2) > TOL_R) continue;
          const y0 = Math.min(bot.y1, top.y1);
          const y1 = Math.max(bot.y1, top.y1);
          const h = y1 - y0;
          if (h < 12 || h > ph * 0.6) continue;
          const x0 = (bot.x1 + top.x1) * 0.5;
          const x1 = (bot.x2 + top.x2) * 0.5;
          if (hasVertSide(x0, y0, y1) && hasVertSide(x1, y0, y1)) {
            rects.push({ x0, y0, x1, y1, w: x1 - x0, h });
          }
        }
      }
    }
  }

  // Detect 3-sided open-top / open-bottom IC boxes (e.g. split multi-section symbols like level translators)
  const openRects = [];
  const seenOpenR = new Set();
  for (let i = 0; i < hSegs.length; i++) {
    const h = hSegs[i];
    if (h.len < 20) continue;
    const leftList = [];
    const bxL = Math.floor(h.x1 / TOL_R);
    for (let dx = -1; dx <= 1; dx++) {
      const list = vBuckets.get(bxL + dx);
      if (list) for (let k = 0; k < list.length; k++) leftList.push(list[k]);
    }
    if (!leftList.length) continue;
    const rightList = [];
    const bxR = Math.floor(h.x2 / TOL_R);
    for (let dx = -1; dx <= 1; dx++) {
      const list = vBuckets.get(bxR + dx);
      if (list) for (let k = 0; k < list.length; k++) rightList.push(list[k]);
    }
    if (!rightList.length) continue;
    for (let li = 0; li < leftList.length; li++) {
      const vL = leftList[li];
      if (Math.abs(vL.x1 - h.x1) > TOL_R) continue;
      const atTop = Math.abs(vL.y2 - h.y1) <= TOL_R;
      const atBot = Math.abs(vL.y1 - h.y1) <= TOL_R;
      if (!atTop && !atBot) continue;
      for (let ri = 0; ri < rightList.length; ri++) {
        const vR = rightList[ri];
        if (Math.abs(vR.x1 - h.x2) > TOL_R) continue;
        if (Math.abs(vR.y1 - vL.y1) > TOL_R || Math.abs(vR.y2 - vL.y2) > TOL_R) continue;
        const y0 = Math.min(vL.y1, vR.y1);
        const y1 = Math.max(vL.y2, vR.y2);
        const rh = y1 - y0;
        if (rh < 12 || rh > ph * 0.6) continue;
        const x0 = (vL.x1 + h.x1) * 0.5;
        const x1 = (vR.x1 + h.x2) * 0.5;
        const k = `${Math.round(x0 / 2)},${Math.round(y0 / 2)},${Math.round(x1 / 2)},${Math.round(y1 / 2)}`;
        if (seenOpenR.has(k)) continue;
        seenOpenR.add(k);
        openRects.push({ x0, y0, x1, y1, w: x1 - x0, h: rh, isOpen: true });
      }
    }
  }

  const uniqRects = [];
  const seenR = new Set();
  for (const r of rects) {
    const k = `${Math.round(r.x0 / 2)},${Math.round(r.y0 / 2)},${Math.round(r.x1 / 2)},${Math.round(r.y1 / 2)}`;
    if (!seenR.has(k)) { seenR.add(k); uniqRects.push(r); }
  }
  const uniqOpenRects = openRects.filter((r) => {
    const k = `${Math.round(r.x0 / 2)},${Math.round(r.y0 / 2)},${Math.round(r.x1 / 2)},${Math.round(r.y1 / 2)}`;
    return !seenR.has(k);
  });
  const uniqSmallRects = [];
  const seenSR = new Set();
  for (const r of smallRects) {
    const k = `${Math.round(r.x0 * 2)},${Math.round(r.y0 * 2)},${Math.round(r.x1 * 2)},${Math.round(r.y1 * 2)}`;
    if (!seenSR.has(k)) { seenSR.add(k); uniqSmallRects.push(r); }
  }
  const uniqJunc = [];
  const seenJ = new Set();
  for (const j of junctions) {
    const k = `${Math.round(j.x)},${Math.round(j.y)}`;
    if (!seenJ.has(k)) { seenJ.add(k); uniqJunc.push(j); }
  }

  return { rawSegs, rawDiagSegs, rects: uniqRects, openRects: uniqOpenRects, smallRects: uniqSmallRects, junctions: uniqJunc, hasGreenWirePalette };
}

function analyzeSchematicPage(opList, OPS, textContent, pw, ph, compPins, compUpper, netExact, netUpper, netNorm, validNets, singlePinComps = null, vpTransform = null) {
  const { rawSegs, rawDiagSegs, rects, openRects, smallRects, junctions, hasGreenWirePalette } = extractSchematicVectorGeometry(opList, OPS, pw, ph, vpTransform);
  const pageMat = buildPdfPageMatrix(pw, ph, vpTransform);

  const allTextItems = [];
  const compTexts = [];
  const netTexts = [];
  const margin = Math.min(32, Math.min(pw, ph) * 0.02);

  for (const item of textContent.items) {
    const str = (item.str || '').trim();
    if (!str || !item.transform) continue;
    const geom = computePdfTextGeometry(item, str, pageMat);
    const { l, b, r, t, fontH, isVertical, boxForSpan } = geom;
    const cx = (l + r) * 0.5;
    const cy = (b + t) * 0.5;
    if (cx < margin || cx > pw - margin || cy < margin || cy > ph - margin) continue;
    if (cx > pw * 0.85 && cy < ph * 0.08) continue;

    const rawTokens = tokenizeSchText(str, netExact, netUpper, netNorm);
    const totalChars = Math.max(1, str.length);
    const isSentence = rawTokens.length >= 4;
    let sFrom = 0;

    for (const rt of rawTokens) {
      const pos = str.indexOf(rt, sFrom);
      sFrom = pos >= 0 ? pos + rt.length : sFrom;
      let tl = l, tb = b, tr = r, tt = t;
      if (rawTokens.length > 1 && pos >= 0) {
        const f0 = pos / totalChars;
        const f1 = (pos + rt.length) / totalChars;
        const sub = boxForSpan(f0, f1);
        tl = sub.l; tb = sub.b; tr = sub.r; tt = sub.t;
      }
      const tcx = (tl + tr) * 0.5;
      const tcy = (tb + tt) * 0.5;
      const raw = rt.replace(/^[.,;:]+|[.,;:]+$/g, '');
      if (!raw) continue;
      allTextItems.push({ str: raw, l: tl, b: tb, r: tr, t: tt, cx: tcx, cy: tcy, fontH, isVertical });

      const hit = classifySchToken(raw, compUpper, netExact, netUpper, netNorm, singlePinComps);
      if (hit) {
        if (hit.kind === 'comp' && !isSentence) {
          compTexts.push({ refdes: hit.canonical, str: raw, l: tl, b: tb, r: tr, t: tt, cx: tcx, cy: tcy, fontH });
        } else if (hit.kind === 'net') {
          netTexts.push({ net: hit.canonical, str: raw, l: tl, b: tb, r: tr, t: tt, cx: tcx, cy: tcy, fontH });
        }
      }
    }
  }

  if (compTexts.length === 0 && netTexts.length === 0) {
    return { wires: [], pins: [], ignoredCompBoxes: [] };
  }

  // Lightweight 2D uniform spatial grid helper (zero string allocations, generation-stamped dedup, bounded cells)
  const createGrid = (cellSize, maxItems) => {
    const MAX_CELL_COORD = 32767;
    const MAX_CELLS_PER_ITEM = 4096;
    const MAX_GRID_CELLS = 200000;
    const MAX_GRID_ENTRIES = 1000000;
    const MAX_QUERY_CELLS = 16384;
    const cells = new Map();
    const stamp = new Int32Array(Math.max(1, maxItems));
    let gen = 0;
    let totalEntries = 0;
    let warned = false;
    let minCx = Infinity, maxCx = -Infinity, minCy = Infinity, maxCy = -Infinity;
    const inv = Number.isFinite(cellSize) && cellSize > 0 ? 1 / cellSize : 0;
    const warnOnce = (reason) => {
      if (!warned && typeof console !== 'undefined' && console.warn) {
        warned = true;
        console.warn('[xprobe] Schematic spatial grid limit reached:', reason);
      }
    };
    const insertBox = (idx, x0, y0, x1, y1) => {
      if (!inv || !Number.isFinite(x0) || !Number.isFinite(y0) || !Number.isFinite(x1) || !Number.isFinite(y1)) {
        warnOnce('non-finite box coordinates');
        return;
      }
      const loX = Math.min(x0, x1), hiX = Math.max(x0, x1);
      const loY = Math.min(y0, y1), hiY = Math.max(y0, y1);
      let cx0 = Math.floor(loX * inv), cx1 = Math.floor(hiX * inv);
      let cy0 = Math.floor(loY * inv), cy1 = Math.floor(hiY * inv);
      if (cx1 < -MAX_CELL_COORD || cx0 > MAX_CELL_COORD || cy1 < -MAX_CELL_COORD || cy0 > MAX_CELL_COORD) {
        warnOnce('out-of-range grid cell coordinates');
        return;
      }
      if (cx0 < -MAX_CELL_COORD) cx0 = -MAX_CELL_COORD;
      if (cx1 > MAX_CELL_COORD) cx1 = MAX_CELL_COORD;
      if (cy0 < -MAX_CELL_COORD) cy0 = -MAX_CELL_COORD;
      if (cy1 > MAX_CELL_COORD) cy1 = MAX_CELL_COORD;
      const cellCount = (cx1 - cx0 + 1) * (cy1 - cy0 + 1);
      if (!Number.isFinite(cellCount) || cellCount <= 0 || cellCount > MAX_CELLS_PER_ITEM) {
        warnOnce(`item spans ${cellCount} cells (limit ${MAX_CELLS_PER_ITEM})`);
        return;
      }
      if (totalEntries + cellCount > MAX_GRID_ENTRIES || cells.size >= MAX_GRID_CELLS) {
        warnOnce('total grid cell budget exceeded');
        return;
      }
      if (cx0 < minCx) minCx = cx0;
      if (cx1 > maxCx) maxCx = cx1;
      if (cy0 < minCy) minCy = cy0;
      if (cy1 > maxCy) maxCy = cy1;
      for (let cx = cx0; cx <= cx1; cx++) {
        const rowOff = (cx + 32768) * 65536;
        for (let cy = cy0; cy <= cy1; cy++) {
          const k = rowOff + (cy + 32768);
          let arr = cells.get(k);
          if (!arr) {
            if (cells.size >= MAX_GRID_CELLS) {
              warnOnce('total grid cell budget exceeded');
              return;
            }
            arr = [];
            cells.set(k, arr);
          }
          arr.push(idx);
          totalEntries++;
        }
      }
    };
    const forEachInBox = (x0, y0, x1, y1, cb) => {
      if (!inv || cells.size === 0) return;
      if (!Number.isFinite(x0) || !Number.isFinite(y0) || !Number.isFinite(x1) || !Number.isFinite(y1)) {
        warnOnce('non-finite query coordinates');
        return;
      }
      let cx0 = Math.floor(Math.min(x0, x1) * inv);
      let cx1 = Math.floor(Math.max(x0, x1) * inv);
      let cy0 = Math.floor(Math.min(y0, y1) * inv);
      let cy1 = Math.floor(Math.max(y0, y1) * inv);
      if (cx0 < minCx) cx0 = minCx;
      if (cx1 > maxCx) cx1 = maxCx;
      if (cy0 < minCy) cy0 = minCy;
      if (cy1 > maxCy) cy1 = maxCy;
      if (cx0 > cx1 || cy0 > cy1) return;
      const cellCount = (cx1 - cx0 + 1) * (cy1 - cy0 + 1);
      if (!Number.isFinite(cellCount) || cellCount > MAX_QUERY_CELLS) {
        warnOnce(`query spans ${cellCount} cells (limit ${MAX_QUERY_CELLS})`);
        return;
      }
      gen++;
      for (let cx = cx0; cx <= cx1; cx++) {
        const rowOff = (cx + 32768) * 65536;
        for (let cy = cy0; cy <= cy1; cy++) {
          const arr = cells.get(rowOff + (cy + 32768));
          if (!arr) continue;
          for (let k = 0; k < arr.length; k++) {
            const idx = arr[k];
            if (stamp[idx] === gen) continue;
            stamp[idx] = gen;
            if (cb(idx) === false) return;
          }
        }
      }
    };
    return { insertBox, forEachInBox };
  };

  // Index rawSegs & allTextItems in spatial grids
  const rawSegGrid = createGrid(32, rawSegs.length);
  for (let i = 0; i < rawSegs.length; i++) {
    const s = rawSegs[i];
    rawSegGrid.insertBox(i, Math.min(s.x1, s.x2), Math.min(s.y1, s.y2), Math.max(s.x1, s.x2), Math.max(s.y1, s.y2));
  }
  const textGrid = createGrid(32, allTextItems.length);
  for (let i = 0; i < allTextItems.length; i++) {
    const ti = allTextItems[i];
    textGrid.insertBox(i, ti.cx, ti.cy, ti.cx, ti.cy);
  }
  const compTextGrid = compTexts.length > 0 ? createGrid(32, compTexts.length) : null;
  if (compTextGrid) {
    for (let i = 0; i < compTexts.length; i++) {
      const ct = compTexts[i];
      compTextGrid.insertBox(i, ct.cx, ct.cy, ct.cx, ct.cy);
    }
  }

  // 1. Detect GND symbols (3 stacked decreasing bars OR KiCad GND triangles) via spatial grid
  const gndAnchors = [];
  const gndSegIndices = new Set();
  const gndDiagIndices = new Set();
  for (let i = 0; i < rawSegs.length; i++) {
    const s = rawSegs[i];
    if (hasGreenWirePalette && s.colorClass === 1) continue;
    if (!s.isH || s.len < 8 || s.len > 22) continue;
    const mx = (s.x1 + s.x2) * 0.5;
    let bar2 = -1, bar3 = -1;
    rawSegGrid.forEachInBox(mx - 12, s.y1 - 13, mx + 12, s.y1 + 1, (j) => {
      if (j === i) return;
      const o = rawSegs[j];
      if (hasGreenWirePalette && o.colorClass === 1) return;
      if (!o.isH || o.len >= s.len - 1.0) return;
      const omx = (o.x1 + o.x2) * 0.5;
      if (Math.abs(omx - mx) > 2.0) return;
      const dy = s.y1 - o.y1;
      if (dy > 1.5 && dy < 6.0 && bar2 < 0) bar2 = j;
      else if (dy >= 5.0 && dy < 12.0 && bar3 < 0) bar3 = j;
    });
    if (bar2 >= 0 && bar3 >= 0) {
      gndSegIndices.add(i); gndSegIndices.add(bar2); gndSegIndices.add(bar3);
      let stemTop = s.y1;
      rawSegGrid.forEachInBox(mx - 2, s.y1 - 2, mx + 2, s.y1 + 22, (k) => {
        const st = rawSegs[k];
        if (!st.isV || st.len > 20) return;
        if (Math.abs(st.x1 - mx) < 1.5 && Math.abs(st.y1 - s.y1) < 1.5) {
          gndSegIndices.add(k); stemTop = st.y2; return false;
        }
      });
      gndAnchors.push({ x: mx, y: stemTop });
    }
  }

  // 1b. Detect KiCad triangle GND symbols (horizontal bar + 2 diagonals meeting at apex + stem)
  const diagGridPre = createGrid(16, rawDiagSegs.length);
  for (let i = 0; i < rawDiagSegs.length; i++) {
    const ds = rawDiagSegs[i];
    if (ds.len > 16) continue;
    diagGridPre.insertBox(i, Math.min(ds.x1, ds.x2), Math.min(ds.y1, ds.y2), Math.max(ds.x1, ds.x2), Math.max(ds.y1, ds.y2));
  }
  for (let i = 0; i < rawSegs.length; i++) {
    if (gndSegIndices.has(i)) continue;
    const s = rawSegs[i];
    if (hasGreenWirePalette && s.colorClass === 1) continue;
    if (!s.isH || s.len < 2.5 || s.len > 16) continue;
    // KiCad often splits the GND top bar into two halves meeting at center; merge collinear touching partner
    let xL = s.x1, xR = s.x2, barPartner = -1;
    if (s.len < 5.5) {
      rawSegGrid.forEachInBox(s.x2 - 1.2, s.y1 - 1.2, s.x2 + 1.2, s.y1 + 1.2, (j) => {
        if (j <= i || gndSegIndices.has(j)) return;
        const o = rawSegs[j];
        if (hasGreenWirePalette && o.colorClass === 1) return;
        if (o.isH && Math.abs(o.y1 - s.y1) < 0.8 && Math.abs(o.x1 - s.x2) < 1.2 && Math.abs(o.len - s.len) < 1.5) {
          barPartner = j; xR = o.x2; return false;
        }
      });
      if (barPartner < 0) continue;
    }
    const barW = xR - xL;
    if (barW < 5.0 || barW > 16.0) continue;
    const mx = (xL + xR) * 0.5;
    const yb = s.y1;
    let leftDiag = -1, rightDiag = -1;
    let apexX = mx, apexY = yb;
    const candDiags = [];
    diagGridPre.forEachInBox(xL - 2, yb - 12, xR + 2, yb + 12, (di) => {
      if (gndDiagIndices.has(di)) return;
      const d = rawDiagSegs[di];
      if (d.len < 3.0 || d.len > 14.0) return;
      candDiags.push(di);
    });
    for (let a = 0; a < candDiags.length && leftDiag < 0; a++) {
      const da = rawDiagSegs[candDiags[a]];
      const aL = Math.hypot(da.x1 - xL, da.y1 - yb) < 1.2 ? [da.x2, da.y2] : (Math.hypot(da.x2 - xL, da.y2 - yb) < 1.2 ? [da.x1, da.y1] : null);
      if (!aL) continue;
      const dy = aL[1] - yb;
      if (Math.abs(dy) < 2.5 || Math.abs(dy) > 12.0 || Math.abs(aL[0] - mx) > 1.5) continue;
      for (let b = 0; b < candDiags.length; b++) {
        if (b === a) continue;
        const db = rawDiagSegs[candDiags[b]];
        const bR = Math.hypot(db.x1 - xR, db.y1 - yb) < 1.2 ? [db.x2, db.y2] : (Math.hypot(db.x2 - xR, db.y2 - yb) < 1.2 ? [db.x1, db.y1] : null);
        if (!bR) continue;
        if (Math.hypot(aL[0] - bR[0], aL[1] - bR[1]) < 1.2) {
          leftDiag = candDiags[a];
          rightDiag = candDiags[b];
          apexX = (aL[0] + bR[0]) * 0.5;
          apexY = (aL[1] + bR[1]) * 0.5;
          break;
        }
      }
    }
    if (leftDiag >= 0 && rightDiag >= 0) {
      gndSegIndices.add(i);
      if (barPartner >= 0) gndSegIndices.add(barPartner);
      gndDiagIndices.add(leftDiag);
      gndDiagIndices.add(rightDiag);
      let stemTop = yb;
      const pointingDown = apexY < yb;
      rawSegGrid.forEachInBox(mx - 2, pointingDown ? yb - 2 : yb - 22, mx + 2, pointingDown ? yb + 22 : yb + 2, (k) => {
        const st = rawSegs[k];
        if (!st.isV || st.len > 20) return;
        if (Math.abs(st.x1 - mx) < 1.5) {
          if (pointingDown && Math.abs(st.y1 - yb) < 1.5) { gndSegIndices.add(k); stemTop = st.y2; return false; }
          if (!pointingDown && Math.abs(st.y2 - yb) < 1.5) { gndSegIndices.add(k); stemTop = st.y1; return false; }
        }
      });
      gndAnchors.push({ x: mx, y: stemTop });
    }
  }

  // 2. Match Symbol Boxes to Multi-Pin Components BEFORE capacitor plate detection
  // (so adjacent IC/connector pin stubs spaced 7.2pt apart are not misclassified as capacitor plates!)
  const findStubsForRect = (r) => {
    const stubs = [];
    const tol = 2.0;
    rawSegGrid.forEachInBox(r.x0 - tol, r.y0 - tol, r.x1 + tol, r.y1 + tol, (si) => {
      if (gndSegIndices.has(si)) return;
      const s = rawSegs[si];
      let side = null, boxPt = null, tipPt = null;
      if (s.isH && s.y1 >= r.y0 - tol && s.y1 <= r.y1 + tol && s.len >= 3.2 && s.len <= 55) {
        if (Math.abs(s.x2 - r.x0) < tol && s.x1 < r.x0 - 3) { side = 'L'; boxPt = [r.x0, s.y1]; tipPt = [s.x1, s.y1]; }
        else if (Math.abs(s.x1 - r.x1) < tol && s.x2 > r.x1 + 3) { side = 'R'; boxPt = [r.x1, s.y1]; tipPt = [s.x2, s.y1]; }
      } else if (s.isV && s.x1 >= r.x0 - tol && s.x1 <= r.x1 + tol && s.len >= 3.2 && s.len <= 55) {
        if (Math.abs(s.y2 - r.y0) < tol && s.y1 < r.y0 - 3) { side = 'B'; boxPt = [s.x1, r.y0]; tipPt = [s.x1, s.y1]; }
        else if (Math.abs(s.y1 - r.y1) < tol && s.y2 > r.y1 + 3) { side = 'T'; boxPt = [s.x1, r.y1]; tipPt = [s.x1, s.y2]; }
      }
      if (side) stubs.push({ segIdx: si, side, boxPt, tipPt, seg: s, pin: null, port: null, net: null });
    });
    return stubs;
  };

  const symbolBoxes = [];
  const unmatchedRects = [];
  const countPinHits = (nearTokens, pins) => {
    let pinHits = 0;
    for (const kp of pins) {
      if (kp.pin && nearTokens.has(kp.pin.toUpperCase())) pinHits++;
    }
    return pinHits;
  };
  const collectNearTokens = (stubs) => {
    const nearTokens = new Set();
    for (const st of stubs) {
      const mx = (st.boxPt[0] + st.tipPt[0]) * 0.5;
      const my = (st.boxPt[1] + st.tipPt[1]) * 0.5;
      textGrid.forEachInBox(mx - 22, my - 22, mx + 22, my + 22, (tiIdx) => {
        const ti = allTextItems[tiIdx];
        if (Math.hypot(ti.cx - mx, ti.cy - my) < 22) nearTokens.add(ti.str.toUpperCase());
      });
    }
    return nearTokens;
  };
  const allCandidateRects = rects.concat(openRects || []);
  for (const rect of allCandidateRects) {
    if (!((rect.w >= 12 && rect.h >= 12) || (Math.max(rect.w, rect.h) >= 24 && Math.min(rect.w, rect.h) >= 6.5))) continue;
    const stubs = findStubsForRect(rect);
    if (stubs.length < (rect.isOpen ? 4 : 2)) continue;
    const nearTokens = collectNearTokens(stubs);
    let bestComp = null, bestScore = -Infinity, bestCompIdx = Infinity;
    if (compTextGrid) {
      compTextGrid.forEachInBox(rect.x0 - 85, rect.y0 - 85, rect.x1 + 85, rect.y1 + 85, (ctIdx) => {
        const ct = compTexts[ctIdx];
        const pins = compPins.get(ct.refdes) || [];
        if (pins.length < 3 || pins.length + 2 < stubs.length) return;
        const dx = Math.max(rect.x0 - ct.cx, 0, ct.cx - rect.x1);
        const dy = Math.max(rect.y0 - ct.cy, 0, ct.cy - rect.y1);
        const d = Math.hypot(dx, dy);
        if (d > 85) return;
        const pinHits = countPinHits(nearTokens, pins);
        if (rect.isOpen && pinHits < 2) return;
        const score = pinHits * 50 + (ct.fontH >= 11 ? 30 : 0) - d;
        if (score > bestScore || (score === bestScore && ctIdx < bestCompIdx)) {
          bestScore = score;
          bestComp = ct;
          bestCompIdx = ctIdx;
        }
      });
    }
    if (bestComp) symbolBoxes.push({ rect, refdes: bestComp.refdes, compText: bestComp, stubs });
    else if (stubs.length >= 4) unmatchedRects.push({ rect, stubs, nearTokens });
  }
  // Stacked sub-box pass: link split IC sections directly above/below an already-matched symbolBox
  // (e.g. level translator lower half whose refdes sits above the upper half).
  for (const ur of unmatchedRects) {
    const r = ur.rect;
    let bestSb = null, bestHits = 1;
    for (const sb of symbolBoxes) {
      if (Math.abs(sb.rect.x0 - r.x0) > 4 || Math.abs(sb.rect.x1 - r.x1) > 4) continue;
      const vGap = Math.max(sb.rect.y0 - r.y1, r.y0 - sb.rect.y1, 0);
      if (vGap > 40) continue;
      const pins = compPins.get(sb.refdes) || [];
      if (pins.length < 4) continue;
      const hits = countPinHits(ur.nearTokens, pins);
      if (hits > bestHits) { bestHits = hits; bestSb = sb; }
    }
    if (bestSb) {
      symbolBoxes.push({ rect: r, refdes: bestSb.refdes, compText: bestSb.compText, stubs: ur.stubs });
    }
  }

  const symbolBoxGrid = symbolBoxes.length > 0 ? createGrid(64, symbolBoxes.length) : null;
  if (symbolBoxGrid) {
    for (let i = 0; i < symbolBoxes.length; i++) {
      const r = symbolBoxes[i].rect;
      symbolBoxGrid.insertBox(i, r.x0, r.y0, r.x1, r.y1);
    }
  }
  const isPointInSymbolBox = (px, py) => {
    if (!symbolBoxGrid) return false;
    let inside = false;
    symbolBoxGrid.forEachInBox(px, py, px, py, (sbIdx) => {
      const r = symbolBoxes[sbIdx].rect;
      if (px > r.x0 && px < r.x1 && py > r.y0 && py < r.y1) {
        inside = true;
        return false;
      }
    });
    return inside;
  };

  // Filter out false compTexts that are actually pin numbers sitting on a symbol box's stub (e.g. "J1" on U7)
  const stubPinTextSet = new Set();
  const ignoredCompBoxes = [];
  for (const sb of symbolBoxes) {
    const sbPinNames = new Set((compPins.get(sb.refdes) || []).map((kp) => String(kp.pin || '').toUpperCase()).filter(Boolean));
    if (!compTextGrid || sbPinNames.size === 0) continue;
    for (const st of sb.stubs) {
      const mx = (st.boxPt[0] + st.tipPt[0]) * 0.5;
      const my = (st.boxPt[1] + st.tipPt[1]) * 0.5;
      compTextGrid.forEachInBox(mx - 16, my - 16, mx + 16, my + 16, (ctIdx) => {
        const ct = compTexts[ctIdx];
        if (ct === sb.compText) return;
        if (!sbPinNames.has(ct.str.toUpperCase())) return;
        if (Math.hypot(ct.cx - mx, ct.cy - my) < 16 && ct.fontH < 12) {
          stubPinTextSet.add(ct);
          ignoredCompBoxes.push({ refdes: ct.refdes, cx: ct.cx, cy: ct.cy });
        }
      });
    }
  }
  const cleanCompTexts = compTexts.filter((ct) => !stubPinTextSet.has(ct));

  // Mark internal box segments & perimeter segments & stubs
  const internalSegIndices = new Set();
  const stubSegMap = new Map();
  for (const sb of symbolBoxes) {
    for (const st of sb.stubs) { st.sb = sb; stubSegMap.set(st.segIdx, st); }
  }
  if (symbolBoxGrid) {
    for (let si = 0; si < rawSegs.length; si++) {
      if (gndSegIndices.has(si) || stubSegMap.has(si)) continue;
      const s = rawSegs[si];
      const mx = (s.x1 + s.x2) * 0.5, my = (s.y1 + s.y2) * 0.5;
      symbolBoxGrid.forEachInBox(mx - 2, my - 2, mx + 2, my + 2, (sbIdx) => {
        const r = symbolBoxes[sbIdx].rect;
        if (mx > r.x0 + 1.5 && mx < r.x1 - 1.5 && my > r.y0 + 1.5 && my < r.y1 - 1.5) {
          internalSegIndices.add(si); return false;
        }
        const onLeft = s.isV && Math.abs(s.x1 - r.x0) < 1.5 && s.y1 >= r.y0 - 1.5 && s.y2 <= r.y1 + 1.5;
        const onRight = s.isV && Math.abs(s.x1 - r.x1) < 1.5 && s.y1 >= r.y0 - 1.5 && s.y2 <= r.y1 + 1.5;
        const onBot = s.isH && Math.abs(s.y1 - r.y0) < 1.5 && s.x1 >= r.x0 - 1.5 && s.x2 <= r.x1 + 1.5;
        const onTop = s.isH && Math.abs(s.y1 - r.y1) < 1.5 && s.x1 >= r.x0 - 1.5 && s.x2 <= r.x1 + 1.5;
        if (onLeft || onRight || onBot || onTop) { internalSegIndices.add(si); return false; }
      });
    }
  }

  // 3. Detect Capacitor parallel plates via spatial grid (excluding GND & symbol box stubs/internals)
  const capPlateIndices = new Set();
  const capBodies = [];
  for (let i = 0; i < rawSegs.length; i++) {
    if (gndSegIndices.has(i) || stubSegMap.has(i) || internalSegIndices.has(i) || capPlateIndices.has(i)) continue;
    const s1 = rawSegs[i];
    if (hasGreenWirePalette && s1.colorClass === 1) continue;
    if (s1.len < 5.5 || s1.len > 28) continue;
    rawSegGrid.forEachInBox(
      Math.min(s1.x1, s1.x2) - 13,
      Math.min(s1.y1, s1.y2) - 13,
      Math.max(s1.x1, s1.x2) + 13,
      Math.max(s1.y1, s1.y2) + 13,
      (j) => {
        if (j <= i || gndSegIndices.has(j) || stubSegMap.has(j) || internalSegIndices.has(j) || capPlateIndices.has(j)) return;
        const s2 = rawSegs[j];
        if (hasGreenWirePalette && s2.colorClass === 1) return;
        if (s1.isH !== s2.isH || Math.abs(s1.len - s2.len) > 1.5) return;
        if (s1.isH) {
          const gap = Math.abs(s1.y1 - s2.y1);
          const mx1 = (s1.x1 + s1.x2) * 0.5, mx2 = (s2.x1 + s2.x2) * 0.5;
          if (gap >= 1.5 && gap <= 12.0 && Math.abs(mx1 - mx2) < 1.5) {
            capPlateIndices.add(i); capPlateIndices.add(j);
            capBodies.push({
              cx: mx1, cy: (s1.y1 + s2.y1) * 0.5, orient: 'V',
              p1: [mx1, Math.max(s1.y1, s2.y1)], p2: [mx1, Math.min(s1.y1, s2.y1)],
            });
            return false;
          }
        } else {
          const gap = Math.abs(s1.x1 - s2.x1);
          const my1 = (s1.y1 + s1.y2) * 0.5, my2 = (s2.y1 + s2.y2) * 0.5;
          if (gap >= 1.5 && gap <= 12.0 && Math.abs(my1 - my2) < 1.5) {
            capPlateIndices.add(i); capPlateIndices.add(j);
            capBodies.push({
              cx: (s1.x1 + s2.x1) * 0.5, cy: my1, orient: 'H',
              p1: [Math.min(s1.x1, s2.x1), my1], p2: [Math.max(s1.x1, s2.x1), my1],
            });
            return false;
          }
        }
      }
    );
  }

  // 4. 1-to-1 greedy bipartite matching between symbol box stubs and pin numbers / port names
  const detectedPins = [];
  const unresolvedStubs = [];
  for (const sb of symbolBoxes) {
    const knownPins = compPins.get(sb.refdes) || [];
    const pinByNum = new Map();
    const pinByPort = new Map();
    for (const kp of knownPins) {
      if (kp.pin) pinByNum.set(kp.pin.toUpperCase(), kp);
      if (kp.port) pinByPort.set(kp.port.toUpperCase(), kp);
    }

    const pairs = [];
    for (let si = 0; si < sb.stubs.length; si++) {
      const stub = sb.stubs[si];
      const [bx, by] = stub.boxPt;
      const [tx, ty] = stub.tipPt;
      const mx = (bx + tx) * 0.5, my = (by + ty) * 0.5;
      const qx0 = Math.min(bx, tx) - 42, qx1 = Math.max(bx, tx) + 42;
      const qy0 = Math.min(by, ty) - 42, qy1 = Math.max(by, ty) + 42;
      textGrid.forEachInBox(qx0, qy0, qx1, qy1, (tiIdx) => {
        const ti = allTextItems[tiIdx];
        const tok = ti.str.toUpperCase();
        if (pinByNum.has(tok)) {
          let aligned = false, dx = 0, dy = 0;
          if (stub.side === 'L' || stub.side === 'R') {
            dy = ti.cy - by;
            if (dy >= -4.5 && dy <= 10.5) {
              const xOk = stub.side === 'L' ? (ti.cx <= bx + 6 && ti.cx >= tx - 10) : (ti.cx >= bx - 6 && ti.cx <= tx + 10);
              if (xOk) { aligned = true; dx = ti.cx - mx; }
            }
          } else {
            dx = ti.cx - bx;
            if (Math.abs(dx) <= 10.5) {
              const yOk = stub.side === 'B' ? (ti.cy <= by + 6 && ti.cy >= ty - 10) : (ti.cy >= by - 6 && ti.cy <= ty + 10);
              if (yOk) { aligned = true; dy = ti.cy - my; }
            }
          }
          if (aligned) {
            const perp = (stub.side === 'L' || stub.side === 'R') ? Math.abs(ti.b - by) : Math.abs(ti.cx - bx);
            const along = (stub.side === 'L' || stub.side === 'R') ? Math.abs(dx) : Math.abs(dy);
            const score = perp * 3.0 + along * 0.4;
            if (score < 30) pairs.push({ si, tiIdx, kp: pinByNum.get(tok), score, tier: 0 });
          }
        } else if (pinByPort.has(tok)) {
          let aligned = false;
          if (stub.side === 'L' || stub.side === 'R') {
            if (Math.abs(ti.cy - by) <= 7.5) {
              const inside = stub.side === 'L' ? (ti.l >= bx - 3 && ti.l <= bx + 35) : (ti.r <= bx + 3 && ti.r >= bx - 35);
              if (inside) aligned = true;
            }
          } else if (Math.abs(ti.cx - bx) <= 7.5) {
            aligned = true;
          }
          if (aligned) {
            const perp = (stub.side === 'L' || stub.side === 'R') ? Math.abs(ti.cy - by) : Math.abs(ti.cx - bx);
            const d = Math.hypot(ti.cx - bx, ti.cy - by);
            pairs.push({ si, tiIdx, kp: pinByPort.get(tok), score: perp * 3.0 + d * 0.3, tier: 1 });
          }
        }
      });
    }
    pairs.sort((a, b) => (a.tier - b.tier) || (a.score - b.score));
    const usedStub = new Set();
    const usedTi = new Set();
    const usedPinNum = new Set();
    for (const pr of pairs) {
      if (usedStub.has(pr.si) || usedTi.has(pr.tiIdx) || usedPinNum.has(pr.kp.pin)) continue;
      usedStub.add(pr.si);
      usedTi.add(pr.tiIdx);
      usedPinNum.add(pr.kp.pin);
      const stub = sb.stubs[pr.si];
      stub.pin = pr.kp.pin; stub.port = pr.kp.port; stub.net = pr.kp.net;
      detectedPins.push({
        ref: sb.refdes, pin: pr.kp.pin, port: pr.kp.port || '', net: pr.kp.net || '',
        tip: stub.tipPt, boxPt: stub.boxPt,
      });
    }
    for (let si = 0; si < sb.stubs.length; si++) {
      if (!usedStub.has(si)) unresolvedStubs.push(sb.stubs[si]);
    }
  }

  // 4b. Detect resistor zigzag bodies before building wire graph so zigzag segments are excluded from wireSegs
  const diagGrid = createGrid(16, rawDiagSegs.length);
  for (let i = 0; i < rawDiagSegs.length; i++) {
    const ds = rawDiagSegs[i];
    if (ds.len > 16) continue;
    diagGrid.insertBox(i, Math.min(ds.x1, ds.x2), Math.min(ds.y1, ds.y2), Math.max(ds.x1, ds.x2), Math.max(ds.y1, ds.y2));
  }
  const diagBodies = [];
  const diagBodyIndices = new Set();
  const usedDiag = new Set(gndDiagIndices);
  for (let i = 0; i < rawDiagSegs.length; i++) {
    if (usedDiag.has(i) || rawDiagSegs[i].len > 16) continue;
    const d0 = rawDiagSegs[i];
    const dmx = (d0.x1 + d0.x2) * 0.5, dmy = (d0.y1 + d0.y2) * 0.5;
    if (isPointInSymbolBox(dmx, dmy)) continue;
    const q = [i]; usedDiag.add(i);
    const cluster = [];
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, cnt = 0;
    while (q.length) {
      const curIdx = q.pop();
      cluster.push(curIdx);
      const cur = rawDiagSegs[curIdx];
      cnt++;
      x0 = Math.min(x0, cur.x1, cur.x2); x1 = Math.max(x1, cur.x1, cur.x2);
      y0 = Math.min(y0, cur.y1, cur.y2); y1 = Math.max(y1, cur.y1, cur.y2);
      diagGrid.forEachInBox(
        Math.min(cur.x1, cur.x2) - 3,
        Math.min(cur.y1, cur.y2) - 3,
        Math.max(cur.x1, cur.x2) + 3,
        Math.max(cur.y1, cur.y2) + 3,
        (j) => {
          if (usedDiag.has(j) || rawDiagSegs[j].len > 16) return;
          const o = rawDiagSegs[j];
          if (
            Math.hypot(cur.x1 - o.x1, cur.y1 - o.y1) < 3 || Math.hypot(cur.x1 - o.x2, cur.y1 - o.y2) < 3 ||
            Math.hypot(cur.x2 - o.x1, cur.y2 - o.y1) < 3 || Math.hypot(cur.x2 - o.x2, cur.y2 - o.y2) < 3
          ) { usedDiag.add(j); q.push(j); }
        }
      );
    }
    if (cnt >= 5 && (x1 - x0) < 60 && (y1 - y0) < 60) {
      for (let ci = 0; ci < cluster.length; ci++) diagBodyIndices.add(cluster[ci]);
      const orient = (y1 - y0) > (x1 - x0) ? 'V' : 'H';
      const cx = (x0 + x1) * 0.5, cy = (y0 + y1) * 0.5;
      diagBodies.push({
        cx, cy, orient,
        p1: orient === 'V' ? [cx, y1] : [x0, cy],
        p2: orient === 'V' ? [cx, y0] : [x1, cy],
      });
    }
  }

  // 5. Build Wire Connected-Components Graph (Union-Find + spatial grids)
  const wireSegs = [];
  for (let si = 0; si < rawSegs.length; si++) {
    if (gndSegIndices.has(si) || capPlateIndices.has(si) || internalSegIndices.has(si) || stubSegMap.has(si)) continue;
    const s = rawSegs[si];
    if (s.isDashed) continue;
    if (hasGreenWirePalette && s.colorClass !== 1) continue;
    wireSegs.push(s);
  }
  for (let di = 0; di < rawDiagSegs.length; di++) {
    if (gndDiagIndices.has(di) || diagBodyIndices.has(di)) continue;
    const ds = rawDiagSegs[di];
    if (ds.isDashed) continue;
    if (hasGreenWirePalette && ds.colorClass !== 1) continue;
    const dmx = (ds.x1 + ds.x2) * 0.5, dmy = (ds.y1 + ds.y2) * 0.5;
    if (isPointInSymbolBox(dmx, dmy)) continue;
    wireSegs.push({ x1: ds.x1, y1: ds.y1, x2: ds.x2, y2: ds.y2, isH: false, isV: false, len: ds.len });
  }
  const N = wireSegs.length;
  const parent = new Int32Array(N);
  for (let i = 0; i < N; i++) parent[i] = i;
  const find = (a) => { while (parent[a] !== a) { parent[a] = parent[parent[a]]; a = parent[a]; } return a; };
  const union = (a, b) => { const ra = find(a), rb = find(b); if (ra !== rb) parent[ra] = rb; };

  const wireJunctions = hasGreenWirePalette ? junctions.filter((j) => j.colorClass === 1 || j.colorClass === 0) : junctions;
  const juncGrid = createGrid(16, wireJunctions.length);
  for (let i = 0; i < wireJunctions.length; i++) {
    const j = wireJunctions[i];
    juncGrid.insertBox(i, j.x - j.r - 3, j.y - j.r - 3, j.x + j.r + 3, j.y + j.r + 3);
  }
  const hasJunctionNear = (x, y) => {
    let hit = false;
    juncGrid.forEachInBox(x, y, x, y, (ji) => {
      const j = wireJunctions[ji];
      if (Math.hypot(j.x - x, j.y - y) <= j.r + 2.8) { hit = true; return false; }
    });
    return hit;
  };

  const EPS = 1.6;
  const wireGrid = createGrid(32, N);
  for (let i = 0; i < N; i++) {
    const s = wireSegs[i];
    wireGrid.insertBox(i, Math.min(s.x1, s.x2), Math.min(s.y1, s.y2), Math.max(s.x1, s.x2), Math.max(s.y1, s.y2));
  }
  for (let i = 0; i < N; i++) {
    const a = wireSegs[i];
    wireGrid.forEachInBox(
      Math.min(a.x1, a.x2) - EPS,
      Math.min(a.y1, a.y2) - EPS,
      Math.max(a.x1, a.x2) + EPS,
      Math.max(a.y1, a.y2) + EPS,
      (j) => {
        if (j <= i) return;
        const b = wireSegs[j];
        if (a.isH && b.isH) {
          if (Math.abs(a.y1 - b.y1) <= EPS && a.x1 <= b.x2 + EPS && b.x1 <= a.x2 + EPS) union(i, j);
        } else if (a.isV && b.isV) {
          if (Math.abs(a.x1 - b.x1) <= EPS && a.y1 <= b.y2 + EPS && b.y1 <= a.y2 + EPS) union(i, j);
        } else if ((a.isH && b.isV) || (a.isV && b.isH)) {
          const h = a.isH ? a : b;
          const v = a.isV ? a : b;
          const ix = v.x1, iy = h.y1;
          if (ix >= h.x1 - EPS && ix <= h.x2 + EPS && iy >= v.y1 - EPS && iy <= v.y2 + EPS) {
            const atHEnd = Math.abs(ix - h.x1) <= EPS || Math.abs(ix - h.x2) <= EPS;
            const atVEnd = Math.abs(iy - v.y1) <= EPS || Math.abs(iy - v.y2) <= EPS;
            if (atHEnd || atVEnd || hasJunctionNear(ix, iy)) union(i, j);
          }
        } else {
          // General connectivity for diagonal wire segments and 45-degree bus taps:
          // connect if any endpoint touches the other segment within EPS, or if segments cross at a junction dot.
          if (
            schPointToSegDist(a.x1, a.y1, b.x1, b.y1, b.x2, b.y2) <= EPS ||
            schPointToSegDist(a.x2, a.y2, b.x1, b.y1, b.x2, b.y2) <= EPS ||
            schPointToSegDist(b.x1, b.y1, a.x1, a.y1, a.x2, a.y2) <= EPS ||
            schPointToSegDist(b.x2, b.y2, a.x1, a.y1, a.x2, a.y2) <= EPS
          ) {
            union(i, j);
          } else {
            const dx1 = a.x2 - a.x1, dy1 = a.y2 - a.y1;
            const dx2 = b.x2 - b.x1, dy2 = b.y2 - b.y1;
            const denom = dx1 * dy2 - dy1 * dx2;
            if (Math.abs(denom) > 1e-6) {
              const t = ((b.x1 - a.x1) * dy2 - (b.y1 - a.y1) * dx2) / denom;
              const u = ((b.x1 - a.x1) * dy1 - (b.y1 - a.y1) * dx1) / denom;
              if (t >= 0 && t <= 1 && u >= 0 && u <= 1) {
                const ix = a.x1 + t * dx1, iy = a.y1 + t * dy1;
                if (hasJunctionNear(ix, iy)) union(i, j);
              }
            }
          }
        }
      }
    );
  }

  const ccMap = new Map();
  const segToCC = new Array(N);
  for (let i = 0; i < N; i++) {
    const r = find(i);
    let cc = ccMap.get(r);
    if (!cc) { cc = { segs: [], votes: new Map(), net: null, touchesComps: new Set() }; ccMap.set(r, cc); }
    cc.segs.push(wireSegs[i]);
    segToCC[i] = cc;
  }
  const ccs = Array.from(ccMap.values());

  const findCCNearPoint = (px, py, maxDist = 2.5) => {
    let bestCC = null, bestD = maxDist;
    wireGrid.forEachInBox(px - maxDist, py - maxDist, px + maxDist, py + maxDist, (si) => {
      const s = wireSegs[si];
      const d = schPointToSegDist(px, py, s.x1, s.y1, s.x2, s.y2);
      if (d < bestD) { bestD = d; bestCC = segToCC[si]; }
    });
    return bestCC;
  };

  const addVote = (cc, net, weight) => {
    if (!cc || !net || !validNets.has(net)) return;
    cc.votes.set(net, (cc.votes.get(net) || 0) + weight);
  };

  // Seed votes from resolved IC pin tips, GND symbols, and visible net labels
  for (const pin of detectedPins) {
    const cc = findCCNearPoint(pin.tip[0], pin.tip[1], 3.0);
    if (cc && pin.net) { addVote(cc, pin.net, 10); cc.touchesComps.add(pin.ref); }
  }
  for (const stub of unresolvedStubs) {
    const cc = findCCNearPoint(stub.tipPt[0], stub.tipPt[1], 3.0);
    if (cc) { stub.cc = cc; cc.touchesComps.add(stub.sb.refdes); }
  }
  const gndNetName = validNets.has('GND') ? 'GND' : Array.from(validNets).find((n) => /^\/?[AP]?[AD]?GND$/i.test(n));
  if (gndNetName) {
    for (const g of gndAnchors) {
      const cc = findCCNearPoint(g.x, g.y, 4.0);
      if (cc) addVote(cc, gndNetName, 8);
    }
  }
  // Two-pass net label voting: tight labels vote on any wire; distant labels (18..48pt) only seed unlabeled wires.
  const distantNetVotes = [];
  for (const nt of netTexts) {
    let bestCC = null, bestD = 48;
    const qx0 = Math.min(nt.l, nt.r, nt.cx) - 48;
    const qx1 = Math.max(nt.l, nt.r, nt.cx) + 48;
    const qy0 = Math.min(nt.b, nt.cy) - 48;
    const qy1 = Math.max(nt.b, nt.cy) + 48;
    wireGrid.forEachInBox(qx0, qy0, qx1, qy1, (si) => {
      const s = wireSegs[si];
      // Prefer left/right/bottom of text label (labels sit above or beside wires, not below)
      const d = Math.min(
        schPointToSegDist(nt.l, nt.cy, s.x1, s.y1, s.x2, s.y2),
        schPointToSegDist(nt.r, nt.cy, s.x1, s.y1, s.x2, s.y2),
        schPointToSegDist(nt.cx, nt.b, s.x1, s.y1, s.x2, s.y2)
      );
      if (d < bestD) { bestD = d; bestCC = segToCC[si]; }
    });
    if (!bestCC) continue;
    if (bestD < 18) addVote(bestCC, nt.net, bestD < 10 ? 12 : 8);
    else distantNetVotes.push({ cc: bestCC, net: nt.net, d: bestD });
  }
  // Apply distant fallback votes only to CCs that still have zero votes (prevents cross-wire bleed)
  const distantByCC = new Map();
  for (const dv of distantNetVotes) {
    if (dv.cc.votes.size > 0) continue;
    let list = distantByCC.get(dv.cc);
    if (!list) { list = []; distantByCC.set(dv.cc, list); }
    list.push(dv);
  }
  for (const [cc, list] of distantByCC.entries()) {
    list.sort((a, b) => a.d - b.d);
    const closest = list[0];
    addVote(cc, closest.net, 6);
  }

  // 6. Detect IEC passive rectangles + 1-pin testpoints + 2-pin passives (diagBodies already extracted in 4b)
  const iecBodies = [];
  for (const sr of smallRects || []) {
    const rcx = (sr.x0 + sr.x1) * 0.5;
    const rcy = (sr.y0 + sr.y1) * 0.5;
    if (isPointInSymbolBox(rcx, rcy)) continue;
    const orient = sr.w >= sr.h ? 'H' : 'V';
    iecBodies.push({
      cx: rcx,
      cy: rcy,
      orient,
      p1: orient === 'H' ? [sr.x0, rcy] : [rcx, sr.y1],
      p2: orient === 'H' ? [sr.x1, rcy] : [rcx, sr.y0],
    });
  }

  const passiveBodies = [...capBodies, ...diagBodies, ...iecBodies];
  const passiveBodyGrid = passiveBodies.length > 0 ? createGrid(64, passiveBodies.length) : null;
  if (passiveBodyGrid) {
    for (let i = 0; i < passiveBodies.length; i++) {
      const pb = passiveBodies[i];
      passiveBodyGrid.insertBox(i, pb.cx, pb.cy, pb.cx, pb.cy);
    }
  }
  const passiveLinks = [];
  const tpComps = [];

  for (const ct of cleanCompTexts) {
    const pins = compPins.get(ct.refdes) || [];
    if (pins.length === 1) {
      tpComps.push({ ct, pin: pins[0] });
    } else if (pins.length === 2) {
      let bestBody = null, bestBD = 65, bestBodyIdx = Infinity;
      if (passiveBodyGrid) {
        passiveBodyGrid.forEachInBox(ct.cx - 65, ct.cy - 65, ct.cx + 65, ct.cy + 65, (pbIdx) => {
          const pb = passiveBodies[pbIdx];
          const d = Math.hypot(pb.cx - ct.cx, pb.cy - ct.cy);
          if (d < bestBD || (d === bestBD && pbIdx < bestBodyIdx)) {
            bestBD = d;
            bestBody = pb;
            bestBodyIdx = pbIdx;
          }
        });
      }
      let cc1 = null, cc2 = null, pt1 = null, pt2 = null;
      if (bestBody) {
        pt1 = bestBody.p1; pt2 = bestBody.p2;
        cc1 = findCCNearPoint(pt1[0], pt1[1], 10.0);
        cc2 = findCCNearPoint(pt2[0], pt2[1], 10.0);
      } else {
        const candMap = new Map();
        wireGrid.forEachInBox(ct.cx - 55, ct.cy - 55, ct.cx + 55, ct.cy + 55, (si) => {
          const s = wireSegs[si];
          const d = schPointToSegDist(ct.cx, ct.cy, s.x1, s.y1, s.x2, s.y2);
          if (d >= 55) return;
          const cc = segToCC[si];
          const prev = candMap.get(cc);
          if (!prev || d < prev.d) {
            const bPt = Math.hypot(ct.cx - s.x1, ct.cy - s.y1) < Math.hypot(ct.cx - s.x2, ct.cy - s.y2) ? [s.x1, s.y1] : [s.x2, s.y2];
            candMap.set(cc, { cc, d, pt: bPt });
          }
        });
        const cand = Array.from(candMap.values()).sort((a, b) => a.d - b.d);
        if (cand.length >= 2) { cc1 = cand[0].cc; pt1 = cand[0].pt; cc2 = cand[1].cc; pt2 = cand[1].pt; }
      }
      if (cc1 || cc2) {
        if (cc1) cc1.touchesComps.add(ct.refdes);
        if (cc2) cc2.touchesComps.add(ct.refdes);
        passiveLinks.push({ refdes: ct.refdes, pins, pt1, pt2, cc1, cc2 });
      }
    }
  }

  // Initial vote resolution before attaching 1-pin testpoints (so TPs prefer their net-matching wire!)
  for (const cc of ccs) {
    let bestNet = null, bestW = 0;
    for (const [n, w] of cc.votes.entries()) if (w > bestW) { bestW = w; bestNet = n; }
    if (bestNet && bestW >= 6) cc.net = bestNet;
  }

  // Attach 1-pin testpoints (prefer wire already matching TP's net, else closest wire below/near TP text)
  for (const { ct, pin } of tpComps) {
    let bestCC = null, bestScore = 36, bestPt = [ct.cx, ct.cy];
    wireGrid.forEachInBox(ct.cx - 35, ct.b - 35, ct.cx + 35, ct.b + 35, (si) => {
      const s = wireSegs[si];
      const d = schPointToSegDist(ct.cx, ct.b, s.x1, s.y1, s.x2, s.y2);
      if (d > 35) return;
      const cc = segToCC[si];
      const netBonus = (pin.net && cc.net === pin.net) ? -14 : 0;
      const sc = d + netBonus;
      if (sc < bestScore) {
        bestScore = sc;
        bestCC = cc;
        bestPt = Math.hypot(ct.cx - s.x1, ct.cy - s.y1) < Math.hypot(ct.cx - s.x2, ct.cy - s.y2) ? [s.x1, s.y1] : [s.x2, s.y2];
      }
    });
    if (bestCC) {
      if (pin.net && !bestCC.net) { addVote(bestCC, pin.net, 9); bestCC.net = pin.net; }
      bestCC.touchesComps.add(ct.refdes);
      detectedPins.push({ ref: ct.refdes, pin: pin.pin, port: pin.port || '', net: pin.net || '', tip: bestPt, boxPt: bestPt });
    }
  }

  // 7. Iterative Netlist Constraint Propagation (Hidden Nets!)
  const stubsByRef = new Map();
  for (const sb of symbolBoxes) {
    let stList = stubsByRef.get(sb.refdes);
    if (!stList) { stList = []; stubsByRef.set(sb.refdes, stList); }
    for (const st of sb.stubs) stList.push(st);
  }
  const netsByRefCache = new Map();
  const getNetsOfRef = (ref) => {
    let netSet = netsByRefCache.get(ref);
    if (!netSet) {
      netSet = new Set();
      const pins = compPins.get(ref);
      if (pins) {
        for (let i = 0; i < pins.length; i++) {
          const n = pins[i].net;
          if (n) netSet.add(n);
        }
      }
      netsByRefCache.set(ref, netSet);
    }
    return netSet;
  };
  for (let iter = 0; iter < 8; iter++) {
    let changed = false;
    // Rule A: 2-pin passive with one known side resolves the opposite side
    for (const pl of passiveLinks) {
      const n0 = pl.pins[0].net, n1 = pl.pins[1].net;
      if (!n0 || !n1 || n0 === n1) continue;
      if (pl.cc1 && pl.cc2 && pl.cc1 !== pl.cc2) {
        if (pl.cc1.net && !pl.cc2.net) {
          const other = pl.cc1.net === n0 ? n1 : (pl.cc1.net === n1 ? n0 : null);
          if (other) { pl.cc2.net = other; changed = true; }
        } else if (pl.cc2.net && !pl.cc1.net) {
          const other = pl.cc2.net === n0 ? n1 : (pl.cc2.net === n1 ? n0 : null);
          if (other) { pl.cc1.net = other; changed = true; }
        }
      }
    }
    // Rule B: Unresolved CC touched by >= 2 components -> unique net intersection
    for (const cc of ccs) {
      if (cc.net || cc.touchesComps.size < 2) continue;
      let inter = null;
      for (const ref of cc.touchesComps) {
        const netsOfRef = getNetsOfRef(ref);
        if (inter === null) {
          inter = netsOfRef;
        } else {
          const nextInter = new Set();
          for (const x of inter) {
            if (netsOfRef.has(x)) nextInter.add(x);
          }
          inter = nextInter;
          if (inter.size === 0) break;
        }
      }
      if (inter && inter.size === 1) {
        for (const onlyNet of inter) { cc.net = onlyNet; }
        changed = true;
      }
    }
    // Rule C: Pigeonhole deduction for multi-pin symbols with 1 remaining unassigned net & 1 unresolved CC
    for (const [ref, stList] of stubsByRef.entries()) {
      const unresolvedCCSet = new Set();
      const assignedNets = new Set();
      for (const st of stList) {
        if (st.net) assignedNets.add(st.net);
        else if (st.cc?.net) assignedNets.add(st.cc.net);
        else if (st.cc) unresolvedCCSet.add(st.cc);
      }
      if (unresolvedCCSet.size === 1) {
        const allNetsOfRef = getNetsOfRef(ref);
        let remNet = null;
        let remCount = 0;
        for (const n of allNetsOfRef) {
          if (!assignedNets.has(n)) {
            remNet = n;
            remCount++;
            if (remCount > 1) break;
          }
        }
        if (remCount === 1) {
          const [onlyCC] = unresolvedCCSet;
          onlyCC.net = remNet;
          changed = true;
        }
      }
    }
    if (!changed) break;
  }

  // 8. Resolve unnumbered symbol stubs (e.g. transistors without printed pin numbers) via resolved CC nets
  const usedPinsByRef = new Map();
  for (const dp of detectedPins) {
    if (!usedPinsByRef.has(dp.ref)) usedPinsByRef.set(dp.ref, new Set());
    usedPinsByRef.get(dp.ref).add(dp.pin);
  }
  for (const stub of unresolvedStubs) {
    const net = stub.cc?.net;
    if (!net) continue;
    const known = compPins.get(stub.sb.refdes) || [];
    const used = usedPinsByRef.get(stub.sb.refdes) || new Set();
    const match = known.find((kp) => kp.net === net && !used.has(kp.pin)) || known.find((kp) => kp.net === net);
    if (match) {
      used.add(match.pin);
      usedPinsByRef.set(stub.sb.refdes, used);
      detectedPins.push({
        ref: stub.sb.refdes, pin: match.pin, port: match.port || '', net: match.net || '',
        tip: stub.tipPt, boxPt: stub.boxPt,
      });
    }
  }

  // 9. Emit 2-pin passive pins aligned with resolved CC nets
  for (const pl of passiveLinks) {
    const [p0, p1] = pl.pins;
    let pinFor1 = p0, pinFor2 = p1;
    if (pl.cc1?.net && pl.cc1.net === p1.net && pl.cc1.net !== p0.net) { pinFor1 = p1; pinFor2 = p0; }
    else if (pl.cc2?.net && pl.cc2.net === p0.net && pl.cc2.net !== p1.net) { pinFor1 = p1; pinFor2 = p0; }
    if (pl.pt1) detectedPins.push({ ref: pl.refdes, pin: pinFor1.pin, port: pinFor1.port || '', net: pinFor1.net || '', tip: pl.pt1, boxPt: pl.pt1 });
    if (pl.pt2) detectedPins.push({ ref: pl.refdes, pin: pinFor2.pin, port: pinFor2.port || '', net: pinFor2.net || '', tip: pl.pt2, boxPt: pl.pt2 });
  }

  // 10. Normalize wires (grouped by net) & pins into 0..1 top-left canvas coordinates
  const normX = (x) => roundNum(Math.max(0, Math.min(1, x / pw)), 5);
  const normY = (y) => roundNum(Math.max(0, Math.min(1, 1.0 - y / ph)), 5);

  const wireByNet = new Map();
  for (const cc of ccs) {
    if (!cc.net || isUnsafeKey(cc.net)) continue;
    if (!wireByNet.has(cc.net)) wireByNet.set(cc.net, []);
    const arr = wireByNet.get(cc.net);
    for (const s of cc.segs) {
      arr.push([normX(s.x1), normY(s.y1), normX(s.x2), normY(s.y2)]);
    }
  }
  const wiresOut = [];
  for (const [net, segs] of wireByNet.entries()) {
    wiresOut.push({ net, segs });
  }

  const pinsOut = [];
  const seenPinKey = new Set();
  for (const dp of detectedPins) {
    if (!dp.ref || !dp.pin || isUnsafeKey(dp.ref)) continue;
    const tx = normX(dp.tip[0]), ty = normY(dp.tip[1]);
    const bx = normX(dp.boxPt[0]), by = normY(dp.boxPt[1]);
    const pk = `${dp.ref}|${dp.pin}|${Math.round(tx * 200)}|${Math.round(ty * 200)}`;
    if (seenPinKey.has(pk)) continue;
    seenPinKey.add(pk);
    const padX = Math.max(4.5 / pw, 0.0022);
    const padY = Math.max(4.5 / ph, 0.003);
    const x0 = roundNum(Math.max(0, Math.min(tx, bx) - padX), 5);
    const y0 = roundNum(Math.max(0, Math.min(ty, by) - padY), 5);
    const x1 = roundNum(Math.min(1, Math.max(tx, bx) + padX), 5);
    const y1 = roundNum(Math.min(1, Math.max(ty, by) + padY), 5);
    pinsOut.push({
      ref: dp.ref,
      pin: dp.pin,
      port: dp.port || '',
      net: dp.net || '',
      x: tx,
      y: ty,
      bx,
      by,
      b: [x0, y0, x1, y1],
    });
  }

  return { wires: wiresOut, pins: pinsOut, ignoredCompBoxes };
}

function canUseProcessorWorker() {
  return (
    typeof Worker !== 'undefined' &&
    typeof location !== 'undefined' &&
    (location.protocol === 'http:' || location.protocol === 'https:')
  );
}

function createProcessorWorkerClient() {
  if (!canUseProcessorWorker()) return null;
  let worker = null;
  try {
    const workerUrl = new URL('./processor.js', location.href).href;
    worker = new Worker(workerUrl);
  } catch (_) {
    return null;
  }
  let nextId = 1;
  const pending = new Map();
  let dead = false;

  worker.onmessage = (ev) => {
    const data = ev.data;
    if (!data || !data.id) return;
    const entry = pending.get(data.id);
    if (!entry) return;
    pending.delete(data.id);
    if (data.ok) entry.resolve(data.result);
    else entry.reject(new Error(data.error || 'Worker task failed'));
  };
  worker.onerror = (err) => {
    dead = true;
    const e = new Error(err?.message || 'Processor worker error');
    for (const entry of pending.values()) entry.reject(e);
    pending.clear();
  };

  return {
    call(cmd, payload, transfer = []) {
      if (dead) return Promise.reject(new Error('Worker terminated'));
      return new Promise((resolve, reject) => {
        const id = nextId++;
        pending.set(id, { resolve, reject });
        try {
          worker.postMessage({ id, cmd, ...payload }, transfer);
        } catch (err) {
          pending.delete(id);
          reject(err);
        }
      });
    },
    terminate() {
      dead = true;
      for (const entry of pending.values()) entry.reject(new Error('Worker terminated'));
      pending.clear();
      try { worker.terminate(); } catch (_) {}
    },
  };
}

function extractTextHotspots(textContent, pw, ph, compUpper, netExact, netUpper, netNorm, ignoredCompBoxes, singlePinComps = null, vpTransform = null) {
  const hotspots = [];
  const seenBoxes = new Set();
  const pageMat = buildPdfPageMatrix(pw, ph, vpTransform);
  const isIgnoredCompText = (canonical, tl, tb, tr, tt) => {
    if (!ignoredCompBoxes || !ignoredCompBoxes.length) return false;
    const tcx = (tl + tr) * 0.5;
    const tcy = (tb + tt) * 0.5;
    return ignoredCompBoxes.some(
      (ig) => ig.refdes === canonical && Math.hypot(ig.cx - tcx, ig.cy - tcy) < 10
    );
  };

  for (const item of textContent.items) {
    const str = (item.str || '').trim();
    if (!str || !item.transform) continue;

    const geom = computePdfTextGeometry(item, str, pageMat);
    const { l, b, r, t, boxForSpan } = geom;

    const rawTokens = tokenizeSchText(str, netExact, netUpper, netNorm);
    const totalChars = Math.max(1, str.length);
    let searchFrom = 0;

    for (const rawTok of rawTokens) {
      const raw = rawTok.replace(/^[.,;:]+|[.,;:]+$/g, '');
      if (!raw) continue;
      const pos = str.indexOf(rawTok, searchFrom);
      searchFrom = pos >= 0 ? pos + rawTok.length : searchFrom;

      let tl = l, tb = b, tr = r, tt = t;
      if (rawTokens.length > 1 && pos >= 0) {
        const f0 = pos / totalChars;
        const f1 = (pos + rawTok.length) / totalChars;
        const sub = boxForSpan(f0, f1);
        tl = sub.l; tb = sub.b; tr = sub.r; tt = sub.t;
      }

      const padX = Math.max((tr - tl) * 0.08, 2.5);
      const padY = Math.max((tt - tb) * 0.14, 2.5);
      const x0 = Math.max(0.0, (tl - padX) / pw);
      const x1 = Math.min(1.0, (tr + padX) / pw);
      const y0 = Math.max(0.0, 1.0 - (tt + padY) / ph);
      const y1 = Math.min(1.0, 1.0 - (tb - padY) / ph);

      if (x1 - x0 > 0.35 || y1 - y0 > 0.2) continue;

      const hit = classifySchToken(raw, compUpper, netExact, netUpper, netNorm, singlePinComps);
      const kind = hit ? hit.kind : null;
      const canonical = hit ? hit.canonical : null;

      if (kind === 'comp' && isIgnoredCompText(canonical, tl, tb, tr, tt)) {
        continue;
      }

      if (kind && canonical && !isUnsafeKey(canonical)) {
        const dedupKey = `${kind}|${canonical}|${Math.round(x0 * 200)}|${Math.round(y0 * 200)}`;
        if (seenBoxes.has(dedupKey)) continue;
        seenBoxes.add(dedupKey);
        hotspots.push({
          k: kind === 'comp' ? 'c' : 'n',
          id: canonical,
          b: [roundNum(x0, 5), roundNum(y0, 5), roundNum(x1, 5), roundNum(y1, 5)],
        });
      }
    }
  }
  return hotspots;
}

async function processSchematicPdf(file, validComponents, validNets, compPinsMap, onProgress) {
  const pdfjs = await loadPdfJs();
  const data = new Uint8Array(await file.arrayBuffer());
  const doc = await pdfjs.getDocument({
    data,
    useSystemFonts: true,
    isEvalSupported: false,
    enableScripting: false,
  }).promise;
  if (doc.numPages > MAX_PDF_PAGES) {
    try { await doc.destroy(); } catch (_) {}
    throw new Error(`Schematic PDF exceeds maximum allowed page count (${MAX_PDF_PAGES}).`);
  }

  const numPages = doc.numPages;
  const pagesOut = [];
  const pageDims = new Array(numPages + 1);
  const pendingTexts = new Array(numPages + 1);
  const analyzedFlags = new Uint8Array(numPages + 1);
  const compPages = Object.create(null);
  const netPages = Object.create(null);
  const pinPages = Object.create(null);

  const registerPageRef = (map, key, pageNum) => {
    if (!key || isUnsafeKey(key)) return;
    if (!Object.prototype.hasOwnProperty.call(map, key)) map[key] = [];
    if (!map[key].includes(pageNum)) map[key].push(pageNum);
  };

  // Phase 1a: Read page dimensions & text content across all pages
  for (let p = 1; p <= numPages; p++) {
    if (onProgress && (p === 1 || p === numPages || p % 5 === 0)) {
      onProgress(`Indexing schematic text (${p}/${numPages})...`);
    }
    const page = await doc.getPage(p);
    const vp1 = page.getViewport({ scale: 1.0 });
    pageDims[p] = {
      pw: vp1.width,
      ph: vp1.height,
      vpTransform: Array.isArray(vp1.transform) && vp1.transform.length === 6 ? vp1.transform.slice() : null,
    };
    pendingTexts[p] = await page.getTextContent();
    try { page.cleanup(); } catch (_) {}
  }

  const { compUpper, netExact, netUpper, netNorm, validNetSet, singlePinComps } = buildSchLookupMaps(
    validComponents,
    validNets,
    compPinsMap
  );

  // Phase 1b: Build hotspots & page index
  let defaultPageNum = 1;
  let foundCompPage = false;
  for (let p = 1; p <= numPages; p++) {
    const { pw, ph, vpTransform } = pageDims[p];
    const hotspots = extractTextHotspots(
      pendingTexts[p],
      pw,
      ph,
      compUpper,
      netExact,
      netUpper,
      netNorm,
      null,
      singlePinComps,
      vpTransform
    );
    for (const hs of hotspots) {
      registerPageRef(hs.k === 'c' ? compPages : netPages, hs.id, p);
    }
    if (!foundCompPage && hotspots.some((h) => h.k === 'c')) {
      defaultPageNum = p;
      foundCompPage = true;
    }

    pagesOut.push({
      page: p,
      title: `Sheet ${p}`,
      png: '',
      width: roundNum(pw, 1),
      height: roundNum(ph, 1),
      hotspots,
      wires: [],
      pins: [],
    });
  }

  // Lazy on-demand page renderer with LRU cache (max 4 rendered pages in RAM) + ImageBitmap
  // plus on-demand native-resolution viewport renderer for original PDF quality at any zoom.
  const LRU_MAX = 4;
  const renderCache = new Map(); // pageNum -> { img, width, height }
  const inFlightRender = new Map(); // pageNum -> Promise<{ img, width, height }>
  const inFlightAnalyze = new Map(); // pageNum -> Promise<void>
  let scratchCanvas = null;
  let vpScratchCanvas = null;
  let activeVpTask = null;
  let vpRenderChain = Promise.resolve();
  let vpReqSeq = 0;
  let destroyed = false;
  let bgStarted = false;
  let analyzeWorker = null;
  let analyzeWorkerReady = null;
  let analyzedCount = 0;

  const canAnalyze = Boolean(((compPinsMap && compPinsMap.size > 0) || validNetSet.size > 0) && pdfjs.OPS);

  const disposeRenderedEntry = (entry) => {
    if (!entry || !entry.img) return;
    if (typeof ImageBitmap !== 'undefined' && entry.img instanceof ImageBitmap) {
      try { entry.img.close(); } catch (_) {}
    } else if (typeof HTMLCanvasElement !== 'undefined' && entry.img instanceof HTMLCanvasElement) {
      entry.img.width = 0;
      entry.img.height = 0;
    }
  };

  const renderPage = async (pageNum) => {
    if (destroyed || pageNum < 1 || pageNum > numPages) return null;
    if (renderCache.has(pageNum)) {
      const hit = renderCache.get(pageNum);
      renderCache.delete(pageNum);
      renderCache.set(pageNum, hit);
      return hit;
    }
    if (inFlightRender.has(pageNum)) return inFlightRender.get(pageNum);

    const task = (async () => {
      const page = await doc.getPage(pageNum);
      const dims = pageDims[pageNum] || (() => {
        const vp1 = page.getViewport({ scale: 1.0 });
        return { pw: vp1.width, ph: vp1.height };
      })();
      // High-res overview bitmap (~3600px longest side, capped at 4096px/side & 16M px); zoomed views re-render directly from original PDF vectors
      const MAX_OVERVIEW_DIM = 4096;
      const MAX_OVERVIEW_PIXELS = 16777216;
      const safePw = Number.isFinite(dims && dims.pw) && dims.pw > 0 ? dims.pw : 1;
      const safePh = Number.isFinite(dims && dims.ph) && dims.ph > 0 ? dims.ph : 1;
      let targetScale = Math.min(3.5, 3600 / Math.max(1, safePw, safePh));
      if (!Number.isFinite(targetScale) || targetScale <= 0) targetScale = 1.0;
      let vp = page.getViewport({ scale: targetScale });
      let rawW = Number.isFinite(vp.width) && vp.width > 0 ? vp.width : 1;
      let rawH = Number.isFinite(vp.height) && vp.height > 0 ? vp.height : 1;
      let cw = Math.max(1, Math.round(rawW));
      let ch = Math.max(1, Math.round(rawH));
      if (cw > MAX_OVERVIEW_DIM || ch > MAX_OVERVIEW_DIM || cw * ch > MAX_OVERVIEW_PIXELS) {
        const dimFactor = Math.min(MAX_OVERVIEW_DIM / cw, MAX_OVERVIEW_DIM / ch);
        const pixelFactor = Math.sqrt(MAX_OVERVIEW_PIXELS / (cw * ch));
        const clampFactor = Math.min(1, dimFactor, pixelFactor);
        if (Number.isFinite(clampFactor) && clampFactor > 0 && clampFactor < 1) {
          targetScale *= clampFactor;
          vp = page.getViewport({ scale: targetScale });
          rawW = Number.isFinite(vp.width) && vp.width > 0 ? vp.width : 1;
          rawH = Number.isFinite(vp.height) && vp.height > 0 ? vp.height : 1;
        }
        cw = Math.max(1, Math.min(MAX_OVERVIEW_DIM, Math.round(rawW)));
        ch = Math.max(1, Math.min(MAX_OVERVIEW_DIM, Math.round(rawH)));
        if (cw * ch > MAX_OVERVIEW_PIXELS) {
          const finalFactor = Math.sqrt(MAX_OVERVIEW_PIXELS / (cw * ch));
          cw = Math.max(1, Math.min(MAX_OVERVIEW_DIM, Math.floor(cw * finalFactor)));
          ch = Math.max(1, Math.min(MAX_OVERVIEW_DIM, Math.floor(ch * finalFactor)));
        }
      }

      const useBitmap = typeof createImageBitmap === 'function';
      let targetCanvas;
      if (useBitmap) {
        if (!scratchCanvas) scratchCanvas = document.createElement('canvas');
        targetCanvas = scratchCanvas;
      } else {
        targetCanvas = document.createElement('canvas');
      }
      targetCanvas.width = cw;
      targetCanvas.height = ch;
      const ctx = targetCanvas.getContext('2d', { alpha: false });
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, cw, ch);
      await page.render({ canvasContext: ctx, viewport: vp }).promise;
      try { page.cleanup(); } catch (_) {}

      let img;
      if (useBitmap) {
        img = await createImageBitmap(targetCanvas);
        targetCanvas.width = 0;
        targetCanvas.height = 0;
      } else {
        img = targetCanvas;
      }

      const entry = { img, width: cw, height: ch };
      if (destroyed) {
        disposeRenderedEntry(entry);
        return null;
      }
      renderCache.set(pageNum, entry);
      while (renderCache.size > LRU_MAX) {
        const oldestKey = renderCache.keys().next().value;
        const oldest = renderCache.get(oldestKey);
        renderCache.delete(oldestKey);
        disposeRenderedEntry(oldest);
      }
      return entry;
    })().finally(() => {
      inFlightRender.delete(pageNum);
    });

    inFlightRender.set(pageNum, task);
    return task;
  };

  const renderViewport = (pageNum, u0, v0, u1, v1, fullPxW, fullPxH) => {
    if (destroyed || pageNum < 1 || pageNum > numPages || typeof document === 'undefined') {
      return Promise.resolve(null);
    }
    const reqId = ++vpReqSeq;
    if (activeVpTask) {
      try { activeVpTask.cancel(); } catch (_) {}
    }

    const run = async () => {
      if (destroyed || reqId !== vpReqSeq) return null;
      const cu0 = Math.max(0, Math.min(1, u0));
      const cv0 = Math.max(0, Math.min(1, v0));
      const cu1 = Math.max(cu0, Math.min(1, u1));
      const cv1 = Math.max(cv0, Math.min(1, v1));
      if (cu1 - cu0 < 1e-6 || cv1 - cv0 < 1e-6) return null;

      const page = await doc.getPage(pageNum);
      if (destroyed || reqId !== vpReqSeq) return null;
      const dims = pageDims[pageNum] || (() => {
        const vp1 = page.getViewport({ scale: 1.0 });
        return { pw: vp1.width, ph: vp1.height };
      })();

      const MAX_TILE_DIM = 4096;
      const MIN_PDF_SCALE = 1e-4;
      const safePw = Number.isFinite(dims && dims.pw) && dims.pw > 0 ? dims.pw : 1;
      const safePh = Number.isFinite(dims && dims.ph) && dims.ph > 0 ? dims.ph : 1;
      const safeFullPxW = Number.isFinite(fullPxW) && fullPxW > 0 ? fullPxW : safePw;
      let pdfScale = Math.min(64, Math.max(MIN_PDF_SCALE, safeFullPxW / Math.max(1, safePw)));
      let vpFullW = Math.max(1, safePw * pdfScale);
      let vpFullH = Math.max(1, safePh * pdfScale);
      let cropX = Math.floor(cu0 * vpFullW);
      let cropY = Math.floor(cv0 * vpFullH);
      let cropX2 = Math.min(Math.ceil(vpFullW), Math.ceil(cu1 * vpFullW));
      let cropY2 = Math.min(Math.ceil(vpFullH), Math.ceil(cv1 * vpFullH));
      let tileW = Math.max(1, cropX2 - cropX);
      let tileH = Math.max(1, cropY2 - cropY);

      if (tileW > MAX_TILE_DIM || tileH > MAX_TILE_DIM) {
        const shrink = MAX_TILE_DIM / Math.max(tileW, tileH);
        pdfScale = Math.max(MIN_PDF_SCALE, pdfScale * shrink);
        vpFullW = Math.max(1, safePw * pdfScale);
        vpFullH = Math.max(1, safePh * pdfScale);
        cropX = Math.floor(cu0 * vpFullW);
        cropY = Math.floor(cv0 * vpFullH);
        cropX2 = Math.min(Math.ceil(vpFullW), Math.ceil(cu1 * vpFullW));
        cropY2 = Math.min(Math.ceil(vpFullH), Math.ceil(cv1 * vpFullH));
        tileW = Math.max(1, Math.min(MAX_TILE_DIM, cropX2 - cropX));
        tileH = Math.max(1, Math.min(MAX_TILE_DIM, cropY2 - cropY));
      }

      const vp = page.getViewport({ scale: pdfScale, offsetX: -cropX, offsetY: -cropY });
      const useBitmap = typeof createImageBitmap === 'function';
      let targetCanvas;
      if (useBitmap) {
        if (!vpScratchCanvas) vpScratchCanvas = document.createElement('canvas');
        targetCanvas = vpScratchCanvas;
      } else {
        targetCanvas = document.createElement('canvas');
      }
      targetCanvas.width = tileW;
      targetCanvas.height = tileH;
      const ctx = targetCanvas.getContext('2d', { alpha: false });
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, tileW, tileH);

      const renderTask = page.render({ canvasContext: ctx, viewport: vp });
      activeVpTask = renderTask;
      try {
        await renderTask.promise;
      } catch (err) {
        if (err && (err.name === 'RenderingCancelledException' || /cancel/i.test(String(err.message || '')))) {
          return null;
        }
        throw err;
      } finally {
        if (activeVpTask === renderTask) activeVpTask = null;
      }

      if (destroyed || reqId !== vpReqSeq) {
        if (!useBitmap) { targetCanvas.width = 0; targetCanvas.height = 0; }
        return null;
      }

      let img;
      if (useBitmap) {
        img = await createImageBitmap(targetCanvas);
        targetCanvas.width = 0;
        targetCanvas.height = 0;
      } else {
        img = targetCanvas;
      }

      const entry = {
        img,
        width: tileW,
        height: tileH,
        u0: cropX / vpFullW,
        v0: cropY / vpFullH,
        u1: (cropX + tileW) / vpFullW,
        v1: (cropY + tileH) / vpFullH,
        fullW: vpFullW,
        fullH: vpFullH,
        pageNum,
      };
      if (destroyed || reqId !== vpReqSeq) {
        disposeRenderedEntry(entry);
        return null;
      }
      return entry;
    };

    const chained = vpRenderChain.catch(() => {}).then(run);
    vpRenderChain = chained.catch(() => {});
    return chained;
  };

  const getAnalyzeWorker = () => {
    if (!canAnalyze || destroyed || !canUseProcessorWorker()) return null;
    if (!analyzeWorker) {
      analyzeWorker = createProcessorWorkerClient();
      if (analyzeWorker) {
        analyzeWorkerReady = analyzeWorker.call('initSchContext', {
          OPS: pdfjs.OPS,
          compPinsEntries: Array.from(compPinsMap.entries()),
          validComps: Array.from(validComponents || []),
          validNets: Array.from(validNetSet),
        }).catch(() => {
          try { analyzeWorker?.terminate(); } catch (_) {}
          analyzeWorker = null;
          analyzeWorkerReady = null;
        });
      }
    }
    return analyzeWorker;
  };

  const applyAnalyzedResult = (pageNum, analyzed) => {
    const pgObj = pagesOut[pageNum - 1];
    if (!pgObj) return;
    pgObj.wires = analyzed.wires || [];
    pgObj.pins = analyzed.pins || [];

    // Filter out false component hotspots that turned out to be symbol pin numbers
    if (analyzed.ignoredCompBoxes && analyzed.ignoredCompBoxes.length && pgObj.hotspots.length) {
      const dims = pageDims[pageNum];
      const pw = dims ? dims.pw : 1;
      const ph = dims ? dims.ph : 1;
      pgObj.hotspots = pgObj.hotspots.filter((hs) => {
        if (hs.k !== 'c') return true;
        const cx = ((hs.b[0] + hs.b[2]) * 0.5) * pw;
        const cy = (1.0 - (hs.b[1] + hs.b[3]) * 0.5) * ph;
        return !analyzed.ignoredCompBoxes.some(
          (ig) => ig.refdes === hs.id && Math.hypot(ig.cx - cx, ig.cy - cy) < 12
        );
      });
    }

    for (const w of pgObj.wires) {
      registerPageRef(netPages, w.net, pageNum);
    }
    for (const pn of pgObj.pins) {
      registerPageRef(pinPages, `${pn.ref}.${pn.pin}`, pageNum);
      registerPageRef(compPages, pn.ref, pageNum);
    }
  };

  const ensurePageAnalyzed = async (pageNum) => {
    if (!canAnalyze || destroyed || pageNum < 1 || pageNum > numPages) return false;
    if (analyzedFlags[pageNum]) return false;
    if (inFlightAnalyze.has(pageNum)) {
      await inFlightAnalyze.get(pageNum);
      return true;
    }

    const task = (async () => {
      const page = await doc.getPage(pageNum);
      const dims = pageDims[pageNum];
      const pw = dims.pw;
      const ph = dims.ph;
      const vpTransform = dims.vpTransform || null;
      const textContent = pendingTexts[pageNum] || (await page.getTextContent());
      const opList = await page.getOperatorList();
      try { page.cleanup(); } catch (_) {}
      pendingTexts[pageNum] = null;

      if (destroyed) return;
      let analyzed = { wires: [], pins: [], ignoredCompBoxes: [] };
      try {
        const wClient = getAnalyzeWorker();
        if (wClient && analyzeWorkerReady) {
          await analyzeWorkerReady;
          if (analyzeWorker && !destroyed) {
            analyzed = await analyzeWorker.call('analyzePage', { opList, textContent, pw, ph, vpTransform });
          } else {
            analyzed = analyzeSchematicPage(
              opList, pdfjs.OPS, textContent, pw, ph, compPinsMap, compUpper, netExact, netUpper, netNorm, validNetSet, singlePinComps, vpTransform
            );
          }
        } else {
          analyzed = analyzeSchematicPage(
            opList, pdfjs.OPS, textContent, pw, ph, compPinsMap, compUpper, netExact, netUpper, netNorm, validNetSet, singlePinComps, vpTransform
          );
        }
      } catch (_) {
        try {
          analyzed = analyzeSchematicPage(
            opList, pdfjs.OPS, textContent, pw, ph, compPinsMap, compUpper, netExact, netUpper, netNorm, validNetSet, singlePinComps, vpTransform
          );
        } catch (__) {
          analyzed = { wires: [], pins: [], ignoredCompBoxes: [] };
        }
      }

      if (destroyed) return;
      applyAnalyzedResult(pageNum, analyzed);
      if (!analyzedFlags[pageNum]) {
        analyzedFlags[pageNum] = 1;
        analyzedCount++;
      }
    })().finally(() => {
      inFlightAnalyze.delete(pageNum);
    });

    inFlightAnalyze.set(pageNum, task);
    await task;
    return true;
  };

  const startBackgroundAnalysis = (onPageDone, onAllDone) => {
    if (bgStarted || destroyed) return;
    bgStarted = true;
    if (!canAnalyze || analyzedCount >= numPages) {
      if (typeof onAllDone === 'function') onAllDone();
      return;
    }
    const yieldTick = () => new Promise((r) => setTimeout(r, 0));
    (async () => {
      for (let p = 1; p <= numPages; p++) {
        if (destroyed) return;
        if (analyzedFlags[p]) continue;
        await ensurePageAnalyzed(p);
        if (destroyed) return;
        if (typeof onPageDone === 'function') {
          try { onPageDone(p, analyzedCount, numPages); } catch (_) {}
        }
        await yieldTick();
      }
      if (analyzeWorker) {
        analyzeWorker.terminate();
        analyzeWorker = null;
        analyzeWorkerReady = null;
      }
      if (!destroyed && typeof onAllDone === 'function') {
        try { onAllDone(); } catch (_) {}
      }
    })();
  };

  const destroy = () => {
    if (destroyed) return;
    destroyed = true;
    vpReqSeq++;
    if (activeVpTask) {
      try { activeVpTask.cancel(); } catch (_) {}
      activeVpTask = null;
    }
    if (analyzeWorker) {
      analyzeWorker.terminate();
      analyzeWorker = null;
      analyzeWorkerReady = null;
    }
    for (const entry of renderCache.values()) disposeRenderedEntry(entry);
    renderCache.clear();
    if (scratchCanvas) {
      scratchCanvas.width = 0;
      scratchCanvas.height = 0;
      scratchCanvas = null;
    }
    if (vpScratchCanvas) {
      vpScratchCanvas.width = 0;
      vpScratchCanvas.height = 0;
      vpScratchCanvas = null;
    }
    pendingTexts.fill(null);
    try { doc.destroy(); } catch (_) {}
  };

  const pdfRuntime = {
    numPages,
    getAnalyzedCount: () => analyzedCount,
    isPageAnalyzed: (p) => Boolean(analyzedFlags[p]),
    renderPage,
    renderViewport,
    ensurePageAnalyzed,
    startBackgroundAnalysis,
    destroy,
  };

  // Pre-render & analyze ONLY the initial sheet so the viewer opens immediately with full cross-probing on page 1
  if (onProgress) onProgress(`Preparing initial schematic sheet (${defaultPageNum}/${numPages})...`);
  if (typeof document !== 'undefined') {
    await renderPage(defaultPageNum);
  }
  if (canAnalyze) {
    await ensurePageAnalyzed(defaultPageNum);
  }

  return {
    source: file.name,
    pages: pagesOut,
    pageBlobs: [],
    comp_pages: compPages,
    net_pages: netPages,
    pin_pages: pinPages,
    pdfRuntime,
  };
}

// ─────────────────────────────────────────────────────────────────────────────
// 6B. Siemens VisECAD (.ccz) Parser & Vector Schematic Renderer
// ─────────────────────────────────────────────────────────────────────────────

function cczTransformPt(lx, ly, cx, cy, angleRad, mirror) {
  const m = Number(mirror) || 0;
  const mx = m === 1 || m === 3 ? -lx : lx;
  const my = m === 2 ? -ly : ly;
  const c = Math.cos(angleRad || 0);
  const s = Math.sin(angleRad || 0);
  return [cx + mx * c - my * s, cy + mx * s + my * c];
}

function expandCczBulgePoints(rawPnts, closed, maxSegDeg = 12.0) {
  const n = rawPnts.length;
  if (!n) return [];
  const out = [[rawPnts[0].x, rawPnts[0].y]];
  const edgeCount = closed ? n : n - 1;
  for (let i = 0; i < edgeCount; i++) {
    const p1 = rawPnts[i];
    const p2 = rawPnts[(i + 1) % n];
    const b = p1.bulge || 0;
    if (Math.abs(b) > 1e-6) {
      const dx = p2.x - p1.x;
      const dy = p2.y - p1.y;
      const chord = Math.hypot(dx, dy);
      if (chord > 1e-9) {
        const sweep = 4.0 * Math.atan(b);
        const h = ((chord / 2.0) * (1.0 - b * b)) / (2.0 * b);
        const nx = -dy / chord;
        const ny = dx / chord;
        const xc = (p1.x + p2.x) / 2.0 + nx * h;
        const yc = (p1.y + p2.y) / 2.0 + ny * h;
        const R = Math.hypot(p1.x - xc, p1.y - yc);
        const a0 = Math.atan2(p1.y - yc, p1.x - xc);
        const steps = Math.max(2, Math.min(48, Math.ceil((Math.abs(sweep) * 180.0) / Math.PI / maxSegDeg)));
        for (let k = 1; k <= steps; k++) {
          const a = a0 + (sweep * k) / steps;
          out.push([xc + R * Math.cos(a), yc + R * Math.sin(a)]);
        }
        continue;
      }
    }
    out.push([p2.x, p2.y]);
  }
  return out;
}

function readCczPolyPoints(polyEl) {
  const pnts = [];
  for (let c = polyEl.firstElementChild; c; c = c.nextElementSibling) {
    if (c.tagName !== 'Pnt') continue;
    const x = parseFloat(c.getAttribute('x') || '0');
    const y = parseFloat(c.getAttribute('y') || '0');
    const bulge = parseFloat(c.getAttribute('bulge') || '0');
    if (Number.isFinite(x) && Number.isFinite(y)) {
      pnts.push({ x, y, bulge: Number.isFinite(bulge) ? bulge : 0 });
    }
  }
  return pnts;
}

function decodeCczText(raw) {
  let s = String(raw || '');
  if (!s) return '';
  // Decode up to 2 passes to handle double-encoded CAMCAD entities like "&amp;#xa;"
  for (let pass = 0; pass < 2; pass++) {
    const next = s
      .replace(/&#x([0-9a-fA-F]+);/gi, (_, hex) => {
        const cp = parseInt(hex, 16);
        return Number.isFinite(cp) && cp > 0 && cp <= 0x10ffff ? String.fromCodePoint(cp) : '';
      })
      .replace(/&#(\d+);/g, (_, dec) => {
        const cp = parseInt(dec, 10);
        return Number.isFinite(cp) && cp > 0 && cp <= 0x10ffff ? String.fromCodePoint(cp) : '';
      })
      .replace(/&nbsp;/gi, ' ')
      .replace(/&lt;/gi, '<')
      .replace(/&gt;/gi, '>')
      .replace(/&quot;/gi, '"')
      .replace(/&apos;/gi, "'")
      .replace(/&amp;/gi, '&');
    if (next === s) break;
    s = next;
  }
  return s.replace(/\r\n?/g, '\n').replace(/\t/g, '  ');
}

function readCczAttribs(el, kwMap) {
  const out = {};
  for (let c = el.firstElementChild; c; c = c.nextElementSibling) {
    if (c.tagName !== 'Attrib') continue;
    const kIdx = c.getAttribute('key') || '';
    const kName = kwMap.get(kIdx) || kIdx;
    if (!kName || isUnsafeKey(kName)) continue;
    out[kName] = decodeCczText(c.getAttribute('val') || '');
  }
  return out;
}

function decodeCczBytes(bytes) {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch (_) {
    return new TextDecoder('iso-8859-1').decode(bytes);
  }
}

async function readCczXmlText(file) {
  const buf = await file.arrayBuffer();
  const bytes = new Uint8Array(buf);
  if (bytes.length < 4) {
    throw new Error(`VisECAD file "${file.name}" is empty or truncated.`);
  }

  let target = null;
  // 1. Standard ZIP-compressed .ccz (PK\x03\x04)
  if (bytes[0] === 0x50 && bytes[1] === 0x4b && bytes[2] === 0x03 && bytes[3] === 0x04) {
    const zip = await parseZip(buf);
    const targetName = zip.names.find((n) => /\.(cc|xml)$/i.test(n)) || zip.names[0] || '';
    target = targetName ? await zip.readBytes(targetName) : null;
  } else if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
    // 2. GZIP-compressed .ccz
    target = await decompressStreamBytes(bytes, 'gzip');
  } else {
    // 3. Uncompressed plain-text CAMCAD XML saved with .ccz or .cc extension
    let off = 0;
    if (bytes[0] === 0xef && bytes[1] === 0xbb && bytes[2] === 0xbf) off = 3; // UTF-8 BOM
    while (off < Math.min(bytes.length, 64) && (bytes[off] === 0x20 || bytes[off] === 0x09 || bytes[off] === 0x0d || bytes[off] === 0x0a)) {
      off++;
    }
    if (off < bytes.length && bytes[off] === 0x3c) { // '<'
      target = off > 0 ? bytes.subarray(off) : bytes;
    }
  }

  if (!target) {
    throw new Error(`VisECAD file "${file.name}" is neither a valid ZIP/GZIP archive nor plain CAMCAD XML.`);
  }

  const xmlText = decodeCczBytes(target);
  if (/<CCZEncrypt\b/i.test(xmlText.slice(0, 512))) {
    throw new Error(`"${file.name}" is an encrypted VisECAD file (<CCZEncrypt>) and cannot be opened directly. Please export an unencrypted .ccz/.cc file instead.`);
  }
  return xmlText;
}

async function classifyCczFile(file) {
  const byName = guessCczRoleFromName(file.name);
  if (byName) return byName;
  const xmlText = await readCczXmlText(file);
  const fileTagMatch = xmlText.match(/<File\b[^>]*\bgeomType="(\d+)"/i);
  if (fileTagMatch) {
    return fileTagMatch[1] === '17' ? 'schCcz' : 'pcbCcz';
  }
  if (xmlText.includes('SymbolGraphic') || xmlText.includes('SignalGraphic')) {
    return 'schCcz';
  }
  return 'pcbCcz';
}

async function parseCczDocument(file) {
  const xmlText = await readCczXmlText(file);
  const doc = new DOMParser().parseFromString(xmlText, 'application/xml');
  const parseErr = doc.querySelector('parsererror');
  if (parseErr) {
    throw new Error(`Invalid CAMCAD XML inside "${file.name}": ${parseErr.textContent?.slice(0, 120) || 'parse error'}`);
  }
  const root = doc.documentElement;
  if (!root || root.tagName !== 'CCDoc') {
    throw new Error(`Unsupported XML root "${root?.tagName || ''}" in "${file.name}" (expected <CCDoc>).`);
  }

  const kwMap = new Map();
  const kwParent = root.querySelector(':scope > Keywords');
  if (kwParent) {
    for (let c = kwParent.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName === 'Keyword') {
        kwMap.set(c.getAttribute('index') || '', c.getAttribute('CCKeyword') || '');
      }
    }
  }

  const layers = new Map();
  const layersParent = root.querySelector(':scope > Layers');
  if (layersParent) {
    for (let c = layersParent.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName !== 'Layer') continue;
      const num = c.getAttribute('num') || '';
      layers.set(num, {
        num,
        name: c.getAttribute('name') || `Layer_${num}`,
        layerType: parseInt(c.getAttribute('layerType') || '0', 10),
        color: parseInt(c.getAttribute('color') || '0', 10),
        mirror: c.getAttribute('mirror') || '',
        electricStackup: parseInt(c.getAttribute('electricStackup') || '0', 10),
        artworkStackup: parseInt(c.getAttribute('artworkStackup') || '0', 10),
      });
    }
  }

  const geoms = new Map();
  const geomsParent = root.querySelector(':scope > Geometries');
  if (geomsParent) {
    for (let c = geomsParent.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName === 'Geometry') {
        geoms.set(c.getAttribute('num') || '', c);
      }
    }
  }

  const widths = new Map();
  const wtParent = root.querySelector(':scope > WidthTable');
  if (wtParent) {
    for (let c = wtParent.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName !== 'Width') continue;
      const idx = c.getAttribute('index') || '';
      const gNum = c.getAttribute('geomNum') || '';
      const g = geoms.get(gNum);
      const sz = g ? parseFloat(g.getAttribute('sizeA') || '0') : 0;
      widths.set(idx, Number.isFinite(sz) ? sz : 0);
    }
  }

  const fileEl = root.querySelector(':scope > Files > File');
  return { root, kwMap, layers, geoms, widths, fileEl };
}

function getCczApertureShape(geomEl, geoms) {
  if (!geomEl) return { st: 0, w: 0.2, h: 0.2 };
  const shape = parseInt(geomEl.getAttribute('shape') || '1', 10);
  const sizeA = parseFloat(geomEl.getAttribute('sizeA') || '0');
  const sizeB = parseFloat(geomEl.getAttribute('sizeB') || '0');
  if (shape === 1) {
    const d = sizeA > 0 ? sizeA : 0.2;
    return { st: 0, w: roundNum(d), h: roundNum(d) };
  }
  if (shape === 2) {
    const d = sizeA > 0 ? sizeA : 0.2;
    return { st: 1, w: roundNum(d), h: roundNum(d) };
  }
  if (shape === 3) {
    const w = sizeA > 0 ? sizeA : 0.2;
    const h = sizeB > 0 ? sizeB : w;
    return { st: 1, w: roundNum(w), h: roundNum(h) };
  }
  if (shape === 4 || shape === 5) {
    const w = sizeA > 0 ? sizeA : 0.2;
    const h = sizeB > 0 ? sizeB : w;
    return { st: 2, w: roundNum(w), h: roundNum(h) };
  }
  if (shape === 6) {
    // Custom polygon aperture: sizeA holds the polygon geometry number
    const customG = geoms.get(String(Math.round(sizeA)));
    if (customG) {
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      const pnts = customG.getElementsByTagName('Pnt');
      for (let i = 0; i < pnts.length; i++) {
        const x = parseFloat(pnts[i].getAttribute('x') || '0');
        const y = parseFloat(pnts[i].getAttribute('y') || '0');
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
      if (Number.isFinite(minX) && maxX > minX && maxY > minY) {
        return { st: 1, w: roundNum(maxX - minX), h: roundNum(maxY - minY) };
      }
    }
  }
  return { st: 0, w: roundNum(sizeA > 0 ? sizeA : 0.2), h: roundNum(sizeA > 0 ? sizeA : 0.2) };
}

async function parsePcbCczFile(file, onProgress) {
  const report = (msg) => {
    if (typeof onProgress === 'function') onProgress(msg);
  };
  report(`Parsing VisECAD PCB (${file.name})...`);
  const { root, kwMap, layers, geoms, widths, fileEl } = await parseCczDocument(file);
  if (!fileEl) {
    throw new Error(`VisECAD PCB file "${file.name}" has no <File> entry.`);
  }
  const topGeomNum = fileEl.getAttribute('geomNum') || '';
  const topGeom = geoms.get(topGeomNum);
  if (!topGeom) {
    throw new Error(`VisECAD PCB file "${file.name}" is missing top geometry #${topGeomNum}.`);
  }

  // 1. Nets & component pin-to-net mapping
  const netNames = ['$NONE$'];
  const netNameToIdx = new Map([['$NONE$', 0]]);
  const compPinNets = new Map(); // "REF|PIN" -> netName
  const compNetSets = new Map(); // "REF" -> Set<netName>
  const compPinCoordsFromNets = new Map(); // "REF" -> [{ pin, x, y, net }]

  const netEls = root.getElementsByTagName('Net');
  for (let i = 0; i < netEls.length; i++) {
    const nEl = netEls[i];
    const nName = (nEl.getAttribute('name') || '').trim();
    if (!nName || nName === '(Net0)') continue;
    let nIdx = netNameToIdx.get(nName);
    if (nIdx === undefined) {
      nIdx = netNames.length;
      netNames.push(nName);
      netNameToIdx.set(nName, nIdx);
    }
    for (let cp = nEl.firstElementChild; cp; cp = cp.nextElementSibling) {
      if (cp.tagName !== 'CompPin') continue;
      const comp = (cp.getAttribute('comp') || '').trim();
      const pin = (cp.getAttribute('pin') || '').trim();
      if (!comp || !pin) continue;
      compPinNets.set(`${comp}|${pin}`, nName);
      if (!compNetSets.has(comp)) compNetSets.set(comp, new Set());
      compNetSets.get(comp).add(nName);
      if (cp.getAttribute('pinCoords') === '1') {
        const px = parseFloat(cp.getAttribute('x') || '0');
        const py = parseFloat(cp.getAttribute('y') || '0');
        if (!compPinCoordsFromNets.has(comp)) compPinCoordsFromNets.set(comp, []);
        compPinCoordsFromNets.get(comp).push({ pin, x: roundNum(px), y: roundNum(py), net: nName });
      }
    }
  }

  // 2. Assembly variants (DNP / LOADED status)
  const dnpSet = new Set();
  const variantEls = root.getElementsByTagName('Variant');
  let defaultVar = null;
  for (let i = 0; i < variantEls.length; i++) {
    const vName = (variantEls[i].getAttribute('name') || '').toLowerCase();
    if (vName.includes('default')) {
      defaultVar = variantEls[i];
      break;
    }
  }
  if (!defaultVar && variantEls.length > 0) defaultVar = variantEls[variantEls.length - 1];
  if (defaultVar) {
    for (let vi = defaultVar.firstElementChild; vi; vi = vi.nextElementSibling) {
      if (vi.tagName !== 'VariantItem') continue;
      const ref = (vi.getAttribute('name') || '').trim();
      const attrs = readCczAttribs(vi, kwMap);
      const loaded = String(attrs.LOADED || '').trim().toUpperCase();
      if (ref && (loaded === 'FALSE' || loaded === '0' || loaded === 'NO')) {
        dnpSet.add(ref);
      }
    }
  }

  // 3. Layer classification & PadLayer -> Copper mapping
  const copperLayers = [];
  const stackupToCopperNum = new Map();
  const padLayerToCopperNum = new Map();
  let drillLayerNum = null;
  let maskTopNum = null;
  let maskBotNum = null;
  let pasteTopNum = null;
  let pasteBotNum = null;
  let boardOutlineNum = null;

  for (const lyr of layers.values()) {
    const lt = lyr.layerType;
    if (lt === 1 || lt === 2 || lt === 3) {
      copperLayers.push(lyr);
      if (lyr.electricStackup > 0) stackupToCopperNum.set(lyr.electricStackup, lyr.num);
    } else if (lt === 24 && drillLayerNum === null) {
      drillLayerNum = lyr.num;
    } else if (lt === 13 && maskTopNum === null) {
      maskTopNum = lyr.num;
    } else if (lt === 14 && maskBotNum === null) {
      maskBotNum = lyr.num;
    } else if (lt === 11 && pasteTopNum === null) {
      pasteTopNum = lyr.num;
    } else if (lt === 12 && pasteBotNum === null) {
      pasteBotNum = lyr.num;
    } else if (lt === 28 && boardOutlineNum === null) {
      boardOutlineNum = lyr.num;
    }
  }
  for (const lyr of layers.values()) {
    const lt = lyr.layerType;
    if (lt === 6 || lt === 7 || lt === 8) {
      const target = stackupToCopperNum.get(lyr.electricStackup);
      if (target) padLayerToCopperNum.set(lyr.num, target);
    }
  }

  copperLayers.sort((a, b) => (a.electricStackup || 999) - (b.electricStackup || 999));
  const topCopperName = copperLayers[0]?.name || '';
  const botCopperName = copperLayers.length >= 2 ? copperLayers[copperLayers.length - 1].name : '';

  const layerBuckets = new Map(); // canonical layerNum -> layerOut object
  const layersOut = [];

  copperLayers.forEach((lyr, idx) => {
    const side = lyr.name === topCopperName ? 'top' : lyr.name === botCopperName ? 'bot' : 'inner';
    const obj = {
      name: lyr.name,
      label: `${lyr.name} (Copper L${idx + 1})`,
      type: side === 'inner' ? 'MIXED' : 'SIGNAL',
      group: 'copper',
      side,
      color: COPPER_COLORS[idx % COPPER_COLORS.length],
      start_layer: '',
      end_layer: '',
      pads: [],
      lines: [],
      arcs: [],
      polys: [],
    };
    layerBuckets.set(lyr.num, obj);
    layersOut.push(obj);
  });

  if (drillLayerNum !== null) {
    const lyr = layers.get(drillLayerNum);
    const obj = {
      name: lyr.name,
      label: `${lyr.name} (Drill)`,
      type: 'DRILL',
      group: 'drill',
      side: 'both',
      color: DRILL_COLORS[0],
      start_layer: topCopperName,
      end_layer: botCopperName,
      pads: [],
      lines: [],
      arcs: [],
      polys: [],
    };
    layerBuckets.set(drillLayerNum, obj);
    layersOut.push(obj);
  }

  const miscSpecs = [
    [maskTopNum, 'SOLDER_MASK', 'solder_mask', 'top', '#74B816', 'Solder Mask'],
    [maskBotNum, 'SOLDER_MASK', 'solder_mask', 'bot', '#15AABF', 'Solder Mask'],
    [pasteTopNum, 'SOLDER_PASTE', 'solder_paste', 'top', '#FAB005', 'Solder Paste'],
    [pasteBotNum, 'SOLDER_PASTE', 'solder_paste', 'bot', '#FF6B6B', 'Solder Paste'],
  ];
  for (const [lNum, lType, group, side, color, pretty] of miscSpecs) {
    if (lNum === null) continue;
    const lyr = layers.get(lNum);
    const obj = {
      name: lyr.name,
      label: `${lyr.name} (${pretty})`,
      type: lType,
      group,
      side,
      color,
      start_layer: '',
      end_layer: '',
      pads: [],
      lines: [],
      arcs: [],
      polys: [],
    };
    layerBuckets.set(lNum, obj);
    layersOut.push(obj);
  }

  const resolveBucket = (rawLayerNum, mirrorToBottom = false) => {
    let lNum = String(rawLayerNum || '');
    if (mirrorToBottom) {
      const lyr = layers.get(lNum);
      if (lyr && lyr.mirror) lNum = lyr.mirror;
    }
    if (padLayerToCopperNum.has(lNum)) lNum = padLayerToCopperNum.get(lNum);
    return layerBuckets.get(lNum) || null;
  };

  // Helper to emit a PolyStruct into a bucket
  const emitPolyStructToBucket = (psEl, bucket, netIdx, cx = 0, cy = 0, ang = 0, mirror = 0) => {
    if (!bucket) return;
    const polyContours = [];
    for (let c = psEl.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName !== 'Poly') continue;
      const closed = c.getAttribute('closed') === '1';
      const filled = c.getAttribute('filled') === '1';
      const isVoid = c.getAttribute('void') === '1';
      const wIdx = c.getAttribute('widthIndex') || '0';
      const wVal = widths.get(wIdx) || 0;
      const rawPnts = readCczPolyPoints(c);
      if (rawPnts.length < 2) continue;
      const expanded = expandCczBulgePoints(rawPnts, closed, 15.0).map(([px, py]) => {
        const [tx, ty] = cczTransformPt(px, py, cx, cy, ang, mirror);
        return [roundNum(tx), roundNum(ty)];
      });
      if ((filled || isVoid) && expanded.length >= 3) {
        polyContours.push({ i: isVoid ? 0 : 1, pts: expanded });
      } else {
        const strokeW = roundNum(wVal > 0.005 ? wVal : 0.1);
        for (let k = 0; k < expanded.length - 1; k++) {
          const [x1, y1] = expanded[k];
          const [x2, y2] = expanded[k + 1];
          if (Math.abs(x2 - x1) < 1e-5 && Math.abs(y2 - y1) < 1e-5) continue;
          bucket.lines.push([x1, y1, x2, y2, strokeW, netIdx]);
        }
      }
    }
    if (polyContours.length) {
      bucket.polys.push({ n: netIdx, c: polyContours });
    }
  };

  // Helper to emit padstack geometry (vias or component pins)
  const emitPadstack = (padGeom, wx, wy, totalAngRad, mirrorToBottom, netIdx, isVia) => {
    if (!padGeom) return;
    const datas = padGeom.querySelector(':scope > Datas');
    if (!datas) return;
    const rotDeg = roundNum((-totalAngRad * 180.0) / Math.PI, 1);
    for (let c = datas.firstElementChild; c; c = c.nextElementSibling) {
      if (c.tagName !== 'Insert') continue;
      const itype = c.getAttribute('insertType') || '';
      const lNum = c.getAttribute('layer') || '';
      const childG = geoms.get(c.getAttribute('geomNum') || '');
      if (!childG) continue;
      if (itype === '13' || childG.getAttribute('geomType') === '20') {
        const drillBucket = drillLayerNum !== null ? layerBuckets.get(drillLayerNum) : null;
        if (drillBucket) {
          const d = parseFloat(childG.getAttribute('toolSize') || '0.2');
          const sz = roundNum(d > 0 ? d : 0.2);
          drillBucket.pads.push([roundNum(wx), roundNum(wy), 0, sz, sz, 0, netIdx, 1]);
        }
      } else if (childG.getAttribute('geomType') === '0') {
        const bucket = resolveBucket(lNum, mirrorToBottom);
        if (!bucket) continue;
        const ap = getCczApertureShape(childG, geoms);
        const childAng = parseFloat(c.getAttribute('angle') || '0');
        const deg = roundNum((-(totalAngRad + childAng) * 180.0) / Math.PI, 1);
        bucket.pads.push([roundNum(wx), roundNum(wy), ap.st, ap.w, ap.h, deg || rotDeg, netIdx, isVia ? 1 : 0]);
      }
    }
  };

  // 4. Walk top geometry <Datas>
  const profileContours = [];
  const components = [];
  const cczBom = {};
  const topDatas = topGeom.querySelector(':scope > Datas');

  if (topDatas) {
    for (let el = topDatas.firstElementChild; el; el = el.nextElementSibling) {
      if (el.tagName === 'PolyStruct') {
        const lNum = el.getAttribute('layer') || '';
        if (boardOutlineNum !== null && lNum === boardOutlineNum) {
          for (let c = el.firstElementChild; c; c = c.nextElementSibling) {
            if (c.tagName !== 'Poly') continue;
            const rawPnts = readCczPolyPoints(c);
            if (rawPnts.length < 3) continue;
            const pts = expandCczBulgePoints(rawPnts, true, 10.0).map(([x, y]) => [roundNum(x), roundNum(y)]);
            profileContours.push({ i: 1, pts });
          }
          continue;
        }
        const bucket = resolveBucket(lNum, false);
        if (!bucket) continue;
        const attrs = readCczAttribs(el, kwMap);
        const netIdx = netNameToIdx.get(attrs.NETNAME || '') || 0;
        emitPolyStructToBucket(el, bucket, netIdx);
      } else if (el.tagName === 'Insert') {
        const itype = el.getAttribute('insertType') || '';
        const cx = parseFloat(el.getAttribute('x') || '0');
        const cy = parseFloat(el.getAttribute('y') || '0');
        const ang = parseFloat(el.getAttribute('angle') || '0');
        const mirror = parseInt(el.getAttribute('mirror') || '0', 10);
        const placeBottom = el.getAttribute('placeBottom') === '1';
        const g = geoms.get(el.getAttribute('geomNum') || '');

        if (itype === '1') {
          // Via
          const attrs = readCczAttribs(el, kwMap);
          const netIdx = netNameToIdx.get(attrs.NETNAME || '') || 0;
          emitPadstack(g, cx, cy, ang, false, netIdx, true);
        } else if (itype === '3' || itype === '9') {
          // Component (3) or Test Point (9)
          const refdes = (el.getAttribute('refName') || '').trim();
          if (!refdes || isUnsafeKey(refdes)) continue;
          const attrs = readCczAttribs(el, kwMap);
          const side = placeBottom ? 'bot' : 'top';
          const pins = [];
          const outlinePts = [];

          if (g) {
            const gDatas = g.querySelector(':scope > Datas');
            if (gDatas) {
              for (let c = gDatas.firstElementChild; c; c = c.nextElementSibling) {
                if (c.tagName === 'Insert' && c.getAttribute('insertType') === '2') {
                  const pinName = (c.getAttribute('refName') || '').trim() || String(pins.length + 1);
                  const lx = parseFloat(c.getAttribute('x') || '0');
                  const ly = parseFloat(c.getAttribute('y') || '0');
                  const pAng = parseFloat(c.getAttribute('angle') || '0');
                  const [wx, wy] = cczTransformPt(lx, ly, cx, cy, ang, mirror);
                  const netName = compPinNets.get(`${refdes}|${pinName}`) || '';
                  const netIdx = netNameToIdx.get(netName) || 0;
                  pins.push({ pin: pinName, x: roundNum(wx), y: roundNum(wy), net: netName });
                  const padG = geoms.get(c.getAttribute('geomNum') || '');
                  emitPadstack(padG, wx, wy, ang + pAng, placeBottom, netIdx, false);
                } else if (c.tagName === 'PolyStruct') {
                  const clNum = c.getAttribute('layer') || '';
                  const clInfo = layers.get(clNum);
                  const clType = clInfo ? clInfo.layerType : 0;
                  const clName = clInfo ? clInfo.name.toUpperCase() : '';
                  // Collect body outline from placement/assembly outline layers
                  if (clType === 33 || clType === 57 || clType === 25 || clType === 26 || clName.includes('OUTLINE')) {
                    for (let p = c.firstElementChild; p; p = p.nextElementSibling) {
                      if (p.tagName !== 'Poly') continue;
                      for (const pt of readCczPolyPoints(p)) {
                        outlinePts.push(cczTransformPt(pt.x, pt.y, cx, cy, ang, mirror));
                      }
                    }
                  }
                }
              }
            }
          }

          // Fallback pins from Nets/CompPin if footprint had none
          if (!pins.length && compPinCoordsFromNets.has(refdes)) {
            pins.push(...compPinCoordsFromNets.get(refdes));
          }

          // Compute component bbox & poly
          let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
          const ptsForBox = outlinePts.length ? outlinePts : pins.map((p) => [p.x, p.y]);
          for (const [px, py] of ptsForBox) {
            if (px < minX) minX = px;
            if (px > maxX) maxX = px;
            if (py < minY) minY = py;
            if (py > maxY) maxY = py;
          }
          if (!Number.isFinite(minX)) {
            minX = cx - 0.4; maxX = cx + 0.4; minY = cy - 0.4; maxY = cy + 0.4;
          } else if (maxX - minX < 0.25 || maxY - minY < 0.25) {
            const pad = 0.2;
            minX -= pad; maxX += pad; minY -= pad; maxY += pad;
          }
          const bbox = [roundNum(minX), roundNum(minY), roundNum(maxX), roundNum(maxY)];
          const poly = [
            [bbox[0], bbox[1]],
            [bbox[2], bbox[1]],
            [bbox[2], bbox[3]],
            [bbox[0], bbox[3]],
          ];

          const pkgName =
            attrs.TopPartGeometry ||
            attrs.BottomPartGeometry ||
            attrs['Cell Name'] ||
            attrs.PACKAGETYPE ||
            (g ? g.getAttribute('originalName') || '' : '');
          const partNum = attrs['Part Number'] || attrs.PARTNUMBER || attrs.PARTNO || attrs['$$DEVICE$$'] || '';

          const netsArr = Array.from(compNetSets.get(refdes) || []);
          components.push({
            refdes,
            side,
            x: roundNum(cx),
            y: roundNum(cy),
            rot: roundNum((ang * 180.0) / Math.PI, 2),
            pkg: pkgName,
            part: partNum,
            bbox,
            poly,
            pins,
            nets: netsArr,
          });

          const val = attrs.Value || attrs.Resistance || attrs.Capacitance || '';
          const tol = attrs.Tolerance || '';
          const volt = attrs['Max Voltage'] || '';
          const desc = attrs['Engineering Description'] || '';
          const gpn = attrs['Generic Part Number'] || '';
          const dxdb = attrs.DXDB_LIBNAME || '';
          const sheetBlock = attrs.SSheet || '';
          cczBom[refdes] = {
            mpn: gpn || attrs.MPN || partNum || '',
            mfg: '',
            value: val,
            tolerance: tol,
            voltage: volt,
            dielectric: '',
            package: pkgName,
            desc,
            status: dnpSet.has(refdes) ? 'DNP' : 'POPULATED',
            block: sheetBlock,
            library: dxdb,
            cell: pkgName,
            dxdb_lib: dxdb,
            in_bom: true,
            in_ccz: true,
            pin_count: pins.length,
          };
        }
      }
    }
  }

  // 5. Compute overall board bbox
  const allX = [];
  const allY = [];
  for (const c of profileContours) {
    for (const [px, py] of c.pts) {
      allX.push(px);
      allY.push(py);
    }
  }
  if (!allX.length) {
    const bboxLayers = layersOut.filter((l) => l.group === 'copper' || l.group === 'drill');
    const scanLayers = bboxLayers.length ? bboxLayers : layersOut;
    for (const lyr of scanLayers) {
      for (const p of lyr.pads) {
        allX.push(p[0]);
        allY.push(p[1]);
      }
      if (!allX.length) {
        for (const s of lyr.lines) {
          allX.push(s[0], s[2]);
          allY.push(s[1], s[3]);
        }
      }
    }
  }
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (let i = 0; i < allX.length; i++) {
    const x = allX[i];
    const y = allY[i];
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  const bbox = [
    roundNum(allX.length ? minX : 0.0),
    roundNum(allY.length ? minY : 0.0),
    roundNum(allX.length ? maxX : 10.0),
    roundNum(allY.length ? maxY : 10.0),
  ];

  const pcb = {
    source: file.name,
    step: fileEl.getAttribute('name') || 'PCB',
    bbox,
    top_copper: topCopperName,
    bot_copper: botCopperName,
    profile: profileContours,
    nets: netNames,
    layers: layersOut,
    components,
  };
  return { pcb, cczBom };
}

function normalizeRadAngle(raw) {
  if (!Number.isFinite(raw)) return 0;
  const twoPi = Math.PI * 2;
  let angle = raw % twoPi;
  if (angle > Math.PI) angle -= twoPi;
  else if (angle < -Math.PI) angle += twoPi;
  return angle === 0 ? 0 : angle;
}

async function processSchematicCcz(file, validComponents, validNets, compPinsMap, onProgress) {
  const report = (msg) => {
    if (typeof onProgress === 'function') onProgress(msg);
  };
  report(`Parsing VisECAD Schematic (${file.name})...`);
  const { root, kwMap, layers, geoms, widths } = await parseCczDocument(file);

  // 1. Parse schematic Nets -> pin/port connectivity & schNetPins
  const schNetPins = {};
  const schPinToNet = new Map(); // "REF|PIN" or "INST|PORT" -> netName
  const schParts = {}; // refdes -> { library, cell, dxdb_lib, edif_pins: [] }
  const instToRef = new Map();
  const schCompsSet = new Set();
  const schNetsSet = new Set();

  // Map all component inserts first so we can resolve INSTANCENAME -> Designator
  const allInserts = root.getElementsByTagName('Insert');
  for (let i = 0; i < allInserts.length; i++) {
    const ins = allInserts[i];
    if (ins.getAttribute('insertType') !== '11') continue;
    const attrs = readCczAttribs(ins, kwMap);
    const ref = (attrs.Designator || attrs.compDesignator || attrs.REFNAME || '').trim();
    const inst = (attrs.INSTANCENAME || ins.getAttribute('refName') || '').trim();
    if (ref && !isUnsafeKey(ref)) schCompsSet.add(ref);
    if (ref && inst) instToRef.set(inst, ref);
  }

  const schNetPinsMap = new Map();
  const netEls = root.getElementsByTagName('Net');
  for (let i = 0; i < netEls.length; i++) {
    const nEl = netEls[i];
    const netName = (nEl.getAttribute('name') || '').trim();
    if (!netName || isUnsafeKey(netName)) continue;
    schNetsSet.add(netName);
    let pinSet = schNetPinsMap.get(netName);
    for (let cp = nEl.firstElementChild; cp; cp = cp.nextElementSibling) {
      if (cp.tagName !== 'CompPin') continue;
      const attrs = readCczAttribs(cp, kwMap);
      const inst = (cp.getAttribute('comp') || '').trim();
      const portName = (cp.getAttribute('pin') || '').trim();
      const ref = (attrs.compDesignator || instToRef.get(inst) || '').trim();
      const pinNum = (attrs.pinDesignator || portName).trim();
      if (ref && pinNum) {
        schPinToNet.set(`${ref}|${pinNum}`, netName);
        if (portName) schPinToNet.set(`${ref}|${portName}`, netName);
        if (!pinSet) {
          pinSet = new Set();
          schNetPinsMap.set(netName, pinSet);
        }
        pinSet.add(`${ref}.${pinNum}`);
      }
      if (inst && portName) {
        schPinToNet.set(`${inst}|${portName}`, netName);
      }
    }
  }
  for (const [netName, pinSet] of schNetPinsMap.entries()) {
    if (pinSet.size) schNetPins[netName] = Array.from(pinSet).sort();
  }

  // 2. Collect all schematic sheet geometries (geomType="17") and sort by @PRINTORDER
  const sheets = [];
  for (const g of geoms.values()) {
    if (g.getAttribute('geomType') !== '17') continue;
    let printOrder = 9999;
    let sheetLabel = '';
    const gName = g.getAttribute('name') || '';
    const datas = g.querySelector(':scope > Datas');
    if (datas) {
      for (let c = datas.firstElementChild; c; c = c.nextElementSibling) {
        if (c.tagName !== 'Insert') continue;
        const attrs = readCczAttribs(c, kwMap);
        if (attrs['@PRINTORDER']) {
          const po = parseInt(attrs['@PRINTORDER'], 10);
          if (!Number.isNaN(po)) printOrder = po;
        }
        if (attrs['@Sheet'] && !sheetLabel) sheetLabel = attrs['@Sheet'];
      }
    }
    const parenMatch = gName.match(/\(([^)]+)\)/);
    const shortName = parenMatch ? parenMatch[1] : gName;
    const title = sheetLabel && shortName && !shortName.toLowerCase().includes(sheetLabel.toLowerCase())
      ? `${shortName} — ${sheetLabel}`
      : shortName || sheetLabel || `Sheet ${sheets.length + 1}`;
    sheets.push({ geom: g, printOrder, title });
  }
  sheets.sort((a, b) => a.printOrder - b.printOrder);

  const effComps = validComponents && validComponents.size > 0 ? validComponents : schCompsSet;
  const effNets = validNets && validNets.size > 0 ? validNets : schNetsSet;

  const compUpper = new Map();
  for (const c of effComps) compUpper.set(c.toUpperCase(), c);
  const netExact = new Map();
  const netUpper = new Map();
  for (const n of effNets) {
    netExact.set(n, n);
    netUpper.set(n.toUpperCase(), n);
  }

  const resolveValidNet = (raw) => {
    const s = String(raw || '').trim();
    if (!s) return null;
    if (netExact.has(s)) return netExact.get(s);
    if (netUpper.has(s.toUpperCase())) return netUpper.get(s.toUpperCase());
    return null;
  };

  // Layer stroke colors for crisp white-background schematic rendering
  const schLayerColor = (lNum) => {
    const lyr = layers.get(String(lNum));
    const nm = (lyr ? lyr.name : '').toLowerCase();
    if (nm.includes('signal')) return '#0F766E';
    if (nm.includes('bus')) return '#1D4ED8';
    if (nm.includes('border')) return '#64748B';
    if (nm.includes('port')) return '#7C3AED';
    if (nm.includes('symbol')) return '#1E293B';
    if (nm.includes('label')) return '#0369A1';
    if (nm.includes('attrib')) return '#475569';
    if (nm.includes('text')) return '#0F172A';
    return '#334155';
  };

  const pagesOut = [];
  const pageBlobs = [];
  const compPages = {};
  const netPages = {};
  const pinPages = {};
  const sheetDrawMap = new Map();
  let defaultPageNum = 1;
  let foundCompPage = false;

  for (let sIdx = 0; sIdx < sheets.length; sIdx++) {
    const p = sIdx + 1;
    const sheet = sheets[sIdx];
    if (sIdx === 0 || (sIdx & 7) === 7 || sIdx === sheets.length - 1) {
      report(`Indexing VisECAD schematic sheet ${p}/${sheets.length}: ${sheet.title}...`);
      if (sIdx > 0) await new Promise((r) => setTimeout(r, 0));
    }

    const drawPolys = []; // { pts: [[x,y],...], closed, filled, color, width }
    const drawTexts = []; // { text, x, y, height, angle, color, align, valign, bold }
    const rawHotspots = []; // { k: 'c'|'n', id, x0, y0, x1, y1 }
    const rawWires = new Map(); // net -> [[x0,y0,x1,y1], ...]
    const rawPins = []; // { ref, pin, port, net, x, y, bx, by }

    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    const trackPt = (x, y) => {
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
    };

    const CCZ_MAX_VISITS_PER_SHEET = 50000;
    const CCZ_MAX_PRIMITIVES_PER_SHEET = 100000;
    let sheetVisits = 0;
    let sheetBudgetExceeded = false;
    let sheetCycleSkipped = 0;

    const hasSheetPrimitiveBudget = () => {
      if (sheetBudgetExceeded) return false;
      if (drawPolys.length + drawTexts.length >= CCZ_MAX_PRIMITIVES_PER_SHEET) {
        sheetBudgetExceeded = true;
        return false;
      }
      return true;
    };

    const collectVisibleAttribs = (el, tx, ty, tang, tmir, tscale, context = null) => {
      for (let c = el.firstElementChild; c; c = c.nextElementSibling) {
        if (!hasSheetPrimitiveBudget()) break;
        if (c.tagName !== 'Attrib') continue;
        if (c.getAttribute('visible') !== '1') continue;
        const val = decodeCczText(c.getAttribute('val') || '').trim();
        if (!val) continue;
        const ax = parseFloat(c.getAttribute('x') || '0') * tscale;
        const ay = parseFloat(c.getAttribute('y') || '0') * tscale;
        const ah = parseFloat(c.getAttribute('height') || '0.1') * tscale;
        const arot = normalizeRadAngle(parseFloat(c.getAttribute('rotation') || '0'));
        const lNum = c.getAttribute('layer') || '8';
        const [wx, wy] = cczTransformPt(ax, ay, tx, ty, tang, tmir);
        const kName = kwMap.get(c.getAttribute('key') || '') || '';
        const isRef = kName === 'Designator' || kName === 'REFNAME';
        const isNet = kName === 'NETNAME' || kName === 'Global Signal Name';
        const color = isRef ? '#9A3412' : isNet ? '#0369A1' : schLayerColor(lNum);
        const h = ah > 0.01 ? ah : 0.1;
        drawTexts.push({
          text: val,
          x: wx,
          y: wy,
          height: h,
          angle: normalizeRadAngle(tang + arot),
          color,
          align: parseInt(c.getAttribute('textAlignment') || '0', 10),
          valign: parseInt(c.getAttribute('lineAlignment') || '3', 10),
          bold: isRef || isNet,
        });
        trackPt(wx, wy);
        const estW = Math.max(h * 0.65 * val.length, h);
        if (isNet) {
          const canonNet = resolveValidNet(val);
          if (canonNet) {
            rawHotspots.push({ k: 'n', id: canonNet, x0: wx - h * 0.2, y0: wy - h * 0.3, x1: wx + estW + h * 0.2, y1: wy + h * 1.1 });
          }
        } else if (isRef && context?.ref) {
          rawHotspots.push({ k: 'c', id: context.ref, x0: wx - h * 0.2, y0: wy - h * 0.3, x1: wx + estW + h * 0.2, y1: wy + h * 1.1 });
        }
      }
    };

    const walkGeom = (geomEl, tx, ty, tang, tmir, tscale, depth = 0, activeGeoms = new Set()) => {
      if (!geomEl || depth > 8 || sheetBudgetExceeded) return;
      if (sheetVisits >= CCZ_MAX_VISITS_PER_SHEET || drawPolys.length + drawTexts.length >= CCZ_MAX_PRIMITIVES_PER_SHEET) {
        sheetBudgetExceeded = true;
        return;
      }
      const geomNum = geomEl.getAttribute('num') || '';
      if (geomNum && activeGeoms.has(geomNum)) {
        sheetCycleSkipped++;
        return;
      }
      sheetVisits++;
      if (geomNum) activeGeoms.add(geomNum);
      try {
        const datas = geomEl.querySelector(':scope > Datas');
        if (!datas) return;

        for (let el = datas.firstElementChild; el; el = el.nextElementSibling) {
          if (sheetBudgetExceeded) break;
          if (el.tagName === 'PolyStruct') {
            const lNum = el.getAttribute('layer') || '0';
            const color = schLayerColor(lNum);
            const attrs = readCczAttribs(el, kwMap);
            const lyr = layers.get(lNum);
            const lyrName = (lyr ? lyr.name : '').toLowerCase();
            const isWire = lyrName.includes('signal') || lyrName.includes('bus');
            const wireNet = isWire ? resolveValidNet(attrs.NETNAME || '') : null;

            for (let pEl = el.firstElementChild; pEl; pEl = pEl.nextElementSibling) {
              if (!hasSheetPrimitiveBudget()) break;
              if (pEl.tagName !== 'Poly') continue;
              const closed = pEl.getAttribute('closed') === '1';
              const filled = pEl.getAttribute('filled') === '1';
              const wIdx = pEl.getAttribute('widthIndex') || '0';
              const rawW = widths.get(wIdx) || 0;
              const rawPnts = readCczPolyPoints(pEl);
              if (rawPnts.length < 2) continue;
              const expanded = expandCczBulgePoints(rawPnts, closed, 15.0).map(([px, py]) => {
                const [wx, wy] = cczTransformPt(px * tscale, py * tscale, tx, ty, tang, tmir);
                trackPt(wx, wy);
                return [wx, wy];
              });
              drawPolys.push({
                pts: expanded,
                closed,
                filled,
                color,
                width: rawW > 0 ? rawW * tscale : isWire ? (lyrName.includes('bus') ? 0.035 : 0.018) : 0.014,
              });
              if (wireNet) {
                if (!rawWires.has(wireNet)) rawWires.set(wireNet, []);
                const segList = rawWires.get(wireNet);
                for (let k = 0; k < expanded.length - 1; k++) {
                  segList.push([expanded[k][0], expanded[k][1], expanded[k + 1][0], expanded[k + 1][1]]);
                }
              }
            }
            collectVisibleAttribs(el, tx, ty, tang, tmir, tscale);
          } else if (el.tagName === 'Text') {
            if (!hasSheetPrimitiveBudget()) break;
            const txt = decodeCczText(el.getAttribute('text') || '').trim();
            if (!txt) continue;
            const lx = parseFloat(el.getAttribute('x') || '0') * tscale;
            const ly = parseFloat(el.getAttribute('y') || '0') * tscale;
            const th = parseFloat(el.getAttribute('height') || '0.12') * tscale;
            const tangL = normalizeRadAngle(parseFloat(el.getAttribute('angle') || '0'));
            const lNum = el.getAttribute('layer') || '1';
            const [wx, wy] = cczTransformPt(lx, ly, tx, ty, tang, tmir);
            trackPt(wx, wy);
            drawTexts.push({
              text: txt,
              x: wx,
              y: wy,
              height: th > 0.01 ? th : 0.12,
              angle: normalizeRadAngle(tang + tangL),
              color: schLayerColor(lNum),
              align: parseInt(el.getAttribute('textAlignment') || '0', 10),
              valign: parseInt(el.getAttribute('lineAlignment') || '3', 10),
              bold: false,
            });
          } else if (el.tagName === 'Insert') {
            const childGeomNum = el.getAttribute('geomNum') || '';
            if (childGeomNum && activeGeoms.has(childGeomNum)) {
              sheetCycleSkipped++;
              continue;
            }
            const itype = el.getAttribute('insertType') || '';
            const lx = parseFloat(el.getAttribute('x') || '0') * tscale;
            const ly = parseFloat(el.getAttribute('y') || '0') * tscale;
            const iAng = normalizeRadAngle(parseFloat(el.getAttribute('angle') || '0'));
            const iMir = parseInt(el.getAttribute('mirror') || '0', 10);
            const iScale = parseFloat(el.getAttribute('scale') || '1') * tscale;
            const [wx, wy] = cczTransformPt(lx, ly, tx, ty, tang, tmir);
            const nextAng = normalizeRadAngle(tang + (tmir === 1 || tmir === 3 ? -iAng : iAng));
            const nextMir = (tmir ^ iMir) & 3;
            const childG = geoms.get(childGeomNum);
            const attrs = readCczAttribs(el, kwMap);

            // Check if this is a placed schematic component (insertType=11 with Designator)
            const rawRef = (attrs.Designator || attrs.compDesignator || '').trim();
            const canonRef = rawRef ? compUpper.get(rawRef.toUpperCase()) || (validComponents.size === 0 ? rawRef : null) : null;

            if (itype === '11' && canonRef && !isUnsafeKey(canonRef)) {
              // Compute symbol bounding box & extract exact pins
              let symMinX = Infinity, symMinY = Infinity, symMaxX = -Infinity, symMaxY = -Infinity;
              const symPins = [];
              if (childG) {
                const cDatas = childG.querySelector(':scope > Datas');
                if (cDatas) {
                  for (let ch = cDatas.firstElementChild; ch; ch = ch.nextElementSibling) {
                    if (ch.tagName === 'PolyStruct') {
                      for (let pEl = ch.firstElementChild; pEl; pEl = pEl.nextElementSibling) {
                        if (pEl.tagName !== 'Poly') continue;
                        for (const pt of readCczPolyPoints(pEl)) {
                          const [px, py] = cczTransformPt(pt.x * iScale, pt.y * iScale, wx, wy, nextAng, nextMir);
                          if (px < symMinX) symMinX = px;
                          if (px > symMaxX) symMaxX = px;
                          if (py < symMinY) symMinY = py;
                          if (py > symMaxY) symMaxY = py;
                        }
                      }
                    } else if (ch.tagName === 'Insert' && ch.getAttribute('insertType') === '12') {
                      const pAttrs = readCczAttribs(ch, kwMap);
                      const portName = (pAttrs.PortName || ch.getAttribute('refName') || '').trim();
                      const pinNum = (pAttrs.Designator || pAttrs.pinDesignator || portName).trim();
                      const plx = parseFloat(ch.getAttribute('x') || '0') * iScale;
                      const ply = parseFloat(ch.getAttribute('y') || '0') * iScale;
                      const [pwx, pwy] = cczTransformPt(plx, ply, wx, wy, nextAng, nextMir);
                      if (pwx < symMinX) symMinX = pwx;
                      if (pwx > symMaxX) symMaxX = pwx;
                      if (pwy < symMinY) symMinY = pwy;
                      if (pwy > symMaxY) symMaxY = pwy;
                      const instName = attrs.INSTANCENAME || el.getAttribute('refName') || '';
                      const netName =
                        schPinToNet.get(`${canonRef}|${pinNum}`) ||
                        schPinToNet.get(`${canonRef}|${portName}`) ||
                        schPinToNet.get(`${instName}|${portName}`) ||
                        '';
                      symPins.push({ ref: canonRef, pin: pinNum, port: portName, net: netName, x: pwx, y: pwy });
                    }
                  }
                }
              }
              if (Number.isFinite(symMinX)) {
                const scx = (symMinX + symMaxX) / 2;
                const scy = (symMinY + symMaxY) / 2;
                rawHotspots.push({
                  k: 'c',
                  id: canonRef,
                  x0: symMinX - 0.08,
                  y0: symMinY - 0.08,
                  x1: symMaxX + 0.08,
                  y1: symMaxY + 0.08,
                });
                for (const sp of symPins) {
                  const dx = scx - sp.x;
                  const dy = scy - sp.y;
                  const dist = Math.hypot(dx, dy);
                  const stub = Math.min(0.18, dist * 0.35);
                  const bx = dist > 1e-4 ? sp.x + (dx / dist) * stub : sp.x;
                  const by = dist > 1e-4 ? sp.y + (dy / dist) * stub : sp.y;
                  rawPins.push({ ...sp, bx, by });
                }
              }
              // Record schematic part metadata (port names, library, cell, MPN/value)
              if (!Object.prototype.hasOwnProperty.call(schParts, canonRef)) {
                schParts[canonRef] = {
                  library: attrs.LibraryName || '',
                  cell: attrs.CellName || '',
                  dxdb_lib: attrs.DXDB_LIBNAME || '',
                  view: attrs.CellName || '',
                  mpn: attrs['Generic Part Number'] || attrs.MPN || attrs['Part Number'] || '',
                  value: attrs.Value || attrs.Resistance || attrs.Capacitance || attrs['Nom Inductance'] || '',
                  tolerance: attrs.Tolerance || '',
                  voltage: attrs['Max Voltage'] || '',
                  package: attrs['Cell Name'] || '',
                  desc: attrs['Engineering Description'] || '',
                  keywords: attrs['Engineering Description'] || '',
                  edif_pins: [],
                };
              }
              const existingPins = schParts[canonRef].edif_pins;
              for (const sp of symPins) {
                if (!existingPins.some((ep) => ep.pin === sp.pin && ep.port === sp.port)) {
                  existingPins.push({ pin: sp.pin, port: sp.port, net: sp.net });
                }
              }
              collectVisibleAttribs(el, wx, wy, nextAng, nextMir, iScale, { ref: canonRef });
            } else {
              // Check off-page / power / port net label
              const portNet = resolveValidNet(attrs['Global Signal Name'] || attrs.NETNAME || el.getAttribute('refName') || '');
              if (portNet) {
                rawHotspots.push({ k: 'n', id: portNet, x0: wx - 0.15, y0: wy - 0.12, x1: wx + 0.35, y1: wy + 0.12 });
              }
              collectVisibleAttribs(el, wx, wy, nextAng, nextMir, iScale);
            }

            if (childG && !sheetBudgetExceeded) {
              walkGeom(childG, wx, wy, nextAng, nextMir, iScale, depth + 1, activeGeoms);
            }
          }
        }
      } finally {
        if (geomNum) activeGeoms.delete(geomNum);
      }
    };

    walkGeom(sheet.geom, 0, 0, 0, 0, 1, 0, new Set());

    if (sheetCycleSkipped > 0 || sheetBudgetExceeded) {
      const reasons = [];
      if (sheetCycleSkipped > 0) reasons.push(`skipped ${sheetCycleSkipped} cyclic Insert reference(s)`);
      if (sheetBudgetExceeded) {
        reasons.push(
          `reached sheet expansion budget (${sheetVisits}/${CCZ_MAX_VISITS_PER_SHEET} visits, ${drawPolys.length + drawTexts.length}/${CCZ_MAX_PRIMITIVES_PER_SHEET} primitives)`
        );
      }
      const warnMsg = `VisECAD schematic sheet "${sheet.title}" in "${file.name}" truncated: ${reasons.join('; ')}.`;
      console.warn(`[xprobe] ${warnMsg}`);
      report(`Warning: ${warnMsg}`);
    }

    if (!Number.isFinite(minX) || maxX <= minX || maxY <= minY) {
      minX = 0; minY = 0; maxX = 33.11; maxY = 23.39;
    }
    const padX = (maxX - minX) * 0.015;
    const padY = (maxY - minY) * 0.015;
    minX -= padX; maxX += padX; minY -= padY; maxY += padY;
    const spanX = maxX - minX;
    const spanY = maxY - minY;

    // Compute crisp offscreen dimensions & defer pixel rasterization until sheet is viewed
    const maxDim = 3600;
    const scalePx = maxDim / Math.max(spanX, spanY);
    const cw = Math.max(600, Math.round(spanX * scalePx));
    const ch = Math.max(400, Math.round(spanY * scalePx));
    sheetDrawMap.set(p, { cw, ch, minX, maxY, spanX, spanY, scalePx, drawPolys, drawTexts });

    // Normalize hotspots, wires, and pins into [0..1]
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
    for (const [netName, segs] of rawWires.entries()) {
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
      port: pn.port,
      net: pn.net,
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
      title: sheet.title,
      png: '',
      width: cw,
      height: ch,
      hotspots,
      wires,
      pins,
    });
  }

  const cczRuntime = createVectorSchematicRuntime(sheetDrawMap);

  if (typeof document !== 'undefined' && pagesOut.length) {
    report(`Preparing initial VisECAD schematic sheet (${defaultPageNum}/${pagesOut.length})...`);
    await cczRuntime.renderPage(defaultPageNum);
  }

  return {
    source: file.name,
    pages: pagesOut,
    pageBlobs,
    comp_pages: compPages,
    net_pages: netPages,
    pin_pages: pinPages,
    schParts,
    schNetPins,
    pdfRuntime: cczRuntime,
  };
}

// ─────────────────────────────────────────────────────────────────────────────
// 6B. Modular Native Open EDA CAD Parser Registry & Unified IR Adapters
//     Supports: KiCad (.kicad_sch, .kicad_pcb), EAGLE/Fusion XML (.sch, .brd),
//     EasyEDA (.esch, .epcb), and Specctra (.dsn) — Pure JS, Web Worker Safe.
// ─────────────────────────────────────────────────────────────────────────────

function createUnsupportedBinaryCadError(message) {
  const err = new Error(message);
  err.isUnsupportedBinaryCad = true;
  return err;
}

function isUnsupportedBinaryCadError(err) {
  return Boolean(err && err.isUnsupportedBinaryCad);
}

const NATIVE_CAD_PARSERS = new Map();

function registerNativeCadParser(id, spec) {
  if (!id || !spec || typeof spec.parseText !== 'function') {
    throw new Error(`Invalid native CAD parser registration: ${id}`);
  }
  NATIVE_CAD_PARSERS.set(id, { id, ...spec });
}

function listNativeCadParsers() {
  return Array.from(NATIVE_CAD_PARSERS.values()).map((p) => ({
    id: p.id,
    role: p.role,
    label: p.label,
    extensions: [...(p.extensions || [])],
  }));
}

async function readFileHeaderBytes(file, maxBytes = 8192) {
  if (!file) return new Uint8Array(0);
  const sliceLen = Math.min(file.size || maxBytes, maxBytes);
  const buf = typeof file.slice === 'function'
    ? await file.slice(0, sliceLen).arrayBuffer()
    : await file.arrayBuffer();
  return new Uint8Array(buf, 0, Math.min(buf.byteLength, maxBytes));
}

async function readFileTextUtf8(file) {
  if (!file) return '';
  if (typeof file.text === 'function') return await file.text();
  return new TextDecoder('utf-8').decode(await file.arrayBuffer());
}

function detectUnsupportedBinaryCad(bytes, name = '') {
  if (!bytes || !bytes.length) return null;
  const low = String(name || '').toLowerCase();
  // OLE2 Compound Document (OrCAD Capture .dsn, Altium .SchDoc/.PcbDoc, etc.)
  const isOle2 =
    bytes.length >= 8 &&
    bytes[0] === 0xd0 && bytes[1] === 0xcf && bytes[2] === 0x11 && bytes[3] === 0xe0 &&
    bytes[4] === 0xa1 && bytes[5] === 0xb1 && bytes[6] === 0x1a && bytes[7] === 0xe1;
  // Pre-v6 EAGLE binary (.sch/.brd)
  const isEagleBinary =
    bytes.length >= 4 &&
    bytes[0] === 0x10 && (bytes[1] === 0x00 || bytes[1] === 0x80 || bytes[1] === 0x02) &&
    (low.endsWith('.sch') || low.endsWith('.brd'));
  // Cadence Allegro binary .brd (often starts with 0x00 0x14 / 0x00 0x13 or contains "Allegro" with NUL bytes)
  let nulCount = 0;
  let ctrlCount = 0;
  const scanLen = Math.min(bytes.length, 2048);
  for (let i = 0; i < scanLen; i++) {
    const b = bytes[i];
    if (b === 0) nulCount++;
    else if (b < 9 || (b > 13 && b < 32)) ctrlCount++;
  }
  const hasBinaryPayload = nulCount > 0 || (scanLen > 16 && ctrlCount / scanLen > 0.12);
  if (!isOle2 && !isEagleBinary && !hasBinaryPayload) return null;

  let vendorHint = '';
  if (isOle2) {
    if (low.endsWith('.dsn')) vendorHint = ' (OrCAD Capture OLE2 binary .dsn)';
    else vendorHint = ' (OLE2 binary CAD document — OrCAD/Altium)';
  } else if (isEagleBinary) {
    vendorHint = ' (legacy pre-v6 binary EAGLE format)';
  } else if (low.endsWith('.brd')) {
    vendorHint = ' (likely Cadence Allegro or proprietary binary .brd)';
  } else if (low.endsWith('.sch')) {
    vendorHint = ' (proprietary binary .sch)';
  } else if (low.endsWith('.dsn')) {
    vendorHint = ' (proprietary binary .dsn)';
  }
  return (
    `Unsupported proprietary binary CAD file "${name || 'unknown'}"${vendorHint}. ` +
    `xprobe supports documented open text/XML/JSON/S-expression CAD formats natively. ` +
    `Please export ODB++, IPC-2581, or EDIF from your CAD tool instead.`
  );
}

async function sniffNativeCadFormat(file) {
  if (!file) return null;
  const name = String(file.name || '');
  const low = name.toLowerCase();
  const bytes = await readFileHeaderBytes(file, 8192);
  if (!bytes.length) return null;

  // Check for proprietary binary CAD headers on CAD-like extensions
  if (/\.(kicad_sch|kicad_pcb|sch|brd|esch|epcb|dsn|xml)$/i.test(low)) {
    const binMsg = detectUnsupportedBinaryCad(bytes, name);
    if (binMsg) {
      return { kind: 'unsupported-binary', format: null, role: null, message: binMsg };
    }
  }

  const head = new TextDecoder('utf-8', { fatal: false }).decode(bytes).replace(/^\uFEFF/, '');
  const trimmed = head.trimStart();
  if (!trimmed) return null;

  // XML disambiguation: IPC-2581 vs EAGLE/Fusion XML
  if (/<IPC-2581\b/i.test(head)) {
    return { kind: 'fabrication', format: 'ipc2581', role: 'pcb', label: 'IPC-2581 XML' };
  }
  if (/<eagle\b/i.test(head)) {
    if (/<schematic\b/i.test(head)) {
      return { kind: 'native', format: 'eagle-sch', role: 'sch', label: 'EAGLE / Fusion XML Schematic' };
    }
    if (/<board\b/i.test(head)) {
      return { kind: 'native', format: 'eagle-pcb', role: 'pcb', label: 'EAGLE / Fusion XML PCB' };
    }
    if (low.endsWith('.sch')) {
      return { kind: 'native', format: 'eagle-sch', role: 'sch', label: 'EAGLE / Fusion XML Schematic' };
    }
    if (low.endsWith('.brd')) {
      return { kind: 'native', format: 'eagle-pcb', role: 'pcb', label: 'EAGLE / Fusion XML PCB' };
    }
  }

  // S-expression formats: KiCad Schematic, KiCad PCB, Specctra DSN
  if (/^\(\s*kicad_sch\b/i.test(trimmed)) {
    return { kind: 'native', format: 'kicad-sch', role: 'sch', label: 'KiCad Schematic' };
  }
  if (/^\(\s*kicad_pcb\b/i.test(trimmed)) {
    return { kind: 'native', format: 'kicad-pcb', role: 'pcb', label: 'KiCad PCB' };
  }
  // Specctra DSN may have leading # comments before (pcb ...)
  const dsnTrimmed = trimmed.replace(/^(?:#[^\n]*\n|\s)+/, '');
  if (/^\(\s*pcb\b/i.test(dsnTrimmed)) {
    return { kind: 'native', format: 'specctra-dsn', role: 'pcb', label: 'Specctra DSN' };
  }

  // EasyEDA Pro JSON-lines
  if (/^\[\s*"DOCTYPE"\s*,\s*"SCH"/i.test(trimmed)) {
    return { kind: 'native', format: 'easyeda-sch', role: 'sch', label: 'EasyEDA Pro Schematic' };
  }
  if (/^\[\s*"DOCTYPE"\s*,\s*"PCB"/i.test(trimmed)) {
    return { kind: 'native', format: 'easyeda-pcb', role: 'pcb', label: 'EasyEDA Pro PCB' };
  }

  // EasyEDA Standard JSON
  if (trimmed.startsWith('{')) {
    if (/"docType"\s*:\s*"?(?:1|2)"?/i.test(head) || /"schematics"\s*:/i.test(head)) {
      return { kind: 'native', format: 'easyeda-sch', role: 'sch', label: 'EasyEDA Schematic' };
    }
    if (/"docType"\s*:\s*"?3"?/i.test(head) || /"(?:TRACK|PAD|VIA|SOLIDREGION)~/i.test(head)) {
      return { kind: 'native', format: 'easyeda-pcb', role: 'pcb', label: 'EasyEDA PCB' };
    }
    if (low.endsWith('.esch') && (/"shape"\s*:/i.test(head) || /"head"\s*:/i.test(head))) {
      return { kind: 'native', format: 'easyeda-sch', role: 'sch', label: 'EasyEDA Schematic' };
    }
    if (low.endsWith('.epcb') && (/"shape"\s*:/i.test(head) || /"head"\s*:/i.test(head))) {
      return { kind: 'native', format: 'easyeda-pcb', role: 'pcb', label: 'EasyEDA PCB' };
    }
  }

  return null;
}

async function detectNativeCadFormat(file) {
  const sniff = await sniffNativeCadFormat(file);
  if (!sniff) return null;
  if (sniff.kind === 'unsupported-binary') {
    throw createUnsupportedBinaryCadError(sniff.message);
  }
  return sniff.kind === 'native' ? sniff.format : null;
}

async function parseNativeCadFile(file, opts = {}) {
  const sniff = opts.format ? { kind: 'native', format: opts.format } : await sniffNativeCadFormat(file);
  if (!sniff) {
    throw new Error(`Unrecognized native CAD file "${file?.name || ''}".`);
  }
  if (sniff.kind === 'unsupported-binary') {
    throw createUnsupportedBinaryCadError(sniff.message);
  }
  const parser = NATIVE_CAD_PARSERS.get(sniff.format);
  if (!parser) {
    throw new Error(`No native CAD parser registered for format "${sniff.format}".`);
  }
  if (opts.expectedRole && parser.role !== opts.expectedRole) {
    throw new Error(`File "${file?.name || ''}" is a ${parser.label} (${parser.role}), expected ${opts.expectedRole}.`);
  }
  const text = await readFileTextUtf8(file);
  return parser.parseText(text, file?.name || 'design', opts);
}

// Shared lazy vector schematic runtime (used by native open EDA schematics)
function createVectorSchematicRuntime(sheetDrawSpecs) {
  const sheetDrawMap = sheetDrawSpecs instanceof Map ? sheetDrawSpecs : new Map();
  if (!(sheetDrawSpecs instanceof Map)) {
    for (const spec of sheetDrawSpecs || []) {
      sheetDrawMap.set(spec.page, spec);
    }
  }
  const LRU_MAX = 4;
  const renderCache = new Map();
  const inFlightRender = new Map();
  let scratchCanvas = null;
  let vpScratchCanvas = null;
  let destroyed = false;

  const disposeRenderedEntry = (entry) => {
    if (!entry || !entry.img) return;
    if (typeof ImageBitmap !== 'undefined' && entry.img instanceof ImageBitmap) {
      try { entry.img.close(); } catch (_) {}
    } else if (typeof HTMLCanvasElement !== 'undefined' && entry.img instanceof HTMLCanvasElement) {
      entry.img.width = 0;
      entry.img.height = 0;
    }
  };

  const renderPage = async (pageNum) => {
    if (destroyed) return null;
    if (renderCache.has(pageNum)) {
      const hit = renderCache.get(pageNum);
      renderCache.delete(pageNum);
      renderCache.set(pageNum, hit);
      return hit;
    }
    if (inFlightRender.has(pageNum)) return inFlightRender.get(pageNum);
    const desc = sheetDrawMap.get(pageNum);
    if (!desc || typeof document === 'undefined') return null;

    const task = (async () => {
      const { cw, ch, minX, maxY, scalePx, drawPolys, drawTexts } = desc;
      const useBitmap = typeof createImageBitmap === 'function';
      let targetCanvas;
      if (useBitmap) {
        if (!scratchCanvas) scratchCanvas = document.createElement('canvas');
        targetCanvas = scratchCanvas;
      } else {
        targetCanvas = document.createElement('canvas');
      }
      targetCanvas.width = cw;
      targetCanvas.height = ch;
      const ctx = targetCanvas.getContext('2d', { alpha: false });
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, cw, ch);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';

      const toPxX = (x) => (x - minX) * scalePx;
      const toPxY = (y) => (maxY - y) * scalePx;

      for (const pl of drawPolys) {
        if (!pl.pts || pl.pts.length < 2) continue;
        ctx.beginPath();
        ctx.moveTo(toPxX(pl.pts[0][0]), toPxY(pl.pts[0][1]));
        for (let i = 1; i < pl.pts.length; i++) {
          ctx.lineTo(toPxX(pl.pts[i][0]), toPxY(pl.pts[i][1]));
        }
        if (pl.closed) ctx.closePath();
        if (pl.filled) {
          ctx.fillStyle = pl.color;
          ctx.globalAlpha = 0.14;
          ctx.fill();
          ctx.globalAlpha = 1.0;
        }
        ctx.strokeStyle = pl.color;
        ctx.lineWidth = Math.max(1.0, (pl.width || 0.2) * scalePx);
        ctx.stroke();
      }

      for (const t of drawTexts) {
        const px = toPxX(t.x);
        const py = toPxY(t.y);
        const fontPx = Math.max(8, Math.min(48, (t.height || 1.27) * scalePx * 1.08));
        const lines = String(t.text || '').split('\n');
        const lineStep = fontPx * 1.24;
        ctx.save();
        ctx.translate(px, py);
        let rot = normalizeRadAngle(-(t.angle || 0));
        if (rot > Math.PI * 0.55 || rot < -Math.PI * 0.55) rot += Math.PI;
        if (Math.abs(rot) > 1e-3) ctx.rotate(rot);
        ctx.font = `${t.bold ? '600 ' : ''}${fontPx.toFixed(1)}px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`;
        ctx.fillStyle = t.color || '#1E293B';
        ctx.textAlign = t.align === 1 ? 'center' : t.align === 2 ? 'right' : 'left';
        ctx.textBaseline = t.valign === 1 ? 'top' : t.valign === 2 ? 'middle' : 'alphabetic';
        const startY = t.valign === 2 ? -((lines.length - 1) * lineStep) / 2 : 0;
        for (let li = 0; li < lines.length; li++) {
          if (lines[li]) ctx.fillText(lines[li], 0, startY + li * lineStep);
        }
        ctx.restore();
      }

      let img;
      if (useBitmap) {
        img = await createImageBitmap(targetCanvas);
        targetCanvas.width = 0;
        targetCanvas.height = 0;
      } else {
        img = targetCanvas;
      }

      const entry = { img, width: cw, height: ch };
      if (destroyed) {
        disposeRenderedEntry(entry);
        return null;
      }
      renderCache.set(pageNum, entry);
      while (renderCache.size > LRU_MAX) {
        const oldestKey = renderCache.keys().next().value;
        const oldest = renderCache.get(oldestKey);
        renderCache.delete(oldestKey);
        disposeRenderedEntry(oldest);
      }
      return entry;
    })().finally(() => {
      inFlightRender.delete(pageNum);
    });

    inFlightRender.set(pageNum, task);
    return task;
  };

  const renderViewport = async (pageNum, u0, v0, u1, v1, fullPxW, fullPxH) => {
    if (destroyed || typeof document === 'undefined') return null;
    const desc = sheetDrawMap.get(pageNum);
    if (!desc) return null;

    const cu0 = Math.max(0, Math.min(1, u0));
    const cv0 = Math.max(0, Math.min(1, v0));
    const cu1 = Math.max(cu0, Math.min(1, u1));
    const cv1 = Math.max(cv0, Math.min(1, v1));
    if (cu1 - cu0 < 1e-6 || cv1 - cv0 < 1e-6) return null;

    const { minX, maxY, spanX, spanY, scalePx, drawPolys, drawTexts } = desc;
    const MAX_TILE_DIM = 4096;
    let vpFullW = Math.max(1, fullPxW);
    let vpFullH = Math.max(1, fullPxH);
    let cropX = Math.floor(cu0 * vpFullW);
    let cropY = Math.floor(cv0 * vpFullH);
    let cropX2 = Math.min(Math.ceil(vpFullW), Math.ceil(cu1 * vpFullW));
    let cropY2 = Math.min(Math.ceil(vpFullH), Math.ceil(cv1 * vpFullH));
    let tileW = Math.max(1, cropX2 - cropX);
    let tileH = Math.max(1, cropY2 - cropY);

    if (tileW > MAX_TILE_DIM || tileH > MAX_TILE_DIM) {
      const shrink = MAX_TILE_DIM / Math.max(tileW, tileH);
      vpFullW = Math.max(1, vpFullW * shrink);
      vpFullH = Math.max(1, vpFullH * shrink);
      cropX = Math.floor(cu0 * vpFullW);
      cropY = Math.floor(cv0 * vpFullH);
      cropX2 = Math.min(Math.ceil(vpFullW), Math.ceil(cu1 * vpFullW));
      cropY2 = Math.min(Math.ceil(vpFullH), Math.ceil(cv1 * vpFullH));
      tileW = Math.max(1, Math.min(MAX_TILE_DIM, cropX2 - cropX));
      tileH = Math.max(1, Math.min(MAX_TILE_DIM, cropY2 - cropY));
    }

    const ru0 = cropX / vpFullW;
    const rv0 = cropY / vpFullH;
    const ru1 = (cropX + tileW) / vpFullW;
    const rv1 = (cropY + tileH) / vpFullH;

    const vxScaleX = vpFullW / spanX;
    const vxScaleY = vpFullH / spanY;
    const vxScale = (vxScaleX + vxScaleY) * 0.5;
    const zoomRatio = vxScale / scalePx;
    const wxMin = minX + ru0 * spanX;
    const wxMax = minX + ru1 * spanX;
    const wyMax = maxY - rv0 * spanY;
    const wyMin = maxY - rv1 * spanY;
    const padW = Math.max(spanX, spanY) * 0.02;

    const useBitmap = typeof createImageBitmap === 'function';
    let targetCanvas;
    if (useBitmap) {
      if (!vpScratchCanvas) vpScratchCanvas = document.createElement('canvas');
      targetCanvas = vpScratchCanvas;
    } else {
      targetCanvas = document.createElement('canvas');
    }
    targetCanvas.width = tileW;
    targetCanvas.height = tileH;
    const ctx = targetCanvas.getContext('2d', { alpha: false });
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, tileW, tileH);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    const toPxX = (x) => (x - minX) * vxScaleX - cropX;
    const toPxY = (y) => (maxY - y) * vxScaleY - cropY;

    for (const pl of drawPolys) {
      if (!pl.pts || pl.pts.length < 2) continue;
      let pMinX = Infinity, pMaxX = -Infinity, pMinY = Infinity, pMaxY = -Infinity;
      for (let i = 0; i < pl.pts.length; i++) {
        const px = pl.pts[i][0], py = pl.pts[i][1];
        if (px < pMinX) pMinX = px;
        if (px > pMaxX) pMaxX = px;
        if (py < pMinY) pMinY = py;
        if (py > pMaxY) pMaxY = py;
      }
      if (pMaxX < wxMin - padW || pMinX > wxMax + padW || pMaxY < wyMin - padW || pMinY > wyMax + padW) continue;
      ctx.beginPath();
      ctx.moveTo(toPxX(pl.pts[0][0]), toPxY(pl.pts[0][1]));
      for (let i = 1; i < pl.pts.length; i++) {
        ctx.lineTo(toPxX(pl.pts[i][0]), toPxY(pl.pts[i][1]));
      }
      if (pl.closed) ctx.closePath();
      if (pl.filled) {
        ctx.fillStyle = pl.color;
        ctx.globalAlpha = 0.14;
        ctx.fill();
        ctx.globalAlpha = 1.0;
      }
      ctx.strokeStyle = pl.color;
      ctx.lineWidth = Math.max(1.0 * zoomRatio, (pl.width || 0.2) * vxScale);
      ctx.stroke();
    }

    for (const t of drawTexts) {
      const margin = Math.max(padW, (t.height || 1.27) * Math.max(8, String(t.text || '').length));
      if (t.x < wxMin - margin || t.x > wxMax + margin || t.y < wyMin - margin || t.y > wyMax + margin) continue;
      const px = toPxX(t.x);
      const py = toPxY(t.y);
      const baseFontPx = Math.max(8, Math.min(48, (t.height || 1.27) * scalePx * 1.08));
      const fontPx = baseFontPx * zoomRatio;
      const lines = String(t.text || '').split('\n');
      const lineStep = fontPx * 1.24;
      ctx.save();
      ctx.translate(px, py);
      let rot = normalizeRadAngle(-(t.angle || 0));
      if (rot > Math.PI * 0.55 || rot < -Math.PI * 0.55) rot += Math.PI;
      if (Math.abs(rot) > 1e-3) ctx.rotate(rot);
      ctx.font = `${t.bold ? '600 ' : ''}${fontPx.toFixed(1)}px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`;
      ctx.fillStyle = t.color || '#1E293B';
      ctx.textAlign = t.align === 1 ? 'center' : t.align === 2 ? 'right' : 'left';
      ctx.textBaseline = t.valign === 1 ? 'top' : t.valign === 2 ? 'middle' : 'alphabetic';
      const startY = t.valign === 2 ? -((lines.length - 1) * lineStep) / 2 : 0;
      for (let li = 0; li < lines.length; li++) {
        if (lines[li]) ctx.fillText(lines[li], 0, startY + li * lineStep);
      }
      ctx.restore();
    }

    let img;
    if (useBitmap) {
      img = await createImageBitmap(targetCanvas);
      targetCanvas.width = 0;
      targetCanvas.height = 0;
    } else {
      img = targetCanvas;
    }

    const entry = { img, width: tileW, height: tileH, u0: ru0, v0: rv0, u1: ru1, v1: rv1, fullW: vpFullW, fullH: vpFullH, pageNum };
    if (destroyed) {
      disposeRenderedEntry(entry);
      return null;
    }
    return entry;
  };

  const destroy = () => {
    if (destroyed) return;
    destroyed = true;
    for (const entry of renderCache.values()) disposeRenderedEntry(entry);
    renderCache.clear();
    if (scratchCanvas) { scratchCanvas.width = 0; scratchCanvas.height = 0; scratchCanvas = null; }
    if (vpScratchCanvas) { vpScratchCanvas.width = 0; vpScratchCanvas.height = 0; vpScratchCanvas = null; }
    sheetDrawMap.clear();
  };

  return {
    numPages: sheetDrawMap.size,
    renderPage,
    renderViewport,
    destroy,
  };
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

async function hydrateVectorSchematicRuntime(schematicRes, report) {
  if (!schematicRes || !schematicRes.sheetDrawSpecs) return schematicRes;
  const runtime = createVectorSchematicRuntime(schematicRes.sheetDrawSpecs);
  schematicRes.pdfRuntime = runtime;
  if (typeof document !== 'undefined' && schematicRes.pages?.length) {
    const defPage = schematicRes.defaultPageNum || 1;
    if (typeof report === 'function') {
      report(`Preparing initial schematic sheet (${defPage}/${schematicRes.pages.length})...`);
    }
    await runtime.renderPage(defPage);
  }
  return schematicRes;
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

  let profileContours = [];
  if (boardPolys && boardPolys.length) {
    profileContours = boardPolys.map((pts) => (Array.isArray(pts) ? { i: 1, pts } : pts));
  } else if (boardRawLines && boardRawLines.length) {
    const segPolylines = boardRawLines.map((seg) =>
      Array.isArray(seg[0]) ? seg : [[seg[0], seg[1]], [seg[2], seg[3]]]
    );
    profileContours = chainProfileSegments(segPolylines, 0.15);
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

// ── Adapter 1: KiCad Schematic (.kicad_sch) ─────────────────────────────────

function parseKicadSchText(text, fileName) {
  const tree = parseKicadSexprTree(String(text || '').replace(/^\uFEFF/, ''));
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'kicad_sch') {
    throw new Error(`Invalid KiCad schematic "${fileName}": expected (kicad_sch ...) root.`);
  }

  // 1. Parse lib_symbols (body graphics + pin definitions in Y-up symbol space)
  const libSymbols = new Map();
  const libSymsNode = sexprChild(tree, 'lib_symbols');
  if (libSymsNode) {
    for (const sym of sexprChildren(libSymsNode, 'symbol')) {
      const libId = String(sym[1] || '');
      if (!libId) continue;
      const def = { polys: [], pins: [], isPower: Boolean(sexprChild(sym, 'power')) };
      const collectUnit = (uNode) => {
        for (const rect of sexprChildren(uNode, 'rectangle')) {
          const st = sexprChild(rect, 'start');
          const en = sexprChild(rect, 'end');
          if (st && en) {
            const x1 = sexprNum(st[1]), y1 = sexprNum(st[2]);
            const x2 = sexprNum(en[1]), y2 = sexprNum(en[2]);
            const fill = sexprChild(rect, 'fill');
            const fType = fill ? sexprChild(fill, 'type') : null;
            const filled = fType && fType[1] && fType[1] !== 'none';
            def.polys.push({
              pts: [[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
              closed: true,
              filled: Boolean(filled),
            });
          }
        }
        for (const pl of sexprChildren(uNode, 'polyline')) {
          const ptsNode = sexprChild(pl, 'pts');
          if (!ptsNode) continue;
          const pts = sexprChildren(ptsNode, 'xy').map((xy) => [sexprNum(xy[1]), sexprNum(xy[2])]);
          if (pts.length >= 2) def.polys.push({ pts, closed: false, filled: false });
        }
        for (const cr of sexprChildren(uNode, 'circle')) {
          const ct = sexprChild(cr, 'center');
          const rd = sexprChild(cr, 'radius');
          if (ct && rd) {
            def.polys.push({ pts: makeCirclePts(sexprNum(ct[1]), sexprNum(ct[2]), Math.abs(sexprNum(rd[1])), 16), closed: true, filled: false });
          }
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
          const bx = px + plen * Math.cos(rad);
          const by = py + plen * Math.sin(rad);
          def.pins.push({
            number: numN ? String(numN[1] || '').trim() : '',
            name: nameN ? String(nameN[1] || '').trim() : '',
            x: px,
            y: py,
            bx,
            by,
          });
        }
      };
      collectUnit(sym);
      for (const sub of sexprChildren(sym, 'symbol')) collectUnit(sub);
      libSymbols.set(libId, def);
    }
  }

  const drawPolys = [];
  const drawTexts = [];
  const rawHotspots = [];
  const wireSegs = [];
  const labels = [];
  const pins = [];
  const schParts = Object.create(null);

  // Sheet title from title_block
  let sheetTitle = fileName.replace(/\.[^.]+$/, '');
  const tb = sexprChild(tree, 'title_block');
  if (tb) {
    const tNode = sexprChild(tb, 'title');
    if (tNode && tNode[1]) sheetTitle = String(tNode[1]).trim() || sheetTitle;
  }

  // 2. Wires & junctions (sheet coords are Y-down -> negate Y for Y-up world)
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

  for (const jn of sexprChildren(tree, 'junction')) {
    const at = sexprChild(jn, 'at');
    if (!at) continue;
    const jx = sexprNum(at[1]), jy = -sexprNum(at[2]);
    drawPolys.push({ pts: makeCirclePts(jx, jy, 0.45, 10), closed: true, filled: true, color: '#0F766E', width: 0.2 });
  }

  // 3. Labels (local, global, hierarchical)
  for (const tag of ['label', 'global_label', 'hierarchical_label']) {
    for (const lb of sexprChildren(tree, tag)) {
      const name = String(lb[1] || '').trim();
      const at = sexprChild(lb, 'at');
      if (!name || !at) continue;
      const lx = sexprNum(at[1]), ly = -sexprNum(at[2]), lang = sexprNum(at[3], 0);
      labels.push({ name, x: lx, y: ly });
      const color = tag === 'label' ? '#0369A1' : '#7C3AED';
      drawTexts.push({ x: lx, y: ly + 0.6, text: name, height: 1.27, angle: (lang * Math.PI) / 180, color, align: 0, valign: 0, bold: true });
      const hw = Math.max(2.5, name.length * 0.9);
      rawHotspots.push({ k: 'n', id: name, x0: lx - 1, y0: ly - 1.2, x1: lx + hw, y1: ly + 2.2 });
    }
  }

  // 4. Placed symbols
  for (const sym of sexprChildren(tree, 'symbol')) {
    const libIdN = sexprChild(sym, 'lib_id');
    const atN = sexprChild(sym, 'at');
    if (!libIdN || !atN) continue;
    const libId = String(libIdN[1] || '');
    const sx = sexprNum(atN[1]), sy = sexprNum(atN[2]), srot = sexprNum(atN[3], 0);
    const mirN = sexprChild(sym, 'mirror');
    const mirAxis = mirN ? String(mirN[1] || '').toLowerCase() : '';

    const props = Object.create(null);
    for (const pr of sexprChildren(sym, 'property')) {
      const pk = String(pr[1] || '').trim();
      const pv = String(pr[2] || '').trim();
      if (pk && !isUnsafeKey(pk)) props[pk] = pv;
    }

    // Check KiCad 7/8 (instances (project ... (path ... (reference "R1"))))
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
    const def = libSymbols.get(libId) || { polys: [], pins: [], isPower: false };
    const isPower = def.isPower || ref.startsWith('#PWR') || ref.startsWith('#FLG');

    const rad = (srot * Math.PI) / 180;
    const cosA = Math.cos(rad), sinA = Math.sin(rad);
    const xformLibPt = (lx, ly) => {
      let mx = lx, my = ly;
      if (mirAxis === 'x') my = -my;
      else if (mirAxis === 'y') mx = -mx;
      const rx = mx * cosA - my * sinA;
      const ry = mx * sinA + my * cosA;
      // KiCad sheet (Y-down): (sx + rx, sy - ry) -> xprobe world (Y-up): (sx + rx, -sy + ry)
      return [roundNum(sx + rx, 4), roundNum(-sy + ry, 4)];
    };

    let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
    const expandComp = (x, y) => {
      if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
      if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
    };

    for (const pl of def.polys) {
      const wpts = pl.pts.map(([lx, ly]) => {
        const pt = xformLibPt(lx, ly);
        expandComp(pt[0], pt[1]);
        return pt;
      });
      drawPolys.push({
        pts: wpts,
        closed: pl.closed,
        filled: pl.filled,
        color: isPower ? '#7C3AED' : '#1E293B',
        width: 0.25,
      });
    }

    if (isPower) {
      const pNet = val || libId.split(':').pop() || '';
      if (pNet) {
        const anchor = def.pins.length ? xformLibPt(def.pins[0].x, def.pins[0].y) : [sx, -sy];
        labels.push({ name: pNet, x: anchor[0], y: anchor[1] });
        drawTexts.push({ x: sx, y: -sy + 1.5, text: pNet, height: 1.27, angle: 0, color: '#7C3AED', align: 1, valign: 0, bold: true });
        rawHotspots.push({ k: 'n', id: pNet, x0: sx - 2.5, y0: -sy - 2.0, x1: sx + 2.5, y1: -sy + 2.5 });
      }
      continue;
    }

    if (!ref || ref.includes('?') || isUnsafeKey(ref)) continue;

    for (const pn of def.pins) {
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

  // 5. Solve connectivity across wires, labels, power symbols, and pins
  const { wireNetNames, pinNetNames } = solveSchematicConnectivity(wireSegs, labels, pins, 0.2);
  const rawWires = new Map();
  for (let i = 0; i < wireSegs.length; i++) {
    const net = wireNetNames[i];
    if (!net) continue;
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

  return buildVectorSchematicResult(
    fileName,
    [{ title: sheetTitle, drawPolys, drawTexts, rawHotspots, rawWires, rawPins: pins }],
    schParts,
    schNetPins
  );
}

// ── Adapter 2: KiCad PCB (.kicad_pcb) ───────────────────────────────────────

function parseKicadPcbText(text, fileName) {
  const tree = parseKicadSexprTree(String(text || '').replace(/^\uFEFF/, ''));
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'kicad_pcb') {
    throw new Error(`Invalid KiCad PCB "${fileName}": expected (kicad_pcb ...) root.`);
  }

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
  const resolveKicadNetIdx = (netNode) => {
    if (!netNode) return 0;
    const id = parseInt(netNode[1], 10);
    const rawName = (netNode.length >= 3 ? String(netNode[2] || '') : (kicadNetIdToName.get(id) || '')).trim();
    return rawName ? netReg.getOrAdd(rawName) : 0;
  };
  const resolveKicadNetName = (netNode) => {
    if (!netNode) return '';
    const id = parseInt(netNode[1], 10);
    return (netNode.length >= 3 ? String(netNode[2] || '') : (kicadNetIdToName.get(id) || '')).trim();
  };

  // Discover copper layer names from (layers ...)
  const copperLayerNames = new Set(['F.Cu', 'B.Cu']);
  const layersNode = sexprChild(tree, 'layers');
  if (layersNode) {
    for (let i = 1; i < layersNode.length; i++) {
      const l = layersNode[i];
      if (!Array.isArray(l) || l.length < 3) continue;
      const lName = String(l[1] || '');
      const lType = String(l[2] || '').toLowerCase();
      if (lType === 'signal' || lType === 'power' || lType === 'mixed' || /\.cu$/i.test(lName)) {
        copperLayerNames.add(lName);
      }
    }
  }

  const routeLayers = new Map();
  const getCopperBucket = (name) => {
    const key = String(name || 'F.Cu');
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const drillPads = [];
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
    }
  };

  // Board-level graphics (gr_line, gr_rect, gr_circle, gr_poly)
  for (const gl of sexprChildren(tree, 'gr_line')) {
    const st = sexprChild(gl, 'start'), en = sexprChild(gl, 'end'), lyr = sexprChild(gl, 'layer');
    const sw = sexprChild(gl, 'width') || sexprChild(sexprChild(gl, 'stroke'), 'width');
    if (st && en && lyr) {
      pushGraphicSeg(lyr[1], sexprNum(st[1]), -sexprNum(st[2]), sexprNum(en[1]), -sexprNum(en[2]), sw ? sexprNum(sw[1], 0.12) : 0.12);
    }
  }
  for (const gr of sexprChildren(tree, 'gr_rect')) {
    const st = sexprChild(gr, 'start'), en = sexprChild(gr, 'end'), lyr = sexprChild(gr, 'layer');
    if (st && en && lyr) {
      const x1 = sexprNum(st[1]), y1 = -sexprNum(st[2]), x2 = sexprNum(en[1]), y2 = -sexprNum(en[2]);
      pushGraphicSeg(lyr[1], x1, y1, x2, y1, 0.12);
      pushGraphicSeg(lyr[1], x2, y1, x2, y2, 0.12);
      pushGraphicSeg(lyr[1], x2, y2, x1, y2, 0.12);
      pushGraphicSeg(lyr[1], x1, y2, x1, y1, 0.12);
    }
  }
  for (const gp of sexprChildren(tree, 'gr_poly')) {
    const ptsN = sexprChild(gp, 'pts'), lyr = sexprChild(gp, 'layer');
    if (!ptsN || !lyr) continue;
    const xys = sexprChildren(ptsN, 'xy').map((xy) => [sexprNum(xy[1]), -sexprNum(xy[2])]);
    for (let i = 0; i < xys.length; i++) {
      const a = xys[i], b = xys[(i + 1) % xys.length];
      pushGraphicSeg(lyr[1], a[0], a[1], b[0], b[1], 0.12);
    }
  }
  for (const gc of sexprChildren(tree, 'gr_circle')) {
    const ct = sexprChild(gc, 'center'), en = sexprChild(gc, 'end'), lyr = sexprChild(gc, 'layer');
    if (ct && en && lyr) {
      const cx = sexprNum(ct[1]), cy = -sexprNum(ct[2]);
      const r = Math.hypot(sexprNum(en[1]) - cx, -sexprNum(en[2]) - cy);
      const pts = makeCirclePts(cx, cy, r, 24);
      for (let i = 0; i < pts.length - 1; i++) {
        pushGraphicSeg(lyr[1], pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 0.12);
      }
    }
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

  // Copper arcs
  for (const arc of sexprChildren(tree, 'arc')) {
    const st = sexprChild(arc, 'start'), mid = sexprChild(arc, 'mid'), en = sexprChild(arc, 'end');
    const wN = sexprChild(arc, 'width'), lyr = sexprChild(arc, 'layer'), netN = sexprChild(arc, 'net');
    if (!st || !mid || !en || !lyr) continue;
    const netIdx = resolveKicadNetIdx(netN);
    const w = roundNum(wN ? sexprNum(wN[1], 0.25) : 0.25);
    const x1 = sexprNum(st[1]), y1 = -sexprNum(st[2]);
    const xm = sexprNum(mid[1]), ym = -sexprNum(mid[2]);
    const x2 = sexprNum(en[1]), y2 = -sexprNum(en[2]);
    const b = getCopperBucket(lyr[1]);
    b.lines.push([roundNum(x1), roundNum(y1), roundNum(xm), roundNum(ym), w, netIdx]);
    b.lines.push([roundNum(xm), roundNum(ym), roundNum(x2), roundNum(y2), w, netIdx]);
  }

  // Vias
  for (const via of sexprChildren(tree, 'via')) {
    const at = sexprChild(via, 'at'), sz = sexprChild(via, 'size'), dr = sexprChild(via, 'drill');
    const lyrs = sexprChild(via, 'layers'), netN = sexprChild(via, 'net');
    if (!at) continue;
    const vx = roundNum(sexprNum(at[1])), vy = roundNum(-sexprNum(at[2]));
    const d = roundNum(sz ? sexprNum(sz[1], 0.6) : 0.6);
    const drill = roundNum(dr ? sexprNum(dr[1], 0.3) : 0.3);
    const netIdx = resolveKicadNetIdx(netN);
    const targetLayers = lyrs && lyrs.length > 1 ? lyrs.slice(1).map(String) : ['F.Cu', 'B.Cu'];
    for (const tl of targetLayers) {
      if (isCopperLayer(tl)) {
        getCopperBucket(tl).pads.push([vx, vy, 0, d, d, 0, netIdx, 0]);
      }
    }
    if (drill > 0) drillPads.push([vx, vy, 0, drill, drill, 0, netIdx, 0]);
  }

  // Zones (copper pours)
  for (const zn of sexprChildren(tree, 'zone')) {
    const lyr = sexprChild(zn, 'layer');
    const netN = sexprChild(zn, 'net');
    const netIdx = resolveKicadNetIdx(netN);
    if (!lyr || !isCopperLayer(lyr[1])) continue;
    const filledPolys = sexprChildren(zn, 'filled_polygon');
    const polyNodes = filledPolys.length ? filledPolys : sexprChildren(zn, 'polygon');
    for (const pn of polyNodes) {
      const ptsN = sexprChild(pn, 'pts');
      if (!ptsN) continue;
      const pts = sexprChildren(ptsN, 'xy').map((xy) => [roundNum(sexprNum(xy[1])), roundNum(-sexprNum(xy[2]))]);
      if (pts.length >= 3) {
        getCopperBucket(lyr[1]).polys.push([pts, netIdx]);
      }
    }
  }

  // Footprints (KiCad 6-8) and Modules (KiCad 5)
  const components = [];
  const odbBom = Object.create(null);
  const fpNodes = [...sexprChildren(tree, 'footprint'), ...sexprChildren(tree, 'module')];
  for (const fp of fpNodes) {
    const fpNameRaw = String(fp[1] || '');
    const lyrN = sexprChild(fp, 'layer');
    const atN = sexprChild(fp, 'at');
    if (!atN) continue;
    const fx = sexprNum(atN[1]), fy = -sexprNum(atN[2]), frot = sexprNum(atN[3], 0);
    const side = lyrN && /^b\./i.test(String(lyrN[1] || '')) ? 'bot' : 'top';

    let refdes = '';
    let value = '';
    for (const pr of sexprChildren(fp, 'property')) {
      const k = String(pr[1] || '');
      const v = String(pr[2] || '').trim();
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

    const rad = (frot * Math.PI) / 180;
    const cosA = Math.cos(rad), sinA = Math.sin(rad);
    const xformFp = (lx, ly) => {
      // Footprint local (lx, ly) is Y-down -> negate ly to Y-up, then rotate CCW by frot
      const uy = -ly;
      return [roundNum(fx + lx * cosA - uy * sinA), roundNum(fy + lx * sinA + uy * cosA)];
    };

    let cMinX = Infinity, cMinY = Infinity, cMaxX = -Infinity, cMaxY = -Infinity;
    const expandComp = (x, y) => {
      if (x < cMinX) cMinX = x; if (x > cMaxX) cMaxX = x;
      if (y < cMinY) cMinY = y; if (y > cMaxY) cMaxY = y;
    };

    const silkBucket = side === 'bot' ? silkBot : silkTop;
    for (const fl of sexprChildren(fp, 'fp_line')) {
      const st = sexprChild(fl, 'start'), en = sexprChild(fl, 'end'), flLyr = sexprChild(fl, 'layer');
      if (!st || !en) continue;
      const [x1, y1] = xformFp(sexprNum(st[1]), sexprNum(st[2]));
      const [x2, y2] = xformFp(sexprNum(en[1]), sexprNum(en[2]));
      expandComp(x1, y1); expandComp(x2, y2);
      if (!flLyr || /silk|fab/i.test(String(flLyr[1] || ''))) {
        silkBucket.lines.push([x1, y1, x2, y2, 0.12, 0]);
      }
    }
    for (const fr of sexprChildren(fp, 'fp_rect')) {
      const st = sexprChild(fr, 'start'), en = sexprChild(fr, 'end');
      if (!st || !en) continue;
      const lx1 = sexprNum(st[1]), ly1 = sexprNum(st[2]), lx2 = sexprNum(en[1]), ly2 = sexprNum(en[2]);
      const pts = [xformFp(lx1, ly1), xformFp(lx2, ly1), xformFp(lx2, ly2), xformFp(lx1, ly2)];
      for (let i = 0; i < 4; i++) {
        const a = pts[i], b = pts[(i + 1) % 4];
        expandComp(a[0], a[1]);
        silkBucket.lines.push([a[0], a[1], b[0], b[1], 0.12, 0]);
      }
    }

    const pinsOut = [];
    const compNets = [];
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

      if (pNum) {
        pinsOut.push({ pin: pNum, x: wx, y: wy, net: netName });
      }
      if (netName && !compNets.includes(netName)) compNets.push(netName);

      const padR = Math.max(pw, ph) * 0.5;
      expandComp(wx - padR, wy - padR);
      expandComp(wx + padR, wy + padR);

      const lyrList = pLyrs ? pLyrs.slice(1).map(String) : (pType === 'thru_hole' ? ['*.Cu'] : [side === 'bot' ? 'B.Cu' : 'F.Cu']);
      const targetCoppers = [];
      for (const tl of lyrList) {
        if (tl === '*.Cu') {
          for (const ck of copperLayerNames) targetCoppers.push(ck);
        } else if (isCopperLayer(tl)) {
          targetCoppers.push(tl);
        }
      }
      if (!targetCoppers.length && pType !== 'np_thru_hole') {
        targetCoppers.push(side === 'bot' ? 'B.Cu' : 'F.Cu');
      }
      for (const ck of targetCoppers) {
        getCopperBucket(ck).pads.push([wx, wy, st, pw, ph, padRot, netIdx, 0]);
      }

      if (pDrill) {
        const dVal = sexprNum(pDrill[1] === 'oval' ? pDrill[2] : pDrill[1], 0);
        if (dVal > 0) drillPads.push([wx, wy, 0, roundNum(dVal), roundNum(dVal), 0, netIdx, 0]);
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
    const pkgName = fpNameRaw.replace(/^[^:]+:/, '');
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
      library: fpNameRaw.includes(':') ? fpNameRaw.split(':')[0] : '',
      cell: pkgName,
      dxdb_lib: '',
      in_bom: false,
      in_odb: true,
      pin_count: pinsOut.length,
    };
  }

  return finalizeNativePcb(
    fileName,
    'kicad_pcb',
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

// ── Adapter 3: EAGLE / Fusion XML Schematic (.sch / .xml) ───────────────────

function parseEagleRot(rotStr) {
  const s = String(rotStr || 'R0').toUpperCase();
  const mirrored = s.includes('M');
  const m = s.match(/R(-?\d+(?:\.\d+)?)/);
  const angle = m ? parseFloat(m[1]) : 0;
  return { angle: Number.isFinite(angle) ? angle : 0, mirrored };
}

function xformEaglePt(lx, ly, cx, cy, angleDeg, mirrored) {
  const mx = mirrored ? -lx : lx;
  const rad = (angleDeg * Math.PI) / 180;
  const c = Math.cos(rad), s = Math.sin(rad);
  return [roundNum(cx + mx * c - ly * s, 4), roundNum(cy + mx * s + ly * c, 4)];
}

function eaglePinLengthMm(lenStr) {
  const s = String(lenStr || 'middle').toLowerCase();
  if (s === 'point') return 0;
  if (s === 'short') return 2.54;
  if (s === 'long') return 7.62;
  return 5.08; // middle
}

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
  const libSymbols = new Map(); // "lib|sym" -> { polys, pins }
  const gateSymbolMap = new Map(); // "lib|deviceset|gate" -> symName
  const pinToPadMap = new Map(); // "lib|deviceset|device|gate|pin" -> padName

  const libsEl = xmlChild(schEl, 'libraries');
  for (const lib of xmlChildren(libsEl, 'library')) {
    const libName = lib.attrs.name || '';
    const symsEl = xmlChild(lib, 'symbols');
    for (const sym of xmlChildren(symsEl, 'symbol')) {
      const symName = sym.attrs.name || '';
      const def = { polys: [], pins: [] };
      for (const w of xmlChildren(sym, 'wire')) {
        def.polys.push({
          pts: [[sexprNum(w.attrs.x1), sexprNum(w.attrs.y1)], [sexprNum(w.attrs.x2), sexprNum(w.attrs.y2)]],
          closed: false,
          filled: false,
        });
      }
      for (const r of xmlChildren(sym, 'rectangle')) {
        const x1 = sexprNum(r.attrs.x1), y1 = sexprNum(r.attrs.y1);
        const x2 = sexprNum(r.attrs.x2), y2 = sexprNum(r.attrs.y2);
        def.polys.push({ pts: [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], closed: true, filled: true });
      }
      for (const c of xmlChildren(sym, 'circle')) {
        def.polys.push({ pts: makeCirclePts(sexprNum(c.attrs.x), sexprNum(c.attrs.y), Math.abs(sexprNum(c.attrs.radius)), 16), closed: true, filled: false });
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
          const padFirst = String(cn.attrs.pad || '').split(/\s+/)[0] || '';
          pinToPadMap.set(`${libName}|${dsName}|${dvName}|${cn.attrs.gate || ''}|${cn.attrs.pin || ''}`, padFirst);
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
          rawWires.get(netName).push([x1, y1, x2, y2]);
          drawPolys.push({ pts: [[x1, y1], [x2, y2]], closed: false, filled: false, color: '#0F766E', width: 0.25 });
        }
        for (const jn of xmlChildren(seg, 'junction')) {
          drawPolys.push({ pts: makeCirclePts(sexprNum(jn.attrs.x), sexprNum(jn.attrs.y), 0.5, 10), closed: true, filled: true, color: '#0F766E', width: 0.2 });
        }
        for (const lb of xmlChildren(seg, 'label')) {
          const lx = sexprNum(lb.attrs.x), ly = sexprNum(lb.attrs.y);
          drawTexts.push({ x: lx, y: ly + 0.6, text: netName, height: 1.27, angle: 0, color: '#0369A1', align: 0, valign: 0, bold: true });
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

    // Plain sheet graphics
    const plainEl = xmlChild(sh, 'plain');
    for (const w of xmlChildren(plainEl, 'wire')) {
      drawPolys.push({
        pts: [[sexprNum(w.attrs.x1), sexprNum(w.attrs.y1)], [sexprNum(w.attrs.x2), sexprNum(w.attrs.y2)]],
        closed: false,
        filled: false,
        color: '#64748B',
        width: 0.18,
      });
    }
    for (const t of xmlChildren(plainEl, 'text')) {
      if (t.text) {
        drawTexts.push({ x: sexprNum(t.attrs.x), y: sexprNum(t.attrs.y), text: t.text, height: sexprNum(t.attrs.size, 1.5), angle: 0, color: '#475569', align: 0, valign: 0, bold: false });
      }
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
          drawPolys.push({ pts: wpts, closed: pl.closed, filled: pl.filled, color: '#1E293B', width: 0.25 });
        }
        for (const pn of def.pins) {
          const [px, py] = xformEaglePt(pn.x, pn.y, ix, iy, angle, mirrored);
          const [bx, by] = xformEaglePt(pn.bx, pn.by, ix, iy, angle, mirrored);
          expandComp(px, py); expandComp(bx, by);
          drawPolys.push({ pts: [[px, py], [bx, by]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
          const netName = pinRefNet.get(`${partName}|${gateName}|${pn.name}`) || '';
          const padNum = part ? (pinToPadMap.get(`${part.lib}|${part.deviceset}|${part.device}|${gateName}|${pn.name}`) || pn.name) : pn.name;
          rawPins.push({ ref: partName, pin: padNum || pn.name, port: pn.name, net: netName, x: px, y: py, bx, by });
          if (Object.prototype.hasOwnProperty.call(schParts, partName)) {
            schParts[partName].edif_pins.push({ pin: padNum || pn.name, port: pn.name, net: netName });
          }
          if (netName && !isUnsafeKey(netName)) {
            if (!netPinSets.has(netName)) netPinSets.set(netName, new Set());
            netPinSets.get(netName).add(`${partName}.${padNum || pn.name}`);
          }
        }
      }

      if (!Number.isFinite(cMinX)) {
        cMinX = ix - 3; cMaxX = ix + 3; cMinY = iy - 3; cMaxY = iy + 3;
        drawPolys.push({ pts: [[cMinX, cMinY], [cMaxX, cMinY], [cMaxX, cMaxY], [cMinX, cMaxY]], closed: true, filled: true, color: '#1E293B', width: 0.25 });
      }
      drawTexts.push({ x: ix, y: cMaxY + 1.2, text: partName, height: 1.4, angle: 0, color: '#0F172A', align: 1, valign: 0, bold: true });
      if (part && part.value) {
        drawTexts.push({ x: ix, y: cMinY - 1.8, text: part.value, height: 1.1, angle: 0, color: '#475569', align: 1, valign: 0, bold: false });
      }
      rawHotspots.push({ k: 'c', id: partName, x0: cMinX - 0.8, y0: cMinY - 0.8, x1: cMaxX + 0.8, y1: cMaxY + 0.8 });
    }

    const descEl = xmlChild(sh, 'description');
    sheetsOut.push({
      title: (descEl && descEl.text) || `Sheet ${sIdx + 1}`,
      drawPolys,
      drawTexts,
      rawHotspots,
      rawWires,
      rawPins,
    });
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

  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const getCopperBucket = (layerNum) => {
    const n = parseInt(layerNum, 10);
    const key = n === 1 ? 'TOP' : n === 16 ? 'BOTTOM' : `INNER_${n}`;
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const drillPads = [];
  const boardRawLines = [];

  // 1. Parse libraries -> packages
  const pkgMap = new Map(); // "lib|pkg" -> { smds, pads, wires }
  const libsEl = xmlChild(brdEl, 'libraries');
  for (const lib of xmlChildren(libsEl, 'library')) {
    const libName = lib.attrs.name || '';
    const pkgsEl = xmlChild(lib, 'packages');
    for (const pkg of xmlChildren(pkgsEl, 'package')) {
      const pkgName = pkg.attrs.name || '';
      const def = { smds: [], pads: [], wires: [] };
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
        });
      }
      for (const w of xmlChildren(pkg, 'wire')) {
        def.wires.push({
          x1: sexprNum(w.attrs.x1),
          y1: sexprNum(w.attrs.y1),
          x2: sexprNum(w.attrs.x2),
          y2: sexprNum(w.attrs.y2),
          width: sexprNum(w.attrs.width, 0.12),
          layer: parseInt(w.attrs.layer || '21', 10),
        });
      }
      pkgMap.set(`${libName}|${pkgName}`, def);
    }
  }

  // 2. Plain board outline (layer 20) and silkscreen (21/22/25/26)
  const plainEl = xmlChild(brdEl, 'plain');
  for (const w of xmlChildren(plainEl, 'wire')) {
    const lyr = parseInt(w.attrs.layer || '20', 10);
    const x1 = roundNum(sexprNum(w.attrs.x1)), y1 = roundNum(sexprNum(w.attrs.y1));
    const x2 = roundNum(sexprNum(w.attrs.x2)), y2 = roundNum(sexprNum(w.attrs.y2));
    if (lyr === 20) {
      boardRawLines.push([x1, y1, x2, y2]);
    } else if (lyr === 21 || lyr === 25) {
      silkTop.lines.push([x1, y1, x2, y2, roundNum(sexprNum(w.attrs.width, 0.12)), 0]);
    } else if (lyr === 22 || lyr === 26) {
      silkBot.lines.push([x1, y1, x2, y2, roundNum(sexprNum(w.attrs.width, 0.12)), 0]);
    }
  }

  // 3. Signals -> contactref map, copper wires, vias, polygons
  const contactNetMap = new Map(); // "element|pad" -> netName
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
        getCopperBucket(lyr).lines.push([
          roundNum(sexprNum(w.attrs.x1)),
          roundNum(sexprNum(w.attrs.y1)),
          roundNum(sexprNum(w.attrs.x2)),
          roundNum(sexprNum(w.attrs.y2)),
          roundNum(sexprNum(w.attrs.width, 0.25)),
          netIdx,
        ]);
      }
    }
    for (const v of xmlChildren(sig, 'via')) {
      const vx = roundNum(sexprNum(v.attrs.x)), vy = roundNum(sexprNum(v.attrs.y));
      const drill = roundNum(Math.abs(sexprNum(v.attrs.drill, 0.3)));
      const diam = roundNum(Math.abs(sexprNum(v.attrs.diameter, 0)) || drill * 1.8);
      getCopperBucket(1).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 0]);
      getCopperBucket(16).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 0]);
      if (drill > 0) drillPads.push([vx, vy, 0, drill, drill, 0, netIdx, 0]);
    }
    for (const pg of xmlChildren(sig, 'polygon')) {
      const lyr = parseInt(pg.attrs.layer || '1', 10);
      if (lyr < 1 || lyr > 16) continue;
      const pts = xmlChildren(pg, 'vertex').map((vx) => [roundNum(sexprNum(vx.attrs.x)), roundNum(sexprNum(vx.attrs.y))]);
      if (pts.length >= 3) getCopperBucket(lyr).polys.push([pts, netIdx]);
    }
  }

  // 4. Elements (placed components)
  const components = [];
  const odbBom = Object.create(null);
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
    const silkBucket = side === 'bot' ? silkBot : silkTop;

    if (def) {
      for (const w of def.wires) {
        const [x1, y1] = xformEaglePt(w.x1, w.y1, ex, ey, angle, mirrored);
        const [x2, y2] = xformEaglePt(w.x2, w.y2, ex, ey, angle, mirrored);
        expandComp(x1, y1); expandComp(x2, y2);
        silkBucket.lines.push([x1, y1, x2, y2, roundNum(w.width || 0.12), 0]);
      }
      for (const smd of def.smds) {
        const [wx, wy] = xformEaglePt(smd.x, smd.y, ex, ey, angle, mirrored);
        const netName = contactNetMap.get(`${refdes}|${smd.name}`) || '';
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        pinsOut.push({ pin: smd.name, x: wx, y: wy, net: netName });
        if (netName && !compNets.includes(netName)) compNets.push(netName);
        const effLyr = mirrored ? (smd.layer === 1 ? 16 : 1) : smd.layer;
        const st = smd.roundness >= 90 ? 0 : smd.roundness > 0 ? 2 : 1;
        const padCwRot = roundNum((-(angle + smd.rot) % 360 + 360) % 360, 1);
        getCopperBucket(effLyr).pads.push([wx, wy, st, roundNum(smd.dx), roundNum(smd.dy), padCwRot, netIdx, 0]);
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
        const padCwRot = roundNum((-(angle + pad.rot) % 360 + 360) % 360, 1);
        getCopperBucket(1).pads.push([wx, wy, st, pw, ph, padCwRot, netIdx, 0]);
        getCopperBucket(16).pads.push([wx, wy, st, pw, ph, padCwRot, netIdx, 0]);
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
    components.push({
      refdes,
      side,
      x: roundNum(ex),
      y: roundNum(ey),
      rot: roundNum((-angle % 360 + 360) % 360, 1),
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

  return finalizeNativePcb(
    fileName,
    'eagle_board',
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

// ── Adapter 5: EasyEDA Schematic (.esch — Standard JSON & Pro JSON-lines) ───

function parseEasyEdaSchText(text, fileName) {
  const trimmed = String(text || '').replace(/^\uFEFF/, '').trim();
  const EASY_TO_MM = 0.254; // EasyEDA 10-mil unit = 0.254 mm

  const drawPolys = [];
  const drawTexts = [];
  const rawHotspots = [];
  const wireSegs = [];
  const labels = [];
  const pins = [];
  const schParts = Object.create(null);

  if (trimmed.startsWith('[')) {
    // EasyEDA Pro JSON-lines (.esch)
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
      schParts[comp.ref] = { value: comp.val, package: comp.pkg, mpn: a.MPN || '', desc: a.Description || '', library: 'EasyEDA', cell: comp.pkg, edif_pins: [] };
    }
    for (const rp of rawPinsPro) {
      const comp = compById.get(rp.parentId);
      if (!comp || !comp.ref || isUnsafeKey(comp.ref)) continue;
      pins.push({ ref: comp.ref, pin: rp.pinNum || '1', port: rp.pinName || '', x: rp.x, y: rp.y, bx: comp.x, by: comp.y, net: '' });
      drawPolys.push({ pts: [[rp.x, rp.y], [comp.x, comp.y]], closed: false, filled: false, color: '#1E293B', width: 0.2 });
    }
  } else {
    // EasyEDA Standard JSON (.esch / .json)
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
        const ds = typeof sObj.dataStr === 'string' ? JSON.parse(sObj.dataStr) : (sObj.dataStr || sObj);
        if (ds && Array.isArray(ds.shape)) {
          shapeLists.push({ title: sObj.title || `Sheet ${i + 1}`, shapes: ds.shape });
        }
      }
    }
    const shapes = shapeLists.length ? shapeLists[0].shapes : [];

    for (const raw of shapes) {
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

  const { wireNetNames, pinNetNames } = solveSchematicConnectivity(wireSegs, labels, pins, 0.35);
  const rawWires = new Map();
  for (let i = 0; i < wireSegs.length; i++) {
    const net = wireNetNames[i];
    if (!net) continue;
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

  return buildVectorSchematicResult(
    fileName,
    [{ title: fileName.replace(/\.[^.]+$/, ''), drawPolys, drawTexts, rawHotspots, rawWires, rawPins: pins }],
    schParts,
    schNetPins
  );
}

// ── Adapter 6: EasyEDA PCB (.epcb — Standard JSON & Pro JSON-lines) ─────────

function parseEasyEdaPcbText(text, fileName) {
  const trimmed = String(text || '').replace(/^\uFEFF/, '').trim();
  const EASY_TO_MM = 0.254;

  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const getCopperBucket = (layerId) => {
    const n = parseInt(layerId, 10);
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
        const vx = roundNum(sexprNum(rec[4]) * EASY_TO_MM), vy = roundNum(sexprNum(rec[5]) * EASY_TO_MM);
        const drill = roundNum(sexprNum(rec[6], 1.2) * EASY_TO_MM);
        const diam = roundNum(sexprNum(rec[7], 2.4) * EASY_TO_MM);
        getCopperBucket(1).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 0]);
        getCopperBucket(2).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 0]);
        if (drill > 0) drillPads.push([vx, vy, 0, drill, drill, 0, netIdx, 0]);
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
        const vx = roundNum(sexprNum(vp[1]) * EASY_TO_MM), vy = roundNum(-sexprNum(vp[2]) * EASY_TO_MM);
        const diam = roundNum(Math.abs(sexprNum(vp[3], 2.4)) * EASY_TO_MM);
        const netName = String(vp[4] || '').trim();
        const drill = roundNum(Math.abs(sexprNum(vp[5], 0.6)) * 2 * EASY_TO_MM);
        const netIdx = netName ? netReg.getOrAdd(netName) : 0;
        getCopperBucket(1).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 0]);
        getCopperBucket(2).pads.push([vx, vy, 0, diam, diam, 0, netIdx, 0]);
        if (drill > 0) drillPads.push([vx, vy, 0, drill, drill, 0, netIdx, 0]);
      } else if (raw.startsWith('LIB~')) {
        const chunks = raw.split('#@$');
        const hdr = (chunks[0] || '').split('~');
        const cx = roundNum(sexprNum(hdr[1]) * EASY_TO_MM);
        const cy = roundNum(-sexprNum(hdr[2]) * EASY_TO_MM);
        const attrRaw = hdr[3] || '';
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
          refdes, side, x: cx, y: cy, rot: 0, pkg, part: value,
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

function parseSpecctraDsnText(text, fileName) {
  const cleaned = stripSpecctraComments(String(text || '').replace(/^\uFEFF/, ''));
  const tree = parseKicadSexprTree(cleaned);
  if (!Array.isArray(tree) || String(tree[0]).toLowerCase() !== 'pcb') {
    throw new Error(`Invalid Specctra DSN "${fileName}": expected (pcb ...) root.`);
  }

  // Resolution scaling to mm
  let scale = 0.001; // default um 1
  const resN = sexprChild(tree, 'resolution');
  if (resN && resN.length >= 3) {
    const unit = String(resN[1] || 'um').toLowerCase();
    const divisor = Math.max(1e-9, sexprNum(resN[2], 1));
    const unitMm = unit === 'mm' ? 1.0 : unit === 'um' ? 0.001 : unit === 'mil' ? 0.0254 : unit === 'inch' ? 25.4 : 0.001;
    scale = unitMm / divisor;
  }

  const netReg = createNetRegistry();
  const routeLayers = new Map();
  const getCopperBucket = (name) => {
    const key = String(name || 'F.Cu');
    if (!routeLayers.has(key)) routeLayers.set(key, { pads: [], lines: [], arcs: [], polys: [] });
    return routeLayers.get(key);
  };
  const silkTop = { name: 'SILKSCREEN_TOP', lines: [], arcs: [], polys: [] };
  const silkBot = { name: 'SILKSCREEN_BOTTOM', lines: [], arcs: [], polys: [] };
  const drillPads = [];
  const boardRawLines = [];
  const boardPolys = [];

  // 1. Structure -> layers & boundary
  const structN = sexprChild(tree, 'structure');
  const layerOrder = [];
  if (structN) {
    for (const lyr of sexprChildren(structN, 'layer')) {
      const lname = String(lyr[1] || '');
      if (lname) {
        layerOrder.push(lname);
        getCopperBucket(lname);
      }
    }
    for (const bnd of sexprChildren(structN, 'boundary')) {
      for (const pth of sexprChildren(bnd, 'path')) {
        // (path pcb 0 x1 y1 x2 y2 ...)
        const pts = [];
        for (let i = 3; i + 1 < pth.length; i += 2) {
          pts.push([roundNum(sexprNum(pth[i]) * scale), roundNum(sexprNum(pth[i + 1]) * scale)]);
        }
        if (pts.length >= 3) boardPolys.push(pts);
      }
      for (const rc of sexprChildren(bnd, 'rect')) {
        // (rect pcb x1 y1 x2 y2)
        const x1 = roundNum(sexprNum(rc[2]) * scale), y1 = roundNum(sexprNum(rc[3]) * scale);
        const x2 = roundNum(sexprNum(rc[4]) * scale), y2 = roundNum(sexprNum(rc[5]) * scale);
        boardPolys.push([[x1, y1], [x2, y1], [x2, y2], [x1, y2]]);
      }
    }
  }
  const topLayer = layerOrder[0] || 'F.Cu';
  const botLayer = layerOrder.length >= 2 ? layerOrder[layerOrder.length - 1] : topLayer;

  // 2. Library -> padstacks & images
  const padstacks = new Map();
  const images = new Map();
  const libN = sexprChild(tree, 'library');
  if (libN) {
    for (const ps of sexprChildren(libN, 'padstack')) {
      const psName = String(ps[1] || '');
      const shapes = [];
      for (const sh of sexprChildren(ps, 'shape')) {
        const geom = sh[1];
        if (!Array.isArray(geom)) continue;
        const gType = String(geom[0] || '').toLowerCase();
        const gLyr = String(geom[1] || topLayer);
        if (gType === 'circle') {
          const d = Math.abs(sexprNum(geom[2], 0)) * scale;
          shapes.push({ layer: gLyr, st: 0, w: d, h: d });
        } else if (gType === 'rect') {
          const w = Math.abs(sexprNum(geom[4]) - sexprNum(geom[2])) * scale;
          const h = Math.abs(sexprNum(geom[5]) - sexprNum(geom[3])) * scale;
          shapes.push({ layer: gLyr, st: 1, w: w || 0.8, h: h || 0.8 });
        } else if (gType === 'path') {
          const w = Math.abs(sexprNum(geom[2], 0)) * scale || 0.8;
          shapes.push({ layer: gLyr, st: 2, w, h: w });
        }
      }
      padstacks.set(psName, shapes);
    }
    for (const img of sexprChildren(libN, 'image')) {
      const imgName = String(img[1] || '');
      const def = { outlines: [], pins: [] };
      for (const ol of sexprChildren(img, 'outline')) {
        const pth = sexprChild(ol, 'path');
        if (pth) {
          const pts = [];
          for (let i = 3; i + 1 < pth.length; i += 2) {
            pts.push([sexprNum(pth[i]) * scale, sexprNum(pth[i + 1]) * scale]);
          }
          if (pts.length >= 2) def.outlines.push(pts);
        }
      }
      for (const pn of sexprChildren(img, 'pin')) {
        // (pin padstackName [rotate deg] pinId x y)
        let idx = 2;
        if (Array.isArray(pn[idx]) && pn[idx][0] === 'rotate') idx++;
        const psName = String(pn[1] || '');
        const pinId = String(pn[idx] || '');
        const px = sexprNum(pn[idx + 1]) * scale;
        const py = sexprNum(pn[idx + 2]) * scale;
        def.pins.push({ psName, pinId, x: px, y: py });
      }
      images.set(imgName, def);
    }
  }

  // 3. Network -> net-pin map
  const compPinNet = new Map();
  const netN = sexprChild(tree, 'network');
  if (netN) {
    for (const n of sexprChildren(netN, 'net')) {
      const netName = String(n[1] || '').trim();
      if (!netName) continue;
      netReg.getOrAdd(netName);
      const pinsN = sexprChild(n, 'pins');
      if (pinsN) {
        for (let i = 1; i < pinsN.length; i++) {
          const tok = String(pinsN[i] || '');
          const dash = tok.lastIndexOf('-');
          if (dash > 0) {
            compPinNet.set(`${tok.slice(0, dash)}\0${tok.slice(dash + 1)}`, netName);
          }
        }
      }
    }
  }

  // 4. Placement -> components & pads
  const components = [];
  const odbBom = Object.create(null);
  const placeN = sexprChild(tree, 'placement');
  if (placeN) {
    for (const comp of sexprChildren(placeN, 'component')) {
      const imgName = String(comp[1] || '');
      const imgDef = images.get(imgName);
      for (const pl of sexprChildren(comp, 'place')) {
        const refdes = String(pl[1] || '').trim();
        if (!refdes || isUnsafeKey(refdes)) continue;
        const cx = sexprNum(pl[2]) * scale;
        const cy = sexprNum(pl[3]) * scale;
        const sideRaw = String(pl[4] || 'front').toLowerCase();
        const side = sideRaw === 'back' || sideRaw === 'bottom' ? 'bot' : 'top';
        const rot = sexprNum(pl[5], 0);
        const mirrored = side === 'bot';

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
          for (const pn of imgDef.pins) {
            const [wx, wy] = xformEaglePt(pn.x, pn.y, cx, cy, rot, mirrored);
            const netName = compPinNet.get(`${refdes}\0${pn.pinId}`) || '';
            const netIdx = netName ? netReg.getOrAdd(netName) : 0;
            pinsOut.push({ pin: pn.pinId, x: wx, y: wy, net: netName });
            if (netName && !compNets.includes(netName)) compNets.push(netName);
            const psShapes = padstacks.get(pn.psName) || [{ layer: side === 'bot' ? botLayer : topLayer, st: 0, w: 0.8, h: 0.8 }];
            const padCwRot = roundNum((-rot % 360 + 360) % 360, 1);
            for (const sh of psShapes) {
              getCopperBucket(sh.layer).pads.push([wx, wy, sh.st, roundNum(sh.w), roundNum(sh.h), padCwRot, netIdx, 0]);
              const r = Math.max(sh.w, sh.h) * 0.5;
              expandComp(wx - r, wy - r); expandComp(wx + r, wy + r);
            }
            if (psShapes.length >= 2) {
              const drill = roundNum(Math.min(psShapes[0].w, psShapes[0].h) * 0.5);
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
          pkg: imgName, part: '', bbox: [roundNum(cMinX), roundNum(cMinY), roundNum(cMaxX), roundNum(cMaxY)],
          poly, pins: pinsOut, nets: compNets,
        });
        odbBom[refdes] = {
          mpn: '', mfg: '', value: '', tolerance: '', voltage: '', dielectric: '', package: imgName,
          desc: '', status: 'POPULATED', block: '', library: '', cell: imgName,
          dxdb_lib: '', in_bom: false, in_odb: true, pin_count: pinsOut.length,
        };
      }
    }
  }

  // 5. Wiring -> routed copper tracks & vias
  const wiringN = sexprChild(tree, 'wiring');
  if (wiringN) {
    for (const wire of sexprChildren(wiringN, 'wire')) {
      const pth = sexprChild(wire, 'path');
      const netNode = sexprChild(wire, 'net');
      if (!pth) continue;
      const lyr = String(pth[1] || topLayer);
      const w = roundNum(Math.abs(sexprNum(pth[2], 0)) * scale || 0.25);
      const netName = netNode ? String(netNode[1] || '').trim() : '';
      const netIdx = netName ? netReg.getOrAdd(netName) : 0;
      const b = getCopperBucket(lyr);
      for (let i = 3; i + 3 < pth.length; i += 2) {
        b.lines.push([
          roundNum(sexprNum(pth[i]) * scale),
          roundNum(sexprNum(pth[i + 1]) * scale),
          roundNum(sexprNum(pth[i + 2]) * scale),
          roundNum(sexprNum(pth[i + 3]) * scale),
          w,
          netIdx,
        ]);
      }
    }
    for (const via of sexprChildren(wiringN, 'via')) {
      const psName = String(via[1] || '');
      const vx = roundNum(sexprNum(via[2]) * scale);
      const vy = roundNum(sexprNum(via[3]) * scale);
      const netNode = sexprChild(via, 'net');
      const netName = netNode ? String(netNode[1] || '').trim() : '';
      const netIdx = netName ? netReg.getOrAdd(netName) : 0;
      const psShapes = padstacks.get(psName) || [{ layer: topLayer, st: 0, w: 0.6, h: 0.6 }, { layer: botLayer, st: 0, w: 0.6, h: 0.6 }];
      for (const sh of psShapes) {
        getCopperBucket(sh.layer).pads.push([vx, vy, sh.st, roundNum(sh.w), roundNum(sh.h), 0, netIdx, 0]);
      }
      const drill = roundNum((psShapes[0]?.w || 0.6) * 0.5);
      if (drill > 0) drillPads.push([vx, vy, 0, drill, drill, 0, netIdx, 0]);
    }
  }

  return finalizeNativePcb(
    fileName,
    'specctra_dsn',
    routeLayers,
    { silkTop, silkBot },
    drillPads,
    boardRawLines,
    boardPolys,
    netReg,
    components,
    odbBom
  );
}

// Register all 6 open EDA native CAD adapters in the modular registry
registerNativeCadParser('kicad-sch', {
  role: 'sch',
  label: 'KiCad Schematic',
  extensions: ['.kicad_sch'],
  parseText: parseKicadSchText,
});
registerNativeCadParser('kicad-pcb', {
  role: 'pcb',
  label: 'KiCad PCB',
  extensions: ['.kicad_pcb'],
  parseText: parseKicadPcbText,
});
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
registerNativeCadParser('easyeda-sch', {
  role: 'sch',
  label: 'EasyEDA Schematic',
  extensions: ['.esch'],
  parseText: parseEasyEdaSchText,
});
registerNativeCadParser('easyeda-pcb', {
  role: 'pcb',
  label: 'EasyEDA PCB',
  extensions: ['.epcb'],
  parseText: parseEasyEdaPcbText,
});
registerNativeCadParser('specctra-dsn', {
  role: 'pcb',
  label: 'Specctra DSN',
  extensions: ['.dsn'],
  parseText: parseSpecctraDsnText,
});

async function parseNativeCadWithWorker(file, expectedRole = null) {
  if (!file) return null;
  const worker = createProcessorWorkerClient();
  if (worker) {
    try {
      const buf = await file.arrayBuffer();
      return await worker.call('parseNativeCad', { buffer: buf, name: file.name, expectedRole }, [buf]);
    } catch (err) {
      if (isUnsupportedBinaryCadError(err) || isResourceLimitError(err) || /Unsupported proprietary binary CAD/i.test(err?.message || '')) {
        throw err;
      }
      // Fallback to main thread on worker infrastructure errors
    } finally {
      worker.terminate();
    }
  }
  return await parseNativeCadFile(file, { expectedRole });
}

// ─────────────────────────────────────────────────────────────────────────────
// 7. Full Offline Dataset Pipeline
// ─────────────────────────────────────────────────────────────────────────────

function mergeBomEntry(existing, incoming) {
  if (!existing) {
    return { ...incoming, status: incoming.status || 'POPULATED' };
  }
  const merged = { ...existing };
  const stringFields = [
    'mpn', 'mfg', 'value', 'tolerance', 'voltage', 'dielectric',
    'package', 'desc', 'block', 'library', 'cell', 'dxdb_lib',
    'keywords', 'view',
  ];
  for (const key of stringFields) {
    const nextVal = incoming[key];
    if (typeof nextVal === 'string' && nextVal.trim() !== '') {
      merged[key] = nextVal;
    }
  }
  merged.in_bom = Boolean(existing.in_bom || incoming.in_bom);
  if ('in_edif' in existing || 'in_edif' in incoming) {
    merged.in_edif = Boolean(existing.in_edif || incoming.in_edif);
  }
  if ('in_ccz' in existing || 'in_ccz' in incoming) {
    merged.in_ccz = Boolean(existing.in_ccz || incoming.in_ccz);
  }
  const existingPins = Number(existing.pin_count) || 0;
  const incomingPins = Number(incoming.pin_count) || 0;
  merged.pin_count = Math.max(existingPins, incomingPins);
  if (existing.status === 'DNP' || incoming.status === 'DNP') {
    merged.status = 'DNP';
  } else {
    merged.status = incoming.status || existing.status || 'POPULATED';
  }
  if ((!merged.edif_pins || !merged.edif_pins.length) && Array.isArray(incoming.edif_pins) && incoming.edif_pins.length) {
    merged.edif_pins = incoming.edif_pins;
  }
  return merged;
}

function mergeBomMap(targetBom, incomingBom) {
  if (!incomingBom) return;
  for (const [ref, entry] of Object.entries(incomingBom)) {
    if (isUnsafeKey(ref) || !entry) continue;
    const existing = Object.prototype.hasOwnProperty.call(targetBom, ref) ? targetBom[ref] : null;
    targetBom[ref] = mergeBomEntry(existing, entry);
  }
}

function mergePartMetaIntoBom(bom, partsMap, originFlag = 'in_edif') {
  for (const [ref, epart] of Object.entries(partsMap || {})) {
    if (isUnsafeKey(ref)) continue;
    if (!Object.prototype.hasOwnProperty.call(bom, ref)) {
      bom[ref] = {
        mpn: epart.mpn || '',
        mfg: '',
        value: epart.value || '',
        tolerance: epart.tolerance || '',
        voltage: epart.voltage || '',
        dielectric: '',
        package: epart.package || '',
        desc: epart.desc || '',
        status: 'POPULATED',
        block: '',
        library: epart.library || '',
        cell: epart.cell || '',
        in_bom: false,
        [originFlag]: true,
        pin_count: (epart.edif_pins || []).length,
      };
    }
    const entry = bom[ref];
    if (epart.view) entry.view = epart.view;
    if (epart.dxdb_lib && !entry.dxdb_lib) entry.dxdb_lib = epart.dxdb_lib;
    if (epart.mpn && !entry.mpn) entry.mpn = epart.mpn;
    if (epart.value && !entry.value) entry.value = epart.value;
    if (epart.tolerance && !entry.tolerance) entry.tolerance = epart.tolerance;
    if (epart.voltage && !entry.voltage) entry.voltage = epart.voltage;
    if (epart.package && !entry.package) entry.package = epart.package;
    if (epart.desc && !entry.desc) entry.desc = epart.desc;
    const kw = [epart.keywords || '', entry.dielectric || '', entry.package || '']
      .map((x) => String(x || '').trim())
      .filter(Boolean);
    if (kw.length) entry.keywords = Array.from(new Set(kw)).join(', ');
    if (epart.edif_pins && epart.edif_pins.length) entry.edif_pins = epart.edif_pins;
    if (!entry.library && epart.library) entry.library = epart.library;
    if (!entry.cell && epart.cell) entry.cell = epart.cell;
  }
}

function synthesizeNetPinsFromPcb(pcb) {
  const out = Object.create(null);
  const byNet = new Map();
  for (const c of pcb?.components || []) {
    for (const pn of c.pins || []) {
      const net = (pn.net || '').trim();
      if (!net || net === '$NONE$' || isUnsafeKey(net)) continue;
      if (!byNet.has(net)) byNet.set(net, new Set());
      byNet.get(net).add(pn.pin ? `${c.refdes}.${pn.pin}` : c.refdes);
    }
  }
  for (const [net, set] of byNet.entries()) {
    out[net] = Array.from(set).sort();
  }
  return out;
}

function emptyPcbStub(netsList = []) {
  const uniq = Array.from(new Set(['$NONE$', ...netsList.filter((n) => n && n !== '$NONE$')]));
  return {
    source: '',
    step: '',
    bbox: [0, 0, 0, 0],
    top_copper: '',
    bot_copper: '',
    profile: [],
    nets: uniq,
    layers: [],
    components: [],
  };
}

function emptySchematicStub() {
  return {
    source: '',
    pages: [],
    comp_pages: {},
    net_pages: {},
    pin_pages: {},
  };
}

async function parseNetlistWithWorker(netlistFile) {
  if (!netlistFile) return null;
  if (netlistFile.isNetlistBundle) {
    return await parseNetlistFile(netlistFile);
  }
  const worker = createProcessorWorkerClient();
  if (worker) {
    try {
      const buf = await netlistFile.arrayBuffer();
      return await worker.call('parseNetlist', { buffer: buf, name: netlistFile.name }, [buf]);
    } catch (_) {
      // Fallback to main thread
    } finally {
      worker.terminate();
    }
  }
  return await parseNetlistFile(netlistFile);
}

async function parse3dWithWorker(model3dFile, model3dLibFile) {
  if (!model3dFile) return null;
  const worker = createProcessorWorkerClient();
  if (worker) {
    try {
      const buf = await model3dFile.arrayBuffer();
      const transfer = [buf];
      const payload = { buffer: buf, name: model3dFile.name };
      if (model3dLibFile) {
        const libBuf = await model3dLibFile.arrayBuffer();
        payload.libBuffer = libBuf;
        payload.libName = model3dLibFile.name;
        transfer.push(libBuf);
      }
      return await worker.call('parse3d', payload, transfer);
    } catch (_) {
      // Fallback to main thread
    } finally {
      worker.terminate();
    }
  }
  return await parse3dModelFile(model3dFile, model3dLibFile || null);
}

async function processDesignFilesOffline(files, onProgress) {
  const report = (msg) => {
    if (typeof onProgress === 'function') onProgress(msg);
  };

  const hasSchCcz = Boolean(files && files.schCcz);
  const hasPcbCcz = Boolean(files && files.pcbCcz);
  const isVisecadMode = hasSchCcz || hasPcbCcz;

  if (isVisecadMode) {
    let pcb = null;
    const bom = {};
    let edifParts = {};
    let edifNetPins = {};
    const hasModel3d = Boolean(files && files.model3d);

    const stageLabels = [];
    if (hasPcbCcz) stageLabels.push('VisECAD PCB');
    if (files.netlist) stageLabels.push('Netlist');
    if (files.bom) stageLabels.push('BOM');
    if (hasModel3d) stageLabels.push('3D model');
    if (stageLabels.length) {
      report(
        stageLabels.length > 1
          ? `Parsing ${stageLabels.join(' + ')} in parallel...`
          : `Parsing ${stageLabels[0]}...`
      );
    }

    // Dispatch worker-backed stages first so postMessage starts before main-thread DOMParser work.
    const [parsedEdif, parsedModel3d, parsedPcb, xlsxBom] = await Promise.all([
      parseNetlistWithWorker(files.netlist),
      parse3dWithWorker(files.model3d, files.model3dLib || null),
      hasPcbCcz ? parsePcbCczFile(files.pcbCcz, stageLabels.length > 1 ? null : report) : Promise.resolve(null),
      files.bom ? parseBomFile(files.bom) : Promise.resolve(null),
    ]);

    if (parsedPcb) {
      pcb = parsedPcb.pcb;
      Object.assign(bom, parsedPcb.cczBom);
    }

    if (parsedEdif) {
      edifParts = parsedEdif.edifParts || {};
      edifNetPins = parsedEdif.edifNetPins || {};
    }

    if (xlsxBom) {
      mergeBomMap(bom, xlsxBom);
    }

    let schematic = emptySchematicStub();
    let pageBlobs = [];

    if (hasSchCcz) {
      const validComps = pcb ? new Set(pcb.components.map((c) => c.refdes)) : new Set();
      const validNets = pcb ? new Set(pcb.nets.filter((n) => n && n !== '$NONE$')) : new Set();
      const compPinsMap = new Map();
      if (pcb) {
        for (const c of pcb.components) {
          compPinsMap.set(
            c.refdes,
            (c.pins || []).map((p) => ({ pin: String(p.pin), port: '', net: p.net || '' }))
          );
        }
      }
      const schematicRes = await processSchematicCcz(files.schCcz, validComps, validNets, compPinsMap, report);
      pageBlobs = schematicRes.pageBlobs || [];
      mergePartMetaIntoBom(bom, { ...(schematicRes.schParts || {}), ...edifParts }, 'in_ccz');
      if (!Object.keys(edifNetPins).length && schematicRes.schNetPins) {
        edifNetPins = schematicRes.schNetPins;
      }
      schematic = {
        source: schematicRes.source,
        pages: schematicRes.pages,
        comp_pages: schematicRes.comp_pages,
        net_pages: schematicRes.net_pages,
        pin_pages: schematicRes.pin_pages || {},
      };
      if (schematicRes.pdfRuntime) {
        Object.defineProperty(schematic, '_pdfRuntime', {
          value: schematicRes.pdfRuntime,
          enumerable: false,
          configurable: true,
        });
      }
      if (!pcb) {
        pcb = emptyPcbStub([...Object.keys(edifNetPins), ...Object.keys(schematic.net_pages || {})]);
      }
    } else {
      mergePartMetaIntoBom(bom, edifParts, 'in_ccz');
      if (!Object.keys(edifNetPins).length) {
        edifNetPins = synthesizeNetPinsFromPcb(pcb);
      }
    }

    const designId = inferDesignId(
      hasSchCcz ? files.schCcz.name : '',
      files.netlist ? files.netlist.name : '',
      files.bom ? files.bom.name : '',
      hasPcbCcz ? files.pcbCcz.name : ''
    );
    const model3d = parsedModel3d || null;
    if (model3d && pcb) {
      align3dModelWithPcb(model3d, pcb);
    }
    const dataset = {
      design_id: designId,
      view_scope: hasSchCcz && hasPcbCcz ? 'split' : hasSchCcz ? 'sch' : 'pcb',
      sources: {
        schematic_ccz: hasSchCcz ? files.schCcz.name : '',
        pcb_ccz: hasPcbCcz ? files.pcbCcz.name : '',
        bom_xlsx: files.bom ? files.bom.name : '',
        edif: files.netlist ? files.netlist.name : '',
        model3d: hasModel3d ? files.model3d.name : '',
      },
      pcb,
      schematic,
      bom,
      edif_nets: edifNetPins,
      model3d,
    };

    report(`Finalizing ${dataset.view_scope === 'split' ? 'cross-probe' : dataset.view_scope.toUpperCase() + '-only'} dataset...`);
    const derivedMeta = await saveProcessedToDerived(dataset, pageBlobs);
    dataset._derived = derivedMeta;
    return dataset;
  }

  // Generic / Original workflow (supports Native Open EDA, Full 4-file, SCH-only, PCB-only, 3D-only, or mixed-mode)
  const hasSchInput = Boolean(files && files.sch);
  const hasOdb = Boolean(files && files.odb);
  const hasNetlist = Boolean(files && files.netlist);
  const hasModel3d = Boolean(files && files.model3d);
  if (!hasSchInput && !hasOdb && !hasModel3d) {
    throw new Error('Select at least a Schematic (.ccz / .kicad_sch / .sch / .esch / .pdf), PCB / Fabrication output file, or 3D model file to process.');
  }

  // Sniff native CAD formats upfront so binary proprietary files are rejected cleanly
  const schSniff = hasSchInput ? await sniffNativeCadFormat(files.sch) : null;
  if (schSniff && schSniff.kind === 'unsupported-binary') {
    throw createUnsupportedBinaryCadError(schSniff.message);
  }
  const pcbSniff = hasOdb && !files.odb.isGerberSet ? await sniffNativeCadFormat(files.odb) : null;
  if (pcbSniff && pcbSniff.kind === 'unsupported-binary') {
    throw createUnsupportedBinaryCadError(pcbSniff.message);
  }
  const isNativeSch = Boolean(schSniff && schSniff.kind === 'native' && schSniff.role === 'sch');
  const isNativePcb = Boolean(pcbSniff && pcbSniff.kind === 'native' && pcbSniff.role === 'pcb');
  const hasSchPdf = hasSchInput && !isNativeSch;
  if (hasSchPdf && !hasOdb && !hasNetlist) {
    throw new Error(
      'Standalone schematic PDF cannot be processed without a verified connectivity source. ' +
      'Add a supported Netlist (EDIF, KiCad, OrCAD PCB II, Allegro, CADSTAR, PADS, IPC-D-356) ' +
      'or Fabrication file (ODB++, IPC-2581, GenCAD).'
    );
  }

  let pcb = null;
  const bom = {};
  let edifParts = {};
  let edifNetPins = {};
  let model3d = null;

  // Parse PCB/Fabrication, Native Schematic (if any), Netlist, BOM, and 3D model in parallel
  const parseTasks = [];
  const stageLabels = [];
  if (hasOdb) stageLabels.push(isNativePcb ? pcbSniff.label : 'Fabrication output');
  if (isNativeSch) stageLabels.push(schSniff.label);
  if (files.netlist) stageLabels.push('Netlist');
  if (files.bom) stageLabels.push('BOM');
  if (hasModel3d) stageLabels.push('3D model');
  if (stageLabels.length) {
    report(`Parsing ${stageLabels.join(' + ')} in parallel...`);
  }

  const runOdb = async () => {
    if (!hasOdb) return null;
    if (isNativePcb) {
      return await parseNativeCadWithWorker(files.odb, 'pcb');
    }
    if (files.odb.isGerberSet) {
      return await parseGerberFile(files.odb);
    }
    const worker = createProcessorWorkerClient();
    if (worker) {
      try {
        const buf = await files.odb.arrayBuffer();
        const res = await worker.call('parseFab', { buffer: buf, name: files.odb.name }, [buf]);
        return res;
      } catch (err) {
        if (isUnsupportedBinaryCadError(err) || isResourceLimitError(err)) throw err;
        // Fallback to main thread
      } finally {
        worker.terminate();
      }
    }
    return await parseFabricationFile(files.odb);
  };

  const runNativeSch = async () => {
    if (!isNativeSch) return null;
    return await parseNativeCadWithWorker(files.sch, 'sch');
  };

  const runEdif = () => parseNetlistWithWorker(files.netlist);

  const runBom = async () => {
    if (!files.bom) return null;
    return await parseBomFile(files.bom);
  };

  const runModel3d = () => parse3dWithWorker(files.model3d, files.model3dLib || null);

  parseTasks.push(runOdb(), runEdif(), runBom(), runModel3d(), runNativeSch());
  const [parsedOdb, parsedEdif, xlsxBom, parsedModel3d, parsedNativeSch] = await Promise.all(parseTasks);
  model3d = parsedModel3d || null;

  if (parsedOdb) {
    pcb = parsedOdb.pcb;
    Object.assign(bom, parsedOdb.odbBom || {});
  }
  if (parsedEdif) {
    edifParts = parsedEdif.edifParts || {};
    edifNetPins = parsedEdif.edifNetPins || {};
  }
  // Enrich Gerber PCB with companion IPC-D-356 netlist (and bundled PnP) when provided in Netlist slot
  if (pcb && parsedEdif && parsedEdif.ipc356Pads && parsedEdif.ipc356Pads.length && (parsedOdb?._isGerber || pcb.nets.length <= 1 || !pcb.components.length)) {
    enrichGerberPcb(pcb, bom, parsedOdb?._pnpItems || [], parsedEdif.ipc356Pads, edifParts, edifNetPins);
  }
  if (xlsxBom) {
    mergeBomMap(bom, xlsxBom);
  }

  mergePartMetaIntoBom(bom, edifParts, 'in_edif');

  let schematic = emptySchematicStub();
  let pageBlobs = [];

  if (isNativeSch && parsedNativeSch) {
    await hydrateVectorSchematicRuntime(parsedNativeSch, report);
    mergePartMetaIntoBom(bom, parsedNativeSch.schParts || {}, 'in_native_cad');
    if (!Object.keys(edifNetPins).length && parsedNativeSch.schNetPins && Object.keys(parsedNativeSch.schNetPins).length) {
      edifNetPins = parsedNativeSch.schNetPins;
    }
    schematic = {
      source: parsedNativeSch.source,
      pages: parsedNativeSch.pages,
      comp_pages: parsedNativeSch.comp_pages,
      net_pages: parsedNativeSch.net_pages,
      pin_pages: parsedNativeSch.pin_pages || {},
    };
    if (parsedNativeSch.pdfRuntime) {
      Object.defineProperty(schematic, '_pdfRuntime', {
        value: parsedNativeSch.pdfRuntime,
        enumerable: false,
        configurable: true,
      });
    }
    if (!pcb) {
      pcb = emptyPcbStub(Array.from(new Set([...Object.keys(edifNetPins), ...Object.keys(schematic.net_pages || {})])));
    }
  } else if (hasSchPdf) {
    const validComps = new Set([
      ...(pcb ? pcb.components.map((c) => c.refdes) : []),
      ...(model3d && model3d.components ? model3d.components.map((c) => c.refdes) : []),
      ...Object.keys(edifParts),
      ...Object.keys(bom),
    ]);
    const validNets = new Set([
      ...(pcb ? pcb.nets.filter((n) => n && n !== '$NONE$') : []),
      ...Object.keys(edifNetPins).filter((n) => n && n !== '$NONE$'),
    ]);

    const compPinsMap = new Map();
    if (pcb) {
      for (const c of pcb.components) {
        const pm = new Map();
        for (const p of c.pins || []) {
          pm.set(String(p.pin), { pin: String(p.pin), port: '', net: p.net || '' });
        }
        const ep = Object.prototype.hasOwnProperty.call(edifParts, c.refdes) ? edifParts[c.refdes] : null;
        if (ep && ep.edif_pins) {
          for (const pn of ep.edif_pins) {
            const k = pn.pin || pn.port;
            if (!k) continue;
            if (pm.has(k)) {
              pm.get(k).port = pn.port || pm.get(k).port;
              if (!pm.get(k).net && pn.net) pm.get(k).net = pn.net;
            } else {
              pm.set(k, { pin: pn.pin || '', port: pn.port || '', net: pn.net || '' });
            }
          }
        }
        compPinsMap.set(c.refdes, Array.from(pm.values()));
      }
    }
    for (const [ref, ep] of Object.entries(edifParts)) {
      if (compPinsMap.has(ref) || !ep || !ep.edif_pins) continue;
      compPinsMap.set(
        ref,
        ep.edif_pins.map((pn) => ({ pin: pn.pin || '', port: pn.port || '', net: pn.net || '' }))
      );
    }

    const schematicRes = await processSchematicPdf(files.sch, validComps, validNets, compPinsMap, report);
    pageBlobs = schematicRes.pageBlobs || [];
    schematic = {
      source: schematicRes.source,
      pages: schematicRes.pages,
      comp_pages: schematicRes.comp_pages,
      net_pages: schematicRes.net_pages,
      pin_pages: schematicRes.pin_pages || {},
    };
    if (schematicRes.pdfRuntime) {
      Object.defineProperty(schematic, '_pdfRuntime', {
        value: schematicRes.pdfRuntime,
        enumerable: false,
        configurable: true,
      });
    }
    if (!pcb) {
      pcb = emptyPcbStub(Array.from(new Set([...validNets, ...Object.keys(schematic.net_pages || {})])));
    }
  } else {
    if (!pcb) {
      pcb = emptyPcbStub(Object.keys(edifNetPins || {}));
    }
    if (!Object.keys(edifNetPins).length && pcb) {
      edifNetPins = synthesizeNetPinsFromPcb(pcb);
    }
  }

  // If 3D model + IPC-D-356 netlist (with XY pad coordinates) but no PCB file, synthesize minimal PCB component coordinates for spatial alignment!
  if (model3d && (!pcb || !pcb.components?.length) && parsedEdif?.ipc356Pads?.length) {
    const byRef = new Map();
    for (const pad of parsedEdif.ipc356Pads) {
      if (!pad.refdes) continue;
      let g = byRef.get(pad.refdes);
      if (!g) {
        g = { refdes: pad.refdes, minx: pad.x, maxx: pad.x, miny: pad.y, maxy: pad.y, side: pad.side || 'top' };
        byRef.set(pad.refdes, g);
      } else {
        if (pad.x < g.minx) g.minx = pad.x; if (pad.x > g.maxx) g.maxx = pad.x;
        if (pad.y < g.miny) g.miny = pad.y; if (pad.y > g.maxy) g.maxy = pad.y;
      }
    }
    if (byRef.size > 0) {
      let bminx = Infinity, bminy = Infinity, bmaxx = -Infinity, bmaxy = -Infinity;
      const comps = [];
      for (const g of byRef.values()) {
        if (g.minx < bminx) bminx = g.minx; if (g.maxx > bmaxx) bmaxx = g.maxx;
        if (g.miny < bminy) bminy = g.miny; if (g.maxy > bmaxy) bmaxy = g.maxy;
        comps.push({
          refdes: g.refdes,
          x: (g.minx + g.maxx) * 0.5,
          y: (g.miny + g.maxy) * 0.5,
          bbox: [g.minx - 0.5, g.miny - 0.5, g.maxx + 0.5, g.maxy + 0.5],
          side: g.side,
        });
      }
      align3dModelWithPcb(model3d, { components: comps, bbox: [bminx, bminy, bmaxx, bmaxy] });
      model3d.spatialMapping.mode = model3d.hasNamedComponents ? 'native-refdes' : 'ipc356-xy-spatial';
    }
  } else if (model3d && pcb && pcb.components?.length) {
    align3dModelWithPcb(model3d, pcb);
  }

  const designId = inferDesignId(
    hasSchInput ? files.sch.name : '',
    files.netlist ? files.netlist.name : '',
    files.bom ? files.bom.name : '',
    hasOdb ? files.odb.name : '',
    hasModel3d ? files.model3d.name : ''
  );
  const viewScope = (hasSchInput && hasOdb) || (hasSchInput && hasModel3d) || (hasOdb && hasModel3d)
    ? 'split'
    : hasSchInput ? 'sch' : hasOdb ? 'pcb' : '3d';
  const dataset = {
    design_id: designId,
    view_scope: viewScope,
    sources: {
      schematic_pdf: hasSchPdf ? files.sch.name : '',
      schematic_native: isNativeSch ? files.sch.name : '',
      bom_xlsx: files.bom ? files.bom.name : '',
      edif: files.netlist ? files.netlist.name : '',
      odb_tgz: hasOdb ? files.odb.name : '',
      pcb_native: isNativePcb ? files.odb.name : '',
      model3d: hasModel3d ? files.model3d.name : '',
    },
    pcb,
    schematic,
    bom,
    edif_nets: edifNetPins,
    model3d,
  };

  report(`Finalizing ${dataset.view_scope === 'split' ? 'cross-probe' : dataset.view_scope.toUpperCase() + '-only'} dataset...`);
  const derivedMeta = await saveProcessedToDerived(dataset, pageBlobs);
  dataset._derived = derivedMeta;
  return dataset;
}

// ─────────────────────────────────────────────────────────────────────────────
// 7B. Universal 3D Model Parsers (GLB/glTF, STEP/STPZ, STL, PLY, VRML/WRL,
//     BREP, XAO, IDFv3 EMN/EMP, U3D, 3D-PDF) & Cross-Probe Spatial Alignment
// ─────────────────────────────────────────────────────────────────────────────

function m4Identity() {
  return new Float64Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
}

function m4Multiply(a, b) {
  // Column-major 4x4 matrix multiplication: out = a * b
  const out = new Float64Array(16);
  for (let c = 0; c < 4; c++) {
    const c4 = c * 4;
    const b0 = b[c4], b1 = b[c4 + 1], b2 = b[c4 + 2], b3 = b[c4 + 3];
    out[c4]     = a[0] * b0 + a[4] * b1 + a[8]  * b2 + a[12] * b3;
    out[c4 + 1] = a[1] * b0 + a[5] * b1 + a[9]  * b2 + a[13] * b3;
    out[c4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
    out[c4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
  }
  return out;
}

function m4FromTRS(t, q, s) {
  const tx = t ? t[0] : 0, ty = t ? t[1] : 0, tz = t ? t[2] : 0;
  const qx = q ? q[0] : 0, qy = q ? q[1] : 0, qz = q ? q[2] : 0, qw = q ? q[3] : 1;
  const sx = s ? s[0] : 1, sy = s ? s[1] : 1, sz = s ? s[2] : 1;
  const x2 = qx + qx, y2 = qy + qy, z2 = qz + qz;
  const xx = qx * x2, xy = qx * y2, xz = qx * z2;
  const yy = qy * y2, yz = qy * z2, zz = qz * z2;
  const wx = qw * x2, wy = qw * y2, wz = qw * z2;
  return new Float64Array([
    (1 - (yy + zz)) * sx, (xy + wz) * sx, (xz - wy) * sx, 0,
    (xy - wz) * sy, (1 - (xx + zz)) * sy, (yz + wx) * sy, 0,
    (xz + wy) * sz, (yz - wx) * sz, (1 - (xx + yy)) * sz, 0,
    tx, ty, tz, 1,
  ]);
}

function m4FromAxisAngle(ax, ay, az, angle) {
  const len = Math.hypot(ax, ay, az);
  if (len < 1e-12 || Math.abs(angle) < 1e-12) return m4Identity();
  const x = ax / len, y = ay / len, z = az / len;
  const c = Math.cos(angle), s = Math.sin(angle), t = 1 - c;
  return new Float64Array([
    t * x * x + c,     t * x * y + s * z, t * x * z - s * y, 0,
    t * x * y - s * z, t * y * y + c,     t * y * z + s * x, 0,
    t * x * z + s * y, t * y * z - s * x, t * z * z + c,     0,
    0, 0, 0, 1,
  ]);
}

function m4FromTranslation(x, y, z) {
  return new Float64Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]);
}

function m4FromScale(sx, sy, sz) {
  return new Float64Array([sx, 0, 0, 0, 0, sy, 0, 0, 0, 0, sz, 0, 0, 0, 0, 1]);
}

function m4TransformPoint(m, x, y, z) {
  return [
    m[0] * x + m[4] * y + m[8]  * z + m[12],
    m[1] * x + m[5] * y + m[9]  * z + m[13],
    m[2] * x + m[6] * y + m[10] * z + m[14],
  ];
}

function computeMeshNormals(positions, indices) {
  const nVerts = positions.length / 3;
  const normals = new Float32Array(positions.length);
  const triCount = indices ? indices.length / 3 : nVerts / 3;
  for (let t = 0; t < triCount; t++) {
    const i0 = indices ? indices[t * 3] : t * 3;
    const i1 = indices ? indices[t * 3 + 1] : t * 3 + 1;
    const i2 = indices ? indices[t * 3 + 2] : t * 3 + 2;
    const ax = positions[i0 * 3], ay = positions[i0 * 3 + 1], az = positions[i0 * 3 + 2];
    const bx = positions[i1 * 3], by = positions[i1 * 3 + 1], bz = positions[i1 * 3 + 2];
    const cx = positions[i2 * 3], cy = positions[i2 * 3 + 1], cz = positions[i2 * 3 + 2];
    const ux = bx - ax, uy = by - ay, uz = bz - az;
    const vx = cx - ax, vy = cy - ay, vz = cz - az;
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz);
    if (len > 1e-12) {
      nx /= len; ny /= len; nz /= len;
    } else {
      nx = 0; ny = 0; nz = 1;
    }
    normals[i0 * 3] += nx; normals[i0 * 3 + 1] += ny; normals[i0 * 3 + 2] += nz;
    normals[i1 * 3] += nx; normals[i1 * 3 + 1] += ny; normals[i1 * 3 + 2] += nz;
    normals[i2 * 3] += nx; normals[i2 * 3 + 1] += ny; normals[i2 * 3 + 2] += nz;
  }
  for (let i = 0; i < nVerts; i++) {
    const o = i * 3;
    const len = Math.hypot(normals[o], normals[o + 1], normals[o + 2]);
    if (len > 1e-12) {
      normals[o] /= len; normals[o + 1] /= len; normals[o + 2] /= len;
    } else {
      normals[o] = 0; normals[o + 1] = 0; normals[o + 2] = 1;
    }
  }
  return normals;
}

function computePositionsBbox(positions) {
  let minx = Infinity, miny = Infinity, minz = Infinity;
  let maxx = -Infinity, maxy = -Infinity, maxz = -Infinity;
  for (let i = 0; i < positions.length; i += 3) {
    const x = positions[i], y = positions[i + 1], z = positions[i + 2];
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) continue;
    if (x < minx) minx = x; if (x > maxx) maxx = x;
    if (y < miny) miny = y; if (y > maxy) maxy = y;
    if (z < minz) minz = z; if (z > maxz) maxz = z;
  }
  if (!Number.isFinite(minx)) return [0, 0, 0, 0, 0, 0];
  return [minx, miny, minz, maxx, maxy, maxz];
}

function cleanRefdesCandidate(rawName) {
  const s = String(rawName || '').trim();
  if (!s) return '';
  if (/^=>\[/.test(s) || /^mat_/i.test(s) || /^shape_/i.test(s) || /^txfm_/i.test(s)) return '';
  if (/^(?:board|pcb|components|groups|root|scene|default|solid|body|pcb_body|board_body)$/i.test(s)) return '';
  // Strip U3D / CAD prefixes like "n_R19_0" -> "R19"
  const u3dMatch = s.match(/^n_([A-Za-z][A-Za-z0-9_/-]{0,24}?)(?:_\d+)?$/);
  if (u3dMatch && !/^Body$/i.test(u3dMatch[1])) return u3dMatch[1];
  // Standard RefDes or connector label (e.g. R19, U4, C12, J3, CAM/DISP0, TP1, H1)
  if (/^[A-Za-z][A-Za-z0-9_./-]{0,28}$/.test(s) && /\d/.test(s)) {
    if (/_(Metric|Handsoldering|HandSolder|Pad|Step|Wrl|Body|Model)$/i.test(s)) return '';
    return s;
  }
  return '';
}

function triangulatePolygon3D(pts) {
  // Ear-clipping triangulation for an arbitrary 3D planar/near-planar polygon loop.
  // Returns array of triangle index triples [i0, i1, i2] referencing pts.
  const n = pts.length;
  if (n < 3) return [];
  if (n === 3) return [0, 1, 2];
  if (n === 4) return [0, 1, 2, 0, 2, 3];

  // Newell normal
  let nx = 0, ny = 0, nz = 0;
  for (let i = 0; i < n; i++) {
    const a = pts[i], b = pts[(i + 1) % n];
    nx += (a[1] - b[1]) * (a[2] + b[2]);
    ny += (a[2] - b[2]) * (a[0] + b[0]);
    nz += (a[0] - b[0]) * (a[1] + b[1]);
  }
  const nlen = Math.hypot(nx, ny, nz);
  if (nlen < 1e-12) {
    // Degenerate: fan fallback
    const out = [];
    for (let i = 1; i < n - 1; i++) out.push(0, i, i + 1);
    return out;
  }
  nx /= nlen; ny /= nlen; nz /= nlen;

  // Orthonormal 2D basis (u, v) on face plane
  const ax = Math.abs(nx) < 0.8 ? 1 : 0;
  const ay = Math.abs(nx) < 0.8 ? 0 : 1;
  const az = 0;
  let ux = ny * az - nz * ay, uy = nz * ax - nx * az, uz = nx * ay - ny * ax;
  const ulen = Math.hypot(ux, uy, uz) || 1;
  ux /= ulen; uy /= ulen; uz /= ulen;
  const vx = ny * uz - nz * uy, vy = nz * ux - nx * uz, vz = nx * uy - ny * ux;

  const p2 = pts.map((p) => [p[0] * ux + p[1] * uy + p[2] * uz, p[0] * vx + p[1] * vy + p[2] * vz]);

  // Signed 2D area to enforce CCW winding
  let area2 = 0;
  for (let i = 0; i < n; i++) {
    const a = p2[i], b = p2[(i + 1) % n];
    area2 += a[0] * b[1] - b[0] * a[1];
  }
  const idx = [];
  for (let i = 0; i < n; i++) idx.push(area2 >= 0 ? i : n - 1 - i);

  const cross2 = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
  const ptInTri = (p, a, b, c) => {
    const c1 = cross2(a, b, p), c2 = cross2(b, c, p), c3 = cross2(c, a, p);
    return c1 >= -1e-9 && c2 >= -1e-9 && c3 >= -1e-9;
  };

  const tris = [];
  let guard = n * n + 8;
  while (idx.length > 3 && guard-- > 0) {
    let clipped = false;
    const m = idx.length;
    for (let i = 0; i < m; i++) {
      const iPrev = idx[(i + m - 1) % m];
      const iCurr = idx[i];
      const iNext = idx[(i + 1) % m];
      const a = p2[iPrev], b = p2[iCurr], c = p2[iNext];
      if (cross2(a, b, c) <= 1e-10) continue;
      let contains = false;
      for (let j = 0; j < m; j++) {
        const k = idx[j];
        if (k === iPrev || k === iCurr || k === iNext) continue;
        if (ptInTri(p2[k], a, b, c)) { contains = true; break; }
      }
      if (!contains) {
        tris.push(iPrev, iCurr, iNext);
        idx.splice(i, 1);
        clipped = true;
        break;
      }
    }
    if (!clipped) {
      // Fallback: clip sharpest ear
      tris.push(idx[0], idx[1], idx[2]);
      idx.splice(1, 1);
    }
  }
  if (idx.length === 3) tris.push(idx[0], idx[1], idx[2]);
  return tris;
}

function finalize3dModel(rawMeshes, format, sourceName, metadata = {}, notes = []) {
  const meshes = [];
  let totalTris = 0;
  let totalVerts = 0;
  const matKeys = new Set();
  let gminx = Infinity, gminy = Infinity, gminz = Infinity;
  let gmaxx = -Infinity, gmaxy = -Infinity, gmaxz = -Infinity;

  for (let i = 0; i < rawMeshes.length; i++) {
    const rm = rawMeshes[i];
    if (!rm || !rm.positions || rm.positions.length < 9) continue;
    const positions = rm.positions instanceof Float32Array ? rm.positions : new Float32Array(rm.positions);
    let indices = rm.indices || null;
    if (indices && !(indices instanceof Uint32Array)) {
      indices = new Uint32Array(indices);
    }
    const normals = (rm.normals && rm.normals.length === positions.length)
      ? (rm.normals instanceof Float32Array ? rm.normals : new Float32Array(rm.normals))
      : computeMeshNormals(positions, indices);
    const colors = (rm.colors && rm.colors.length === positions.length)
      ? (rm.colors instanceof Float32Array ? rm.colors : new Float32Array(rm.colors))
      : null;
    const color = Array.isArray(rm.color) && rm.color.length >= 3
      ? [Number(rm.color[0]) || 0, Number(rm.color[1]) || 0, Number(rm.color[2]) || 0, rm.color[3] ?? 1]
      : [0.68, 0.72, 0.78, 1.0];
    const bbox = computePositionsBbox(positions);
    const triCount = indices ? Math.floor(indices.length / 3) : Math.floor(positions.length / 9);
    if (triCount <= 0) continue;

    if (bbox[0] < gminx) gminx = bbox[0]; if (bbox[3] > gmaxx) gmaxx = bbox[3];
    if (bbox[1] < gminy) gminy = bbox[1]; if (bbox[4] > gmaxy) gmaxy = bbox[4];
    if (bbox[2] < gminz) gminz = bbox[2]; if (bbox[5] > gmaxz) gmaxz = bbox[5];

    totalTris += triCount;
    totalVerts += positions.length / 3;
    matKeys.add(color.map((c) => Math.round(c * 100)).join(','));

    meshes.push({
      name: String(rm.name || `Part_${meshes.length + 1}`),
      refdes: rm.refdes ? String(rm.refdes) : '',
      packageName: rm.packageName ? String(rm.packageName) : '',
      color,
      positions,
      normals,
      indices,
      colors,
      bbox,
      triCount,
      isBoard: Boolean(rm.isBoard),
    });
  }

  if (!Number.isFinite(gminx)) {
    gminx = gminy = gminz = 0;
    gmaxx = gmaxy = gmaxz = 1;
  }

  const size = [gmaxx - gminx, gmaxy - gminy, gmaxz - gminz];
  const center = [(gminx + gmaxx) * 0.5, (gminy + gmaxy) * 0.5, (gminz + gmaxz) * 0.5];

  // Auto-mark board mesh if none marked (largest XY footprint mesh with no refdes)
  if (meshes.length > 1 && !meshes.some((m) => m.isBoard)) {
    let bestIdx = -1, bestArea = 0;
    for (let i = 0; i < meshes.length; i++) {
      const m = meshes[i];
      if (m.refdes) continue;
      const area = (m.bbox[3] - m.bbox[0]) * (m.bbox[4] - m.bbox[1]);
      if (area > bestArea && area > size[0] * size[1] * 0.45) {
        bestArea = area;
        bestIdx = i;
      }
    }
    if (bestIdx >= 0) meshes[bestIdx].isBoard = true;
  }

  // Group native named components by RefDes
  const compMap = new Map();
  for (let i = 0; i < meshes.length; i++) {
    const m = meshes[i];
    if (!m.refdes) continue;
    let entry = compMap.get(m.refdes);
    if (!entry) {
      entry = {
        refdes: m.refdes,
        meshIndices: [],
        bbox: [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity],
        packageName: m.packageName || '',
        triangleCount: 0,
        native: true,
      };
      compMap.set(m.refdes, entry);
    }
    entry.meshIndices.push(i);
    entry.triangleCount += m.triCount;
    if (!entry.packageName && m.packageName) entry.packageName = m.packageName;
    for (let k = 0; k < 3; k++) {
      if (m.bbox[k] < entry.bbox[k]) entry.bbox[k] = m.bbox[k];
      if (m.bbox[k + 3] > entry.bbox[k + 3]) entry.bbox[k + 3] = m.bbox[k + 3];
    }
  }

  const components = Array.from(compMap.values()).map((c) => {
    const cx = (c.bbox[0] + c.bbox[3]) * 0.5;
    const cy = (c.bbox[1] + c.bbox[4]) * 0.5;
    const cz = (c.bbox[2] + c.bbox[5]) * 0.5;
    return {
      ...c,
      center: [cx, cy, cz],
      side: cz >= center[2] ? 'top' : 'bottom',
    };
  }).sort((a, b) => a.refdes.localeCompare(b.refdes, undefined, { numeric: true }));

  return {
    format,
    source: sourceName,
    units: 'mm',
    hasNamedComponents: components.length > 0,
    bbox: { min: [gminx, gminy, gminz], max: [gmaxx, gmaxy, gmaxz], center, size },
    stats: {
      triangles: totalTris,
      vertices: Math.round(totalVerts),
      parts: meshes.length,
      materials: matKeys.size,
      namedComponents: components.length,
    },
    metadata: { ...metadata },
    notes: notes.slice(),
    meshes,
    components,
    spatialMapping: {
      mode: components.length > 0 ? 'native-refdes' : 'none',
      matchedCount: components.length,
      totalPcbComps: 0,
    },
  };
}

// ── 7B.1 GLB / glTF 2.0 Parser ──────────────────────────────────────────────
function parseGlbFile(buffer, fileName) {
  const bytes = new Uint8Array(buffer);
  let json = null;
  let binChunk = null;

  if (bytes.length >= 12 && readAscii(bytes, 0, 4) === 'glTF') {
    const dv = new DataView(buffer);
    let off = 12;
    while (off + 8 <= bytes.length) {
      const chunkLen = dv.getUint32(off, true);
      const chunkType = dv.getUint32(off + 4, true);
      off += 8;
      if (off + chunkLen > bytes.length) {
        throw new Error(`glTF/GLB chunk exceeds file length: ${fileName}`);
      }
      if (chunkType === 0x4e4f534a) { // JSON
        json = JSON.parse(new TextDecoder('utf-8').decode(bytes.subarray(off, off + chunkLen)));
      } else if (chunkType === 0x004e4942) { // BIN
        binChunk = bytes.subarray(off, off + chunkLen);
      }
      off += chunkLen;
    }
  } else {
    // Plain .gltf JSON with embedded data URI buffer
    json = JSON.parse(new TextDecoder('utf-8').decode(bytes));
  }

  if (!json || !Array.isArray(json.meshes)) {
    throw new Error(`Invalid glTF/GLB file: ${fileName}`);
  }

  // Decode buffers
  const buffers = (json.buffers || []).map((b, idx) => {
    if (!b.uri && idx === 0 && binChunk) return binChunk;
    if (b.uri && b.uri.startsWith('data:')) {
      const b64 = b.uri.slice(b.uri.indexOf(',') + 1);
      const raw = atob(b64);
      const u8 = new Uint8Array(raw.length);
      for (let i = 0; i < raw.length; i++) u8[i] = raw.charCodeAt(i);
      return u8;
    }
    return binChunk || new Uint8Array(0);
  });

  const typeCounts = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT2: 4, MAT3: 9, MAT4: 16 };
  const readAccessor = (accIdx) => {
    const acc = json.accessors?.[accIdx];
    if (!acc) return null;
    const bv = json.bufferViews?.[acc.bufferView];
    if (!bv) return null;
    const buf = buffers[bv.buffer || 0];
    if (!buf) return null;
    const compCnt = typeCounts[acc.type] || 1;
    const count = acc.count;
    if (!Number.isInteger(count) || count < 0) {
      throw new Error(`Invalid glTF accessor count: ${count}`);
    }
    if (count > MAX_3D_ACCESSOR_ELEMENTS || count * compCnt > MAX_3D_ACCESSOR_ELEMENTS) {
      throw new Error(`glTF accessor exceeds maximum element limit (${MAX_3D_ACCESSOR_ELEMENTS})`);
    }
    const bvOff = bv.byteOffset || 0;
    const accOff = acc.byteOffset || 0;
    const baseOff = bvOff + accOff;
    if (!Number.isInteger(bvOff) || bvOff < 0 || !Number.isInteger(accOff) || accOff < 0) {
      throw new Error(`Invalid glTF accessor byte offset: ${baseOff}`);
    }
    const ct = acc.componentType;
    const elemSize = ct === 5126 || ct === 5125 ? 4 : ct === 5123 || ct === 5122 ? 2 : 1;
    const minStride = compCnt * elemSize;
    const stride = bv.byteStride || minStride;
    if (!Number.isInteger(stride) || stride < minStride) {
      throw new Error(`Invalid glTF bufferView byteStride: ${stride}`);
    }
    if (count > 0) {
      const lastEnd = baseOff + (count - 1) * stride + minStride;
      if (lastEnd > buf.byteLength) {
        throw new Error(`glTF accessor exceeds buffer length (${lastEnd} > ${buf.byteLength})`);
      }
      if (typeof bv.byteLength === 'number') {
        const bvEnd = bvOff + bv.byteLength;
        if (lastEnd > bvEnd) {
          throw new Error(`glTF accessor exceeds bufferView length (${lastEnd} > ${bvEnd})`);
        }
      }
    }
    const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
    const out = ct === 5126 ? new Float32Array(count * compCnt) : new Uint32Array(count * compCnt);
    for (let i = 0; i < count; i++) {
      const row = baseOff + i * stride;
      for (let k = 0; k < compCnt; k++) {
        const p = row + k * elemSize;
        let v = 0;
        if (ct === 5126) v = dv.getFloat32(p, true);
        else if (ct === 5125) v = dv.getUint32(p, true);
        else if (ct === 5123) v = dv.getUint16(p, true);
        else if (ct === 5122) v = dv.getInt16(p, true);
        else if (ct === 5121) v = dv.getUint8(p);
        else if (ct === 5120) v = dv.getInt8(p);
        out[i * compCnt + k] = v;
      }
    }
    return out;
  };

  // glTF is Y-up in meters; convert to CAD Z-up in mm: (x*1000, -z*1000, y*1000)
  const rawMeshes = [];
  const nodes = json.nodes || [];
  const materials = json.materials || [];

  // Detect whether coordinates are in meters (KiCad GLB: size < 2.0) or already mm
  let maxSpan = 0;
  for (const acc of json.accessors || []) {
    if (acc.type === 'VEC3' && Array.isArray(acc.min) && Array.isArray(acc.max)) {
      maxSpan = Math.max(maxSpan, acc.max[0] - acc.min[0], acc.max[1] - acc.min[1], acc.max[2] - acc.min[2]);
    }
  }
  const unitScale = maxSpan > 0 && maxSpan < 2.5 ? 1000.0 : 1.0;

  const activeNodes = new Set();
  let visitedNodes = 0;
  let totalVertices = 0;

  const visitNode = (nodeIdx, parentMat, inheritedRefdes, depth = 0) => {
    if (depth > MAX_3D_RECURSION_DEPTH) {
      throw new Error(`glTF node hierarchy exceeds maximum recursion depth (${MAX_3D_RECURSION_DEPTH})`);
    }
    if (activeNodes.has(nodeIdx)) {
      throw new Error(`glTF node hierarchy contains a cycle at node ${nodeIdx}`);
    }
    if (++visitedNodes > MAX_3D_NODE_VISITS) {
      throw new Error(`glTF node hierarchy exceeds maximum node visits (${MAX_3D_NODE_VISITS})`);
    }
    const node = nodes[nodeIdx];
    if (!node) return;
    activeNodes.add(nodeIdx);
    try {
      let localMat = m4Identity();
      if (Array.isArray(node.matrix) && node.matrix.length === 16) {
        localMat = new Float64Array(node.matrix);
      } else if (node.translation || node.rotation || node.scale) {
        localMat = m4FromTRS(node.translation, node.rotation, node.scale);
      }
      const worldMat = m4Multiply(parentMat, localMat);
      const refCandidate = cleanRefdesCandidate(node.name) || inheritedRefdes;

      if (typeof node.mesh === 'number' && json.meshes[node.mesh]) {
        const meshObj = json.meshes[node.mesh];
        const pkgName = meshObj.name || '';
        for (const prim of meshObj.primitives || []) {
          if (prim.mode !== undefined && prim.mode !== 4) continue; // TRIANGLES only
          const posArr = readAccessor(prim.attributes?.POSITION);
          if (!posArr || posArr.length < 9) continue;
          const idxArr = prim.indices !== undefined ? readAccessor(prim.indices) : null;
          const nVerts = posArr.length / 3;
          totalVertices += nVerts;
          if (totalVertices > MAX_3D_VERTICES) {
            throw new Error(`glTF model exceeds maximum vertex count (${MAX_3D_VERTICES})`);
          }
          const xPos = new Float32Array(posArr.length);
          for (let i = 0; i < nVerts; i++) {
            const [wx, wy, wz] = m4TransformPoint(worldMat, posArr[i * 3], posArr[i * 3 + 1], posArr[i * 3 + 2]);
            // Convert Y-up (glTF) -> Z-up (PCB/CAD): X = wx, Y = -wz, Z = wy
            xPos[i * 3]     = wx * unitScale;
            xPos[i * 3 + 1] = -wz * unitScale;
            xPos[i * 3 + 2] = wy * unitScale;
          }
          const mat = typeof prim.material === 'number' ? materials[prim.material] : null;
          const bcf = mat?.pbrMetallicRoughness?.baseColorFactor;
          const color = Array.isArray(bcf) && bcf.length >= 3
            ? [Math.pow(Math.max(0, bcf[0]), 1 / 2.2), Math.pow(Math.max(0, bcf[1]), 1 / 2.2), Math.pow(Math.max(0, bcf[2]), 1 / 2.2), bcf[3] ?? 1]
            : [0.68, 0.72, 0.76, 1.0];
          rawMeshes.push({
            name: refCandidate || pkgName || node.name || `Mesh_${node.mesh}`,
            refdes: refCandidate || '',
            packageName: pkgName,
            color,
            positions: xPos,
            indices: idxArr ? new Uint32Array(idxArr) : null,
          });
        }
      }

      for (const childIdx of node.children || []) {
        visitNode(childIdx, worldMat, refCandidate, depth + 1);
      }
    } finally {
      activeNodes.delete(nodeIdx);
    }
  };

  const sceneIdx = typeof json.scene === 'number' ? json.scene : 0;
  const rootNodes = json.scenes?.[sceneIdx]?.nodes || (nodes.length ? [0] : []);
  for (const rIdx of rootNodes) {
    visitNode(rIdx, m4Identity(), '');
  }

  // Group primitives by (refdes, color) so large assemblies render in minimal draw calls
  const mergedBuckets = new Map();
  for (const rm of rawMeshes) {
    const cKey = rm.color.map((v) => Math.round(v * 255)).join(',');
    const key = `${rm.refdes || ''}|${rm.packageName || ''}|${cKey}`;
    let b = mergedBuckets.get(key);
    if (!b) {
      b = { name: rm.name, refdes: rm.refdes, packageName: rm.packageName, color: rm.color, posList: [], idxList: [], vertOff: 0 };
      mergedBuckets.set(key, b);
    }
    const p = rm.positions;
    const nVerts = p.length / 3;
    b.posList.push(p);
    if (rm.indices) {
      const idx = new Uint32Array(rm.indices.length);
      for (let k = 0; k < rm.indices.length; k++) idx[k] = rm.indices[k] + b.vertOff;
      b.idxList.push(idx);
    } else {
      const idx = new Uint32Array(nVerts);
      for (let k = 0; k < nVerts; k++) idx[k] = k + b.vertOff;
      b.idxList.push(idx);
    }
    b.vertOff += nVerts;
  }

  const compactMeshes = [];
  for (const b of mergedBuckets.values()) {
    const positions = new Float32Array(b.vertOff * 3);
    let pOff = 0;
    for (const arr of b.posList) { positions.set(arr, pOff); pOff += arr.length; }
    let totalIdx = 0;
    for (const arr of b.idxList) totalIdx += arr.length;
    const indices = new Uint32Array(totalIdx);
    let iOff = 0;
    for (const arr of b.idxList) { indices.set(arr, iOff); iOff += arr.length; }
    compactMeshes.push({
      name: b.name,
      refdes: b.refdes,
      packageName: b.packageName,
      color: b.color,
      positions,
      indices,
    });
  }

  return finalize3dModel(compactMeshes, fileName.toLowerCase().endsWith('.gltf') ? 'glTF' : 'GLB', fileName, {
    generator: json.asset?.generator || 'glTF 2.0',
    version: json.asset?.version || '2.0',
  });
}

// ── 7B.2 STL Parser (Binary & ASCII) ────────────────────────────────────────
function parseStlFile(buffer, fileName) {
  const bytes = new Uint8Array(buffer);
  const dv = new DataView(buffer);
  let isBinary = false;
  if (bytes.length >= 84) {
    const triCount = dv.getUint32(80, true);
    const expectedSize = 84 + triCount * 50;
    if (triCount > 0 && Math.abs(expectedSize - bytes.length) <= 4) {
      isBinary = true;
    }
  }

  const rawMeshes = [];
  if (isBinary) {
    const triCount = dv.getUint32(80, true);
    const header = readAscii(bytes, 0, 80).replace(/\0/g, '').trim();
    const positions = new Float32Array(triCount * 9);
    const normals = new Float32Array(triCount * 9);
    let off = 84;
    for (let t = 0; t < triCount; t++) {
      const nx = dv.getFloat32(off, true);
      const ny = dv.getFloat32(off + 4, true);
      const nz = dv.getFloat32(off + 8, true);
      off += 12;
      const base = t * 9;
      for (let v = 0; v < 3; v++) {
        positions[base + v * 3]     = dv.getFloat32(off, true);
        positions[base + v * 3 + 1] = dv.getFloat32(off + 4, true);
        positions[base + v * 3 + 2] = dv.getFloat32(off + 8, true);
        normals[base + v * 3]     = nx;
        normals[base + v * 3 + 1] = ny;
        normals[base + v * 3 + 2] = nz;
        off += 12;
      }
      off += 2; // attribute byte count
    }
    rawMeshes.push({
      name: header || fileName.replace(/\.[^.]+$/, ''),
      refdes: '',
      color: [0.32, 0.56, 0.42, 1.0],
      positions,
      normals,
    });
    return finalize3dModel(rawMeshes, 'STL', fileName, { encoding: 'Binary', header });
  }

  // ASCII STL
  const text = new TextDecoder('utf-8').decode(bytes);
  const lines = text.split(/\r?\n/);
  let curName = fileName.replace(/\.[^.]+$/, '');
  let coords = [];
  const flushSolid = () => {
    if (coords.length >= 9) {
      rawMeshes.push({
        name: curName || `Solid_${rawMeshes.length + 1}`,
        refdes: cleanRefdesCandidate(curName),
        color: [0.32, 0.56, 0.42, 1.0],
        positions: new Float32Array(coords),
      });
    }
    coords = [];
  };
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (line.startsWith('vertex ')) {
      const p = line.split(/\s+/);
      if (p.length >= 4) {
        coords.push(parseFloat(p[1]), parseFloat(p[2]), parseFloat(p[3]));
      }
    } else if (line.startsWith('solid')) {
      const sn = line.slice(5).trim();
      if (sn) curName = sn;
    } else if (line.startsWith('endsolid')) {
      flushSolid();
    }
  }
  flushSolid();
  return finalize3dModel(rawMeshes, 'STL', fileName, { encoding: 'ASCII' });
}

// ── 7B.3 PLY Parser (ASCII & Binary) ────────────────────────────────────────
function parsePlyFile(buffer, fileName) {
  const bytes = new Uint8Array(buffer);
  const headSlice = new TextDecoder('latin1').decode(bytes.subarray(0, Math.min(bytes.length, 32768)));
  const endMatch = headSlice.match(/end_header\r?\n/);
  if (!endMatch) throw new Error(`Invalid PLY file (missing end_header): ${fileName}`);
  const headerText = headSlice.slice(0, endMatch.index);
  const dataOffset = endMatch.index + endMatch[0].length;

  let format = 'ascii';
  const elements = [];
  let curEl = null;
  const meta = {};
  for (const rawLine of headerText.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line === 'ply') continue;
    const parts = line.split(/\s+/);
    if (parts[0] === 'format') format = parts[1];
    else if (parts[0] === 'comment') {
      const m = line.match(/^comment\s+([^:]+):comment\s+(.+)$/);
      if (m) meta[m[1].trim()] = m[2].trim();
      else if (!meta.comment) meta.comment = line.slice(8).trim();
    } else if (parts[0] === 'element') {
      const rawCount = Number(parts[2]);
      if (!Number.isInteger(rawCount) || rawCount < 0) {
        throw new Error(`Invalid PLY element count for "${parts[1]}": ${parts[2]}`);
      }
      curEl = { name: parts[1], count: rawCount, props: [] };
      elements.push(curEl);
    } else if (parts[0] === 'property' && curEl) {
      if (parts[1] === 'list') {
        curEl.props.push({ isList: true, countType: parts[2], itemType: parts[3], name: parts[4] });
      } else {
        curEl.props.push({ isList: false, type: parts[1], name: parts[2] });
      }
    }
  }

  const vEl = elements.find((e) => e.name === 'vertex');
  const fEl = elements.find((e) => e.name === 'face');
  if (!vEl) throw new Error(`PLY file has no vertex element: ${fileName}`);

  const plyTypeSize = (t) => {
    switch (t) {
      case 'char': case 'int8': case 'uchar': case 'uint8': return 1;
      case 'short': case 'int16': case 'ushort': case 'uint16': return 2;
      case 'int': case 'int32': case 'uint': case 'uint32': case 'float': case 'float32': return 4;
      case 'double': case 'float64': return 8;
      default: return 1;
    }
  };

  if (vEl.count > MAX_3D_VERTICES) {
    throw new Error(`PLY vertex count (${vEl.count}) exceeds maximum allowed (${MAX_3D_VERTICES}): ${fileName}`);
  }
  const remainingBytes = Math.max(0, bytes.length - dataOffset);
  let minTotalBytes = 0;
  for (const el of elements) {
    if (el.count > MAX_3D_ACCESSOR_ELEMENTS) {
      throw new Error(`PLY element "${el.name}" count (${el.count}) exceeds maximum allowed (${MAX_3D_ACCESSOR_ELEMENTS}): ${fileName}`);
    }
    const minRowBytes = format === 'ascii'
      ? (el.count > 0 ? 1 : 0)
      : el.props.reduce((sum, pr) => sum + (pr.isList ? plyTypeSize(pr.countType) : plyTypeSize(pr.type)), 0);
    const needed = el.count * minRowBytes;
    if (needed > remainingBytes) {
      throw new Error(`PLY element "${el.name}" count (${el.count}) exceeds remaining input bytes (${remainingBytes}): ${fileName}`);
    }
    minTotalBytes += needed;
    if (minTotalBytes > remainingBytes) {
      throw new Error(`PLY elements exceed remaining input bytes (${minTotalBytes} > ${remainingBytes}): ${fileName}`);
    }
  }

  const positions = new Float32Array(vEl.count * 3);
  const normals = new Float32Array(vEl.count * 3);
  const colors = new Float32Array(vEl.count * 3);
  let hasNormals = false;
  let hasColors = false;
  const indicesArr = [];

  if (format === 'ascii') {
    const body = new TextDecoder('utf-8').decode(bytes.subarray(dataOffset));
    const lines = body.split(/\r?\n/);
    let li = 0;
    const nextLine = () => {
      while (li < lines.length) {
        const s = lines[li++].trim();
        if (s) return s;
      }
      return '';
    };
    const px = vEl.props.findIndex((p) => p.name === 'x');
    const py = vEl.props.findIndex((p) => p.name === 'y');
    const pz = vEl.props.findIndex((p) => p.name === 'z');
    const pnx = vEl.props.findIndex((p) => p.name === 'nx');
    const pny = vEl.props.findIndex((p) => p.name === 'ny');
    const pnz = vEl.props.findIndex((p) => p.name === 'nz');
    const pr = vEl.props.findIndex((p) => p.name === 'red' || p.name === 'r');
    const pg = vEl.props.findIndex((p) => p.name === 'green' || p.name === 'g');
    const pb = vEl.props.findIndex((p) => p.name === 'blue' || p.name === 'b');
    hasNormals = pnx >= 0 && pny >= 0 && pnz >= 0;
    hasColors = pr >= 0 && pg >= 0 && pb >= 0;
    const colorScale = hasColors && vEl.props[pr].type && /float/i.test(vEl.props[pr].type) ? 1 : 1 / 255;

    for (const el of elements) {
      if (el === vEl) {
        for (let i = 0; i < el.count; i++) {
          const line = nextLine();
          if (!line) break;
          const p = line.split(/\s+/);
          positions[i * 3] = parseFloat(p[px]) || 0;
          positions[i * 3 + 1] = parseFloat(p[py]) || 0;
          positions[i * 3 + 2] = parseFloat(p[pz]) || 0;
          if (hasNormals) {
            normals[i * 3] = parseFloat(p[pnx]) || 0;
            normals[i * 3 + 1] = parseFloat(p[pny]) || 0;
            normals[i * 3 + 2] = parseFloat(p[pnz]) || 0;
          }
          if (hasColors) {
            colors[i * 3] = (parseFloat(p[pr]) || 0) * colorScale;
            colors[i * 3 + 1] = (parseFloat(p[pg]) || 0) * colorScale;
            colors[i * 3 + 2] = (parseFloat(p[pb]) || 0) * colorScale;
          }
        }
      } else if (el === fEl) {
        for (let i = 0; i < el.count; i++) {
          const line = nextLine();
          if (!line) break;
          const p = line.split(/\s+/);
          const n = parseInt(p[0], 10) || 0;
          if (n >= 3) {
            const maxN = Math.min(n, p.length - 1);
            const v0 = parseInt(p[1], 10);
            for (let k = 1; k < maxN - 1; k++) {
              if (indicesArr.length + 3 > MAX_3D_ACCESSOR_ELEMENTS) {
                throw new Error(`PLY face index count exceeds maximum allowed (${MAX_3D_ACCESSOR_ELEMENTS}): ${fileName}`);
              }
              indicesArr.push(v0, parseInt(p[1 + k], 10), parseInt(p[2 + k], 10));
            }
          }
        }
      } else {
        for (let i = 0; i < el.count; i++) {
          if (!nextLine()) break;
        }
      }
    }
  } else {
    // Binary PLY (little or big endian)
    const le = format === 'binary_little_endian';
    const dv = new DataView(buffer, dataOffset);
    let off = 0;
    const readType = (t) => {
      const sz = plyTypeSize(t);
      if (off + sz > dv.byteLength) {
        throw new Error(`Unexpected EOF while reading binary PLY data: ${fileName}`);
      }
      switch (t) {
        case 'char': case 'int8': return dv.getInt8(off++);
        case 'uchar': case 'uint8': return dv.getUint8(off++);
        case 'short': case 'int16': { const v = dv.getInt16(off, le); off += 2; return v; }
        case 'ushort': case 'uint16': { const v = dv.getUint16(off, le); off += 2; return v; }
        case 'int': case 'int32': { const v = dv.getInt32(off, le); off += 4; return v; }
        case 'uint': case 'uint32': { const v = dv.getUint32(off, le); off += 4; return v; }
        case 'float': case 'float32': { const v = dv.getFloat32(off, le); off += 4; return v; }
        case 'double': case 'float64': { const v = dv.getFloat64(off, le); off += 8; return v; }
        default: return dv.getUint8(off++);
      }
    };
    for (const el of elements) {
      if (el === vEl) {
        for (let i = 0; i < el.count; i++) {
          for (const pr of el.props) {
            const v = readType(pr.type);
            if (pr.name === 'x') positions[i * 3] = v;
            else if (pr.name === 'y') positions[i * 3 + 1] = v;
            else if (pr.name === 'z') positions[i * 3 + 2] = v;
            else if (pr.name === 'nx') { normals[i * 3] = v; hasNormals = true; }
            else if (pr.name === 'ny') normals[i * 3 + 1] = v;
            else if (pr.name === 'nz') normals[i * 3 + 2] = v;
            else if (pr.name === 'red' || pr.name === 'r') { colors[i * 3] = v / (pr.type.includes('float') ? 1 : 255); hasColors = true; }
            else if (pr.name === 'green' || pr.name === 'g') colors[i * 3 + 1] = v / (pr.type.includes('float') ? 1 : 255);
            else if (pr.name === 'blue' || pr.name === 'b') colors[i * 3 + 2] = v / (pr.type.includes('float') ? 1 : 255);
          }
        }
      } else if (el === fEl) {
        for (let i = 0; i < el.count; i++) {
          for (const pr of el.props) {
            if (pr.isList) {
              const cnt = readType(pr.countType);
              if (cnt < 0 || cnt > MAX_3D_ACCESSOR_ELEMENTS || off + cnt * plyTypeSize(pr.itemType) > dv.byteLength) {
                throw new Error(`Invalid binary PLY list count (${cnt}): ${fileName}`);
              }
              const vIdx = [];
              for (let k = 0; k < cnt; k++) vIdx.push(readType(pr.itemType));
              if (pr.name.includes('vertex') && vIdx.length >= 3) {
                for (let k = 1; k < vIdx.length - 1; k++) {
                  if (indicesArr.length + 3 > MAX_3D_ACCESSOR_ELEMENTS) {
                    throw new Error(`PLY face index count exceeds maximum allowed (${MAX_3D_ACCESSOR_ELEMENTS}): ${fileName}`);
                  }
                  indicesArr.push(vIdx[0], vIdx[k], vIdx[k + 1]);
                }
              }
            } else {
              readType(pr.type);
            }
          }
        }
      } else {
        for (let i = 0; i < el.count; i++) {
          for (const pr of el.props) {
            if (pr.isList) {
              const cnt = readType(pr.countType);
              if (cnt < 0 || cnt > MAX_3D_ACCESSOR_ELEMENTS || off + cnt * plyTypeSize(pr.itemType) > dv.byteLength) {
                throw new Error(`Invalid binary PLY list count (${cnt}): ${fileName}`);
              }
              for (let k = 0; k < cnt; k++) readType(pr.itemType);
            } else {
              readType(pr.type);
            }
          }
        }
      }
    }
  }

  return finalize3dModel(
    [{
      name: meta.pcb_name || fileName.replace(/\.[^.]+$/, ''),
      refdes: '',
      color: [0.62, 0.66, 0.72, 1.0],
      positions,
      normals: hasNormals ? normals : null,
      colors: hasColors ? colors : null,
      indices: new Uint32Array(indicesArr),
    }],
    'PLY',
    fileName,
    { encoding: format, ...meta }
  );
}

// ── 7B.4 VRML 2.0 / WRL Parser ──────────────────────────────────────────────
function parseWrlFile(text, fileName) {
  // Fast tokenizer for VRML97 (# comments, strings, braces, brackets, identifiers/numbers)
  const tokens = [];
  const len = text.length;
  let i = 0;
  while (i < len) {
    const ch = text.charCodeAt(i);
    if (ch <= 32 || ch === 44) { i++; continue; } // whitespace or comma
    if (ch === 35) { // # comment
      while (i < len && text.charCodeAt(i) !== 10) i++;
      continue;
    }
    if (ch === 123 || ch === 125 || ch === 91 || ch === 93) { // { } [ ]
      tokens.push(text[i++]);
      continue;
    }
    if (ch === 34) { // quoted string
      let j = i + 1;
      while (j < len && text.charCodeAt(j) !== 34) {
        if (text.charCodeAt(j) === 92) j++;
        j++;
      }
      tokens.push(text.slice(i, j + 1));
      i = j + 1;
      continue;
    }
    let j = i;
    while (j < len) {
      const c = text.charCodeAt(j);
      if (c <= 32 || c === 44 || c === 35 || c === 123 || c === 125 || c === 91 || c === 93) break;
      j++;
    }
    tokens.push(text.slice(i, j));
    i = j;
  }

  let pos = 0;
  const defs = Object.create(null);
  const peek = () => tokens[pos];
  const next = () => tokens[pos++];

  const skipValue = (depth = 0) => {
    if (depth > MAX_3D_RECURSION_DEPTH) {
      throw new Error(`VRML scene graph exceeds maximum nesting depth (${MAX_3D_RECURSION_DEPTH})`);
    }
    const t = peek();
    if (t === '{') {
      next();
      let d = 1;
      while (pos < tokens.length && d > 0) {
        const x = next();
        if (x === '{') d++;
        else if (x === '}') d--;
      }
    } else if (t === '[') {
      next();
      let d = 1;
      while (pos < tokens.length && d > 0) {
        const x = next();
        if (x === '[') d++;
        else if (x === ']') d--;
      }
    } else if (t === 'DEF') {
      next(); next(); skipValue(depth + 1);
    } else if (t === 'USE') {
      next(); next();
    } else {
      next();
      if (peek() === '{') skipValue(depth + 1);
    }
  };

  const readNumberArray = () => {
    const arr = [];
    if (peek() === '[') {
      next();
      while (pos < tokens.length && peek() !== ']') {
        const v = parseFloat(next());
        if (Number.isFinite(v)) arr.push(v);
      }
      if (peek() === ']') next();
    } else {
      const v = parseFloat(next());
      if (Number.isFinite(v)) arr.push(v);
    }
    return arr;
  };

  const parseNode = (depth = 0) => {
    if (depth > MAX_3D_RECURSION_DEPTH) {
      throw new Error(`VRML scene graph exceeds maximum nesting depth (${MAX_3D_RECURSION_DEPTH})`);
    }
    let defName = null;
    if (peek() === 'DEF') {
      next();
      defName = next();
    } else if (peek() === 'USE') {
      next();
      const useName = next();
      return defs[useName] || null;
    }
    const type = next();
    if (!type || peek() !== '{') return null;
    next(); // '{'
    const node = { type, defName, fields: Object.create(null) };
    while (pos < tokens.length && peek() !== '}') {
      const field = next();
      if (field === 'children') {
        const kids = [];
        if (peek() === '[') {
          next();
          while (pos < tokens.length && peek() !== ']') {
            const beforePos = pos;
            const child = parseNode(depth + 1);
            if (child) kids.push(child);
            else if (pos === beforePos) pos++;
          }
          if (peek() === ']') next();
        } else {
          const child = parseNode(depth + 1);
          if (child) kids.push(child);
        }
        node.fields.children = kids;
      } else if (field === 'appearance' || field === 'geometry' || field === 'material' || field === 'coord') {
        node.fields[field] = parseNode(depth + 1);
      } else if (field === 'point' || field === 'coordIndex') {
        node.fields[field] = readNumberArray();
      } else if (field === 'translation' || field === 'scale' || field === 'center' || field === 'diffuseColor') {
        node.fields[field] = [parseFloat(next()) || 0, parseFloat(next()) || 0, parseFloat(next()) || 0];
      } else if (field === 'rotation' || field === 'scaleOrientation') {
        node.fields[field] = [parseFloat(next()) || 0, parseFloat(next()) || 0, parseFloat(next()) || 0, parseFloat(next()) || 0];
      } else if (field === 'transparency') {
        node.fields[field] = parseFloat(next()) || 0;
      } else {
        skipValue(depth + 1);
      }
    }
    if (peek() === '}') next();
    if (defName) defs[defName] = node;
    return node;
  };

  const roots = [];
  while (pos < tokens.length) {
    const n = parseNode(0);
    if (n) roots.push(n);
    else pos++;
  }

  // Group shapes by color so VRML with thousands of FACE_N shapes renders in a handful of draw calls
  const buckets = new Map();
  const activeWalkNodes = new Set();
  let visitedNodes = 0;
  let totalVerts = 0;
  const walk = (node, mat, depth = 0) => {
    if (!node) return;
    if (depth > MAX_3D_RECURSION_DEPTH) {
      throw new Error(`VRML scene graph exceeds maximum traversal depth (${MAX_3D_RECURSION_DEPTH})`);
    }
    if (activeWalkNodes.has(node)) {
      throw new Error(`VRML scene graph contains a cyclic node reference`);
    }
    if (++visitedNodes > MAX_3D_NODE_VISITS) {
      throw new Error(`VRML scene graph exceeds maximum node visits (${MAX_3D_NODE_VISITS})`);
    }
    activeWalkNodes.add(node);
    try {
      let curMat = mat;
      if (node.type === 'Transform') {
        const t = node.fields.translation;
        const c = node.fields.center;
        const r = node.fields.rotation;
        const s = node.fields.scale;
        let m = m4Identity();
        if (t) m = m4Multiply(m, m4FromTranslation(t[0], t[1], t[2]));
        if (c) m = m4Multiply(m, m4FromTranslation(c[0], c[1], c[2]));
        if (r && Math.abs(r[3]) > 1e-12) m = m4Multiply(m, m4FromAxisAngle(r[0], r[1], r[2], r[3]));
        if (s) m = m4Multiply(m, m4FromScale(s[0], s[1], s[2]));
        if (c) m = m4Multiply(m, m4FromTranslation(-c[0], -c[1], -c[2]));
        curMat = m4Multiply(mat, m);
      } else if (node.type === 'Shape') {
        const geom = node.fields.geometry;
        if (geom && geom.type === 'IndexedFaceSet') {
          const pts = geom.fields.coord?.fields?.point;
          const cidx = geom.fields.coordIndex;
          if (pts && pts.length >= 9 && cidx && cidx.length >= 3) {
            const matNode = node.fields.appearance?.fields?.material;
            const dc = matNode?.fields?.diffuseColor || [0.66, 0.70, 0.75];
            const alpha = 1 - Math.max(0, Math.min(0.95, matNode?.fields?.transparency || 0));
            const key = `${Math.round(dc[0] * 255)},${Math.round(dc[1] * 255)},${Math.round(dc[2] * 255)},${Math.round(alpha * 100)}`;
            let b = buckets.get(key);
            if (!b) {
              b = { color: [dc[0], dc[1], dc[2], alpha], coords: [] };
              buckets.set(key, b);
            }
            const xformed = new Float64Array(pts.length);
            for (let k = 0; k < pts.length; k += 3) {
              const p = m4TransformPoint(curMat, pts[k], pts[k + 1], pts[k + 2]);
              xformed[k] = p[0]; xformed[k + 1] = p[1]; xformed[k + 2] = p[2];
            }
            let face = [];
            const flushFace = () => {
              if (face.length >= 3) {
                const v0 = face[0] * 3;
                for (let k = 1; k < face.length - 1; k++) {
                  const v1 = face[k] * 3, v2 = face[k + 1] * 3;
                  if (v0 + 2 < xformed.length && v1 + 2 < xformed.length && v2 + 2 < xformed.length) {
                    totalVerts += 3;
                    if (totalVerts > MAX_3D_VERTICES) {
                      throw new Error(`VRML model exceeds maximum vertex count (${MAX_3D_VERTICES})`);
                    }
                    b.coords.push(
                      xformed[v0], xformed[v0 + 1], xformed[v0 + 2],
                      xformed[v1], xformed[v1 + 1], xformed[v1 + 2],
                      xformed[v2], xformed[v2 + 1], xformed[v2 + 2]
                    );
                  }
                }
              }
              face = [];
            };
            for (let k = 0; k < cidx.length; k++) {
              const iv = cidx[k];
              if (iv < 0) flushFace();
              else face.push(iv);
            }
            flushFace();
          }
        }
      }
      for (const child of node.fields.children || []) walk(child, curMat, depth + 1);
    } finally {
      activeWalkNodes.delete(node);
    }
  };

  for (const r of roots) walk(r, m4Identity(), 0);

  // KiCad VRML scales to meters (0.00254 * 0.1in). If total span < 2.0, convert meters -> mm (*1000).
  let minx = Infinity, maxx = -Infinity, miny = Infinity, maxy = -Infinity;
  for (const b of buckets.values()) {
    for (let k = 0; k < b.coords.length; k += 3) {
      if (b.coords[k] < minx) minx = b.coords[k]; if (b.coords[k] > maxx) maxx = b.coords[k];
      if (b.coords[k + 1] < miny) miny = b.coords[k + 1]; if (b.coords[k + 1] > maxy) maxy = b.coords[k + 1];
    }
  }
  const span = Math.max(maxx - minx, maxy - miny);
  const scaleToMm = (Number.isFinite(span) && span > 0 && span < 2.5) ? 1000.0 : 1.0;

  const rawMeshes = [];
  let idx = 0;
  for (const b of buckets.values()) {
    if (b.coords.length < 9) continue;
    const positions = new Float32Array(b.coords.length);
    for (let k = 0; k < b.coords.length; k++) positions[k] = b.coords[k] * scaleToMm;
    rawMeshes.push({
      name: `VRML_Material_${++idx}`,
      refdes: '',
      color: b.color,
      positions,
    });
  }
  return finalize3dModel(rawMeshes, 'VRML', fileName, {
    spec: 'VRML 2.0 (VRML97)',
    unitScaleApplied: scaleToMm,
  });
}

// ── 7B.5 U3D (ECMA-363) & 3D-PDF Parser ─────────────────────────────────────
function parseU3dBuffer(uint8, fileName, formatLabel = 'U3D') {
  const dv = new DataView(uint8.buffer, uint8.byteOffset, uint8.byteLength);
  if (uint8.length < 12 || dv.getUint32(0, true) !== 0x00443355) {
    throw new Error(`Invalid U3D header in ${fileName}`);
  }

  const MAX_U3D_FACES = 5_000_000;
  const pad4 = (n) => Math.ceil(n / 4) * 4;
  const getMaxPlausibleU3dFaces = (tailLength, posCount) => {
    const safeTail = Math.max(0, tailLength);
    if (posCount >= 2) {
      const minBitsPerFace = 3 * Math.min(Math.log2(posCount), 14);
      return Math.min(MAX_U3D_FACES, Math.floor((safeTail * 8 + 64) / minBitsPerFace) + 1);
    }
    return Math.min(MAX_U3D_FACES, safeTail * 8 + 64);
  };

  const readStr = (buf, off) => {
    if (off + 2 > buf.length) return { s: '', next: buf.length };
    const slen = new DataView(buf.buffer, buf.byteOffset + off, 2).getUint16(0, true);
    const end = Math.min(buf.length, off + 2 + slen);
    const s = new TextDecoder('utf-8').decode(buf.subarray(off + 2, end));
    return { s, next: end };
  };

  // ECMA-363 Section 9.10.2 BitStreamCompressedX arithmetic decoder
  const decodeU3dFaces = (tail, faceCount, posCount) => {
    const maxAllowedFaces = getMaxPlausibleU3dFaces(tail.length, posCount);
    if (!Number.isSafeInteger(faceCount) || faceCount < 0 || faceCount > maxAllowedFaces) {
      throw new Error(`Invalid U3D face count (${faceCount}) in ${fileName}; exceeds limit (${maxAllowedFaces})`);
    }
    const wordCount = Math.ceil(tail.length / 4) + 2;
    const words = new Uint32Array(wordCount);
    for (let i = 0; i < tail.length; i += 4) {
      let w = 0;
      for (let b = 0; b < 4 && i + b < tail.length; b++) w |= (tail[i + b] << (b * 8));
      words[i >> 2] = w >>> 0;
    }
    let bp = 0, hi = 0xffff, lo = 0x0000, uf = 0;
    const hist = [1]; // [escape, sym0, sym1, ...]
    let histTotal = 1;

    const bitAt = (p) => {
      const wi = p >>> 5;
      return wi < words.length ? ((words[wi] >>> (p & 31)) & 1) : 0;
    };
    const readU32Raw = () => {
      let v = 0;
      for (let i = 0; i < 32; i++) v |= (bitAt(bp + i) << i);
      bp += 32;
      return v >>> 0;
    };
    const read16 = () => {
      let c = bitAt(bp);
      const p = bp + 1 + uf;
      for (let i = 0; i < 15; i++) c = (c << 1) | bitAt(p + i);
      return c;
    };
    const readComp = (staticRange) => {
      if (staticRange === 1) return 0;
      if (staticRange === 0 && histTotal === 1) {
        const raw = readU32Raw();
        if (raw < 4096) {
          while (hist.length <= raw + 1) hist.push(0);
          hist[raw + 1] += 1;
          hist[0] += 1; // ECMA-363 AddSymbol increments escape count
          histTotal += 2;
        }
        return raw;
      }
      const code = read16();
      const range = hi - lo + 1;
      let sym = 0, cl = 0, ch = 1, tot = staticRange;
      if (staticRange > 0) {
        sym = Math.floor(((code - lo + 1) * tot - 1) / range);
        if (sym < 0) sym = 0;
        if (sym >= tot) sym = tot - 1;
        cl = sym; ch = sym + 1;
      } else {
        tot = histTotal;
        const cum = Math.floor(((code - lo + 1) * tot - 1) / range);
        let acc = 0;
        for (let i = 0; i < hist.length; i++) {
          if (acc + hist[i] > cum) {
            sym = i; cl = acc; ch = acc + hist[i];
            break;
          }
          acc += hist[i];
        }
      }
      hi = lo + Math.floor((range * ch) / tot) - 1;
      lo = lo + Math.floor((range * cl) / tot);
      for (let step = 0; step < 32; step++) {
        if ((hi & 0x8000) === (lo & 0x8000)) {
          bp += 1 + uf;
          uf = 0;
          hi = ((hi << 1) & 0xffff) | 1;
          lo = (lo << 1) & 0xffff;
        } else if ((lo & 0x4000) && !(hi & 0x4000)) {
          uf++;
          hi = ((hi & 0x3fff) << 1) | 0x8001;
          lo = (lo & 0x3fff) << 1;
        } else {
          break;
        }
      }
      if (staticRange === 0) {
        if (sym === 0) {
          const raw = readU32Raw();
          if (raw < 4096) {
            while (hist.length <= raw + 1) hist.push(0);
            hist[raw + 1] += 1;
            hist[0] += 1;
            histTotal += 2;
          }
          return raw;
        }
        hist[sym] += 1;
        histTotal += 1;
        return sym - 1;
      }
      return sym;
    };

    const indices = new Uint32Array(faceCount * 3);
    for (let f = 0; f < faceCount; f++) {
      readComp(0); // ShadingID
      indices[f * 3]     = readComp(posCount);
      indices[f * 3 + 1] = readComp(posCount);
      indices[f * 3 + 2] = readComp(posCount);
    }
    return indices;
  };

  const nodes = Object.create(null);     // name -> { parent, matrix, resourceName }
  const materials = Object.create(null); // matName -> [r,g,b,a]
  const shaders = Object.create(null);   // shaderName -> matName
  const modelShaders = Object.create(null); // nodeName -> shaderName
  const meshData = Object.create(null);  // meshName -> { positions, indices }

  let pos = 0;
  while (pos + 12 <= uint8.length) {
    const btype = dv.getUint32(pos, true);
    const dsize = dv.getUint32(pos + 4, true);
    const msize = dv.getUint32(pos + 8, true);
    const dStart = pos + 12;
    const dEnd = dStart + dsize;
    if (dEnd > uint8.length) break;
    const nextPos = dStart + pad4(dsize) + pad4(msize);
    if (nextPos <= pos) break;
    const block = uint8.subarray(dStart, dEnd);
    const bdv = new DataView(block.buffer, block.byteOffset, block.byteLength);

    if (btype === 0xffffff14 && dsize >= 16) {
      // Modifier Chain: parse sub-blocks inside chain
      const { s: chainName, next: n1 } = readStr(block, 0);
      if (n1 + 8 <= block.length) {
        const chainType = bdv.getUint32(n1, true); // 0=Node, 1=ModelResource, 2=Texture
        // Pad to 4-byte boundary after chainAttributes + padding
        let off = pad4(n1 + 8);
        const rawModCount = off + 4 <= block.length ? bdv.getUint32(off, true) : 0;
        off += 4;
        const maxMods = off < block.length ? Math.floor((block.length - off) / 12) : 0;
        const modCount = Math.min(rawModCount, maxMods);
        for (let m = 0; m < modCount && off + 12 <= block.length; m++) {
          const subType = bdv.getUint32(off, true);
          const subDsize = bdv.getUint32(off + 4, true);
          const subMsize = bdv.getUint32(off + 8, true);
          const subStart = off + 12;
          if (subStart + subDsize > block.length) break;
          const nextOff = subStart + pad4(subDsize) + pad4(subMsize);
          if (nextOff <= off) break;
          const subBuf = block.subarray(subStart, subStart + subDsize);
          const sdv = new DataView(subBuf.buffer, subBuf.byteOffset, subBuf.byteLength);
          if ((subType === 0xffffff21 || subType === 0xffffff22) && subBuf.length >= 6) {
            // Group Node (0xFFFFFF21) or Model Node (0xFFFFFF22)
            const r1 = readStr(subBuf, 0);
            let so = r1.next;
            const parentCnt = so + 4 <= subBuf.length ? sdv.getUint32(so, true) : 0;
            so += 4;
            let parentName = '';
            let mat = m4Identity();
            if (parentCnt > 0 && so + 2 <= subBuf.length) {
              const rp = readStr(subBuf, so);
              parentName = rp.s;
              so = rp.next;
              if (so + 64 <= subBuf.length) {
                mat = new Float64Array(16);
                for (let k = 0; k < 16; k++) mat[k] = sdv.getFloat32(so + k * 4, true);
                so += 64;
              }
            }
            let resName = '';
            if (subType === 0xffffff22 && so + 2 <= subBuf.length) {
              resName = readStr(subBuf, so).s;
            }
            nodes[r1.s] = { name: r1.s, parent: parentName, matrix: mat, resourceName: resName, isModel: subType === 0xffffff22 };
          } else if (subType === 0xffffff45 && subBuf.length >= 12) {
            // Shading Modifier: maps node -> shader name
            const r1 = readStr(subBuf, 0);
            let so = r1.next + 8; // chainIndex + shadingAttributes
            const listCnt = so + 4 <= subBuf.length ? sdv.getUint32(so, true) : 0;
            so += 4;
            if (listCnt > 0 && so + 4 <= subBuf.length) {
              const shCnt = sdv.getUint32(so, true);
              so += 4;
              if (shCnt > 0 && so + 2 <= subBuf.length) {
                modelShaders[r1.s] = readStr(subBuf, so).s;
              }
            }
          }
          if (nextOff >= block.length) break;
          off = nextOff;
        }
        void chainName; void chainType;
      }
    } else if (btype === 0xffffff53 && dsize >= 16) {
      // Lit Texture Shader -> Material name
      const r1 = readStr(block, 0);
      // Scan for material name at end of shader block (after fixed attributes)
      // In ECMA-363 9.8.3: name, attrs(4), alphaRef(4), alphaFunc(4), blendFunc(4), renderPass(4), shaderChannels(4), alphaChannels(4), matName
      const matOff = r1.next + 28;
      if (matOff + 2 <= block.length) {
        shaders[r1.s] = readStr(block, matOff).s;
      }
    } else if (btype === 0xffffff54 && dsize >= 40) {
      // Material Resource: name, attrs(4), ambient(12), diffuse(12), specular(12), emissive(12), reflectivity(4), opacity(4)
      const r1 = readStr(block, 0);
      const o = r1.next + 4;
      if (o + 56 <= block.length) {
        const dr = bdv.getFloat32(o + 12, true);
        const dg = bdv.getFloat32(o + 16, true);
        const db = bdv.getFloat32(o + 20, true);
        const op = bdv.getFloat32(o + 52, true);
        materials[r1.s] = [
          Math.max(0, Math.min(1, dr)),
          Math.max(0, Math.min(1, dg)),
          Math.max(0, Math.min(1, db)),
          Math.max(0.05, Math.min(1, Number.isFinite(op) ? op : 1)),
        ];
      }
    } else if (btype === 0xffffff3b && dsize >= 32) {
      // CLOD Base Mesh Continuation
      const r1 = readStr(block, 0);
      let o = r1.next;
      if (o + 28 <= block.length) {
        const faceCount = bdv.getUint32(o + 4, true);
        const posCount = bdv.getUint32(o + 8, true);
        const normCount = bdv.getUint32(o + 12, true);
        const diffCount = bdv.getUint32(o + 16, true);
        const specCount = bdv.getUint32(o + 20, true);
        const texCount = bdv.getUint32(o + 24, true);
        o += 28;
        if (posCount > 0 && faceCount > 0 && o + posCount * 12 <= block.length) {
          const faceOffset = o + posCount * 12 + normCount * 12 + diffCount * 16 + specCount * 16 + texCount * 16;
          if (Number.isSafeInteger(faceOffset) && faceOffset < block.length) {
            const maxAllowedFaces = getMaxPlausibleU3dFaces(block.length - faceOffset, posCount);
            if (faceCount > maxAllowedFaces) {
              throw new Error(`U3D mesh "${r1.s || 'unnamed'}" face count (${faceCount}) exceeds limit (${maxAllowedFaces}) in ${fileName}`);
            }
            const positions = new Float32Array(posCount * 3);
            for (let i = 0; i < posCount * 3; i++) positions[i] = bdv.getFloat32(o + i * 4, true);
            const indices = decodeU3dFaces(block.subarray(faceOffset), faceCount, posCount);
            meshData[r1.s] = { positions, indices };
          }
        }
      }
    }

    if (nextPos >= uint8.length) break;
    pos = nextPos;
  }

  // Compute world matrix & ancestor RefDes for each model node
  const getWorldInfo = (name) => {
    const chain = [];
    const seen = new Set();
    let cur = name;
    while (cur && nodes[cur] && !seen.has(cur)) {
      seen.add(cur);
      chain.push(nodes[cur]);
      cur = nodes[cur].parent;
    }
    let mat = m4Identity();
    let refdes = '';
    let isBoard = false;
    for (let i = chain.length - 1; i >= 0; i--) {
      mat = m4Multiply(mat, chain[i].matrix);
      if (/^Board$/i.test(chain[i].name)) isBoard = true;
      if (!refdes) {
        const cand = cleanRefdesCandidate(chain[i].name);
        if (cand) refdes = cand;
      }
    }
    if (!refdes) {
      const stripped = String(name || '').replace(/^n_/, '').replace(/_\d+$/, '');
      refdes = cleanRefdesCandidate(stripped);
    }
    return { mat, refdes, isBoard };
  };

  const rawMeshes = [];
  const usedMeshNames = new Set();
  for (const node of Object.values(nodes)) {
    if (!node.isModel) continue;
    const md = meshData[node.resourceName] || meshData[node.name];
    if (!md) continue;
    usedMeshNames.add(node.resourceName || node.name);
    const { mat, refdes, isBoard } = getWorldInfo(node.name);
    const nVerts = md.positions.length / 3;
    const xPos = new Float32Array(md.positions.length);
    for (let i = 0; i < nVerts; i++) {
      const p = m4TransformPoint(mat, md.positions[i * 3], md.positions[i * 3 + 1], md.positions[i * 3 + 2]);
      xPos[i * 3] = p[0]; xPos[i * 3 + 1] = p[1]; xPos[i * 3 + 2] = p[2];
    }
    const shName = modelShaders[node.name] || modelShaders[node.resourceName] || ('s_' + node.name.replace(/^n_/, ''));
    const matName = shaders[shName] || ('m_' + node.name.replace(/^n_/, ''));
    const color = materials[matName] || (isBoard ? [0.12, 0.42, 0.24, 1] : [0.68, 0.72, 0.76, 1]);
    rawMeshes.push({
      name: refdes || node.name,
      refdes: isBoard ? '' : refdes,
      color,
      positions: xPos,
      indices: md.indices,
      isBoard,
    });
  }

  // Fallback for any standalone meshes not referenced by Model Nodes
  for (const [mName, md] of Object.entries(meshData)) {
    if (usedMeshNames.has(mName)) continue;
    const refdes = cleanRefdesCandidate(mName);
    const matName = 'm_' + mName.replace(/^n_/, '');
    rawMeshes.push({
      name: refdes || mName,
      refdes,
      color: materials[matName] || [0.68, 0.72, 0.76, 1],
      positions: md.positions,
      indices: md.indices,
      isBoard: /Body/i.test(mName),
    });
  }

  return finalize3dModel(rawMeshes, formatLabel, fileName, {
    spec: 'ECMA-363 Universal 3D',
    meshBlocks: Object.keys(meshData).length,
    materialsFound: Object.keys(materials).length,
  });
}

async function parse3dPdfFile(buffer, fileName) {
  const bytes = new Uint8Array(buffer);
  const latin = new TextDecoder('latin1').decode(bytes);
  // Locate PDF streams that decompress to U3D ("U3D\0") or raw U3D
  const streamRe = /stream\r?\n/g;
  let m;
  let foundPrc = false;
  const budget = createDecompressionBudget(MAX_DECOMPRESSED_BYTES);
  let decompressedStreams = 0;
  while ((m = streamRe.exec(latin)) !== null) {
    const start = m.index + m[0].length;
    const end = latin.indexOf('endstream', start);
    if (end <= start) continue;
    let endTrim = end;
    while (endTrim > start && (bytes[endTrim - 1] === 10 || bytes[endTrim - 1] === 13)) endTrim--;
    const chunk = bytes.subarray(start, endTrim);
    if (chunk.length >= 4 && chunk[0] === 0x55 && chunk[1] === 0x33 && chunk[2] === 0x44 && chunk[3] === 0x00) {
      return parseU3dBuffer(chunk, fileName, '3D-PDF');
    }
    if (chunk.length >= 4 && chunk[0] === 0x50 && chunk[1] === 0x52 && chunk[2] === 0x43) {
      foundPrc = true;
    }
    // Try zlib/deflate decompression if header looks like zlib (0x78 ...)
    if (chunk.length > 16 && chunk[0] === 0x78) {
      if (decompressedStreams >= MAX_PDF_DECOMPRESSED_STREAMS) {
        throw createResourceLimitError(
          `3D PDF (${fileName}) exceeds maximum decompressed stream count (${MAX_PDF_DECOMPRESSED_STREAMS}).`
        );
      }
      decompressedStreams++;
      try {
        const dec = await decompressStreamBytes(chunk, 'deflate', budget, `3D PDF (${fileName})`);
        if (dec.length >= 12 && dec[0] === 0x55 && dec[1] === 0x33 && dec[2] === 0x44 && dec[3] === 0x00) {
          return parseU3dBuffer(dec, fileName, '3D-PDF');
        }
        if (dec.length >= 4 && dec[0] === 0x50 && dec[1] === 0x52 && dec[2] === 0x43) {
          foundPrc = true;
        }
      } catch (err) {
        if (isResourceLimitError(err)) throw err;
      }
    }
  }
  if (foundPrc) {
    throw new Error(`3D PDF (${fileName}) uses PRC geometry encoding; export as U3D 3D-PDF, GLB, or STEP for full 3D rendering.`);
  }
  throw new Error(`No embedded U3D 3D stream found in PDF: ${fileName}`);
}

// ── 7B.6 IDFv3 (.emn + optional .emp) Parser ────────────────────────────────
function parseIdf3Files(emnText, empText, fileName) {
  const tokenizeIdf = (line) => {
    const out = [];
    const re = /"([^"]*)"|(\S+)/g;
    let m;
    while ((m = re.exec(line)) !== null) out.push(m[1] !== undefined ? m[1] : m[2]);
    return out;
  };

  // Parse .emp library shapes (packageName -> { height, outline: [[x,y], ...] })
  const empLib = Object.create(null);
  if (empText) {
    let sec = '', curPkg = null, curH = 1.5, curPts = [];
    for (const raw of empText.split(/\r?\n/)) {
      const line = raw.trim();
      if (!line || line.startsWith('#')) continue;
      if (line.startsWith('.ELECTRICAL') || line.startsWith('.MECHANICAL')) {
        sec = 'LIB'; curPkg = null; curPts = [];
      } else if (line.startsWith('.END_ELECTRICAL') || line.startsWith('.END_MECHANICAL')) {
        if (curPkg && curPts.length >= 3) empLib[curPkg] = { height: curH, outline: curPts };
        sec = ''; curPkg = null; curPts = [];
      } else if (sec === 'LIB') {
        const t = tokenizeIdf(line);
        if (!curPkg && t.length >= 4) {
          curPkg = `${t[0]}|${t[1]}`;
          const scale = /^THOU$/i.test(t[2]) ? 0.0254 : 1.0;
          curH = (parseFloat(t[3]) || 1.5) * scale;
          empLib[t[0]] = empLib[t[0]] || { height: curH, outline: curPts };
        } else if (t.length >= 4) {
          curPts.push([parseFloat(t[1]) || 0, parseFloat(t[2]) || 0]);
        }
      }
    }
  }

  let unitScale = 1.0;
  let boardThickness = 1.6;
  const boardOutline = [];
  const holes = [];
  const placements = [];
  const meta = {};

  let sec = '';
  let hdrLine = 0;
  let placeBuf = null;
  for (const raw of emnText.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    if (line.startsWith('.END_')) { sec = ''; continue; }
    if (line.startsWith('.HEADER')) { sec = 'HEADER'; hdrLine = 0; continue; }
    if (line.startsWith('.BOARD_OUTLINE')) { sec = 'BOARD'; continue; }
    if (line.startsWith('.DRILLED_HOLES')) { sec = 'HOLES'; continue; }
    if (line.startsWith('.PLACEMENT')) { sec = 'PLACEMENT'; placeBuf = null; continue; }
    if (line.startsWith('.')) { sec = 'OTHER'; continue; }

    const t = tokenizeIdf(line);
    if (sec === 'HEADER') {
      hdrLine++;
      if (hdrLine === 1 && t.length >= 3) { meta.idfVersion = t[1]; meta.generator = t[2]; }
      if (hdrLine === 2 && t.length >= 2) {
        meta.boardName = t[0];
        if (/^THOU$/i.test(t[1])) unitScale = 0.0254;
      }
    } else if (sec === 'BOARD') {
      if (t.length === 1) {
        boardThickness = (parseFloat(t[0]) || 1.6) * unitScale;
      } else if (t.length >= 4 && t[0] === '0') {
        boardOutline.push([parseFloat(t[1]) * unitScale, parseFloat(t[2]) * unitScale]);
      }
    } else if (sec === 'HOLES') {
      if (t.length >= 5) {
        holes.push({
          dia: (parseFloat(t[0]) || 1) * unitScale,
          x: (parseFloat(t[1]) || 0) * unitScale,
          y: (parseFloat(t[2]) || 0) * unitScale,
          type: t[3],
          refdes: cleanRefdesCandidate(t[4]),
        });
      }
    } else if (sec === 'PLACEMENT') {
      if (!placeBuf && t.length >= 3) {
        placeBuf = { pkg: t[0], part: t[1], refdes: t[2] };
      } else if (placeBuf && t.length >= 5) {
        placements.push({
          ...placeBuf,
          x: (parseFloat(t[0]) || 0) * unitScale,
          y: (parseFloat(t[1]) || 0) * unitScale,
          z: (parseFloat(t[2]) || 0) * unitScale,
          rot: parseFloat(t[3]) || 0,
          side: /BOT/i.test(t[4]) ? 'bottom' : 'top',
        });
        placeBuf = null;
      }
    }
  }

  const extrudePolygon = (pts2d, z0, z1) => {
    const clean = pts2d.slice();
    if (clean.length > 2) {
      const f = clean[0], l = clean[clean.length - 1];
      if (Math.hypot(f[0] - l[0], f[1] - l[1]) < 1e-6) clean.pop();
    }
    if (clean.length < 3) return null;
    const topPts = clean.map((p) => [p[0], p[1], z1]);
    const tris = triangulatePolygon3D(topPts);
    const coords = [];
    // Top cap
    for (let i = 0; i < tris.length; i += 3) {
      const a = clean[tris[i]], b = clean[tris[i + 1]], c = clean[tris[i + 2]];
      coords.push(a[0], a[1], z1, b[0], b[1], z1, c[0], c[1], z1);
    }
    // Bottom cap (reversed)
    for (let i = 0; i < tris.length; i += 3) {
      const a = clean[tris[i]], b = clean[tris[i + 2]], c = clean[tris[i + 1]];
      coords.push(a[0], a[1], z0, b[0], b[1], z0, c[0], c[1], z0);
    }
    // Side walls
    for (let i = 0; i < clean.length; i++) {
      const a = clean[i], b = clean[(i + 1) % clean.length];
      coords.push(
        a[0], a[1], z0, b[0], b[1], z0, b[0], b[1], z1,
        a[0], a[1], z0, b[0], b[1], z1, a[0], a[1], z1
      );
    }
    return new Float32Array(coords);
  };

  const rawMeshes = [];
  if (boardOutline.length >= 3) {
    const pos = extrudePolygon(boardOutline, 0, boardThickness);
    if (pos) {
      rawMeshes.push({
        name: meta.boardName || 'Board',
        refdes: '',
        color: [0.11, 0.42, 0.24, 1.0],
        positions: pos,
        isBoard: true,
      });
    }
  }

  // Render drilled holes as metallic rings
  for (const h of holes) {
    const r = Math.max(0.25, h.dia * 0.5);
    const segs = 16;
    const pts = [];
    for (let k = 0; k < segs; k++) {
      const ang = (k / segs) * Math.PI * 2;
      pts.push([h.x + Math.cos(ang) * r, h.y + Math.sin(ang) * r]);
    }
    const pos = extrudePolygon(pts, -0.08, boardThickness + 0.08);
    if (pos) {
      rawMeshes.push({
        name: h.refdes || `Hole_${h.type}`,
        refdes: h.refdes,
        packageName: `${h.type} Ø${h.dia.toFixed(2)}mm`,
        color: h.type === 'PTH' ? [0.85, 0.72, 0.34, 1.0] : [0.55, 0.58, 0.62, 1.0],
        positions: pos,
      });
    }
  }

  // Render placed components (from .emp outline or fallback 1.2x0.8mm box)
  for (const pl of placements) {
    const lib = empLib[`${pl.pkg}|${pl.part}`] || empLib[pl.pkg];
    const h = lib?.height || 1.2;
    const basePts = lib?.outline?.length >= 3 ? lib.outline : [[-0.6, -0.4], [0.6, -0.4], [0.6, 0.4], [-0.6, 0.4]];
    const rad = (pl.rot * Math.PI) / 180;
    const cs = Math.cos(rad), sn = Math.sin(rad);
    const pts = basePts.map(([lx, ly]) => [pl.x + lx * cs - ly * sn, pl.y + lx * sn + ly * cs]);
    const z0 = pl.side === 'bottom' ? -h - pl.z : boardThickness + pl.z;
    const z1 = pl.side === 'bottom' ? -pl.z : boardThickness + pl.z + h;
    const pos = extrudePolygon(pts, z0, z1);
    if (pos) {
      rawMeshes.push({
        name: pl.refdes || pl.pkg,
        refdes: cleanRefdesCandidate(pl.refdes),
        packageName: pl.pkg,
        color: [0.22, 0.24, 0.28, 1.0],
        positions: pos,
      });
    }
  }

  const notes = [];
  if (!placements.length) {
    notes.push('IDFv3 file contains board outline & drilled holes only (no .PLACEMENT entries).');
  }
  return finalize3dModel(rawMeshes, 'IDFv3', fileName, {
    ...meta,
    boardThicknessMm: roundNum(boardThickness, 3),
    drilledHoles: holes.length,
    placements: placements.length,
  }, notes);
}

// ── 7B.7 OpenCASCADE BREP & XAO Parser ──────────────────────────────────────
function parseBrepText(text, fileName, formatLabel = 'BREP', extraMeta = {}) {
  const lines = text.split(/\r?\n/);
  let li = 0;
  const nextLine = () => (li < lines.length ? lines[li++] : null);
  const nextNonEmpty = () => {
    while (li < lines.length) {
      const s = lines[li++].trim();
      if (s) return s;
    }
    return null;
  };

  const locations = [null]; // 1-based
  const curves = [null];    // 1-based
  const tshapes = [null];   // stored 1..N in reverse order (BREP TShapes N down to 1)
  let tshapeTotal = 0;

  while (li < lines.length) {
    const raw = lines[li++].trim();
    if (!raw) continue;
    if (raw.startsWith('Locations ')) {
      const cnt = parseInt(raw.split(/\s+/)[1], 10) || 0;
      if (cnt < 0 || cnt > MAX_3D_ACCESSOR_ELEMENTS) {
        throw new Error(`BREP Locations count (${cnt}) exceeds maximum allowed (${MAX_3D_ACCESSOR_ELEMENTS})`);
      }
      for (let i = 1; i <= cnt; i++) {
        const typ = nextNonEmpty();
        if (!typ) break;
        if (typ === '1') {
          const l0 = nextNonEmpty();
          const l1 = nextNonEmpty();
          const l2 = nextNonEmpty();
          if (!l0 || !l1 || !l2) break;
          const r0 = l0.split(/\s+/).map(Number);
          const r1 = l1.split(/\s+/).map(Number);
          const r2 = l2.split(/\s+/).map(Number);
          // Column-major 4x4 from 3x4 row-major
          locations[i] = new Float64Array([
            r0[0], r1[0], r2[0], 0,
            r0[1], r1[1], r2[1], 0,
            r0[2], r1[2], r2[2], 0,
            r0[3], r1[3], r2[3], 1,
          ]);
        } else if (typ === '2') {
          const lToks = nextNonEmpty();
          if (!lToks) break;
          const toks = lToks.split(/\s+/).map(Number);
          let m = m4Identity();
          for (let k = 0; k + 1 < toks.length && toks[k] !== 0; k += 2) {
            const lm = locations[toks[k]];
            const pow = toks[k + 1] || 1;
            if (lm && pow > 0) {
              if (!Number.isInteger(pow) || pow > MAX_3D_MATRIX_POWER) {
                throw new Error(`BREP location power (${pow}) exceeds maximum allowed (${MAX_3D_MATRIX_POWER})`);
              }
              let base = lm;
              let exp = pow;
              while (exp > 0) {
                if (exp & 1) m = m4Multiply(m, base);
                exp >>= 1;
                if (exp > 0) base = m4Multiply(base, base);
              }
            }
          }
          locations[i] = m;
        } else {
          locations[i] = m4Identity();
        }
      }
    } else if (raw.startsWith('Curves ')) {
      const cnt = parseInt(raw.split(/\s+/)[1], 10) || 0;
      if (cnt < 0 || cnt > MAX_3D_ACCESSOR_ELEMENTS) {
        throw new Error(`BREP Curves count (${cnt}) exceeds maximum allowed (${MAX_3D_ACCESSOR_ELEMENTS})`);
      }
      for (let i = 1; i <= cnt; i++) {
        const cLine = nextNonEmpty();
        if (!cLine) break;
        const p = cLine.split(/\s+/).map(Number);
        const ct = p[0];
        if (ct === 1) {
          // Line: ox oy oz dx dy dz
          curves[i] = { type: 1, o: [p[1], p[2], p[3]], d: [p[4], p[5], p[6]] };
        } else if (ct === 2) {
          // Circle: ox oy oz nx ny nz xx xy xz yx yy yz r
          curves[i] = { type: 2, o: [p[1], p[2], p[3]], x: [p[7], p[8], p[9]], y: [p[10], p[11], p[12]], r: p[13] };
        } else if (ct === 3) {
          // Ellipse: ox oy oz nx ny nz xx xy xz yx yy yz rMaj rMin
          curves[i] = { type: 3, o: [p[1], p[2], p[3]], x: [p[7], p[8], p[9]], y: [p[10], p[11], p[12]], r1: p[13], r2: p[14] };
        } else {
          curves[i] = { type: ct };
          // Skip multi-line BSpline/Bezier curve definitions if needed
          if (ct === 7 || ct === 6) {
            // Heuristic: advance until next curve or section header
            while (li < lines.length) {
              const pk = lines[li].trim();
              if (!pk || /^(?:Polygon|Surfaces|Triangulations|TShapes|\d\s)/.test(pk)) break;
              li++;
            }
          }
        }
      }
    } else if (raw.startsWith('TShapes ')) {
      const readSubshapes = () => {
        const subs = [];
        while (li < lines.length) {
          const line = lines[li++].trim();
          if (!line) continue;
          const toks = line.split(/\s+/);
          let done = false;
          for (let k = 0; k < toks.length; k++) {
            const s = toks[k];
            if (s === '*') { done = true; break; }
            if (k + 1 < toks.length) {
              subs.push({ sign: s[0] === '-' ? -1 : 1, id: parseInt(s.slice(1), 10), loc: parseInt(toks[k + 1], 10) || 0 });
              k++;
            }
          }
          if (done) break;
        }
        return subs;
      };
      tshapeTotal = parseInt(raw.split(/\s+/)[1], 10) || 0;
      if (tshapeTotal < 0 || tshapeTotal > MAX_3D_ACCESSOR_ELEMENTS) {
        throw new Error(`BREP TShapes count (${tshapeTotal}) exceeds maximum allowed (${MAX_3D_ACCESSOR_ELEMENTS})`);
      }
      for (let idx = tshapeTotal; idx >= 1; idx--) {
        const kind = nextNonEmpty();
        if (!kind) break;
        const shape = { kind, subs: [] };
        if (kind === 'Ve') {
          nextNonEmpty(); // tolerance
          const xyzLine = nextNonEmpty();
          if (!xyzLine) break;
          const xyz = xyzLine.split(/\s+/).map(Number);
          shape.pt = [xyz[0] || 0, xyz[1] || 0, xyz[2] || 0];
          while (li < lines.length) {
            const l = lines[li++].trim();
            if (l === '*' || l.endsWith(' *')) break;
          }
        } else if (kind === 'Ed') {
          nextNonEmpty(); // tol samePar sameRange degen
          while (li < lines.length) {
            const l = lines[li++].trim();
            if (l === '0') break;
            if (!shape.curve3d && l.startsWith('1 ')) {
              const toks = l.split(/\s+/).map(Number);
              shape.curve3d = { idx: toks[1], loc: toks[2], u0: toks[3], u1: toks[4] };
            }
          }
          nextNonEmpty(); // flags
          shape.subs = readSubshapes();
        } else if (kind === 'Fa') {
          const head = nextNonEmpty(); // natRestr tol surfIdx locIdx
          if (head) {
            const toks = head.split(/\s+/).map(Number);
            shape.surfIdx = toks[2]; shape.surfLoc = toks[3];
          }
          const maybeTri = nextNonEmpty(); // '2' (triangulation) or flags
          if (maybeTri && maybeTri.startsWith('2 ')) {
            nextNonEmpty(); // flags
          }
          shape.subs = readSubshapes();
        } else {
          // Wi, Sh, So, CS, Co
          nextNonEmpty(); // flags
          shape.subs = readSubshapes();
        }
        tshapes[idx] = shape;
      }
      break;
    }
  }

  const evalEdgePoints = (edgeShape, sign, worldMat) => {
    const cinfo = edgeShape.curve3d;
    const curve = cinfo ? curves[cinfo.idx] : null;
    const cMat = cinfo && cinfo.loc && locations[cinfo.loc] ? m4Multiply(worldMat, locations[cinfo.loc]) : worldMat;
    if (curve && (curve.type === 2 || curve.type === 3)) {
      const span = Math.abs(cinfo.u1 - cinfo.u0);
      const segs = Math.max(4, Math.min(18, Math.ceil((span / (Math.PI * 2)) * 18)));
      const pts = [];
      for (let k = 0; k < segs; k++) {
        const t = k / segs;
        const u = sign > 0 ? cinfo.u0 + t * (cinfo.u1 - cinfo.u0) : cinfo.u1 - t * (cinfo.u1 - cinfo.u0);
        const cu = Math.cos(u), su = Math.sin(u);
        const r1 = curve.type === 2 ? curve.r : curve.r1;
        const r2 = curve.type === 2 ? curve.r : curve.r2;
        const lx = curve.o[0] + r1 * cu * curve.x[0] + r2 * su * curve.y[0];
        const ly = curve.o[1] + r1 * cu * curve.x[1] + r2 * su * curve.y[1];
        const lz = curve.o[2] + r1 * cu * curve.x[2] + r2 * su * curve.y[2];
        pts.push(m4TransformPoint(cMat, lx, ly, lz));
      }
      return pts;
    }
    // Line or generic: use first vertex of edge
    const vSub = sign > 0 ? edgeShape.subs[0] : (edgeShape.subs[1] || edgeShape.subs[0]);
    if (vSub && tshapes[vSub.id]?.pt) {
      const vm = vSub.loc && locations[vSub.loc] ? m4Multiply(worldMat, locations[vSub.loc]) : worldMat;
      const vp = tshapes[vSub.id].pt;
      return [m4TransformPoint(vm, vp[0], vp[1], vp[2])];
    }
    if (curve && curve.type === 1) {
      const u = sign > 0 ? cinfo.u0 : cinfo.u1;
      return [m4TransformPoint(cMat, curve.o[0] + u * curve.d[0], curve.o[1] + u * curve.d[1], curve.o[2] + u * curve.d[2])];
    }
    return [];
  };

  const coords = [];
  let visitedShapes = 0;
  const visitShape = (id, mat, depth = 0) => {
    if (depth > 16) return;
    if (++visitedShapes > MAX_3D_NODE_VISITS) {
      throw new Error(`BREP shape hierarchy exceeds maximum node visits (${MAX_3D_NODE_VISITS})`);
    }
    const sh = tshapes[id];
    if (!sh) return;
    if (sh.kind === 'Fa') {
      // Tessellate outer wire (first wire subshape)
      const wSub = sh.subs.find((s) => tshapes[s.id]?.kind === 'Wi');
      if (!wSub) return;
      const wMat = wSub.loc && locations[wSub.loc] ? m4Multiply(mat, locations[wSub.loc]) : mat;
      const wire = tshapes[wSub.id];
      const loopPts = [];
      for (const eSub of wire.subs) {
        const edge = tshapes[eSub.id];
        if (!edge || edge.kind !== 'Ed') continue;
        const eMat = eSub.loc && locations[eSub.loc] ? m4Multiply(wMat, locations[eSub.loc]) : wMat;
        const pts = evalEdgePoints(edge, eSub.sign * wSub.sign, eMat);
        for (const p of pts) {
          const prev = loopPts[loopPts.length - 1];
          if (!prev || Math.hypot(p[0] - prev[0], p[1] - prev[1], p[2] - prev[2]) > 1e-5) {
            loopPts.push(p);
          }
        }
      }
      if (loopPts.length >= 3) {
        const first = loopPts[0], last = loopPts[loopPts.length - 1];
        if (Math.hypot(first[0] - last[0], first[1] - last[1], first[2] - last[2]) < 1e-5) loopPts.pop();
        if (loopPts.length >= 3) {
          const tris = triangulatePolygon3D(loopPts);
          for (let k = 0; k < tris.length; k += 3) {
            const a = loopPts[tris[k]], b = loopPts[tris[k + 1]], c = loopPts[tris[k + 2]];
            coords.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
          }
        }
      }
      return;
    }
    for (const sub of sh.subs) {
      const childMat = sub.loc && locations[sub.loc] ? m4Multiply(mat, locations[sub.loc]) : mat;
      visitShape(sub.id, childMat, depth + 1);
    }
  };

  if (tshapeTotal > 0) visitShape(1, m4Identity(), 0);

  return finalize3dModel(
    [{
      name: extraMeta.geometryName || fileName.replace(/\.[^.]+$/, ''),
      refdes: '',
      color: [0.38, 0.58, 0.48, 1.0],
      positions: new Float32Array(coords),
    }],
    formatLabel,
    fileName,
    {
      spec: formatLabel === 'XAO' ? 'SALOME XAO (Embedded BREP)' : 'OpenCASCADE BREP V1',
      tshapes: tshapeTotal,
      locations: locations.length - 1,
      ...extraMeta,
    },
    ['Analytic B-rep faces tessellated directly in browser memory; curved faces approximated via edge loops.']
  );
}

function parseXaoText(text, fileName) {
  const geomMatch = text.match(/<geometry[^>]*name="([^"]+)"/i);
  const authorMatch = text.match(/<XAO[^>]*author="([^"]+)"/i);
  const cdataStart = text.indexOf('<![CDATA[');
  const cdataEnd = text.indexOf(']]>', cdataStart);
  if (cdataStart < 0 || cdataEnd < 0) {
    throw new Error(`XAO file (${fileName}) does not contain embedded BREP CDATA.`);
  }
  const brepText = text.slice(cdataStart + 9, cdataEnd);
  return parseBrepText(brepText, fileName, 'XAO', {
    geometryName: geomMatch ? geomMatch[1] : '',
    generator: authorMatch ? authorMatch[1] : 'XAO',
  });
}

// ── 7B.8 STEP / STPZ (ISO-10303-21) Parser ──────────────────────────────────
function parseStepText(text, fileName, formatLabel = 'STEP') {
  const dataIdx = text.indexOf('DATA;');
  const endIdx = text.indexOf('ENDSEC;', dataIdx > 0 ? dataIdx : 0);
  const dataSec = dataIdx >= 0 ? text.slice(dataIdx + 5, endIdx > dataIdx ? endIdx : text.length) : text;

  // Header metadata
  const meta = { spec: 'ISO-10303-21 (AP214/AP203)' };
  const fnMatch = text.match(/FILE_NAME\(\s*'([^']*)'\s*,\s*'([^']*)'/);
  if (fnMatch) { meta.sourceName = fnMatch[1]; meta.createdAt = fnMatch[2]; }

  // Index entities: #id -> { type, rawArgs }
  const entities = Object.create(null);
  const entRe = /#(\d+)\s*=\s*([A-Z0-9_]+)\s*\(([\s\S]*?)\)\s*;/g;
  // Also handle complex entities like #191 = ( REPRESENTATION_RELATIONSHIP(...) ... );
  const complexRe = /#(\d+)\s*=\s*\(([\s\S]*?)\)\s*;/g;

  let m;
  while ((m = entRe.exec(dataSec)) !== null) {
    entities[m[1]] = { type: m[2], args: m[3] };
  }
  while ((m = complexRe.exec(dataSec)) !== null) {
    if (!entities[m[1]]) {
      entities[m[1]] = { type: 'COMPLEX', args: m[2] };
    }
  }

  const refsIn = (s) => {
    const out = [];
    const r = /#(\d+)/g;
    let mm;
    while ((mm = r.exec(s)) !== null) out.push(mm[1]);
    return out;
  };
  const numsIn = (s) => {
    const out = [];
    const r = /[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g;
    let mm;
    while ((mm = r.exec(s)) !== null) out.push(parseFloat(mm[0]));
    return out;
  };
  const strsIn = (s) => {
    const out = [];
    const r = /'([^']*)'/g;
    let mm;
    while ((mm = r.exec(s)) !== null) out.push(mm[1]);
    return out;
  };

  // Cached Cartesian points & directions & placements
  const ptCache = Object.create(null);
  const ptVisiting = new Set();
  const getPt = (id, depth = 0) => {
    if (ptCache[id]) return ptCache[id];
    if (depth > MAX_3D_RECURSION_DEPTH) {
      throw new Error(`STEP point reference exceeds maximum recursion depth (${MAX_3D_RECURSION_DEPTH})`);
    }
    if (ptVisiting.has(id)) {
      throw new Error(`STEP point reference contains a cycle at #${id}`);
    }
    const e = entities[id];
    if (!e) return [0, 0, 0];
    if (e.type === 'VERTEX_POINT') {
      ptVisiting.add(id);
      try {
        const r = refsIn(e.args);
        return (ptCache[id] = r.length ? getPt(r[0], depth + 1) : [0, 0, 0]);
      } finally {
        ptVisiting.delete(id);
      }
    }
    const inner = e.args.slice(e.args.indexOf('('));
    const n = numsIn(inner);
    return (ptCache[id] = [n[0] || 0, n[1] || 0, n[2] || 0]);
  };

  const getAxis2Mat = (id) => {
    const e = entities[id];
    if (!e || e.type !== 'AXIS2_PLACEMENT_3D') return m4Identity();
    const r = refsIn(e.args);
    const o = r[0] ? getPt(r[0]) : [0, 0, 0];
    let z = r[1] ? getPt(r[1]) : [0, 0, 1];
    let x = r[2] ? getPt(r[2]) : [1, 0, 0];
    const zl = Math.hypot(z[0], z[1], z[2]) || 1;
    z = [z[0] / zl, z[1] / zl, z[2] / zl];
    // Orthonormalize X against Z
    const dot = x[0] * z[0] + x[1] * z[1] + x[2] * z[2];
    x = [x[0] - dot * z[0], x[1] - dot * z[1], x[2] - dot * z[2]];
    const xl = Math.hypot(x[0], x[1], x[2]);
    if (xl < 1e-9) {
      x = Math.abs(z[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0];
      const d2 = x[0] * z[0] + x[1] * z[1] + x[2] * z[2];
      x = [x[0] - d2 * z[0], x[1] - d2 * z[1], x[2] - d2 * z[2]];
      const xl2 = Math.hypot(x[0], x[1], x[2]) || 1;
      x = [x[0] / xl2, x[1] / xl2, x[2] / xl2];
    } else {
      x = [x[0] / xl, x[1] / xl, x[2] / xl];
    }
    const y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]];
    return new Float64Array([
      x[0], x[1], x[2], 0,
      y[0], y[1], y[2], 0,
      z[0], z[1], z[2], 0,
      o[0], o[1], o[2], 1,
    ]);
  };

  // Extract colors: entityId -> [r,g,b,1]
  const colorByItem = Object.create(null);
  const resolveColor = (id, depth = 0) => {
    if (depth > 8 || !id || !entities[id]) return null;
    const e = entities[id];
    if (e.type === 'COLOUR_RGB') {
      const n = numsIn(e.args);
      return [n[0] || 0, n[1] || 0, n[2] || 0, 1];
    }
    for (const r of refsIn(e.args)) {
      const c = resolveColor(r, depth + 1);
      if (c) return c;
    }
    return null;
  };
  for (const e of Object.values(entities)) {
    if (e.type === 'STYLED_ITEM' || e.type === 'OVER_RIDING_STYLED_ITEM') {
      const r = refsIn(e.args);
      if (r.length >= 2) {
        const col = resolveColor(r[0]);
        if (col) colorByItem[r[r.length - 1]] = col;
      }
    }
  }

  // Tessellate a single ADVANCED_FACE into triangle coordinates (in local shape coords)
  const tessellateStepFace = (faceId) => {
    const fe = entities[faceId];
    if (!fe || fe.type !== 'ADVANCED_FACE') return [];
    const fRefs = refsIn(fe.args);
    // Find outer bound (FACE_OUTER_BOUND or first FACE_BOUND)
    let boundId = fRefs.find((id) => entities[id]?.type === 'FACE_OUTER_BOUND') ||
                  fRefs.find((id) => entities[id]?.type === 'FACE_BOUND');
    if (!boundId) return [];
    const bRefs = refsIn(entities[boundId].args);
    const loopId = bRefs[0];
    if (!loopId || entities[loopId]?.type !== 'EDGE_LOOP') return [];
    const oeRefs = refsIn(entities[loopId].args);
    const loopPts = [];
    for (const oeId of oeRefs) {
      const oe = entities[oeId];
      if (!oe || oe.type !== 'ORIENTED_EDGE') continue;
      const forward = !/,\s*\.F\.\s*$/.test(oe.args);
      const ecId = refsIn(oe.args).find((r) => entities[r]?.type === 'EDGE_CURVE');
      if (!ecId) continue;
      const ec = entities[ecId];
      const ecRefs = refsIn(ec.args);
      if (ecRefs.length < 3) continue;
      const pStart = getPt(forward ? ecRefs[0] : ecRefs[1]);
      const pEnd = getPt(forward ? ecRefs[1] : ecRefs[0]);
      const geom = entities[ecRefs[2]];
      if (geom && geom.type === 'CIRCLE') {
        const gRefs = refsIn(geom.args);
        const radius = numsIn(geom.args.slice(geom.args.lastIndexOf(',')))[0] || 0;
        const axMat = getAxis2Mat(gRefs[0]);
        const ox = axMat[12], oy = axMat[13], oz = axMat[14];
        const xx = axMat[0], xy = axMat[1], xz = axMat[2];
        const yx = axMat[4], yy = axMat[5], yz = axMat[6];
        const angOf = (p) => Math.atan2(
          (p[0] - ox) * yx + (p[1] - oy) * yy + (p[2] - oz) * yz,
          (p[0] - ox) * xx + (p[1] - oy) * xy + (p[2] - oz) * xz
        );
        const a0 = angOf(pStart);
        let a1 = angOf(pEnd);
        const sameSense = !/,\s*\.F\.\s*$/.test(ec.args);
        const dir = (forward === sameSense) ? 1 : -1;
        let da = a1 - a0;
        if (Math.hypot(pStart[0] - pEnd[0], pStart[1] - pEnd[1], pStart[2] - pEnd[2]) < 1e-4) {
          da = dir * Math.PI * 2;
        } else {
          if (dir > 0 && da <= 0) da += Math.PI * 2;
          if (dir < 0 && da >= 0) da -= Math.PI * 2;
        }
        const segs = Math.max(3, Math.min(16, Math.ceil((Math.abs(da) / (Math.PI * 2)) * 16)));
        for (let k = 0; k < segs; k++) {
          const a = a0 + (da * k) / segs;
          const ca = Math.cos(a), sa = Math.sin(a);
          loopPts.push([
            ox + radius * (ca * xx + sa * yx),
            oy + radius * (ca * xy + sa * yy),
            oz + radius * (ca * xz + sa * yz),
          ]);
        }
      } else {
        loopPts.push(pStart);
      }
    }
    if (loopPts.length < 3) return [];
    const tris = triangulatePolygon3D(loopPts);
    const out = [];
    for (let k = 0; k < tris.length; k += 3) {
      const a = loopPts[tris[k]], b = loopPts[tris[k + 1]], c = loopPts[tris[k + 2]];
      out.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
    }
    return out;
  };

  // Map SHAPE_REPRESENTATION -> cached local geometry { coords, color }
  const repGeomCache = Object.create(null);
  const getRepGeoms = (repId) => {
    if (repGeomCache[repId]) return repGeomCache[repId];
    const rep = entities[repId];
    if (!rep) return (repGeomCache[repId] = []);
    const buckets = new Map();
    const addFace = (fId, fallbackCol) => {
      const col = colorByItem[fId] || fallbackCol || [0.68, 0.72, 0.78, 1];
      const key = col.map((v) => Math.round(v * 255)).join(',');
      let arr = buckets.get(key);
      if (!arr) { arr = { color: col, coords: [] }; buckets.set(key, arr); }
      const tc = tessellateStepFace(fId);
      for (let i = 0; i < tc.length; i++) arr.coords.push(tc[i]);
    };
    const collectFaces = (id, col, depth = 0) => {
      if (depth > 8 || !entities[id]) return;
      const e = entities[id];
      const nextCol = colorByItem[id] || col;
      if (e.type === 'ADVANCED_FACE') {
        addFace(id, nextCol);
      } else if (e.type === 'CLOSED_SHELL' || e.type === 'OPEN_SHELL' || e.type === 'MANIFOLD_SOLID_BREP' || e.type === 'SHELL_BASED_SURFACE_MODEL' || e.type === 'BREP_WITH_VOIDS') {
        for (const r of refsIn(e.args)) collectFaces(r, nextCol, depth + 1);
      }
    };
    for (const r of refsIn(rep.args)) collectFaces(r, colorByItem[repId] || null, 0);
    return (repGeomCache[repId] = Array.from(buckets.values()).filter((b) => b.coords.length >= 9));
  };

  // Build assembly graph from CONTEXT_DEPENDENT_SHAPE_REPRESENTATION
  const prodDefToName = Object.create(null);
  for (const [id, e] of Object.entries(entities)) {
    if (e.type === 'PRODUCT_DEFINITION') {
      const r = refsIn(e.args);
      const pdf = r[0] ? entities[r[0]] : null;
      const prodId = pdf ? refsIn(pdf.args)[0] : null;
      const prod = prodId ? entities[prodId] : null;
      if (prod && prod.type === 'PRODUCT') {
        const ss = strsIn(prod.args);
        prodDefToName[id] = ss[0] || ss[1] || '';
      }
    }
  }

  // Children links: parentRepId -> [{ childRepId, mat, occName, prodName }]
  const childrenByRep = Object.create(null);
  const childReps = new Set();
  for (const e of Object.values(entities)) {
    if (e.type !== 'CONTEXT_DEPENDENT_SHAPE_REPRESENTATION') continue;
    const r = refsIn(e.args);
    if (r.length < 2) continue;
    const relEnt = entities[r[0]];
    const pdsEnt = entities[r[1]];
    if (!relEnt || !pdsEnt) continue;
    const relRefs = refsIn(relEnt.args);
    // In REPRESENTATION_RELATIONSHIP(..., rep1, rep2) + ITEM_DEFINED_TRANSFORMATION(..., ax1, ax2)
    const idtId = relRefs.find((id) => entities[id]?.type === 'ITEM_DEFINED_TRANSFORMATION');
    const repIds = relRefs.filter((id) => entities[id]?.type?.includes('SHAPE_REPRESENTATION'));
    if (repIds.length < 2) continue;
    const childRepId = repIds[0];
    const parentRepId = repIds[1];
    let xform = m4Identity();
    if (idtId) {
      const axRefs = refsIn(entities[idtId].args);
      if (axRefs.length >= 2) {
        // Transform from ax1 (child local) to ax2 (parent)
        xform = getAxis2Mat(axRefs[1]);
      }
    }
    const nauoId = refsIn(pdsEnt.args)[0];
    const nauo = nauoId ? entities[nauoId] : null;
    const occStrs = nauo ? strsIn(nauo.args) : [];
    const occName = occStrs[1] || occStrs[0] || '';
    const nauoRefs = nauo ? refsIn(nauo.args) : [];
    const childProdName = nauoRefs[1] ? (prodDefToName[nauoRefs[1]] || '') : '';
    if (!childrenByRep[parentRepId]) childrenByRep[parentRepId] = [];
    childrenByRep[parentRepId].push({ childRepId, mat: xform, occName, prodName: childProdName });
    childReps.add(childRepId);
  }

  const rawMeshes = [];
  const allRepIds = Object.keys(entities).filter((id) => entities[id].type.includes('SHAPE_REPRESENTATION'));
  const rootReps = allRepIds.filter((id) => !childReps.has(id) && (childrenByRep[id]?.length || getRepGeoms(id).length));

  let visitedStepNodes = 0;
  const walkStep = (repId, worldMat, refdes, pkgName, depth = 0) => {
    if (depth > 16) return;
    if (++visitedStepNodes > MAX_3D_NODE_VISITS) {
      throw new Error(`STEP assembly hierarchy exceeds maximum node visits (${MAX_3D_NODE_VISITS})`);
    }
    const geoms = getRepGeoms(repId);
    for (const g of geoms) {
      const positions = new Float32Array(g.coords.length);
      for (let i = 0; i < g.coords.length; i += 3) {
        const p = m4TransformPoint(worldMat, g.coords[i], g.coords[i + 1], g.coords[i + 2]);
        positions[i] = p[0]; positions[i + 1] = p[1]; positions[i + 2] = p[2];
      }
      rawMeshes.push({
        name: refdes || pkgName || `STEP_${repId}`,
        refdes: refdes || '',
        packageName: pkgName || '',
        color: g.color,
        positions,
      });
    }
    for (const ch of childrenByRep[repId] || []) {
      const nextRef = cleanRefdesCandidate(ch.occName) || refdes;
      const nextPkg = ch.prodName || pkgName;
      walkStep(ch.childRepId, m4Multiply(worldMat, ch.mat), nextRef, nextPkg, depth + 1);
    }
  };

  for (const rid of rootReps) {
    walkStep(rid, m4Identity(), '', '', 0);
  }

  return finalize3dModel(rawMeshes, formatLabel, fileName, meta, [
    'STEP B-rep faces tessellated directly in browser memory with assembly RefDes hierarchy and colors preserved.',
  ]);
}

// ── 7B.9 Unified 3D Model Dispatcher & PCB Spatial Alignment ────────────────
async function parse3dModelFile(file, companionFile = null) {
  if (!file) return null;
  const name = String(file.name || 'model.glb');
  const low = name.toLowerCase();

  if (low.endsWith('.glb') || low.endsWith('.gltf')) {
    const buf = await file.arrayBuffer();
    return parseGlbFile(buf, name);
  }
  if (low.endsWith('.stl')) {
    const buf = await file.arrayBuffer();
    return parseStlFile(buf, name);
  }
  if (low.endsWith('.ply')) {
    const buf = await file.arrayBuffer();
    return parsePlyFile(buf, name);
  }
  if (low.endsWith('.wrl') || low.endsWith('.vrml')) {
    const text = await file.text();
    return parseWrlFile(text, name);
  }
  if (low.endsWith('.u3d')) {
    const buf = await file.arrayBuffer();
    return parseU3dBuffer(new Uint8Array(buf), name, 'U3D');
  }
  if (low.endsWith('.pdf')) {
    const buf = await file.arrayBuffer();
    return await parse3dPdfFile(buf, name);
  }
  if (low.endsWith('.emn')) {
    const emnText = await file.text();
    const empText = companionFile ? await companionFile.text() : '';
    return parseIdf3Files(emnText, empText, name);
  }
  if (low.endsWith('.brep') || low.endsWith('.brp')) {
    const text = await file.text();
    return parseBrepText(text, name, 'BREP');
  }
  if (low.endsWith('.xao')) {
    const text = await file.text();
    return parseXaoText(text, name);
  }
  if (low.endsWith('.stpz')) {
    const buf = await file.arrayBuffer();
    const u8 = new Uint8Array(buf);
    const dec = await decompressStreamBytes(u8, 'gzip');
    const text = new TextDecoder('utf-8').decode(dec);
    return parseStepText(text, name, 'STPZ');
  }
  if (low.endsWith('.step') || low.endsWith('.stp')) {
    const text = await file.text();
    return parseStepText(text, name, 'STEP');
  }
  throw new Error(`Unsupported 3D model format: ${name}`);
}

function align3dModelWithPcb(model3d, pcb) {
  if (!model3d || !pcb || !Array.isArray(pcb.components) || !pcb.components.length) return model3d;

  const pcbComps = pcb.components;
  const pcbBbox = pcb.bbox || null; // [minx, miny, maxx, maxy]
  const mMin = model3d.bbox.min;
  const mMax = model3d.bbox.max;
  const mCenter = model3d.bbox.center;
  const mSize = model3d.bbox.size;

  // Compute XY translation offset between PCB board center and 3D model center
  let offX = 0, offY = 0;
  let yFlip = 1;
  if (Array.isArray(pcbBbox) && pcbBbox.length === 4) {
    const pCx = (pcbBbox[0] + pcbBbox[2]) * 0.5;
    const pCy = (pcbBbox[1] + pcbBbox[3]) * 0.5;
    offX = mCenter[0] - pCx;
    offY = mCenter[1] - pCy;
    // Check if native components exist and refine sign/offset from matched RefDes
    if (model3d.hasNamedComponents) {
      let sumDx = 0, sumDy = 0, sumDyFlip = 0, n = 0;
      const byRef = new Map(model3d.components.map((c) => [c.refdes, c]));
      for (const pc of pcbComps) {
        const mc = byRef.get(pc.refdes);
        if (!mc) continue;
        sumDx += Math.abs(mc.center[0] - pc.x);
        sumDy += Math.abs(mc.center[1] - pc.y);
        sumDyFlip += Math.abs(mc.center[1] + pc.y);
        n++;
      }
      if (n >= 2 && sumDyFlip < sumDy * 0.5) {
        yFlip = -1;
        offY = mCenter[1] + pCy;
      }
      void sumDx;
    }
  }

  model3d.pcbAlignment = { offX, offY, yFlip };

  if (model3d.hasNamedComponents) {
    const pcbMap = new Map(pcbComps.map((c) => [c.refdes, c]));
    let matched = 0;
    for (const mc of model3d.components) {
      const pc = pcbMap.get(mc.refdes);
      if (pc) {
        matched++;
        mc.side = pc.side || mc.side;
        if (!mc.packageName && pc.pkg) mc.packageName = pc.pkg;
      }
    }
    // Also add spatial fallback entries for PCB components that lack 3D meshes (e.g. testpoints, mounting holes, DNP)
    const existingRefs = new Set(model3d.components.map((c) => c.refdes));
    for (const pc of pcbComps) {
      if (existingRefs.has(pc.refdes)) continue;
      const bx = pc.bbox || [pc.x - 0.8, pc.y - 0.8, pc.x + 0.8, pc.y + 0.8];
      const x0 = bx[0] + offX, x1 = bx[2] + offX;
      const y0 = bx[1] * yFlip + offY, y1 = bx[3] * yFlip + offY;
      const isBot = String(pc.side || '').toLowerCase().startsWith('b');
      const z0 = isBot ? mMin[2] : mMax[2] - Math.min(1.6, mSize[2] * 0.35);
      const z1 = isBot ? mMin[2] + Math.min(1.6, mSize[2] * 0.35) : mMax[2];
      model3d.components.push({
        refdes: pc.refdes,
        meshIndices: [],
        bbox: [Math.min(x0, x1), Math.min(y0, y1), z0, Math.max(x0, x1), Math.max(y0, y1), z1],
        center: [(x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5],
        side: isBot ? 'bottom' : 'top',
        packageName: pc.pkg || '',
        triangleCount: 0,
        native: false,
      });
    }
    model3d.components.sort((a, b) => a.refdes.localeCompare(b.refdes, undefined, { numeric: true }));
    model3d.spatialMapping = {
      mode: 'native-refdes',
      matchedCount: matched,
      totalPcbComps: pcbComps.length,
    };
  } else {
    // Geometry-only formats (STL, PLY, VRML, BREP, XAO): map PCB component footprints onto 3D board space!
    const mapped = [];
    for (const pc of pcbComps) {
      const bx = pc.bbox || [pc.x - 1.0, pc.y - 1.0, pc.x + 1.0, pc.y + 1.0];
      const x0 = bx[0] + offX, x1 = bx[2] + offX;
      const y0 = bx[1] * yFlip + offY, y1 = bx[3] * yFlip + offY;
      const isBot = String(pc.side || '').toLowerCase().startsWith('b');
      const z0 = isBot ? mMin[2] : mCenter[2];
      const z1 = isBot ? mCenter[2] : mMax[2];
      mapped.push({
        refdes: pc.refdes,
        meshIndices: [],
        bbox: [Math.min(x0, x1), Math.min(y0, y1), z0, Math.max(x0, x1), Math.max(y0, y1), z1],
        center: [(x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5],
        side: isBot ? 'bottom' : 'top',
        packageName: pc.pkg || '',
        triangleCount: 0,
        native: false,
      });
    }
    mapped.sort((a, b) => a.refdes.localeCompare(b.refdes, undefined, { numeric: true }));
    model3d.components = mapped;
    model3d.spatialMapping = {
      mode: 'pcb-xy-spatial',
      matchedCount: mapped.length,
      totalPcbComps: pcbComps.length,
    };
  }
  return model3d;
}

// ─────────────────────────────────────────────────────────────────────────────
// 8. Local-Only Session Storage (RAM by default; optional OPFS; never networked)
// ─────────────────────────────────────────────────────────────────────────────

function sanitizeDirName(name) {
  const cleaned = String(name || 'DESIGN').replace(/[^A-Za-z0-9._-]+/g, '_').replace(/^_+|_+$/g, '');
  if (!cleaned || cleaned === '.' || cleaned === '..' || /^\.+$/.test(cleaned)) {
    return 'DESIGN';
  }
  return cleaned;
}

async function saveProcessedToDerived(dataset, pageBlobs = [], opts = {}) {
  if (opts?.persistOpfs !== true) {
    return {
      path: null,
      opfsSaved: false,
      diskSynced: false,
      storageMode: 'memory',
    };
  }

  const safeId = sanitizeDirName(dataset.design_id);
  const relPath = `derived/${safeId}`;
  let opfsSaved = false;

  // Build portable copy of dataset with relative schematic_pages/ paths
  const portableDataset = {
    ...dataset,
    schematic: {
      ...dataset.schematic,
      pages: (dataset.schematic?.pages || []).map((pg) => ({
        ...pg,
        png: `schematic_pages/page-${String(pg.page).padStart(2, '0')}.png`,
      })),
    },
  };
  const jsonText = JSON.stringify(portableDataset);

  // Save only into the user's local browser Origin Private File System (OPFS)
  // under derived/<design_id>/ when explicitly requested; otherwise keep in RAM only.
  // Never transmit processed design data over the network.
  try {
    if (navigator.storage && typeof navigator.storage.getDirectory === 'function') {
      const rootDir = await navigator.storage.getDirectory();
      const derivedDir = await rootDir.getDirectoryHandle('derived', { create: true });
      const designDir = await derivedDir.getDirectoryHandle(safeId, { create: true });

      const jsonHandle = await designDir.getFileHandle('crossprobe_data.json', { create: true });
      const jsonWriter = await jsonHandle.createWritable();
      await jsonWriter.write(jsonText);
      await jsonWriter.close();

      if (pageBlobs.length) {
        const pagesDir = await designDir.getDirectoryHandle('schematic_pages', { create: true });
        for (const item of pageBlobs) {
          if (!item.blob) continue;
          const fh = await pagesDir.getFileHandle(item.filename, { create: true });
          const w = await fh.createWritable();
          await w.write(item.blob);
          await w.close();
        }
      }
      opfsSaved = true;
    }
  } catch (_) {
    opfsSaved = false;
  }

  return {
    path: opfsSaved ? relPath : null,
    opfsSaved,
    diskSynced: false,
    storageMode: opfsSaved ? 'opfs' : 'memory',
  };
}

async function clearLocalOpfsData() {
  try {
    if (navigator.storage && typeof navigator.storage.getDirectory === 'function') {
      const rootDir = await navigator.storage.getDirectory();
      if (typeof rootDir.removeEntry === 'function') {
        await rootDir.removeEntry('derived', { recursive: true });
      }
      return { cleared: true };
    }
  } catch (err) {
    if (err && err.name === 'NotFoundError') {
      return { cleared: true };
    }
    return { cleared: false, error: err?.message || String(err) };
  }
  return { cleared: true };
}

global.__XPROBE_PROCESSOR__ = {
  discoverDesignFiles,
  isIgnoredDesignFile,
  classifyCczFile,
  decodeCczBytes,
  parseBomFile,
  parseBomXlsxFile,
  mergeBomEntry,
  isOdbZipFile,
  isGerberZipFile,
  isGerberFileName,
  isPnpFileName,
  looksLikePnp,
  isPnpFile,
  isBomCsvFile,
  isIpc2581File,
  isGencadFile,
  isNativeSchFileName,
  isNativePcbFileName,
  isNativeCadFileName,
  isUnsupportedBinaryCadError,
  registerNativeCadParser,
  listNativeCadParsers,
  sniffNativeCadFormat,
  detectNativeCadFormat,
  parseNativeCadFile,
  is3dModelFileName,
  is3dLibFileName,
  is3dPdfFile,
  parse3dModelFile,
  detectFabricationFormat,
  parseFabricationFile,
  NETLIST_PARSER_REGISTRY,
  detectNetlistFormat,
  inspectNetlistZip,
  parseBomCsvFile,
  isNetlistFile,
  parseNetlistFile,
  processDesignFilesOffline,
  saveProcessedToDerived,
  clearLocalOpfsData,
};

// Dedicated Web Worker entry point (reuses this same self-contained processor.js)
if (typeof WorkerGlobalScope !== 'undefined' && global instanceof WorkerGlobalScope) {
  let schCtx = null;
  global.onmessage = async (ev) => {
    const msg = ev.data;
    if (!msg || !msg.id || !msg.cmd) return;
    try {
      let result = null;
      if (msg.cmd === 'parseNativeCad') {
        const buf = msg.buffer;
        result = await parseNativeCadFile(
          {
            name: msg.name || 'design',
            size: buf ? buf.byteLength : 0,
            arrayBuffer: async () => buf,
            text: async () => new TextDecoder('utf-8').decode(buf),
            slice: (s, e) => ({ arrayBuffer: async () => buf.slice(s, e) }),
          },
          { expectedRole: msg.expectedRole || null }
        );
      } else if (msg.cmd === 'parseFab' || msg.cmd === 'parseOdb') {
        const buf = msg.buffer;
        result = await parseFabricationFile({
          name: msg.name || 'board.tgz',
          arrayBuffer: async () => buf,
          text: async () => new TextDecoder('utf-8').decode(buf),
          slice: (s, e) => ({ arrayBuffer: async () => buf.slice(s, e) }),
        });
      } else if (msg.cmd === 'parseNetlist' || msg.cmd === 'parseEdif') {
        const buf = msg.buffer;
        result = await parseNetlistFile({
          name: msg.name || 'netlist.edn',
          arrayBuffer: async () => buf,
          text: async () => new TextDecoder('utf-8').decode(buf),
        });
      } else if (msg.cmd === 'parse3d') {
        const buf = msg.buffer;
        const fileObj = {
          name: msg.name || 'model.glb',
          arrayBuffer: async () => buf,
          text: async () => new TextDecoder('utf-8').decode(buf),
        };
        let libObj = null;
        if (msg.libBuffer) {
          const libBuf = msg.libBuffer;
          libObj = {
            name: msg.libName || 'model.emp',
            arrayBuffer: async () => libBuf,
            text: async () => new TextDecoder('utf-8').decode(libBuf),
          };
        }
        result = await parse3dModelFile(fileObj, libObj);
        if (result && Array.isArray(result.meshes)) {
          const txSet = new Set();
          for (const m of result.meshes) {
            if (m.positions?.buffer instanceof ArrayBuffer) txSet.add(m.positions.buffer);
            if (m.normals?.buffer instanceof ArrayBuffer) txSet.add(m.normals.buffer);
            if (m.indices?.buffer instanceof ArrayBuffer) txSet.add(m.indices.buffer);
            if (m.colors?.buffer instanceof ArrayBuffer) txSet.add(m.colors.buffer);
          }
          global.postMessage({ id: msg.id, ok: true, result }, Array.from(txSet));
          return;
        }
      } else if (msg.cmd === 'initSchContext') {
        const compPinsMap = new Map(msg.compPinsEntries || []);
        const { compUpper, netExact, netUpper, netNorm, validNetSet, singlePinComps } = buildSchLookupMaps(
          msg.validComps || [],
          msg.validNets || [],
          compPinsMap
        );
        schCtx = { OPS: msg.OPS, compPinsMap, compUpper, netExact, netUpper, netNorm, validNets: validNetSet, singlePinComps };
        result = true;
      } else if (msg.cmd === 'analyzePage') {
        if (!schCtx) throw new Error('Schematic worker context not initialized');
        result = analyzeSchematicPage(
          msg.opList,
          schCtx.OPS,
          msg.textContent,
          msg.pw,
          msg.ph,
          schCtx.compPinsMap,
          schCtx.compUpper,
          schCtx.netExact,
          schCtx.netUpper,
          schCtx.netNorm,
          schCtx.validNets,
          schCtx.singlePinComps,
          msg.vpTransform || null
        );
      } else {
        throw new Error(`Unknown worker command: ${msg.cmd}`);
      }
      global.postMessage({ id: msg.id, ok: true, result });
    } catch (err) {
      global.postMessage({ id: msg.id, ok: false, error: err?.message || String(err) });
    }
  };
}
})(typeof globalThis !== 'undefined' ? globalThis : window);
