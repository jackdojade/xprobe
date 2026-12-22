// ─────────────────────────────────────────────────────────────────────────────
// Native Open EDA CAD Parsers — Shared Runtime, Helpers, Budgets & Vector Font
// Loaded lazily into viewer/vendor/native_cad.js (cached in VENDOR_CACHE_NAME).
// ─────────────────────────────────────────────────────────────────────────────

const __ncHost = (global && global.__XPROBE_NATIVE_CAD__) || {};
const __ncHelpers = __ncHost.helpers || {};

const registerNativeCadParser = typeof __ncHost.registerParser === 'function'
  ? __ncHost.registerParser
  : function registerNativeCadParserNoop(id, spec) {
      if (__ncHost.parsers && typeof __ncHost.parsers.set === 'function') {
        __ncHost.parsers.set(id, { id, ...spec });
      }
    };

const isUnsafeKey = __ncHelpers.isUnsafeKey || ((k) => k === '__proto__' || k === 'constructor' || k === 'prototype');
const roundNum = __ncHelpers.roundNum || ((v, ndigits = 4) => {
  const f = Math.pow(10, ndigits);
  return Math.round(Number(v) * f) / f;
});
const createUnsupportedBinaryCadError = __ncHost.createUnsupportedBinaryCadError || ((message) => {
  const err = new Error(message);
  err.isUnsupportedBinaryCad = true;
  return err;
});
const isUnsupportedBinaryCadError = __ncHost.isUnsupportedBinaryCadError || ((err) => Boolean(err && err.isUnsupportedBinaryCad));
const createResourceLimitError = __ncHelpers.createResourceLimitError || ((message) => {
  const err = new Error(message);
  err.isResourceLimitError = true;
  return err;
});
const isResourceLimitError = __ncHelpers.isResourceLimitError || ((err) => Boolean(err && err.isResourceLimitError));

const COPPER_COLORS = __ncHelpers.COPPER_COLORS || [
  '#E03131', '#2F9E44', '#F08C00', '#7950F2',
  '#1098AD', '#1C7ED6', '#D6336C', '#5C940D',
];
const DRILL_COLORS = __ncHelpers.DRILL_COLORS || [
  '#E8590C', '#C2255C', '#9C36B5', '#099268', '#6741D9', '#0B7285',
];
const MISC_LAYER_COLORS = __ncHelpers.MISC_LAYER_COLORS || {};

const createNetRegistry = __ncHelpers.createNetRegistry;
const chainProfileSegments = __ncHelpers.chainProfileSegments;
const computePcbBbox = __ncHelpers.computePcbBbox;
const parseKicadSexprTree = __ncHelpers.parseKicadSexprTree;
const parseSimpleXml = __ncHelpers.parseSimpleXml;
const xmlChild = __ncHelpers.xmlChild;
const xmlChildren = __ncHelpers.xmlChildren;
const splitFootprintLib = __ncHelpers.splitFootprintLib;

// Shared security & resource budgets for native CAD parsers (Phase 2B reusable)
const NATIVE_CAD_BUDGETS = Object.freeze({
  MAX_CAD_FILE_BYTES: 128 * 1024 * 1024,
  MAX_STREAM_BYTES: 64 * 1024 * 1024,
  MAX_TEXT_BYTES: 64 * 1024 * 1024,
  MAX_CHAIN_SECTORS: 262144,
  MAX_DIR_ENTRIES: 65536,
  MAX_TREE_DEPTH: 64,
  MAX_RECORDS: 2000000,
  MAX_STRINGS: 2000000,
  MAX_FUTURE_DEPTH: 32,
  MAX_PAGE_OBJECTS: 500000,
  MAX_COMPANION_LIBS: 32,
  MAX_COMPANION_LIB_BYTES: 32 * 1024 * 1024,
});

function finalizeNativeSch(sourceName, sheets, schParts, schNetPins, meta = null) {
  const res = buildVectorSchematicResult(sourceName, sheets, schParts, schNetPins);
  if (meta && typeof meta === 'object') {
    if (Array.isArray(meta.warnings) && meta.warnings.length) res.warnings = meta.warnings.slice();
    if (meta.notice) res.notice = String(meta.notice);
  }
  return res;
}

// Clip a 2D polygon [[x, y], ...] against a convex clip polygon [[x, y], ...]
function clipPolygonToConvex(subjectPts, clipPts) {
  if (!Array.isArray(subjectPts) || subjectPts.length < 3 || !Array.isArray(clipPts) || clipPts.length < 3) {
    return [];
  }
  const c = clipPts.slice();
  if (c.length > 3 && Math.hypot(c[0][0] - c[c.length - 1][0], c[0][1] - c[c.length - 1][1]) < 1e-4) {
    c.pop();
  }
  if (c.length < 3) return [];
  let area2 = 0;
  for (let i = 0; i < c.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length];
    area2 += p[0] * q[1] - q[0] * p[1];
  }
  if (Math.abs(area2) <= 1e-4) return [];
  const sign = area2 >= 0 ? 1 : -1;
  let out = subjectPts;
  for (let i = 0; i < c.length && out.length; i++) {
    const p = c[i], q = c[(i + 1) % c.length];
    const ex = q[0] - p[0], ey = q[1] - p[1];
    const next = [];
    const signedDist = (u) => sign * (ex * (u[1] - p[1]) - ey * (u[0] - p[0]));
    for (let j = 0; j < out.length; j++) {
      const u = out[j], v = out[(j + 1) % out.length];
      const d1 = signedDist(u), d2 = signedDist(v);
      if (d1 >= 0) next.push(u);
      if ((d1 >= 0) !== (d2 >= 0)) {
        const t = d1 / (d1 - d2);
        next.push([roundNum(u[0] + t * (v[0] - u[0])), roundNum(u[1] + t * (v[1] - u[1]))]);
      }
    }
    out = next;
  }
  return out;
}

