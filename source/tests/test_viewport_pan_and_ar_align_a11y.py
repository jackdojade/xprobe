"""Tests for shared accessible viewport panning and Live AR shape alignment controls."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class ViewportPanAndArAlignA11yTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        self.html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

    def test_viewports_are_keyboard_focusable_with_aria_labels(self) -> None:
        for html in (self.html_inline, self.html_pwa):
            for vp_id in ("cp-sch-viewport", "cp-pcb-viewport", "cp-3d-viewport", "cp-ar-viewport"):
                self.assertRegex(
                    html,
                    rf'id="{vp_id}"[^>]*tabindex="0"[^>]*aria-label="[^"]+"',
                    f"{vp_id} must have tabindex='0' and descriptive aria-label",
                )
            self.assertIn(".cp-viewport:focus-visible", html)

    def test_four_direction_pan_toolbar_groups_in_all_panes(self) -> None:
        panes = ("sch", "pcb", "3d", "ar")
        dirs = ("left", "right", "up", "down")
        for html in (self.html_inline, self.html_pwa):
            for pane in panes:
                for d in dirs:
                    btn_id = f"cp-{pane}-pan-{d}"
                    self.assertIn(f'id="{btn_id}"', html)
                    self.assertRegex(
                        html,
                        rf'class="cp-mini-btn cp-icon-btn"[^>]*id="{btn_id}"[^>]*data-pan-pane="{pane}"[^>]*data-pan-dir="{d}"[^>]*aria-label="[^"]+"',
                        f"{btn_id} must use .cp-mini-btn.cp-icon-btn with pan attributes and aria-label",
                    )
            self.assertEqual(len(re.findall(r'class="cp-pan-group" role="group"', html)), 4)

    def test_shared_pan_helper_and_focus_scoped_arrow_keys(self) -> None:
        html = self.html_inline
        self.assertIn("function panViewport(pane, dirX, dirY", html)
        self.assertIn("state.schCam.x -= dirX * stepPx;", html)
        self.assertIn("state.pcbCam.x -= dirX * stepPx;", html)
        self.assertIn("v3d.tgt.tx += (dirX * camRight[0] - dirY * camUp[0]) * stepPx * scale;", html)
        self.assertIn("arState.panX -= dirX * stepPx;", html)
        self.assertIn("document.querySelectorAll('[data-pan-pane][data-pan-dir]')", html)
        # Focus-scoped Arrow key guard checks activeElement against viewport or parent pane only
        self.assertIn("if (isSchMounted && (ae === schVp || ae === schEl)) panPane = 'sch';", html)
        self.assertIn("else if (isPcbMounted && (ae === pcbVp || ae === pcbEl)) panPane = 'pcb';", html)
        self.assertIn("else if (is3dMounted && (ae === view3dVp || ae === v3dEl)) panPane = '3d';", html)
        self.assertIn("else if (isArMounted && (ae === arVpEl || ae === arEl)) panPane = 'ar';", html)

    def test_ar_shape_alignment_banner_controls_keyboard_and_announcements(self) -> None:
        for html in (self.html_inline, self.html_pwa):
            self.assertIn('id="cp-ar-align-shape-controls" role="group" aria-label="PCB contour alignment controls" hidden', html)
            for btn_id, act in (
                ("cp-ar-align-nudge-left", "left"),
                ("cp-ar-align-nudge-right", "right"),
                ("cp-ar-align-nudge-up", "up"),
                ("cp-ar-align-nudge-down", "down"),
                ("cp-ar-align-scale-down", "scale-down"),
                ("cp-ar-align-scale-up", "scale-up"),
                ("cp-ar-align-rot-left", "rot-left"),
                ("cp-ar-align-rot-right", "rot-right"),
            ):
                self.assertRegex(
                    html,
                    rf'id="{btn_id}"[^>]*data-ar-shape-act="{act}"[^>]*aria-label="[^"]+"',
                    f"{btn_id} must expose data-ar-shape-act='{act}' and aria-label",
                )
            # Tooltip documents keyboard and button alternatives
            self.assertIn("Arrow keys / banner buttons", html)
            self.assertIn("press +/- to scale (0.5%)", html)
            self.assertIn("press [/] to rotate (0.5°)", html)

        self.assertIn("Move the contour by dragging, Arrow keys, or banner buttons.", self.html_inline)
        self.assertIn("function adjustArShapeAlignment(action)", self.html_inline)
        self.assertIn("if (arAlignShapeControls) arAlignShapeControls.hidden = mode !== 'shape';", self.html_inline)
        self.assertIn("Contour scale ${(wiz.scale * 100).toFixed(1)}%", self.html_inline)
        self.assertIn("if (e.key === '+' || e.key === '=')", self.html_inline)
        self.assertIn("if (e.key === '[')", self.html_inline)
        self.assertIn("if (e.key === ']')", self.html_inline)


if __name__ == "__main__":
    unittest.main()
