#!/usr/bin/env node
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const processorPath = path.resolve(
  process.argv[2] || path.join(path.dirname(new URL(import.meta.url).pathname), 'vendor', 'processor.js')
);

function loadProcessor(filePath) {
  const code = fs.readFileSync(filePath, 'utf8');
  const sandbox = {
    globalThis: null,
    global: null,
    self: null,
    console,
    TextDecoder,
    TextEncoder,
    Uint8Array,
    Uint16Array,
    Uint32Array,
    Int32Array,
    Float32Array,
    Float64Array,
    ArrayBuffer,
    DataView,
    Math,
    Number,
    Object,
    Array,
    Set,
    Map,
    Error,
    RangeError,
    TypeError,
    RegExp,
    JSON,
    Promise,
    setTimeout,
    clearTimeout,
  };
  sandbox.globalThis = sandbox;
  sandbox.global = sandbox;
  sandbox.self = sandbox;
  vm.runInNewContext(code, sandbox, { filename: filePath });
  assert.ok(sandbox.__XPROBE_PROCESSOR__?.parse3dModelFile, 'parse3dModelFile should be exported');
  return sandbox.__XPROBE_PROCESSOR__;
}

function writeU3dString(dv, offset, str) {
  const bytes = new TextEncoder().encode(str);
  dv.setUint16(offset, bytes.length, true);
  new Uint8Array(dv.buffer, dv.byteOffset + offset + 2, bytes.length).set(bytes);
  return offset + 2 + bytes.length;
}

function pad4(n) {
  return Math.ceil(n / 4) * 4;
}

function makeBlock(btype, payloadBytes, msize = 0, omitTrailingPad = false) {
  const dsize = payloadBytes.length;
  const total = omitTrailingPad ? 12 + dsize : 12 + pad4(dsize) + pad4(msize);
  const out = new Uint8Array(total);
  const dv = new DataView(out.buffer);
  dv.setUint32(0, btype, true);
  dv.setUint32(4, dsize, true);
  dv.setUint32(8, msize, true);
  out.set(payloadBytes, 12);
  return out;
}

function concatBytes(parts) {
  const total = parts.reduce((acc, p) => acc + p.length, 0);
  const out = new Uint8Array(total);
  let off = 0;
  for (const p of parts) {
    out.set(p, off);
    off += p.length;
  }
  return out;
}

