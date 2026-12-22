"""Regression tests for concurrent ZIP decompression and indexed ODB++ path lookup in processor.js."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _build_odb_entries(prefix: str = "", *, mixed_case: bool = False, include_symbols: bool = True) -> list[tuple[str, str]]:
    """Return ordered (path, content) pairs for a synthetic ODB++ board."""
    p = f"{prefix.rstrip('/')}/" if prefix else ""
    matrix_txt = """
STEP {
    COL=1
    NAME=pcb
}
LAYER {
    ROW=1
    CONTEXT=BOARD
    TYPE=SILK_SCREEN
    NAME=top_silk
}
LAYER {
    ROW=2
    CONTEXT=BOARD
    TYPE=SOLDER_MASK
    NAME=top_mask
}
LAYER {
    ROW=3
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=top_cu
}
LAYER {
    ROW=4
    CONTEXT=BOARD
    TYPE=POWER_GROUND
    NAME=gnd_cu
}
LAYER {
    ROW=5
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=bot_cu
}
LAYER {
    ROW=6
    CONTEXT=BOARD
    TYPE=DRILL
    NAME=drill_pth
    START_NAME=top_cu
    END_NAME=bot_cu
}
LAYER {
    ROW=7
    CONTEXT=BOARD
    TYPE=DOCUMENT
    NAME=fab_notes
}
LAYER {
    ROW=8
    CONTEXT=BOARD
    TYPE=DIELECTRIC
    NAME=core1
}
""".strip() + "\n"

    profile_txt = """U MM
