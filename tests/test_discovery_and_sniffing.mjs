import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const repoRoot = path.resolve(import.meta.dirname, '..');
const processorPath = path.resolve(
  repoRoot,
  process.env.PROCESSOR_PATH || 'source/vendor/processor.js'
);
const viewerUiPath = path.resolve(repoRoot, 'source/viewer_ui.py');

function loadProcessor() {
  const code = fs.readFileSync(processorPath, 'utf8');
  const sandbox = {
    globalThis: null,
    TextDecoder,
    TextEncoder,
    DecompressionStream,
    atob: (s) => Buffer.from(s, 'base64').toString('binary'),
    btoa: (s) => Buffer.from(s, 'binary').toString('base64'),
    console,
    Uint8Array,
    Uint16Array,
    Uint32Array,
    Int8Array,
    Int16Array,
    Int32Array,
    Float32Array,
    Float64Array,
    ArrayBuffer,
    DataView,
    Map,
    Set,
    WeakMap,
    Math,
    Number,
    String,
    Array,
    Object,
    RegExp,
    Error,
    TypeError,
    RangeError,
    JSON,
    Infinity,
    NaN,
    isFinite,
    isNaN,
    parseInt,
    parseFloat,
    Promise,
    setTimeout,
    clearTimeout,
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(code, sandbox, { filename: processorPath });
  assert.ok(sandbox.__XPROBE_PROCESSOR__, 'Expected __XPROBE_PROCESSOR__ to be registered');
  return sandbox.__XPROBE_PROCESSOR__;
}

function makeFile(name, data, webkitRelativePath = '') {
  const buf = typeof data === 'string'
    ? Buffer.from(data, 'utf8')
    : Buffer.from(data);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    webkitRelativePath,
    size: buf.byteLength,
    async arrayBuffer() {
      return ab.slice(0);
    },
    async text() {
      return Buffer.from(ab).toString('utf8');
    },
    slice(start = 0, end = buf.byteLength) {
      const sliced = ab.slice(start, end);
      return {
        async arrayBuffer() {
          return sliced;
        },
        async text() {
          return Buffer.from(sliced).toString('utf8');
        },
      };
    },
  };
}

// Minimal uncompressed (STORED, method 0) ZIP builder for deterministic tests
function buildZip(entries) {
  const crcTable = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    crcTable[i] = c >>> 0;
  }
  const crc32 = (bytes) => {
    let c = 0xffffffff;
    for (let i = 0; i < bytes.length; i++) c = crcTable[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };

  const localParts = [];
  const centralParts = [];
  let offset = 0;

  for (const [rawName, rawData] of entries) {
    const nameBytes = Buffer.from(rawName, 'utf8');
    const dataBytes = typeof rawData === 'string' ? Buffer.from(rawData, 'utf8') : Buffer.from(rawData);
    const crc = crc32(dataBytes);

    const localHdr = Buffer.alloc(30);
    localHdr.writeUInt32LE(0x04034b50, 0);
    localHdr.writeUInt16LE(20, 4);
    localHdr.writeUInt16LE(0, 6);
    localHdr.writeUInt16LE(0, 8); // method 0 = STORE
    localHdr.writeUInt16LE(0, 10);
    localHdr.writeUInt16LE(0, 12);
    localHdr.writeUInt32LE(crc, 14);
    localHdr.writeUInt32LE(dataBytes.length, 18);
    localHdr.writeUInt32LE(dataBytes.length, 22);
    localHdr.writeUInt16LE(nameBytes.length, 26);
    localHdr.writeUInt16LE(0, 28);
    localParts.push(localHdr, nameBytes, dataBytes);

    const centralHdr = Buffer.alloc(46);
    centralHdr.writeUInt32LE(0x02014b50, 0);
    centralHdr.writeUInt16LE(20, 4);
    centralHdr.writeUInt16LE(20, 6);
    centralHdr.writeUInt16LE(0, 8);
    centralHdr.writeUInt16LE(0, 10);
    centralHdr.writeUInt16LE(0, 12);
    centralHdr.writeUInt16LE(0, 14);
    centralHdr.writeUInt32LE(crc, 16);
    centralHdr.writeUInt32LE(dataBytes.length, 20);
    centralHdr.writeUInt32LE(dataBytes.length, 24);
    centralHdr.writeUInt16LE(nameBytes.length, 28);
    centralHdr.writeUInt16LE(0, 30);
    centralHdr.writeUInt16LE(0, 32);
    centralHdr.writeUInt16LE(0, 34);
    centralHdr.writeUInt16LE(0, 36);
    centralHdr.writeUInt32LE(0, 38);
    centralHdr.writeUInt32LE(offset, 42);
    centralParts.push(centralHdr, nameBytes);

    offset += localHdr.length + nameBytes.length + dataBytes.length;
  }

  const centralBuf = Buffer.concat(centralParts);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(centralBuf.length, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);

  return Buffer.concat([...localParts, centralBuf, eocd]);
}

