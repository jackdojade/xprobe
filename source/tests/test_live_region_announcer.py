"""Tests for the centralized live-region announcer and decoupled folder status button."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class LiveRegionAnnouncerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_persistent_live_regions_in_body_outside_view_pool_and_modals(self) -> None:
        polite_tag = '<div id="xprobe-live-polite" class="sr-only" role="status" aria-live="polite" aria-atomic="true"></div>'
        assertive_tag = '<div id="xprobe-live-assertive" class="sr-only" role="alert" aria-live="assertive" aria-atomic="true"></div>'
        self.assertIn(polite_tag, self.html)
        self.assertIn(assertive_tag, self.html)

        # Both live regions must appear after the closing modal/toast markup and before scripts/</body>
        toast_idx = self.html.index('id="gem-update-toast"')
        polite_idx = self.html.index(polite_tag)
        assertive_idx = self.html.index(assertive_tag)
        body_end_idx = self.html.index('</body>')
        self.assertLess(toast_idx, polite_idx)
        self.assertLess(polite_idx, assertive_idx)
        self.assertLess(assertive_idx, body_end_idx)

    def test_sr_only_css_uses_clipping_not_display_none(self) -> None:
        m = re.search(r"\.sr-only\s*\{([^}]*)\}", self.html, re.DOTALL)
        self.assertIsNotNone(m, "Expected .sr-only CSS rule")
        rule = m.group(1)
        self.assertIn("clip-path: inset(50%)", rule)
        self.assertIn("overflow: hidden", rule)
        self.assertNotIn("display: none", rule)
        self.assertNotIn("visibility: hidden", rule)

    def test_folder_status_decoupled_from_role_button(self) -> None:
        self.assertNotIn("folderStatus.setAttribute('role', 'button')", self.html)
        self.assertNotIn("folderStatus.setAttribute('tabindex', '0')", self.html)
        self.assertIn(
            '<button type="button" class="gem-btn gem-btn-primary gem-btn-sm gem-load-staged-btn" id="gem-load-staged-btn">Load files</button>',
            self.html,
        )

    def test_announce_status_helper_and_key_call_sites_present(self) -> None:
        self.assertIn("window.announceStatus = announceStatus;", self.html)
        self.assertIn("dedupeKey: 'add-files-cce-warn'", self.html)
        self.assertIn("dedupeKey: 'add-files-error'", self.html)
        self.assertIn("dedupeKey: 'add-files-stage'", self.html)
        self.assertIn("dedupeKey: 'add-files-progress'", self.html)
        self.assertIn("dedupeKey: 'add-files-success'", self.html)
        self.assertIn("dedupeKey: 'ar-status'", self.html)
        self.assertIn("dedupeKey: 'ar-align-prompt'", self.html)
        self.assertIn("dedupeKey: 'ar-calib-quality'", self.html)
        self.assertIn("dedupeKey: 'ar-calib-capture'", self.html)
        self.assertIn("dedupeKey: 'ar-gen-status'", self.html)
        self.assertIn("dedupeKey: 'ar-gen-pdf-error'", self.html)
        self.assertIn("dedupeKey: 'cp-pcb-hint'", self.html)
        self.assertIn("dedupeKey: 'cp-3d-empty'", self.html)

    def test_existing_live_regions_preserved(self) -> None:
        self.assertIn('id="cp-3d-vc-tip" aria-live="polite"', self.html)
        self.assertIn('id="cp-ar-perm-card" role="alert" hidden', self.html)
        self.assertIn('id="gem-clear-data-status" role="status" aria-live="polite"', self.html)
        self.assertIn('id="gem-update-toast" role="status" aria-live="polite"', self.html)


if __name__ == "__main__":
    unittest.main()
