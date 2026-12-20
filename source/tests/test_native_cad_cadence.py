"""Unit tests for Cadence Allegro .brd, OrCAD OLE2 .DSN, and Specctra .dsn parsers.

All fixtures in this test file are synthetic and generated in-memory.
No proprietary or third-party board files are stored or referenced here.
"""

from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"
NATIVE_CAD_BUNDLE = SOURCE_DIR.parent / "viewer" / "vendor" / "native_cad.js"

NODE_TEST_SCRIPT = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const processorCode = fs.readFileSync(process.argv[1], 'utf8');
const nativeCadCode = fs.readFileSync(process.argv[2], 'utf8');

function makeFile(name, content) {
  const buf = Buffer.isBuffer(content) ? content : Buffer.from(String(content), 'utf8');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    size: ab.byteLength,
    arrayBuffer: async () => ab.slice(0),
    text: async () => buf.toString('utf8'),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s || 0, e === undefined ? ab.byteLength : e) }),
  };
}

function loadApi() {
  const sandbox = {
    console, TextDecoder, TextEncoder, URL, Uint8Array, Uint32Array, Int32Array,
    Float32Array, Float64Array, ArrayBuffer, DataView, Map, Set, WeakMap,
    Promise, Math, Date, JSON, Number, String, Boolean, Array, Object, RegExp,
    Error, TypeError, RangeError, parseInt, parseFloat, isNaN, isFinite,
    setTimeout, clearTimeout,
  };
  sandbox.globalThis = sandbox;
  sandbox.window = sandbox;
  sandbox.self = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(processorCode, sandbox, { filename: 'processor.js' });
  vm.runInContext(nativeCadCode, sandbox, { filename: 'native_cad.js' });
  return sandbox.__XPROBE_PROCESSOR__;
}

// ── Helper: build synthetic OLE2 CFB v3 binary ──────────────────────────────