const MINIMAL_GERBER_TOP = [
  '%FSLAX25Y25*%',
  '%MOMM*%',
  '%ADD10C,1.0000*%',
  'D10*',
  'X100000Y100000D03*',
  'X200000Y100000D03*',
  'M02*',
].join('\n');

const MINIMAL_GENCAD = [
  '$HEADER',
  'GENCAD 1.4',
  'USER "xprobe-test"',
  'UNITS MM',
  '$ENDHEADER',
  '$BOARD',
  'LINE 0 0 50 0',
  'LINE 50 0 50 30',
  'LINE 50 30 0 30',
  'LINE 0 30 0 0',
  '$ENDBOARD',
  '$PADS',
  'PAD P1 ROUND 0',
  'CIRCLE 0 0 0.8',
  '$ENDPADS',
  '$SHAPES',
  'SHAPE R0603',
  'PIN 1 P1 -0.8 0 TOP 0 0',
  'PIN 2 P1 0.8 0 TOP 0 0',
  '$ENDSHAPES',
  '$COMPONENTS',
  'COMPONENT R1',
  'PLACE 10 10',
  'LAYER TOP',
  'ROTATION 0',
  'SHAPE R0603 0 0',
  '$ENDCOMPONENTS',
].join('\n');

const MINIMAL_IPC2581 = [
  '<?xml version="1.0" encoding="UTF-8"?>',
  '<IPC-2581 revision="B">',
  '  <Content roleRef="Owner"></Content>',
  '  <Ecad name="test">',
  '    <CadHeader units="MILLIMETER"/>',
  '    <CadData></CadData>',
  '  </Ecad>',
  '</IPC-2581>',
].join('\n');

const SAMPLE_KICAD_POS = [
  '### Footprint positions - created on 2026-01-01 ###',
  '## Unit = mm, Angle = deg.',
  '# Ref     Val       Package                PosX       PosY       Rot  Side',
  'R1        10k       R_0603                 10.0000    10.0000   0.0   top',
  'C1        100nF     C_0603                 20.0000    10.0000  90.0   top',
].join('\n');

const SAMPLE_PNP_CSV = [
  'Designator,Mid X,Mid Y,Layer,Rotation,Value,Package',
  'U1,15.5mm,12.0mm,Top,0,STM32F4,LQFP64',
].join('\n');

const SAMPLE_BOM_CSV = [
  'Designator,MPN,Manufacturer,Description,Value',
  '"C1, C2",GRM188R71H104KA93D,Murata,"CAP CER 0.1UF 50V X7R 10% 0603",100nF',
  'R1-R3,RC0603FR-0710KL,Yageo,"RES 10K OHM 1% 0603",10k',
].join('\n');

const proc = loadProcessor();

