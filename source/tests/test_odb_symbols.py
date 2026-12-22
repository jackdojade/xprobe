"""Regression tests for ODB++ custom symbol surfaces, P sub-features, and thermal relief symbols."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import tarfile
import tempfile
import textwrap
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
PROCESSOR_JS = SOURCE_DIR / "vendor" / "processor.js"


def _require_node() -> str:
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("node is not installed")
    return node


class OdbSymbolsTests(unittest.TestCase):
    def test_thermal_symbol_and_custom_surface_and_subpad(self) -> None:
        node = _require_node()
        buf = io.BytesIO()
        files = {
            "test_odb/matrix/matrix": (
                "STEP {\n    COL=1\n    NAME=pcb\n}\n"
                "LAYER {\n    ROW=1\n    CONTEXT=BOARD\n    TYPE=SOLDER_PASTE\n    NAME=spt\n    POLARITY=POSITIVE\n}\n"
                "LAYER {\n    ROW=2\n    CONTEXT=BOARD\n    TYPE=SIGNAL\n    NAME=top\n    POLARITY=POSITIVE\n}\n"
            ),
            "test_odb/symbols/home_plate/features": (
                "U MM\nS P 0\nOB -0.45 -0.7 I\nOS -0.45 0.7\nOS 0.325 0.7\nOS 0.17 0\nOS 0.325 -0.7\nOS -0.45 -0.7\nOE\nSE\n"
            ),
            "test_odb/symbols/offset_rect/features": (
                "U MM\n$0 rect380x400\nP -0.025 0 0 P 0 0\n"
            ),
            "test_odb/steps/pcb/layers/spt/features": (
                "U MM\n$0 ths5200x3100x0x4x600\n$1 home_plate\n$2 offset_rect\n"
                "P 5.6 25.05 0 P 0 0\n"
                "P 10.0 20.0 1 P 0 1\n"
                "P 20.0 30.0 2 P 0 2\n"
                "P 30.0 40.0 1 P 0 5\n"
            ),
            "test_odb/steps/pcb/layers/top/features": "U MM\n$0 r500\nP 0 0 0 P 0 0\n",
        }
        with tarfile.open(fileobj=buf, mode="w") as tf:
            for name, content in files.items():
                raw = content.encode("utf-8")
                ti = tarfile.TarInfo(name=name)
                ti.size = len(raw)
                tf.addfile(ti, io.BytesIO(raw))
        tar_bytes = buf.getvalue()

        driver = textwrap.dedent(
            """\
            const fs = require('fs');
            const tarBytes = fs.readFileSync(process.argv[2]);
            const procCode = fs.readFileSync(process.argv[3], 'utf8');
            globalThis.window = globalThis;
            globalThis.self = globalThis;
            new Function(procCode)();
            const proc = globalThis.__XPROBE_PROCESSOR__;
            (async () => {
              const ds = await proc.processDesignFilesOffline({
                odb: {
                  name: 'test_odb.tar',
                  size: tarBytes.length,
                  async arrayBuffer() { return tarBytes.buffer.slice(tarBytes.byteOffset, tarBytes.byteOffset + tarBytes.byteLength); },
                },
              });
              const spt = ds.pcb.layers.find(l => l.name === 'spt');
              console.log(JSON.stringify({ layer: spt }));
            })().catch(e => { console.error(e); process.exit(1); });
            """
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            tar_path = Path(tmpdir) / "test_odb.tar"
            driver_path = Path(tmpdir) / "driver.js"
            tar_path.write_bytes(tar_bytes)
            driver_path.write_text(driver, encoding="utf-8")
            proc = subprocess.run(
                [node, str(driver_path), str(tar_path), str(PROCESSOR_JS)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")
            res = json.loads(proc.stdout.strip().splitlines()[-1])

        layer = res["layer"]
        # 1. 4 thermal spoke petals + 2 home-plate notched polygons (orient 1 and orient 5) = 6 polygons
        self.assertEqual(len(layer["polys"]), 6, f"Expected 6 polygons, got {len(layer['polys'])}")
        # Check thermal symbol outer width matches 2 * sqrt(R^2 - (gap/2)^2) = 5.1652mm
        xs = [x for pl in layer["polys"][:4] for x, _ in pl["c"][0]["pts"]]
        self.assertAlmostEqual(max(xs) - min(xs), 5.1652, places=3)
        # Verify home-plate notch rotated 90 deg CW: local (0.17, 0) -> world (10.0, 19.83)
        hp_pts = layer["polys"][4]["c"][0]["pts"]
        self.assertTrue(
            any(abs(x - 10.0) < 0.01 and abs(y - 19.83) < 0.01 for x, y in hp_pts),
            f"Expected rotated notch vertex (10.0, 19.83) in {hp_pts}",
        )
        # Verify orient=5 (rotate 90 deg CW FIRST, then mirror X):
        # local (0.17, 0) -> (0, -0.17) -> (0, -0.17) -> world (30.0, 39.83)
        hp_mir_pts = layer["polys"][5]["c"][0]["pts"]
        self.assertTrue(
            any(abs(x - 30.0) < 0.01 and abs(y - 39.83) < 0.01 for x, y in hp_mir_pts),
            f"Expected orient=5 notch vertex (30.0, 39.83) in {hp_mir_pts}",
        )

        # 2. Custom symbol P sub-feature emits exact 0.38x0.40 rect rotated 180 deg:
        # local (-0.025, 0) rotated 180 deg -> world (20.025, 30.0)
        self.assertEqual(len(layer["pads"]), 1)
        pad = layer["pads"][0]
        self.assertAlmostEqual(pad[0], 20.025, places=3)
        self.assertAlmostEqual(pad[1], 30.0, places=3)
        self.assertEqual(pad[2], 1)  # rect
        self.assertAlmostEqual(pad[3], 0.38, places=3)
        self.assertAlmostEqual(pad[4], 0.40, places=3)


if __name__ == "__main__":
    unittest.main()
