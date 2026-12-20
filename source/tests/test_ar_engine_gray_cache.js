'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { performance } = require('perf_hooks');

const AR_ENGINE_PATH = path.resolve(__dirname, '../vendor/ar_engine.js');

function loadArEngine() {
  const code = fs.readFileSync(AR_ENGINE_PATH, 'utf8');
  const sandbox = {
    window: {},
    globalThis: {},
    console,
    Math,
    Float32Array,
    Float64Array,
    Int32Array,
    Uint8Array,
    Uint8ClampedArray,
    Array,
    Object,
    Number,
    String,
    Map,
    Set,
    Error,
    Date,
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  vm.runInNewContext(code, sandbox, { filename: AR_ENGINE_PATH });
  return sandbox.XprobeAR;
}

function createMockCv(hooks = {}) {
  const counts = {
    matFromImageData: 0,
    cvtColor: 0,
    matClone: 0,
    matCopyTo: 0,
    sobel: 0,
    refSobel: 0,
    liveSobel: 0,
    matAlloc: 0,
    matDelete: 0,
    liveMats: 0,
  };

  let nextId = 1;
  const liveMatSet = new Set();

  class Mat {
    constructor(rows = 0, cols = 0, channels = 1, data = null) {
      this._id = nextId++;
      this.rows = rows;
      this.cols = cols;
      this._channels = channels;
      this._deleted = false;
      this._tag = '';
      this.data = data || (rows && cols ? new Uint8Array(rows * cols * channels) : new Uint8Array(0));
      this.data64F = new Float64Array(9);
      counts.matAlloc++;
      counts.liveMats++;
      liveMatSet.add(this);
    }
    channels() { return this._channels; }
    empty() { return this.rows === 0 || this.cols === 0; }
    isDeleted() { return this._deleted; }
    intAt() { return 0; }
    floatAt(r, c) { return (r === 0 && c === 0) ? 0.85 : 0; }
    clone() {
      if (this._deleted) throw new Error(`clone() on deleted Mat #${this._id}`);
      counts.matClone++;
      const copy = new Uint8Array(this.data.length);
      copy.set(this.data);
      const m = new Mat(this.rows, this.cols, this._channels, copy);
      m.data64F.set(this.data64F);
      return m;
    }
    copyTo(dst) {
      if (this._deleted) throw new Error(`copyTo() from deleted Mat #${this._id}`);
      if (!dst || dst._deleted) throw new Error('copyTo() into deleted/missing Mat');
      counts.matCopyTo++;
      dst.rows = this.rows;
      dst.cols = this.cols;
      dst._channels = this._channels;
      if (!dst.data || dst.data.length !== this.data.length) {
        dst.data = new Uint8Array(this.data.length);
      }
      dst.data.set(this.data);
      dst.data64F.set(this.data64F);
    }
    delete() {
      if (this._deleted) throw new Error(`Double delete on Mat #${this._id}`);
      this._deleted = true;
      counts.matDelete++;
      counts.liveMats--;
      liveMatSet.delete(this);
    }
  }
  Mat.zeros = (h, w) => new Mat(h, w, 1);

  class Disposable {
    constructor() { this._deleted = false; }
    delete() { this._deleted = true; }
  }
  class MatVector extends Disposable {
    constructor() { super(); this._items = []; }
    push_back(m) { this._items.push(m); }
    size() { return this._items.length; }
    get(i) { return this._items[i]; }
  }
  class KeyPointVector extends Disposable { size() { return 0; } }
  class DMatchVector extends Disposable { size() { return 0; } }
  class ORB extends Disposable { detectAndCompute() {} }
  class BFMatcher extends Disposable { match() {} }
  class aruco_DetectorParameters extends Disposable {}
  class aruco_RefineParameters extends Disposable {}
  class aruco_ArucoDetector extends Disposable {
    detectMarkers(gray) {
      if (gray.isDeleted()) throw new Error('detectMarkers called on deleted Mat');
      if (hooks.onDetectMarkers) hooks.onDetectMarkers(gray);
    }
  }
  class aruco_CharucoBoard extends Disposable {}
  class aruco_CharucoParameters extends Disposable {}
  class aruco_CharucoDetector extends Disposable {
    detectBoard(gray) {
      if (gray.isDeleted()) throw new Error('detectBoard called on deleted Mat');
      if (hooks.onDetectBoard) hooks.onDetectBoard(gray);
    }
  }
  class Size { constructor(w, h) { this.width = w; this.height = h; } }
  class Scalar { constructor(...args) { this.vals = args; } }
  class TermCriteria { constructor(t, c, e) { this.type = t; this.maxCount = c; this.epsilon = e; } }

  const cv = {
    counts,
    liveMatSet,
    Mat,
    MatVector,
    KeyPointVector,
    DMatchVector,
    ORB,
    BFMatcher,
    aruco_DetectorParameters,
    aruco_RefineParameters,
    aruco_ArucoDetector,
    aruco_CharucoBoard,
    aruco_CharucoParameters,
    aruco_CharucoDetector,
    Size,
    Scalar,
    TermCriteria,
    DICT_5X5_100: 1,
    CORNER_REFINE_SUBPIX: 1,
    COLOR_RGBA2GRAY: 11,
    CV_8UC1: 0,
    CV_16S: 3,
    CV_32SC1: 4,
    CV_32SC2: 12,
    CV_32FC2: 13,
    CV_64FC1: 6,
    INTER_LINEAR: 1,
    BORDER_REPLICATE: 1,
    NORM_HAMMING: 6,
    TM_CCOEFF_NORMED: 5,
    TermCriteria_EPS: 2,
    TermCriteria_COUNT: 1,
    getPredefinedDictionary() { return new Disposable(); },
    matFromImageData(imgData) {
      counts.matFromImageData++;
      const copy = new Uint8Array(imgData.data.length);
      copy.set(imgData.data);
      const m = new Mat(imgData.height, imgData.width, 4, copy);
      m._tag = imgData._tag || '';
      return m;
    },
    matFromArray(rows, cols, type, arr) {
      const m = new Mat(rows, cols, 1, new Uint8Array(arr.length));
      if (arr.length === 9) m.data64F.set(arr);
      return m;
    },
    cvtColor(src, dst) {
      if (hooks.onCvtColor) hooks.onCvtColor(src, dst);
      counts.cvtColor++;
      const n = src.rows * src.cols;
      dst.rows = src.rows;
      dst.cols = src.cols;
      dst._channels = 1;
      dst._tag = src._tag;
      dst.data = new Uint8Array(n);
      const s = src.data;
      const d = dst.data;
      for (let i = 0, j = 0; i < n; i++, j += 4) {
        d[i] = (s[j] * 77 + s[j + 1] * 150 + s[j + 2] * 29) >> 8;
      }
    },
    fillPoly() {},
    goodFeaturesToTrack(gray, pts) {
      if (gray.isDeleted()) throw new Error('goodFeaturesToTrack on deleted Mat');
      if (hooks.onGoodFeatures) hooks.onGoodFeatures(gray, pts);
      pts.rows = 30;
      pts.cols = 1;
      pts.data = new Uint8Array(30 * 8);
    },
    calcOpticalFlowPyrLK(prevGray, currGray, prevPts, nextPts, status, err) {
      if (prevGray.isDeleted() || currGray.isDeleted()) {
        throw new Error('calcOpticalFlowPyrLK on deleted Mat');
      }
      if (hooks.onCalcLK) hooks.onCalcLK(prevGray, currGray);
      nextPts.rows = prevPts.rows;
      nextPts.cols = 1;
      status.rows = prevPts.rows;
      status.cols = 1;
      status.data = new Uint8Array(prevPts.rows);
      err.rows = prevPts.rows;
      err.cols = 1;
    },
    warpPerspective(src, dst, hMat, size) {
      if (src.isDeleted()) throw new Error('warpPerspective on deleted Mat');
      if (hooks.onWarpPerspective) hooks.onWarpPerspective(src, dst);
      dst.rows = size.height;
      dst.cols = size.width;
      dst._channels = 1;
      dst._tag = 'live_warp';
      dst.data = new Uint8Array(size.width * size.height);
    },
    Sobel(src, dst) {
      if (src.isDeleted()) throw new Error('Sobel on deleted Mat');
      if (hooks.onSobel) hooks.onSobel(src, dst);
      counts.sobel++;
      if (src._tag === 'ref') counts.refSobel++;
      else counts.liveSobel++;
      const n = src.rows * src.cols;
      dst.rows = src.rows;
      dst.cols = src.cols;
      dst._channels = 1;
      dst._tag = src._tag;
      dst.data = new Uint8Array(n);
      for (let i = 0; i < n; i++) dst.data[i] = src.data[i] ^ 0x55;
    },
    convertScaleAbs(src, dst) {
      dst.rows = src.rows;
      dst.cols = src.cols;
      dst._channels = 1;
      dst.data = new Uint8Array(src.data);
    },
    addWeighted(a, alpha, b, beta, gamma, dst) {
      dst.rows = a.rows;
      dst.cols = a.cols;
      dst._channels = 1;
      dst.data = new Uint8Array(a.data.length);
      for (let i = 0; i < a.data.length; i++) dst.data[i] = (a.data[i] + b.data[i]) >> 1;
    },
    matchTemplate(live, ref, res) {
      if (live.isDeleted() || ref.isDeleted()) throw new Error('matchTemplate on deleted Mat');
      if (hooks.onMatchTemplate) hooks.onMatchTemplate(live, ref);
      res.rows = 1;
      res.cols = 1;
    },
  };
  return cv;
}

function makeImgData(w, h, tag = 'frame') {
  const data = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < data.length; i += 4) {
    data[i] = (i >> 2) & 255;
    data[i + 1] = ((i >> 2) * 3) & 255;
    data[i + 2] = ((i >> 2) * 7) & 255;
    data[i + 3] = 255;
  }
  return { width: w, height: h, data, _tag: tag };
}

