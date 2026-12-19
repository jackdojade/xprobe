"""Regression tests for Live AR video frame synchronization and per-tick caching."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


def _extract_js_block(source: str, start_marker: str, end_marker: str) -> str:
    start = source.index(start_marker)
    end = source.index(end_marker, start)
    return source[start:end]


class LiveArFrameSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_static_wiring_present_in_standalone_html(self) -> None:
        self.assertIn("rvfcId: 0", self.html)
        self.assertIn("lastVideoTime: -1", self.html)
        self.assertIn("calibCache: new Map()", self.html)
        self.assertIn("arVideo.requestVideoFrameCallback", self.html)
        self.assertIn("arVideo.cancelVideoFrameCallback", self.html)
        self.assertIn("new ResizeObserver", self.html)
        self.assertIn("window.addEventListener('resize', arSyncCanvasSize)", self.html)
        self.assertIn("arState.calibCache.clear()", self.html)
        self.assertIn("clearArCalibCache: () => {", self.html)

        clear_all_fn = _extract_js_block(
            self.html,
            "async function clearAllAppLocalData() {",
            "function cleanupEngineeringDataOnExit() {",
        )
        self.assertIn("window.__CP_API__?.clearArCalibCache?.()", clear_all_fn)

        # arProcessFrame must not call arCanvas.getBoundingClientRect() directly on every tick
        ar_proc = _extract_js_block(
            self.html,
            "function arProcessFrame() {",
            "// Bidirectional screen -> PCB mm unprojection",
        )
        self.assertNotIn("arCanvas.getBoundingClientRect()", ar_proc)

    def test_runtime_frame_deduplication_caching_and_teardown(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("Node.js is required for runtime JS regression test")

        # Extract the real JS definitions from the rendered viewer bundle
        ttl_block = _extract_js_block(
            self.html,
            "function arTtlSet(key, value, ttlMs) {",
            "function arGetSavedCameraId() {",
        )
        ttl_get_obj_block = _extract_js_block(
            self.html,
            "function arTtlGetObject(key, ttlMs) {",
            "function arPruneExpiredStorage() {",
        )
        calib_block = _extract_js_block(
            self.html,
            "function arGetCalib(deviceId) {",
            "function arDescribeCalibFallback(cal) {",
        )
        lifecycle_block = _extract_js_block(
            self.html,
            "function arSyncCanvasSize() {",
            "// Bidirectional screen -> PCB mm unprojection",
        )

        extracted_code = "\n".join([ttl_block, ttl_get_obj_block, calib_block, lifecycle_block])

        harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');

const extractedCode = process.env.XPROBE_EXTRACTED_JS;

function runScenario({ useRvfc, displayHz, cameraFps, durationSec, preCalibrated, useResizeObserver }) {
  const store = new Map();
  let lsGetCount = 0;
  let jsonParseCount = 0;
  let bcrCount = 0;
  let getImageDataCount = 0;
  let detectArucoCount = 0;
  let cancelRvfcCalls = [];
  let cancelRafCalls = [];
  let resizeObserverCallbacks = [];
  let windowResizeListeners = [];
  let nowMs = 1000;

  const origJsonParse = JSON.parse;
  const wrappedJSON = {
    stringify: JSON.stringify,
    parse(str) {
      jsonParseCount++;
      return origJsonParse(str);
    },
  };

  const localStorage = {
    getItem(k) {
      lsGetCount++;
      return store.has(k) ? store.get(k) : null;
    },
    setItem(k, v) {
      store.set(k, String(v));
    },
    removeItem(k) {
      store.delete(k);
    },
  };

  if (preCalibrated) {
    store.set('xprobe_ar_calib_v1_cam-1', JSON.stringify({
      v: 1,
      value: { rms: 0.42, sampleCount: 10, cameraMatrix: [1,0,0,0,1,0,0,0,1] },
      expiresAt: Date.now() + 86400000,
    }));
  }

  let rectW = 800;
  let rectH = 600;
  const make2dCtx = (isProc) => ({
    drawImage() {},
    getImageData(x, y, w, h) {
      if (isProc) getImageDataCount++;
      return { width: w, height: h, data: new Uint8ClampedArray(w * h * 4) };
    },
    clearRect() {},
    setTransform() {},
    fillRect() {},
    save() {},
    restore() {},
    beginPath() {},
    moveTo() {},
    lineTo() {},
    closePath() {},
    stroke() {},
    fill() {},
    arc() {},
    fillText() {},
    measureText() { return { width: 10 }; },
    setLineDash() {},
  });

  const procCtx = make2dCtx(true);
  const drawCtx = make2dCtx(false);

  const arCanvas = {
    width: 0,
    height: 0,
    style: {},
    getBoundingClientRect() {
      bcrCount++;
      return { left: 0, top: 0, width: rectW, height: rectH };
    },
    getContext() {
      return drawCtx;
    },
  };

  let nextRvfcId = 1;
  let pendingRvfc = new Map();
  let nextRafId = 1;
  let pendingRaf = new Map();

  const arVideo = {
    readyState: 4,
    videoWidth: 1280,
    videoHeight: 720,
    currentTime: 0,
    muted: true,
    srcObject: null,
    setAttribute() {},
    async play() {},
  };
  if (useRvfc) {
    arVideo.requestVideoFrameCallback = (cb) => {
      const id = nextRvfcId++;
      pendingRvfc.set(id, cb);
      return id;
    };
    arVideo.cancelVideoFrameCallback = (id) => {
      cancelRvfcCalls.push(id);
      pendingRvfc.delete(id);
    };
  }

  const fakeTrack = {
    stopped: false,
    stop() { this.stopped = true; },
    getSettings() { return { deviceId: 'cam-1' }; },
  };
  const fakeStream = {
    getTracks() { return [fakeTrack]; },
    getVideoTracks() { return [fakeTrack]; },
  };

  const sandbox = {
    console,
    Math,
    Number,
    String,
    Boolean,
    Array,
    Object,
    Map,
    Set,
    Date,
    JSON: wrappedJSON,
    Uint8ClampedArray,
    localStorage,
    performance: { now: () => nowMs },
    location: { host: 'localhost' },
    document: {
      visibilityState: 'visible',
      createElement() {
        return { width: 0, height: 0, getContext: () => procCtx };
      },
    },
    navigator: {
      userAgent: 'test',
      mediaDevices: {
        async getUserMedia() { return fakeStream; },
      },
    },
    window: {
      devicePixelRatio: 1,
      addEventListener(evt, fn) {
        if (evt === 'resize') windowResizeListeners.push(fn);
      },
      XprobeAR: {
        cvEngine: {
          detectArucoGrid() {
            detectArucoCount++;
            return { markers: [], homographyMatToImg: null };
          },
          detectCharucoFrame() { return null; },
        },
        math: {
          smoothHomography(a, b) { return b; },
          inv3x3() { return [1,0,0,0,1,0,0,0,1]; },
          mul3x3() { return [1,0,0,0,1,0,0,0,1]; },
        },
      },
    },
    requestAnimationFrame(cb) {
      const id = nextRafId++;
      pendingRaf.set(id, cb);
      return id;
    },
    cancelAnimationFrame(id) {
      cancelRafCalls.push(id);
      pendingRaf.delete(id);
    },
    AR_LS_CALIB_PREFIX: 'xprobe_ar_calib_v1_',
    AR_STORAGE_ENVELOPE_VERSION: 1,
    AR_CALIB_TTL_MS: 90 * 24 * 60 * 60 * 1000,
    arCanvas,
    arVideo,
    arStatusBadge: { textContent: '' },
    arFooterStatus: { textContent: '' },
    arAlignBanner: { hidden: true },
    arCalibCaptureBtn: { disabled: true },
    arSetupPreviewHint: { textContent: '' },
    arBotStartIdInput: { value: '-1' },
    arOptMarkers: { checked: false },
    arOptFollow: { checked: false },
    arOptOverlay: { checked: false },
    arOptBoardOutline: { checked: false },
    arOptOpacity: { value: '0.7' },
    arSetupModal: { classList: { contains: () => false } },
    arSecCalib: { hidden: true },
    arHudMarkers: { textContent: '', className: '' },
    arSbMarkers: { textContent: '' },
    arHudSide: { textContent: '', className: '' },
    arSbDetectedSide: { textContent: '' },
    arHudAlign: { textContent: '', className: '' },
    rulerState: { ar: { active: false, points: [] } },
    CP_DATA: null,
    arState: {
      mounted: true,
      running: false,
      sessionToken: 0,
      torchOn: false,
      stream: null,
      rafId: 0,
      rvfcId: 0,
      lastVideoTime: -1,
      canvasW: 0,
      canvasH: 0,
      calibCache: new Map(),
      zoom: 1,
      panX: 0,
      panY: 0,
      selectedDeviceId: 'cam-1',
      fpsFrames: 0,
      fpsLastTs: 0,
      fpsVal: 0,
      frameCounter: 0,
      sideMode: 'auto',
      detectedSide: 'top',
      sideVotesTop: 0,
      sideVotesBot: 0,
      sideConfidence: 0,
      lastMarkers: [],
      lastHMatToImg: null,
      lastHImgToMat: null,
      lastHImgToCanvas: null,
      lastHPcbToCanvas: null,
      alignData: { top: null, bottom: null },
      alignWizard: null,
      pcbTracker: null,
      lastFollowSaveTs: 0,
      lastHoverAr: null,
      refTopImgData: null,
      refBotImgData: null,
      refBoardKey: '',
      arucoCfg: {},
      charucoCfg: {},
      calibSamples: [],
      lastCharucoDet: null,
      procCanvas: { width: 0, height: 0, getContext: () => procCtx },
      cv: {},
    },
    arHidePermCard() {},
    arShowPermCard() {},
    arResetTracker() {},
    arHideTooltip() {},
    arSyncAlignModeButtons() {},
    arUpdateToolbarVisuals() {},
    arSetDiscreteStatus() {},
    arAbortIfHiddenOrUnmounted() { return !sandbox.arState.mounted; },
    arSetSavedCameraId() {},
    async arEnsureCv() {},
    arEnsureBoardRefs() {},
    arUpdateCalibLabels() { sandbox.arGetCalib(sandbox.arState.selectedDeviceId); },
    refreshCameraList() {},
    arActiveSide() { return 'top'; },
    arRenderSelectionOverlay() {},
  };

  if (useResizeObserver) {
    sandbox.ResizeObserver = class FakeResizeObserver {
      constructor(cb) { this.cb = cb; resizeObserverCallbacks.push(cb); }
      observe() {}
      disconnect() {}
    };
  }

  vm.createContext(sandbox);
  vm.runInContext(extractedCode, sandbox);

  return {
    sandbox,
    metrics: () => ({
      lsGetCount,
      jsonParseCount,
      bcrCount,
      getImageDataCount,
      detectArucoCount,
      cancelRvfcCalls,
      cancelRafCalls,
      pendingRvfcCount: pendingRvfc.size,
      pendingRafCount: pendingRaf.size,
    }),
    resetCounts() {
      lsGetCount = 0;
      jsonParseCount = 0;
      bcrCount = 0;
      getImageDataCount = 0;
      detectArucoCount = 0;
    },
    triggerResize(w, h) {
      rectW = w;
      rectH = h;
      if (resizeObserverCallbacks.length) {
        resizeObserverCallbacks.forEach((cb) => cb([{ contentRect: { width: w, height: h } }]));
      } else {
        windowResizeListeners.forEach((fn) => fn());
      }
    },
    async drive() {
      await sandbox.startLiveAr();
      // Reset counts after startLiveAr warmup (which calls arUpdateCalibLabels & arSyncCanvasSize)
      const warmupBcr = bcrCount;
      const warmupJson = jsonParseCount;
      const warmupLs = lsGetCount;
      bcrCount = 0;
      jsonParseCount = 0;
      lsGetCount = 0;

      const totalTicks = Math.round(displayHz * durationSec);
      const ticksPerCamFrame = Math.round(displayHz / cameraFps);
      let lastCamFrameIdx = -1;

      for (let tick = 0; tick < totalTicks; tick++) {
        nowMs += 1000 / displayHz;
        const camFrameIdx = Math.floor(tick / ticksPerCamFrame);
        const isNewCamFrame = camFrameIdx !== lastCamFrameIdx;
        if (isNewCamFrame) {
          arVideo.currentTime = camFrameIdx / cameraFps;
          lastCamFrameIdx = camFrameIdx;
        }

        if (useRvfc) {
          if (isNewCamFrame && pendingRvfc.size > 0) {
            const entries = Array.from(pendingRvfc.entries());
            pendingRvfc.clear();
            for (const [, cb] of entries) cb(nowMs, { mediaTime: arVideo.currentTime });
          }
        } else {
          if (pendingRaf.size > 0) {
            const entries = Array.from(pendingRaf.entries());
            pendingRaf.clear();
            for (const [, cb] of entries) cb(nowMs);
          }
        }
      }

      return { warmupBcr, warmupJson, warmupLs };
    },
  };
}

(async () => {
  // 1. 60 Hz display with 30 fps camera (rAF fallback, calibrated)
  {
    const s = runScenario({ useRvfc: false, displayHz: 60, cameraFps: 30, durationSec: 1, preCalibrated: true, useResizeObserver: true });
    const warmup = await s.drive();
    const m = s.metrics();
    assert.equal(warmup.warmupJson, 1, 'Expected exactly 1 JSON.parse during warmup');
    assert.equal(m.detectArucoCount, 30, '60Hz/30fps rAF fallback must run CV once per unique frame');
    assert.equal(m.getImageDataCount, 30, '60Hz/30fps rAF fallback must read image data once per unique frame');
    assert.equal(s.sandbox.arState.frameCounter, 30, 'frameCounter must count unique camera frames');
    assert.equal(m.jsonParseCount, 0, 'Zero JSON.parse calls during frame loop after warmup');
    assert.equal(m.lsGetCount, 0, 'Zero localStorage.getItem calls during frame loop after warmup');
    assert.equal(m.bcrCount, 0, 'Zero getBoundingClientRect calls inside arProcessFrame');
    assert.ok(s.sandbox.arState.fpsVal >= 25 && s.sandbox.arState.fpsVal <= 35, `Expected ~30 fps, got ${s.sandbox.arState.fpsVal}`);

    // ResizeObserver updates canvas dimensions without calling getBoundingClientRect
    s.triggerResize(1024, 768);
    assert.equal(s.sandbox.arState.canvasW, 1024);
    assert.equal(s.sandbox.arState.canvasH, 768);
    assert.equal(s.metrics().bcrCount, 0);

    // stopLiveAr cleans up rAF handle and resets lastVideoTime
    s.sandbox.stopLiveAr();
    assert.equal(s.sandbox.arState.rafId, 0);
    assert.equal(s.sandbox.arState.lastVideoTime, -1);
    assert.equal(s.metrics().cancelRafCalls.length, 1);
    assert.equal(s.metrics().pendingRafCount, 0);
  }

  // 2. 120 Hz display with 30 fps camera (rAF fallback, uncalibrated)
  {
    const s = runScenario({ useRvfc: false, displayHz: 120, cameraFps: 30, durationSec: 1, preCalibrated: false, useResizeObserver: false });
    await s.drive();
    const m = s.metrics();
    assert.equal(m.detectArucoCount, 30, '120Hz/30fps rAF fallback must run CV once per unique frame');
    assert.equal(s.sandbox.arState.frameCounter, 30);
    assert.equal(m.jsonParseCount, 0, 'Zero JSON.parse calls for uncalibrated camera');
    assert.equal(m.lsGetCount, 0, 'Zero localStorage.getItem calls after uncalibrated null is cached');
    assert.equal(m.bcrCount, 0, 'Zero getBoundingClientRect calls inside arProcessFrame');

    // Window resize fallback updates canvas dimensions
    s.triggerResize(640, 480);
    assert.equal(s.sandbox.arState.canvasW, 640);
    assert.equal(s.sandbox.arState.canvasH, 480);

    // Save calibration updates cache and avoids JSON.parse on subsequent arGetCalib
    const newCal = { rms: 0.35, sampleCount: 12 };
    s.sandbox.arSaveCalib('cam-1', newCal);
    s.resetCounts();
    assert.deepEqual(s.sandbox.arGetCalib('cam-1'), newCal);
    assert.equal(s.metrics().lsGetCount, 0);
    assert.equal(s.metrics().jsonParseCount, 0);

    // Reset calibration deletes cache entry and removes from localStorage
    s.sandbox.arSaveCalib('cam-1', null);
    assert.equal(s.sandbox.arGetCalib('cam-1'), null);
  }

  // 3. requestVideoFrameCallback path at 120 Hz display / 30 fps camera + camera switch restart
  {
    const s = runScenario({ useRvfc: true, displayHz: 120, cameraFps: 30, durationSec: 1, preCalibrated: true, useResizeObserver: true });
    await s.drive();
    const m = s.metrics();
    assert.equal(m.detectArucoCount, 30, 'rVFC path must run CV once per unique frame');
    assert.equal(m.pendingRafCount, 0, 'rVFC path must not schedule requestAnimationFrame');
    assert.equal(m.pendingRvfcCount, 1, 'rVFC path should keep one pending video frame callback');
    assert.equal(m.jsonParseCount, 0);
    assert.equal(m.bcrCount, 0);

    // Teardown via stopLiveAr cancels rVFC handle and resets lastVideoTime
    const activeRvfcId = s.sandbox.arState.rvfcId;
    assert.ok(activeRvfcId > 0);
    s.sandbox.stopLiveAr();
    assert.equal(s.sandbox.arState.rvfcId, 0);
    assert.equal(s.sandbox.arState.lastVideoTime, -1);
    assert.deepEqual(s.metrics().cancelRvfcCalls, [activeRvfcId]);
    assert.equal(s.metrics().pendingRvfcCount, 0);

    // Restart (e.g. after camera switch) with currentTime reset to 0 still processes frame 0
    s.resetCounts();
    s.sandbox.arVideo.currentTime = 0;
    await s.drive();
    assert.equal(s.metrics().detectArucoCount, 30, 'Restart after camera switch must process all frames starting at t=0');
  }

  console.log(JSON.stringify({ ok: true }));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""

        proc = subprocess.run(
            [node_bin, "-e", harness],
            env={"PATH": shutil.which("node") and str(Path(node_bin).parent) or "", "XPROBE_EXTRACTED_JS": extracted_code},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node.js Live AR frame-sync regression test failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertTrue(payload.get("ok"))


if __name__ == "__main__":
    unittest.main()