// KiCad native Newstroke vector stroke font (Hershey coordinate encoding).
// Original author: Vladimir Uryvaev (http://vovanium.ru/sledy/newstroke/en).
// License: CC0 1.0 Universal (Public Domain Dedication).
//   https://creativecommons.org/publicdomain/zero/1.0/
// Subset: Basic Latin (U+0020..U+007E), Latin-1 Supplement (U+00A0..U+00FF),
// Greek (U+0391..U+03C9), and common EDA punctuation/arrows/math symbols.
// Verified against fontobene/fontobene-fonts newstroke.bene (CC0-1.0);
// no GPL wrapper code, no Source Han Sans CJK glyphs, and no proprietary
// Autodesk EAGLE or Cadence Allegro font data are included.
//
// Decoding matches KiCad common/font/stroke_font.cpp (STROKE_FONT_SCALE = 1/21,
// FONT_OFFSET = -8, ITALIC_TILT = 1/8), Y-flipped to xprobe Y-up coordinates.
const NEWSTROKE_SCALE = 1 / 21;
const NEWSTROKE_Y_OFFSET = -8;
const NEWSTROKE_ITALIC_TILT = 1 / 8;
const NEWSTROKE_INTER_CHAR = 0.2;
const NEWSTROKE_SPACE_ADV = 16 * NEWSTROKE_SCALE;

const NEWSTROKE_ASCII = Object.freeze([
  "JZ", "MWRYSZR[QZRYR[ RRSQGRFSGRSRF", "JZNFNJ RVFVJ", "H]LM[M RRDL_ RS_YD RYVJV",
  "H\\LZO[T[VZWYXWXUWSVRTQPPNOMNLLLJMHNGPFUFXG RRCR^", "F^J[ZF RMFOGPIOKMLKKJIKGMF RYZZXYVWUUVTXUZW[YZ", "E_[[Z[XZUWPQNNMKMINGPFQFSGTITJSLRMLQKRJTJWKYLZN[Q[SZTYWUXRXP", "MWSFQJ",
  "KYVcUbS_R]QZPUPQQLRISGUDVC", "KYNcObQ_R]SZTUTQSLRIQGODNC", "JZMIRKWI ROORKUO RRFRK", "E_JSZS RR[RK",
  "MWSZS[R]Q^", "E_JSZS", "MWRYSZR[QZRYR[", "G][EI`",
  "H\\QFSFUGVHWJXNXSWWVYUZS[Q[OZNYMWLSLNMJNHOGQF", "H\\X[L[ RR[RFPINKLL", "H\\LHMGOFTFVGWHXJXLWOK[X[", "H\\KFXFQNTNVOWPXRXWWYVZT[N[LZKY",
  "H\\VMV[ RQELTYT", "H\\WFMFLPMOONTNVOWPXRXWWYVZT[O[MZLY", "H\\VFRFPGOHMKLOLWMYNZP[T[VZWYXWXRWPVOTNPNNOMPLR", "H\\KFYFP[",
  "H\\PONNMMLKLJMHNGPFTFVGWHXJXKWMVNTOPONPMQLSLWMYNZP[T[VZWYXWXSWQVPTO", "H\\N[R[TZUYWVXRXJWHVGTFPFNGMHLJLOMQNRPSTSVRWQXO", "MWRYSZR[QZRYR[ RRNSORPQORNRP", "MWSZS[R]Q^ RRNSORPQORNRP",
  "E_ZMJSZY", "E_JPZP RZVJV", "E_JMZSJY", "I[QYRZQ[PZQYQ[ RMGOFTFVGWIWKVMUNSORPQRQS",
  "D_VQUPSOQOOPNQMSMUNWOXQYSYUXVW RVOVWWXXXZW[U[PYMVKRJNKKMIPHTIXK[N]R^V]Y[", "I[MUWU RK[RFY[", "G\\SPVQWRXTXWWYVZT[L[LFSFUGVHWJWLVNUOSPLP", "F[WYVZS[Q[NZLXKVJRJOKKLINGQFSFVGWH",
  "G\\L[LFQFTGVIWKXOXRWVVXTZQ[L[", "H[MPTP RW[M[MFWF", "HZTPMP RM[MFWF", "F[VGTFQFNGLIKKJOJRKVLXNZQ[S[VZWYWRSR",
  "G]L[LF RLPXP RX[XF", "MWR[RF", "JZUFUUTXRZO[M[", "G\\L[LF RX[OO RXFLR",
  "HYW[M[MF", "F^K[KFRUYFY[", "G]L[LFX[XF", "G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF",
  "G\\L[LFTFVGWHXJXMWOVPTQLQ", "G]Z]X\\VZSWQVOV RP[NZLXKTKMLINGPFTFVGXIYMYTXXVZT[P[", "G\\X[QQ RL[LFTFVGWHXJXMWOVPTQLQ", "H\\LZO[T[VZWYXWXUWSVRTQPPNOMNLLLJMHNGPFUFXG",
  "JZLFXF RR[RF", "G]LFLWMYNZP[T[VZWYXWXF", "I[KFR[YF", "F^IFN[RLV[[F",
  "H\\KFY[ RYFK[", "I[RQR[ RKFRQYF", "H\\KFYFK[Y[", "KYVbQbQDVD",
  "KYID[_", "KYNbSbSDND", "LXNHREVH", "JZJ]Z]",
  "NVPESH", "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR", "H[M[MF RMNOMSMUNVOWQWWVYUZS[O[MZ", "HZVZT[P[NZMYLWLQMONNPMTMVN",
  "I\\W[WF RWZU[Q[OZNYMWMQNOONQMUMWN", "I[VZT[P[NZMXMPNNPMTMVNWPWRMT", "MYOMWM RR[RISGUFWF", "I\\WMW^V`UaSbPbNa RWZU[Q[OZNYMWMQNOONQMUMWN",
  "H[M[MF RV[VPUNSMPMNNMO", "MWR[RM RRFQGRHSGRFRH", "MWRMR_QaObNb RRFQGRHSGRFRH", "IZN[NF RPSV[ RVMNU",
  "MXU[SZRXRF", "D`I[IM RIOJNLMOMQNRPR[ RRPSNUMXMZN[P[[", "I\\NMN[ RNOONQMTMVNWPW[", "H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[",
  "H[MMMb RMNOMSMUNVOWQWWVYUZS[O[MZ", "I\\WMWb RWZU[Q[OZNYMWMQNOONQMUMWN", "KXP[PM RPQQORNTMVM", "J[NZP[T[VZWXWWVUTTQTOSNQNPONQMTMVN",
  "MYOMWM RRFRXSZU[W[", "H[VMV[ RMMMXNZP[S[UZVY", "JZMMR[WM", "G]JMN[RQV[ZM",
  "IZL[WM RLMW[", "JZMMR[ RWMR[P`OaMb", "IZLMWML[W[", "KYVcUcSbR`RVQTOSQRRPRFSDUCVC",
  "H\\RbRD", "KYNcOcQbR`RVSTUSSRRPRFQDOCNC", "KZMSNRPQTSVRWQ",
]);