async function runTests() {
  const proc = loadProcessor(processorPath);
  const parse = (name, bytes) =>
    proc.parse3dModelFile({
      name,
      arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    });

  // 1) 12-byte infinite loop input (dsize=0, msize=0xFFFFFFF4)
  {
    const loopBytes = new Uint8Array([0x55, 0x33, 0x44, 0x00, 0, 0, 0, 0, 0xf4, 0xff, 0xff, 0xff]);
    const t0 = Date.now();
    const res = await parse('loop.u3d', loopBytes);
    assert.ok(Date.now() - t0 < 1000, '12-byte msize=0xFFFFFFF4 input must not hang');
    assert.equal(res.meshes.length, 0);
  }

  // 2) Modifier chain sub-block with modCount=0xFFFFFFFF and subMsize=0xFFFFFFF4
  {
    const header = makeBlock(0x00443355, new Uint8Array(0));
    const chainPayload = new Uint8Array(32);
    const cdv = new DataView(chainPayload.buffer);
    let o = writeU3dString(cdv, 0, 'C'); // 3 bytes -> n1 = 3
    cdv.setUint32(o, 0, true); // chainType = 0 (Node)
    cdv.setUint32(o + 4, 0, true); // chainAttributes
    o = pad4(o + 8); // 12
    cdv.setUint32(o, 0xffffffff, true); // huge modCount
    o += 4; // 16
    cdv.setUint32(o, 0xffffff21, true); // Group Node sub-block
    cdv.setUint32(o + 4, 0, true); // subDsize = 0
    cdv.setUint32(o + 8, 0xfffffff4, true); // subMsize = 0xFFFFFFF4
    const chainBlock = makeBlock(0xffffff14, chainPayload);
    const bytes = concatBytes([header, chainBlock]);
    const t0 = Date.now();
    const res = await parse('modchain_loop.u3d', bytes);
    assert.ok(Date.now() - t0 < 1000, 'modifier chain subMsize=0xFFFFFFF4 input must not hang');
    assert.equal(res.meshes.length, 0);
  }

  // 3) 68-byte unbounded faceCount input (0xffffff3b block with faceCount=0x40000000, posCount=1)
  {
    const oomBuf = new ArrayBuffer(68);
    const dv = new DataView(oomBuf);
    dv.setUint32(0, 0x00443355, true);
    dv.setUint32(12, 0xffffff3b, true);
    dv.setUint32(16, 44, true);
    dv.setUint32(30, 0x40000000, true);
    dv.setUint32(34, 1, true);
    const t0 = Date.now();
    await assert.rejects(
      () => parse('oom.u3d', new Uint8Array(oomBuf)),
      /face count.*exceeds limit/i,
      'faceCount=0x40000000 must be rejected with a descriptive error'
    );
    assert.ok(Date.now() - t0 < 1000, 'faceCount=0x40000000 rejection must be immediate');
  }

  // 4) Implausible faceCount under MAX_U3D_FACES cap (faceCount=4_000_000 with 4 tail bytes)
  {
    const payload = new Uint8Array(2 + 28 + 3 * 12 + 4); // empty name + header + 3 verts + 4 tail bytes
    const pdv = new DataView(payload.buffer);
    pdv.setUint16(0, 0, true); // empty name
    pdv.setUint32(2 + 4, 4_000_000, true); // faceCount
    pdv.setUint32(2 + 8, 3, true); // posCount = 3
    const bytes = concatBytes([makeBlock(0x00443355, new Uint8Array(0)), makeBlock(0xffffff3b, payload)]);
    const t0 = Date.now();
    await assert.rejects(
      () => parse('implausible_faces.u3d', bytes),
      /face count.*exceeds limit/i,
      'implausible faceCount for remaining buffer must be rejected'
    );
    assert.ok(Date.now() - t0 < 1000);
  }

  // 5) Huge normCount/diffCount/specCount/texCount overflow values
  {
    const payload = new Uint8Array(2 + 28 + 12 + 4);
    const pdv = new DataView(payload.buffer);
    pdv.setUint16(0, 0, true);
    pdv.setUint32(2 + 4, 1, true); // faceCount = 1
    pdv.setUint32(2 + 8, 1, true); // posCount = 1
    pdv.setUint32(2 + 12, 0xffffffff, true); // normCount
    pdv.setUint32(2 + 16, 0xffffffff, true); // diffCount
    pdv.setUint32(2 + 20, 0xffffffff, true); // specCount
    pdv.setUint32(2 + 24, 0xffffffff, true); // texCount
    const bytes = concatBytes([makeBlock(0x00443355, new Uint8Array(0)), makeBlock(0xffffff3b, payload)]);
    const res = await parse('attr_overflow.u3d', bytes);
    assert.equal(res.meshes.length, 0);
  }

  // 6) Valid U3D file with modifier chain + CLOD mesh and omitted trailing padding on final block
  {
    const header = makeBlock(0x00443355, new Uint8Array(0));

    // Model Node sub-block inside Modifier Chain
    const subPayload = new Uint8Array(32);
    const sdv = new DataView(subPayload.buffer);
    let so = writeU3dString(sdv, 0, 'U1'); // 4 bytes
    sdv.setUint32(so, 0, true); // parentCnt = 0
    so += 4; // 8
    so = writeU3dString(sdv, so, 'MeshA'); // 7 bytes -> 15
    const subBlock = makeBlock(0xffffff22, subPayload.subarray(0, so));

    const chainHead = new Uint8Array(16);
    const chdv = new DataView(chainHead.buffer);
    let co = writeU3dString(chdv, 0, 'U1'); // 4 bytes
    chdv.setUint32(co, 0, true); // chainType = Node
    chdv.setUint32(co + 4, 0, true); // attrs
    co = pad4(co + 8); // 12
    chdv.setUint32(co, 1, true); // modCount = 1
    const chainBlock = makeBlock(0xffffff14, concatBytes([chainHead, subBlock]));

    // CLOD Base Mesh Continuation block with 3 vertices, 1 face, and non-4-aligned final length (omitted trailing padding)
    const meshName = 'MeshA'; // 2 + 5 = 7 bytes
    const tailLen = 8; // 8 bytes of compressed face bitstream (4 bytes ShadingID=0 + 4 bytes vertex indices)
    const meshPayloadLen = 2 + meshName.length + 28 + 3 * 12 + tailLen; // 7 + 28 + 36 + 8 = 79 bytes (not divisible by 4!)
    assert.notEqual(meshPayloadLen % 4, 0, 'test payload should omit trailing 4-byte padding');
    const meshPayload = new Uint8Array(meshPayloadLen);
    const mdv = new DataView(meshPayload.buffer);
    let mo = writeU3dString(mdv, 0, meshName); // 7
    mdv.setUint32(mo, 0, true); // chainIndex
    mdv.setUint32(mo + 4, 1, true); // faceCount = 1
    mdv.setUint32(mo + 8, 3, true); // posCount = 3
    mo += 28; // 35
    // 3 non-collinear vertices
    const verts = [0, 0, 0, 10, 0, 0, 0, 10, 0];
    for (let i = 0; i < verts.length; i++) mdv.setFloat32(mo + i * 4, verts[i], true);
    // Remaining 8 bytes at mo + 36 are zeros (valid bitstream for ShadingID=0 + indices)
    const meshBlock = makeBlock(0xffffff3b, meshPayload, 0, true);

    const bytes = concatBytes([header, chainBlock, meshBlock]);
    const res = await parse('valid_unpadded.u3d', bytes);
    assert.equal(res.meshes.length, 1, 'valid U3D mesh with omitted final padding must parse');
    assert.equal(res.meshes[0].triCount, 1);
    assert.equal(res.meshes[0].positions.length, 9);
    assert.equal(res.meshes[0].refdes, 'U1');
  }

  console.log(`PASS: all U3D bounds regression tests passed for ${path.relative(process.cwd(), processorPath)}`);
}

runTests().catch((err) => {
  console.error(err);
  process.exit(1);
});