S P 0
OB 0 0 I
OS 50 0
OS 50 30
OS 0 30
OS 0 0
OE
SE
"""

    entries: list[tuple[str, str]] = [
        (f"{p}{'MATRIX/Matrix' if mixed_case else 'matrix/matrix'}", matrix_txt),
        (f"{p}{'steps/pcb/PROFILE' if mixed_case else 'steps/pcb/profile'}", profile_txt),
    ]

    if include_symbols:
        def _sym_surface(w_mm: float, h_mm: float) -> str:
            hw, hh = w_mm / 2.0, h_mm / 2.0
            return (
                "U MM\n"
                "S P 0\n"
                f"OB {-hw:.3f} {-hh:.3f} I\n"
                f"OS {hw:.3f} {-hh:.3f}\n"
                f"OS {hw:.3f} {hh:.3f}\n"
                f"OS {-hw:.3f} {hh:.3f}\n"
                f"OS {-hw:.3f} {-hh:.3f}\n"
                "OE\nSE\n"
            )

        # 12 distinct custom symbols + 1 duplicate symbol name (last write must win)
        for i in range(12):
            entries.append((
                f"{p}symbols/custom_sym_{i}/features",
                _sym_surface(1.0 + i * 0.1, 0.8),
            ))
        # Duplicate symbol name in a second location: later entry in memberNames must win (width 3.5 mm)
        entries.append((
            f"{p}alt/symbols/custom_sym_0/features",
            _sym_surface(3.5, 1.2),
        ))

    def _layer_features(y_offset: float, use_custom: bool = False) -> str:
        sym = "custom_sym_0" if (use_custom and include_symbols) else "r20"
        return (
            "U MM\n"
            f"$0 {sym}\n"
            "$1 r10\n"
            f"P 5.0 {y_offset:.2f} 0 P 0 0\n"
            f"L 5.0 {y_offset:.2f} 45.0 {y_offset:.2f} 1 P 0\n"
        )

    entries.extend([
        (f"{p}steps/pcb/layers/{'TOP_SILK' if mixed_case else 'top_silk'}/features", _layer_features(2.0)),
        (f"{p}steps/pcb/layers/top_mask/features", _layer_features(4.0)),
        (f"{p}steps/pcb/layers/top_cu/features", _layer_features(6.0, use_custom=True)),
        (f"{p}steps/pcb/layers/gnd_cu/features", _layer_features(8.0)),
        (f"{p}steps/pcb/layers/bot_cu/features", _layer_features(10.0)),
        (f"{p}steps/pcb/layers/drill_pth/features", "U MM\n$0 r12\nP 10.0 10.0 0 P 0 0\n"),
        (f"{p}steps/pcb/layers/fab_notes/features", _layer_features(14.0)),
    ])
    return entries


def _make_zip_bytes(entries: list[tuple[str, bytes | str]], *, compress: int = zipfile.ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=compress) as zf:
        for name, data in entries:
            raw = data.encode("utf-8") if isinstance(data, str) else data
            zf.writestr(name, raw)
    return buf.getvalue()


def _make_tar_bytes(entries: list[tuple[str, str]]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name, text in entries:
            raw = text.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            tf.addfile(info, io.BytesIO(raw))
    return buf.getvalue()


def _build_gerber_entries() -> list[tuple[str, str]]:
    """Return ordered (path, content) pairs for a synthetic Gerber ZIP."""
    def _gerber(y_mm: int, idx: int) -> str:
        y = y_mm * 10000
        return (
            f"G04 Layer {idx}*\n"
            "%FSLAX24Y24*%\n"
            "%MOMM*%\n"
            "%ADD10C,0.5000*%\n"
            "D10*\n"
            f"X10000Y{y}D03*\n"
            f"X10000Y{y}D02*\n"
            f"X40000Y{y}D01*\n"
            "M02*\n"
        )

    excellon = "M48\nMETRIC,TZ\nT1C0.30\n%\nT1\nX10.0Y10.0\nM30\n"
    pnp = "Designator,Mid X,Mid Y,Layer,Rotation,Footprint,Comment\nR1,10.0mm,10.0mm,Top,0,0603,10k\n"
    entries: list[tuple[str, str]] = [
        ("__MACOSX/board/._top.gtl", "ignored macosx resource fork"),
        ("board/.DS_Store", "ignored dotfile"),
        ("board/top.gtl", _gerber(5, 0)),
        ("board/bottom.gbl", _gerber(10, 1)),
        ("board/top_mask.gts", _gerber(15, 2)),
        ("board/bottom_mask.gbs", _gerber(20, 3)),
        ("board/top_silk.gto", _gerber(25, 4)),
        ("board/bottom_silk.gbo", _gerber(30, 5)),
        ("board/outline.gko", _gerber(35, 6)),
        ("board/inner1.g1", _gerber(40, 7)),
        ("board/inner2.g2", _gerber(45, 8)),
        ("board/inner3.g3", _gerber(50, 9)),
        ("board/drill.drl", excellon),
        ("board/pnp.csv", pnp),
    ]
    return entries


@unittest.skipUnless(shutil.which("node"), "Node.js is required to execute processor.js tests")
class ProcessorZipConcurrencyTests(unittest.TestCase):
    def _run_node(self, script: str, payload: dict) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            payload_path = Path(tmp) / "payload.json"
            payload_path.write_text(json.dumps(payload), encoding="utf-8")
            proc = subprocess.run(
                ["node", "-e", script, str(PROCESSOR_JS), str(payload_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                self.fail(f"Node script failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
            return json.loads(proc.stdout)

    def test_odb_zip_parity_prefixed_mixed_case_and_bounded_concurrency(self) -> None:
        unprefixed_entries = _build_odb_entries("", mixed_case=False, include_symbols=True)
        prefixed_entries = _build_odb_entries("acme_rev2/board_odb", mixed_case=True, include_symbols=True)
        no_sym_entries = _build_odb_entries("root_only", mixed_case=False, include_symbols=False)

        payload = {
            "tarHex": _make_tar_bytes(unprefixed_entries).hex(),
            "zipUnprefixedHex": _make_zip_bytes(unprefixed_entries).hex(),
            "zipPrefixedHex": _make_zip_bytes(prefixed_entries).hex(),
            "zipNoSymHex": _make_zip_bytes(no_sym_entries).hex(),
            "tarNoSymHex": _make_tar_bytes(no_sym_entries).hex(),
        }

        script = r"""
const fs = require('fs');
const procPath = process.argv[1];
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

// Wrap DecompressionStream to measure peak concurrent active streams
let inFlight = 0;
let maxInFlight = 0;
let totalStreams = 0;
const OrigDS = globalThis.DecompressionStream;
globalThis.DecompressionStream = class TrackedDecompressionStream extends OrigDS {
  constructor(format) {
    super(format);
    totalStreams++;
    inFlight++;
    if (inFlight > maxInFlight) maxInFlight = inFlight;
    const origGetReader = this.readable.getReader.bind(this.readable);
    this.readable.getReader = () => {
      const reader = origGetReader();
      let decremented = false;
      const doneOnce = () => {
        if (!decremented) {
          decremented = true;
          inFlight--;
        }
      };
      const origRead = reader.read.bind(reader);
      reader.read = async () => {
        try {
          const res = await origRead();
          if (res.done) doneOnce();
          return res;
        } catch (err) {
          doneOnce();
          throw err;
        }
      };
      const origCancel = reader.cancel.bind(reader);
      reader.cancel = async (...args) => {
        doneOnce();
        return origCancel(...args);
      };
      return reader;
    };
  }
};