const NEWSTROKE_LATIN1 = Object.freeze([
  "JZ", "MWROQNRMSNRORM RRUSaRbQaRURb", "HZVZT[P[NZMYLWLQMONNPMTMVN RRJR^", "H[LMTM RL[W[ RO[OIPGRFUFWG",
  "H]LLOO RLYOV RVOYL RVVYY RVVTWQWOVNTNQOOQNTNVOWQWTVV", "F^JTZT RJMZM RRQR[ RKFRQYF", "MWRFRQ RRbRW", "I[N]P^S^U]V[UYOSNQNPONQM RVGTFQFOGNIOKUQVSVTUVSW",
  "LXNFOGNHMGNFNH RVFWGVHUGVFVH", "@dRCMDHGELDQEVH[M^R_W^\\[_V`Q_L\\GWDRC RVKTJPJNKLMKOKSLUNWPXTXVW", "KZOEQDSDUEVGVN RVMTNQNOMNKOIQHVH", "H\\RMLSRY RXWTSXO",
  "E_JQZQZV", "RR", "@dNXNJTJVKWMWOVQTRNR RRCMDHGELDQEVH[M^R_W^\\[_V`Q_L\\GWDRC RWXRR", "LXMGWG",
  "JZRFPGOIPKRLTKUITGRF", "E_JOZO RRWRG RZ[J[", "JZNAP@S@UAVCVEUGNNVN", "JZN@V@RESEUFVHVKUMSNPNNM",
  "NVTEQH", "H^MMMb RWXXZZ[ RMXNZP[T[VZWXWM", "F]VMV[ ROMOXNZL[ RZMMMKNJP", "JZRRQSRTSSRRRT",
  "MWR\\T]U_TaRbOb", "JZVNNN RNCPBR@RN", "KYQNOMNKNGOEQDSDUEVGVKUMSNQN", "H\\RMXSRY RLWPSLO",
  "G]KQYQ RVNNN RNCPBR@RN RUYUa RQSN]W]", "G]KQYQ RVNNN RNCPBR@RN RNTPSSSUTVVVXUZNaVa", "G]KQYQ RN@V@RESEUFVHVKUMSNPNNM RUYUa RQSN]W]", "I[SORNSMTNSOSM RWaUbPbNaM_M]N[OZQYRXSVSU",
  "I[MUWU RK[RFY[ RP>SA", "I[MUWU RK[RFY[ RT>QA", "I[MUWU RK[RFY[ RNAR>VA", "I[MUWU RK[RFY[ RMAN@P?TAV@W?",
  "I[MUWU RK[RFY[ RN?O@NAM@N?NA RV?W@VAU@V?VA", "I[MUWU RK[RFY[ RRFPEOCPAR@TAUCTERF", "F`JURU RRPYP RH[OF\\F RRFR[\\[", "F[WYVZS[Q[NZLXKVJRJOKKLINGQFSFVGWH RR\\T]U_TaRbOb",
  "H[MPTP RW[M[MFWF RP>SA", "H[MPTP RW[M[MFWF RT>QA", "H[MPTP RW[M[MFWF RNAR>VA", "H[MPTP RW[M[MFWF RN?O@NAM@N?NA RV?W@VAU@V?VA",
  "MWR[RF RP>SA", "MWR[RF RT>QA", "MWR[RF RNAR>VA", "MWR[RF RN?O@NAM@N?NA RV?W@VAU@V?VA",
  "G\\L[LFQFTGVIWKXOXRWVVXTZQ[L[ RIPQP", "G]L[LFX[XF RMAN@P?TAV@W?", "G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF RP>SA", "G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF RT>QA",
  "G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF RNAR>VA", "G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF RMAN@P?TAV@W?", "G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF RN?O@NAM@N?NA RV?W@VAU@V?VA", "E_LMXY RXMLY",
  "G]ZFJ[ RP[NZLXKTKMLINGPFTFVGXIYMYTXXVZT[P[", "G]LFLWMYNZP[T[VZWYXWXF RP>SA", "G]LFLWMYNZP[T[VZWYXWXF RT>QA", "G]LFLWMYNZP[T[VZWYXWXF RNAR>VA",
  "G]LFLWMYNZP[T[VZWYXWXF RN?O@NAM@N?NA RV?W@VAU@V?VA", "I[RQR[ RKFRQYF RT>QA", "G\\LFL[ RLKTKVLWMXOXRWTVUTVLV", "F]K[KJLHMGOFRFTGUHVJVMSMQNPPPQQSSTVTXUYWYXXZV[R[PZ",
  "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR RPESH", "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR RTEQH", "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR RNHREVH", "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR RMHNGPFTHVGWF",
  "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR RNFOGNHMGNFNH RVFWGVHUGVFVH", "I\\W[WPVNTMPMNN RWZU[P[NZMXMVNTPSUSWR RRHPGOEPCRBTCUETGRH", "D`INKMOMQNRP R[ZY[U[SZRXRPSNUMYM[N\\P\\RRSKSITHVHXIZK[O[QZRX", "HZVZT[P[NZMYLWLQMONNPMTMVN RR\\T]U_TaRbOb",
  "I[VZT[P[NZMXMPNNPMTMVNWPWRMT RPESH", "I[VZT[P[NZMXMPNNPMTMVNWPWRMT RTEQH", "I[VZT[P[NZMXMPNNPMTMVNWPWRMT RNHREVH", "I[VZT[P[NZMXMPNNPMTMVNWPWRMT RNFOGNHMGNFNH RVFWGVHUGVFVH",
  "MWR[RM RPESH", "MWR[RM RTEQH", "LXNHREVH RR[RM", "LXNFOGNHMGNFNH RVFWGVHUGVFVH RR[RM",
  "I\\SCQI RWNUMQMONNOMQMXNZP[T[VZWXWLVITGRFNE", "I\\NMN[ RNOONQMTMVNWPW[ RMHNGPFTHVGWF", "H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[ RPESH", "H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[ RTEQH",
  "H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[ RNHREVH", "H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[ RMHNGPFTHVGWF", "H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[ RNFOGNHMGNFNH RVFWGVHUGVFVH", "E_RLSMRNQMRLRN RRXSYRZQYRXRZ RZSJS",
  "H[XMK[ RP[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[", "H[VMV[ RMMMXNZP[S[UZVY RPESH", "H[VMV[ RMMMXNZP[S[UZVY RTEQH", "H[VMV[ RMMMXNZP[S[UZVY RNHREVH",
  "H[VMV[ RMMMXNZP[S[UZVY RNFOGNHMGNFNH RVFWGVHUGVFVH", "JZMMR[ RWMR[P`OaMb RTEQH", "H[MFMb RMNOMSMUNVOWQWWVYUZS[O[MZ", "JZMMR[ RWMR[P`OaMb RNFOGNHMGNFNH RVFWGVHUGVFVH",
]);

