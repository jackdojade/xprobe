"""Tests for 3D PCB texture capping, chunked startup rasterization, and overlay pooling."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class Pcb3dTextureOptimizationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def _slice_function(self, start_marker: str, end_marker: str) -> str:
        start_idx = self.html.index(start_marker)
        end_idx = self.html.index(end_marker, start_idx)
        return self.html[start_idx:end_idx]

    def test_build_pcb_3d_scene_keeps_4096_cap_and_chunks_visible_layers(self) -> None:
        body = self._slice_function("function buildPcb3dScene()", "function upload3dModel(model)")
        self.assertIn("Math.min(4096, v3d.safeTexCap) : 4096", body)
        self.assertNotIn("Math.min(2048", body)
        self.assertIn("const compositeCanvas = document.createElement('canvas');", body)
        self.assertIn("const buildGen = ++v3d.pcbBuildGen;", body)
        self.assertIn("buildGen !== v3d.pcbBuildGen", body)
        self.assertIn("requestAnimationFrame(stepBuild)", body)
        self.assertIn("is3dLayerVis(", body)

    def test_dispose_and_context_lost_cancel_build_and_release_canvases(self) -> None:
        dispose_pcb = self._slice_function("function dispose3dPcbScene()", "function dispose3dGpuMeshes()")
        self.assertIn("cancel3dPcbBuild();", dispose_pcb)
        self.assertIn("releaseCanvasBacking(cv)", dispose_pcb)
        self.assertIn("releaseCanvasBacking(sc.compositeCanvas)", dispose_pcb)
        self.assertIn("dispose3dCopperOverlayPool();", dispose_pcb)

        dispose_batches = self._slice_function("function dispose3dCopperBatches(", "function dispose3dPcbScene()")
        self.assertIn("keepPool = false", dispose_batches)
        self.assertIn("if (!keepPool)", dispose_batches)
        self.assertIn("dispose3dCopperOverlayPool();", dispose_batches)

        self.assertRegex(
            self.html,
            re.compile(
                r"view3dCanvas\.addEventListener\('webglcontextlost',\s*\(e\)\s*=>\s*\{[^}]*cancel3dPcbBuild\(\);",
                re.DOTALL,
            ),
        )

    def test_compose_reuses_persistent_composite_canvas_and_refresh_rasterizes_lazily(self) -> None:
        side_body = self._slice_function("function composePcb3dSideCanvas(", "function composePcb3dInnerCanvas(")
        inner_body = self._slice_function("function composePcb3dInnerCanvas(", "function refreshPcb3dTexturesAndColors(")
        refresh_body = self._slice_function("function refreshPcb3dTexturesAndColors()", "function makePcb3dQuadVbo(")

        self.assertIn("sc.compositeCanvas", side_body)
        self.assertIn("sc.compositeCanvas", inner_body)
        self.assertIn("cancel3dPcbBuild();", refresh_body)
        self.assertIn("ensurePcb3dLayerMask(lyr, sc)", refresh_body)
        # Ensure top texture is uploaded before bottom overwrites the shared compositeCanvas
        self.assertLess(
            refresh_body.index("sc.topTex = v3dUploadCanvasTex("),
            refresh_body.index("composePcb3dSideCanvas('bottom', sc)"),
        )

    def test_upload_helper_supports_optional_mipmaps_and_tex_sub_image(self) -> None:
        upload_body = self._slice_function("function v3dUploadCanvasTex(", "function ensurePcb3dLayerMask(")
        self.assertIn("useMipmaps = true, reuseStorage = false", upload_body)
        self.assertIn("gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, canvas);", upload_body)
        self.assertIn("if (useMipmaps &&", upload_body)

    def test_copper_overlay_keeps_4096_resolution_pools_and_uses_mipmaps(self) -> None:
        ov_body = self._slice_function("function build3dCopperOverlay()", "function render3dNetsList()")
        self.assertIn("dispose3dCopperBatches(true);", ov_body)
        self.assertIn("Math.min(4096, v3d.safeTexCap) : 4096", ov_body)
        self.assertNotIn("Math.min(1024", ov_body)
        self.assertIn("texW = sc.texW;", ov_body)
        self.assertIn("v3d.copperOverlayPool.get(zKey)", ov_body)
        self.assertIn("const getTargetBuckets = () =>", ov_body)
        self.assertIn("v3dUploadCanvasTex(gl, entry.tex, entry.canvas, true, canSubImage)", ov_body)


if __name__ == "__main__":
    unittest.main()
