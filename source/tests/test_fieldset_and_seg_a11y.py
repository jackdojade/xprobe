"""Tests for native fieldset/legend radio groups and shared segmented toggle helper."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class FieldsetAndSegmentedToggleAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        cls.html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)
        cls.pwa_js = viewer_builder.render_standalone_pwa_js()

    def test_pcb_radio_groups_use_native_fieldset_and_legend(self) -> None:
        for html in (self.html_inline, self.html_pwa):
            # 1. Not-active layers radio group keeps id="cp-dim-lbl" and data-hk-text on <legend>
            self.assertRegex(
                html,
                re.compile(
                    r'<fieldset\s+class="cp-kc-fieldset">\s*'
                    r'<legend\s+class="cp-kc-opt-lbl"\s+id="cp-dim-lbl"\s+data-hk-text="Not-active layers\{hk:H\}:">'
                    r'Not-active layers \(H\):</legend>\s*'
                    r'<div\s+class="cp-kc-radios"\s+id="cp-dim-radios">.*?</div>\s*'
                    r'</fieldset>',
                    re.DOTALL,
                ),
            )
            # 2. Net colors radio group
            self.assertRegex(
                html,
                re.compile(
                    r'<fieldset\s+class="cp-kc-fieldset">\s*'
                    r'<legend\s+class="cp-kc-opt-lbl">Net colors:</legend>\s*'
                    r'<div\s+class="cp-kc-radios"\s+id="cp-netcolor-radios">.*?</div>\s*'
                    r'</fieldset>',
                    re.DOTALL,
                ),
            )
            # 3. Net labels radio group
            self.assertRegex(
                html,
                re.compile(
                    r'<fieldset\s+class="cp-kc-fieldset">\s*'
                    r'<legend\s+class="cp-kc-opt-lbl">Net labels:</legend>\s*'
                    r'<div\s+class="cp-kc-radios"\s+id="cp-netlbl-radios">.*?</div>\s*'
                    r'</fieldset>',
                    re.DOTALL,
                ),
            )

    def test_fieldset_and_legend_css_resets_preserve_layout(self) -> None:
        self.assertIn(".cp-kc-fieldset {", self.html_inline)
        self.assertIn("border: 0;", self.html_inline)
        self.assertIn("min-inline-size: 0;", self.html_inline)
        self.assertIn("legend.cp-kc-opt-lbl {", self.html_inline)
        self.assertIn("padding: 0;", self.html_inline)

    def test_ar_segmented_controls_render_initial_aria_pressed_and_roving_tabindex(self) -> None:
        for html in (self.html_inline, self.html_pwa):
            # #ar-side-seg
            self.assertRegex(
                html,
                re.compile(
                    r'<div[^>]*id="ar-side-seg"[^>]*role="group"[^>]*aria-label="Board side"[^>]*>\s*'
                    r'<button[^>]*class="gem-seg-btn active"[^>]*data-ar-side="auto"[^>]*aria-pressed="true"[^>]*>Auto</button>\s*'
                    r'<button[^>]*class="gem-seg-btn"[^>]*data-ar-side="top"[^>]*aria-pressed="false"[^>]*tabindex="-1"[^>]*>Top</button>\s*'
                    r'<button[^>]*class="gem-seg-btn"[^>]*data-ar-side="bottom"[^>]*aria-pressed="false"[^>]*tabindex="-1"[^>]*>Bot</button>\s*'
                    r'</div>',
                    re.DOTALL,
                ),
            )
            # #ar-gen-preview-mode
            self.assertRegex(
                html,
                re.compile(
                    r'<div[^>]*id="ar-gen-preview-mode"[^>]*role="group"[^>]*aria-label="Preview scale"[^>]*>\s*'
                    r'<button[^>]*class="gem-seg-btn active"[^>]*data-preview-mode="fit"[^>]*aria-pressed="true"[^>]*>Fit page</button>\s*'
                    r'<button[^>]*class="gem-seg-btn"[^>]*data-preview-mode="actual"[^>]*aria-pressed="false"[^>]*tabindex="-1"[^>]*>Actual dimensions</button>\s*'
                    r'</div>',
                    re.DOTALL,
                ),
            )
            # #ar-gen-type
            self.assertRegex(
                html,
                re.compile(
                    r'<div[^>]*id="ar-gen-type"[^>]*role="group"[^>]*aria-label="Board type"[^>]*>\s*'
                    r'<button[^>]*class="gem-seg-btn active"[^>]*data-board-type="aruco"[^>]*aria-pressed="true"[^>]*>ArUco Grid</button>\s*'
                    r'<button[^>]*class="gem-seg-btn"[^>]*data-board-type="charuco"[^>]*aria-pressed="false"[^>]*tabindex="-1"[^>]*>ChArUco Grid</button>\s*'
                    r'</div>',
                    re.DOTALL,
                ),
            )

    def test_shared_segmented_helper_is_exposed_and_wired_to_all_six_groups(self) -> None:
        self.assertIn("window.__XPROBE_SEG_GROUP__ = {", self.html_inline)
        self.assertIn("function syncSegGroupRovingTabindex(groupEl)", self.html_inline)
        self.assertIn("function setSegmentedActive(groupEl, activeBtn)", self.html_inline)
        self.assertIn("function initAccessibleSegGroup(groupEl)", self.html_inline)
        self.assertIn("__XPROBE_SEG_GROUP__", self.pwa_js)

        # All 6 .gem-seg toggle groups are initialized and updated via the shared helper
        for snippet in (
            "initAccessibleSegGroup(arSideSeg);",
            "setSegmentedActive(arSideSeg, btn);",
            "initAccessibleSegGroup(arGenType);",
            "setSegmentedActive(arGenType, activeBtn);",
            "initAccessibleSegGroup(arGenPreviewModeSeg);",
            "setSegmentedActive(arGenPreviewModeSeg, btn);",
            "initAccessibleSegGroup(autoUpdateSegEl);",
            "setSegmentedActive(autoUpdateSegEl,",
            "initAccessibleSegGroup(themeSegEl);",
            "setSegmentedActive(themeSegEl, activeThemeBtn);",
            "initAccessibleSegGroup(shortcutsSegEl);",
            "setSegmentedActive(shortcutsSegEl, activeShortcutBtn);",
        ):
            self.assertIn(snippet, self.html_inline, f"Expected shared helper wiring: {snippet}")

    def test_howto_tabs_tablist_semantics_untouched(self) -> None:
        self.assertRegex(
            self.html_inline,
            re.compile(r'<div[^>]*class="gem-seg howto-tabs"[^>]*role="tablist"[^>]*>'),
        )


if __name__ == "__main__":
    unittest.main()
