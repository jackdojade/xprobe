"""Tests for WCAG 2.2 SC 2.5.8 24px minimum target sizing and mobile topbar popup scrim."""

from __future__ import annotations

import functools
import http.server
import sys
import tempfile
import threading
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402
from tests.test_selection_render_perf import _build_synthetic_dataset  # noqa: E402


class TargetSizeStaticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_shared_target_min_token_and_utility_preserve_existing_ui_tokens(self) -> None:
        self.assertIn("--ui-btn-height: 36px;", self.html)
        self.assertIn("--ui-toolbar-btn-height: 24px;", self.html)
        self.assertIn("--ui-target-min: 24px;", self.html)
        self.assertIn(".cp-target-min {", self.html)
        self.assertIn("min-width: var(--ui-target-min, 24px);", self.html)
        self.assertIn("min-height: var(--ui-target-min, 24px);", self.html)

    def test_swatch_pick_uses_unclipped_color_input_and_swatch_color_var(self) -> None:
        start = self.html.index(".cp-kc-swatch-pick {")
        end = self.html.index(".cp-3d-layers-head {", start)
        swatch_css = self.html[start:end]
        self.assertNotIn("overflow: hidden;", swatch_css)
        self.assertIn("width: var(--ui-target-min, 24px);", swatch_css)
        self.assertIn("height: var(--ui-target-min, 24px);", swatch_css)
        self.assertIn(".cp-kc-swatch-pick::before", swatch_css)
        self.assertIn("background: var(--swatch-color, transparent);", swatch_css)
        self.assertIn("swLab.style.setProperty('--swatch-color', l.color);", self.html)
        self.assertIn("swLab.style.setProperty('--swatch-color', col);", self.html)

    def test_topbar_popup_backdrop_and_inert_sync_exist(self) -> None:
        self.assertIn('id="gem-topbar-backdrop"', self.html)
        self.assertIn("function syncTopbarPopupState()", self.html)
        self.assertIn("gemMain.inert = hasOpen;", self.html)
        self.assertIn("topbarBackdrop.addEventListener('click', () => closeTopbarPopups());", self.html)


