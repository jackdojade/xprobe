#!/usr/bin/env python3
"""Unit tests for hardened macOS WKWebView source, universal build wiring, and meta CSP."""

from __future__ import annotations

import base64
import gzip
import plistlib
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / "source"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder as vb  # noqa: E402


META_CSP_RE = re.compile(
    r'<meta\s+http-equiv=["\']Content-Security-Policy["\']\s+content="([^"]+)"\s*/?>',
    re.IGNORECASE,
)


class TestMetaCspRendering(unittest.TestCase):
    def test_pwa_empty_dataset_emits_strict_meta_csp(self) -> None:
        html = vb.render_standalone_viewer_html(None, pwa=True)
        self.assertNotIn("__META_CSP_TAG__", html)

        match = META_CSP_RE.search(html)
        self.assertIsNotNone(match, "Expected <meta http-equiv='Content-Security-Policy'> in PWA HTML")
        policy = match.group(1)

        for directive in (
            "default-src 'self'",
            "script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'",
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' blob: data:",
            "media-src 'self' blob:",
            "worker-src 'self' blob:",
            "connect-src 'self' data: blob:",
            "font-src 'self'",
            "object-src 'none'",
            "base-uri 'none'",
            "form-action 'none'",
        ):
            self.assertIn(directive, policy)

        # Directives ignored or rejected in <meta> CSP must be omitted
        self.assertNotIn("frame-ancestors", policy)
        self.assertNotIn("upgrade-insecure-requests", policy)

        # Externalized app.js script must be used instead of inline JS
        self.assertIn('<script src="./app.js" defer></script>', html)

    def test_headers_file_matches_meta_csp_and_adds_http_only_directives(self) -> None:
        self.assertIn(f"Content-Security-Policy: {vb._PWA_META_CSP_POLICY}; frame-ancestors 'none'; upgrade-insecure-requests", vb._PWA_HEADERS_FILE)

    def test_non_pwa_and_embedded_dataset_omit_strict_meta_csp(self) -> None:
        cases = [
            (None, False),
            ({"meta": {"title": "Test"}}, False),
            ({"meta": {"title": "Test"}}, True),
        ]
        for dataset, pwa in cases:
            with self.subTest(dataset=bool(dataset), pwa=pwa):
                html = vb.render_standalone_viewer_html(dataset, pwa=pwa)
                self.assertNotIn("__META_CSP_TAG__", html)
                self.assertIsNone(
                    META_CSP_RE.search(html),
                    "Inline-script HTML exports must not emit strict meta CSP without 'unsafe-inline'",
                )
                self.assertIn("window.__CROSSPROBE_DATA__", html)
                self.assertIn("<script>", html)


class TestMacosWkWebViewSource(unittest.TestCase):
    def setUp(self) -> None:
        self.src_dir = SOURCE_DIR / "macos_template" / "src"
        self.main_m = self.src_dir / "main.m"
        self.reset_sh = SOURCE_DIR / "macos_template" / "Contents" / "Resources" / "reset-profile.sh"
        self.run_sh = SOURCE_DIR / "macos_template" / "Contents" / "Resources" / "run.sh"

    def test_objc_source_contains_required_delegates_and_isolation(self) -> None:
        self.assertTrue(self.main_m.is_file(), f"Missing Objective-C source: {self.main_m}")
        src = self.main_m.read_text(encoding="utf-8")

        required_symbols = (
            "WKNavigationDelegate",
            "WKUIDelegate",
            "decidePolicyForNavigationAction:",
            "WKNavigationActionPolicyAllow",
            "WKNavigationActionPolicyCancel",
            "createWebViewWithConfiguration:",
            "NSWorkspace",
            "openURL:",
            "WKContentRuleList",
            "WKContentRuleListStore",
            "compileContentRuleListForIdentifier:",
            "loadFileURL:",
            "allowingReadAccessToURL:",
            "URLByResolvingSymlinksInPath",
            "setupMainMenu",
            "runJavaScriptAlertPanelWithMessage:",
            "runOpenPanelWithParameters:",
            "window.__SCH_PCB_DESKTOP_APP__ = true;",
            "SCHPCBViewerMainWindow",
            "WKWebsiteDataStore",
            "defaultDataStore",
            "javaScriptCanOpenWindowsAutomatically = NO",
        )
        for sym in required_symbols:
            self.assertIn(sym, src, f"Missing required Objective-C symbol/behavior: {sym}")

        # Must not enable insecure file-URL cross-reads in code
        code_without_comments = re.sub(r"/\*[\s\S]*?\*/", "", src)
        code_without_comments = re.sub(r"//.*", "", code_without_comments)
        self.assertNotIn("allowFileAccessFromFileURLs", code_without_comments)
        self.assertNotIn("allowUniversalAccessFromFileURLs", code_without_comments)

        # Must block outbound network schemes in WKContentRuleList
        self.assertIn("^https?://", src)
        self.assertIn("^wss?://", src)
        self.assertIn("^ftp://", src)

    def test_reset_profile_and_run_sh_bundle_id_compatibility(self) -> None:
        reset_txt = self.reset_sh.read_text(encoding="utf-8")
        run_txt = self.run_sh.read_text(encoding="utf-8")
        self.assertIn('BUNDLE_ID="top.jackdojade.xprobe"', reset_txt)
        self.assertIn("SCH-PCB Viewer", reset_txt)
        self.assertIn("<string>top.jackdojade.xprobe</string>", run_txt)
        self.assertIn("<string>11.0</string>", run_txt)


