"""Tests for 320px/400% zoom reflow: split direction, fluid sidebars, resizer clamping, and modal wrapping."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class ReflowLayoutTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_compute_split_direction_stacks_narrow_viewports_below_640px(self) -> None:
        start = self.html.index("function computeSplitDirection()")
        end = self.html.index("function applySplitOrientation(", start)
        body = self.html[start:end]
        self.assertIn("if (w < 640)", body)
        self.assertIn("return 'horizontal';", body)

    def test_shared_sidebar_css_enforces_max_width_and_fluid_narrow_sizing(self) -> None:
        base_start = self.html.index(".cp-kc-sidebar {")
        base_end = self.html.index(".cp-kc-sidebar.resizing {", base_start)
        base_css = self.html[base_start:base_end]
        self.assertIn("max-width: 100%;", base_css)

        media_start = self.html.index("@media (max-width: 760px) {")
        media_end = self.html.index(".cp-3d-viewcube-wrap {", media_start)
        media_css = self.html[media_start:media_end]
        self.assertIn("width: min(210px, 100%);", media_css)
        self.assertIn("max-width: 100%;", media_css)
        self.assertIn("flex: 0 1 min(210px, 100%);", media_css)

    def test_wire_sidebar_resizer_clamps_bounds_and_stale_inline_styles_on_resize(self) -> None:
        start = self.html.index("function wireSidebarResizer(handle, sidebarEl, panelName)")
        end = self.html.index("const view3dSbResizer =", start)
        body = self.html[start:end]
        self.assertIn("const minW = paneW > 0 ? Math.min(baseMinW, paneW) : baseMinW;", body)
        self.assertIn("const maxW = paneW > 0 ? Math.min(paneW, Math.max(minW, Math.round(paneW - 140)))", body)
        self.assertIn("sidebarEl.style.removeProperty('width');", body)
        self.assertIn("sidebarEl.style.removeProperty('flex');", body)
        self.assertIn("ctrl?.syncAria();", body)
        self.assertIn("window.addEventListener('resize', scheduleClampSidebarWidth);", body)

    def test_shared_modal_styles_wrap_long_code_and_paths_without_horizontal_overflow(self) -> None:
        terms_start = self.html.index(".gem-terms-body {")
        terms_end = self.html.index(".gem-terms-body h3 {", terms_start)
        terms_css = self.html[terms_start:terms_end]
        self.assertIn("min-width: 0;", terms_css)
        self.assertIn("overflow-wrap: anywhere;", terms_css)
        self.assertIn("word-break: break-word;", terms_css)

        modal_start = self.html.index(".gem-modal {")
        modal_end = self.html.index(".gem-modal-head {", modal_start)
        modal_css = self.html[modal_start:modal_end]
        self.assertIn("min-width: 0;", modal_css)
        self.assertIn(".gem-modal code {", modal_css)
        self.assertIn("overflow-wrap: anywhere;", modal_css)
        self.assertIn("word-break: break-word;", modal_css)

        clear_start = self.html.index(".gem-clear-status {")
        clear_end = self.html.index(".gem-field-lbl {", clear_start)
        clear_css = self.html[clear_start:clear_end]
        self.assertIn("min-width: 0;", clear_css)
        self.assertIn("overflow-wrap: anywhere;", clear_css)
        self.assertIn("word-break: break-word;", clear_css)


if __name__ == "__main__":
    unittest.main()
