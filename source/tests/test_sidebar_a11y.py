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

    def test_space_toggle_works_after_click_or_row_selection_in_all_shortcut_modes(self) -> None:
        # Clicking a visibility toggle focuses it so Space works immediately across browsers
        helper_start = self.html.index("function createVisibilityToggle(")
        helper_end = self.html.index("const state = {", helper_start)
        self.assertIn("btn.focus({ preventScroll: true });", self.html[helper_start:helper_end])

        # Global 3D Space hotkey guard applies in both classic and standard shortcut modes
        self.assertIn(
            "if (ae && ae !== document.getElementById('cp-view-3d') && ae.closest && ae.closest('button, a[href], summary, [role=\"button\"], [role=\"tab\"], [role=\"menuitem\"], [role=\"menuitemradio\"], [role=\"checkbox\"], [role=\"switch\"]'))",
            self.html,
        )

        # Plain ArrowUp / ArrowDown must NOT switch layers; Shift+Arrow via stepPcbLayer moves eye focus
        self.assertNotIn("if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;", self.html[helper_start:helper_end])
        step_start = self.html.index("function stepPcbLayer(delta)")
        step_end = self.html.index("function formatLayerLabel(", step_start)
        self.assertIn("activeEye.focus({ preventScroll: true });", self.html[step_start:step_end])

    def test_arrow_steps_parts_nets_objects_and_shift_arrow_steps_layers_only(self) -> None:
        content_start = self.html.index("function stepSidebarContent(pane, delta)")
        content_end = self.html.index("function stepSidebarSelection(pane, delta)", content_start)
        content_body = self.html[content_start:content_end]
        self.assertIn("cp-3d-tab-parts", content_body)
        self.assertIn("cp-3d-tab-nets", content_body)
        self.assertIn("cp-app-nets", content_body)
        self.assertIn("cp-app-objects", content_body)
        self.assertNotIn("stepPcbLayer(", content_body)
        self.assertNotIn("view3dLayersList", content_body)
        self.assertIn("stepSidebarContent(targetPane, delta)", self.html)

        layer_start = content_end
        layer_end = self.html.index("function stepPcbLayer(delta)", layer_start)
        layer_body = self.html[layer_start:layer_end]
        self.assertIn("view3dLayersList", layer_body)
        self.assertIn("stepPcbLayer(delta)", layer_body)
        self.assertNotIn("cp-3d-tab-parts", layer_body)
        self.assertNotIn("cp-3d-tab-nets", layer_body)
        self.assertNotIn("cp-app-nets", layer_body)
        self.assertNotIn("cp-app-objects", layer_body)
        self.assertIn("stepSidebarSelection(targetPane, delta)", self.html)

    def test_viewer_shell_skip_target_nav_landmark_and_main_heading(self) -> None:
        self.assertIn(
            '<a href="#panel-cross-probe" class="sr-only sr-only-focusable">Skip to main content</a>',
            self.html,
        )
        self.assertIn(
            '<section id="panel-cross-probe" class="panel active" role="tabpanel" tabindex="-1">',
            self.html,
        )
        self.assertIn(
            "#panel-cross-probe:focus:not(:focus-visible) {\n  outline: none;\n}",
            self.html,
        )
        self.assertIn('<nav class="gem-view-nav" aria-label="View modes">', self.html)
        self.assertNotIn('<div class="gem-view-nav"', self.html)
        self.assertRegex(
            self.html,
            re.compile(
                r'<nav class="gem-view-nav" aria-label="View modes">[\s\S]*?</nav>\s*<div class="gem-spacer"></div>'
            ),
        )
        main_match = re.search(r'<main class="wrap gem-main">([\s\S]*?)</main>', self.html)
        self.assertIsNotNone(main_match, "Expected <main class=\"wrap gem-main\"> landmark")
        h1_in_main = re.findall(r'<h1\b[^>]*>[\s\S]*?</h1>', main_match.group(1), flags=re.IGNORECASE)
        self.assertEqual(len(h1_in_main), 1, f"Expected single <h1> inside <main>, found {len(h1_in_main)}")
        self.assertIn('class="sr-only"', h1_in_main[0])


if __name__ == "__main__":
    unittest.main()