test('discoverDesignFiles traverses nested folders and filters junk entries', () => {
  const files = [
    makeFile('main_sch.pdf', '%PDF-1.4', 'Project/Docs/Schematic/main_sch.pdf'),
    makeFile('top.gtl', MINIMAL_GERBER_TOP, 'Project/Outputs/Fab/Gerbers/top.gtl'),
    makeFile('board.pos', SAMPLE_KICAD_POS, 'Project/Outputs/Assembly/PnP/board.pos'),
    makeFile('bom_rev2.csv', SAMPLE_BOM_CSV, 'Project/Outputs/Assembly/BOM/bom_rev2.csv'),
    makeFile('.DS_Store', 'junk', 'Project/.DS_Store'),
    makeFile('._top.gtl', 'junk', 'Project/__MACOSX/Outputs/._top.gtl'),
    makeFile('~$bom.xlsx', 'lock', 'Project/Outputs/Assembly/BOM/~$bom.xlsx'),
    makeFile('config', 'git', 'Project/.git/config'),
  ];

  const res = proc.discoverDesignFiles(files);
  assert.equal(res.omittedCount, 4);
  assert.equal(res.directCount, 4);
  assert.equal(res.files.sch?.name, 'main_sch.pdf');
  assert.equal(res.files.bom?.name, 'bom_rev2.csv');
  assert.ok(res.files.odb?.isGerberSet, 'Expected loose Gerber + PnP set');
  assert.deepEqual(
    Array.from(res.files.odb.files, (f) => f.name).sort(),
    ['board.pos', 'top.gtl']
  );
});

test('discoverDesignFiles does not let arbitrary .xml or .zip hijack odb', () => {
  const files = [
    makeFile('project_settings.xml', '<settings><board>rev1</board></settings>'),
    makeFile('board_notes.xml', '<notes/>'),
    makeFile('release_pkg.zip', buildZip([['matrix/matrix', 'STEP {\n  NAME=PCB\n}\n']])),
  ];

  const res = proc.discoverDesignFiles(files);
  assert.equal(res.files.odb, null, 'Expected .xml and .zip to be deferred to content sniffing');
});

test('detectFabricationFormat sniffs un-keyworded .zip archives (ODB++, Gerber, IPC-2581, GenCAD) and rejects unrelated files', async () => {
  const odbZip = makeFile(
    'archive_01.zip',
    buildZip([['pcb_export/matrix/matrix', 'STEP {\n  NAME=PCB\n}\n']])
  );
  const gerberZip = makeFile(
    'archive_02.zip',
    buildZip([['layers/top_copper.gtl', MINIMAL_GERBER_TOP]])
  );
  const ipcZip = makeFile(
    'archive_03.zip',
    buildZip([['nested/board_data.xml', MINIMAL_IPC2581]])
  );
  const gencadZip = makeFile(
    'archive_04.zip',
    buildZip([['export/layout.cad', MINIMAL_GENCAD]])
  );
  const unrelatedZip = makeFile(
    'docs.zip',
    buildZip([['readme.txt', 'hello world'], ['meta.xml', '<meta/>']])
  );
  const unrelatedXml = makeFile('settings.xml', '<settings><version>1</version></settings>');
  const ipcXml = makeFile('fab_data.xml', MINIMAL_IPC2581);

  assert.equal(await proc.detectFabricationFormat(odbZip), 'odb');
  assert.equal(await proc.detectFabricationFormat(gerberZip), 'gerber');
  assert.equal(await proc.detectFabricationFormat(ipcZip), 'ipc2581');
  assert.equal(await proc.detectFabricationFormat(gencadZip), 'gencad');
  assert.equal(await proc.detectFabricationFormat(unrelatedZip), null);
  assert.equal(await proc.detectFabricationFormat(unrelatedXml), null);
  assert.equal(await proc.detectFabricationFormat(ipcXml), 'ipc2581');
});

