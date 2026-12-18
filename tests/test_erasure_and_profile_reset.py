"""Tests for full 8-surface in-app erasure and Windows/Linux desktop profile reset."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / "source"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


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
        # 7. CP_DATA + AR reference board rasters nulled in clearDataset
        self.assertIn("arState.refTopImgData = null;", html_inline)
        self.assertIn("arState.refBotImgData = null;", html_inline)
        self.assertIn("arState.refBoardKey = '';", html_inline)
        # 8. stopLiveAr exposed on __CP_API__ and invoked by Clear Local Data
        self.assertIn("stopLiveAr: () => {", html_inline)
        self.assertIn("window.__CP_API__?.stopLiveAr?.()", html_inline)

        # Terms of Use Section 2 & Settings status disclosures (in both inline and PWA HTML)
        for html in (html_inline, html_pwa):
            self.assertIn("%LOCALAPPDATA%\\xprobe\\profile", html)
            self.assertIn("~/.local/share/xprobe/profile", html)
            self.assertIn("launch.sh --reset-profile", html)
            self.assertIn("xprobe (Reset Profile)", html)
            self.assertIn('id="gem-clear-data-status"', html)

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

            fake_home = tmp_path / "home"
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
            self.assertIn("[Desktop Action reset-profile]", desktop_file.read_text(encoding="utf-8"))
            self.assertIn("launch.sh --reset-profile", desktop_file.read_text(encoding="utf-8"))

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
            # Guards deletion strictly to xprobe\profile
            self.assertIn('LCase(fso.GetParentFolderName(targetProfileDir)) <> LCase(expectedInstallDir)', vbs_text)
            self.assertIn('LCase(fso.GetFileName(targetProfileDir)) <> "profile"', vbs_text)
            self.assertIn(
                'LCase(fso.GetParentFolderName(profileDir)) = LCase(installDir) And LCase(fso.GetFileName(profileDir)) = ""profile""',
                vbs_text,
            )


if __name__ == "__main__":
    unittest.main()
