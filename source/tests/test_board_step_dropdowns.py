"""Tests for synchronized Board step dropdowns in PCB, 3D, and Live AR views."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class BoardStepDropdownTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_dropdowns_exist_in_pcb_3d_and_ar_sections_with_shared_style(self) -> None:
        # PCB -> Layer Display Options
        pcb_sec = self.html[
            self.html.index('<div class="cp-kc-tabpane active" id="cp-app-layers"'):
            self.html.index('<!-- Appearance -> Objects -->')
        ]
        self.assertIn("<summary>Layer Display Options</summary>", pcb_sec)
        self.assertRegex(
            pcb_sec,
            r'<select\s+id="cp-pcb-step"\s+class="cp-kc-sel-dark"\s+aria-label="PCB board step"[^>]*\bdisabled\b',
        )

        # 3D -> Layer Display Options
        v3d_sec = self.html[
            self.html.index('<details class="cp-kc-sec" id="cp-3d-layers-opts"'):
            self.html.index('<!-- 3D Appearance -> Parts -->')
        ]
        self.assertIn("<summary>Layer Display Options</summary>", v3d_sec)
        self.assertRegex(
            v3d_sec,
            r'<select\s+id="cp-3d-step"\s+class="cp-kc-sel-dark"[^>]*aria-label="3D board step"[^>]*\bdisabled\b',
        )

        # Live AR -> Overlay Display
        ar_sec = self.html[
            self.html.index('<summary>Overlay Display</summary>'):
            self.html.index('<summary>Selection filter</summary>', self.html.index('<summary>Overlay Display</summary>'))
        ]
        self.assertRegex(
            ar_sec,
            r'<select\s+id="ar-opt-step"\s+class="cp-kc-sel-dark"[^>]*aria-label="Live AR board step"[^>]*\bdisabled\b',
        )

    def test_disabled_style_and_sync_logic_present(self) -> None:
        self.assertIn(".cp-kc-sel-dark:disabled", self.html)
        self.assertIn("const boardStepSelects = [pcbStepSel, view3dStepSel, arStepSel].filter(Boolean);", self.html)
        self.assertIn("const hasAlt = Boolean(activeOdbSourceFile && steps.length > 1);", self.html)
        self.assertIn("sel.disabled = true;", self.html)
        self.assertIn("sel.setAttribute('aria-disabled', 'true');", self.html)
        self.assertIn("replacePcbData: (newPcb) => {", self.html)
        self.assertIn("setBoardStepSwitcher", self.html)
        self.assertIn("parseFabricationStepWithWorker", self.html)
        self.assertIn("loadDataset(dataset, { odbFile: filesToProcess.odb || null });", self.html)

    def test_loading_overlays_and_sub_profile_rendering(self) -> None:
        self.assertIn(".cp-step-loading {", self.html)
        self.assertIn("border: 1px solid rgba(250, 204, 21, 0.45);", self.html)
        self.assertIn("background: rgba(15, 23, 42, 0.94);", self.html)
        for oid in ("cp-pcb-step-loading", "cp-3d-step-loading", "cp-ar-step-loading"):
            self.assertIn(f'id="{oid}" role="status" aria-live="polite" hidden', self.html)
        self.assertIn("function syncBoardStepOverlays()", self.html)
        self.assertIn("CP_DATA.pcb.sub_profiles", self.html)
        self.assertIn("ctx.clip(hasHoles ? 'evenodd' : 'nonzero');", self.html)
        self.assertIn("state.layerVis[getFrontCourtyardName()] = false;", self.html)
        self.assertIn("state.layerVis[getBackCourtyardName()] = false;", self.html)


if __name__ == "__main__":
    unittest.main()