test('parseFabricationFile parses zipped GenCAD and throws clear error on unsupported formats', async () => {
  const gencadZip = makeFile(
    'board_files.zip',
    buildZip([['cad/main.gcd', MINIMAL_GENCAD]])
  );
  const parsed = await proc.parseFabricationFile(gencadZip);
  assert.ok(parsed && parsed.pcb, 'Expected parsed GenCAD PCB');
  assert.equal(parsed.pcb.components.length, 1);
  assert.equal(parsed.pcb.components[0].refdes, 'R1');

  const unrelatedXml = makeFile('random.xml', '<foo><bar/></foo>');
  await assert.rejects(
    () => proc.parseFabricationFile(unrelatedXml),
    /Unsupported or unrecognized PCB fabrication format/i
  );

  const unrelatedZip = makeFile('random.zip', buildZip([['notes.txt', 'not a pcb']]));
  await assert.rejects(
    () => proc.parseFabricationFile(unrelatedZip),
    /Unsupported or unrecognized PCB fabrication format/i
  );
});

test('loose .pos, .cpl, and PnP .csv enrich loose Gerber set without false-positiving on BOM CSV', async () => {
  const topGtl = makeFile('top.gtl', MINIMAL_GERBER_TOP);
  const posFile = makeFile('board.pos', SAMPLE_KICAD_POS);
  const cplFile = makeFile('extra.cpl', SAMPLE_PNP_CSV);
  const pnpCsv = makeFile('placement.csv', SAMPLE_PNP_CSV);
  const pnpCsvMm = makeFile('pos_mm.csv', 'Designator,Footprint,Mid X(mm),Mid Y(mm),Layer,Rotation\nR2,0603,12.5,24.0,Top,90\n');
  const pnpCsvMil = makeFile('pick_mil.csv', 'Ref,Center-X(mil),Center-Y(in),Side,Rot\nC2,1000,2.0,Bottom,180\n');
  const misnamedBomCsv = makeFile('board_cpl.csv', SAMPLE_BOM_CSV);
  const bomCsv = makeFile('parts.csv', SAMPLE_BOM_CSV);

  assert.equal(await proc.isPnpFile(posFile), true);
  assert.equal(await proc.isPnpFile(cplFile), true);
  assert.equal(await proc.isPnpFile(pnpCsv), true);
  assert.equal(await proc.isPnpFile(pnpCsvMm), true, 'Unit-suffixed Mid X(mm)/Mid Y(mm) must match PnP');
  assert.equal(await proc.isPnpFile(pnpCsvMil), true, 'Unit-suffixed Center-X(mil)/Center-Y(in) must match PnP');
  assert.equal(await proc.isPnpFile(misnamedBomCsv), false, 'BOM CSV named board_cpl.csv must not match PnP');
  assert.equal(await proc.isPnpFile(bomCsv), false, 'BOM CSV with X7R in description must not match PnP');

  assert.equal(await proc.isBomCsvFile(bomCsv), true);
  assert.equal(await proc.isBomCsvFile(misnamedBomCsv), true);
  assert.equal(await proc.isBomCsvFile(pnpCsv), false);

  const gerberSet = {
    name: 'demo_gerber_set (3 files)',
    isGerberSet: true,
    files: [topGtl, posFile, pnpCsv],
    size: topGtl.size + posFile.size + pnpCsv.size,
  };
  const parsed = await proc.parseFabricationFile(gerberSet);
  const refs = Array.from(parsed.pcb.components, (c) => c.refdes).sort();
  assert.deepEqual(refs, ['C1', 'R1', 'U1']);
});

