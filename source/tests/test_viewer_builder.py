"""Tests for local font bundling and no-referrer enforcement in viewer_builder."""

from __future__ import annotations

import base64
import gzip
import io
import json
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
import xml.etree.ElementTree as ET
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

    @staticmethod
    def _split_third_party_sections(text: str) -> list[str]:
        return re.split(r"(?m)^={40,}\n(?=\d+\. )", text)

    @staticmethod
    def _extract_license_entry(license_text: str, heading: str) -> str:
        pattern = re.compile(rf"(?ms)^- {re.escape(heading)}\b.*?(?=\n\n(?:- |External Sources:)|\Z)")
        match = pattern.search(license_text)
        if match is None:
            raise AssertionError(f"Could not find entry {heading!r} in LICENSE")
        return match.group(0)

    def test_font_licenses_are_ofl_across_notices_and_rendered_html(self) -> None:
        third_party = (REPO_ROOT / "THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
        license_text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")

        # THIRD_PARTY_LICENSES.txt checks
        self.assertIn(
            "Copyright 2020 The Space Grotesk Project Authors (https://github.com/floriankarsten/space-grotesk)",
            third_party,
        )
        self.assertNotIn("Copyright 2018 The Space Grotesk Project Authors", third_party)

        sections = self._split_third_party_sections(third_party)
        roboto_section = next((s for s in sections if s.startswith("5. Roboto and Roboto Mono Fonts")), None)
        self.assertIsNotNone(roboto_section, "Missing Section 5 for Roboto and Roboto Mono Fonts")
        self.assertIn("SIL Open Font License, Version 1.1 (OFL-1.1)", roboto_section)
        self.assertIn(
            "Copyright 2011 The Roboto Project Authors (https://github.com/googlefonts/roboto-classic)",
            roboto_section,
        )
        self.assertIn(
            "Copyright 2015 The Roboto Mono Project Authors (https://github.com/googlefonts/robotomono)",
            roboto_section,
        )
        self.assertIn("https://openfontlicense.org", roboto_section)
        self.assertNotIn("Apache License, Version 2.0", roboto_section)
        self.assertNotIn("Google LLC", roboto_section)

        icons_section = next((s for s in sections if s.startswith("6. Google Material Icons")), None)
        self.assertIsNotNone(icons_section, "Missing Section 6 for Google Material Icons")
        self.assertIn("Copyright Google LLC.", icons_section)
        self.assertIn("Apache License, Version 2.0", icons_section)

        # LICENSE checks
        roboto_license = self._extract_license_entry(license_text, "Roboto and Roboto Mono Fonts")
        self.assertIn(
            "Copyright 2011 The Roboto Project Authors (https://github.com/googlefonts/roboto-classic).",
            roboto_license,
        )
        self.assertIn(
            "Copyright 2015 The Roboto Mono Project Authors (https://github.com/googlefonts/robotomono).",
            roboto_license,
        )
        self.assertIn("SIL Open Font License, Version 1.1 (OFL-1.1) (https://openfontlicense.org)", roboto_license)
        self.assertIn(
            'This Font Software is licensed under the SIL Open Font License, Version 1.1, and is provided "AS IS", without warranty of any kind.',
            roboto_license,
        )
        self.assertNotIn("Apache License, Version 2.0", roboto_license)
        self.assertNotIn("Google LLC", roboto_license)

        space_grotesk_license = self._extract_license_entry(license_text, "Space Grotesk Font")
        self.assertIn(
            "Copyright 2020 The Space Grotesk Project Authors (https://github.com/floriankarsten/space-grotesk).",
            space_grotesk_license,
        )
        self.assertIn("SIL Open Font License, Version 1.1 (OFL-1.1)", space_grotesk_license)

        icons_license = self._extract_license_entry(license_text, "Google Material Icons and Material Symbols")
        self.assertIn("Copyright Google LLC.", icons_license)
        self.assertIn("Apache License, Version 2.0", icons_license)

        # Rendered HTML Terms of Use Section 6 checks
        for label, html in [
            ("pwa=False", viewer_builder.render_standalone_viewer_html(None, pwa=False)),
            ("pwa=True", viewer_builder.render_standalone_viewer_html(None, pwa=True)),
        ]:
            with self.subTest(mode=label):
                self.assertIn(
                    "SIL Open Font License, Version 1.1 (OFL-1.1) for Roboto, Roboto Mono, and Space Grotesk",
                    html,
                )
                roboto_bullet = re.search(r"<strong>Roboto and Roboto Mono Fonts</strong>[^\n]+", html)
                self.assertIsNotNone(roboto_bullet, f"{label}: missing Roboto bullet in Terms of Use")
                self.assertIn("Copyright 2011 The Roboto Project Authors", roboto_bullet.group(0))
                self.assertIn("Copyright 2015 The Roboto Mono Project Authors", roboto_bullet.group(0))
                self.assertIn("SIL Open Font License, Version 1.1 (OFL-1.1)", roboto_bullet.group(0))
                self.assertNotIn("Apache License, Version 2.0", roboto_bullet.group(0))
                self.assertNotIn("Google LLC", roboto_bullet.group(0))

                sg_bullet = re.search(r"<strong>Space Grotesk Font</strong>[^\n]+", html)
                self.assertIsNotNone(sg_bullet, f"{label}: missing Space Grotesk bullet in Terms of Use")
                self.assertIn("Copyright 2020 The Space Grotesk Project Authors", sg_bullet.group(0))
                self.assertIn("SIL Open Font License, Version 1.1 (OFL-1.1)", sg_bullet.group(0))

                icons_bullet = re.search(
                    r"<strong>Google Material Icons and Material Symbols</strong>[^\n]+", html
                )
                self.assertIsNotNone(icons_bullet, f"{label}: missing Material Icons bullet in Terms of Use")
                self.assertIn("Copyright Google LLC.", icons_bullet.group(0))
                self.assertIn("Apache License, Version 2.0", icons_bullet.group(0))

    @staticmethod
    def _decompress_brotli(compressed: bytes) -> bytes:
        for module_name in ("brotli", "brotlicffi"):
            try:
                mod = __import__(module_name)
                return mod.decompress(compressed)
            except ImportError:
                continue
        node_bin = shutil.which("node")
        if node_bin is not None:
            result = subprocess.run(
                [
                    node_bin,
                    "-e",
                    (
                        "const zlib = require('zlib');"
                        "const chunks = [];"
                        "process.stdin.on('data', (c) => chunks.push(c));"
                        "process.stdin.on('end', () => "
                        "process.stdout.write(zlib.brotliDecompressSync(Buffer.concat(chunks))));"
                    ),
                ],
                input=compressed,
                capture_output=True,
                check=True,
            )
            return result.stdout
        raise unittest.SkipTest("No Brotli decoder available (install fontTools, brotli, or node)")

    @classmethod
    def _read_woff2_name_table(cls, font_path: Path) -> dict[int, set[str]]:
        try:
            from fontTools.ttLib import TTFont  # type: ignore[import-not-found]

            records: dict[int, set[str]] = {}
            with TTFont(str(font_path)) as font:
                for rec in font["name"].names:
                    records.setdefault(rec.nameID, set()).add(rec.toUnicode())
            return records
        except Exception:
            pass

        known_tags = (
            b"cmap", b"head", b"hhea", b"hmtx", b"maxp", b"name", b"OS/2", b"post",
            b"cvt ", b"fpgm", b"glyf", b"loca", b"prep", b"CFF ", b"VORG", b"EBDT",
            b"EBLC", b"gasp", b"hdmx", b"kern", b"LTSH", b"PCLT", b"VDMX", b"vhea",
            b"vmtx", b"BASE", b"GDEF", b"GPOS", b"GSUB", b"EBSC", b"JSTF", b"MATH",
            b"CBDT", b"CBLC", b"COLR", b"CPAL", b"SVG ", b"sbix", b"acnt", b"avar",
            b"bdat", b"bloc", b"bsln", b"cvar", b"fdsc", b"feat", b"fmtx", b"fvar",
            b"gvar", b"hsty", b"just", b"lcar", b"mort", b"morx", b"opbd", b"prop",
            b"trak", b"Zapf", b"Silf", b"Glat", b"Gloc", b"Feat", b"Sill",
        )

        def read_uint_base128(buf: bytes, offset: int) -> tuple[int, int]:
            accum = 0
            for idx in range(5):
                byte = buf[offset]
                offset += 1
                if idx == 0 and byte == 0x80:
                    raise ValueError(f"Invalid UIntBase128 leading zero in {font_path.name}")
                accum = (accum << 7) | (byte & 0x7F)
                if not (byte & 0x80):
                    return accum, offset
            raise ValueError(f"UIntBase128 exceeds 5 bytes in {font_path.name}")

        data = font_path.read_bytes()
        sig, _flavor, _length, num_tables, _reserved, _total_sfnt, total_comp = struct.unpack_from(
            ">4s4sIHHII", data, 0
        )
        if sig != b"wOF2":
            raise AssertionError(f"{font_path.name} is not a WOFF2 file (signature={sig!r})")

        pos = 48
        tables: list[tuple[bytes, int]] = []
        for _ in range(num_tables):
            flags = data[pos]
            pos += 1
            tag_idx = flags & 0x3F
            xform_ver = (flags >> 6) & 0x03
            if tag_idx == 63:
                tag = data[pos : pos + 4]
                pos += 4
            else:
                tag = known_tags[tag_idx]
            orig_len, pos = read_uint_base128(data, pos)
            transformed = (xform_ver != 3) if tag in (b"glyf", b"loca") else (xform_ver != 0)
            if transformed:
                stream_len, pos = read_uint_base128(data, pos)
            else:
                stream_len = orig_len
            tables.append((tag, stream_len))

        decompressed = cls._decompress_brotli(data[pos : pos + total_comp])
        offset = 0
        name_bytes: bytes | None = None
        for tag, stream_len in tables:
            if tag == b"name":
                name_bytes = decompressed[offset : offset + stream_len]
                break
            offset += stream_len
        if name_bytes is None:
            raise AssertionError(f"Missing OpenType 'name' table in {font_path.name}")

        _fmt, count, string_offset = struct.unpack_from(">HHH", name_bytes, 0)
        records: dict[int, set[str]] = {}
        for i in range(count):
            platform_id, _encoding_id, _lang_id, name_id, rec_len, rec_off = struct.unpack_from(
                ">6H", name_bytes, 6 + i * 12
            )
            raw = name_bytes[string_offset + rec_off : string_offset + rec_off + rec_len]
            text = raw.decode("utf-16-be" if platform_id in (0, 3) else "mac_roman", errors="replace")
            records.setdefault(name_id, set()).add(text)
        return records

    def test_vendored_woff2_name_table_metadata_matches_third_party_licenses(self) -> None:
        fonts_dir = viewer_builder.VENDOR_DIR / "fonts"
        woff2_files = sorted(fonts_dir.glob("*.woff2"))
        self.assertEqual(
            {f"./fonts/{p.name}" for p in woff2_files},
            EXPECTED_FONTS,
            "Vendored font set changed; update license notices and EXPECTED_FONTS",
        )

        third_party = (REPO_ROOT / "THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
        sections = self._split_third_party_sections(third_party)
        ofl_canonical_urls = {
            "https://openfontlicense.org": "https://openfontlicense.org",
            "https://scripts.sil.org/OFL": "https://openfontlicense.org",
        }

        for font_path in woff2_files:
            with self.subTest(font=font_path.name):
                names = self._read_woff2_name_table(font_path)
                copyrights = {s.strip() for s in names.get(0, set()) if s.strip()}
                license_urls = {s.strip() for s in names.get(14, set()) if s.strip()}
                self.assertTrue(copyrights, f"{font_path.name}: missing OpenType nameID 0 (copyright)")
                self.assertTrue(license_urls, f"{font_path.name}: missing OpenType nameID 14 (license URL)")

                rel_marker = f"source/vendor/fonts/{font_path.name}"
                matching_sections = [s for s in sections if rel_marker in s]
                self.assertEqual(
                    len(matching_sections),
                    1,
                    f"{font_path.name}: expected exactly one section referencing {rel_marker}",
                )
                section = matching_sections[0]

                for copyright_str in sorted(copyrights):
                    self.assertIn(
                        copyright_str,
                        section,
                        f"{font_path.name}: embedded copyright {copyright_str!r} missing from THIRD_PARTY_LICENSES.txt",
                    )

                for license_url in sorted(license_urls):
                    expected_url = ofl_canonical_urls.get(license_url, license_url)
                    self.assertIn(
                        expected_url,
                        section,
                        f"{font_path.name}: embedded license URL {license_url!r} does not match THIRD_PARTY_LICENSES.txt",
                    )
                    if license_url in ofl_canonical_urls:
                        self.assertIn("SIL Open Font License, Version 1.1", section)
                        self.assertNotIn("Apache License, Version 2.0", section)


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
                "./vendor/native_cad.js",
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

            # Verify raw precache payload is below 2.5 MB (native CAD parsers split to vendor cache)
            raw_bytes = sum(
                (out_dir / ("index.html" if a == "./" else a.lstrip("./"))).stat().st_size
                for a in assets
                if a != "./"
            )
            self.assertLess(raw_bytes, 2_500_000, f"Unexpectedly large APP_SHELL_ASSETS payload: {raw_bytes} bytes")
            self.assertTrue((out_dir / "vendor" / "native_cad.js").is_file(), "vendor/native_cad.js must be emitted")
            self.assertNotIn("__NATIVE_CAD_CACHE_VERSION__", (out_dir / "processor.js").read_text(encoding="utf-8"))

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


class PwaSeoAndAeoTests(unittest.TestCase):
    def test_pwa_html_includes_seo_og_twitter_and_json_ld(self) -> None:
        html = viewer_builder.render_standalone_viewer_html(None, pwa=True, version="1.16.0")
        self.assertIn('<meta name="description" content="', html)
        desc_match = re.search(r'<meta name="description" content="([^"]*)" />', html)
        self.assertIsNotNone(desc_match)
        self.assertGreaterEqual(len(desc_match.group(1)), 50)
        self.assertLessEqual(len(desc_match.group(1)), 160)
        self.assertIn('<meta name="robots" content="index, follow" />', html)
        self.assertIn('<link rel="canonical" href="https://xprobe.jackdojade.top/" />', html)
        self.assertIn('<link rel="alternate" type="text/plain" href="./llms.txt" title="LLM summary" />', html)
        self.assertIn('<meta property="og:type" content="website" />', html)
        self.assertIn('<meta property="og:site_name" content="xprobe" />', html)
        self.assertIn('<meta property="og:url" content="https://xprobe.jackdojade.top/" />', html)
        self.assertIn(
            '<meta property="og:image" content="https://xprobe.jackdojade.top/icons/og-preview.png" />',
            html,
        )
        self.assertIn('<meta property="og:image:type" content="image/png" />', html)
        self.assertIn('<meta property="og:image:width" content="1200" />', html)
        self.assertIn('<meta property="og:image:height" content="630" />', html)
        self.assertIn('<meta name="twitter:card" content="summary_large_image" />', html)
        self.assertIn(
            '<meta name="twitter:image" content="https://xprobe.jackdojade.top/icons/og-preview.png" />',
            html,
        )

        ld_blocks = re.findall(
            r'<script\s+type="application/ld\+json">([\s\S]*?)</script>',
            html,
            flags=re.IGNORECASE,
        )
        self.assertGreaterEqual(len(ld_blocks), 2, "Expected SoftwareApplication and FAQPage JSON-LD blocks")
        data = json.loads(ld_blocks[0])
        self.assertEqual(data["@context"], "https://schema.org")
        self.assertIn("SoftwareApplication", data["@type"])
        self.assertEqual(data["name"], "xprobe")
        self.assertEqual(data["url"], "https://xprobe.jackdojade.top/")
        self.assertEqual(data["softwareVersion"], "1.16.0")
        self.assertEqual(data["codeRepository"], "https://github.com/jackdojade/xprobe")
        self.assertEqual(data["license"], "https://www.apache.org/licenses/LICENSE-2.0")
        self.assertTrue(data["isAccessibleForFree"])
        self.assertEqual(len(data["screenshot"]), 5)

        faq = json.loads(ld_blocks[1])
        self.assertEqual(faq["@context"], "https://schema.org")
        self.assertEqual(faq["@type"], "FAQPage")
        self.assertGreaterEqual(len(faq["mainEntity"]), 4)

        self.assertIn('<a href="#panel-cross-probe" class="sr-only sr-only-focusable">Skip to main content</a>', html)
        h1_matches = re.findall(r"<h1\b[^>]*>[\s\S]*?</h1>", html, flags=re.IGNORECASE)
        self.assertEqual(len(h1_matches), 1, f"Expected exactly one <h1> in PWA HTML, found {len(h1_matches)}")
        self.assertIn('<h1 class="sr-only">xprobe', h1_matches[0])
        self.assertIn("<noscript>", html)
        self.assertIn("<h2>xprobe (v1.16.0)", html)
        self.assertIn("https://xprobe.jackdojade.top/llms.txt", html)
        self.assertIn('<link rel="alternate" type="text/markdown" href="./index.md" title="Markdown version" />', html)
        # No Guides block in Add files modal
        self.assertNotIn('class="gem-docs-nav"', html)
        # Verify exact 7-tab order in How to use modal (no standalone Modes or File combinations tabs)
        expected_tabs = [
            (0, "faq", "FAQ &amp; privacy"),
            (1, "hotkeys", "Hotkeys"),
            (2, "formats", "Supported formats"),
            (3, "3d-live-ar", "3D &amp; Live AR"),
            (4, "kicad-viewer", "KiCad viewer"),
            (5, "odb-ipc2581-viewer", "ODB++ &amp; IPC-2581 viewer"),
            (6, "gerber-viewer", "Gerber viewer"),
        ]
        prev_pos = -1
        for idx, slug, label in expected_tabs:
            needle = f'data-howto-tab="{idx}" data-howto-slug="{slug}">{label}</button>'
            pos = html.find(needle)
            self.assertGreater(pos, prev_pos, f"Missing or out-of-order tab {idx}: {label}")
            prev_pos = pos
            self.assertIn(f'id="howto-panel-{idx}"', html)
        self.assertNotIn('>Modes</button>', html)
        self.assertNotIn('>File combinations</button>', html)
        # FAQ & privacy starts with the 5 app modes (no slop tags, unboxed heading); Supported formats includes File Combinations
        self.assertIn('id="howto-mode-track"', html)
        self.assertNotIn('class="howto-mode-tag"', html)
        self.assertIn('class="howto-guide-heading"', html)
        self.assertIn("<h4>File Combinations</h4>", html)
        # Guide tabs format hotkeys with .howto-kbd + live single-key/mod-key hooks
        self.assertIn('data-single-key="4">4</span>', html)
        self.assertIn('data-single-key="5">5</span>', html)
        self.assertIn('data-mod-key="⇧M">Ctrl+⇧+M</span>', html)

    def test_non_pwa_html_omits_pwa_seo_head_tags(self) -> None:
        html = viewer_builder.render_standalone_viewer_html({"project": "test"}, pwa=False)
        self.assertNotIn('rel="canonical"', html)
        self.assertNotIn('application/ld+json', html)
        self.assertNotIn('property="og:url"', html)
        self.assertNotIn("<noscript>", html)
        self.assertNotIn('class="gem-docs-nav"', html)

    def test_write_standalone_pwa_emits_robots_sitemap_and_llms_txt(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            out_dir = base / "viewer"
            viewer_builder.write_standalone_pwa(
                out_dir=out_dir,
                release_dir=base / "release",
                version="1.16.0",
                build_installers=False,
            )

            robots = (out_dir / "robots.txt").read_text(encoding="utf-8")
            for crawler in ("User-agent: *", "GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot", "Google-Extended"):
                self.assertIn(crawler, robots)
            self.assertIn("Sitemap: https://xprobe.jackdojade.top/sitemap.xml", robots)

            sitemap_text = (out_dir / "sitemap.xml").read_text(encoding="utf-8")
            root = ET.fromstring(sitemap_text)
            self.assertTrue(root.tag.endswith("urlset"))
            locs = [el.text for el in root.iter() if el.tag.endswith("loc")]
            self.assertIn("https://xprobe.jackdojade.top/", locs)
            self.assertIn("https://xprobe.jackdojade.top/howto/mode-cross-probe.webp", locs)

            llms = (out_dir / "llms.txt").read_text(encoding="utf-8")
            self.assertIn("# xprobe", llms)
            self.assertIn("v1.16.0", llms)
            self.assertIn("https://xprobe.jackdojade.top/", llms)
            self.assertIn("https://github.com/jackdojade/xprobe", llms)
            self.assertIn("ODB++", llms)
            self.assertIn("KiCad", llms)

            sw_js = (out_dir / "sw.js").read_text(encoding="utf-8")
            self.assertIn("'/robots.txt'", sw_js)
            self.assertIn("'/sitemap.xml'", sw_js)
            self.assertIn("'/llms.txt'", sw_js)
            self.assertIn("'/llms-full.txt'", sw_js)
            self.assertIn("'.md'", sw_js)
            self.assertIn("kicad-viewer", sw_js)

            # Static subpages, Markdown mirrors, and llms-full.txt (Phase 3 & 4)
            expected_slugs = (
                "faq",
                "formats",
                "3d-live-ar",
                "kicad-viewer",
                "odb-ipc2581-viewer",
                "gerber-viewer",
            )
            root_md = (out_dir / "index.md").read_text(encoding="utf-8")
            self.assertIn("# xprobe (v1.16.0)", root_md)
            llms_full = (out_dir / "llms-full.txt").read_text(encoding="utf-8")
            self.assertIn("# xprobe v1.16.0 — Full Reference", llms_full)
            self.assertIn("## App Modes", llms_full)
            self.assertIn("## File Combinations", llms_full)
            self.assertIn("## Keyboard Shortcuts", llms_full)
            self.assertIn("https://xprobe.jackdojade.top/llms-full.txt", llms)

            faq_html = (out_dir / "faq" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<h2>App Modes</h2>", faq_html)
            formats_html = (out_dir / "formats" / "index.html").read_text(encoding="utf-8")
            self.assertIn("<h2>File Combinations</h2>", formats_html)

            for slug in expected_slugs:
                self.assertIn(f"https://xprobe.jackdojade.top/{slug}/", locs)
                self.assertIn(f"https://xprobe.jackdojade.top/{slug}/", llms)
                self.assertIn(f"https://xprobe.jackdojade.top/{slug}/index.md", llms)

                page_html = (out_dir / slug / "index.html").read_text(encoding="utf-8")
                title_match = re.search(r"<title>([^<]+)</title>", page_html)
                self.assertIsNotNone(title_match)
                self.assertGreaterEqual(len(title_match.group(1)), 10)
                self.assertLessEqual(len(title_match.group(1)), 65)

                desc_match = re.search(r'<meta name="description" content="([^"]*)" />', page_html)
                self.assertIsNotNone(desc_match)
                self.assertGreaterEqual(len(desc_match.group(1)), 50)
                self.assertLessEqual(len(desc_match.group(1)), 160)

                h1_matches = re.findall(r"<h1\b[^>]*>[\s\S]*?</h1>", page_html, flags=re.IGNORECASE)
                self.assertEqual(len(h1_matches), 1, f"Expected 1 <h1> in /{slug}/")
                self.assertIn(f'<link rel="canonical" href="https://xprobe.jackdojade.top/{slug}/" />', page_html)
                self.assertIn('<link rel="alternate" type="text/markdown" href="./index.md" title="Markdown version" />', page_html)
                self.assertIn('class="xprobe-wordmark"', page_html)
                self.assertNotIn("<script src=", page_html)
                self.assertIn('href="../"', page_html)

                ld_blocks = re.findall(
                    r'<script\s+type="application/ld\+json">([\s\S]*?)</script>',
                    page_html,
                    flags=re.IGNORECASE,
                )
                self.assertGreaterEqual(len(ld_blocks), 3 if slug == "faq" else 2)
                for block in ld_blocks:
                    json.loads(block)

                page_md = (out_dir / slug / "index.md").read_text(encoding="utf-8")
                self.assertTrue(page_md.startswith("# "))
                self.assertIn(f"https://xprobe.jackdojade.top/{slug}/", page_md)

            # Web deployment package must include all SEO/AEO files, static guides, Markdown mirrors, and 404 page
            self.assertTrue((out_dir / "icons" / "og-preview.png").is_file())
            self.assertTrue((out_dir / "404.html").is_file())
            not_found_html = (out_dir / "404.html").read_text(encoding="utf-8")
            self.assertIn('<meta name="robots" content="noindex" />', not_found_html)
            self.assertIn("404 - not found", not_found_html)
            self.assertIn("Electronic circuits are powered by a magic smoke", not_found_html)
            self.assertIn("If it came out, it is not working anymore", not_found_html)
            self.assertIn('href="/" aria-label="Back to xprobe"', not_found_html)
            self.assertIn('class="xprobe-wordmark"', not_found_html)
            self.assertIn('src="/icons/404-bg-landscape.webp"', not_found_html)
            self.assertIn('srcset="/icons/404-bg-portrait.webp"', not_found_html)
            self.assertIn("url('/fonts/", not_found_html)
            self.assertNotIn("<script", not_found_html)
            headers_text = (out_dir / "_headers").read_text(encoding="utf-8")
            self.assertIn("/404.html\n  X-Robots-Tag: noindex", headers_text)
            self.assertNotIn("404.html", sitemap_text)
            self.assertNotIn("/404", llms)
            self.assertNotIn("/404", llms_full)
            self.assertIn("isAppRoot", sw_js)
            for bg_name in ("404-bg-landscape.webp", "404-bg-portrait.webp"):
                bg_bytes = (out_dir / "icons" / bg_name).read_bytes()
                self.assertEqual(bg_bytes[:4], b"RIFF")
                self.assertEqual(bg_bytes[8:12], b"WEBP")
                self.assertNotIn(b"EXIF", bg_bytes)
                self.assertNotIn(b"XMP ", bg_bytes)
                self.assertNotIn(b"ICCP", bg_bytes)

            workflow_src = (REPO_ROOT / ".github" / "workflows" / "deploy-cloudflare.yml").read_text(encoding="utf-8")
            self.assertIn('"not_found_handling": "404-page"', workflow_src)
            self.assertIn("404.html", workflow_src)
            self.assertIn("icons/404-bg-landscape.webp", workflow_src)
            self.assertIn("icons/404-bg-portrait.webp", workflow_src)
            self.assertIn("secrets.INDEXNOW_KEY", workflow_src)

            # Site-verification files (e.g., IndexNow key) must be bypassed by sw.js and excluded from public releases
            self.assertIn("[0-9a-f]{32}", sw_js)
            fake_indexnow = "0123456789abcdef0123456789abcdef.txt"
            fake_google = "google0123456789abcdef.html"
            fake_bing = "BingSiteAuth.xml"
            for name in (fake_indexnow, fake_google, fake_bing):
                self.assertTrue(viewer_builder._is_site_verification_file(name))
                (out_dir / name).write_text("verification-token", encoding="utf-8")
            for keep_name in ("robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "LICENSE", "THIRD_PARTY_LICENSES.txt"):
                self.assertFalse(viewer_builder._is_site_verification_file(keep_name))

            zip_path = viewer_builder._write_web_deployment_package(out_dir, base / "web.zip", version="1.16.0")
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("404.html", names)
                self.assertIn("icons/404-bg-landscape.webp", names)
                self.assertIn("icons/404-bg-portrait.webp", names)
                self.assertIn("robots.txt", names)
                self.assertIn("sitemap.xml", names)
                self.assertIn("llms.txt", names)
                self.assertIn("llms-full.txt", names)
                self.assertIn("index.md", names)
                for excluded in (fake_indexnow, fake_google, fake_bing):
                    self.assertNotIn(excluded, names)
                for slug in expected_slugs:
                    self.assertIn(f"{slug}/index.html", names)
                    self.assertIn(f"{slug}/index.md", names)

    def test_cf_worker_markdown_content_negotiation(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node is not available")
        worker_path = (viewer_builder.SOURCE_DIR / "cf_worker.js").resolve()
        self.assertTrue(worker_path.is_file())
        script = f"""
import assert from 'node:assert/strict';
import worker, {{ prefersMarkdown, markdownMirrorPath }} from {json.dumps(worker_path.as_uri())};

assert.equal(prefersMarkdown('text/markdown'), true);
assert.equal(prefersMarkdown('text/markdown, text/html;q=0.8'), true);
assert.equal(prefersMarkdown('text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'), false);
assert.equal(prefersMarkdown('text/html;q=0.9, text/markdown;q=0.5'), false);
assert.equal(prefersMarkdown(''), false);
assert.equal(markdownMirrorPath('/'), '/index.md');
assert.equal(markdownMirrorPath('/formats/'), '/formats/index.md');
assert.equal(markdownMirrorPath('/kicad-viewer'), '/kicad-viewer/index.md');
assert.equal(markdownMirrorPath('/app.js'), null);

const env = {{
  ASSETS: {{
    async fetch(req) {{
      const u = new URL(req.url);
      if (u.pathname.endsWith('.md')) {{
        return new Response('# md ' + u.pathname, {{
          status: 200,
          headers: {{ 'Content-Type': 'text/plain', 'X-Content-Type-Options': 'nosniff' }},
        }});
      }}
      return new Response('<html>' + u.pathname + '</html>', {{
        status: 200,
        headers: {{ 'Content-Type': 'text/html; charset=utf-8' }},
      }});
    }},
  }},
}};

const mdResp = await worker.fetch(new Request('https://xprobe.jackdojade.top/formats/', {{
  headers: {{ Accept: 'text/markdown' }},
}}), env);
assert.equal(mdResp.status, 200);
assert.equal(mdResp.headers.get('Content-Type'), 'text/markdown; charset=utf-8');
assert.equal(mdResp.headers.get('Vary'), 'Accept');
assert.equal(mdResp.headers.get('X-Content-Type-Options'), 'nosniff');
assert.equal(await mdResp.text(), '# md /formats/index.md');

const htmlResp = await worker.fetch(new Request('https://xprobe.jackdojade.top/formats/', {{
  headers: {{ Accept: 'text/html,application/xhtml+xml' }},
}}), env);
assert.equal(htmlResp.status, 200);
assert.equal(htmlResp.headers.get('Content-Type'), 'text/html; charset=utf-8');
assert.equal(htmlResp.headers.get('Vary'), 'Accept');
assert.equal(await htmlResp.text(), '<html>/formats/</html>');
console.log('WORKER_OK');
"""
        proc = subprocess.run(
            [node_bin, "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("WORKER_OK", proc.stdout)


class PwaSecurityHeadersAndVercelConfigTests(unittest.TestCase):
    @staticmethod
    def _parse_headers_file(text: str) -> dict[str, list[tuple[str, str]]]:
        rules: dict[str, list[tuple[str, str]]] = {}
        current_path: str | None = None
        for raw_line in text.splitlines():
            if not raw_line.strip():
                continue
            if not raw_line.startswith((" ", "\t")):
                current_path = raw_line.strip()
                rules[current_path] = []
            else:
                assert current_path is not None
                key, value = raw_line.strip().split(":", 1)
                rules[current_path].append((key.strip(), value.strip()))
        return rules

    def test_write_standalone_pwa_emits_matching_headers_and_vercel_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            out_dir = base / "viewer"
            rel_dir = base / "release"
            viewer_builder.write_standalone_pwa(
                out_dir=out_dir,
                release_dir=rel_dir,
                build_installers=False,
            )

            headers_path = out_dir / "_headers"
            vercel_path = out_dir / "vercel.json"
            self.assertTrue(headers_path.is_file())
            self.assertTrue(vercel_path.is_file())

            headers_rules = self._parse_headers_file(headers_path.read_text(encoding="utf-8"))
            vercel_data = json.loads(vercel_path.read_text(encoding="utf-8"))
            self.assertIsInstance(vercel_data, dict)
            self.assertIn("headers", vercel_data)

            vercel_rules = {
                entry["source"]: [(h["key"], h["value"]) for h in entry["headers"]]
                for entry in vercel_data["headers"]
            }

            # All 8 global security headers must match verbatim between _headers and vercel.json
            self.assertEqual(len(headers_rules["/*"]), 8)
            self.assertEqual(vercel_rules["/(.*)"], headers_rules["/*"])
            self.assertEqual(
                [k for k, _ in vercel_rules["/(.*)"]],
                [
                    "Strict-Transport-Security",
                    "Content-Security-Policy",
                    "X-Frame-Options",
                    "X-Content-Type-Options",
                    "Referrer-Policy",
                    "Permissions-Policy",
                    "Cross-Origin-Opener-Policy",
                    "Cross-Origin-Resource-Policy",
                ],
            )

            # Root and subpath Cache-Control rules for sw.js and version.json must match verbatim
            expected_no_cache = [("Cache-Control", "no-cache, no-store, must-revalidate")]
            for headers_pat, vercel_pat in (
                ("/sw.js", "/sw.js"),
                ("/version.json", "/version.json"),
                ("/*/sw.js", "/(.*)/sw.js"),
                ("/*/version.json", "/(.*)/version.json"),
            ):
                self.assertIn(headers_pat, headers_rules)
                self.assertIn(vercel_pat, vercel_rules)
                self.assertEqual(headers_rules[headers_pat], expected_no_cache)
                self.assertEqual(vercel_rules[vercel_pat], headers_rules[headers_pat])

            # /404.html X-Robots-Tag: noindex must match verbatim
            self.assertEqual(headers_rules["/404.html"], [("X-Robots-Tag", "noindex")])
            self.assertEqual(vercel_rules["/404.html"], headers_rules["/404.html"])

            # Web deployment ZIP must include both _headers and vercel.json verbatim
            zip_path = viewer_builder._write_web_deployment_package(out_dir, base / "web.zip", version="1.16.0")
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("_headers", names)
                self.assertIn("vercel.json", names)
                self.assertEqual(zf.read("_headers"), headers_path.read_bytes())
                self.assertEqual(zf.read("vercel.json"), vercel_path.read_bytes())

            # Built viewer README must mention vercel.json alongside _headers
            pwa_readme = (out_dir / "README.md").read_text(encoding="utf-8")
            self.assertIn("vercel.json", pwa_readme)
            self.assertIn("_headers", pwa_readme)

    def test_android_apk_skips_vercel_json_like_headers(self) -> None:
        src = (SOURCE_DIR / "viewer_builder.py").read_text(encoding="utf-8")
        match = re.search(r"def _write_android_all_in_one_apk[\s\S]*?skip_rels\s*=\s*(\{[^\n]+\})", src)
        self.assertIsNotNone(match, "skip_rels not found in _write_android_all_in_one_apk")
        self.assertIn('"_headers"', match.group(1))
        self.assertIn('"vercel.json"', match.group(1))


if __name__ == "__main__":
    unittest.main()