const H_ID = [1, 0, 0, 0, 1, 0, 0, 0, 1];
const H_PCB = [2, 0, 50, 0, 2, 40, 0, 0, 1];
const BBOX = [0, 0, 50, 30];

// 1. Active tracking across 25 simulated 640x360 frames (apples-to-apples with baseline arProcessFrame)
function testSharedGrayAndRefCacheAcross25Frames() {
  const ar = loadArEngine();
  const cv = createMockCv();
  const tracker = ar.cvEngine.createPcbTracker();

  const frameImg = makeImgData(640, 360, 'frame');
  const topRef = makeImgData(128, 128, 'ref');
  const botRef = makeImgData(128, 128, 'ref');

  const t0 = performance.now();
  for (let f = 0; f < 25; f++) {
    let frameGray = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
    let trackerRan = false;
    try {
      ar.cvEngine.detectArucoGrid(cv, frameGray, ar.DEFAULT_ARUCO_CFG, null, -1);
      tracker.update(cv, frameGray, H_ID, H_ID, H_PCB, BBOX, 'top', f, 'board1_top', { deferAdopt: true });
      trackerRan = true;
      if (f % 20 === 0) {
        const cls = ar.cvEngine.classifyBoardSide(cv, frameGray, H_PCB, BBOX, topRef, botRef);
        assert.ok(cls && (cls.side === 'top' || cls.side === 'bottom'));
      }
    } finally {
      if (frameGray) {
        if (trackerRan) {
          assert.strictEqual(tracker.adoptGray(frameGray), true);
        } else {
          frameGray.delete();
        }
        frameGray = null;
      }
    }
  }
  const elapsedMs = performance.now() - t0;

  // 25 camera frames (1 upload + 1 cvtColor per frame) + 2 ref images once for board1 = 27
  assert.strictEqual(cv.counts.matFromImageData, 27, `Expected 27 matFromImageData calls, got ${cv.counts.matFromImageData}`);
  assert.strictEqual(cv.counts.cvtColor, 27, `Expected 27 cvtColor calls, got ${cv.counts.cvtColor}`);
  assert.strictEqual(cv.counts.matClone, 0, `Expected 0 Mat.clone calls, got ${cv.counts.matClone}`);
  assert.strictEqual(cv.counts.matCopyTo, 0, `Expected 0 Mat.copyTo calls with deferAdopt, got ${cv.counts.matCopyTo}`);
  // Reference Sobel runs once for top (2 Sobel calls) + once for bot (2 Sobel calls) = 4
  assert.strictEqual(cv.counts.refSobel, 4, `Expected 4 reference Sobel calls, got ${cv.counts.refSobel}`);
  // Live warped Sobel runs on frame 0 and frame 20 (2 calls each) = 4
  assert.strictEqual(cv.counts.liveSobel, 4, `Expected 4 live Sobel calls, got ${cv.counts.liveSobel}`);

  // Teardown frees all remaining Mats (prevGray, prevPts, cached topEdge/botEdge)
  tracker.reset();
  ar.cvEngine.clearBoardRefCache();
  assert.strictEqual(cv.counts.liveMats, 0, `Expected 0 live Mats after teardown, got ${cv.counts.liveMats}`);

  return { elapsedMs: Number(elapsedMs.toFixed(2)), counts: { ...cv.counts } };
}

