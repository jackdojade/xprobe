"""Tests for local font bundling and no-referrer enforcement in viewer_builder."""

from __future__ import annotations

import base64
import gzip
import io
import plistlib
import re
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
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


class ViewerBuilderAndroidWebViewHardeningTests(unittest.TestCase):
    @staticmethod
    def _extract_pwa_header(header_name: str) -> str:
        prefix = f"{header_name}:"
        for line in viewer_builder._PWA_HEADERS_FILE.splitlines():
            stripped = line.strip()
            if stripped.startswith(prefix):
                return stripped[len(prefix):].strip()
        raise AssertionError(f"Header {header_name!r} not found in _PWA_HEADERS_FILE")

    @staticmethod
    def _viewer_builder_source() -> str:
        return (SOURCE_DIR / "viewer_builder.py").read_text(encoding="utf-8")

    def test_android_webview_disables_cookies_and_legacy_websql(self) -> None:
        src = self._viewer_builder_source()
        self.assertIn("import android.webkit.CookieManager;", src)
        self.assertNotIn("settings.setDatabaseEnabled(true);", src)
        self.assertIn("settings.setDomStorageEnabled(true);", src)

        load_idx = src.index("webView.loadUrl(START_URL);")
        for snippet in (
            "CookieManager.getInstance()",
            "setAcceptCookie(false)",
            "setAcceptThirdPartyCookies(webView, false)",
            "removeAllCookies(null)",
        ):
            idx = src.index(snippet)
            self.assertLess(idx, load_idx, f"{snippet} must run before webView.loadUrl(START_URL)")

    def test_android_local_asset_headers_match_pwa_policy(self) -> None:
        src = self._viewer_builder_source()

        pwa_permissions = self._extract_pwa_header("Permissions-Policy")
        perm_match = re.search(r'headers\.put\("Permissions-Policy",\s*"([^"]+)"\);', src)
        self.assertIsNotNone(perm_match, "Permissions-Policy header not found in serveLocalAsset")
        self.assertEqual(perm_match.group(1), pwa_permissions)

        pwa_csp = self._extract_pwa_header("Content-Security-Policy")
        csp_match = re.search(r'headers\.put\("Content-Security-Policy",\s*"([^"]+)"\);', src)
        self.assertIsNotNone(csp_match, "Content-Security-Policy header not found in serveLocalAsset")
        android_csp = csp_match.group(1)
        self.assertIn("media-src 'self' blob:", android_csp)

        expected_android_csp = "; ".join(
            part.strip()
            for part in pwa_csp.split(";")
            if part.strip() and part.strip() != "upgrade-insecure-requests"
        )
        self.assertEqual(android_csp, expected_android_csp)


