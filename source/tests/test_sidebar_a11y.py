"""Tests for sidebar visibility toggle helper, in-place DOM updates, and accessible labels."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class SidebarAccessibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_eye_svgs_are_marked_decorative(self) -> None:
        self.assertIn(
            'const EYE_OPEN_SVG = \'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">',
            self.html,
        )
        self.assertIn(
            'const EYE_OFF_SVG = \'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">',
            self.html,
        )

    def test_shared_visibility_toggle_helpers_set_aria_attributes(self) -> None:
        self.assertIn("function syncVisibilityToggle(btn, itemName, isVisible)", self.html)
        self.assertIn("function createVisibilityToggle(itemName, isVisible, onToggle)", self.html)
        self.assertIn("btn.setAttribute('aria-label', `${itemName} visibility`);", self.html)
        self.assertIn("btn.setAttribute('aria-pressed', visible ? 'true' : 'false');", self.html)
        self.assertIn("btn.title = visible ? `Hide ${itemName}` : `Show ${itemName}`;", self.html)

    def test_all_four_panel_builders_use_shared_helper_without_rebuilding_on_toggle(self) -> None:
        # 1. buildKcLayersPanel
        layers_start = self.html.index("function buildKcLayersPanel()")
        layers_end = self.html.index("function buildKcObjectsPanel()", layers_start)
        layers_body = self.html[layers_start:layers_end]
        self.assertIn("createVisibilityToggle(l.name, vis,", layers_body)
        self.assertNotIn("eye.className =", layers_body)

        # 2. buildKcObjectsPanel
        obj_start = layers_end
        obj_end = self.html.index("function renderNetsInto(", obj_start)
        obj_body = self.html[obj_start:obj_end]
        self.assertIn("createVisibilityToggle(it.label, vis,", obj_body)
        self.assertNotIn("buildKcObjectsPanel();", obj_body)
        self.assertIn("slider.setAttribute('aria-label', `${it.label} opacity`);", obj_body)

        # 3. renderNetsInto (nets + net classes)
        nets_start = obj_end
        nets_end = self.html.index("function buildKcNetsPanel()", nets_start)
        nets_body = self.html[nets_start:nets_end]
        self.assertIn("createVisibilityToggle(name, vis,", nets_body)
        self.assertIn("createVisibilityToggle(cls, vis,", nets_body)
        self.assertNotIn("buildKcNetsPanel();", nets_body)

        # 4. render3dPcbLayersPanel
        v3d_start = self.html.index("function render3dPcbLayersPanel()")
        v3d_end = self.html.index("function schedulePcb3dTextureRefresh(", v3d_start)
        v3d_body = self.html[v3d_start:v3d_end]
        self.assertIn("createVisibilityToggle(dispName, vis,", v3d_body)
        self.assertNotIn("eye.className =", v3d_body)

    def test_five_sidebar_filter_inputs_have_explicit_sr_only_labels(self) -> None:
        self.assertIn(".sr-only {", self.html)
        expected = [
            ("cp-net-filter", "Filter PCB nets"),
            ("cp-3d-comp-filter", "Filter 3D components"),
            ("cp-3d-net-filter", "Filter 3D nets"),
            ("cp-ar-comp-filter", "Filter Live AR components"),
            ("cp-ar-net-filter", "Filter Live AR nets"),
        ]
        for input_id, label_text in expected:
            pattern = re.compile(
                rf'<label\s+for="{re.escape(input_id)}"\s+class="sr-only">{re.escape(label_text)}</label>\s*'
                rf'<input\s+type="search"\s+id="{re.escape(input_id)}"',
                re.DOTALL,
            )
            self.assertRegex(
                self.html,
                pattern,
                f"Expected explicit sr-only label '{label_text}' for #{input_id}",
            )


if __name__ == "__main__":
    unittest.main()