class TargetSizeBrowserTests(unittest.TestCase):
    def test_computed_target_boxes_and_mobile_popup_scrim(self) -> None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright is not installed")

        dataset = _build_synthetic_dataset(num_nets=8, num_comps=8)
        dataset["pcb"]["profile"] = [[[0, 0], [125, 0], [125, 80], [0, 80]]]

        def assert_min_box(page, selector: str, min_w: float = 24.0, min_h: float = 24.0) -> int:
            boxes = page.evaluate(
                """(sel) => Array.from(document.querySelectorAll(sel)).map((el) => {
                    const r = el.getBoundingClientRect();
                    const cs = getComputedStyle(el);
                    return {
                        w: Math.round(r.width * 100) / 100,
                        h: Math.round(r.height * 100) / 100,
                        visible: r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none',
                    };
                }).filter((x) => x.visible)""",
                selector,
            )
            self.assertGreater(len(boxes), 0, f"No visible elements matched {selector}")
            for box in boxes:
                self.assertGreaterEqual(box["w"], min_w, f"{selector} width < {min_w}: {box}")
                self.assertGreaterEqual(box["h"], min_h, f"{selector} height < {min_h}: {box}")
            return len(boxes)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            html_path = tmp_path / "viewer.html"
            html_path.write_text(
                viewer_builder.render_standalone_viewer_html(dataset, pwa=False),
                encoding="utf-8",
            )
            pwa_dir = tmp_path / "pwa"
            viewer_builder.write_standalone_pwa(
                out_dir=pwa_dir,
                release_dir=tmp_path / "release",
                build_installers=False,
            )
            dummy_pdf = tmp_path / "schematic.pdf"
            dummy_pdf.write_bytes(b"%PDF-1.4\n%EOF\n")

            class QuietHandler(http.server.SimpleHTTPRequestHandler):
                def log_message(self, format: str, *args: object) -> None:
                    pass

            handler = functools.partial(QuietHandler, directory=str(pwa_dir))
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch(
                        executable_path="/usr/bin/google-chrome",
                        args=["--no-sandbox", "--disable-gpu", "--enable-unsafe-swiftshader"],
                    )
                    try:
                        # Desktop checks
                        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                        page = ctx.new_page()
                        page.goto(html_path.as_uri(), wait_until="load")
                        page.wait_for_timeout(300)

                        assert_min_box(page, "#cp-kc-layers-list .cp-kc-swatch-pick")
                        assert_min_box(page, '#cp-kc-layers-list .cp-kc-swatch-pick input[type="color"]')
                        assert_min_box(page, "#cp-kc-layers-list .cp-kc-eye")
                        self.assertTrue(
                            page.evaluate(
                                """() => {
                                    const sw = document.querySelector('#cp-kc-layers-list .cp-kc-swatch-pick');
                                    const inp = sw.querySelector('input[type="color"]');
                                    const r = sw.getBoundingClientRect();
                                    return document.elementFromPoint(r.left + 2, r.top + 2) === inp;
                                }"""
                            ),
                            "Clicking near edge of .cp-kc-swatch-pick must hit input[type=color]",
                        )

                        page.locator('[data-app-tab="objects"]').click()
                        page.wait_for_timeout(120)
                        assert_min_box(page, "#cp-kc-objects-list .cp-kc-slider")
                        assert_min_box(page, "#cp-kc-objects-list .cp-kc-eye")

                        page.locator('[data-app-tab="parts"]').click()
                        page.wait_for_timeout(120)
                        page.locator("#cp-app-parts .cp-sb-row-btn").first.click()
                        page.wait_for_timeout(150)
                        page.locator('[data-app-tab="props"]').click()
                        page.wait_for_timeout(120)
                        assert_min_box(page, "#cp-app-props .cp-kc-link-btn")

                        page.locator('[data-app-tab="layers"]').click()
                        page.wait_for_timeout(100)
                        page.locator("#cp-kc-layers-list .cp-kc-eye").first.click()
                        page.wait_for_timeout(120)
                        assert_min_box(page, "#cp-pcb-hint .cp-hint-btn")

                        page.evaluate(
                            """() => {
                                const modal = document.getElementById('gem-ar-setup-modal');
                                if (modal) modal.classList.add('open');
                                const sq = document.getElementById('ar-gen-square-row');
                                if (sq) sq.hidden = false;
                            }"""
                        )
                        page.wait_for_timeout(300)
                        self.assertEqual(assert_min_box(page, "#gem-ar-setup-modal .ar-info-tip"), 7)
                        ctx.close()

                        # PWA Add Files remove button (.gem-chk-rm)
                        pctx = browser.new_context(viewport={"width": 1440, "height": 900})
                        ppage = pctx.new_page()
                        ppage.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
                        ppage.wait_for_timeout(300)
                        ppage.locator("#gem-files-input").set_input_files(str(dummy_pdf))
                        ppage.wait_for_timeout(200)
                        assert_min_box(ppage, "#gem-add-files-modal .gem-chk-rm")
                        pctx.close()

                        # Mobile 390x844 popup scrim & inert isolation
                        mctx = browser.new_context(viewport={"width": 390, "height": 844})
                        mpage = mctx.new_page()
                        mpage.goto(html_path.as_uri(), wait_until="load")
                        mpage.wait_for_timeout(300)
                        mpage.evaluate("() => document.getElementById('cp-sch-sidebar')?.classList.remove('collapsed')")
                        mpage.locator("#gem-topbar-more-btn").click()
                        mpage.wait_for_timeout(200)
                        self.assertEqual(
                            mpage.evaluate(
                                """() => {
                                    const main = document.querySelector('main.wrap.gem-main');
                                    return {
                                        pop: document.getElementById('gem-topbar-more-popup').classList.contains('open'),
                                        bd: document.getElementById('gem-topbar-backdrop').classList.contains('open'),
                                        inert: main.inert && main.hasAttribute('inert'),
                                    };
                                }"""
                            ),
                            {"pop": True, "bd": True, "inert": True},
                        )
                        mpage.mouse.click(20, 400)
                        mpage.wait_for_timeout(200)
                        self.assertEqual(
                            mpage.evaluate(
                                """() => {
                                    const main = document.querySelector('main.wrap.gem-main');
                                    return {
                                        pop: document.getElementById('gem-topbar-more-popup').classList.contains('open'),
                                        bd: document.getElementById('gem-topbar-backdrop').classList.contains('open'),
                                        inert: main.inert || main.hasAttribute('inert'),
                                    };
                                }"""
                            ),
                            {"pop": False, "bd": False, "inert": False},
                        )
                        mctx.close()
                    finally:
                        browser.close()
            finally:
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