require(procPath);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;

function makeFile(name, hex) {
  const buf = Buffer.from(hex, 'hex');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    arrayBuffer: async () => ab,
    text: async () => new TextDecoder('utf-8').decode(ab),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  };
}

(async () => {
  const tarRes = await parseFabricationFile(makeFile('board.tar', payload.tarHex));
  inFlight = 0; maxInFlight = 0; totalStreams = 0;
  const zipUnprefRes = await parseFabricationFile(makeFile('board.zip', payload.zipUnprefixedHex));
  const unprefStats = { maxInFlight, totalStreams };

  inFlight = 0; maxInFlight = 0; totalStreams = 0;
  const zipPrefRes = await parseFabricationFile(makeFile('board_prefixed.zip', payload.zipPrefixedHex));
  const prefStats = { maxInFlight, totalStreams };

  const tarNoSymRes = await parseFabricationFile(makeFile('nosym.tar', payload.tarNoSymHex));
  const zipNoSymRes = await parseFabricationFile(makeFile('nosym.zip', payload.zipNoSymHex));

  // Normalize source filename before comparing parsed outputs across archives
  const norm = (r) => ({ ...r, pcb: { ...r.pcb, source: 'normalized' } });

  // Verify duplicate custom_sym_0 last-write-wins (3.5 mm width overrides initial 1.0 mm).
  // Custom symbols with S surfaces now emit exact polygons in polys instead of bbox rects in pads.
  const topCu = zipUnprefRes.pcb.layers.find((l) => l.name === 'top_cu');
  let padWidth = null;
  if (topCu && topCu.polys.length && topCu.polys[0].c.length) {
    const xs = topCu.polys[0].c[0].pts.map((p) => p[0]);
    padWidth = Math.max(...xs) - Math.min(...xs);
  } else if (topCu && topCu.pads.length) {
    padWidth = topCu.pads[0][3];
  }

  console.log(JSON.stringify({
    tarMatchesUnpref: JSON.stringify(norm(tarRes)) === JSON.stringify(norm(zipUnprefRes)),
    tarMatchesPref: JSON.stringify(norm(tarRes)) === JSON.stringify(norm(zipPrefRes)),
    noSymParity: JSON.stringify(norm(tarNoSymRes)) === JSON.stringify(norm(zipNoSymRes)),
    layerNames: zipUnprefRes.pcb.layers.map((l) => l.name),
    padWidth,
    unprefStats,
    prefStats,
  }));
})();
"""
        res = self._run_node(script, payload)
        self.assertTrue(res["tarMatchesUnpref"], "Deflated ODB++ ZIP output must match uncompressed TAR output")
        self.assertTrue(res["tarMatchesPref"], "Multi-segment root-prefixed & mixed-case ODB++ ZIP must match TAR output")
        self.assertTrue(res["noSymParity"], "Zero-symbol ODB++ ZIP must match TAR output")
        self.assertEqual(
            res["layerNames"],
            ["top_silk", "top_mask", "top_cu", "gnd_cu", "bot_cu", "drill_pth", "fab_notes"],
        )
        # Duplicate custom_sym_0 last-write-wins (3.5 mm width overrides initial 1.0 mm)
        self.assertAlmostEqual(res["padWidth"], 3.5, places=3)
        self.assertLessEqual(res["unprefStats"]["maxInFlight"], 8)
        self.assertGreater(res["unprefStats"]["maxInFlight"], 1)
        self.assertLessEqual(res["prefStats"]["maxInFlight"], 8)
        self.assertGreater(res["prefStats"]["maxInFlight"], 1)

    def test_gerber_zip_parity_and_bounded_concurrency(self) -> None:
        gerber_entries = _build_gerber_entries()
        zip_bytes = _make_zip_bytes(gerber_entries)
        # Sequential reference via isGerberSet excludes __MACOSX and dotfiles
        seq_files = [
            {"name": k.split("/")[-1], "text": v}
            for k, v in gerber_entries
            if "__MACOSX" not in k and not k.split("/")[-1].startswith(".")
        ]

        payload = {
            "zipHex": zip_bytes.hex(),
            "seqFiles": seq_files,
        }

        script = r"""
const fs = require('fs');
const procPath = process.argv[1];
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

