"""Tests for Single-key shortcuts mode, modifier remap, and focus-scoped pane shortcuts."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class KeyboardShortcutsModeTests(unittest.TestCase):
    def test_settings_modal_and_persistence_rendered_in_inline_and_pwa(self) -> None:
        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        for html in (html_inline, html_pwa):
            # Settings segmented control with Standard, Alt+Shift, Off and aria-pressed
            self.assertIn('id="gem-shortcuts-lbl">Single-key shortcuts</span>', html)
            self.assertIn('id="gem-shortcuts-standard" data-gem-shortcuts="standard" aria-pressed="true"', html)
            self.assertIn('id="gem-shortcuts-altshift" data-gem-shortcuts="alt-shift" aria-pressed="false"', html)
            self.assertIn('id="gem-shortcuts-off" data-gem-shortcuts="off" aria-pressed="false"', html)

            # Focusable viewport containers
            for pane_id in ("cp-view-sch", "cp-view-pcb", "cp-view-3d", "cp-view-ar"):
                self.assertIn(f'id="{pane_id}"', html)
                self.assertRegex(
                    html,
                    rf'id="{pane_id}"[^>]*tabindex="0"',
                    f"{pane_id} must be keyboard focusable with tabindex='0'",
                )

            # Hotkeys tab single-key badge annotations
            for key_label in ("A", "?", "1", "5", "+", "-", "H", "V", "T", "B", "I", "P", "O", "F", "Space", "X", "C", "R"):
                self.assertIn(f'data-single-key="{key_label}"', html)

        # Shared synchronous shortcut state, e.code normalizer, focus scoping, and localStorage erasure
        self.assertIn("window.__XPROBE_SHORTCUTS__", html_inline)
        self.assertIn("sch_odb_viewer_shortcut_mode_v1", html_inline)
        self.assertIn("localStorage.removeItem(SHORTCUT_MODE_KEY);", html_inline)
        self.assertIn("applyShortcutMode('standard', { skipPersist: true });", html_inline)
        self.assertIn("resolveFocusedPane", html_inline)
        self.assertIn("e.key === 'F1'", html_inline)
        self.assertIn(".cp-view:focus-visible", html_inline)
        # Compact modifier symbols, macOS label sync, modal tooltip suppression, and Settings arrow-key nav
        self.assertIn("shortcutsAltShiftBtn.textContent = altShiftLabel;", html_inline)
        self.assertIn("isMacPlatform ? '⌥⇧' : 'Alt+⇧'", html_inline)
        self.assertIn("isMacPlatform ? '⌘' : 'Ctrl'", html_inline)
        self.assertIn("data-tip-suppressed", html_inline)
        self.assertIn("syncHints", html_inline)
        self.assertIn('data-hk-text="Not-active layers{hk:H}:"', html_inline)
        self.assertIn('data-hk-text="Flip board view{hk:V}"', html_inline)
        self.assertIn('data-hk-text="X-Ray view{hk:X}"', html_inline)
        self.assertIn('data-hk-text="Clear alignment{hk:R}"', html_inline)
        self.assertIn('data-hk-text="Capture frame{hk:C}"', html_inline)
        self.assertIn('data-hk-title="Fit Model{hk:F / =Home}"', html_inline)
        self.assertIn('data-hk-title="Set default Top view{hk:Space}"', html_inline)
        self.assertIn('data-hk-aria="Start or stop Live AR{hk:F}"', html_inline)
        self.assertIn('data-hk-aria="Set camera light ON or OFF{hk:T}"', html_inline)
        self.assertIn("initAccessibleSegGroup(shortcutsSegEl);", html_inline)
        self.assertIn("initAccessibleSegGroup(themeSegEl);", html_inline)
        self.assertIn('id="gem-shortcuts-seg"', html_inline)
        self.assertIn('id="gem-theme-seg"', html_inline)
        self.assertIn('id="gem-theme-auto" data-gem-theme="auto" aria-pressed="true"', html_inline)

    def test_howto_modal_tab_panels_are_keyboard_focusable(self) -> None:
        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        for html in (html_inline, html_pwa):
            for idx in range(1, 7):
                self.assertRegex(
                    html,
                    rf'<div[^>]*id="howto-panel-{idx}"[^>]*role="tabpanel"[^>]*aria-labelledby="howto-tab-{idx}"[^>]*tabindex="0"',
                    f"#howto-panel-{idx} must include role='tabpanel', aria-labelledby='howto-tab-{idx}', and tabindex='0'",
                )
            self.assertRegex(
                html,
                r"\.howto-panel:focus-visible\s*\{[^}]*outline-offset:\s*-2px;",
                ".howto-panel:focus-visible must inset the focus outline with outline-offset: -2px",
            )


if __name__ == "__main__":
    unittest.main()
