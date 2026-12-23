"""Tests for non-interactive splitter shells with sibling separator track and step controls."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


SPLITTER_SPECS = [
    ("cp-sch-sb-resizer", "cp-sb-resizer", "Resize Schematic Properties panel", "cp-sch-sidebar"),
    ("cp-splitter", "cp-splitter", "Resize split workspace panes", "cp-pane-left cp-pane-right"),
    ("cp-pcb-sb-resizer", "cp-sb-resizer", "Resize PCB Appearance panel", "cp-pcb-sidebar"),
    ("cp-3d-sb-resizer", "cp-sb-resizer", "Resize 3D Model Appearance panel", "cp-3d-sidebar"),
    ("cp-ar-sb-resizer", "cp-sb-resizer", "Resize Live AR Appearance panel", "cp-ar-sidebar"),
]


class SplitterAccessibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_outer_splitter_wrappers_are_non_interactive_with_inner_separator_track(self) -> None:
        for elem_id, css_class, aria_label, aria_controls in SPLITTER_SPECS:
            pattern = re.compile(
                rf'<div\s+class="{re.escape(css_class)}"\s+id="{re.escape(elem_id)}">'
                rf'<div\s+class="cp-splitter-track"\s+role="separator"\s+tabindex="0"\s+'
                rf'aria-orientation="vertical"\s+aria-label="{re.escape(aria_label)}"\s+'
                rf'aria-controls="{re.escape(aria_controls)}"[^>]*></div></div>'
            )
            self.assertRegex(
                self.html,
                pattern,
                f"Expected plain outer wrapper #{elem_id} containing .cp-splitter-track[role=separator]",
            )

            # Outer wrapper must not have role, tabindex, or aria-* attributes
            outer_tag = re.search(rf'<div[^>]*\bid="{re.escape(elem_id)}"[^>]*>', self.html)
            self.assertIsNotNone(outer_tag, f"Missing outer wrapper #{elem_id}")
            assert outer_tag is not None
            tag_str = outer_tag.group(0)
            self.assertNotIn("role=", tag_str)
            self.assertNotIn("tabindex=", tag_str)
            self.assertNotIn("aria-", tag_str)

    def test_init_accessible_splitter_binds_separator_to_track_and_sibling_controls_group(self) -> None:
        start = self.html.index("function initAccessibleSplitter(cfg)")
        end = self.html.index("function wireSidebarResizer(", start)
        body = self.html[start:end]

        self.assertIn("let trackEl = handle.querySelector('.cp-splitter-track');", body)
        self.assertIn("trackEl.setAttribute('role', 'separator');", body)
        self.assertIn("trackEl.setAttribute('aria-orientation', 'vertical');", body)
        self.assertNotIn("handle.setAttribute('role'", body)
        self.assertNotIn("handle.setAttribute('tabindex'", body)
        self.assertNotIn("handle.setAttribute('aria-", body)

        # Sibling controls group with role="group" and aria-label
        self.assertIn("controlsEl.setAttribute('role', 'group');", body)
        self.assertIn("controlsEl.setAttribute('aria-label', controlsLabel);", body)
        self.assertIn("handle.appendChild(controlsEl);", body)
        self.assertNotIn("trackEl.appendChild(controlsEl);", body)

        # Events and disabled/focus management bound to trackEl while .dragging stays on handle
        self.assertIn("trackEl.addEventListener('pointerdown'", body)
        self.assertIn("trackEl.addEventListener('pointermove'", body)
        self.assertIn("trackEl.addEventListener('pointerup'", body)
        self.assertIn("trackEl.addEventListener('pointercancel'", body)
        self.assertIn("trackEl.addEventListener('click'", body)
        self.assertIn("trackEl.addEventListener('keydown'", body)
        self.assertIn("handle.classList.add('dragging');", body)
        self.assertIn("handle.classList.remove('dragging');", body)
        self.assertIn("trackEl.focus();", body)
        self.assertIn("trackEl.removeAttribute('tabindex');", body)
        self.assertIn("trackEl.setAttribute('aria-disabled', 'true');", body)

    def test_splitter_css_targets_track_and_preserves_flex_order_and_dragging(self) -> None:
        self.assertIn(".cp-splitter-track {", self.html)
        self.assertIn(".cp-splitter-track:focus-visible {", self.html)
        self.assertIn(".cp-splitter:hover > .cp-splitter-track,", self.html)
        self.assertIn(".cp-sb-resizer:hover > .cp-splitter-track,", self.html)
        self.assertIn(".cp-splitter.dragging > .cp-splitter-controls,", self.html)
        self.assertIn(".cp-sb-resizer.dragging > .cp-splitter-controls {", self.html)
        self.assertIn(".cp-pane-left .cp-pane-body > .cp-sb-resizer {", self.html)
        self.assertIn(".cp-pane-right .cp-pane-body > .cp-sb-resizer {", self.html)
        self.assertIn('.cp-split[data-split-dir="horizontal"] .cp-splitter > .cp-splitter-track {', self.html)
        self.assertIn('.cp-split[data-split-dir="horizontal"] .cp-splitter > .cp-splitter-controls {', self.html)


if __name__ == "__main__":
    unittest.main()