// 1b. Shared grayscale Mat with detectCharucoFrame (calibration panel open)
function testSharedGrayWithCharuco() {
  const ar = loadArEngine();
  const cv = createMockCv();
  const frameImg = makeImgData(640, 360, 'frame');

  // First call initializes module-cached _cachedCharucoIds (1 persistent detector Mat)
  const g1 = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
  ar.cvEngine.detectCharucoFrame(cv, g1, ar.DEFAULT_CHARUCO_CFG);
  assert.strictEqual(g1.isDeleted(), false, 'detectCharucoFrame must not delete borrowed frameGray');
  g1.delete();
  const cachedDetectorMats = cv.counts.liveMats;
  assert.strictEqual(cachedDetectorMats, 1, 'Expected only 1 cached _cachedCharucoIds Mat');
  assert.strictEqual(cv.counts.matFromImageData, 1);
  assert.strictEqual(cv.counts.cvtColor, 1);

  // Subsequent frames must add 0 extra matFromImageData/cvtColor and 0 leaked Mats
  for (let i = 0; i < 5; i++) {
    const g = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
    ar.cvEngine.detectCharucoFrame(cv, g, ar.DEFAULT_CHARUCO_CFG);
    g.delete();
  }
  assert.strictEqual(cv.counts.matFromImageData, 6);
  assert.strictEqual(cv.counts.cvtColor, 6);
  assert.strictEqual(cv.counts.liveMats, cachedDetectorMats);
}