function buildSyntheticCfb(streamEntries, opts = {}) {
  const sectorSize = 512;
  const miniCutoff = 4096;
  const miniSecSize = 64;
  const ENDOFCHAIN = 0xFFFFFFFE;
  const FREESECT = 0xFFFFFFFF;
  const FATSECT = 0xFFFFFFFD;

  // Build directory entries (Root + streams; optional nested storage paths split by '/')
  const dirObjs = [{ name: 'Root Entry', type: 5, child: -1, left: -1, right: -1, start: ENDOFCHAIN, size: 0 }];
  const folderMap = new Map([['', 0]]);

  function ensureFolder(folderPath) {
    if (folderMap.has(folderPath)) return folderMap.get(folderPath);
    const parts = folderPath.split('/');
    const leaf = parts.pop();
    const parentIdx = ensureFolder(parts.join('/'));
    const idx = dirObjs.length;
    dirObjs.push({ name: leaf, type: 1, child: -1, left: -1, right: -1, start: ENDOFCHAIN, size: 0 });
    attachChild(parentIdx, idx);
    folderMap.set(folderPath, idx);
    return idx;
  }

  function attachChild(parentIdx, childIdx) {
    const p = dirObjs[parentIdx];
    if (p.child === -1) {
      p.child = childIdx;
      return;
    }
    let cur = p.child;
    while (dirObjs[cur].right !== -1) cur = dirObjs[cur].right;
    dirObjs[cur].right = childIdx;
  }

  const largeStreams = [];
  const miniStreams = [];
  for (const [fullPath, data] of streamEntries) {
    const buf = Buffer.isBuffer(data) ? data : Buffer.from(data);
    const parts = fullPath.split('/');
    const leaf = parts.pop();
    const parentIdx = ensureFolder(parts.join('/'));
    const idx = dirObjs.length;
    dirObjs.push({ name: leaf, type: 2, child: -1, left: -1, right: -1, start: ENDOFCHAIN, size: buf.length });
    attachChild(parentIdx, idx);
    if (buf.length === 0) continue;
    if (buf.length < miniCutoff && !opts.forceLarge) {
      miniStreams.push({ idx, buf });
    } else {
      largeStreams.push({ idx, buf });
    }
  }

  const sectors = [];
  const fat = [];
  const allocChain = (buf) => {
    if (buf.length === 0) return ENDOFCHAIN;
    const start = sectors.length;
    const count = Math.ceil(buf.length / sectorSize);
    for (let i = 0; i < count; i++) {
      const s = Buffer.alloc(sectorSize, 0);
      buf.copy(s, 0, i * sectorSize, Math.min(buf.length, (i + 1) * sectorSize));
      sectors.push(s);
      fat.push(i + 1 < count ? start + i + 1 : ENDOFCHAIN);
    }
    return start;
  };

  // Large streams
  for (const ls of largeStreams) {
    dirObjs[ls.idx].start = allocChain(ls.buf);
  }

  // Mini streams + MiniFAT
  let miniFatStart = ENDOFCHAIN;
  let numMiniFat = 0;
  if (miniStreams.length) {
    const miniBufs = [];
    const miniFat = [];
    let miniPos = 0;
    for (const ms of miniStreams) {
      dirObjs[ms.idx].start = miniPos;
      const cnt = Math.ceil(ms.buf.length / miniSecSize);
      for (let i = 0; i < cnt; i++) {
        const s = Buffer.alloc(miniSecSize, 0);
        ms.buf.copy(s, 0, i * miniSecSize, Math.min(ms.buf.length, (i + 1) * miniSecSize));
        miniBufs.push(s);
        miniFat.push(i + 1 < cnt ? miniPos + 1 : ENDOFCHAIN);
        miniPos++;
      }
    }
    const miniStreamBuf = Buffer.concat(miniBufs);
    dirObjs[0].start = allocChain(miniStreamBuf);
    dirObjs[0].size = miniStreamBuf.length;

    const mfBuf = Buffer.alloc(Math.ceil(miniFat.length / 128) * sectorSize, 0xFF);
    miniFat.forEach((v, i) => mfBuf.writeUInt32LE(v >>> 0, i * 4));
    miniFatStart = allocChain(mfBuf);
    numMiniFat = Math.ceil(mfBuf.length / sectorSize);
  }

  // Directory stream
  const dirBuf = Buffer.alloc(Math.ceil(dirObjs.length / 4) * sectorSize, 0);
  dirObjs.forEach((d, i) => {
    const o = i * 128;
    const nameUtf16 = Buffer.from(d.name + '\0', 'utf16le');
    nameUtf16.copy(dirBuf, o, 0, Math.min(64, nameUtf16.length));
    dirBuf.writeUInt16LE(Math.min(64, nameUtf16.length), o + 0x40);
    dirBuf[o + 0x42] = d.type;
    dirBuf[o + 0x43] = 1; // black
    dirBuf.writeUInt32LE(d.left === -1 ? FREESECT : d.left, o + 0x44);
    dirBuf.writeUInt32LE(d.right === -1 ? FREESECT : d.right, o + 0x48);
    dirBuf.writeUInt32LE(d.child === -1 ? FREESECT : d.child, o + 0x4C);
    dirBuf.writeUInt32LE(d.start >>> 0, o + 0x74);
    dirBuf.writeUInt32LE(d.size >>> 0, o + 0x78);
  });
  if (opts.dirCycle) {
    // Point entry 1's rightId back to entry 1 (self cycle)
    if (dirObjs.length > 1) dirBuf.writeUInt32LE(1, 128 + 0x48);
  }
  const dirStart = allocChain(dirBuf);

  // FAT sector
  const fatSecIdx = sectors.length;
  fat.push(FATSECT);
  if (opts.fatCycle) {
    fat[0] = 0; // self-loop in FAT
  }
  const fatBuf = Buffer.alloc(sectorSize, 0xFF);
  fat.forEach((v, i) => { if (i < 128) fatBuf.writeUInt32LE(v >>> 0, i * 4); });
  sectors.push(fatBuf);

  // Header
  const hdr = Buffer.alloc(sectorSize, 0);
  Buffer.from([0xD0, 0xCF, 0x11, 0xE0, 0xA1, 0xB1, 0x1A, 0xE1]).copy(hdr, 0);
  hdr.writeUInt16LE(0x003E, 0x18);
  hdr.writeUInt16LE(0x0003, 0x1A);
  hdr.writeUInt16LE(0xFFFE, 0x1C);
  hdr.writeUInt16LE(opts.sectorShift ?? 9, 0x1E);
  hdr.writeUInt16LE(opts.miniSectorShift ?? 6, 0x20);
  hdr.writeUInt32LE(1, 0x2C); // numFatSectors
  hdr.writeUInt32LE(dirStart >>> 0, 0x30);
  hdr.writeUInt32LE(miniCutoff, 0x38);
  hdr.writeUInt32LE(miniFatStart >>> 0, 0x3C);
  hdr.writeUInt32LE(numMiniFat, 0x40);
  hdr.writeUInt32LE(ENDOFCHAIN, 0x44);
  hdr.writeUInt32LE(0, 0x48);
  for (let i = 0; i < 109; i++) hdr.writeUInt32LE(FREESECT, 0x4C + i * 4);
  hdr.writeUInt32LE(fatSecIdx >>> 0, 0x4C);
  return Buffer.concat([hdr, ...sectors]);
}