const NEWSTROKE_EXT = Object.freeze({
  913:"I[MUWU RK[RFY[", 914:"G\\SPVQWRXTXWWYVZT[L[LFSFUGVHWJWLVNUOSPLP", 915:"HZM[MFXF",
  916:"I[K[RFY[K[", 917:"H[MPTP RW[M[MFWF", 918:"H\\KFYFK[Y[",
  919:"G]L[LF RLPXP RX[XF", 920:"F^OPUP RPFTFVGXIYKZNZSYVXXVZT[P[NZLXKVJSJNKKLINGPF", 921:"MWR[RF",
  922:"G\\L[LF RX[OO RXFLR", 923:"I[K[RFY[", 924:"F^K[KFRUYFY[",
  925:"G]L[LFX[XF", 926:"H[L[W[ RLFWF RUPNP", 927:"G]PFTFVGXIYMYTXXVZT[P[NZLXKTKMLINGPF",
  928:"G]L[LFXFX[", 929:"G\\L[LFTFVGWHXJXMWOVPTQLQ", 931:"H[W[L[SPLFWF",
  932:"JZLFXF RR[RF", 933:"I[RQR[ RKFRQYF", 934:"G]R[RF RPITIWJYLZNZRYTWVTWPWMVKTJRJNKLMJPI",
  935:"H\\KFY[ RYFK[", 936:"G]R[RF RHFJGKIKNLQMROSUSWRXQYNYIZG\\F", 937:"F^J[O[OWMVKTJQJLKIMGPFTFWGYIZLZQYTWVUWU[Z[",
  938:"MWR[RF RN?O@NAM@N?NA RV?W@VAU@V?VA", 939:"I[RQR[ RKFRQYF RN?O@NAM@N?NA RV?W@VAU@V?VA", 940:"H]YMVWUYTZR[P[NZMYLVLRMONNPMRMTNUOVQWXXZZ[ RTEQH",
  941:"IZPTNUMWMXNZP[T[VZ RRTPTNSMQMPNNPMTMVN RTEQH", 942:"I\\NMN[ RNOONQMTMVNWPWb RTEQH", 943:"MXRMRXSZU[ RTEQH",
  944:"H[MMMXNZP[S[UZVYWWWPVNUM RNFOGNHMGNFNH RVFWGVHUGVFVH RT>QA", 945:"H]YMVWUYTZR[P[NZMYLVLRMONNPMRMTNUOVQWXXZZ[", 946:"H[SOUPVQWSWWVYUZS[P[NZMY RKbLaM_MINGPFSFUGVIVLUNSOQO",
  947:"JZRYRb RLMMMNNRYWM", 948:"H[SMPMNNMOLQLWMYNZP[S[UZVYWWWQVOUNSMPLNKMINGPFTFVG", 949:"IZPTNUMWMXNZP[T[VZ RRTPTNSMQMPNNPMTMVN",
  950:"HZMFWFPMNPMSMWNYOZQ[S[U\\V^V_UaSbRb", 951:"I\\NMN[ RNOONQMTMVNWPWb", 952:"H[LPWP RPFSFUGVHWKWVVYUZS[P[NZMYLVLKMHNGPF",
  953:"MXRMRXSZU[", 954:"IZNMN[ RPSV[ RVMNU", 955:"JZRMM[ RMFOFPGRMW[",
  956:"H^MMMb RWXXZZ[ RMXNZP[T[VZWXWM", 957:"J[MMR[WPWOVM", 958:"HZMFWF RQFOGNINLONQOUO RQOOPNQMSMWNYOZQ[S[U\\V^V_UaSbRb",
  959:"H[P[NZMYLWLQMONNPMSMUNVOWQWWVYUZS[P[", 960:"F]VMV[ ROMOXNZL[ RZMMMKNJP", 961:"H\\MbMQNOONQMTMVNWOXQXWWYVZT[Q[OZMX",
  962:"HZVNTMPMNNMOLQLWMYNZP[S[U\\V^V_UaSb", 963:"H\\YMPMNNMOLQLWMYNZP[S[UZVYWWWQVOUNSM", 964:"H\\LPMNOMXM RRMRXSZU[",
  965:"H[MMMXNZP[S[UZVYWWWPVNUM", 966:"G]MMLNKPKVLXNZP[T[VZXXYVYPXNVMUMSNRPRb", 967:"IZWMLb RLMNNOPT_UaWb",
  968:"G]RMRb RKMKVLXNZP[T[VZXXYVYM", 969:"G]RTRX RMMLNKPKXLZN[O[QZRXSZU[V[XZYXYPXNWM", 8211:"LXVTNT",
  8212:"F^IT[T", 8216:"MWQGQFRDSC", 8217:"MWSFSGRIQJ",
  8220:"JZUGUFVDWC RMGMFNDOC", 8221:"JZOFOGNIMJ RWFWGVIUJ", 8226:"E_PQPU RPQRPTQUSTURVPUOSPQ RPRRPTR RPTRVTT RQUQQ RRPRV RSUSQ RTQTU",
  8230:"MkRYSZR[QZRYR[ R\\Y]Z\\[[Z\\Y\\[ RfYgZf[eZfYf[", 8364:"F[HSQS RHNTN RWYVZS[Q[NZLXKVJRJOKKLINGQFSFVGWH", 8592:"E_ZSJS RNWJSNO",
  8593:"E_NORKVO RR[RK", 8594:"E_JSZS RVWZSVO", 8595:"E_VWR[NW RRKR[",
  8596:"E_JSZS RVWZSVO RNOJSNW", 8709:"C`G[\\F ROFTFXHZJ\\N\\SZWXYT[O[KYIWGSGNIJKHOF", 8722:"E_JSZS",
  8734:"E_TQVPXQYSXUVVTUPQNPLQKSLUNVPUTQ", 8730:"IbMTQSS[bB", 8776:"E_JPKONNQOSQVRYQZP RJVKUNTQUSWVXYWZV",
  8800:"E_JPZP RTMPY RZVJV", 8804:"E_ZVJPZJ RZZJZ", 8805:"E_JVZPJJ RJZZZ",
});