// 2. Backwards compatibility with direct ImageData callers
function testBackwardsCompatibleImageDataCallers() {
  const ar = loadArEngine();
  const cv = createMockCv();
  const tracker = ar.cvEngine.createPcbTracker();
  const frameImg = makeImgData(320, 180, 'frame');
  const topRef = makeImgData(128, 128, 'ref');
  const botRef = makeImgData(128, 128, 'ref');

  ar.cvEngine.detectArucoGrid(cv, frameImg, ar.DEFAULT_ARUCO_CFG, null, -1);
  tracker.update(cv, frameImg, H_ID, H_ID, H_PCB, BBOX, 'top', 0, 'b_top');
  tracker.update(cv, frameImg, H_ID, H_ID, H_PCB, BBOX, 'top', 1, 'b_top');
  ar.cvEngine.classifyBoardSide(cv, frameImg, H_PCB, BBOX, topRef, botRef);

  assert.strictEqual(cv.counts.matClone, 0, 'Direct ImageData tracker calls must not call Mat.clone');
  assert.strictEqual(cv.counts.matCopyTo, 0, 'Direct ImageData tracker calls transfer ownership without copyTo');

  tracker.reset();
  ar.cvEngine.clearBoardRefCache();
  assert.strictEqual(cv.counts.liveMats, 0, `Expected 0 live Mats, got ${cv.counts.liveMats}`);

  // Direct ImageData detectCharucoFrame also works and leaks 0 per-call Mats
  ar.cvEngine.detectCharucoFrame(cv, frameImg, ar.DEFAULT_CHARUCO_CFG);
  const afterFirst = cv.counts.liveMats;
  ar.cvEngine.detectCharucoFrame(cv, frameImg, ar.DEFAULT_CHARUCO_CFG);
  assert.strictEqual(cv.counts.liveMats, afterFirst, 'Repeated ImageData detectCharucoFrame must not leak Mats');
}