function orcadStr(s) {
  const b = Buffer.from(s, 'latin1');
  const out = Buffer.alloc(2 + b.length + 1);
  out.writeUInt16LE(b.length, 0);
  b.copy(out, 2);
  return out;
}

function buildSyntheticOrcadDsn(opts = {}) {
  // Library stream
  const libHeader = Buffer.alloc(0x1C50, 0);
  Buffer.from(opts.libMagic || 'OrCAD Windows Design           \0', 'latin1').copy(libHeader, 0);
  libHeader.writeUInt16LE(3, 0x20);
  libHeader.writeUInt16LE(2, 0x22);
  libHeader.writeUInt16LE(2, 0x30);

  // Schematic stream
  const sent = Buffer.alloc(8, 0);
  sent.writeUInt32LE(0x395CE4FF, 0);
  const schName = orcadStr('SynthSch');
  const schId = Buffer.alloc(4, 0);
  const pageCnt = Buffer.alloc(2);
  pageCnt.writeUInt16LE(1, 0);
  const pgTitle = orcadStr('P01_Main');
  const schStream = Buffer.concat([Buffer.alloc(12, 0), sent, schName, schId, pageCnt, pgTitle]);

  // Page stream: sentinel, page name, width/height/pinToPin, net table, 1 wire (0x14), 1 part (0x0D) + pin (0x10)
  const pgSize = Buffer.alloc(12);
  pgSize.writeUInt32LE(11000, 0);
  pgSize.writeUInt32LE(8500, 4);
  pgSize.writeUInt32LE(100, 8);

  const netId = 0x01000010;
  const netTbl = Buffer.concat([Buffer.from([0x01, 0x00]), orcadStr('VCC_3V3'), Buffer.alloc(4)]);
  netTbl.writeUInt32LE(netId, netTbl.length - 4);

  // WireScalar 0x14
  const wireBody = Buffer.alloc(44, 0);
  wireBody.writeUInt32LE(0x395CE4FF, 0);
  wireBody.writeUInt32LE(netId, 12);
  wireBody.writeUInt32LE(200, 20);
  wireBody.writeUInt32LE(200, 24);
  wireBody.writeUInt32LE(400, 28);
  wireBody.writeUInt32LE(200, 32);
  const wireRec = Buffer.alloc(9 + wireBody.length, 0);
  wireRec[0] = 0x14;
  wireRec.writeUInt32LE(wireBody.length, 1);
  wireBody.copy(wireRec, 9);
  wireRec[9] = 0x14; // wait sentinel starts at offset 0 of wireBody! Put 0x14 prefix before sentinel
  const wirePayload = Buffer.concat([Buffer.from([0x14, 0, 0, 0]), wireBody]);
  const wireFrame = Buffer.alloc(9 + wirePayload.length, 0);
  wireFrame[0] = 0x14;
  wireFrame.writeUInt32LE(wirePayload.length, 1);
  wirePayload.copy(wireFrame, 9);
  const wireCnt = Buffer.from([0x01, 0x00]);

  // PlacedInstance 0x0D with refdes R1 and 1 pin (0x10) touching wire endpoint (200, 200) in 10-mil OrCAD grid units
  const pinInner = Buffer.alloc(24, 0);
  pinInner.writeUInt32LE(0x395CE4FF, 0);
  pinInner.writeUInt16LE(1, 8);
  pinInner.writeUInt16LE(200, 10);
  pinInner.writeUInt16LE(200, 12);
  pinInner.writeUInt32LE(0x02000001, 14);
  const pinFrame = Buffer.alloc(9 + 36, 0);
  pinFrame[0] = 0x10;
  pinFrame.writeUInt32LE(36, 1);
  pinInner.copy(pinFrame, 9 + 4);

  const instHeader = Buffer.alloc(16, 0);
  instHeader.writeUInt32LE(0x395CE4FF, 0);
  const instBody = Buffer.concat([
    instHeader,
    orcadStr('R_0402.Normal'),
    Buffer.from([0x00, 0x00, 0x00, 0x00, 0xBE, 0x00, 0xBE, 0x00, 0xD2, 0x00, 0xD2, 0x00]),
    Buffer.from([0x01, 0x00, 0x18]),
    orcadStr('R1'),
    pinFrame,
  ]);
  const instFrame = Buffer.alloc(9 + instBody.length, 0);
  instFrame[0] = 0x0D;
  instFrame.writeUInt32LE(instBody.length, 1);
  instBody.copy(instFrame, 9);
  const instCnt = Buffer.from([0x01, 0x00]);

  const pgStream = Buffer.concat([
    Buffer.alloc(12, 0), sent, orcadStr('P01_Main'), Buffer.alloc(8, 0), pgSize,
    Buffer.alloc(16, 0), netTbl, wireCnt, wireFrame, instCnt, instFrame,
  ]);

  return buildSyntheticCfb([
    ['Library', libHeader],
    ['Cache', Buffer.from([0, 0, 1, 0])],
    ['Views/SynthSch/Schematic', schStream],
    ['Views/SynthSch/Pages/P01_Main', pgStream],
  ], opts);
}

