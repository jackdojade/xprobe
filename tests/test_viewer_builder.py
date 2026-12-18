"""Tests for local font bundling and no-referrer enforcement in viewer_builder."""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / "source"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402

REFERRER_META_RE = re.compile(
    r"""<meta\b(?=[^>]*\bname=["']referrer["'])(?=[^>]*\bcontent=["']no-referrer["'])[^>]*>""",
    re.IGNORECASE,
)
FONT_URL_RE = re.compile(r"""url\(['"]?(\./fonts/[^)'"]+\.woff2)['"]?\)""")
APP_SHELL_FONT_RE = re.compile(r"""['"](\./fonts/[^'"]+\.woff2)['"]""")

EXPECTED_FONTS = {
    "./fonts/roboto-400.woff2",
    "./fonts/roboto-600.woff2",
    "./fonts/roboto-mono-400.woff2",
    "./fonts/roboto-mono-600.woff2",
    "./fonts/roboto-mono-700.woff2",
    "./fonts/space-grotesk-500.woff2",
    "./fonts/space-grotesk-700.woff2",
}


class ViewerBuilderFontAndReferrerTests(unittest.TestCase):
    def _assert_no_external_fonts_and_single_referrer(self, html: str, mode: str) -> None:
        self.assertNotIn("fonts.googleapis.com", html, f"{mode} must not reference fonts.googleapis.com")
        self.assertNotIn("fonts.gstatic.com", html, f"{mode} must not reference fonts.gstatic.com")
        self.assertNotIn("__FONT_HEAD_TAGS__", html, f"{mode} must not contain leftover __FONT_HEAD_TAGS__")

        referrer_matches = REFERRER_META_RE.findall(html)
        self.assertEqual(
            len(referrer_matches),
            1,
            f"{mode} must contain exactly one no-referrer meta tag, found {len(referrer_matches)}",
        )

    def test_render_standalone_viewer_html_pwa_false_and_true(self) -> None:
        cases = [
            ("pwa=False (dataset=None)", viewer_builder.render_standalone_viewer_html(None, pwa=False)),
            (
                "pwa=False (with dataset)",
                viewer_builder.render_standalone_viewer_html({"project": "test"}, pwa=False),
            ),
            ("pwa=True (dataset=None)", viewer_builder.render_standalone_viewer_html(None, pwa=True)),
        ]
        for label, html in cases:
            with self.subTest(mode=label):
                self._assert_no_external_fonts_and_single_referrer(html, label)
                referenced_fonts = set(FONT_URL_RE.findall(html))
                self.assertEqual(referenced_fonts, EXPECTED_FONTS)

    def test_all_referenced_fonts_exist_in_vendor_pwa_and_app_shell_assets(self) -> None:
        html_non_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        referenced_non_pwa = set(FONT_URL_RE.findall(html_non_pwa))
        referenced_pwa = set(FONT_URL_RE.findall(html_pwa))
        self.assertEqual(referenced_non_pwa, referenced_pwa)
        self.assertTrue(referenced_pwa, "Expected @font-face rules referencing ./fonts/*.woff2")

        app_shell_fonts = set(APP_SHELL_FONT_RE.findall(viewer_builder._PWA_SERVICE_WORKER_BODY))
        self.assertEqual(referenced_pwa, app_shell_fonts)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "viewer"
            viewer_builder.write_standalone_pwa(
                out_dir=out_dir,
                release_dir=Path(tmpdir) / "release",
                build_installers=False,
            )

            sw_js = (out_dir / "sw.js").read_text(encoding="utf-8")
            for rel_font in sorted(referenced_pwa):
                filename = Path(rel_font).name
                vendor_path = viewer_builder.VENDOR_DIR / "fonts" / filename
                viewer_path = out_dir / "fonts" / filename

                self.assertTrue(vendor_path.is_file(), f"Missing vendored font: {vendor_path}")
                self.assertGreater(vendor_path.stat().st_size, 0, f"Empty vendored font: {vendor_path}")
                self.assertTrue(viewer_path.is_file(), f"Missing built PWA font: {viewer_path}")
                self.assertEqual(
                    vendor_path.read_bytes(),
                    viewer_path.read_bytes(),
                    f"Built font differs from vendored source: {filename}",
                )
                self.assertIn(f"'{rel_font}'", sw_js, f"Missing font in sw.js APP_SHELL_ASSETS: {rel_font}")


if __name__ == "__main__":
    unittest.main()