// 3. Standalone borrowed cv.Mat without deferAdopt falls back to copyTo (0 clone, caller still owns Mat)
function testStandaloneBorrowedMatUsesCopyTo() {
  const ar = loadArEngine();
  const cv = createMockCv();
  const tracker = ar.cvEngine.createPcbTracker();
  const frameImg = makeImgData(320, 180, 'frame');

  for (let f = 0; f < 3; f++) {
    const gray = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
    tracker.update(cv, gray, H_ID, H_ID, H_PCB, BBOX, 'top', f, 'b_top');
    assert.strictEqual(gray.isDeleted(), false, 'Tracker must not delete borrowed Mat');
    gray.delete();
  }

  assert.strictEqual(cv.counts.matClone, 0);
  assert.strictEqual(cv.counts.matCopyTo, 3);
  tracker.reset();
  assert.strictEqual(cv.counts.liveMats, 0);
}

// 4. Resolution change re-initializes cleanly without leaking Mats
function testResolutionChangeReinitializesCleanly() {
  const ar = loadArEngine();
  const cv = createMockCv();
  const tracker = ar.cvEngine.createPcbTracker();

  const imgA = makeImgData(640, 360, 'frame');
  const imgB = makeImgData(320, 180, 'frame');

  let g1 = ar.cvEngine.rgbaImageDataToGray(cv, imgA);
  tracker.update(cv, g1, H_ID, H_ID, H_PCB, BBOX, 'top', 0, 'b_top', { deferAdopt: true });
  tracker.adoptGray(g1);

  let g2 = ar.cvEngine.rgbaImageDataToGray(cv, imgB);
  tracker.update(cv, g2, H_ID, H_ID, H_PCB, BBOX, 'top', 1, 'b_top', { deferAdopt: true });
  tracker.adoptGray(g2);

  let g3 = ar.cvEngine.rgbaImageDataToGray(cv, imgB);
  tracker.update(cv, g3, H_ID, H_ID, H_PCB, BBOX, 'top', 2, 'b_top', { deferAdopt: true });
  tracker.adoptGray(g3);

  assert.strictEqual(cv.counts.matClone, 0);
  tracker.reset();
  assert.strictEqual(cv.counts.liveMats, 0);
}

// 5. Board switches and externally deleted cached Mats
function testBoardSwitchAndDeletedCacheRecovery() {
  const ar = loadArEngine();
  const cv = createMockCv();
  const frameImg = makeImgData(320, 180, 'frame');
  const topA = makeImgData(128, 128, 'ref');
  const botA = makeImgData(128, 128, 'ref');
  const topB = makeImgData(128, 128, 'ref');
  const botB = makeImgData(128, 128, 'ref');

  const gray = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
  ar.cvEngine.classifyBoardSide(cv, gray, H_PCB, BBOX, topA, botA);
  ar.cvEngine.classifyBoardSide(cv, gray, H_PCB, BBOX, topA, botA);
  assert.strictEqual(cv.counts.refSobel, 4, 'Second call with same board refs should hit cache');

  // Switch board -> old cached Mats deleted, new board Sobel computed once
  ar.cvEngine.classifyBoardSide(cv, gray, H_PCB, BBOX, topB, botB);
  assert.strictEqual(cv.counts.refSobel, 8, 'Board switch should recompute reference Sobel once');
  // Live Mats right now: 1 (gray) + 2 (cached topB/botB edges) = 3
  assert.strictEqual(cv.counts.liveMats, 3);

  // Simulate external deletion of a cached Mat -> classifyBoardSide must detect isDeleted() and recompute
  for (const m of Array.from(cv.liveMatSet)) {
    if (m !== gray) {
      m.delete();
      break;
    }
  }
  ar.cvEngine.classifyBoardSide(cv, gray, H_PCB, BBOX, topB, botB);
  assert.strictEqual(cv.counts.refSobel, 12, 'Deleted cached Mat should trigger safe recomputation');

  gray.delete();
  ar.cvEngine.clearBoardRefCache();
  assert.strictEqual(cv.counts.liveMats, 0);
}