// ── Helper: build synthetic Allegro v16.x binary .brd ───────────────────────

function buildSyntheticAllegroBrd(opts = {}) {
  const heapStart = 0x1200 + 64;
  // String table entries: (sid, string\0 padded to 4B)
  const strBuf = Buffer.alloc(64, 0);
  const strs = [
    [0x0F880001, 'VCC'],
    [0x0F880010, 'R1'],
    [0x0F880020, '0402'],
    [0x0F880030, 'V8'],
    [0x0F880040, 'RES'],
  ];
  let so = 0;
  for (const [sid, s] of strs) {
    strBuf.writeUInt32LE(sid, so);
    so += 4;
    strBuf.write(s + '\0', so, 'latin1');
    so += s.length + 1;
    while (so % 4 !== 0) so++;
  }

  const parts = [];
  const pushRec = (buf) => {
    const off = heapStart + parts.reduce((a, b) => a + b.length, 0);
    parts.push(buf);
    return off;
  };
  const ptrDev = 0x11810020;
  const ptrFp = 0x11818F50;
  const ptrSym = 0x11819F10;
  const ptrNet = 0x11820690;
  const ptrPs = 0x11827070;
  const ptrRef = 0x11812A58;
  const ptrBr = 0x11900010;
  const ptrCline = 0x11900100;
  const ptrLine = 0x11900200;
  const ptrArc = 0x11900300;
  const ptrVia = 0x11900400;
  const ptrLyr = 0x119568B8;

  // 0x06 Device (36B)
  const dev = Buffer.alloc(36, 0);
  dev[0] = 0x06;
  dev.writeUInt32LE(ptrDev, 4);
  dev.writeUInt32LE(0x0F880040, 0x0C);
  dev.writeUInt32LE(0x0F880020, 0x10);
  pushRec(dev);

  // 0x2B FpDef (72B) + contiguous 0x2D PlacedSym (64B)
  const fp = Buffer.alloc(72, 0);
  fp[0] = 0x2B;
  fp.writeUInt32LE(ptrFp, 4);
  fp.writeUInt32LE(0x0F880020, 8);
  pushRec(fp);

  const sym = Buffer.alloc(64, 0);
  sym[0] = 0x2D;
  sym.writeUInt16LE(1, 2); // mirrored (bottom side)
  sym.writeUInt32LE(ptrSym, 4);
  sym.writeUInt32LE(ptrRef, 0x0C);
  sym.writeInt32LE(90000, 0x18); // 90 deg
  sym.writeInt32LE(100000, 0x1C); // 1000 mil = 25.4 mm
  sym.writeInt32LE(50000, 0x20); // 500 mil = 12.7 mm
  pushRec(sym);

  // 0x1B Net (56B)
  const net = Buffer.alloc(56, 0);
  net[0] = 0x1B;
  net.writeUInt32LE(ptrNet, 4);
  net.writeUInt32LE(0x0F880001, 0x0C);
  pushRec(net);

  // 0x1C Padstack (444B) with 10 mil drill (1000 DBU)
  const ps = Buffer.alloc(444, 0);
  ps[0] = 0x1C;
  ps.writeUInt32LE(ptrPs, 4);
  ps.writeUInt32LE(0x0F880030, 0x0C);
  ps.writeUInt32LE(1000, 0x10);
  ps.writeUInt32LE(2400, 0x18);
  ps.writeUInt32LE(2400, 0x1C);
  pushRec(ps);

  // 0x07 Component Refdes (40B)
  const ref = Buffer.alloc(40, 0);
  ref[0] = 0x07;
  ref.writeUInt32LE(ptrRef, 4);
  ref.writeUInt32LE(ptrSym, 0x0C);
  ref.writeUInt32LE(0x0F880010, 0x14);
  pushRec(ref);

  // 0x04 Branch (40B) -> Net
  const br = Buffer.alloc(40, 0);
  br[0] = 0x04;
  br.writeUInt32LE(ptrBr, 4);
  br.writeUInt32LE(ptrNet, 8);
  pushRec(br);

  // 0x05 Cline (36B) on class=6, layer=0 (TOP)
  const cl = Buffer.alloc(36, 0);
  cl[0] = 0x05;
  cl[2] = 6;
  cl[3] = 0;
  cl.writeUInt32LE(ptrCline, 4);
  cl.writeUInt32LE(ptrBr, 0x0C);
  pushRec(cl);

  // 0x15 Line Segment (40B) on Cline
  const ln = Buffer.alloc(40, 0);
  ln[0] = 0x15;
  ln.writeUInt32LE(ptrLine, 4);
  ln.writeUInt32LE(ptrCline, 0x0C);
  ln.writeInt32LE(1000, 0x14); // 10 mil = 0.254 mm width
  ln.writeInt32LE(0, 0x18);
  ln.writeInt32LE(0, 0x1C);
  ln.writeInt32LE(100000, 0x20); // 25.4 mm
  ln.writeInt32LE(0, 0x24);
  pushRec(ln);

  // 0x01 Arc Segment (64B) with word-swapped IEEE-754 float64 (cx=10000, cy=0, r=10000)
  const arc = Buffer.alloc(64, 0);
  arc[0] = 0x01;
  arc.writeUInt32LE(ptrArc, 4);
  arc.writeUInt32LE(ptrCline, 0x0C);
  arc.writeInt32LE(1000, 0x14);
  arc.writeInt32LE(0, 0x18);
  arc.writeInt32LE(0, 0x1C);
  arc.writeInt32LE(10000, 0x20);
  arc.writeInt32LE(10000, 0x24);
  const writeWordSwappedF64 = (buf, off, val) => {
    const tmp = Buffer.alloc(8);
    tmp.writeDoubleLE(val, 0);
    // Allegro stores hi32 first, lo32 second
    buf.writeUInt32LE(tmp.readUInt32LE(4), off);
    buf.writeUInt32LE(tmp.readUInt32LE(0), off + 4);
  };
  writeWordSwappedF64(arc, 0x28, 10000);
  writeWordSwappedF64(arc, 0x30, 0);
  writeWordSwappedF64(arc, 0x38, 10000);
  pushRec(arc);

  // 0x33 Via (44B)
  const via = Buffer.alloc(44, 0);
  via[0] = 0x33;
  via.writeUInt32LE(ptrVia, 4);
  via.writeUInt32LE(ptrBr, 0x0C);
  via.writeInt32LE(50000, 0x18);
  via.writeInt32LE(50000, 0x1C);
  via.writeUInt32LE(ptrPs, 0x24);
  pushRec(via);

  // Inline 2-layer table right before 0x36 record: u16 count=2 + 2x36B + 0x36 header
  const lt = Buffer.alloc(2 + 2 * 36 + 2 + 16, 0);
  lt.writeUInt16LE(2, 0);
  lt.write('TOP\0', 2, 'latin1');
  lt.write('BOTTOM\0', 38, 'latin1');
  const l36Off = 2 + 2 * 36 + 2;
  lt[l36Off] = 0x36;
  lt.writeUInt32LE(ptrLyr, l36Off + 4);
  pushRec(lt);

  const body = Buffer.concat(parts);
  const totalSize = 0x1200 + strBuf.length + body.length;
  const hdr = Buffer.alloc(0x1200, 0);
  hdr.writeUInt32LE(opts.magic ?? 0x00130C03, 0x00);
  hdr.writeUInt32LE(totalSize, 0x20);
  hdr.writeUInt32LE(ptrDev, 0x48);
  hdr.writeUInt32LE(ptrNet, 0x68);
  hdr.writeUInt32LE(ptrPs, 0x70);
  hdr.writeUInt32LE(ptrFp, 0x88);
  hdr.writeUInt32LE(ptrLyr, 0xD8);
  hdr.write('allv16-65/13/\0', 0xF8, 'latin1');
  hdr.writeUInt32LE(0x00020100, 0x16C); // mils, accuracy=2 -> 0.000254 mm/DBU
  hdr.writeInt32LE(-200000, 0x170);
  hdr.writeInt32LE(-200000, 0x174);
  hdr.writeInt32LE(400000, 0x178);
  hdr.writeInt32LE(400000, 0x17C);
  hdr.writeUInt32LE(strs.length, 0x194);
  hdr.writeUInt32LE(strBuf.length, 0x198);
  return Buffer.concat([hdr, strBuf, body]);
}