let inFlight = 0;
let maxInFlight = 0;
const OrigDS = globalThis.DecompressionStream;
globalThis.DecompressionStream = class TrackedDecompressionStream extends OrigDS {
  constructor(format) {
    super(format);
    inFlight++;
    if (inFlight > maxInFlight) maxInFlight = inFlight;
    const origGetReader = this.readable.getReader.bind(this.readable);
    this.readable.getReader = () => {
      const reader = origGetReader();
      let decremented = false;
      const doneOnce = () => { if (!decremented) { decremented = true; inFlight--; } };
      const origRead = reader.read.bind(reader);
      reader.read = async () => {
        try {
          const res = await origRead();
          if (res.done) doneOnce();
          return res;
        } catch (err) {
          doneOnce();
          throw err;
        }
      };
      return reader;
    };
  }
};

require(procPath);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;

(async () => {
  const buf = Buffer.from(payload.zipHex, 'hex');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const zipRes = await parseFabricationFile({
    name: 'gerbers.zip',
    arrayBuffer: async () => ab,
    text: async () => new TextDecoder('latin1').decode(ab),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  });

  const setRes = await parseFabricationFile({
    name: 'gerbers',
    isGerberSet: true,
    files: payload.seqFiles.map((f) => ({
      name: f.name,
      text: async () => f.text,
      arrayBuffer: async () => new TextEncoder().encode(f.text).buffer,
    })),
  });

  const norm = (r) => ({ ...r, pcb: { ...r.pcb, source: 'normalized' } });
  console.log(JSON.stringify({
    parity: JSON.stringify(norm(zipRes)) === JSON.stringify(norm(setRes)),
    layerCount: zipRes.pcb.layers.length,
    compCount: zipRes.pcb.components.length,
    maxInFlight,
  }));
})();
"""
        res = self._run_node(script, payload)
        self.assertTrue(res["parity"], "Deflated Gerber ZIP output must exactly match sequential Gerber set output")
        self.assertEqual(res["layerCount"], 11)
        self.assertEqual(res["compCount"], 1)
        self.assertLessEqual(res["maxInFlight"], 8)
        self.assertGreater(res["maxInFlight"], 1)

    def test_error_propagation_on_corrupted_zip_and_missing_required_files(self) -> None:
        # Build a valid ODB++ ZIP and corrupt one deflated symbol payload
        entries = _build_odb_entries("", mixed_case=False, include_symbols=True)
        valid_zip = bytearray(_make_zip_bytes(entries))
        # Find local file header for symbols/custom_sym_5/features and corrupt its compressed bytes
        marker = b"symbols/custom_sym_5/features"
        idx = valid_zip.index(marker)
        data_pos = idx + len(marker)
        for j in range(data_pos, min(data_pos + 12, len(valid_zip))):
            valid_zip[j] ^= 0xFF

        no_matrix_zip = _make_zip_bytes([("steps/pcb/profile", "U MM\n")])
        empty_gerber_zip = _make_zip_bytes([("readme.txt", "hello world\n")])

        payload = {
            "corruptOdbHex": bytes(valid_zip).hex(),
            "noMatrixHex": no_matrix_zip.hex(),
            "emptyGerberHex": empty_gerber_zip.hex(),
        }

        script = r"""
const fs = require('fs');
const procPath = process.argv[1];
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
require(procPath);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;

function makeFile(name, hex) {
  const buf = Buffer.from(hex, 'hex');
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return {
    name,
    arrayBuffer: async () => ab,
    text: async () => new TextDecoder('utf-8').decode(ab),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  };
}

(async () => {
  const errors = {};
  for (const [key, fname, hex] of [
    ['corruptOdb', 'corrupt.zip', payload.corruptOdbHex],
    ['noMatrix', 'nomatrix.zip', payload.noMatrixHex],
    ['emptyGerber', 'empty.zip', payload.emptyGerberHex],
  ]) {
    try {
      await parseFabricationFile(makeFile(fname, hex));
      errors[key] = null;
    } catch (err) {
      errors[key] = err && err.message ? err.message : String(err);
    }
  }
  console.log(JSON.stringify(errors));
})();
"""
        res = self._run_node(script, payload)
        self.assertIsNotNone(res["corruptOdb"], "Corrupted deflate stream must reject")
        self.assertIsNotNone(res["noMatrix"], "Missing matrix/matrix must reject")
        self.assertIn("Unsupported or unrecognized PCB fabrication format", res["noMatrix"])
        self.assertIsNotNone(res["emptyGerber"], "ZIP without Gerber/ODB++ files must reject")


if __name__ == "__main__":
    unittest.main()