class OfflineLicenseBundlingTests(unittest.TestCase):
    APACHE_MARKER = "Apache License"
    APACHE_GRANT_MARKER = "2. Grant of Copyright License."
    OFL_HEADER_MARKER = "SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007"
    OFL_DISCLAIMER_MARKER = "THE FONT SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND"

    def test_third_party_licenses_file_contains_full_ofl_and_attributions(self) -> None:
        third_party = (REPO_ROOT / "THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
        self.assertIn(self.OFL_HEADER_MARKER, third_party)
        self.assertIn("PERMISSION & CONDITIONS", third_party)
        self.assertIn(self.OFL_DISCLAIMER_MARKER, third_party)
        self.assertIn("Space Grotesk", third_party)
        self.assertIn("Mozilla PDF.js", third_party)
        self.assertIn("OpenCV.js", third_party)
        self.assertIn("Emscripten", third_party)
        self.assertIn("Google Material Icons", third_party)

    def test_rendered_html_embeds_offline_licenses_and_updates_terms(self) -> None:
        for label, html in [
            ("pwa=False", viewer_builder.render_standalone_viewer_html(None, pwa=False)),
            ("pwa=True", viewer_builder.render_standalone_viewer_html(None, pwa=True)),
        ]:
            with self.subTest(mode=label):
                self.assertNotIn("__OFFLINE_APACHE_LICENSE_TEXT__", html)
                self.assertNotIn("__OFFLINE_THIRD_PARTY_LICENSES_TEXT__", html)
                self.assertIn('id="gem-offline-license-viewer"', html)
                self.assertIn('id="gem-license-apache"', html)
                self.assertIn('id="gem-license-third-party"', html)
                self.assertNotRegex(html, r'<details[^>]*id="gem-license-apache"[^>]*\bopen\b')
                self.assertNotRegex(html, r'<details[^>]*id="gem-license-third-party"[^>]*\bopen\b')
                self.assertIn(self.APACHE_GRANT_MARKER, html)
                self.assertIn(self.OFL_HEADER_MARKER, html)
                self.assertIn(self.OFL_DISCLAIMER_MARKER, html)
                # Optional remote links must remain present
                self.assertIn("https://www.apache.org/licenses/LICENSE-2.0", html)
                self.assertIn("https://raw.githubusercontent.com/jackdojade/xprobe/refs/heads/main/LICENSE", html)
                self.assertIn("https://github.com/jackdojade/xprobe", html)
                # Section 1 must clarify non-commercial operation does not restrict commercial use under Apache-2.0
                self.assertIn("does not restrict your rights to use, modify, or redistribute the software", html)
                self.assertIn("including for commercial purposes", html)
                self.assertNotIn("for non-commercial use.", html)

    def test_pwa_and_all_release_targets_bundle_licenses(self) -> None:
        root_license = (REPO_ROOT / "LICENSE").read_bytes()
        root_third_party = (REPO_ROOT / "THIRD_PARTY_LICENSES.txt").read_bytes()

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "viewer"
            rel_dir = Path(tmpdir) / "release"
            outputs = viewer_builder.write_standalone_pwa(
                out_dir=out_dir,
                release_dir=rel_dir,
                build_installers=True,
                skip_apk=True,
            )

            # 1. PWA viewer/ directory & sw.js
            self.assertEqual((out_dir / "LICENSE").read_bytes(), root_license)
            self.assertEqual((out_dir / "THIRD_PARTY_LICENSES.txt").read_bytes(), root_third_party)
            sw_js = (out_dir / "sw.js").read_text(encoding="utf-8")
            self.assertIn("'./LICENSE'", sw_js)
            self.assertIn("'./THIRD_PARTY_LICENSES.txt'", sw_js)

            # _iter_viewer_files includes both license files (used by Windows, Linux, Android, Web ZIP)
            rel_paths = {rel for _, rel in viewer_builder._iter_viewer_files(out_dir)}
            self.assertIn("LICENSE", rel_paths)
            self.assertIn("THIRD_PARTY_LICENSES.txt", rel_paths)

            # 2. Web ZIP package
            web_zip = outputs["web"]
            self.assertIsNotNone(web_zip)
            with zipfile.ZipFile(web_zip, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("LICENSE", names)
                self.assertIn("THIRD_PARTY_LICENSES.txt", names)
                self.assertEqual(zf.read("LICENSE"), root_license)
                self.assertEqual(zf.read("THIRD_PARTY_LICENSES.txt"), root_third_party)

            # 3. Windows VBS installer embedded ZIP payload
            win_vbs = outputs["windows"]
            self.assertIsNotNone(win_vbs)
            vbs_text = win_vbs.read_text(encoding="utf-8")
            b64_lines = [
                line[1:]
                for line in vbs_text.splitlines()
                if line.startswith("'") and re.fullmatch(r"[A-Za-z0-9+/=]+", line[1:])
            ]
            win_zip_bytes = base64.b64decode("".join(b64_lines))
            with zipfile.ZipFile(io.BytesIO(win_zip_bytes), "r") as zf:
                names = set(zf.namelist())
                self.assertIn("LICENSE", names)
                self.assertIn("THIRD_PARTY_LICENSES.txt", names)
                self.assertEqual(zf.read("LICENSE"), root_license)
                self.assertEqual(zf.read("THIRD_PARTY_LICENSES.txt"), root_third_party)

            # 4. Linux SH installer embedded tar.gz payload
            linux_sh = outputs["linux"]
            self.assertIsNotNone(linux_sh)
            sh_text = linux_sh.read_text(encoding="utf-8")
            m_sh = re.search(
                r"decode_base64 <<'__SCH_PCB_PAYLOAD_EOF__'.*\n([\s\S]+?)\n__SCH_PCB_PAYLOAD_EOF__",
                sh_text,
            )
            self.assertIsNotNone(m_sh, "Could not locate embedded payload in Install_xprobe.sh")
            tar_bytes = base64.b64decode(m_sh.group(1))
            with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
                names = set(tf.getnames())
                self.assertIn("LICENSE", names)
                self.assertIn("THIRD_PARTY_LICENSES.txt", names)
                self.assertEqual(tf.extractfile("LICENSE").read(), root_license)
                self.assertEqual(tf.extractfile("THIRD_PARTY_LICENSES.txt").read(), root_third_party)

            # 5. iOS .mobileconfig WebClip embedded gzipped HTML
            ios_mc = outputs["ios"]
            self.assertIsNotNone(ios_mc)
            plist_data = plistlib.loads(ios_mc.read_bytes())
            data_url = plist_data["PayloadContent"][0]["URL"]
            prefix = "data:text/html;charset=UTF-8;base64,"
            self.assertTrue(data_url.startswith(prefix))
            bootstrap_html = base64.b64decode(data_url[len(prefix):]).decode("utf-8")
            m_gz = re.search(r'const s="([A-Za-z0-9+/=]+)";', bootstrap_html)
            self.assertIsNotNone(m_gz, "Could not locate gzipped HTML payload in .mobileconfig")
            ios_html = gzip.decompress(base64.b64decode(m_gz.group(1))).decode("utf-8")
            self.assertIn(self.APACHE_GRANT_MARKER, ios_html)
            self.assertIn(self.OFL_HEADER_MARKER, ios_html)
            self.assertIn(self.OFL_DISCLAIMER_MARKER, ios_html)

    def test_android_webview_guess_mime_type_supports_license_and_txt(self) -> None:
        builder_src = (SOURCE_DIR / "viewer_builder.py").read_text(encoding="utf-8")
        self.assertIn(
            'if (p.endsWith(".txt") || p.equals("license") || p.endsWith("/license")) return "text/plain";',
            builder_src,
        )


class PwaSplitCacheTests(unittest.TestCase):
    @staticmethod
    def _extract_cache_names(sw_js: str) -> tuple[str, str]:
        shell_match = re.search(r"SHELL_CACHE_NAME\s*=\s*'([^']+)'", sw_js)
        vendor_match = re.search(r"VENDOR_CACHE_NAME\s*=\s*'([^']+)'", sw_js)
        assert shell_match is not None, "SHELL_CACHE_NAME not found in sw.js"
        assert vendor_match is not None, "VENDOR_CACHE_NAME not found in sw.js"
        return shell_match.group(1), vendor_match.group(1)

    @staticmethod
    def _extract_app_shell_assets(sw_js: str) -> list[str]:
        match = re.search(r"APP_SHELL_ASSETS\s*=\s*\[([^\]]+)\]", sw_js)
        assert match is not None, "APP_SHELL_ASSETS not found in sw.js"
        return re.findall(r"'([^']+)'", match.group(1))

    def test_app_shell_excludes_vendor_and_howto_and_routes_webp_to_vendor_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "viewer"
            viewer_builder.write_standalone_pwa(
                out_dir=out_dir,
                release_dir=Path(tmpdir) / "release",
                build_installers=False,
            )
            sw_js = (out_dir / "sw.js").read_text(encoding="utf-8")
            shell_cache, vendor_cache = self._extract_cache_names(sw_js)

            # Both caches use xprobe- prefix for fallback reset compatibility and have no placeholders left
            self.assertTrue(shell_cache.startswith("xprobe-v"), shell_cache)
            self.assertTrue(vendor_cache.startswith("xprobe-vendor-"), vendor_cache)
            self.assertNotIn("__SHELL_CACHE_VERSION__", sw_js)
            self.assertNotIn("__VENDOR_CACHE_VERSION__", sw_js)
            self.assertNotIn("__APP_VERSION__", sw_js)

            assets = self._extract_app_shell_assets(sw_js)
            for excluded in (
                "./vendor/opencv.js",
                "./vendor/pdf.min.mjs",
                "./vendor/pdf.worker.min.mjs",
                "./vendor/ar_engine.js",
                "./howto/mode-cross-probe.webp",
                "./howto/mode-schematic.webp",
                "./howto/mode-pcb.webp",
                "./howto/mode-3d.webp",
                "./howto/mode-ar.webp",
            ):
                self.assertNotIn(excluded, assets, f"{excluded} must not be eagerly precached in APP_SHELL_ASSETS")

            for required in (
                "./",
                "./index.html",
                "./app.js",
                "./manifest.webmanifest",
                "./processor.js",
                "./LICENSE",
                "./THIRD_PARTY_LICENSES.txt",
            ):
                self.assertIn(required, assets)

            # Verify raw precache payload is well below 1.5 MiB (down from ~13.22 MiB)
            raw_bytes = sum(
                (out_dir / ("index.html" if a == "./" else a.lstrip("./"))).stat().st_size
                for a in assets
                if a != "./"
            )
            self.assertLess(raw_bytes, 1_500_000, f"Unexpectedly large APP_SHELL_ASSETS payload: {raw_bytes} bytes")

            # Verify isStaticAsset includes webp and activate preserves both caches
            self.assertRegex(viewer_builder._PWA_SERVICE_WORKER_BODY, r"isStaticAsset\s*=.*webp")
            self.assertIn("new Set([SHELL_CACHE_NAME, VENDOR_CACHE_NAME])", viewer_builder._PWA_SERVICE_WORKER_BODY)
            self.assertIn("relPath.startsWith('vendor/') || relPath.startsWith('howto/')", viewer_builder._PWA_SERVICE_WORKER_BODY)
            self.assertIn("url.pathname.endsWith('/sw.js')", viewer_builder._PWA_SERVICE_WORKER_BODY)

    def test_vendor_hash_remains_stable_across_shell_only_edits(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            out1 = base / "v1"
            out2 = base / "v2"

            viewer_builder.write_standalone_pwa(
                out_dir=out1,
                release_dir=base / "r1",
                version="1.11.0",
                build_installers=False,
            )
            shell1, vendor1 = self._extract_cache_names((out1 / "sw.js").read_text(encoding="utf-8"))

            # Simulate a shell-only edit (e.g. changing HTML title / app version)
            viewer_builder.write_standalone_pwa(
                out_dir=out2,
                title="xprobe shell-edit test",
                release_dir=base / "r2",
                version="1.11.1",
                build_installers=False,
            )
            shell2, vendor2 = self._extract_cache_names((out2 / "sw.js").read_text(encoding="utf-8"))

            self.assertNotEqual(shell1, shell2, "Shell-only edit must rotate SHELL_CACHE_NAME")
            self.assertEqual(vendor1, vendor2, "Shell-only edit must keep VENDOR_CACHE_NAME identical")


if __name__ == "__main__":
    unittest.main()
