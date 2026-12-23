"""Tests for full 8-surface in-app erasure and Windows/Linux/macOS desktop profile reset."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


def _extract_vbs_string_literal(literal: str) -> tuple[str, str]:
    """Parse one VBScript double-quoted string literal and return (value, remainder)."""
    if not literal.startswith('"'):
        raise AssertionError(f"Expected opening quote in VBScript literal: {literal!r}")
    i = 1
    chars: list[str] = []
    while i < len(literal):
        ch = literal[i]
        if ch == '"':
            if i + 1 < len(literal) and literal[i + 1] == '"':
                chars.append('"')
                i += 2
            else:
                return "".join(chars), literal[i + 1 :]
        else:
            chars.append(ch)
            i += 1
    raise AssertionError(f"Unterminated VBScript string literal: {literal!r}")


def _assert_vbs_strings_well_formed(testcase: unittest.TestCase, text: str, label: str) -> None:
    """Validate that every non-comment, non-payload line has balanced VBScript string literals."""
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith("'"):
            continue
        i = 0
        while i < len(stripped):
            if stripped[i] == "'":
                break
            if stripped[i] == '"':
                _, rest = _extract_vbs_string_literal(stripped[i:])
                stripped = rest
                i = 0
                continue
            i += 1
        # Unclosed strings raise AssertionError above; double-check no stray odd quotes remain
        testcase.assertNotIn('"', stripped, f"{label} line {lineno} has malformed quote state")


class ErasureAndDesktopProfileResetTests(unittest.TestCase):
    def test_clear_local_data_covers_all_eight_surfaces_and_disclosures(self) -> None:
        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        # 1. OPFS derived/
        self.assertIn("clearOpfsDerivedData()", html_inline)
        # 2. localStorage.clear()
        self.assertIn("localStorage.clear()", html_inline)
        # 3. sessionStorage.clear()
        self.assertIn("sessionStorage.clear()", html_inline)
        # 4. Cache Storage deletion
        self.assertIn("window.caches.keys()", html_inline)
        self.assertIn("window.caches.delete(", html_inline)
        # 5. Service Worker unregistration
        self.assertIn("navigator.serviceWorker.getRegistrations()", html_inline)
        self.assertIn("r.unregister()", html_inline)
        # 6. stagedFiles reset
        self.assertIn("stagedFiles = { sch: null", html_inline)
        # 7. CP_DATA + window.__CROSSPROBE_DATA__ + AR reference board rasters nulled & viewports refreshed in clearDataset
        self.assertIn("arState.refTopImgData = null;", html_inline)
        self.assertIn("arState.refBotImgData = null;", html_inline)
        self.assertIn("arState.refBoardKey = '';", html_inline)
        # 8. stopLiveAr exposed on __CP_API__ and invoked by Clear Local Data
        self.assertIn("stopLiveAr: () => {", html_inline)
        self.assertIn("window.__CP_API__?.stopLiveAr?.()", html_inline)

        # Verify clearDataset clears window.__CROSSPROBE_DATA__ and refreshes #cp-pcb-viewports
        clear_ds_start = html_inline.index("clearDataset: () => {")
        clear_ds_end = html_inline.index("renderAll();", clear_ds_start)
        clear_ds_body = html_inline[clear_ds_start:clear_ds_end]
        self.assertIn("CP_DATA = null;", clear_ds_body)
        self.assertIn("window.__CROSSPROBE_DATA__ = null;", clear_ds_body)
        self.assertIn("refreshViewportsDropdown();", clear_ds_body)

        # Verify clearArSettingsState increments arState.sessionToken
        clear_ar_start = html_inline.index("clearArSettingsState: () => {")
        clear_ar_end = html_inline.index("clearDataset: () => {", clear_ar_start)
        clear_ar_body = html_inline[clear_ar_start:clear_ar_end]
        self.assertIn("arState.sessionToken += 1;", clear_ar_body)

        # Verify stopLiveAr increments arState.sessionToken and clears/zeroes arState.procCanvas
        stop_ar_start = html_inline.index("function stopLiveAr()")
        stop_ar_end = html_inline.index("async function startLiveAr()", stop_ar_start)
        stop_ar_body = html_inline[stop_ar_start:stop_ar_end]
        self.assertIn("arState.sessionToken += 1;", stop_ar_body)
        self.assertIn("arState.procCanvas.getContext('2d')", stop_ar_body)
        self.assertIn("pCtx.clearRect(0, 0, arState.procCanvas.width, arState.procCanvas.height)", stop_ar_body)
        self.assertIn("arState.procCanvas.width = 0;", stop_ar_body)
        self.assertIn("arState.procCanvas.height = 0;", stop_ar_body)

        # Terms of Use Section 2 & Settings status disclosures (in both inline and PWA HTML)
        macos_paths = (
            "~/Library/WebKit/top.jackdojade.xprobe",
            "~/Library/Caches/top.jackdojade.xprobe",
            "~/Library/HTTPStorages/top.jackdojade.xprobe",
            "~/Applications/xprobe.app/Contents/Resources/reset-profile.sh",
        )
        mobile_disclosures = (
            "Settings &rarr; Apps &rarr; xprobe &rarr; Storage &rarr; Clear storage",
            "Settings &rarr; General &rarr; VPN &amp; Device Management",
            "Home Screen WebClip",
        )
        for html in (html_inline, html_pwa):
            self.assertIn("%LOCALAPPDATA%\\xprobe\\profile", html)
            self.assertIn("~/.local/share/xprobe/profile", html)
            self.assertIn("launch.sh --reset-profile", html)
            self.assertIn("xprobe (Reset Profile)", html)
            self.assertIn('id="gem-clear-data-status"', html)

            status_start = html.index('id="gem-clear-data-status"')
            status_end = html.index("</div>", status_start)
            status_block = html[status_start:status_end]

            terms_start = html.index("<h3>2. Local Processing, Storage, and Privacy</h3>")
            terms_end = html.index("<h3>3. Cookies</h3>", terms_start)
            terms_block = html[terms_start:terms_end]

            for expected in macos_paths + mobile_disclosures:
                self.assertIn(expected, status_block, f"Missing {expected} in Settings Clear Local Data note")
                self.assertIn(expected, terms_block, f"Missing {expected} in Terms of Use Section 2")
            self.assertIn("run.sh", terms_block)
            self.assertIn("--reset-profile", terms_block)

        # Post-clear status message in inline JS and built PWA app.js must include macOS and mobile disclosures
        cleared_idx = html_inline.index("const clearedSummaryHtml =")
        cleared_end = html_inline.index("if (folderStatus) folderStatus.innerHTML = clearedSummaryHtml;", cleared_idx)
        cleared_block = html_inline[cleared_idx:cleared_end]
        for expected in macos_paths + mobile_disclosures:
            self.assertIn(expected, cleared_block, f"Missing {expected} in inline post-clear status summary")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            pwa_dir = tmp_path / "viewer"
            viewer_builder.write_standalone_pwa(
                out_dir=pwa_dir,
                release_dir=tmp_path / "release",
                build_installers=False,
            )
            pwa_app_js = (pwa_dir / "app.js").read_text(encoding="utf-8")
            pwa_cleared_idx = pwa_app_js.index("const clearedSummaryHtml=")
            pwa_cleared_block = pwa_app_js[pwa_cleared_idx : pwa_cleared_idx + 1400]
            for expected in macos_paths + mobile_disclosures:
                self.assertIn(expected, pwa_cleared_block, f"Missing {expected} in PWA app.js post-clear status summary")

    def test_android_main_activity_lifecycle_hooks_and_permission_preservation(self) -> None:
        java_src = viewer_builder._render_android_main_activity_java()
        stop_js = 'webView.evaluateJavascript("try{window.__CP_API__?.stopLiveAr?.();}catch(e){}", null);'

        # All four lifecycle hooks must be overridden
        for sig in (
            "protected void onPause()",
            "protected void onResume()",
            "protected void onStop()",
            "protected void onDestroy()",
        ):
            self.assertIn(f"@Override\n    {sig}", java_src)

        def _method_body(signature: str) -> str:
            start = java_src.index(signature)
            brace_open = java_src.index("{", start)
            depth = 0
            for idx in range(brace_open, len(java_src)):
                ch = java_src[idx]
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return java_src[brace_open : idx + 1]
            raise AssertionError(f"Unclosed method body for {signature}")

        on_pause_body = _method_body("protected void onPause()")
        self.assertIn(stop_js, on_pause_body)
        self.assertIn("webView.onPause();", on_pause_body)
        self.assertLess(
            on_pause_body.index(stop_js),
            on_pause_body.index("webView.onPause();"),
            "stopLiveAr JS call must execute before webView.onPause()",
        )
        self.assertIn("super.onPause();", on_pause_body)
        # Preserve pending camera permission and file chooser callbacks across onPause()
        self.assertNotIn("pendingWebPermissionRequest", on_pause_body)
        self.assertNotIn("pendingFileCallback", on_pause_body)

        on_resume_body = _method_body("protected void onResume()")
        self.assertIn("super.onResume();", on_resume_body)
        self.assertIn("webView.onResume();", on_resume_body)

        on_stop_body = _method_body("protected void onStop()")
        self.assertIn(stop_js, on_stop_body)
        self.assertIn("super.onStop();", on_stop_body)
        self.assertNotIn("pendingWebPermissionRequest", on_stop_body)

        on_destroy_body = _method_body("protected void onDestroy()")
        for expected in (
            "pendingWebPermissionRequest.deny();",
            "pendingWebPermissionRequest = null;",
            "pendingFileCallback.onReceiveValue(null);",
            "pendingFileCallback = null;",
            "webView.stopLoading();",
            "webView.getParent()",
            "removeView(webView);",
            "webView.destroy();",
            "webView = null;",
            "super.onDestroy();",
        ):
            self.assertIn(expected, on_destroy_body, f"Missing {expected} in MainActivity.onDestroy()")

        # Existing manifest and runtime camera permission flow remain intact
        builder_src = (SOURCE_DIR / "viewer_builder.py").read_text(encoding="utf-8")
        self.assertIn('android:allowBackup="false"', builder_src)
        self.assertIn("public void onPermissionRequest(final PermissionRequest request)", java_src)
        self.assertIn("public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults)", java_src)

    def test_linux_installer_and_launch_sh_reset_profile_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            pwa_dir = tmp_path / "viewer"
            release_dir = tmp_path / "release"
            viewer_builder.write_standalone_pwa(
                out_dir=pwa_dir,
                release_dir=release_dir,
                build_installers=False,
            )

            installer_path = tmp_path / "xprobe_installer.sh"
            viewer_builder._write_linux_all_in_one_installer(
                pwa_dir,
                installer_path,
                version="test",
            )

            fake_home = tmp_path / "fake home"
            fake_home.mkdir()
            unrelated_dir = fake_home / ".local" / "share" / "unrelated_app"
            unrelated_dir.mkdir(parents=True)
            unrelated_file = unrelated_dir / "keep.txt"
            unrelated_file.write_text("do not delete", encoding="utf-8")

            env = dict(os.environ)
            env["HOME"] = str(fake_home)
            env["XPROBE_NO_LAUNCH"] = "1"

            # First install
            subprocess.run(["bash", str(installer_path)], env=env, check=True)

            install_dir = fake_home / ".local" / "share" / "xprobe"
            profile_dir = install_dir / "profile"
            launch_sh = install_dir / "launch.sh"
            desktop_file = fake_home / ".local" / "share" / "applications" / "xprobe.desktop"

            self.assertTrue(launch_sh.is_file())
            self.assertTrue(profile_dir.is_dir())
            desktop_text = desktop_file.read_text(encoding="utf-8")
            self.assertIn(f'Exec="{launch_sh}"', desktop_text)
            self.assertIn("[Desktop Action reset-profile]", desktop_text)
            self.assertIn(f'Exec="{launch_sh}" --reset-profile', desktop_text)

            # Seed profile data
            profile_marker = profile_dir / "Local State"
            profile_marker.write_text("chromium-profile-state", encoding="utf-8")

            # Normal reinstall must preserve profile folder
            subprocess.run(["bash", str(installer_path)], env=env, check=True)
            self.assertTrue(profile_marker.is_file(), "Normal reinstall must preserve profile/")

            # Normal launch without --reset-profile must preserve profile folder
            subprocess.run(["bash", str(launch_sh)], env=env, check=True)
            self.assertTrue(profile_marker.is_file(), "Normal launch must preserve profile/")

            # Explicit --reset-profile must remove profile contents and recreate clean folder
            subprocess.run(["bash", str(launch_sh), "--reset-profile"], env=env, check=True)
            self.assertTrue(profile_dir.is_dir(), "Clean profile directory should be recreated")
            self.assertFalse(profile_marker.exists(), "--reset-profile must delete old profile contents")
            self.assertTrue((install_dir / "index.html").is_file(), "App assets must remain intact")
            self.assertTrue(unrelated_file.is_file(), "Unrelated user data in ~/.local/share must remain intact")

    def test_windows_installer_generates_guarded_profile_reset_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            pwa_dir = tmp_path / "viewer"
            release_dir = tmp_path / "release"
            viewer_builder.write_standalone_pwa(
                out_dir=pwa_dir,
                release_dir=release_dir,
                build_installers=False,
            )

            installer_path = tmp_path / "xprobe_installer.vbs"
            viewer_builder._write_windows_all_in_one_installer(
                pwa_dir,
                installer_path,
                version="test",
            )
            vbs_text = installer_path.read_text(encoding="utf-8")

            # Supports explicit flag, preserves profile by default
            self.assertIn('If argVal = "--reset-profile" Or argVal = "/reset-profile" Then', vbs_text)
            self.assertIn("If resetProfileRequested Then", vbs_text)
            self.assertIn("SafeResetProfileFolder installDir, profileDir", vbs_text)
            # Generates standalone reset_profile.vbs and Start Menu shortcut
            self.assertIn('resetScriptPath = fso.BuildPath(installDir, "reset_profile.vbs")', vbs_text)
            self.assertIn("WriteResetProfileHelper resetScriptPath", vbs_text)
            self.assertIn('"xprobe (Reset Profile).lnk"', vbs_text)
            # Guards deletion strictly to xprobe\profile and warns if locked
            self.assertIn('LCase(fso.GetParentFolderName(targetProfileDir)) <> LCase(expectedInstallDir)', vbs_text)
            self.assertIn('LCase(fso.GetFileName(targetProfileDir)) <> "profile"', vbs_text)
            self.assertIn("If fso.FolderExists(targetProfileDir) Then", vbs_text)
            self.assertIn(
                'LCase(fso.GetParentFolderName(profileDir)) = LCase(installDir) And LCase(fso.GetFileName(profileDir)) = ""profile""',
                vbs_text,
            )

            # Strict VBScript string-literal validation on outer installer
            _assert_vbs_strings_well_formed(self, vbs_text, "Install_xprobe.vbs")

            # Extract and validate every line emitted into reset_profile.vbs
            helper_lines: list[str] = []
            in_helper = False
            for line in vbs_text.splitlines():
                stripped = line.strip()
                if stripped.startswith("Sub WriteResetProfileHelper"):
                    in_helper = True
                    continue
                if in_helper and stripped == "End Sub":
                    break
                if in_helper and stripped.startswith("ts.WriteLine "):
                    val, rest = _extract_vbs_string_literal(stripped.split("ts.WriteLine ", 1)[1])
                    self.assertEqual(rest.strip(), "", f"Unexpected trailing tokens after ts.WriteLine: {rest!r}")
                    helper_lines.append(val)

            self.assertGreater(len(helper_lines), 20)
            helper_text = "\n".join(helper_lines)
            _assert_vbs_strings_well_formed(self, helper_text, "reset_profile.vbs")
            self.assertIn(
                'indexUrl = "file:///" & Replace(Replace(indexPath, "\\", "/"), " ", "%20") & "?installed=1"',
                helper_text,
            )
            self.assertIn('browserExe = ""', helper_text)
            self.assertIn(
                'launchArgs = "--app=" & Chr(34) & indexUrl & Chr(34) & " --user-data-dir=" & Chr(34) & profileDir & Chr(34) & " --no-first-run --no-default-browser-check"',
                helper_text,
            )
            self.assertIn("MsgBox \"Cannot reset the xprobe profile folder", helper_text)
            self.assertIn("WScript.Quit 1", helper_text)

    def _stage_macos_installer_app(self, root: Path) -> Path:
        installer_app = root / "Install xprobe.app"
        shutil.copytree(SOURCE_DIR / "macos_template" / "Contents", installer_app / "Contents")
        viewer_dir = installer_app / "Contents" / "Resources" / "viewer"
        viewer_dir.mkdir(parents=True, exist_ok=True)
        (viewer_dir / "index.html").write_text("<!doctype html><title>xprobe</title>", encoding="utf-8")
        return installer_app

    def _seed_macos_webkit_dirs(self, home: Path) -> tuple[list[Path], list[Path]]:
        bundle_id = "top.jackdojade.xprobe"
        subdirs = ("WebKit", "Caches", "HTTPStorages")
        targets: list[Path] = []
        unrelated_files: list[Path] = []

        for subdir in subdirs:
            target_dir = home / "Library" / subdir / bundle_id
            target_dir.mkdir(parents=True, exist_ok=True)
            (target_dir / "persisted.dat").write_text(f"webkit-{subdir}", encoding="utf-8")
            targets.append(target_dir)

            unrelated_dir = home / "Library" / subdir / "com.example.other"
            unrelated_dir.mkdir(parents=True, exist_ok=True)
            keep_file = unrelated_dir / "keep.txt"
            keep_file.write_text("do not delete", encoding="utf-8")
            unrelated_files.append(keep_file)

        prefs_dir = home / "Library" / "Preferences"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        prefs_file = prefs_dir / "com.example.keep.plist"
        prefs_file.write_text("keep-prefs", encoding="utf-8")
        unrelated_files.append(prefs_file)

        return targets, unrelated_files

    def test_macos_installer_and_reset_profile_script(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            installer_app = self._stage_macos_installer_app(tmp_path)
            run_sh = installer_app / "Contents" / "Resources" / "run.sh"

            fake_home = tmp_path / "fake home"
            fake_home.mkdir()
            targets, unrelated_files = self._seed_macos_webkit_dirs(fake_home)

            env = dict(os.environ)
            env["HOME"] = str(fake_home)
            env["XPROBE_NO_LAUNCH"] = "1"

            # Initial install must install executable reset-profile.sh and preserve existing WebKit data
            subprocess.run(["bash", str(run_sh)], env=env, check=True)

            app_bundle = fake_home / "Applications" / "xprobe.app"
            installed_reset = app_bundle / "Contents" / "Resources" / "reset-profile.sh"
            self.assertTrue(installed_reset.is_file(), "reset-profile.sh must be installed into xprobe.app")
            self.assertEqual(stat.S_IMODE(installed_reset.stat().st_mode), 0o755)
            self.assertTrue((app_bundle / "Contents" / "Resources" / "viewer" / "index.html").is_file())
            for target_dir in targets:
                self.assertTrue((target_dir / "persisted.dat").is_file(), f"Install must preserve {target_dir}")

            # Normal reinstall without --reset-profile must preserve existing WebKit data
            subprocess.run(["bash", str(run_sh)], env=env, check=True)
            for target_dir in targets:
                self.assertTrue((target_dir / "persisted.dat").is_file(), f"Reinstall must preserve {target_dir}")

            # Running installed reset-profile.sh directly must delete only the 3 target directories
            res = subprocess.run([str(installed_reset)], env=env, capture_output=True, text=True, check=True)
            self.assertIn("top.jackdojade.xprobe", res.stdout)
            for target_dir in targets:
                self.assertFalse(target_dir.exists(), f"reset-profile.sh must remove {target_dir}")
            self.assertTrue(app_bundle.is_dir(), "reset-profile.sh must leave ~/Applications/xprobe.app intact")
            for keep_file in unrelated_files:
                self.assertTrue(keep_file.is_file(), f"Unrelated file must remain intact: {keep_file}")

            # Re-seed and test run.sh --reset-profile
            targets, unrelated_files = self._seed_macos_webkit_dirs(fake_home)
            subprocess.run(["bash", str(run_sh), "--reset-profile"], env=env, check=True)
            for target_dir in targets:
                self.assertFalse(target_dir.exists(), f"run.sh --reset-profile must remove {target_dir}")
            self.assertTrue(installed_reset.is_file(), "run.sh --reset-profile must leave xprobe.app intact")
            for keep_file in unrelated_files:
                self.assertTrue(keep_file.is_file(), f"Unrelated file must remain intact: {keep_file}")

    def test_macos_reset_profile_refuses_symlinks_and_empty_home(self) -> None:
        reset_sh = SOURCE_DIR / "macos_template" / "Contents" / "Resources" / "reset-profile.sh"
        self.assertTrue(reset_sh.is_file())
        self.assertEqual(stat.S_IMODE(reset_sh.stat().st_mode), 0o755)

        # 1. Empty or unset HOME must fail cleanly
        for home_val in (None, ""):
            env = dict(os.environ)
            if home_val is None:
                env.pop("HOME", None)
            else:
                env["HOME"] = home_val
            res = subprocess.run(["bash", str(reset_sh)], env=env, capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0, f"Expected non-zero exit when HOME={home_val!r}")

        # 2. Symlinked ~/Library must be refused without touching symlink target
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            outside = tmp_path / "outside_secret"
            outside_target = outside / "WebKit" / "top.jackdojade.xprobe"
            outside_target.mkdir(parents=True)
            sentinel = outside_target / "secret.txt"
            sentinel.write_text("must survive", encoding="utf-8")

            fake_home = tmp_path / "home with space"
            fake_home.mkdir()
            (fake_home / "Library").symlink_to(outside)

            env = dict(os.environ)
            env["HOME"] = str(fake_home)
            res = subprocess.run(["bash", str(reset_sh)], env=env, capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("symlink", res.stderr.lower())
            self.assertTrue(sentinel.is_file(), "Symlinked ~/Library target must not be deleted")

        # 3. Symlinked parent directory (WebKit / Caches / HTTPStorages) must be refused
        for subdir in ("WebKit", "Caches", "HTTPStorages"):
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                outside = tmp_path / "outside_parent"
                outside_bundle = outside / "top.jackdojade.xprobe"
                outside_bundle.mkdir(parents=True)
                sentinel = outside_bundle / "secret.txt"
                sentinel.write_text("must survive", encoding="utf-8")

                fake_home = tmp_path / "home with space"
                (fake_home / "Library").mkdir(parents=True)
                (fake_home / "Library" / subdir).symlink_to(outside)

                env = dict(os.environ)
                env["HOME"] = str(fake_home)
                res = subprocess.run(["bash", str(reset_sh)], env=env, capture_output=True, text=True)
                self.assertNotEqual(res.returncode, 0, f"Expected refusal when {subdir} is a symlink")
                self.assertIn("symlink", res.stderr.lower())
                self.assertTrue(sentinel.is_file(), f"Symlink target for {subdir} must not be deleted")

        # 4. Symlinked target directory must be refused before deleting any sibling targets
        for subdir in ("WebKit", "Caches", "HTTPStorages"):
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                outside = tmp_path / "outside_target"
                outside.mkdir(parents=True)
                sentinel = outside / "secret.txt"
                sentinel.write_text("must survive", encoding="utf-8")

                fake_home = tmp_path / "home with space"
                targets, _ = self._seed_macos_webkit_dirs(fake_home)
                target_path = fake_home / "Library" / subdir / "top.jackdojade.xprobe"
                shutil.rmtree(target_path)
                target_path.symlink_to(outside)

                env = dict(os.environ)
                env["HOME"] = str(fake_home)
                res = subprocess.run(["bash", str(reset_sh)], env=env, capture_output=True, text=True)
                self.assertNotEqual(res.returncode, 0, f"Expected refusal when {subdir}/top.jackdojade.xprobe is a symlink")
                self.assertIn("symlink", res.stderr.lower())
                self.assertTrue(sentinel.is_file(), f"Symlink target for {subdir}/top.jackdojade.xprobe must not be deleted")
                for other_target in targets:
                    if other_target != target_path:
                        self.assertTrue(
                            (other_target / "persisted.dat").is_file(),
                            f"Pre-flight symlink refusal must not delete sibling {other_target}",
                        )


if __name__ == "__main__":
    unittest.main()