(async () => {
  const api = loadApi();

  // ── 1. Specctra Text .dsn upgrades ────────────────────────────────────────
  const upgradedDsn = `(pcb synth_board
    (unit cm)
    (structure
      (resolution mm 100)
      (layer B.Cu (type signal) (property (index 1)))
      (layer F.Cu (type signal) (property (index 0)))
      (layer GND (type power) (property (index 2)))
      (boundary (polygon pcb 0 0 0 4000 0 4000 2000 0 2000))
      (boundary (circle pcb 400 3500 1500))
      (keepout (rect F.Cu 100 100 500 500))
      (plane GND (polygon GND 0 0 0 4000 0 4000 2000 0 2000))
      (via VIA_TH)
    )
    (library
      (padstack OBLONG
        (attach off)
        (shape (path F.Cu 60 -50 0 50 0))
      )
      (padstack TH_PAD
        (hole circle 80)
        (shape (circle F.Cu 160 10 20))
        (shape (circle B.Cu 160 10 20))
      )
      (padstack VIA_TH
        (hole circle 30)
        (shape (circle F.Cu 60))
        (shape (circle B.Cu 60))
      )
      (image CONN
        (outline (rect F.SilkS -200 -100 200 100))
        (outline (circle F.SilkS 50 0 0))
        (pin OBLONG (rotate 45) A-1 -100 0)
        (pin TH_PAD A-2 100 0)
      )
    )
    (placement
      (component CONN
        (place J1 1500 1000 front 0 (PN HEADER-2) (property (value "2-PIN") (mpn "HDR-2P")))
      )
    )
    (network
      (class PWR VCC GND)
      (net VCC (pins J1-A-1))
      (net GND (pins J1-A-2))
    )
    (wiring
      (wire (polyline_path F.Cu 25 1400 1000 1600 1000 1800 1200) (net VCC))
      (wire (qarc F.Cu 20 2000 1000 2500 1500 2000 1500) (net VCC))
      (wire (polygon F.Cu 0 2600 500 3000 500 3000 900 2600 900) (net GND))
      (via VIA_TH 2000 1000 (type protect) (net VCC))
    )
  )`;
  const dsnRes = await api.parseNativeCadFile(makeFile('upgraded.dsn', upgradedDsn), { expectedRole: 'pcb' });
  assert.strictEqual(dsnRes.pcb.top_copper, 'F.Cu', 'layer ordering must respect (property (index N))');
  assert.strictEqual(dsnRes.pcb.components.length, 1);
  assert.strictEqual(dsnRes.pcb.components[0].part, 'HEADER-2');
  assert.strictEqual(dsnRes.odbBom.J1.value, '2-PIN');
  assert.strictEqual(dsnRes.odbBom.J1.mpn, 'HDR-2P');
  // Check hyphenated pin ID net matching: J1-A-1 -> VCC, J1-A-2 -> GND
  const j1Pins = Object.fromEntries(dsnRes.pcb.components[0].pins.map(p => [p.pin, p.net]));
  assert.strictEqual(j1Pins['A-1'], 'VCC', 'hyphenated pin ID A-1 must resolve via placed refdes');
  assert.strictEqual(j1Pins['A-2'], 'GND', 'hyphenated pin ID A-2 must resolve via placed refdes');
  // Check oblong pad width > height (len=1.0 + width=0.6 = 1.6mm x 0.6mm) and pin rotation 45 deg
  const fcu = dsnRes.pcb.layers.find(l => l.name === 'F.Cu');
  const oblongPad = fcu.pads.find(p => p[2] === 2);
  assert(oblongPad, 'must emit oblong path pad');
  assert(oblongPad[3] > oblongPad[4] * 2, `oblong pad must preserve length > width (got ${oblongPad[3]}x${oblongPad[4]})`);
  assert.strictEqual(Math.abs(oblongPad[5] - 315) < 0.2, true, `pin (rotate 45) must be preserved (got ${oblongPad[5]})`);
  // Check explicit drill = 0.8mm (TH_PAD) and attach off (no drill for OBLONG)
  const drillLyr = dsnRes.pcb.layers.find(l => l.group === 'drill');
  assert(drillLyr.pads.some(p => Math.abs(p[3] - 0.8) < 0.01), 'explicit (hole circle 80) drill must be 0.8mm');
  assert(drillLyr.pads.some(p => Math.abs(p[3] - 0.3) < 0.01), 'via drill must be 0.3mm');
  assert(fcu.lines.length >= 4, 'polyline_path + qarc must emit copper lines');
  assert(fcu.polys.length >= 1, 'wire polygon must emit copper pour polygon');
  const gndLyr = dsnRes.pcb.layers.find(l => l.name === 'GND');
  assert.strictEqual(gndLyr.type, 'POWER_GROUND', 'layer (type power) must map to POWER_GROUND');
  assert(dsnRes.pcb.layers.some(l => l.name === 'KEEPOUT'), 'keepout layer must be emitted');
  assert.deepStrictEqual(Array.from(dsnRes.pcb.net_classes.PWR), ['VCC', 'GND']);

  // ── 2. Allegro binary .brd (synthetic v16.x + error rejection) ────────────
  const brdBuf = buildSyntheticAllegroBrd();
  const brdRes = await api.parseNativeCadFile(makeFile('synth.brd', brdBuf), { expectedRole: 'pcb' });
  assert.strictEqual(brdRes.pcb.components.length, 1);
  assert.strictEqual(brdRes.pcb.components[0].refdes, 'R1');
  assert.strictEqual(brdRes.pcb.components[0].side, 'bot');
  assert.strictEqual(brdRes.pcb.components[0].rot, 90);
  assert(Math.abs(brdRes.pcb.components[0].x - 25.4) < 0.01);
  assert(Math.abs(brdRes.pcb.components[0].y - 12.7) < 0.01);
  assert(brdRes.pcb.nets.includes('VCC'));
  const topLyr = brdRes.pcb.layers.find(l => l.name === 'TOP');
  assert(topLyr && topLyr.lines.length >= 5, 'cline line + sampled word-swapped arc must emit segments');
  assert(brdRes.pcb.layers.find(l => l.group === 'drill').pads.length === 1);
  assert.strictEqual(brdRes.diagnostics.traceArcs, 1);

  // Unsupported Allegro major version (v17.x)
  const v17Buf = buildSyntheticAllegroBrd({ magic: 0x00140100 });
  let gotV17Err = false;
  try {
    await api.parseNativeCadFile(makeFile('v17.brd', v17Buf), { expectedRole: 'pcb' });
  } catch (err) {
    gotV17Err = api.isUnsupportedBinaryCadError(err) && /v17/i.test(err.message) && /ODB\+\+/i.test(err.message);
  }
  assert.strictEqual(gotV17Err, true, 'Allegro v17 must throw actionable unsupported-binary error');

  // ── 3. OrCAD OLE2 .DSN (synthetic CFB + MiniStream + security guards) ─────
  const orcadBuf = buildSyntheticOrcadDsn();
  const schRes = await api.parseNativeCadFile(makeFile('synth.DSN', orcadBuf), { expectedRole: 'sch' });
  assert.strictEqual(schRes.pages.length, 1);
  assert.strictEqual(schRes.pages[0].title, 'P01_Main');
  assert(Object.prototype.hasOwnProperty.call(schRes.schParts, 'R1'), 'OrCAD must parse placed instance R1');
  assert(schRes.pages[0].wires.some(w => w.net === 'VCC_3V3'), 'OrCAD must parse WireScalar on VCC_3V3');
  assert(schRes.pages[0].pins.some(p => p.ref === 'R1' && p.net === 'VCC_3V3'), 'OrCAD pin touching wire must inherit net VCC_3V3');

  // Security guard: bad sector_shift
  const badShift = Buffer.from(orcadBuf);
  badShift.writeUInt16LE(10, 0x1E);
  let errBadShift = false;
  try { await api.parseNativeCadFile(makeFile('badshift.DSN', badShift), { format: 'orcad-sch' }); }
  catch (e) { errBadShift = api.isUnsupportedBinaryCadError(e) && /sector_shift/i.test(e.message); }
  assert.strictEqual(errBadShift, true, 'bad sector_shift must be rejected');

  // Security guard: bad mini_sector_shift
  const badMini = buildSyntheticOrcadDsn({ miniSectorShift: 5 });
  let errBadMini = false;
  try { await api.parseNativeCadFile(makeFile('badmini.DSN', badMini), { format: 'orcad-sch' }); }
  catch (e) { errBadMini = api.isUnsupportedBinaryCadError(e) && /mini_sector_shift/i.test(e.message); }
  assert.strictEqual(errBadMini, true, 'bad mini_sector_shift must be rejected');

  // Security guard: FAT cycle
  const fatCycle = buildSyntheticOrcadDsn({ fatCycle: true });
  let errFatCycle = false;
  try { await api.parseNativeCadFile(makeFile('fatcycle.DSN', fatCycle), { format: 'orcad-sch' }); }
  catch (e) { errFatCycle = api.isUnsupportedBinaryCadError(e) && /cycle/i.test(e.message); }
  assert.strictEqual(errFatCycle, true, 'FAT cycle must be rejected without hanging');

  // Security guard: Directory tree cycle
  const dirCycle = buildSyntheticOrcadDsn({ dirCycle: true });
  let errDirCycle = false;
  try { await api.parseNativeCadFile(makeFile('dircycle.DSN', dirCycle), { format: 'orcad-sch' }); }
  catch (e) { errDirCycle = api.isUnsupportedBinaryCadError(e) && /cycle/i.test(e.message); }
  assert.strictEqual(errDirCycle, true, 'directory tree cycle must be rejected without hanging');

  // Disambiguation: Altium OLE2 (FileHeader without Library)
  const altiumBuf = buildSyntheticCfb([['FileHeader', Buffer.from('|HEADER=Protel for Windows\0')]]);
  let errAltium = false;
  try { await api.parseNativeCadFile(makeFile('altium.DSN', altiumBuf), { format: 'orcad-sch' }); }
  catch (e) { errAltium = api.isUnsupportedBinaryCadError(e) && /Altium/i.test(e.message); }
  assert.strictEqual(errAltium, true, 'Altium OLE2 must be rejected with specific message');

  // Disambiguation: Encrypted / non-OrCAD Library magic
  const encOrcad = buildSyntheticOrcadDsn({ libMagic: 'ENCRYPTED_ORCAD_FORMAT_17_4_0000' });
  let errEnc = false;
  try { await api.parseNativeCadFile(makeFile('enc.DSN', encOrcad), { format: 'orcad-sch' }); }
  catch (e) { errEnc = api.isUnsupportedBinaryCadError(e) && /EDIF 2\.0\.0/i.test(e.message); }
  assert.strictEqual(errEnc, true, 'non-OrCAD Library header must recommend EDIF 2.0.0 / OrCAD XML');

  console.log('ALL_CADENCE_TESTS_PASSED');
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""


@unittest.skipUnless(shutil.which("node"), "Node.js is required to test JS CAD parsers")
class CadenceNativeCadTests(unittest.TestCase):
    def test_cadence_allegro_orcad_and_specctra_suite(self) -> None:
        self.assertTrue(PROCESSOR_JS.is_file(), f"Missing {PROCESSOR_JS}")
        self.assertTrue(NATIVE_CAD_BUNDLE.is_file(), f"Missing {NATIVE_CAD_BUNDLE}")
        proc = subprocess.run(
            ["node", "-e", NODE_TEST_SCRIPT, str(PROCESSOR_JS), str(NATIVE_CAD_BUNDLE)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Cadence parser tests failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("ALL_CADENCE_TESTS_PASSED", proc.stdout)


if __name__ == "__main__":
    unittest.main()