const _NEWSTROKE_GLYPH_CACHE = new Map();
function _decodeNewstrokeEntry(rawStr) {
  if (!rawStr || rawStr.length < 2) return null;
  const startX = (rawStr.charCodeAt(0) - 82) * NEWSTROKE_SCALE;
  const endX = (rawStr.charCodeAt(1) - 82) * NEWSTROKE_SCALE;
  const adv = Math.max(0, endX - startX);
  const segs = [];
  let hasPrev = false;
  let px = 0, py = 0;
  for (let i = 2; i + 1 < rawStr.length; i += 2) {
    const c0 = rawStr.charCodeAt(i);
    const c1 = rawStr.charCodeAt(i + 1);
    if (c0 === 32 && c1 === 82) {
      // " R" = pen up
      hasPrev = false;
      continue;
    }
    const nx = (c0 - 82) * NEWSTROKE_SCALE - startX;
    const ny = -(c1 - 82 + NEWSTROKE_Y_OFFSET) * NEWSTROKE_SCALE;
    if (hasPrev) segs.push([px, py, nx, ny]);
    px = nx;
    py = ny;
    hasPrev = true;
  }
  return { adv, segs };
}

function _getNewstrokeGlyph(ch) {
  if (_NEWSTROKE_GLYPH_CACHE.has(ch)) return _NEWSTROKE_GLYPH_CACHE.get(ch);
  let cp = ch.codePointAt(0);
  if (cp === 0x2126) cp = 0x03A9; // OHM SIGN -> GREEK CAPITAL LETTER OMEGA
  if (cp === 0x00A0) cp = 0x0020; // NBSP -> SPACE
  let rawStr = null;
  if (cp >= 0x20 && cp <= 0x7E) rawStr = NEWSTROKE_ASCII[cp - 0x20];
  else if (cp >= 0xA0 && cp <= 0xFF) rawStr = NEWSTROKE_LATIN1[cp - 0xA0];
  else if (Object.prototype.hasOwnProperty.call(NEWSTROKE_EXT, cp)) rawStr = NEWSTROKE_EXT[cp];
  else rawStr = NEWSTROKE_ASCII[0x3F - 0x20]; // "?" fallback (matches KiCad stroke_font.cpp)
  const out = _decodeNewstrokeEntry(rawStr);
  _NEWSTROKE_GLYPH_CACHE.set(ch, out);
  return out;
}