// 6. Exception paths never leak Mats
function testExceptionPathsZeroLeaks() {
  const frameImg = makeImgData(320, 180, 'frame');
  const topRef = makeImgData(128, 128, 'ref');
  const botRef = makeImgData(128, 128, 'ref');

  // 6a. cvtColor throws inside rgbaImageDataToGray
  {
    const ar = loadArEngine();
    const cv = createMockCv({ onCvtColor() { throw new Error('cvtColor boom'); } });
    assert.throws(() => ar.cvEngine.rgbaImageDataToGray(cv, frameImg), /cvtColor boom/);
    assert.strictEqual(cv.counts.liveMats, 0);
  }

  // 6b. detectMarkers throws
  {
    const ar = loadArEngine();
    const cv = createMockCv({ onDetectMarkers() { throw new Error('aruco boom'); } });
    assert.throws(() => ar.cvEngine.detectArucoGrid(cv, frameImg, ar.DEFAULT_ARUCO_CFG, null, -1), /aruco boom/);
    assert.strictEqual(cv.counts.liveMats, 0);
  }

  // 6c. detectBoard throws
  {
    const ar = loadArEngine();
    const cv = createMockCv({ onDetectBoard() { throw new Error('charuco boom'); } });
    assert.throws(() => ar.cvEngine.detectCharucoFrame(cv, frameImg, ar.DEFAULT_CHARUCO_CFG), /charuco boom/);
    // 1 module-cached _cachedCharucoIds Mat is allocated once by getCharucoDetector; second throw leaks 0 more
    const afterFirst = cv.counts.liveMats;
    assert.strictEqual(afterFirst, 1);
    assert.throws(() => ar.cvEngine.detectCharucoFrame(cv, frameImg, ar.DEFAULT_CHARUCO_CFG), /charuco boom/);
    assert.strictEqual(cv.counts.liveMats, afterFirst);
  }

  // 6d. calcOpticalFlowPyrLK throws mid-update (shared frameGray must be deleted in caller finally)
  {
    const ar = loadArEngine();
    let shouldThrow = false;
    const cv = createMockCv({ onCalcLK() { if (shouldThrow) throw new Error('lk boom'); } });
    const tracker = ar.cvEngine.createPcbTracker();

    let g0 = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
    tracker.update(cv, g0, H_ID, H_ID, H_PCB, BBOX, 'top', 0, 'b_top', { deferAdopt: true });
    tracker.adoptGray(g0);

    shouldThrow = true;
    let g1 = ar.cvEngine.rgbaImageDataToGray(cv, frameImg);
    let trackerRan = false;
    try {
      assert.throws(() => {
        tracker.update(cv, g1, H_ID, H_ID, H_PCB, BBOX, 'top', 1, 'b_top', { deferAdopt: true });
        trackerRan = true;
      }, /lk boom/);
    } finally {
      if (trackerRan) tracker.adoptGray(g1);
      else g1.delete();
    }
    tracker.reset();
    assert.strictEqual(cv.counts.liveMats, 0);
  }

  // 6e. Sobel throws during classifyBoardSide ref caching
  {
    const ar = loadArEngine();
    let sobelCount = 0;
    const cv = createMockCv({
      onSobel() {
        sobelCount++;
        if (sobelCount === 3) throw new Error('sobel boom');
      },
    });
    assert.throws(() => ar.cvEngine.classifyBoardSide(cv, frameImg, H_PCB, BBOX, topRef, botRef), /sobel boom/);
    ar.cvEngine.clearBoardRefCache();
    assert.strictEqual(cv.counts.liveMats, 0);
  }
}

const bench = testSharedGrayAndRefCacheAcross25Frames();
testSharedGrayWithCharuco();
testBackwardsCompatibleImageDataCallers();
testStandaloneBorrowedMatUsesCopyTo();
testResolutionChangeReinitializesCleanly();
testBoardSwitchAndDeletedCacheRecovery();
testExceptionPathsZeroLeaks();

console.log(JSON.stringify({
  status: 'ok',
  mode: 'post-fix',
  frames: 25,
  elapsedMs: bench.elapsedMs,
  counts: bench.counts,
}, null, 2));