class TestMacosUniversalBuildOrchestration(unittest.TestCase):
    def test_compile_skips_gracefully_on_non_darwin(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_bin = Path(td) / "SCH-PCB Viewer"
            with mock.patch.object(vb.sys, "platform", "linux"):
                res = vb._compile_macos_viewer_binary(SOURCE_DIR / "macos_template" / "src", out_bin)
            self.assertIsNone(res)
            self.assertFalse(out_bin.exists())

    def test_compile_invokes_arm64_x86_64_clang_and_lipo_on_darwin(self) -> None:
        recorded_cmds: list[list[str]] = []

        def fake_run(cmd: list[str], check: bool = False, **kwargs: object) -> mock.Mock:
            recorded_cmds.append(cmd)
            if "-o" in cmd:
                Path(cmd[cmd.index("-o") + 1]).write_bytes(b"slice")
            elif "-output" in cmd:
                Path(cmd[cmd.index("-output") + 1]).write_bytes(b"universal")
            return mock.Mock(returncode=0)

        with tempfile.TemporaryDirectory() as td:
            out_bin = Path(td) / "SCH-PCB Viewer"
            with (
                mock.patch.object(vb.sys, "platform", "darwin"),
                mock.patch.object(vb.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}"),
                mock.patch.object(vb.subprocess, "run", side_effect=fake_run),
            ):
                res = vb._compile_macos_viewer_binary(SOURCE_DIR / "macos_template" / "src", out_bin)

            self.assertEqual(res, out_bin)
            self.assertTrue(out_bin.is_file())
            self.assertEqual(len(recorded_cmds), 3)

            arm_cmd, x86_cmd, lipo_cmd = recorded_cmds
            self.assertIn("arm64", arm_cmd)
            self.assertIn("x86_64", x86_cmd)
            for c in (arm_cmd, x86_cmd):
                self.assertIn("-mmacosx-version-min=11.0", c)
                self.assertIn("-fobjc-arc", c)
                self.assertIn("Cocoa", c)
                self.assertIn("WebKit", c)
                self.assertTrue(any(arg.endswith("main.m") for arg in c))

            self.assertEqual(lipo_cmd[0], "/usr/bin/lipo")
            self.assertIn("-create", lipo_cmd)
            self.assertIn(str(out_bin), lipo_cmd)

    def test_macos_installer_skips_cleanly_when_tools_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_dmg = Path(td) / "Install_xprobe.dmg"
            with (
                mock.patch.object(vb.sys, "platform", "darwin"),
                mock.patch.object(vb.shutil, "which", return_value=None),
            ):
                res = vb._write_macos_all_in_one_installer(Path(td), out_dmg)
            self.assertIsNone(res)
            self.assertFalse(out_dmg.exists())


class TestIosMobileconfigMetaCspCompatibility(unittest.TestCase):
    def test_mobileconfig_strips_strict_meta_csp_before_inlining_scripts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            viewer_dir = Path(td) / "viewer"
            (viewer_dir / "vendor").mkdir(parents=True)
            (viewer_dir / "icons").mkdir(parents=True)

            index_html = vb.render_standalone_viewer_html(None, pwa=True)
            self.assertIsNotNone(META_CSP_RE.search(index_html))

            (viewer_dir / "index.html").write_text(index_html, encoding="utf-8")
            (viewer_dir / "app.js").write_text("console.log('app');", encoding="utf-8")
            (viewer_dir / "processor.js").write_text("console.log('proc');", encoding="utf-8")
            (viewer_dir / "vendor" / "pdf.min.mjs").write_text("export {};", encoding="utf-8")
            (viewer_dir / "vendor" / "pdf.worker.min.mjs").write_text("export {};", encoding="utf-8")
            (viewer_dir / "icons" / "apple-touch-icon.png").write_bytes(b"\x89PNG\r\n\x1a\n")

            out_mc = Path(td) / "Install_xprobe.mobileconfig"
            vb._write_ios_all_in_one_mobileconfig(viewer_dir, out_mc)
            profile = plistlib.loads(out_mc.read_bytes())
            data_url = profile["PayloadContent"][0]["URL"]
            bootstrap_b64 = data_url.split(",", 1)[1]
            bootstrap_html = base64.b64decode(bootstrap_b64).decode("utf-8")
            m = re.search(r'const s="([^"]+)"', bootstrap_html)
            self.assertIsNotNone(m)
            inlined_html = gzip.decompress(base64.b64decode(m.group(1))).decode("utf-8")
            self.assertIsNone(
                META_CSP_RE.search(inlined_html),
                "iOS mobileconfig must strip strict meta CSP before inlining scripts",
            )
            self.assertIn("window.__SCH_PCB_DESKTOP_APP__ = true;", inlined_html)


if __name__ == "__main__":
    unittest.main()