function renderStrokeTextSegments(text, x, y, opts = {}) {
  const raw = String(text ?? '');
  if (!raw) return [];
  const sx = Math.max(0.05, Number(opts.sizeX ?? opts.size ?? 1.2));
  const sy = Math.max(0.05, Number(opts.sizeY ?? opts.size ?? sx));
  const thick = Math.max(0.02, Number(opts.thickness ?? Math.min(sx, sy) * 0.125));
  const angleRad = ((Number(opts.angleDeg) || 0) * Math.PI) / 180;
  const mirror = Boolean(opts.mirror);
  const italic = Boolean(opts.italic);
  const hAlign = opts.hAlign || 'center'; // 'left' | 'center' | 'right'
  const vAlign = opts.vAlign || 'center'; // 'top' | 'center' | 'bottom'
  const netIdx = opts.netIdx != null ? opts.netIdx : -1;

  const lines = raw.split(/\r?\n/);
  const capH = sy * (20 / 21);
  // KiCad default interline factor (~1.60 * sizeY)
  const lineH = sy * (Number(opts.lineSpacing) || 1.60);
  const totalH = (lines.length - 1) * lineH + capH;
  const yStart = vAlign === 'top' ? -capH : vAlign === 'bottom' ? (lines.length - 1) * lineH : totalH * 0.5 - capH;
  const cos = Math.cos(angleRad), sin = Math.sin(angleRad);
  const segs = [];

  for (let li = 0; li < lines.length; li++) {
    const line = lines[li];
    const glyphs = [];
    let lineW = 0;
    let charCount = 0;
    let lastWasDrawable = false;
    for (const ch of line) {
      if (ch === '\t') {
        const nextCol = (Math.floor(charCount / 4) + 1) * 4;
        lineW = Math.max(lineW, nextCol * sx);
        charCount = nextCol;
        lastWasDrawable = false;
        continue;
      }
      if (ch === ' ' || ch === '\u00A0') {
        lineW += NEWSTROKE_SPACE_ADV * sx;
        charCount++;
        lastWasDrawable = false;
        continue;
      }
      const g = _getNewstrokeGlyph(ch);
      if (!g) {
        charCount++;
        lastWasDrawable = false;
        continue;
      }
      glyphs.push({ g, xOff: lineW });
      lineW += g.adv * sx;
      charCount++;
      lastWasDrawable = g.segs.length > 0;
    }
    if (lastWasDrawable && lineW > NEWSTROKE_INTER_CHAR * sx) {
      lineW -= NEWSTROKE_INTER_CHAR * sx;
    }
    const xStart = hAlign === 'left' ? 0 : hAlign === 'right' ? -lineW : -lineW * 0.5;
    const lyOff = yStart - li * lineH;
    for (let ci = 0; ci < glyphs.length; ci++) {
      const item = glyphs[ci];
      const lxOff = xStart + item.xOff;
      const gSegs = item.g.segs;
      for (let si = 0; si < gSegs.length; si++) {
        const s = gSegs[si];
        let ox1 = s[0] * sx, oy1 = s[1] * sy;
        let ox2 = s[2] * sx, oy2 = s[3] * sy;
        if (italic) {
          ox1 += oy1 * NEWSTROKE_ITALIC_TILT;
          ox2 += oy2 * NEWSTROKE_ITALIC_TILT;
        }
        let lx1 = lxOff + ox1, ly1 = lyOff + oy1;
        let lx2 = lxOff + ox2, ly2 = lyOff + oy2;
        if (mirror) { lx1 = -lx1; lx2 = -lx2; }
        const wx1 = roundNum(x + lx1 * cos - ly1 * sin);
        const wy1 = roundNum(y + lx1 * sin + ly1 * cos);
        const wx2 = roundNum(x + lx2 * cos - ly2 * sin);
        const wy2 = roundNum(y + lx2 * sin + ly2 * cos);
        segs.push([wx1, wy1, wx2, wy2, roundNum(thick), netIdx]);
      }
    }
  }
  return segs;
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

  if (Array.isArray(miscLayers.extraLayers)) {
    for (const e of miscLayers.extraLayers) {
      if (e && (e.pads?.length || e.lines?.length || e.arcs?.length || e.polys?.length)) {
        layersOut.push({
          name: e.name,
          label: e.label || e.name,
          type: e.type || 'DOCUMENT',
          group: e.group || 'document',
          side: e.side || 'both',
          color: e.color || '#94A3B8',
          start_layer: e.start_layer || '',
          end_layer: e.end_layer || '',
          pads: e.pads || [],
          lines: e.lines || [],
          arcs: e.arcs || [],
          polys: e.polys || [],
        });
      }
    }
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
  if (stepName === 'eagle_board' && profileContours.length === 1 && profileContours[0].pts?.length >= 3) {
    const c = profileContours[0].pts.slice();
    if (c.length > 3 && Math.hypot(c[0][0] - c[c.length - 1][0], c[0][1] - c[c.length - 1][1]) < 1e-4) c.pop();
    let a0 = 0;
    let ok = true;
    for (let i = 0; i < c.length; i++) {
      const p = c[i], q = c[(i + 1) % c.length];
      a0 += p[0] * q[1] - q[0] * p[1];
    }
    const s = a0 >= 0 ? 1 : -1;
    ok = Math.abs(a0) > 1e-4;
    for (let i = 0; ok && i < c.length; i++) {
      const p = c[i], q = c[(i + 1) % c.length], r = c[(i + 2) % c.length];
      if (s * ((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])) < -1e-3) ok = false;
    }
    if (ok) {
      for (const l of layersOut) {
        if (l.group === 'copper' && l.polys?.length) {
          l.polys = l.polys
            .map((po) => ({
              n: po.n,
              c: po.c.map((ct) => ({ i: ct.i, pts: clipPolygonToConvex(ct.pts, c) })).filter((ct) => ct.pts.length >= 3),
            }))
            .filter((po) => po.c.length);
        }
      }
    }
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

function mergeSchematicPartsAndNets(mergedParts, netPinSets, schParts, schNetPins) {
  for (const [ref, part] of Object.entries(schParts || {})) {
    if (isUnsafeKey(ref)) continue;
    if (!Object.prototype.hasOwnProperty.call(mergedParts, ref)) {
      mergedParts[ref] = { ...part, edif_pins: [...(part.edif_pins || [])] };
    } else {
      const ex = mergedParts[ref];
      const seen = new Set(ex.edif_pins.map((ep) => `${ep.pin}\0${ep.net}`));
      for (const ep of part.edif_pins || []) {
        const k = `${ep.pin}\0${ep.net}`;
        if (!seen.has(k)) { seen.add(k); ex.edif_pins.push(ep); }
      }
    }
  }
  for (const [net, pinList] of Object.entries(schNetPins || {})) {
    if (!net || isUnsafeKey(net)) continue;
    if (!netPinSets.has(net)) netPinSets.set(net, new Set());
    const s = netPinSets.get(net);
    for (const p of pinList || []) s.add(p);
  }
}

function finalizeMergedNetPins(netPinSets) {
  const out = Object.create(null);
  for (const [net, set] of netPinSets.entries()) out[net] = Array.from(set).sort();
  return out;
}

function parseSvgPathToPolygons(pathStr, scale = 1, flipY = true) {
  const toks = String(pathStr || '').match(/[MmLlHhVvAaCcQqZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/g);
  if (!toks || !toks.length) return [];
  const polys = [];
  let cur = [], cx = 0, cy = 0, sx = 0, sy = 0, cmd = '', i = 0, ops = 0;
  const isC = (t) => /^[MmLlHhVvAaCcQqZz]$/.test(t);
  const num = () => (i < toks.length && !isC(toks[i]) ? parseFloat(toks[i++]) : NaN);
  const push = (x, y) => {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return;
    const px = roundNum(x * scale), py = roundNum((flipY ? -y : y) * scale);
    if (!cur.length || cur[cur.length - 1][0] !== px || cur[cur.length - 1][1] !== py) cur.push([px, py]);
  };
  const flush = () => { if (cur.length >= 3) polys.push(cur); cur = []; };
  const sampleArc = (x1, y1, rxIn, ryIn, phiDeg, la, sw, x2, y2) => {
    let rx = Math.abs(rxIn), ry = Math.abs(ryIn);
    if (rx < 1e-6 || ry < 1e-6 || (Math.abs(x1 - x2) < 1e-6 && Math.abs(y1 - y2) < 1e-6)) { push(x2, y2); return; }
    const phi = (phiDeg * Math.PI) / 180, cp = Math.cos(phi), sp = Math.sin(phi);
    const dx2 = (x1 - x2) * 0.5, dy2 = (y1 - y2) * 0.5;
    const x1p = cp * dx2 + sp * dy2, y1p = -sp * dx2 + cp * dy2;
    const lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry);
    if (lam > 1) { const s = Math.sqrt(lam); rx *= s; ry *= s; }
    const rx2 = rx * rx, ry2 = ry * ry, den = rx2 * y1p * y1p + ry2 * x1p * x1p;
    const coef = (la === sw ? -1 : 1) * Math.sqrt(den > 1e-12 ? Math.max(0, rx2 * ry2 - den) / den : 0);
    const cxp = (coef * rx * y1p) / ry, cyp = (-coef * ry * x1p) / rx;
    const acx = cp * cxp - sp * cyp + (x1 + x2) * 0.5, acy = sp * cxp + cp * cyp + (y1 + y2) * 0.5;
    const ang = (ux, uy, vx, vy) => {
      const len = Math.hypot(ux, uy) * Math.hypot(vx, vy);
      return (ux * vy - uy * vx < 0 ? -1 : 1) * Math.acos(Math.max(-1, Math.min(1, len > 1e-12 ? (ux * vx + uy * vy) / len : 1)));
    };
    const ux1 = (x1p - cxp) / rx, uy1 = (y1p - cyp) / ry;
    const t1 = ang(1, 0, ux1, uy1);
    let dt = ang(ux1, uy1, (-x1p - cxp) / rx, (-y1p - cyp) / ry);
    if (!sw && dt > 0) dt -= 2 * Math.PI; else if (sw && dt < 0) dt += 2 * Math.PI;
    const steps = Math.max(4, Math.ceil((Math.abs(dt) * 180) / Math.PI / 15));
    for (let k = 1; k <= steps; k++) {
      const a = t1 + dt * (k / steps), ux = rx * Math.cos(a), uy = ry * Math.sin(a);
      push(acx + cp * ux - sp * uy, acy + sp * ux + cp * uy);
    }
  };
  while (i < toks.length && ops++ < 50000) {
    if (isC(toks[i])) cmd = toks[i++]; else if (!cmd) { i++; continue; }
    const rel = cmd === cmd.toLowerCase(), C = cmd.toUpperCase();
    if (C === 'M') {
      const x = num(), y = num(); if (!Number.isFinite(x) || !Number.isFinite(y)) break;
      flush(); cx = rel ? cx + x : x; cy = rel ? cy + y : y; sx = cx; sy = cy; push(cx, cy); cmd = rel ? 'l' : 'L';
    } else if (C === 'L') {
      const x = num(), y = num(); if (!Number.isFinite(x) || !Number.isFinite(y)) break;
      cx = rel ? cx + x : x; cy = rel ? cy + y : y; push(cx, cy);
    } else if (C === 'H') {
      const x = num(); if (!Number.isFinite(x)) break; cx = rel ? cx + x : x; push(cx, cy);
    } else if (C === 'V') {
      const y = num(); if (!Number.isFinite(y)) break; cy = rel ? cy + y : y; push(cx, cy);
    } else if (C === 'A') {
      const rx = num(), ry = num(), rot = num(), la = num(), sw = num(), x = num(), y = num();
      if (!Number.isFinite(x) || !Number.isFinite(y)) break;
      const nx = rel ? cx + x : x, ny = rel ? cy + y : y;
      sampleArc(cx, cy, rx, ry, rot || 0, Boolean(la), Boolean(sw), nx, ny); cx = nx; cy = ny;
    } else if (C === 'C') {
      const x1 = num(), y1 = num(), x2 = num(), y2 = num(), x = num(), y = num();
      if (!Number.isFinite(x) || !Number.isFinite(y)) break;
      const c1x = rel ? cx + x1 : x1, c1y = rel ? cy + y1 : y1, c2x = rel ? cx + x2 : x2, c2y = rel ? cy + y2 : y2;
      const nx = rel ? cx + x : x, ny = rel ? cy + y : y;
      for (let k = 1; k <= 6; k++) {
        const t = k / 6, m = 1 - t;
        push(m * m * m * cx + 3 * m * m * t * c1x + 3 * m * t * t * c2x + t * t * t * nx, m * m * m * cy + 3 * m * m * t * c1y + 3 * m * t * t * c2y + t * t * t * ny);
      }
      cx = nx; cy = ny;
    } else if (C === 'Q') {
      const x1 = num(), y1 = num(), x = num(), y = num();
      if (!Number.isFinite(x) || !Number.isFinite(y)) break;
      const c1x = rel ? cx + x1 : x1, c1y = rel ? cy + y1 : y1, nx = rel ? cx + x : x, ny = rel ? cy + y : y;
      for (let k = 1; k <= 4; k++) {
        const t = k / 4, m = 1 - t;
        push(m * m * cx + 2 * m * t * c1x + t * t * nx, m * m * cy + 2 * m * t * c1y + t * t * ny);
      }
      cx = nx; cy = ny;
    } else if (C === 'Z') { cx = sx; cy = sy; flush(); cmd = ''; } else break;
  }
  flush();
  return polys;
}

function emitNativeVia(getCopperBucket, drillPads, vx, vy, diam, drill, netIdx, targetLayers, allCopperLayers = null) {
  const x = roundNum(vx), y = roundNum(vy), d = roundNum(Math.abs(diam)), dr = roundNum(Math.abs(drill));
  const layerSet = new Set();
  for (const tl of targetLayers || []) if (tl !== null && tl !== undefined && String(tl) !== '') layerSet.add(tl);
  if (allCopperLayers) for (const cl of allCopperLayers) if (cl !== null && cl !== undefined && String(cl) !== '') layerSet.add(cl);
  for (const lyr of layerSet) getCopperBucket(lyr).pads.push([x, y, 0, d, d, 0, netIdx, 1]);
  if (dr > 0) drillPads.push([x, y, 0, dr, dr, 0, netIdx, 1]);
}

// 2D Schematic Electrical Connectivity Solver (Union-Find over endpoints + wire-to-wire T-junctions + explicit junctions)
function solveSchematicConnectivity(wireSegs, labels, pins, tol = 0.15, junctions = []) {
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

  // Connect labels, pins, explicit junctions, and other wire endpoints landing on the interior of a wire segment (T-junctions)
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
            if (pointOnSeg(pt.x, pt.y, w.x1, w.y1, w.x2, w.y2)) {
              union(wId, pt.nodeId);
            }
          }
        }
      }
    } else {
      for (let k = 0; k < points.length; k++) {
        const pt = points[k];
        if (find(pt.nodeId) === find(wId)) continue;
        if (pointOnSeg(pt.x, pt.y, w.x1, w.y1, w.x2, w.y2)) {
          union(wId, pt.nodeId);
        }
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

if (__ncHost && typeof __ncHost === 'object') {
  __ncHost.renderStrokeTextSegments = renderStrokeTextSegments;
}

// Native CAD parser implementations live in source/vendor/native_cad/*.js
// and are lazily loaded from ./vendor/native_cad.js via loadNativeCadModule().