test('parseBomXlsxFile parses CSV BOM rows using shared row mapping and prefers .xlsx in discovery', async () => {
  const bomCsv = makeFile('assembly_bom.csv', SAMPLE_BOM_CSV);
  const bom = await proc.parseBomXlsxFile(bomCsv);
  assert.equal(bom.C1.mpn, 'GRM188R71H104KA93D');
  assert.equal(bom.C1.mfg, 'Murata');
  assert.equal(bom.C1.value, '100nF');
  assert.equal(bom.C1.voltage, '50V');
  assert.equal(bom.C1.package, '0603');
  assert.equal(bom.C2.mpn, 'GRM188R71H104KA93D');
  assert.equal(bom.R1.mpn, 'RC0603FR-0710KL');
  assert.equal(bom.R2.mpn, 'RC0603FR-0710KL');
  assert.equal(bom.R3.mpn, 'RC0603FR-0710KL');

  // Discovery prefers .xlsx over .csv and ignores PnP-named .csv
  const xlsxBom = makeFile('BOM_main.xlsx', 'dummy');
  const pnpCsv = makeFile('board_cpl.csv', SAMPLE_PNP_CSV);
  const resWithXlsx = proc.discoverDesignFiles([bomCsv, pnpCsv, xlsxBom]);
  assert.equal(resWithXlsx.files.bom?.name, 'BOM_main.xlsx');

  const resOnlyPnpCsv = proc.discoverDesignFiles([pnpCsv]);
  assert.equal(resOnlyPnpCsv.files.bom, null);
});

test('viewer_ui.py extractDroppedFiles recurses nested folders with depth and file count guards', async () => {
  const uiSrc = fs.readFileSync(viewerUiPath, 'utf8');
  const start = uiSrc.indexOf('async function extractDroppedFiles(dataTransfer)');
  assert.ok(start >= 0, 'Expected extractDroppedFiles in viewer_ui.py');
  const end = uiSrc.indexOf('\n  if (dropzone && directFilesInput)', start);
  assert.ok(end > start, 'Expected end of extractDroppedFiles');
  const fnCode = uiSrc.slice(start, end);

  const ctx = {};
  vm.runInNewContext(`${fnCode}\nthis.extractDroppedFiles = extractDroppedFiles;`, ctx);

  const mkFileEntry = (name) => ({
    name,
    isFile: true,
    isDirectory: false,
    file(cb) { cb(makeFile(name, 'x')); },
  });
  const mkDirEntry = (name, children) => ({
    name,
    isFile: false,
    isDirectory: true,
    createReader() {
      let read = false;
      return {
        readEntries(cb) {
          if (!read) { read = true; cb(children); }
          else cb([]);
        },
      };
    },
  });

  // Nested 3 levels + junk __MACOSX / hidden dir + deeper than depth 8
  let deep = mkFileEntry('too_deep.gtl');
  for (let i = 0; i < 10; i++) deep = mkDirEntry(`lvl_${i}`, [deep]);

  const root = mkDirEntry('Export', [
    mkDirEntry('Outputs', [
      mkDirEntry('Gerbers', [mkFileEntry('top.gtl'), mkFileEntry('bot.gbl')]),
    ]),
    mkDirEntry('__MACOSX', [mkFileEntry('._top.gtl')]),
    mkDirEntry('.git', [mkFileEntry('config')]),
    deep,
  ]);

  const dt = {
    files: [],
    items: [{ kind: 'file', webkitGetAsEntry: () => root }],
  };
  const dropped = await ctx.extractDroppedFiles(dt);
  assert.deepEqual(
    Array.from(dropped, (f) => f.name).sort(),
    ['bot.gbl', 'top.gtl']
  );

  // File count cap guard (MAX_DROP_FILES = 5000)
  const manyChildren = [];
  for (let i = 0; i < 5100; i++) manyChildren.push(mkFileEntry(`f_${i}.txt`));
  const bigDir = mkDirEntry('Huge', manyChildren);
  const capped = await ctx.extractDroppedFiles({
    files: [],
    items: [{ kind: 'file', webkitGetAsEntry: () => bigDir }],
  });
  assert.equal(capped.length, 5000);
});

