"""Comprehensive regression tests for ODB++ archive, symbol, ROW, profile, barcode, and STEP-REPEAT parsing."""

from __future__ import annotations

import gzip
import io
import json
import math
import shutil
import subprocess
import tarfile
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def unix_lzw_compress(data: bytes, max_bits: int = 16, block_mode: bool = True, force_clear_at: int | None = None) -> bytes:
    """Pure-Python Unix compress (.Z) encoder matching BSD/ncompress bit-group packing."""
    flags = (max_bits & 0x1F) | (0x80 if block_mode else 0x00)
    out = bytearray([0x1F, 0x9D, flags])
    if not data:
        return bytes(out)

    max_max_code = 1 << max_bits
    n_bits = 9
    max_code = (1 << n_bits) - 1
    free_ent = 257 if block_mode else 256
    table: dict[tuple[int, int], int] = {}

    group = bytearray(16)
    bit_offset = 0

    def flush_group(n_bytes: int | None = None) -> None:
        nonlocal bit_offset
        if bit_offset == 0:
            return
        used_bytes = n_bytes if n_bytes is not None else ((bit_offset + 7) // 8)
        out.extend(group[:used_bytes])
        for i in range(16):
            group[i] = 0
        bit_offset = 0

    def put_code(code: int) -> None:
        nonlocal bit_offset
        r_off = bit_offset
        bits = n_bits
        bp = r_off >> 3
        r_off &= 7
        group[bp] |= (code << r_off) & 0xFF
        bp += 1
        code >>= 8 - r_off
        bits -= 8 - r_off
        if bits >= 8:
            group[bp] = code & 0xFF
            bp += 1
            code >>= 8
            bits -= 8
        if bits > 0:
            group[bp] = code & ((1 << bits) - 1)
        bit_offset += n_bits
        if bit_offset == n_bits * 8:
            flush_group(n_bits)

    prefix = data[0]
    emitted = 0
    for b in data[1:]:
        key = (prefix, b)
        nxt = table.get(key)
        if nxt is not None:
            prefix = nxt
        else:
            put_code(prefix)
            emitted += 1
            if free_ent < max_max_code:
                table[key] = free_ent
                free_ent += 1
                if free_ent > max_code and n_bits < max_bits:
                    flush_group(n_bits)
                    n_bits += 1
                    max_code = max_max_code if n_bits == max_bits else ((1 << n_bits) - 1)
            if block_mode and force_clear_at is not None and emitted == force_clear_at:
                put_code(256)
                flush_group(n_bits)
                table.clear()
                n_bits = 9
                max_code = (1 << n_bits) - 1
                free_ent = 257
            prefix = b
    put_code(prefix)
    flush_group()
    return bytes(out)


def _make_tar_bytes(entries: list[tuple[str, bytes | str]]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name, content in entries:
            raw = content.encode("utf-8") if isinstance(content, str) else content
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            tf.addfile(info, io.BytesIO(raw))
    return buf.getvalue()


def _make_tgz_bytes(entries: list[tuple[str, bytes | str]]) -> bytes:
    return gzip.compress(_make_tar_bytes(entries))


def _make_zip_bytes(entries: list[tuple[str, bytes | str]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, content in entries:
            raw = content.encode("utf-8") if isinstance(content, str) else content
            zf.writestr(name, raw)
    return buf.getvalue()


@unittest.skipUnless(shutil.which("node"), "Node.js is required to execute processor.js tests")
class OdbParsingTests(unittest.TestCase):
    def _parse_odb(self, filename: str, archive_bytes: bytes) -> dict:
        script = r"""
const fs = require('fs');
const procPath = process.argv[1];
const filename = process.argv[2];
const dataPath = process.argv[3];
require(procPath);
const { parseFabricationFile, isOdbZipFile } = globalThis.__XPROBE_PROCESSOR__;

const buf = fs.readFileSync(dataPath);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const file = {
  name: filename,
  arrayBuffer: async () => ab,
  text: async () => new TextDecoder('utf-8').decode(ab),
  slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
};

(async () => {
  try {
    const isZipOdb = filename.toLowerCase().endsWith('.zip') ? await isOdbZipFile(file) : null;
    const res = await parseFabricationFile(file);
    console.log(JSON.stringify({ ok: true, isZipOdb, res }));
  } catch (err) {
    console.log(JSON.stringify({
      ok: false,
      error: err && err.message ? err.message : String(err),
      isResourceLimitError: Boolean(err && err.isResourceLimitError),
    }));
  }
})();
"""
        with tempfile.TemporaryDirectory() as tmp:
            data_path = Path(tmp) / "archive.bin"
            data_path.write_bytes(archive_bytes)
            proc = subprocess.run(
                ["node", "-e", script, str(PROCESSOR_JS), filename, str(data_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                self.fail(f"Node script failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
            return json.loads(proc.stdout)

    def test_compressed_z_and_unix_Z_members_in_tgz_and_zip(self) -> None:
        matrix_txt = """
STEP {
    COL=1
    NAME=pcb
}
LAYER {
    ROW=1
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=top_cu
}
LAYER {
    ROW=2
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=bot_cu
}
LAYER {
    ROW=3
    CONTEXT=BOARD
    TYPE=DRILL
    NAME=drill_pth
    START_NAME=top_cu
    END_NAME=bot_cu
}
""".strip() + "\n"

        profile_txt = (
            "U MM\n"
            "S P 0\n"
            "OB 0 0 I\n"
            "OS 40 0\n"
            "OS 40 25\n"
            "OS 0 25\n"
            "OS 0 0\n"
            "OE\nSE\n"
            + "# " + ("padding_for_lzw_clear_test " * 25) + "\n"
        )
        eda_txt = (
            "U MM\n"
            "LYR top_cu bot_cu drill_pth\n"
            "NET $NONE$\n"
            "NET VCC_3V3\n"
            "FID C 0 0\n"
            "FID C 1 0\n"
            "SNT VIA\n"
            "FID C 2 0\n"
        )
        sym_txt = (
            "U MM\n"
            "$0 r500\n"
            "P 0 0 0 P 0 0\n"
            "L 0 0 2.0 0 0 P 0\n"
        )
        top_feat = "U MM\n$0 custom_z\nP 10 10 0 P 0 0\n"
        bot_feat = "U MM\n$0 r1000\nP 20 15 0 P 0 0\n"
        drill_feat = "U MM\n$0 r300\nP 10 10 0 P 0 0\n"

        entries: list[tuple[str, bytes | str]] = [
            ("odb/matrix/matrix.z", gzip.compress(matrix_txt.encode("utf-8"))),
            ("odb/steps/pcb/profile.Z", unix_lzw_compress(profile_txt.encode("utf-8"), force_clear_at=40)),
            ("odb/steps/pcb/eda/data.z", gzip.compress(eda_txt.encode("utf-8"))),
            ("odb/symbols/custom_z/features.Z", unix_lzw_compress(sym_txt.encode("utf-8"))),
            ("odb/steps/pcb/layers/top_cu/features.z", gzip.compress(top_feat.encode("utf-8"))),
            ("odb/steps/pcb/layers/bot_cu/features.z", zlib.compress(bot_feat.encode("utf-8"))),
            ("odb/steps/pcb/layers/drill_pth/features.Z", unix_lzw_compress(drill_feat.encode("utf-8"))),
        ]

        tgz_out = self._parse_odb("board_compressed.tgz", _make_tgz_bytes(entries))
        self.assertTrue(tgz_out["ok"], tgz_out)
        pcb = tgz_out["res"]["pcb"]
        self.assertEqual(pcb["bbox"], [0, 0, 40, 25])
        self.assertEqual(pcb["nets"], ["$NONE$", "VCC_3V3"])
        self.assertEqual([l["name"] for l in pcb["layers"]], ["top_cu", "bot_cu", "drill_pth"])
        top_cu = pcb["layers"][0]
        self.assertEqual(len(top_cu["pads"]), 1)
        self.assertEqual(len(top_cu["lines"]), 1)
        self.assertEqual(top_cu["pads"][0][6], 1)  # VCC_3V3
        self.assertEqual(top_cu["lines"][0][5], 1)  # VCC_3V3

        zip_out = self._parse_odb("board_compressed_odb.zip", _make_zip_bytes(entries))
        self.assertTrue(zip_out["ok"], zip_out)
        self.assertTrue(zip_out["isZipOdb"])
        self.assertEqual(zip_out["res"]["pcb"]["bbox"], [0, 0, 40, 25])
        self.assertEqual([l["name"] for l in zip_out["res"]["pcb"]["layers"]], ["top_cu", "bot_cu", "drill_pth"])

    def test_lzw_bomb_enforces_decompression_budget(self) -> None:
        # Build a small Unix .Z stream that expands to > 256 MB of zero bytes.
        # In LZW, repeating the maximum-length code chain expands quadratically per code.
        # Constructing 300 MB of zeros compresses to ~35 KB with 16-bit LZW.
        # To keep test generation instant, emit a raw 16-bit LZW stream directly.
        n_bits = 9
        max_bits = 16
        max_max_code = 1 << max_bits
        max_code = (1 << n_bits) - 1
        free_ent = 257  # block mode
        out = bytearray([0x1F, 0x9D, 0x80 | max_bits])
        group = bytearray(16)
        bit_offset = 0

        def flush_group(n_bytes: int | None = None) -> None:
            nonlocal bit_offset
            if bit_offset == 0:
                return
            used = n_bytes if n_bytes is not None else ((bit_offset + 7) // 8)
            out.extend(group[:used])
            for i in range(16):
                group[i] = 0
            bit_offset = 0

        def put_code(code: int) -> None:
            nonlocal bit_offset
            r_off = bit_offset
            bits = n_bits
            bp = r_off >> 3
            r_off &= 7
            group[bp] |= (code << r_off) & 0xFF
            bp += 1
            code >>= 8 - r_off
            bits -= 8 - r_off
            if bits >= 8:
                group[bp] = code & 0xFF
                bp += 1
                code >>= 8
                bits -= 8
            if bits > 0:
                group[bp] = code & ((1 << bits) - 1)
            bit_offset += n_bits
            if bit_offset == n_bits * 8:
                flush_group(n_bits)

        # Build chain of all-zero strings: code 257 = 00, 258 = 000, ..., 65535 = 0*(65280)
        put_code(0)  # emits 1 byte
        # Each subsequent code `free_ent` (KwKwK) adds length+1 bytes; wait: emit code 0, then 257, 258, ...
        total_emitted = 1
        cur_code = 0
        while free_ent < 40000 and total_emitted < 270 * 1024 * 1024:
            # Emitting `free_ent` triggers KwKwK -> emits len(cur_code)+1 bytes and defines `free_ent`
            next_c = free_ent
            put_code(next_c)
            free_ent += 1
            total_emitted += (free_ent - 256)
            cur_code = next_c
            if free_ent > max_code and n_bits < max_bits:
                flush_group(n_bits)
                n_bits += 1
                max_code = max_max_code if n_bits == max_bits else ((1 << n_bits) - 1)
        flush_group()

        matrix_txt = "STEP {\n COL=1\n NAME=pcb\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/pcb/layers/top_cu/features.Z", bytes(out)),
        ]
        res = self._parse_odb("lzw_bomb.tar", _make_tar_bytes(entries))
        self.assertFalse(res["ok"])
        self.assertTrue(res["isResourceLimitError"], res)
        self.assertIn("maximum allowed decompressed size", res["error"])

    def test_matrix_row_sorting_assigns_top_and_bot_copper_correctly(self) -> None:
        matrix_txt = """
STEP {
    COL=1
    NAME=pcb
}
LAYER {
    ROW=3
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=bot_cu
}
LAYER {
    ROW=2
    CONTEXT=BOARD
    TYPE=POWER_GROUND
    NAME=mid_gnd
}
LAYER {
    ROW=1
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=top_cu
}
LAYER {
    CONTEXT=BOARD
    TYPE=DOCUMENT
    NAME=doc_a
}
LAYER {
    CONTEXT=BOARD
    TYPE=DOCUMENT
    NAME=doc_b
}
""".strip() + "\n"
        feat = "U MM\n$0 r500\nP 5 5 0 P 0 0\n"
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/pcb/layers/bot_cu/features", feat),
            ("steps/pcb/layers/mid_gnd/features", feat),
            ("steps/pcb/layers/top_cu/features", feat),
            ("steps/pcb/layers/doc_a/features", feat),
            ("steps/pcb/layers/doc_b/features", feat),
        ]
        out = self._parse_odb("row_order.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        pcb = out["res"]["pcb"]
        self.assertEqual(pcb["top_copper"], "top_cu")
        self.assertEqual(pcb["bot_copper"], "bot_cu")
        self.assertEqual([l["name"] for l in pcb["layers"]], ["top_cu", "mid_gnd", "bot_cu", "doc_a", "doc_b"])
        self.assertEqual(pcb["layers"][0]["side"], "top")
        self.assertEqual(pcb["layers"][1]["side"], "inner")
        self.assertEqual(pcb["layers"][2]["side"], "bot")

    def test_multi_surface_profile_preserves_all_islands_and_cutouts(self) -> None:
        matrix_txt = "STEP {\n COL=1\n NAME=pcb\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        profile_txt = """U MM
S P 0
OB 0 0 I
OS 20 0
OS 20 10
OS 0 10
OS 0 0
OE
OB 5 2 H
OS 10 2
OS 10 8
OS 5 8
OS 5 2
OE
SE
S P 0
OB 30 0 I
OS 50 0
OS 50 15
OS 30 15
OS 30 0
OE
SE
"""
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/pcb/profile", profile_txt),
            ("steps/pcb/layers/top_cu/features", "U MM\n$0 r500\nP 5 5 0 P 0 0\n"),
        ]
        out = self._parse_odb("multi_island.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        pcb = out["res"]["pcb"]
        self.assertEqual(len(pcb["profile"]), 3)
        self.assertEqual([c["i"] for c in pcb["profile"]], [1, 0, 1])
        self.assertEqual(pcb["bbox"], [0, 0, 50, 15])

    def test_step_repeat_assembly_with_datum_rotation_mirror_and_flip(self) -> None:
        matrix_txt = """
STEP {
    COL=1
    NAME=unit
}
STEP {
    COL=2
    NAME=assembly
}
LAYER {
    ROW=1
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=top_cu
}
""".strip() + "\n"

        asm_hdr = """UNITS=MM
X_DATUM=0
Y_DATUM=0
STEP-REPEAT {
    NAME=unit
    X=10
    Y=20
    DX=30
    DY=25
    NX=2
    NY=2
    ANGLE=90
    MIRROR=NO
    FLIP=NO
}
STEP-REPEAT {
    NAME=unit
    X=100
    Y=20
    DX=0
    DY=0
    NX=1
    NY=1
    ANGLE=0
    MIRROR=YES
    FLIP=YES
}
"""
        unit_hdr = """UNITS=MM
X_DATUM=5
Y_DATUM=3
"""
        unit_profile = """U MM
S P 0
OB 5 3 I
OS 15 3
OS 15 8
OS 5 8
OS 5 3
OE
SE
"""
        unit_eda = """U MM
LYR top_cu
NET $NONE$
NET SIG_A
FID C 0 0
FID C 0 1
FID C 0 2
PKG R0603 -1 -0.5 1 0.5
"""
        unit_top = """U MM
$0 r1000
P 7 4 0 P 0 0
L 7 4 11 4 0 P 0
A 7 4 11 4 9 4 0 P 0 Y
"""
        unit_comp = """U MM
CMP 0 8 5 0 N R1 10K
TOP 0 7 4 0 0 0 1 1
"""
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/assembly/stephdr", asm_hdr),
            ("steps/unit/stephdr", unit_hdr),
            ("steps/unit/profile", unit_profile),
            ("steps/unit/eda/data", unit_eda),
            ("steps/unit/layers/top_cu/features", unit_top),
            ("steps/unit/layers/comp_+_top/components", unit_comp),
        ]
        out = self._parse_odb("assembly.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        pcb = out["res"]["pcb"]
        self.assertEqual(pcb["step"], "assembly")
        self.assertEqual(len(pcb["profile"]), 5)
        self.assertEqual(len(pcb["components"]), 5)
        self.assertEqual(pcb["nets"], ["$NONE$", "SIG_A"])

        # First instance: unit point (7, 4) minus datum (5, 3) = (2, 1), rotated 90 deg CW -> (1, -2), + (10, 20) = (11, 18)
        top_cu = pcb["layers"][0]
        self.assertEqual(len(top_cu["pads"]), 5)
        self.assertEqual(len(top_cu["lines"]), 5)
        self.assertEqual(len(top_cu["arcs"]), 5)
        self.assertAlmostEqual(top_cu["pads"][0][0], 11.0, places=3)
        self.assertAlmostEqual(top_cu["pads"][0][1], 18.0, places=3)
        self.assertEqual(top_cu["pads"][0][6], 1)  # SIG_A

        # Second instance (ix=1, iy=0): +DX=30 -> (41, 18)
        self.assertAlmostEqual(top_cu["pads"][1][0], 41.0, places=3)
        self.assertAlmostEqual(top_cu["pads"][1][1], 18.0, places=3)

        # Fifth instance (mirrored + flipped): (7-5, 4-3) = (2, 1), mirrorX -> (-2, 1), + (100, 20) = (98, 21)
        self.assertAlmostEqual(top_cu["pads"][4][0], 98.0, places=3)
        self.assertAlmostEqual(top_cu["pads"][4][1], 21.0, places=3)
        # Arc cw flag: original Y (1), unmirrored instances keep 1, mirrored instance flips to 0
        self.assertEqual(top_cu["arcs"][0][6], 1)
        self.assertEqual(top_cu["arcs"][4][6], 0)
        # Component side: first 4 on top, 5th flipped to bot
        self.assertEqual([c["side"] for c in pcb["components"]], ["top", "top", "top", "top", "bot"])

    def test_panel_step_skipped_when_single_board_step_exists(self) -> None:
        matrix_txt = """
STEP {
    COL=1
    NAME=unit
}
STEP {
    COL=2
    NAME=panel_unit
}
LAYER {
    ROW=1
    CONTEXT=BOARD
    TYPE=SIGNAL
    NAME=top_cu
}
""".strip() + "\n"
        panel_hdr = """UNITS=MM
STEP-REPEAT {
    NAME=unit
    X=0
    Y=0
    DX=20
    DY=20
    NX=2
    NY=2
    ANGLE=0
    MIRROR=NO
}
"""
        unit_profile = "U MM\nS P 0\nOB 0 0 I\nOS 10 0\nOS 10 10\nOS 0 10\nOS 0 0\nOE\nSE\n"
        unit_top = "U MM\n$0 r1000\nP 5 5 0 P 0 0\n"
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/panel_unit/stephdr", panel_hdr),
            ("steps/unit/profile", unit_profile),
            ("steps/unit/layers/top_cu/features", unit_top),
        ]
        out = self._parse_odb("board_with_panel.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        pcb = out["res"]["pcb"]
        self.assertEqual(pcb["step"], "unit")
        self.assertEqual([s["name"] for s in pcb["steps"]], ["unit", "panel_unit"])
        self.assertEqual([s["kind"] for s in pcb["steps"]], ["board", "panel"])
        self.assertEqual(len(pcb["profile"]), 1)
        self.assertEqual(len(pcb["layers"][0]["pads"]), 1)

        # Explicitly requesting panel_unit returns the flattened 2x2 panel
        panel_req_script = r"""
const fs = require('fs');
require(process.argv[1]);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;
const buf = fs.readFileSync(process.argv[2]);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
(async () => {
  const res = await parseFabricationFile({
    name: 'board_with_panel.tar',
    arrayBuffer: async () => ab,
    text: async () => new TextDecoder('utf-8').decode(ab),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  }, { stepName: 'panel_unit' });
  console.log(JSON.stringify({ step: res.pcb.step, profileLen: res.pcb.profile.length, subProfileLen: (res.pcb.sub_profiles || []).length, padLen: res.pcb.layers[0].pads.length }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "board_with_panel.tar"
            p.write_bytes(_make_tar_bytes(entries))
            proc = subprocess.run(["node", "-e", panel_req_script, str(PROCESSOR_JS), str(p)], capture_output=True, text=True, check=True)
            switched = json.loads(proc.stdout)
        self.assertEqual(switched["step"], "panel_unit")
        self.assertEqual(switched["profileLen"], 4)
        self.assertEqual(switched["subProfileLen"], 0)
        self.assertEqual(switched["padLen"], 4)

        # When panel_unit HAS its own outer profile, sub-board outlines move to sub_profiles
        # so 3D/2D substrate filling never cuts holes where the child PCBs sit.
        panel_prof = "U MM\nS P 0\nOB -5 -5 I\nOS 35 -5\nOS 35 35\nOS -5 35\nOS -5 -5\nOE\nSE\n"
        entries_with_panel_prof = list(entries) + [("steps/panel_unit/profile", panel_prof)]
        with tempfile.TemporaryDirectory() as tmp:
            p2 = Path(tmp) / "board_with_panel_prof.tar"
            p2.write_bytes(_make_tar_bytes(entries_with_panel_prof))
            proc2 = subprocess.run(["node", "-e", panel_req_script, str(PROCESSOR_JS), str(p2)], capture_output=True, text=True, check=True)
            switched2 = json.loads(proc2.stdout)
        self.assertEqual(switched2["step"], "panel_unit")
        self.assertEqual(switched2["profileLen"], 1)
        self.assertEqual(switched2["subProfileLen"], 4)
        self.assertEqual(switched2["padLen"], 4)

        # Panel with dxf_array_top milled slot + mouse_bits extracts real cutout holes into pcb.profile
        dxf_slot = (
            "U MM\n$0 r100\n"
            "L 10 -2 20 -2 0 P 0\n"
            "A 20 -2 20 0 20 -1 0 P 0 Y\n"
            "L 20 0 10 0 0 P 0\n"
            "A 10 0 10 -2 10 -1 0 P 0 Y\n"
        )
        mouse_bits = "U MM\n$0 r100\nA 22.8 -1 22.8 -1 23 -1 0 P 0 Y\n"
        panel_mtx = (
            matrix_txt
            + "\nLAYER {\n    ROW=2\n    CONTEXT=MISC\n    TYPE=DOCUMENT\n    NAME=dxf_array_top\n}\n"
            + "LAYER {\n    ROW=3\n    CONTEXT=MISC\n    TYPE=DOCUMENT\n    NAME=mouse_bits\n}\n"
        )
        cutout_entries = [
            ("matrix/matrix", panel_mtx),
            ("steps/panel_unit/stephdr", panel_hdr),
            ("steps/panel_unit/profile", panel_prof),
            ("steps/panel_unit/layers/dxf_array_top/features", dxf_slot),
            ("steps/panel_unit/layers/mouse_bits/features", mouse_bits),
            ("steps/unit/profile", unit_profile),
            ("steps/unit/layers/top_cu/features", unit_top),
        ]
        cutout_script = r"""
const fs = require('fs');
require(process.argv[1]);
const { parseFabricationFile } = globalThis.__XPROBE_PROCESSOR__;
const buf = fs.readFileSync(process.argv[2]);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
(async () => {
  const res = await parseFabricationFile({
    name: 'panel_cutouts.tar',
    arrayBuffer: async () => ab,
    text: async () => new TextDecoder('utf-8').decode(ab),
    slice: (s, e) => ({ arrayBuffer: async () => ab.slice(s, e) }),
  }, { stepName: 'panel_unit' });
  console.log(JSON.stringify({
    outer: res.pcb.profile.filter(c => c.i === 1).length,
    holes: res.pcb.profile.filter(c => c.i === 0).length,
    subs: (res.pcb.sub_profiles || []).length,
  }));
})();
"""
        with tempfile.TemporaryDirectory() as tmp:
            p3 = Path(tmp) / "panel_cutouts.tar"
            p3.write_bytes(_make_tar_bytes(cutout_entries))
            proc3 = subprocess.run(["node", "-e", cutout_script, str(PROCESSOR_JS), str(p3)], capture_output=True, text=True, check=True)
            cut_res = json.loads(proc3.stdout)
        self.assertEqual(cut_res["outer"], 1)
        self.assertEqual(cut_res["holes"], 2)  # 1 routed slot + 1 mouse-bite hole
        self.assertEqual(cut_res["subs"], 4)

        # Panel-only archive still selects the panel step
        panel_only_matrix = "STEP {\n COL=1\n NAME=panel_only\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        panel_only_out = self._parse_odb(
            "panel_only.tar",
            _make_tar_bytes([
                ("matrix/matrix", panel_only_matrix),
                ("steps/panel_only/profile", unit_profile),
                ("steps/panel_only/layers/top_cu/features", unit_top),
            ]),
        )
        self.assertTrue(panel_only_out["ok"], panel_only_out)
        self.assertEqual(panel_only_out["res"]["pcb"]["step"], "panel_only")

    def test_step_repeat_cycle_and_depth_guards(self) -> None:
        # Mutual cycle: a -> b -> a
        matrix_cycle = "STEP {\n COL=1\n NAME=a\n}\nSTEP {\n COL=2\n NAME=b\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        hdr_a = "UNITS=MM\nSTEP-REPEAT {\n NAME=b\n X=0\n Y=0\n NX=1\n NY=1\n}\n"
        hdr_b = "UNITS=MM\nSTEP-REPEAT {\n NAME=a\n X=0\n Y=0\n NX=1\n NY=1\n}\n"
        cycle_res = self._parse_odb(
            "cycle.tar",
            _make_tar_bytes([
                ("matrix/matrix", matrix_cycle),
                ("steps/a/stephdr", hdr_a),
                ("steps/b/stephdr", hdr_b),
            ]),
        )
        self.assertFalse(cycle_res["ok"])
        self.assertIn("Cyclic", cycle_res["error"])

        # Depth > 8 chain: s0 -> s1 -> ... -> s10
        steps_txt = "".join(f"STEP {{\n COL={i+1}\n NAME=s{i}\n}}\n" for i in range(11))
        matrix_deep = steps_txt + "LAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        deep_entries: list[tuple[str, bytes | str]] = [("matrix/matrix", matrix_deep)]
        for i in range(10):
            deep_entries.append((
                f"steps/s{i}/stephdr",
                f"UNITS=MM\nSTEP-REPEAT {{\n NAME=s{i+1}\n X=1\n Y=0\n NX=1\n NY=1\n}}\n",
            ))
        deep_res = self._parse_odb("deep.tar", _make_tar_bytes(deep_entries))
        self.assertFalse(deep_res["ok"])
        self.assertTrue(deep_res["isResourceLimitError"])
        self.assertIn("recursion depth", deep_res["error"])

    def test_standard_thermal_and_polygon_symbols(self) -> None:
        matrix_txt = "STEP {\n COL=1\n NAME=pcb\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        symbols = [
            "thr2000x1000x45x4x200",
            "ths2000x1000x0x4x200",
            "s_tho2000x1000x45x4x200",
            "sr_ths2000x1000x45x4x200",
            "oct2000x2000x400",
            "hex_l3000x2000x500",
            "hex_s2000x3000x500",
            "tri2000x1500",
            "el3000x1500",
            "bfr2000",
            "rc_donut3000x2000x300",
            "oval_donut3000x1500x250",
        ]
        lines = ["U MM"]
        for idx, sym in enumerate(symbols):
            lines.append(f"${idx} {sym}")
        for idx in range(len(symbols)):
            lines.append(f"P {idx * 10} 0 {idx} P 0 0")
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/pcb/layers/top_cu/features", "\n".join(lines) + "\n"),
        ]
        out = self._parse_odb("std_syms.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        top_cu = out["res"]["pcb"]["layers"][0]
        # None of these should fall back to 0.25mm circle pads
        self.assertEqual(len(top_cu["pads"]), 0)
        # 4 thermals * 4 sectors (16) + oct (1) + hex_l (1) + hex_s (1) + tri (1) + el (1) + bfr (2) + rc_donut (1) + oval_donut (1) = 25 polys
        self.assertEqual(len(top_cu["polys"]), 25)

        # Check thr2000x1000x45x4x200 at (0, 0): 4 sectors spanning radius 0.5 to 1.0 mm
        thr_pts = [pt for po in top_cu["polys"][:4] for c in po["c"] for pt in c["pts"]]
        radii = [math.hypot(x, y) for x, y in thr_pts]
        self.assertAlmostEqual(max(radii), 1.0, places=2)
        self.assertAlmostEqual(min(radii), 0.5, places=2)

        # Check rc_donut and oval_donut each have 1 island + 1 hole contour
        rc_donut_poly = top_cu["polys"][-2]
        oval_donut_poly = top_cu["polys"][-1]
        self.assertEqual([c["i"] for c in rc_donut_poly["c"]], [1, 0])
        self.assertEqual([c["i"] for c in oval_donut_poly["c"]], [1, 0])

    def test_custom_symbol_p_l_a_s_and_mirror_x_orientation(self) -> None:
        matrix_txt = "STEP {\n COL=1\n NAME=pcb\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        # Asymmetric custom symbol with P, L, A, and S (with hole)
        sym_txt = """U MM
$0 r400
P 2.0 1.0 0 P 0 0
L 0.0 0.0 3.0 1.0 0 P 0
A 0.0 1.0 2.0 1.0 1.0 1.0 0 P 0 Y
S P 0
OB 1.0 0.0 I
OS 4.0 0.0
OS 4.0 2.0
OS 1.0 2.0
OS 1.0 0.0
OE
SE
"""
        # Place once unmirrored (orient 0) at (10, 10) and once mirrored X (orient 4) at (50, 10)
        feat_txt = """U MM
$0 asym_sym
P 10 10 0 P 0 0
P 50 10 0 P 0 4
"""
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("symbols/asym_sym/features", sym_txt),
            ("steps/pcb/layers/top_cu/features", feat_txt),
        ]
        out = self._parse_odb("custom_sym.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        top_cu = out["res"]["pcb"]["layers"][0]

        # Child pads: unmirrored at (12, 11), mirrored at (48, 11), diameter 0.4 (NOT 0.2 fallback)
        self.assertEqual(len(top_cu["pads"]), 2)
        self.assertAlmostEqual(top_cu["pads"][0][0], 12.0, places=3)
        self.assertAlmostEqual(top_cu["pads"][0][1], 11.0, places=3)
        self.assertAlmostEqual(top_cu["pads"][0][3], 0.4, places=3)
        self.assertAlmostEqual(top_cu["pads"][1][0], 48.0, places=3)
        self.assertAlmostEqual(top_cu["pads"][1][1], 11.0, places=3)

        # Child lines: unmirrored (10,10)->(13,11), mirrored (50,10)->(47,11)
        self.assertEqual(len(top_cu["lines"]), 2)
        self.assertAlmostEqual(top_cu["lines"][0][2], 13.0, places=3)
        self.assertAlmostEqual(top_cu["lines"][1][2], 47.0, places=3)

        # Child arcs: unmirrored cw=1, mirrored cw=0 and x mirrored around 50
        self.assertEqual(len(top_cu["arcs"]), 2)
        self.assertEqual(top_cu["arcs"][0][6], 1)
        self.assertEqual(top_cu["arcs"][1][6], 0)
        self.assertAlmostEqual(top_cu["arcs"][1][2], 48.0, places=3)

        # Surface polys: unmirrored x in [11, 14], mirrored x in [46, 49]
        self.assertEqual(len(top_cu["polys"]), 2)
        xs0 = [pt[0] for pt in top_cu["polys"][0]["c"][0]["pts"]]
        xs1 = [pt[0] for pt in top_cu["polys"][1]["c"][0]["pts"]]
        self.assertAlmostEqual(min(xs0), 11.0, places=3)
        self.assertAlmostEqual(max(xs0), 14.0, places=3)
        self.assertAlmostEqual(min(xs1), 46.0, places=3)
        self.assertAlmostEqual(max(xs1), 49.0, places=3)

    def test_barcode_record_increments_feat_idx_for_eda_fid_net_mapping(self) -> None:
        matrix_txt = "STEP {\n COL=1\n NAME=pcb\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        # Feature 0 = pad (VCC), Feature 1 = barcode B, Feature 2 = pad (GND)
        eda_txt = """U MM
LYR top_cu
NET $NONE$
NET VCC
FID C 0 0
NET GND
FID C 0 2
"""
        feat_txt = """U MM
$0 r1000
P 1 1 0 P 0 0
B 2 2 128 standard P 0 E 0.2 1.0 Y N N 'SN12345'
P 5 5 0 P 0 0
"""
        entries: list[tuple[str, bytes | str]] = [
            ("matrix/matrix", matrix_txt),
            ("steps/pcb/eda/data", eda_txt),
            ("steps/pcb/layers/top_cu/features", feat_txt),
        ]
        out = self._parse_odb("barcode_fid.tar", _make_tar_bytes(entries))
        self.assertTrue(out["ok"], out)
        pcb = out["res"]["pcb"]
        self.assertEqual(pcb["nets"], ["$NONE$", "VCC", "GND"])
        pads = pcb["layers"][0]["pads"]
        self.assertEqual(len(pads), 2)
        self.assertEqual(pcb["nets"][pads[0][6]], "VCC")
        self.assertEqual(pcb["nets"][pads[1][6]], "GND")

    def test_custom_symbol_mirrored_child_pad_rotation(self) -> None:
        matrix_txt = "STEP {\n COL=1\n NAME=pcb\n}\nLAYER {\n ROW=1\n TYPE=SIGNAL\n NAME=top_cu\n}\n"
        # Child rect rotated 45 deg CW inside custom symbol
        sym_txt = "U MM\n$0 rect1000x400\nP 0 0 0 P 0 8 45\n"
        # Place with orient 0 (0 deg), orient 4 (mirror X), orient 5 (90 CW then mirror X)
        feat_txt = "U MM\n$0 rot_child\nP 0 0 0 P 0 0\nP 10 0 0 P 0 4\nP 20 0 0 P 0 5\n"
        out = self._parse_odb(
            "mir_rot_child.tar",
            _make_tar_bytes([
                ("matrix/matrix", matrix_txt),
                ("symbols/rot_child/features", sym_txt),
                ("steps/pcb/layers/top_cu/features", feat_txt),
            ]),
        )
        self.assertTrue(out["ok"], out)
        pads = out["res"]["pcb"]["layers"][0]["pads"]
        self.assertEqual(len(pads), 3)
        self.assertAlmostEqual(pads[0][5], 45.0, places=1)
        self.assertAlmostEqual(pads[1][5], 315.0, places=1)
        self.assertAlmostEqual(pads[2][5], 225.0, places=1)


if __name__ == "__main__":
    unittest.main()
