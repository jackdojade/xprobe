/*
 * xprobe Live AR Engine (OpenCV.js WASM backend + ArUco/ChArUco Target Generator & Vector PDF)
 * 100% Offline, zero external calls. Designed behind a swappable CV engine interface.
 */
(function (global) {
  'use strict';

  const MM_TO_PT = 72 / 25.4;

  const DICTIONARIES = [
    { id: 'DICT_4X4_50', label: '4x4 (50 markers)', bits: 4, maxIds: 50 },
    { id: 'DICT_4X4_100', label: '4x4 (100 markers)', bits: 4, maxIds: 100 },
    { id: 'DICT_4X4_250', label: '4x4 (250 markers)', bits: 4, maxIds: 250 },
    { id: 'DICT_4X4_1000', label: '4x4 (1000 markers)', bits: 4, maxIds: 1000 },
    { id: 'DICT_5X5_50', label: '5x5 (50 markers)', bits: 5, maxIds: 50 },
    { id: 'DICT_5X5_100', label: '5x5 (100 markers) — Recommended', bits: 5, maxIds: 100 },
    { id: 'DICT_5X5_250', label: '5x5 (250 markers)', bits: 5, maxIds: 250 },
    { id: 'DICT_5X5_1000', label: '5x5 (1000 markers)', bits: 5, maxIds: 1000 },
    { id: 'DICT_6X6_50', label: '6x6 (50 markers)', bits: 6, maxIds: 50 },
    { id: 'DICT_6X6_100', label: '6x6 (100 markers)', bits: 6, maxIds: 100 },
    { id: 'DICT_6X6_250', label: '6x6 (250 markers)', bits: 6, maxIds: 250 },
    { id: 'DICT_6X6_1000', label: '6x6 (1000 markers)', bits: 6, maxIds: 1000 },
    { id: 'DICT_7X7_50', label: '7x7 (50 markers)', bits: 7, maxIds: 50 },
    { id: 'DICT_7X7_100', label: '7x7 (100 markers)', bits: 7, maxIds: 100 },
    { id: 'DICT_7X7_250', label: '7x7 (250 markers)', bits: 7, maxIds: 250 },
    { id: 'DICT_7X7_1000', label: '7x7 (1000 markers)', bits: 7, maxIds: 1000 },
    { id: 'DICT_ARUCO_ORIGINAL', label: 'ArUco Original (1024)', bits: 5, maxIds: 1024 },
    { id: 'DICT_ARUCO_MIP_36h12', label: 'ArUco MIP 36h12 (250)', bits: 6, maxIds: 250 },
    { id: 'DICT_APRILTAG_16h5', label: 'AprilTag 16h5 (30)', bits: 4, maxIds: 30 },
    { id: 'DICT_APRILTAG_25h9', label: 'AprilTag 25h9 (35)', bits: 5, maxIds: 35 },
    { id: 'DICT_APRILTAG_36h10', label: 'AprilTag 36h10 (2320)', bits: 6, maxIds: 2320 },
    { id: 'DICT_APRILTAG_36h11', label: 'AprilTag 36h11 (587)', bits: 6, maxIds: 587 },
  ];

  const PAGE_SIZES = {
    'A4-L': { label: 'A4 Landscape (297 × 210 mm)', wMm: 297, hMm: 210 },
    'A4-P': { label: 'A4 Portrait (210 × 297 mm)', wMm: 210, hMm: 297 },
    'A3-L': { label: 'A3 Landscape (420 × 297 mm)', wMm: 420, hMm: 297 },
    'A3-P': { label: 'A3 Portrait (297 × 420 mm)', wMm: 297, hMm: 420 },
    'Letter-L': { label: 'Letter Landscape (279.4 × 215.9 mm)', wMm: 279.4, hMm: 215.9 },
    'Letter-P': { label: 'Letter Portrait (215.9 × 279.4 mm)', wMm: 215.9, hMm: 279.4 },
    'Legal-L': { label: 'Legal Landscape (355.6 × 215.9 mm)', wMm: 355.6, hMm: 215.9 },
    'Legal-P': { label: 'Legal Portrait (215.9 × 355.6 mm)', wMm: 215.9, hMm: 355.6 },
  };

  const DEFAULT_ARUCO_CFG = {
    boardType: 'aruco',
    cols: 6,
    rows: 4,
    markerMm: 22,
    separationMm: 6,
    squareMm: 28,
    dictionary: 'DICT_5X5_100',
    startId: 0,
    marginMm: 13,
    pageSize: 'A4-L',
    borderBits: 1,
    idLabelPt: 6,
    cutMarks: true,
  };

  const DEFAULT_CHARUCO_CFG = {
    boardType: 'charuco',
    cols: 7,
    rows: 5,
    squareMm: 28,
    markerMm: 21,
    separationMm: 6,
    dictionary: 'DICT_5X5_100',
    startId: 0,
    marginMm: 13,
    pageSize: 'A4-L',
    borderBits: 1,
    idLabelPt: 6,
    cutMarks: false,
  };

  // -------------------------------------------------------------------------
  // 1. Lazy OpenCV.js WASM Loader (offline ./vendor/opencv.js)
  // -------------------------------------------------------------------------
  let _cvInstance = null;
  let _cvLoadingPromise = null;

  function isCvReady() {
    return Boolean(_cvInstance);
  }

  function ensureCv(onStatus) {
    if (_cvInstance) return Promise.resolve(_cvInstance);
    if (_cvLoadingPromise) return _cvLoadingPromise;

    _cvLoadingPromise = new Promise((resolve, reject) => {
      if (typeof onStatus === 'function') onStatus('Loading offline OpenCV engine…');
      let settled = false;
      const fail = (err) => {
        if (settled) return;
        settled = true;
        _cvLoadingPromise = null;
        reject(err instanceof Error ? err : new Error(String(err)));
      };
      const finish = (cvObj) => {
        if (settled) return;
        if (!cvObj || typeof cvObj.Mat !== 'function') {
          fail(new Error('OpenCV runtime failed to initialize.'));
          return;
        }
        // Prevent ES6 Promise.resolve(cvObj) from infinitely re-assimilating Emscripten's .then()
        if (typeof cvObj.then === 'function') {
          try { delete cvObj.then; } catch (_) { cvObj.then = undefined; }
        }
        settled = true;
        _cvInstance = cvObj;
        resolve(cvObj);
      };

      const attachCv = (cvObj) => {
        if (!cvObj) {
          fail(new Error('OpenCV script loaded without global cv object.'));
          return;
        }
        if (typeof cvObj === 'function') {
          try {
            const res = cvObj();
            if (res && typeof res.then === 'function') {
              res.then((resolvedCv) => finish(resolvedCv || global.cv));
            } else {
              finish(res);
            }
          } catch (e) {
            fail(e);
          }
        } else if (typeof cvObj.then === 'function') {
          // OpenCV.js 4.x uses an Emscripten thenable (has .then but not .catch)
          cvObj.then((resolvedCv) => finish(resolvedCv || global.cv));
        } else if (typeof cvObj.Mat === 'function') {
          finish(cvObj);
        } else {
          cvObj.onRuntimeInitialized = () => finish(cvObj);
        }
      };

      const existing = global.cv || (typeof window !== 'undefined' ? window.cv : null);
      if (existing) {
        attachCv(existing);
        return;
      }

      // Remove any stale failed opencv.js script tag before retrying
      const prevScript = document.querySelector('script[data-xprobe-opencv="1"]');
      if (prevScript) prevScript.remove();

      const timer = setTimeout(() => {
        fail(new Error('OpenCV initialization timed out (15s).'));
      }, 15000);

      const script = document.createElement('script');
      script.src = './vendor/opencv.js';
      script.async = true;
      script.setAttribute('data-xprobe-opencv', '1');
      script.onload = () => {
        try {
          const loaded = global.cv || (typeof window !== 'undefined' ? window.cv : null);
          attachCv(loaded);
        } catch (err) {
          clearTimeout(timer);
          fail(err);
        }
      };
      script.onerror = () => {
        clearTimeout(timer);
        fail(new Error('Failed to load offline ./vendor/opencv.js'));
      };
      document.head.appendChild(script);
    });

    return _cvLoadingPromise;
  }

  // -------------------------------------------------------------------------
  // 2. 2D Projective / Homography Math Utilities
  // -------------------------------------------------------------------------
  function mul3x3(A, B) {
    const C = new Array(9).fill(0);
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 3; c++) {
        C[r * 3 + c] =
          A[r * 3 + 0] * B[0 * 3 + c] +
          A[r * 3 + 1] * B[1 * 3 + c] +
          A[r * 3 + 2] * B[2 * 3 + c];
      }
    }
    return C;
  }

  function inv3x3(m) {
    const a00 = m[0], a01 = m[1], a02 = m[2];
    const a10 = m[3], a11 = m[4], a12 = m[5];
    const a20 = m[6], a21 = m[7], a22 = m[8];
    const b01 = a22 * a11 - a12 * a21;
    const b11 = -a22 * a10 + a12 * a20;
    const b21 = a21 * a10 - a11 * a20;
    const det = a00 * b01 + a01 * b11 + a02 * b21;
    if (!Number.isFinite(det) || Math.abs(det) < 1e-12) return null;
    const invDet = 1.0 / det;
    return [
      b01 * invDet,
      (-a22 * a01 + a02 * a21) * invDet,
      (a12 * a01 - a02 * a11) * invDet,
      b11 * invDet,
      (a22 * a00 - a02 * a20) * invDet,
      (-a12 * a00 + a02 * a10) * invDet,
      b21 * invDet,
      (-a21 * a00 + a01 * a20) * invDet,
      (a11 * a00 - a01 * a10) * invDet,
    ];
  }

  function projectPt(H, x, y) {
    const w = H[6] * x + H[7] * y + H[8];
    if (Math.abs(w) < 1e-12) return null;
    return [
      (H[0] * x + H[1] * y + H[2]) / w,
      (H[3] * x + H[4] * y + H[5]) / w,
    ];
  }

  function smoothHomography(prevH, currH, alpha) {
    if (!prevH) return currH.slice();
    const sPrev = Math.abs(prevH[8]) > 1e-9 ? prevH[8] : 1;
    const sCurr = Math.abs(currH[8]) > 1e-9 ? currH[8] : 1;
    const out = new Array(9);
    for (let i = 0; i < 9; i++) {
      const p = prevH[i] / sPrev;
      const c = currH[i] / sCurr;
      out[i] = p * (1 - alpha) + c * alpha;
    }
    return out;
  }

  function solveLinearSystem(A, b) {
    const n = b.length;
    const M = A.map((row, i) => row.concat([b[i]]));
    for (let col = 0; col < n; col++) {
      let pivot = col;
      for (let r = col + 1; r < n; r++) {
        if (Math.abs(M[r][col]) > Math.abs(M[pivot][col])) pivot = r;
      }
      if (Math.abs(M[pivot][col]) < 1e-12) return null;
      const tmp = M[col]; M[col] = M[pivot]; M[pivot] = tmp;
      const div = M[col][col];
      for (let j = col; j <= n; j++) M[col][j] /= div;
      for (let r = 0; r < n; r++) {
        if (r === col) continue;
        const factor = M[r][col];
        for (let j = col; j <= n; j++) M[r][j] -= factor * M[col][j];
      }
    }
    return M.map((row) => row[n]);
  }

  function computeHomography4Pt(srcPts, dstPts) {
    const A = [];
    const b = [];
    for (let i = 0; i < 4; i++) {
      const x = srcPts[i][0], y = srcPts[i][1];
      const u = dstPts[i][0], v = dstPts[i][1];
      A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]);
      b.push(u);
      A.push([0, 0, 0, x, y, 1, -v * x, -v * y]);
      b.push(v);
    }
    const h = solveLinearSystem(A, b);
    if (!h) return null;
    return [h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7], 1];
  }

  // Board corners in PCB coordinates (mm):
  // Top view:    TL=(minX, maxY), TR=(maxX, maxY), BR=(maxX, minY), BL=(minX, minY)
  // Bottom view: mirrored horizontally when viewed from bottom:
  //              TL=(maxX, maxY), TR=(minX, maxY), BR=(minX, minY), BL=(maxX, minY)
  function getPcbCorners(bbox, side) {
    const minX = bbox[0], minY = bbox[1], maxX = bbox[2], maxY = bbox[3];
    if (side === 'bottom') {
      return [
        [maxX, maxY], // visual TL
        [minX, maxY], // visual TR
        [minX, minY], // visual BR
        [maxX, minY], // visual BL
      ];
    }
    return [
      [minX, maxY], // visual TL
      [maxX, maxY], // visual TR
      [maxX, minY], // visual BR
      [minX, minY], // visual BL
    ];
  }

  // Compute PCB->Mat homography from 2 clicked mat points (visual Top-Left & Top-Right edge)
  // using the known metric aspect ratio of the PCB.
  function computePcbToMatFrom2Corners(tlMat, trMat, bbox, side) {
    const pcbW = Math.max(1e-3, bbox[2] - bbox[0]);
    const pcbH = Math.max(1e-3, bbox[3] - bbox[1]);
    const vx = trMat[0] - tlMat[0];
    const vy = trMat[1] - tlMat[1];
    const dist = Math.hypot(vx, vy);
    if (dist < 1e-3) return null;
    const ux = vx / dist, uy = vy / dist;
    // Perpendicular vector pointing "down" in mat coordinates (+Y is down on printed sheet)
    const dx = -uy, dy = ux;
    const hMat = dist * (pcbH / pcbW);
    const brMat = [trMat[0] + dx * hMat, trMat[1] + dy * hMat];
    const blMat = [tlMat[0] + dx * hMat, tlMat[1] + dy * hMat];
    return computeHomography4Pt(getPcbCorners(bbox, side), [tlMat, trMat, brMat, blMat]);
  }

  function computePcbToMatFrom4Corners(matCorners, bbox, side) {
    return computeHomography4Pt(getPcbCorners(bbox, side), matCorners);
  }

  function pcbPtToLocalBoard(px, py, bbox, side) {
    const cxPcb = (bbox[0] + bbox[2]) * 0.5;
    const cyPcb = (bbox[1] + bbox[3]) * 0.5;
    return [
      side === 'bottom' ? (cxPcb - px) : (px - cxPcb),
      cyPcb - py,
    ];
  }

  function computePcbToMatFromPose(centerMat, scale, angleRad, bbox, side) {
    const c = Math.cos(angleRad);
    const s = Math.sin(angleRad);
    const matCorners = getPcbCorners(bbox, side).map(([px, py]) => {
      const [lx, ly] = pcbPtToLocalBoard(px, py, bbox, side);
      return [
        centerMat[0] + scale * (lx * c - ly * s),
        centerMat[1] + scale * (lx * s + ly * c),
      ];
    });
    return computePcbToMatFrom4Corners(matCorners, bbox, side);
  }

  function extractPoseFromPcbToMat(H_pcbToMat, bbox, side) {
    if (!H_pcbToMat || !bbox) return null;
    const [tl, tr] = getPcbCorners(bbox, side);
    const cxPcb = (bbox[0] + bbox[2]) * 0.5;
    const cyPcb = (bbox[1] + bbox[3]) * 0.5;
    const centerMat = projectPt(H_pcbToMat, cxPcb, cyPcb);
    const tlMat = projectPt(H_pcbToMat, tl[0], tl[1]);
    const trMat = projectPt(H_pcbToMat, tr[0], tr[1]);
    if (!centerMat || !tlMat || !trMat) return null;
    const pcbW = Math.max(1e-3, bbox[2] - bbox[0]);
    const dx = trMat[0] - tlMat[0];
    const dy = trMat[1] - tlMat[1];
    const dist = Math.hypot(dx, dy);
    if (!Number.isFinite(dist) || dist < 1e-3) return null;
    return {
      centerMat,
      scale: dist / pcbW,
      angleRad: Math.atan2(dy, dx),
    };
  }

  // -------------------------------------------------------------------------
  // 3. Target Layout & Exact-mm Vector PDF 1.4 Generator (independent OpenCV.js implementation; workflow reference: arucogrid.com)
  // -------------------------------------------------------------------------
  function getDictMeta(dictId) {
    return DICTIONARIES.find((d) => d.id === dictId) || DICTIONARIES[5];
  }

  function computeBoardLayout(rawCfg) {
    const isCharuco = rawCfg.boardType === 'charuco';
    const def = isCharuco ? DEFAULT_CHARUCO_CFG : DEFAULT_ARUCO_CFG;
    const cfg = Object.assign({}, def, rawCfg);
    const page = PAGE_SIZES[cfg.pageSize] || PAGE_SIZES['A4-L'];
    const cols = Math.max(1, Math.min(30, Math.round(Number(cfg.cols) || def.cols)));
    const rows = Math.max(1, Math.min(30, Math.round(Number(cfg.rows) || def.rows)));
    const marginMm = Math.max(0, Math.min(50, Number(cfg.marginMm ?? def.marginMm)));
    const borderBits = Math.max(1, Math.min(4, Math.round(Number(cfg.borderBits) || 1)));
    const startId = Math.max(0, Math.round(Number(cfg.startId) || 0));
    const idLabelPt = isCharuco ? 0 : Math.max(0, Math.min(24, Number(cfg.idLabelPt) || 0));
    const cutMarks = isCharuco ? false : Boolean(cfg.cutMarks);
    const dictMeta = getDictMeta(cfg.dictionary);

    let boardWMm = 0;
    let boardHMm = 0;
    let squareMm = Math.max(5, Number(cfg.squareMm) || def.squareMm);
    let markerMm = Math.max(3, Number(cfg.markerMm) || def.markerMm);
    let separationMm = Math.max(1, Number(cfg.separationMm) || def.separationMm);

    if (isCharuco) {
      if (markerMm >= squareMm * 0.92) markerMm = Number((squareMm * 0.75).toFixed(2));
      boardWMm = cols * squareMm;
      boardHMm = rows * squareMm;
    } else {
      boardWMm = cols * markerMm + Math.max(0, cols - 1) * separationMm;
      boardHMm = rows * markerMm + Math.max(0, rows - 1) * separationMm;
    }

    const originX = (page.wMm - boardWMm) * 0.5;
    const originY = (page.hMm - boardHMm) * 0.5;
    const fitsPage =
      boardWMm <= page.wMm - 2 * marginMm + 0.05 &&
      boardHMm <= page.hMm - 2 * marginMm + 0.05;

    const squares = [];
    const markers = [];
    let nextId = startId;

    if (isCharuco) {
      const pad = (squareMm - markerMm) * 0.5;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const sx = originX + c * squareMm;
          const sy = originY + r * squareMm;
          // OpenCV 4.x default (non-legacy) CharucoBoard: (r + c) % 2 === 0 is black when rows is even,
          // wait: OpenCV 4.7+ default CharucoBoard has (r + c) % 2 === 1 as white square with marker?
          // Let's match OpenCV 4.10.0 CharucoBoard default: (r + c) % 2 === 0 -> black, (r + c) % 2 === 1 -> marker!
          const isBlack = (r + c) % 2 === 0;
          if (isBlack) {
            squares.push({ xMm: sx, yMm: sy, sizeMm: squareMm, row: r, col: c });
          } else {
            markers.push({
              id: nextId++,
              xMm: sx + pad,
              yMm: sy + pad,
              sizeMm: markerMm,
              matXMm: c * squareMm + pad,
              matYMm: r * squareMm + pad,
              row: r,
              col: c,
            });
          }
        }
      }
    } else {
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const matX = c * (markerMm + separationMm);
          const matY = r * (markerMm + separationMm);
          markers.push({
            id: nextId++,
            xMm: originX + matX,
            yMm: originY + matY,
            sizeMm: markerMm,
            matXMm: matX,
            matYMm: matY,
            row: r,
            col: c,
          });
        }
      }
    }

    const idOverflow = nextId > dictMeta.maxIds;

    return {
      cfg: {
        boardType: isCharuco ? 'charuco' : 'aruco',
        cols,
        rows,
        squareMm,
        markerMm,
        separationMm,
        dictionary: dictMeta.id,
        startId,
        marginMm,
        pageSize: cfg.pageSize,
        borderBits,
        idLabelPt,
        cutMarks,
      },
      page,
      dictMeta,
      boardWMm,
      boardHMm,
      originX,
      originY,
      fitsPage,
      idOverflow,
      squares,
      markers,
      markerCount: markers.length,
    };
  }

  function getMarkerCellGrid(cv, dictId, markerId, borderBits) {
    const dictEnum = cv[dictId];
    if (typeof dictEnum !== 'number') {
      throw new Error(`Unsupported OpenCV dictionary: ${dictId}`);
    }
    const dict = cv.getPredefinedDictionary(dictEnum);
    const totalCells = dict.markerSize + 2 * borderBits;
    const img = new cv.Mat();
    try {
      dict.generateImageMarker(markerId, totalCells, img, borderBits);
      const grid = new Uint8Array(totalCells * totalCells);
      for (let i = 0; i < grid.length; i++) {
        grid[i] = img.data[i] < 128 ? 1 : 0; // 1 = black cell
      }
      return { totalCells, grid };
    } finally {
      img.delete();
      dict.delete();
    }
  }

  function renderTargetToCanvas(canvas, cv, rawCfg, opts) {
    const layout = computeBoardLayout(rawCfg);
    const mode = (opts && opts.mode) || 'fit'; // 'fit' | 'actual'
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    let cssW, cssH;
    if (mode === 'actual') {
      // Exact 100% physical scale in CSS pixels (96 CSS px = 25.4 mm)
      const pxPerMm = 96 / 25.4;
      cssW = Math.round(layout.page.wMm * pxPerMm);
      cssH = Math.round(layout.page.hMm * pxPerMm);
    } else {
      const maxW = (opts && opts.maxW) || 520;
      const maxH = (opts && opts.maxH) || 380;
      const scale = Math.min(maxW / layout.page.wMm, maxH / layout.page.hMm);
      cssW = Math.max(120, Math.round(layout.page.wMm * scale));
      cssH = Math.max(120, Math.round(layout.page.hMm * scale));
    }

    canvas.style.width = `${cssW}px`;
    canvas.style.height = `${cssH}px`;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);

    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const s = cssW / layout.page.wMm; // CSS px per mm

    // Paper background
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, cssW, cssH);

    // Subtle margin guide
    if (layout.cfg.marginMm > 0) {
      ctx.save();
      ctx.strokeStyle = layout.fitsPage ? 'rgba(148,163,184,0.45)' : 'rgba(239,68,68,0.65)';
      ctx.setLineDash([4, 3]);
      ctx.lineWidth = 1;
      const m = layout.cfg.marginMm * s;
      ctx.strokeRect(m, m, cssW - 2 * m, cssH - 2 * m);
      ctx.restore();
    }

    // ChArUco black squares
    ctx.fillStyle = '#000000';
    for (const sq of layout.squares) {
      ctx.fillRect(sq.xMm * s, sq.yMm * s, sq.sizeMm * s, sq.sizeMm * s);
    }

    // ArUco markers
    const dictEnum = cv && typeof cv[layout.cfg.dictionary] === 'number' ? cv[layout.cfg.dictionary] : null;
    const dict = dictEnum !== null ? cv.getPredefinedDictionary(dictEnum) : null;
    const imgMat = dict ? new cv.Mat() : null;
    try {
      const totalCells = dict ? dict.markerSize + 2 * layout.cfg.borderBits : 7;
      for (const mk of layout.markers) {
        if (mk.id >= layout.dictMeta.maxIds) continue;
        if (dict && imgMat) {
          dict.generateImageMarker(mk.id, totalCells, imgMat, layout.cfg.borderBits);
          const cellPx = (mk.sizeMm * s) / totalCells;
          const ox = mk.xMm * s;
          const oy = mk.yMm * s;
          ctx.fillStyle = '#000000';
          for (let cy = 0; cy < totalCells; cy++) {
            for (let cx = 0; cx < totalCells; cx++) {
              if (imgMat.data[cy * totalCells + cx] < 128) {
                ctx.fillRect(ox + cx * cellPx, oy + cy * cellPx, cellPx + 0.15, cellPx + 0.15);
              }
            }
          }
        } else {
          ctx.fillStyle = '#111827';
          ctx.fillRect(mk.xMm * s, mk.yMm * s, mk.sizeMm * s, mk.sizeMm * s);
        }

        if (layout.cfg.idLabelPt > 0) {
          const fontPx = Math.max(5, (layout.cfg.idLabelPt / MM_TO_PT) * s);
          ctx.fillStyle = '#475569';
          ctx.font = `${fontPx}px ui-monospace, monospace`;
          ctx.textAlign = 'center';
          ctx.textBaseline = 'top';
          ctx.fillText(String(mk.id), (mk.xMm + mk.sizeMm * 0.5) * s, (mk.yMm + mk.sizeMm + 0.6) * s);
        }
      }
    } finally {
      if (imgMat) imgMat.delete();
      if (dict) dict.delete();
    }

    // Cut marks placed between ArUco targets (grid intersections)
    if (layout.cfg.cutMarks && layout.cfg.boardType !== 'charuco') {
      const halfSep = layout.cfg.separationMm * 0.5;
      const pitch = layout.cfg.markerMm + layout.cfg.separationMm;
      const arm = Math.min(3.5, Math.max(1.8, layout.cfg.markerMm * 0.14)) * s;
      ctx.strokeStyle = '#111827';
      ctx.lineWidth = Math.max(0.6, 0.25 * s);
      ctx.beginPath();
      for (let r = 0; r <= layout.cfg.rows; r++) {
        const gy = (layout.originY - halfSep + r * pitch) * s;
        for (let c = 0; c <= layout.cfg.cols; c++) {
          const gx = (layout.originX - halfSep + c * pitch) * s;
          if (c < layout.cfg.cols) { ctx.moveTo(gx, gy); ctx.lineTo(gx + arm, gy); }
          if (c > 0) { ctx.moveTo(gx - arm, gy); ctx.lineTo(gx, gy); }
          if (r < layout.cfg.rows) { ctx.moveTo(gx, gy); ctx.lineTo(gx, gy + arm); }
          if (r > 0) { ctx.moveTo(gx, gy - arm); ctx.lineTo(gx, gy); }
        }
      }
      ctx.stroke();
    }

    // Footer: 50 mm scale verification bar + spec text (+3 mm inward safe printer margin)
    const footY = (layout.page.hMm - 8.2) * s;
    const rulerX = Math.max(layout.cfg.marginMm, 11) * s;
    const rulerW = 50 * s;
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = Math.max(0.7, 0.25 * s);
    ctx.beginPath();
    ctx.moveTo(rulerX, footY); ctx.lineTo(rulerX + rulerW, footY);
    ctx.moveTo(rulerX, footY - 1.5 * s); ctx.lineTo(rulerX, footY + 1.5 * s);
    ctx.moveTo(rulerX + rulerW, footY - 1.5 * s); ctx.lineTo(rulerX + rulerW, footY + 1.5 * s);
    ctx.stroke();

    ctx.fillStyle = '#334155';
    const footFont = Math.max(6, 2.3 * s);
    ctx.font = `${footFont}px ui-monospace, monospace`;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    const spec =
      layout.cfg.boardType === 'charuco'
        ? `50 mm scale check  |  xprobe ChArUco ${layout.cfg.cols}x${layout.cfg.rows} · ${layout.cfg.dictionary} · Sq:${layout.cfg.squareMm}mm Mk:${layout.cfg.markerMm}mm · StartID:${layout.cfg.startId} · Print 100% scale`
        : `50 mm scale check  |  xprobe ArUco ${layout.cfg.cols}x${layout.cfg.rows} · ${layout.cfg.dictionary} · Mk:${layout.cfg.markerMm}mm Sep:${layout.cfg.separationMm}mm · StartID:${layout.cfg.startId} · Print 100% scale`;
    ctx.fillText(spec, rulerX + rulerW + 3 * s, footY);

    return layout;
  }

  function pdfEscapeText(str) {
    return String(str).replace(/\\/g, '\\\\').replace(/\(/g, '\\(').replace(/\)/g, '\\)');
  }

  function exportTargetPdfBlob(cv, rawCfg) {
    const layout = computeBoardLayout(rawCfg);
    const pageW = layout.page.wMm * MM_TO_PT;
    const pageH = layout.page.hMm * MM_TO_PT;
    const f = (n) => Number(n).toFixed(4);
    const pdfY = (yMm, hMm) => (layout.page.hMm - yMm - hMm) * MM_TO_PT;

    const ops = [];
    // White page fill
    ops.push('1 1 1 rg');
    ops.push(`0 0 ${f(pageW)} ${f(pageH)} re f`);

    // Black squares (ChArUco)
    ops.push('0 0 0 rg');
    for (const sq of layout.squares) {
      ops.push(`${f(sq.xMm * MM_TO_PT)} ${f(pdfY(sq.yMm, sq.sizeMm))} ${f(sq.sizeMm * MM_TO_PT)} ${f(sq.sizeMm * MM_TO_PT)} re f`);
    }

    // ArUco marker vector cells
    const dict = cv.getPredefinedDictionary(cv[layout.cfg.dictionary]);
    const imgMat = new cv.Mat();
    try {
      const totalCells = dict.markerSize + 2 * layout.cfg.borderBits;
      for (const mk of layout.markers) {
        if (mk.id >= layout.dictMeta.maxIds) continue;
        dict.generateImageMarker(mk.id, totalCells, imgMat, layout.cfg.borderBits);
        const cellMm = mk.sizeMm / totalCells;
        // Merge horizontal runs of black cells per row for ultra-clean vector PDF
        for (let cy = 0; cy < totalCells; cy++) {
          let runStart = -1;
          for (let cx = 0; cx <= totalCells; cx++) {
            const isBlk = cx < totalCells && imgMat.data[cy * totalCells + cx] < 128;
            if (isBlk && runStart < 0) {
              runStart = cx;
            } else if (!isBlk && runStart >= 0) {
              const rx = (mk.xMm + runStart * cellMm) * MM_TO_PT;
              const rw = (cx - runStart) * cellMm * MM_TO_PT;
              const ry = pdfY(mk.yMm + cy * cellMm, cellMm);
              const rh = cellMm * MM_TO_PT;
              ops.push(`${f(rx)} ${f(ry)} ${f(rw)} ${f(rh)} re f`);
              runStart = -1;
            }
          }
        }
      }
    } finally {
      imgMat.delete();
      dict.delete();
    }

    // ID labels
    if (layout.cfg.idLabelPt > 0) {
      const pt = layout.cfg.idLabelPt;
      ops.push('0.28 0.33 0.41 rg');
      for (const mk of layout.markers) {
        if (mk.id >= layout.dictMeta.maxIds) continue;
        const txt = String(mk.id);
        const estW = txt.length * pt * 0.52;
        const tx = (mk.xMm + mk.sizeMm * 0.5) * MM_TO_PT - estW * 0.5;
        const ty = pdfY(mk.yMm + mk.sizeMm + 0.6, 0) - pt * 0.85;
        ops.push(`BT /F1 ${f(pt)} Tf ${f(tx)} ${f(ty)} Td (${pdfEscapeText(txt)}) Tj ET`);
      }
    }

    // Cut marks placed between ArUco targets (grid intersections)
    if (layout.cfg.cutMarks && layout.cfg.boardType !== 'charuco') {
      const halfSep = layout.cfg.separationMm * 0.5;
      const pitch = layout.cfg.markerMm + layout.cfg.separationMm;
      const armPt = Math.min(3.5, Math.max(1.8, layout.cfg.markerMm * 0.14)) * MM_TO_PT;
      ops.push('0 0 0 RG 0.5 w');
      const seg = (ax, ay, bx, by) => ops.push(`${f(ax)} ${f(ay)} m ${f(bx)} ${f(by)} l S`);
      for (let r = 0; r <= layout.cfg.rows; r++) {
        const gyPdf = (layout.page.hMm - (layout.originY - halfSep + r * pitch)) * MM_TO_PT;
        for (let c = 0; c <= layout.cfg.cols; c++) {
          const gxPt = (layout.originX - halfSep + c * pitch) * MM_TO_PT;
          if (c < layout.cfg.cols) seg(gxPt, gyPdf, gxPt + armPt, gyPdf);
          if (c > 0) seg(gxPt - armPt, gyPdf, gxPt, gyPdf);
          if (r < layout.cfg.rows) seg(gxPt, gyPdf, gxPt, gyPdf - armPt);
          if (r > 0) seg(gxPt, gyPdf + armPt, gxPt, gyPdf);
        }
      }
    }

    // 50 mm scale check ruler & footer metadata (+3 mm inward safe printer margin)
    const rulerX = Math.max(layout.cfg.marginMm, 11) * MM_TO_PT;
    const rulerY = 8.2 * MM_TO_PT;
    const rulerW = 50 * MM_TO_PT;
    const tickH = 1.5 * MM_TO_PT;
    ops.push('0.2 0.25 0.33 RG 0.6 w');
    ops.push(`${f(rulerX)} ${f(rulerY)} m ${f(rulerX + rulerW)} ${f(rulerY)} l S`);
    ops.push(`${f(rulerX)} ${f(rulerY - tickH)} m ${f(rulerX)} ${f(rulerY + tickH)} l S`);
    ops.push(`${f(rulerX + rulerW)} ${f(rulerY - tickH)} m ${f(rulerX + rulerW)} ${f(rulerY + tickH)} l S`);

    const specText =
      layout.cfg.boardType === 'charuco'
        ? `50 mm scale verify | xprobe ChArUco ${layout.cfg.cols}x${layout.cfg.rows} | ${layout.cfg.dictionary} | Sq:${layout.cfg.squareMm}mm Mk:${layout.cfg.markerMm}mm | StartID:${layout.cfg.startId} | Print 100% scale (no fit)`
        : `50 mm scale verify | xprobe ArUco ${layout.cfg.cols}x${layout.cfg.rows} | ${layout.cfg.dictionary} | Mk:${layout.cfg.markerMm}mm Sep:${layout.cfg.separationMm}mm | StartID:${layout.cfg.startId} | Print 100% scale (no fit)`;
    ops.push('0.2 0.25 0.33 rg');
    ops.push(`BT /F1 7 Tf ${f(rulerX + rulerW + 3 * MM_TO_PT)} ${f(rulerY - 2.3)} Td (${pdfEscapeText(specText)}) Tj ET`);

    const streamStr = ops.join('\n') + '\n';
    const objects = [
      '1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n',
      '2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n',
      `3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${f(pageW)} ${f(pageH)}] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n`,
      '4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n',
      `5 0 obj\n<< /Length ${streamStr.length} >>\nstream\n${streamStr}endstream\nendobj\n`,
    ];

    let pdf = '%PDF-1.4\n%\xFF\xFF\xFF\xFF\n';
    const offsets = [0];
    for (const obj of objects) {
      offsets.push(pdf.length);
      pdf += obj;
    }
    const xrefPos = pdf.length;
    pdf += `xref\n0 ${objects.length + 1}\n`;
    pdf += '0000000000 65535 f \n';
    for (let i = 1; i < offsets.length; i++) {
      pdf += String(offsets[i]).padStart(10, '0') + ' 00000 n \n';
    }
    pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefPos}\n%%EOF\n`;

    const bytes = new Uint8Array(pdf.length);
    for (let i = 0; i < pdf.length; i++) bytes[i] = pdf.charCodeAt(i) & 0xff;
    const filename =
      layout.cfg.boardType === 'charuco'
        ? `xprobe_charuco_${layout.cfg.cols}x${layout.cfg.rows}_${layout.cfg.dictionary}_id${layout.cfg.startId}.pdf`
        : `xprobe_aruco_${layout.cfg.cols}x${layout.cfg.rows}_${layout.cfg.dictionary}_id${layout.cfg.startId}.pdf`;
    return { blob: new Blob([bytes], { type: 'application/pdf' }), filename, layout };
  }

  // -------------------------------------------------------------------------
  // 4. OpenCV.js Tracking, ChArUco Calibration & Top/Bottom Side Classification
  // -------------------------------------------------------------------------
  let _cachedDetectorKey = '';
  let _cachedArucoDet = null;
  let _cachedDict = null;
  let _cachedDetParams = null;
  let _cachedRefParams = null;

  function getArucoDetector(cv, dictId, borderBits) {
    const key = `${dictId}:${borderBits}`;
    if (_cachedArucoDet && _cachedDetectorKey === key) return _cachedArucoDet;
    if (_cachedArucoDet) { try { _cachedArucoDet.delete(); } catch (_) {} }
    if (_cachedDict) { try { _cachedDict.delete(); } catch (_) {} }
    if (_cachedDetParams) { try { _cachedDetParams.delete(); } catch (_) {} }
    if (_cachedRefParams) { try { _cachedRefParams.delete(); } catch (_) {} }

    _cachedDict = cv.getPredefinedDictionary(cv[dictId] ?? cv.DICT_5X5_100);
    _cachedDetParams = new cv.aruco_DetectorParameters();
    _cachedDetParams.markerBorderBits = Math.max(1, borderBits || 1);
    _cachedDetParams.cornerRefinementMethod = cv.CORNER_REFINE_SUBPIX;
    _cachedRefParams = new cv.aruco_RefineParameters(10, 3, true);
    _cachedArucoDet = new cv.aruco_ArucoDetector(_cachedDict, _cachedDetParams, _cachedRefParams);
    _cachedDetectorKey = key;
    return _cachedArucoDet;
  }

  function rgbaImageDataToGray(cv, imageData) {
    const rgba = cv.matFromImageData(imageData);
    const gray = new cv.Mat();
    try {
      cv.cvtColor(rgba, gray, cv.COLOR_RGBA2GRAY);
      return gray;
    } catch (err) {
      gray.delete();
      throw err;
    } finally {
      rgba.delete();
    }
  }

  function isGrayMat(cv, value) {
    if (!value || typeof value !== 'object') return false;
    const isMat = (cv && typeof cv.Mat === 'function' && value instanceof cv.Mat)
      || (typeof value.delete === 'function' && typeof value.rows === 'number' && typeof value.cols === 'number');
    if (!isMat) return false;
    if (typeof value.channels === 'function' && value.channels() !== 1) return false;
    return true;
  }

  function resolveGrayMat(cv, frameOrGray) {
    if (isGrayMat(cv, frameOrGray)) {
      if (typeof frameOrGray.isDeleted === 'function' && frameOrGray.isDeleted()) {
        throw new Error('Grayscale cv.Mat has already been deleted');
      }
      return { gray: frameOrGray, owned: false };
    }
    return { gray: rgbaImageDataToGray(cv, frameOrGray), owned: true };
  }

  function getFrameDims(frameOrGray) {
    if (!frameOrGray) return { width: 0, height: 0 };
    if (typeof frameOrGray.cols === 'number' && typeof frameOrGray.rows === 'number') {
      return { width: frameOrGray.cols, height: frameOrGray.rows };
    }
    return { width: frameOrGray.width || 0, height: frameOrGray.height || 0 };
  }

  function detectArucoGrid(cv, frameOrGray, gridCfg, calib, bottomStartId) {
    const layout = computeBoardLayout(Object.assign({}, gridCfg, { boardType: 'aruco' }));
    const det = getArucoDetector(cv, layout.cfg.dictionary, layout.cfg.borderBits);

    const { gray, owned } = resolveGrayMat(cv, frameOrGray);
    const corners = new cv.MatVector();
    const ids = new cv.Mat();
    const rejected = new cv.MatVector();

    try {
      det.detectMarkers(gray, corners, ids, rejected);

      const markerMapTop = new Map();
      for (const mk of layout.markers) markerMapTop.set(mk.id, mk);

      const useBotRange = Number.isFinite(bottomStartId) && bottomStartId >= 0 && bottomStartId !== layout.cfg.startId;
      const botOffset = useBotRange ? bottomStartId - layout.cfg.startId : 0;
      const markerMapBot = new Map();
      if (useBotRange) {
        for (const mk of layout.markers) markerMapBot.set(mk.id + botOffset, mk);
      }

      const detected = [];
      const srcTop = [], dstTop = [];
      const srcBot = [], dstBot = [];

      const count = ids.rows;
      for (let i = 0; i < count; i++) {
        const id = ids.intAt(i, 0);
        const cMat = corners.get(i);
        const pts = [
          [cMat.floatAt(0, 0), cMat.floatAt(0, 1)],
          [cMat.floatAt(0, 2), cMat.floatAt(0, 3)],
          [cMat.floatAt(0, 4), cMat.floatAt(0, 5)],
          [cMat.floatAt(0, 6), cMat.floatAt(0, 7)],
        ];
        cMat.delete();
        detected.push({ id, corners: pts });

        const mkTop = markerMapTop.get(id);
        if (mkTop) {
          const x = mkTop.matXMm, y = mkTop.matYMm, sz = mkTop.sizeMm;
          srcTop.push(x, y, x + sz, y, x + sz, y + sz, x, y + sz);
          for (const p of pts) dstTop.push(p[0], p[1]);
        } else if (useBotRange) {
          const mkBot = markerMapBot.get(id);
          if (mkBot) {
            const x = mkBot.matXMm, y = mkBot.matYMm, sz = mkBot.sizeMm;
            srcBot.push(x, y, x + sz, y, x + sz, y + sz, x, y + sz);
            for (const p of pts) dstBot.push(p[0], p[1]);
          }
        }
      }

      let sideHint = null;
      let useSrc = srcTop, useDst = dstTop;
      if (srcBot.length > srcTop.length && srcBot.length >= 8) {
        useSrc = srcBot;
        useDst = dstBot;
        sideHint = 'bottom';
      } else if (srcTop.length >= 8 && useBotRange) {
        sideHint = 'top';
      }

      let homographyMatToImg = null;
      let homographyImgToMat = null;
      let matchedMarkers = useSrc.length / 8;

      const computeHAndErr = (srcArr, dstArr) => {
        if (srcArr.length < 8) return null;
        const nPts = srcArr.length / 2;
        const srcMat = cv.matFromArray(nPts, 1, cv.CV_32FC2, srcArr);
        const dstMat = cv.matFromArray(nPts, 1, cv.CV_32FC2, dstArr);
        const mask = new cv.Mat();
        let H = null;
        try {
          H = cv.findHomography(srcMat, dstMat, nPts > 4 ? cv.RANSAC : 0, 3.0, mask);
          if (!H || H.empty() || H.rows !== 3 || H.cols !== 3) return null;
          const hArr = Array.from(H.data64F);
          const invH = inv3x3(hArr);
          if (!invH) return null;
          // Measure median corner reprojection error to reject mismatched grid configs (e.g. 6x4 vs 14x10)
          const errs = [];
          for (let k = 0; k < nPts; k++) {
            const p = projectPt(hArr, srcArr[k * 2], srcArr[k * 2 + 1]);
            if (!p) { errs.push(999); continue; }
            errs.push(Math.hypot(p[0] - dstArr[k * 2], p[1] - dstArr[k * 2 + 1]));
          }
          errs.sort((a, b) => a - b);
          const medErr = errs.length ? errs[errs.length >> 1] : 999;
          return { H: hArr, invH, medErr };
        } finally {
          if (H) H.delete();
          mask.delete();
          dstMat.delete();
          srcMat.delete();
        }
      };

      const cfgRes = computeHAndErr(useSrc, useDst);
      if (cfgRes && cfgRes.medErr <= 5.5 && matchedMarkers >= Math.min(detected.length, Math.max(2, Math.ceil(detected.length * 0.55)))) {
        homographyMatToImg = cfgRes.H;
        homographyImgToMat = cfgRes.invH;
      } else if (detected.length >= 2) {
        // Fallback: infer planar grid geometry directly from detected marker corners & neighbor spacing
        // Handles mats whose cols/rows/rotation differ from the Target Generator settings
        const mMeta = detected.map((mk) => {
          const [c0, c1, c2, c3] = mk.corners;
          const cx = (c0[0] + c1[0] + c2[0] + c3[0]) * 0.25;
          const cy = (c0[1] + c1[1] + c2[1] + c3[1]) * 0.25;
          const vx = [(c1[0] - c0[0] + c2[0] - c3[0]) * 0.5, (c1[1] - c0[1] + c2[1] - c3[1]) * 0.5];
          const vy = [(c3[0] - c0[0] + c2[0] - c1[0]) * 0.5, (c3[1] - c0[1] + c2[1] - c1[1]) * 0.5];
          const sx = Math.max(1e-3, Math.hypot(vx[0], vx[1]));
          const sy = Math.max(1e-3, Math.hypot(vy[0], vy[1]));
          return {
            id: mk.id,
            corners: mk.corners,
            center: [cx, cy],
            ux: [vx[0] / sx, vx[1] / sx],
            uy: [vy[0] / sy, vy[1] / sy],
            sz: (sx + sy) * 0.5,
          };
        });
        const ratios = [];
        for (let i = 0; i < mMeta.length; i++) {
          const a = mMeta[i];
          for (let j = 0; j < mMeta.length; j++) {
            if (i === j) continue;
            const b = mMeta[j];
            const dx = b.center[0] - a.center[0];
            const dy = b.center[1] - a.center[1];
            const ax = Math.abs(dx * a.ux[0] + dy * a.ux[1]) / a.sz;
            const ay = Math.abs(dx * a.uy[0] + dy * a.uy[1]) / a.sz;
            if (ax > 0.85 && ax < 2.2 && ay < 0.35) ratios.push(ax);
            else if (ay > 0.85 && ay < 2.2 && ax < 0.35) ratios.push(ay);
          }
        }
        ratios.sort((a, b) => a - b);
        const pitchRatio = ratios.length
          ? ratios[ratios.length >> 1]
          : (layout.cfg.markerMm + layout.cfg.separationMm) / Math.max(1, layout.cfg.markerMm);
        const mkMm = layout.cfg.markerMm || 22;
        const pitchMm = mkMm * pitchRatio;

        // BFS placement onto integer grid (gx, gy) relative to detected[0]
        const placed = new Map();
        placed.set(0, [0, 0]);
        const queue = [0];
        while (queue.length) {
          const idx = queue.shift();
          const a = mMeta[idx];
          const [gxA, gyA] = placed.get(idx);
          for (let j = 0; j < mMeta.length; j++) {
            if (placed.has(j)) continue;
            const b = mMeta[j];
            const dx = b.center[0] - a.center[0];
            const dy = b.center[1] - a.center[1];
            const sxStep = (dx * a.ux[0] + dy * a.ux[1]) / (a.sz * pitchRatio);
            const syStep = (dx * a.uy[0] + dy * a.uy[1]) / (a.sz * pitchRatio);
            const rx = Math.round(sxStep), ry = Math.round(syStep);
            if (Math.hypot(sxStep - rx, syStep - ry) < 0.32 && Math.abs(rx) <= 2 && Math.abs(ry) <= 2 && (rx !== 0 || ry !== 0)) {
              placed.set(j, [gxA + rx, gyA + ry]);
              queue.push(j);
            }
          }
        }
        if (placed.size >= 2) {
          const infSrc = [], infDst = [];
          for (const [idx, [gx, gy]] of placed.entries()) {
            const x = gx * pitchMm, y = gy * pitchMm;
            infSrc.push(x, y, x + mkMm, y, x + mkMm, y + mkMm, x, y + mkMm);
            for (const p of mMeta[idx].corners) infDst.push(p[0], p[1]);
          }
          const infRes = computeHAndErr(infSrc, infDst);
          if (infRes && infRes.medErr <= 6.0) {
            homographyMatToImg = infRes.H;
            homographyImgToMat = infRes.invH;
            matchedMarkers = placed.size;
            sideHint = null;
          }
        }
      }
      if (!homographyMatToImg && cfgRes) {
        homographyMatToImg = cfgRes.H;
        homographyImgToMat = cfgRes.invH;
      }

      return {
        markers: detected,
        matchedMarkers,
        homographyMatToImg,
        homographyImgToMat,
        sideHint,
        matWidthMm: layout.boardWMm,
        matHeightMm: layout.boardHMm,
      };
    } finally {
      rejected.delete();
      ids.delete();
      corners.delete();
      if (owned && gray) gray.delete();
    }
  }

  let _cachedCharucoKey = '';
  let _cachedCharucoDet = null;
  let _cachedCharucoBoard = null;
  let _cachedCharucoDict = null;
  let _cachedCharucoIds = null;
  let _cachedCharucoParams = null;
  let _cachedCharucoDetParams = null;
  let _cachedCharucoRefParams = null;

  function getCharucoDetector(cv, layout) {
    const key = `${layout.cfg.dictionary}:${layout.cfg.cols}x${layout.cfg.rows}:${layout.cfg.squareMm}:${layout.cfg.markerMm}:${layout.cfg.startId}:${layout.cfg.borderBits}`;
    if (_cachedCharucoDet && _cachedCharucoKey === key) return _cachedCharucoDet;
    [_cachedCharucoDet, _cachedCharucoRefParams, _cachedCharucoDetParams, _cachedCharucoParams, _cachedCharucoBoard, _cachedCharucoIds, _cachedCharucoDict].forEach((x) => {
      if (x) { try { x.delete(); } catch (_) {} }
    });
    _cachedCharucoDict = cv.getPredefinedDictionary(cv[layout.cfg.dictionary] ?? cv.DICT_5X5_100);
    const idArr = layout.markers.map((m) => m.id);
    _cachedCharucoIds = cv.matFromArray(idArr.length, 1, cv.CV_32SC1, idArr);
    _cachedCharucoBoard = new cv.aruco_CharucoBoard(
      new cv.Size(layout.cfg.cols, layout.cfg.rows),
      layout.cfg.squareMm,
      layout.cfg.markerMm,
      _cachedCharucoDict,
      _cachedCharucoIds
    );
    _cachedCharucoParams = new cv.aruco_CharucoParameters();
    _cachedCharucoDetParams = new cv.aruco_DetectorParameters();
    _cachedCharucoDetParams.markerBorderBits = layout.cfg.borderBits;
    _cachedCharucoDetParams.cornerRefinementMethod = cv.CORNER_REFINE_SUBPIX;
    _cachedCharucoRefParams = new cv.aruco_RefineParameters(10, 3, true);
    _cachedCharucoDet = new cv.aruco_CharucoDetector(_cachedCharucoBoard, _cachedCharucoParams, _cachedCharucoDetParams, _cachedCharucoRefParams);
    _cachedCharucoKey = key;
    return _cachedCharucoDet;
  }

  function detectCharucoFrame(cv, frameOrGray, charucoCfg) {
    const layout = computeBoardLayout(Object.assign({}, charucoCfg, { boardType: 'charuco' }));
    const det = getCharucoDetector(cv, layout);

    const { gray, owned } = resolveGrayMat(cv, frameOrGray);
    const charucoCorners = new cv.Mat();
    const charucoIds = new cv.Mat();
    const markerCorners = new cv.MatVector();
    const markerIds = new cv.Mat();

    try {
      det.detectBoard(gray, charucoCorners, charucoIds, markerCorners, markerIds);
      const pts = [];
      const cIds = [];
      for (let i = 0; i < charucoIds.rows; i++) {
        cIds.push(charucoIds.intAt(i, 0));
        pts.push([charucoCorners.floatAt(i, 0), charucoCorners.floatAt(i, 1)]);
      }
      const markers = [];
      for (let i = 0; i < markerIds.rows; i++) {
        const id = markerIds.intAt(i, 0);
        const cMat = markerCorners.get(i);
        markers.push({
          id,
          corners: [
            [cMat.floatAt(0, 0), cMat.floatAt(0, 1)],
            [cMat.floatAt(0, 2), cMat.floatAt(0, 3)],
            [cMat.floatAt(0, 4), cMat.floatAt(0, 5)],
            [cMat.floatAt(0, 6), cMat.floatAt(0, 7)],
          ],
        });
        cMat.delete();
      }
      return {
        charucoCorners: pts,
        charucoIds: cIds,
        markers,
        markerCount: markerIds.rows,
        cols: layout.cfg.cols,
        rows: layout.cfg.rows,
        squareMm: layout.cfg.squareMm,
        dictionary: layout.cfg.dictionary,
      };
    } finally {
      markerIds.delete();
      markerCorners.delete();
      charucoIds.delete();
      charucoCorners.delete();
      if (owned && gray) gray.delete();
    }
  }

  function calibrateCameraFromCharuco(cv, samples, width, height, charucoCfg) {
    const layout = computeBoardLayout(Object.assign({}, charucoCfg, { boardType: 'charuco' }));
    const innerCols = layout.cfg.cols - 1;
    const sq = layout.cfg.squareMm;

    const objVec = new cv.MatVector();
    const imgVec = new cv.MatVector();
    const cameraMatrix = new cv.Mat();
    const distCoeffs = new cv.Mat();
    const rvecs = new cv.MatVector();
    const tvecs = new cv.MatVector();
    const stdInt = new cv.Mat();
    const stdExt = new cv.Mat();
    const perViewErr = new cv.Mat();
    const matsToFree = [];

    try {
      for (const s of samples) {
        if (!s || !s.charucoIds || s.charucoIds.length < 6) continue;
        const n = s.charucoIds.length;
        const objArr = new Float32Array(n * 3);
        const imgArr = new Float32Array(n * 2);
        for (let i = 0; i < n; i++) {
          const cid = s.charucoIds[i];
          const cx = cid % innerCols;
          const cy = Math.floor(cid / innerCols);
          objArr[i * 3 + 0] = (cx + 1) * sq;
          objArr[i * 3 + 1] = (cy + 1) * sq;
          objArr[i * 3 + 2] = 0;
          imgArr[i * 2 + 0] = s.charucoCorners[i][0];
          imgArr[i * 2 + 1] = s.charucoCorners[i][1];
        }
        const oMat = cv.matFromArray(n, 1, cv.CV_32FC3, objArr);
        const iMat = cv.matFromArray(n, 1, cv.CV_32FC2, imgArr);
        objVec.push_back(oMat);
        imgVec.push_back(iMat);
        matsToFree.push(oMat, iMat);
      }

      if (objVec.size() < 4) {
        throw new Error('Need at least 4 valid ChArUco frames with 6+ detected corners.');
      }

      const rms = cv.calibrateCameraExtended(
        objVec,
        imgVec,
        new cv.Size(width, height),
        cameraMatrix,
        distCoeffs,
        rvecs,
        tvecs,
        stdInt,
        stdExt,
        perViewErr,
        0,
        new cv.TermCriteria(cv.TermCriteria_EPS + cv.TermCriteria_MAX_ITER, 40, 1e-6)
      );

      return {
        cameraMatrix: Array.from(cameraMatrix.data64F),
        distCoeffs: Array.from(distCoeffs.data64F),
        rms: Number(rms.toFixed(4)),
        width,
        height,
        sampleCount: objVec.size(),
        timestamp: Date.now(),
      };
    } finally {
      for (const m of matsToFree) m.delete();
      perViewErr.delete();
      stdExt.delete();
      stdInt.delete();
      tvecs.delete();
      rvecs.delete();
      distCoeffs.delete();
      cameraMatrix.delete();
      imgVec.delete();
      objVec.delete();
    }
  }

  function formatCalibrationSummary(calib) {
    if (!calib || !Number.isFinite(Number(calib.rms))) return null;
    const rms = Number(calib.rms);
    const sampleCount = Number(calib.sampleCount) || 0;
    const approxMm = Math.max(0.02, rms * 0.2).toFixed(2);
    let grade = 'Good';
    let color = '#38BDF8';
    let short = 'Reliable lens calibration for standard PCB probing.';
    if (rms <= 0.5) {
      grade = 'Excellent';
      color = '#34D399';
      short = 'Sub-pixel lens accuracy — ideal for fine-pitch pads & pins.';
    } else if (rms <= 1.0) {
      grade = 'Good';
      color = '#38BDF8';
      short = 'Reliable lens calibration for normal benchtop PCB probing.';
    } else if (rms <= 2.0) {
      grade = 'Fair';
      color = '#FACC15';
      short = 'Usable, though board edges may drift slightly. Recalibrate with more tilted angles.';
    } else {
      grade = 'Poor';
      color = '#F87171';
      short = 'High lens distortion error. Reprint flat at 100% scale and capture 8–12 varied tilt angles.';
    }
    const technical =
      `Average corner offset (RMS reprojection error) is ${rms} px across ${sampleCount} frames (~${approxMm} mm on a typical benchtop view). ` +
      'This measures how closely the camera lens & distortion model matches the real ChArUco grid — lower values mean sharper overlay alignment.';
    return { grade, color, rms, sampleCount, approxMm, short, technical };
  }

  // 2D Kabsch / Procrustes rigid transform (R, t) minimizing sum || R * p_i + t - q_i ||^2
  function solveRigid2D(srcPts, dstPts) {
    const n = srcPts.length;
    if (n < 2) return null;
    let mx = 0, my = 0, nx = 0, ny = 0;
    for (let i = 0; i < n; i++) {
      mx += srcPts[i][0]; my += srcPts[i][1];
      nx += dstPts[i][0]; ny += dstPts[i][1];
    }
    mx /= n; my /= n;
    nx /= n; ny /= n;
    let a = 0, b = 0;
    for (let i = 0; i < n; i++) {
      const sx = srcPts[i][0] - mx, sy = srcPts[i][1] - my;
      const dx = dstPts[i][0] - nx, dy = dstPts[i][1] - ny;
      a += sx * dx + sy * dy;
      b += sx * dy - sy * dx;
    }
    const norm = Math.hypot(a, b);
    if (norm < 1e-9) return null;
    const c = a / norm;
    const s = b / norm;
    const tx = nx - (c * mx - s * my);
    const ty = ny - (s * mx + c * my);
    return {
      c, s, tx, ty,
      dTheta: Math.atan2(s, c),
      mat3x3: [c, -s, tx, s, c, ty, 0, 0, 1],
    };
  }

  function fitRigid2DRansac(srcPts, dstPts, inlierThreshMm) {
    const n = Math.min(srcPts.length, dstPts.length);
    if (n < 4) return null;
    const threshSq = inlierThreshMm * inlierThreshMm;
    let bestInliers = [];
    const maxTrials = Math.min(45, (n * (n - 1)) >> 1);
    const stride = Math.max(1, Math.floor(n / 9));

    for (let t = 0; t < maxTrials; t++) {
      const i = (t * stride) % n;
      const j = (i + 1 + (t % Math.max(1, n - 1))) % n;
      if (i === j) continue;
      const dxSrc = srcPts[j][0] - srcPts[i][0];
      const dySrc = srcPts[j][1] - srcPts[i][1];
      if (dxSrc * dxSrc + dySrc * dySrc < 9.0) continue; // require >=3mm baseline
      const fit = solveRigid2D([srcPts[i], srcPts[j]], [dstPts[i], dstPts[j]]);
      if (!fit) continue;
      const inliers = [];
      for (let k = 0; k < n; k++) {
        const px = fit.c * srcPts[k][0] - fit.s * srcPts[k][1] + fit.tx;
        const py = fit.s * srcPts[k][0] + fit.c * srcPts[k][1] + fit.ty;
        const ex = px - dstPts[k][0];
        const ey = py - dstPts[k][1];
        if (ex * ex + ey * ey <= threshSq) inliers.push(k);
      }
      if (inliers.length > bestInliers.length) {
        bestInliers = inliers;
      }
    }

    if (bestInliers.length < 4) return null;
    const inSrc = bestInliers.map((idx) => srcPts[idx]);
    const inDst = bestInliers.map((idx) => dstPts[idx]);
    const refined = solveRigid2D(inSrc, inDst);
    if (!refined) return null;

    // Mean displacement over inliers
    let sumDx = 0, sumDy = 0;
    for (let k = 0; k < inSrc.length; k++) {
      sumDx += inDst[k][0] - inSrc[k][0];
      sumDy += inDst[k][1] - inSrc[k][1];
    }
    return {
      mat3x3: refined.mat3x3,
      c: refined.c,
      s: refined.s,
      tx: refined.tx,
      ty: refined.ty,
      dTheta: refined.dTheta,
      dx: sumDx / inSrc.length,
      dy: sumDy / inSrc.length,
      inliers: bestInliers.length,
      ratio: bestInliers.length / n,
    };
  }

  // Tracks a registered PCB as it slides or rotates over the ArUco mat (LK optical flow + ORB re-lock)
  function createPcbTracker() {
    let prevGray = null;
    let prevPts = null; // Nx1 CV_32FC2
    let prevH_imgToMat = null;
    let refDescriptors = null;
    let refLocalBoardPts = null; // [[lx, ly], ...] in upright local board mm
    let orb = null;
    let matcher = null;
    let initializedKey = '';
    let lostFrames = 0;

    function reset() {
      if (prevGray) { try { prevGray.delete(); } catch (_) {} prevGray = null; }
      if (prevPts) { try { prevPts.delete(); } catch (_) {} prevPts = null; }
      if (refDescriptors) { try { refDescriptors.delete(); } catch (_) {} refDescriptors = null; }
      if (orb) { try { orb.delete(); } catch (_) {} orb = null; }
      if (matcher) { try { matcher.delete(); } catch (_) {} matcher = null; }
      prevH_imgToMat = null;
      refLocalBoardPts = null;
      initializedKey = '';
      lostFrames = 0;
    }

    function buildPcbImgMask(cv, w, h, H_pcbToImg, pcbBbox, side) {
      const mask = cv.Mat.zeros(h, w, cv.CV_8UC1);
      const corners = getPcbCorners(pcbBbox, side).map((p) => projectPt(H_pcbToImg, p[0], p[1]));
      if (corners.some((p) => !p)) return mask;
      const arr = new Int32Array(8);
      for (let i = 0; i < 4; i++) {
        arr[i * 2] = Math.round(corners[i][0]);
        arr[i * 2 + 1] = Math.round(corners[i][1]);
      }
      const poly = cv.matFromArray(4, 1, cv.CV_32SC2, arr);
      const pv = new cv.MatVector();
      pv.push_back(poly);
      try {
        cv.fillPoly(mask, pv, new cv.Scalar(255));
      } finally {
        pv.delete();
        poly.delete();
      }
      return mask;
    }

    function extractGoodPts(cv, gray, H_pcbToImg, pcbBbox, side) {
      const mask = buildPcbImgMask(cv, gray.cols, gray.rows, H_pcbToImg, pcbBbox, side);
      const pts = new cv.Mat();
      try {
        cv.goodFeaturesToTrack(gray, pts, 70, 0.015, 6, mask, 3, false, 0.04);
        return pts;
      } finally {
        mask.delete();
      }
    }

    function adoptGray(grayMat) {
      if (!grayMat || (typeof grayMat.isDeleted === 'function' && grayMat.isDeleted())) {
        return false;
      }
      if (prevGray && prevGray !== grayMat) {
        try { prevGray.delete(); } catch (_) {}
      }
      prevGray = grayMat;
      return true;
    }

    function initFromFrame(cv, frameOrGray, H_matToImg, H_imgToMat, H_pcbToMat, pcbBbox, side, key, opts) {
      if (!cv || !frameOrGray || !H_matToImg || !H_imgToMat || !H_pcbToMat || !pcbBbox) return false;
      const H_pcbToImg = mul3x3(H_matToImg, H_pcbToMat);
      const { gray, owned } = resolveGrayMat(cv, frameOrGray);
      let adopted = false;
      try {
        const nextPts = extractGoodPts(cv, gray, H_pcbToImg, pcbBbox, side);
        if (prevPts) { try { prevPts.delete(); } catch (_) {} }
        prevPts = nextPts;
        prevH_imgToMat = H_imgToMat.slice();

        // Capture canonical upright ORB descriptors on a 180x180 board patch for fast recovery
        const patchSz = 180;
        const pcbW = Math.max(1e-3, pcbBbox[2] - pcbBbox[0]);
        const pcbH = Math.max(1e-3, pcbBbox[3] - pcbBbox[1]);
        const pcbImgCorners = getPcbCorners(pcbBbox, side).map((p) => projectPt(H_pcbToImg, p[0], p[1]));
        if (!pcbImgCorners.some((p) => !p)) {
          const patchCorners = [[0, 0], [patchSz, 0], [patchSz, patchSz], [0, patchSz]];
          const H_imgToPatch = computeHomography4Pt(pcbImgCorners, patchCorners);
          if (H_imgToPatch) {
            const hMat = cv.matFromArray(3, 3, cv.CV_64FC1, H_imgToPatch);
            const patch = new cv.Mat();
            const kp = new cv.KeyPointVector();
            const emptyMask = new cv.Mat();
            const desc = new cv.Mat();
            try {
              cv.warpPerspective(gray, patch, hMat, new cv.Size(patchSz, patchSz), cv.INTER_LINEAR, cv.BORDER_REPLICATE);
              if (!orb) orb = new cv.ORB(260);
              if (!matcher) matcher = new cv.BFMatcher(cv.NORM_HAMMING, true);
              orb.detectAndCompute(patch, emptyMask, kp, desc);
              if (refDescriptors) { refDescriptors.delete(); refDescriptors = null; }
              if (kp.size() >= 8 && !desc.empty()) {
                refDescriptors = desc.clone();
                refLocalBoardPts = [];
                for (let i = 0; i < kp.size(); i++) {
                  const pt = kp.get(i).pt;
                  const lx = (pt.x / patchSz - 0.5) * pcbW;
                  const ly = (pt.y / patchSz - 0.5) * pcbH;
                  refLocalBoardPts.push([lx, ly]);
                }
              }
            } finally {
              desc.delete();
              emptyMask.delete();
              kp.delete();
              patch.delete();
              hMat.delete();
            }
          }
        }
        if (owned) {
          if (prevGray && prevGray !== gray) { try { prevGray.delete(); } catch (_) {} }
          prevGray = gray;
          adopted = true;
        } else if (opts && opts.deferAdopt) {
          if (prevGray && prevGray !== gray) { try { prevGray.delete(); } catch (_) {} }
          prevGray = null;
        } else {
          if (!prevGray || (typeof prevGray.isDeleted === 'function' && prevGray.isDeleted())) {
            prevGray = new cv.Mat();
          }
          gray.copyTo(prevGray);
        }
        initializedKey = key || `${side}`;
        lostFrames = 0;
        return true;
      } finally {
        if (owned && !adopted && gray) gray.delete();
      }
    }

    function tryOrbRelock(cv, currGray, H_imgToMat, pcbBbox, side) {
      if (!orb || !matcher || !refDescriptors || !refLocalBoardPts || refLocalBoardPts.length < 8) return null;
      const emptyMask = new cv.Mat();
      const kp = new cv.KeyPointVector();
      const desc = new cv.Mat();
      const matches = new cv.DMatchVector();
      try {
        orb.detectAndCompute(currGray, emptyMask, kp, desc);
        if (kp.size() < 8 || desc.empty()) return null;
        matcher.match(refDescriptors, desc, matches);
        const good = [];
        for (let i = 0; i < matches.size(); i++) {
          const m = matches.get(i);
          if (m.distance <= 52) good.push(m);
        }
        if (good.length < 8) return null;
        const srcLocal = [];
        const dstMat = [];
        for (const m of good) {
          const lpt = refLocalBoardPts[m.queryIdx];
          const ipt = kp.get(m.trainIdx).pt;
          const mpt = projectPt(H_imgToMat, ipt.x, ipt.y);
          if (lpt && mpt) {
            srcLocal.push(lpt);
            dstMat.push(mpt);
          }
        }
        const fit = fitRigid2DRansac(srcLocal, dstMat, 2.2);
        if (!fit || fit.inliers < 8 || fit.ratio < 0.32) return null;

        // Reconstruct 4 mat corners from upright local board -> mat rigid fit
        const matCorners = getPcbCorners(pcbBbox, side).map(([px, py]) => {
          const [lx, ly] = pcbPtToLocalBoard(px, py, pcbBbox, side);
          return [
            fit.c * lx - fit.s * ly + fit.tx,
            fit.s * lx + fit.c * ly + fit.ty,
          ];
        });
        const H_new = computePcbToMatFrom4Corners(matCorners, pcbBbox, side);
        return H_new ? { H_pcbToMat: H_new, inliers: fit.inliers, mode: 'orb' } : null;
      } finally {
        matches.delete();
        desc.delete();
        kp.delete();
        emptyMask.delete();
      }
    }

    function update(cv, frameOrGray, H_matToImg, H_imgToMat, H_pcbToMat, pcbBbox, side, frameIdx, key, opts) {
      if (!cv || !frameOrGray || !H_matToImg || !H_imgToMat || !H_pcbToMat || !pcbBbox) return null;
      const dims = getFrameDims(frameOrGray);
      const prevDeleted = prevGray && typeof prevGray.isDeleted === 'function' && prevGray.isDeleted();
      if (!prevGray || prevDeleted || !prevH_imgToMat || initializedKey !== (key || `${side}`) || prevGray.rows !== dims.height || prevGray.cols !== dims.width) {
        if (prevDeleted) prevGray = null;
        initFromFrame(cv, frameOrGray, H_matToImg, H_imgToMat, H_pcbToMat, pcbBbox, side, key, opts);
        return null;
      }

      const { gray: currGray, owned } = resolveGrayMat(cv, frameOrGray);
      let adopted = false;
      let outH = null;
      let moved = false;
      let mode = 'none';
      let inliers = 0;

      try {
        let currH_pcbToMat = H_pcbToMat;
        let lkSuccess = false;

        if (prevPts && prevPts.rows >= 8) {
          const nextPts = new cv.Mat();
          const status = new cv.Mat();
          const err = new cv.Mat();
          try {
            cv.calcOpticalFlowPyrLK(
              prevGray, currGray, prevPts, nextPts, status, err,
              new cv.Size(15, 15), 2,
              new cv.TermCriteria(cv.TermCriteria_EPS + cv.TermCriteria_COUNT, 15, 0.03)
            );
            const prevMatPts = [];
            const currMatPts = [];
            for (let i = 0; i < status.rows; i++) {
              if (status.data[i] !== 1) continue;
              const x0 = prevPts.floatAt(i, 0), y0 = prevPts.floatAt(i, 1);
              const x1 = nextPts.floatAt(i, 0), y1 = nextPts.floatAt(i, 1);
              if (!Number.isFinite(x1) || !Number.isFinite(y1)) continue;
              const m0 = projectPt(prevH_imgToMat, x0, y0);
              const m1 = projectPt(H_imgToMat, x1, y1);
              if (m0 && m1) {
                prevMatPts.push(m0);
                currMatPts.push(m1);
              }
            }
            const fit = fitRigid2DRansac(prevMatPts, currMatPts, 1.5);
            if (fit && fit.inliers >= 6 && fit.ratio >= 0.42) {
              lkSuccess = true;
              lostFrames = 0;
              inliers = fit.inliers;
              // Deadband rejects sub-pixel sensor noise when PCB is stationary
              if (Math.hypot(fit.dx, fit.dy) >= 0.25 || Math.abs(fit.dTheta) >= 0.0028) {
                const candidateH = mul3x3(fit.mat3x3, H_pcbToMat);
                currH_pcbToMat = smoothHomography(H_pcbToMat, candidateH, 0.75);
                outH = currH_pcbToMat;
                moved = true;
                mode = 'lk';
              }
            }
          } finally {
            err.delete();
            status.delete();
            nextPts.delete();
          }
        }

        if (!lkSuccess) {
          lostFrames++;
        }

        // ORB recovery when LK loses track or periodically every 18 frames to prevent slow drift
        if ((!lkSuccess && lostFrames >= 2) || (frameIdx % 18 === 0 && !moved)) {
          let orbRes = null;
          try { orbRes = tryOrbRelock(cv, currGray, H_imgToMat, pcbBbox, side); } catch (_) { orbRes = null; }
          if (orbRes) {
            const pOld = extractPoseFromPcbToMat(currH_pcbToMat, pcbBbox, side);
            const pNew = extractPoseFromPcbToMat(orbRes.H_pcbToMat, pcbBbox, side);
            const jumpDist = (pOld && pNew) ? Math.hypot(pNew.centerMat[0] - pOld.centerMat[0], pNew.centerMat[1] - pOld.centerMat[1]) : 99;
            const jumpAng = (pOld && pNew) ? Math.abs(Math.atan2(Math.sin(pNew.angleRad - pOld.angleRad), Math.cos(pNew.angleRad - pOld.angleRad))) : 99;
            if (!lkSuccess || jumpDist >= 1.2 || jumpAng >= 0.03) {
              currH_pcbToMat = smoothHomography(currH_pcbToMat, orbRes.H_pcbToMat, lkSuccess ? 0.5 : 0.85);
              outH = currH_pcbToMat;
              moved = true;
              mode = 'orb';
              inliers = orbRes.inliers;
              lostFrames = 0;
            }
          }
        }

        // Refresh LK points inside the current PCB region using currGray
        prevH_imgToMat = H_imgToMat.slice();
        if (moved || !prevPts || prevPts.rows < 24 || frameIdx % 12 === 0) {
          const H_pcbToImg = mul3x3(H_matToImg, currH_pcbToMat);
          const nextGoodPts = extractGoodPts(cv, currGray, H_pcbToImg, pcbBbox, side);
          if (prevPts) { try { prevPts.delete(); } catch (_) {} }
          prevPts = nextGoodPts;
        }

        // Update previous frame without cloning
        if (owned) {
          if (prevGray && prevGray !== currGray) { try { prevGray.delete(); } catch (_) {} }
          prevGray = currGray;
          adopted = true;
        } else if (opts && opts.deferAdopt) {
          if (prevGray && prevGray !== currGray) { try { prevGray.delete(); } catch (_) {} }
          prevGray = null;
        } else {
          if (!prevGray || (typeof prevGray.isDeleted === 'function' && prevGray.isDeleted())) {
            prevGray = new cv.Mat();
          }
          currGray.copyTo(prevGray);
        }

        return outH ? { H_pcbToMat: outH, moved, mode, inliers } : null;
      } finally {
        if (owned && !adopted && currGray) currGray.delete();
      }
    }

    return { initFromFrame, update, adoptGray, reset };
  }

  let _cachedTopRef = null;
  let _cachedBotRef = null;
  let _cachedTopRefW = 0;
  let _cachedTopRefH = 0;
  let _cachedBotRefW = 0;
  let _cachedBotRefH = 0;
  let _cachedTopEdge = null;
  let _cachedBotEdge = null;

  function clearBoardRefCache() {
    if (_cachedTopEdge) { try { _cachedTopEdge.delete(); } catch (_) {} _cachedTopEdge = null; }
    if (_cachedBotEdge) { try { _cachedBotEdge.delete(); } catch (_) {} _cachedBotEdge = null; }
    _cachedTopRef = null;
    _cachedBotRef = null;
    _cachedTopRefW = 0;
    _cachedTopRefH = 0;
    _cachedBotRefW = 0;
    _cachedBotRefH = 0;
  }

  function computeSobelEdge(cv, srcGray) {
    const gx = new cv.Mat(), gy = new cv.Mat(), ax = new cv.Mat(), ay = new cv.Mat(), mag = new cv.Mat();
    try {
      cv.Sobel(srcGray, gx, cv.CV_16S, 1, 0, 3);
      cv.Sobel(srcGray, gy, cv.CV_16S, 0, 1, 3);
      cv.convertScaleAbs(gx, ax);
      cv.convertScaleAbs(gy, ay);
      cv.addWeighted(ax, 0.5, ay, 0.5, 0, mag);
      return mag;
    } catch (err) {
      mag.delete();
      throw err;
    } finally {
      ay.delete(); ax.delete(); gy.delete(); gx.delete();
    }
  }

  function getCachedBoardRefEdges(cv, topRefImgData, botRefImgData) {
    const topAlive = _cachedTopEdge && (typeof _cachedTopEdge.isDeleted !== 'function' || !_cachedTopEdge.isDeleted());
    const botAlive = _cachedBotEdge && (typeof _cachedBotEdge.isDeleted !== 'function' || !_cachedBotEdge.isDeleted());
    if (
      topAlive &&
      botAlive &&
      _cachedTopRef === topRefImgData &&
      _cachedBotRef === botRefImgData &&
      _cachedTopRefW === topRefImgData.width &&
      _cachedTopRefH === topRefImgData.height &&
      _cachedBotRefW === botRefImgData.width &&
      _cachedBotRefH === botRefImgData.height
    ) {
      return { topEdge: _cachedTopEdge, botEdge: _cachedBotEdge };
    }

    clearBoardRefCache();
    const topGray = rgbaImageDataToGray(cv, topRefImgData);
    let botGray = null;
    let topEdge = null;
    let botEdge = null;
    try {
      botGray = rgbaImageDataToGray(cv, botRefImgData);
      topEdge = computeSobelEdge(cv, topGray);
      botEdge = computeSobelEdge(cv, botGray);
      _cachedTopRef = topRefImgData;
      _cachedBotRef = botRefImgData;
      _cachedTopRefW = topRefImgData.width;
      _cachedTopRefH = topRefImgData.height;
      _cachedBotRefW = botRefImgData.width;
      _cachedBotRefH = botRefImgData.height;
      _cachedTopEdge = topEdge;
      _cachedBotEdge = botEdge;
      return { topEdge: _cachedTopEdge, botEdge: _cachedBotEdge };
    } catch (err) {
      if (botEdge) botEdge.delete();
      if (topEdge) topEdge.delete();
      throw err;
    } finally {
      if (botGray) botGray.delete();
      topGray.delete();
    }
  }

  // Warps the live camera PCB region into a normalized 128x128 patch and compares Sobel edge
  // structure against pre-rendered Top and Bottom PCB reference images via normalized correlation.
  function classifyBoardSide(cv, frameOrGray, H_pcbToImg, pcbBbox, topRefImgData, botRefImgData) {
    if (!H_pcbToImg || !topRefImgData || !botRefImgData) return null;
    const W = topRefImgData.width;
    const H = topRefImgData.height;

    // Map reference pixel (0..W, 0..H) -> PCB mm (Top view convention: TL=(minX,maxY), BR=(maxX,minY))
    const pcbCorners = getPcbCorners(pcbBbox, 'top');
    const imgCorners = pcbCorners.map((p) => projectPt(H_pcbToImg, p[0], p[1]));
    if (imgCorners.some((p) => !p)) return null;

    const refCorners = [[0, 0], [W, 0], [W, H], [0, H]];
    const H_imgToRef = computeHomography4Pt(imgCorners, refCorners);
    if (!H_imgToRef) return null;

    const { gray, owned } = resolveGrayMat(cv, frameOrGray);
    const warped = new cv.Mat();
    const hMat = cv.matFromArray(3, 3, cv.CV_64FC1, H_imgToRef);

    let liveEdge = null;
    const resTop = new cv.Mat();
    const resBot = new cv.Mat();

    try {
      cv.warpPerspective(gray, warped, hMat, new cv.Size(W, H), cv.INTER_LINEAR, cv.BORDER_REPLICATE);

      const { topEdge, botEdge } = getCachedBoardRefEdges(cv, topRefImgData, botRefImgData);
      liveEdge = computeSobelEdge(cv, warped);

      cv.matchTemplate(liveEdge, topEdge, resTop, cv.TM_CCOEFF_NORMED);
      cv.matchTemplate(liveEdge, botEdge, resBot, cv.TM_CCOEFF_NORMED);

      const topScore = resTop.floatAt(0, 0);
      const botScore = resBot.floatAt(0, 0);
      const diff = Math.abs(topScore - botScore);
      return {
        side: topScore >= botScore ? 'top' : 'bottom',
        topScore,
        botScore,
        confidence: diff,
      };
    } finally {
      resBot.delete();
      resTop.delete();
      if (liveEdge) liveEdge.delete();
      hMat.delete();
      warped.delete();
      if (owned && gray) gray.delete();
    }
  }

  global.XprobeAR = {
    DICTIONARIES,
    PAGE_SIZES,
    DEFAULT_ARUCO_CFG,
    DEFAULT_CHARUCO_CFG,
    ensureCv,
    isCvReady,
    math: {
      mul3x3,
      inv3x3,
      projectPt,
      smoothHomography,
      computeHomography4Pt,
      getPcbCorners,
      computePcbToMatFrom2Corners,
      computePcbToMatFrom4Corners,
      computePcbToMatFromPose,
      extractPoseFromPcbToMat,
    },
    targets: {
      computeBoardLayout,
      getMarkerCellGrid,
      renderTargetToCanvas,
      exportTargetPdfBlob,
    },
    cvEngine: {
      name: 'opencv-wasm',
      rgbaImageDataToGray,
      clearBoardRefCache,
      detectArucoGrid,
      detectCharucoFrame,
      calibrateCameraFromCharuco,
      formatCalibrationSummary,
      classifyBoardSide,
      createPcbTracker,
    },
  };
})(typeof window !== 'undefined' ? window : globalThis);