test('viewer_ui.py handleSelectedFiles sniffs un-keyworded zips past unrelated xml, attaches loose PnP, and disambiguates CSV BOMs', async () => {
  const uiSrc = fs.readFileSync(viewerUiPath, 'utf8');
  const start = uiSrc.indexOf('async function handleSelectedFiles(rawFiles)');
  assert.ok(start >= 0, 'Expected handleSelectedFiles in viewer_ui.py');
  const end = uiSrc.indexOf('\n  if (directFilesInput)', start);
  assert.ok(end > start, 'Expected end of handleSelectedFiles');
  const fnCode = uiSrc.slice(start, end);

  const createHarness = () => {
    const state = {
      stagedFiles: { sch: null, odb: null, bom: null, netlist: null, schCcz: null, pcbCcz: null, model3d: null, model3dLib: null },
      lastErrorHtml: '',
      processed: false,
    };
    const ctx = {
      isProcessingFolder: false,
      stagedFiles: state.stagedFiles,
      stagedCompanionLibs: [],
      loadOfflineProcessor: async () => proc,
      folderStatus: { innerHTML: '' },
      window: { announceStatus() {} },
      esc: (s) => String(s || ''),
      buildCceWarningHtml: () => '',
      buildCceWarningText: () => '',
      renderStagedStatus: (html = '') => { state.lastErrorHtml = html; },
      getStagedSummary: () => ({ fullReady: false, singleReady: 'original-pcb' }),
      processStagedFiles: async () => { state.processed = true; },
    };
    vm.runInNewContext(`${fnCode}\nthis.handleSelectedFiles = handleSelectedFiles;`, ctx);
    return { ctx, state };
  };

  // Case 1: Unrelated .xml + un-keyworded GenCAD .zip -> .zip wins, .xml ignored
  {
    const { ctx, state } = createHarness();
    const unrelatedXml = makeFile('project_meta.xml', '<meta><name>demo</name></meta>');
    const gencadZip = makeFile('release_01.zip', buildZip([['cad/board.cad', MINIMAL_GENCAD]]));
    await ctx.handleSelectedFiles([unrelatedXml, gencadZip]);
    assert.equal(state.stagedFiles.odb?.name, 'release_01.zip');
  }

  // Case 2: Single loose Gerber + PnP CSV + BOM CSV -> Gerber upgraded to gerber_set with PnP CSV, BOM gets BOM CSV
  {
    const { ctx, state } = createHarness();
    const topGtl = makeFile('top.gtl', MINIMAL_GERBER_TOP);
    const pnpCsv = makeFile('coords.csv', SAMPLE_PNP_CSV);
    const bomCsv = makeFile('parts.csv', SAMPLE_BOM_CSV);
    const junkCsv = makeFile('random_log.csv', 'timestamp,message\n1,hello\n');
    await ctx.handleSelectedFiles([topGtl, junkCsv, pnpCsv, bomCsv]);
    assert.ok(state.stagedFiles.odb?.isGerberSet, 'Expected single Gerber + PnP CSV to become gerber_set');
    assert.deepEqual(
      Array.from(state.stagedFiles.odb.files, (f) => f.name).sort(),
      ['coords.csv', 'top.gtl']
    );
    assert.equal(state.stagedFiles.bom?.name, 'parts.csv');
  }

  // Case 3: Existing .xlsx BOM must not be overwritten by a .csv BOM or PnP .csv
  {
    const { ctx, state } = createHarness();
    const xlsxBom = makeFile('BOM_final.xlsx', 'xlsx-bytes');
    const bomCsv = makeFile('parts.csv', SAMPLE_BOM_CSV);
    await ctx.handleSelectedFiles([xlsxBom]);
    assert.equal(state.stagedFiles.bom?.name, 'BOM_final.xlsx');
    await ctx.handleSelectedFiles([bomCsv]);
    assert.equal(state.stagedFiles.bom?.name, 'BOM_final.xlsx');
  }

  // Case 4: Unrelated .csv alone does not stage as BOM
  {
    const { ctx, state } = createHarness();
    const junkCsv = makeFile('metrics.csv', 'colA,colB\n1,2\n');
    await ctx.handleSelectedFiles([junkCsv]);
    assert.equal(state.stagedFiles.bom, null);
  }
});
