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

            for expected in macos_paths:
                self.assertIn(expected, status_block, f"Missing {expected} in Settings Clear Local Data note")
                self.assertIn(expected, terms_block, f"Missing {expected} in Terms of Use Section 2")
            self.assertIn("run.sh", terms_block)
            self.assertIn("--reset-profile", terms_block)

        # Post-clear status message in inline JS must also include macOS paths and reset script
        cleared_idx = html_inline.index("const clearedSummaryHtml =")
        cleared_block = html_inline[cleared_idx : cleared_idx + 900]
        for expected in macos_paths:
            self.assertIn(expected, cleared_block, f"Missing {expected} in post-clear status summary")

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

    def test_clear_local_data_wires_parse_cancellation_and_worker_termination(self) -> None:
        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        processor_js = (SOURCE_DIR / "vendor" / "processor.js").read_text(encoding="utf-8")

        # UI cancellation token & AbortController wiring
        self.assertIn("let parseSessionToken = 0;", html_inline)
        self.assertIn("let activeParseAbortController = null;", html_inline)
        self.assertIn("function cancelActiveDesignParse()", html_inline)
        self.assertIn("window.__XPROBE_PROCESSOR__?.cancelActiveProcessing?.()", html_inline)
        self.assertIn("proc.processDesignFilesOffline(filesToProcess, setProgress, { signal: abortController?.signal })", html_inline)
        self.assertIn("dataset?.schematic?._pdfRuntime?.destroy?.()", html_inline)

        # clearAllAppLocalData and clearDataBtn invoke cancelActiveDesignParse before clearing storage / dataset
        clear_all_idx = html_inline.index("async function clearAllAppLocalData()")
        clear_all_body = html_inline[clear_all_idx : clear_all_idx + 240]
        self.assertIn("cancelActiveDesignParse();", clear_all_body)

        clear_btn_idx = html_inline.index("clearDataBtn.addEventListener('click'")
        clear_btn_body = html_inline[clear_btn_idx : clear_btn_idx + 300]
        self.assertIn("cancelActiveDesignParse();", clear_btn_body)
        self.assertLess(clear_btn_body.index("cancelActiveDesignParse();"), clear_btn_body.index("clearAllAppLocalData()"))

        # processor.js exports cancelActiveProcessing and terminateActiveWorkers
        self.assertIn("cancelActiveProcessing,", processor_js)
        self.assertIn("terminateActiveWorkers,", processor_js)

    def test_processor_worker_cancellation_fallback_and_opfs_abort_runtime(self) -> None:
        processor_path = SOURCE_DIR / "vendor" / "processor.js"
        node_script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const processorSrc = fs.readFileSync(process.argv[1], 'utf8');

function createHarness() {
  const workers = [];
  class MockWorker {
    constructor(url) {
      this.url = url;
      this.terminated = false;
      this.messages = [];
      this.onmessage = null;
      this.onerror = null;
      workers.push(this);
    }
    postMessage(msg) {
      this.messages.push(msg);
      if (typeof MockWorker.onPostMessage === 'function') {
        MockWorker.onPostMessage(this, msg);
      }
    }
    terminate() {
      this.terminated = true;
    }
  }
  MockWorker.onPostMessage = null;

  const opfsLog = { getDirectoryCalls: 0, writes: [], closes: [], aborts: [] };
  const makeMockOpfs = (onStep) => ({
    async getDirectory() {
      opfsLog.getDirectoryCalls++;
      if (onStep) await onStep('getDirectory');
      const makeDir = (path) => ({
        async getDirectoryHandle(name) {
          if (onStep) await onStep(`dir:${path}/${name}`);
          return makeDir(`${path}/${name}`);
        },
        async getFileHandle(name) {
          if (onStep) await onStep(`file:${path}/${name}`);
          return {
            async createWritable() {
              if (onStep) await onStep(`writable:${path}/${name}`);
              return {
                async write(data) {
                  opfsLog.writes.push(`${path}/${name}`);
                  if (onStep) await onStep(`write:${path}/${name}`);
                },
                async close() {
                  opfsLog.closes.push(`${path}/${name}`);
                },
                async abort() {
                  opfsLog.aborts.push(`${path}/${name}`);
                },
              };
            },
          };
        },
      });
      return makeDir('');
    },
  });

  const sandbox = {
    console,
    setTimeout,
    clearTimeout,
    URL,
    AbortController,
    DOMException,
    TextEncoder,
    TextDecoder,
    Uint8Array,
    Uint16Array,
    Uint32Array,
    Int32Array,
    Float32Array,
    Float64Array,
    ArrayBuffer,
    DataView,
    Map,
    Set,
    WeakMap,
    Promise,
    Math,
    Date,
    RegExp,
    JSON,
    Object,
    Array,
    Number,
    String,
    Boolean,
    Error,
    TypeError,
    RangeError,
    Worker: MockWorker,
    location: { protocol: 'https:', href: 'https://xprobe.local/index.html' },
    navigator: { storage: makeMockOpfs(null) },
  };
  sandbox.globalThis = sandbox;
  sandbox.window = sandbox;
  sandbox.self = sandbox;

  vm.runInNewContext(processorSrc, sandbox, {
    filename: 'processor.js',
    importModuleDynamically: async () => {
      return await import(
        'data:text/javascript,' +
        encodeURIComponent(
          'export const GlobalWorkerOptions = {}; ' +
          'export const OPS = { moveTo: 13, lineTo: 14, stroke: 20 }; ' +
          'export function getDocument(...args) { return globalThis.__mockPdfGetDocument(...args); }'
        )
      );
    },
  });
  return {
    proc: sandbox.__XPROBE_PROCESSOR__,
    workers,
    MockWorker,
    sandbox,
    opfsLog,
    setOpfsHook(fn) {
      sandbox.navigator.storage = makeMockOpfs(fn);
    },
  };
}

function makeFile(name, text) {
  const bytes = new TextEncoder().encode(text);
  return {
    name,
    size: bytes.byteLength,
    async arrayBuffer() {
      return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
    },
    async text() {
      return text;
    },
  };
}

const VALID_GENCAD = [
  '$HEADER',
  'GENCAD 1.4',
  'UNITS MM',
  '$ENDHEADER',
  '$BOARD',
  'LINE 0 0 10 0',
  'LINE 10 0 10 10',
  'LINE 10 10 0 10',
  'LINE 0 10 0 0',
  '$ENDBOARD',
  '$PADS',
  'PAD P1 ROUND 1',
  '$ENDPADS',
  '$SHAPES',
  'SHAPE S1',
  'PIN 1 P1 0 0 TOP 0 0',
  '$ENDSHAPES',
  '$COMPONENTS',
  'COMPONENT U1',
  'SHAPE S1 0 0',
  'PLACE 5 5',
  'LAYER TOP',
  'ROTATION 0',
  '$ENDCOMPONENTS',
  '$SIGNALS',
  'SIGNAL VCC_SECRET_BOARD',
  'NODE U1 1',
  '$ENDSIGNALS',
].join('\n');

const VALID_EDIF = `(edif confidential_board
  (edifVersion 2 0 0)
  (edifLevel 0)
  (keywordMap (keywordLevel 0))
  (library LIB
    (edifLevel 0)
    (technology (numberDefinition))
    (cell IC (cellType GENERIC)
      (view NET (viewType NETLIST)
        (interface (port P1 (direction INPUT)))
      )
    )
  )
  (design TOP
    (cellRef TOP (libraryRef LIB))
  )
)`;

const VALID_ASCII_STL = [
  'solid board_3d',
  '  facet normal 0 0 1',
  '    outer loop',
  '      vertex 0 0 0',
  '      vertex 10 0 0',
  '      vertex 0 10 0',
  '    endloop',
  '  endfacet',
  'endsolid board_3d',
].join('\n');

(async () => {
  // 1. In-flight worker cancellation race across parseFab, parseNetlist, parse3d
  {
    const { proc, workers, MockWorker } = createHarness();
    const ac = new AbortController();
    const dispatchedCmds = [];
    let allDispatched;
    const waitAll = new Promise((r) => { allDispatched = r; });

    MockWorker.onPostMessage = (w, msg) => {
      dispatchedCmds.push(msg.cmd);
      if (dispatchedCmds.length === 3) allDispatched();
    };

    let progressAfterCancel = 0;
    let cancelledFlag = false;
    const parsePromise = proc.processDesignFilesOffline(
      {
        odb: makeFile('confidential_board.cad', VALID_GENCAD),
        netlist: makeFile('confidential_board.edf', VALID_EDIF),
        model3d: makeFile('confidential_board.stl', VALID_ASCII_STL),
      },
      () => { if (cancelledFlag) progressAfterCancel++; },
      { signal: ac.signal }
    );

    await waitAll;
    assert.equal(workers.length, 3, 'Expected 3 in-flight workers (parseFab, parseNetlist, parse3d)');
    assert.equal(workers.filter((w) => !w.terminated).length, 3);

    // Simulate Clear Local Data: abort signal + cancelActiveProcessing()
    cancelledFlag = true;
    ac.abort();
    const cancelRes = proc.cancelActiveProcessing();
    assert.equal(cancelRes.cancelled, true);

    // Every worker must be terminated immediately
    assert.equal(workers.filter((w) => !w.terminated).length, 0, 'All active workers must be terminated');

    // Even if a rogue worker tries to post a late result, processDesignFilesOffline must reject with AbortError
    for (const w of workers) {
      if (w.onmessage && w.messages[0]) {
        w.onmessage({ data: { id: w.messages[0].id, ok: true, result: { pcb: { components: [{ refdes: 'U1' }] } } } });
      }
    }

    await assert.rejects(parsePromise, (err) => err && err.name === 'AbortError');
    assert.equal(progressAfterCancel, 0, 'No progress updates should fire after cancellation');
  }

  // 2. Legacy caller (no opts.signal) cancelled via cancelActiveProcessing()
  {
    const { proc, workers, MockWorker } = createHarness();
    let dispatched;
    const waitDispatched = new Promise((r) => { dispatched = r; });
    MockWorker.onPostMessage = () => dispatched();

    const p = proc.processDesignFilesOffline({
      odb: makeFile('secret_step.cad', VALID_GENCAD),
    });
    await waitDispatched;
    assert.equal(workers.length, 1);
    const res = proc.cancelActiveProcessing();
    assert.equal(res.terminatedWorkers, 1);
    assert.equal(workers[0].terminated, true);
    await assert.rejects(p, (err) => err && err.name === 'AbortError');
  }

  // 3. parseFabricationStepWithWorker cancellation must not fall back to main thread
  {
    const { proc, workers, MockWorker } = createHarness();
    const ac = new AbortController();
    let dispatched;
    const waitDispatched = new Promise((r) => { dispatched = r; });
    MockWorker.onPostMessage = () => dispatched();

    // Use invalid content so main-thread parseFabricationFile would throw a non-AbortError if reached
    const p = proc.parseFabricationStepWithWorker(
      makeFile('board.cad', 'NOT_A_VALID_FABRICATION_FILE'),
      'pcb',
      { signal: ac.signal }
    );
    await waitDispatched;
    assert.equal(workers.length, 1);
    ac.abort();
    assert.equal(workers[0].terminated, true);
    await assert.rejects(p, (err) => err && err.name === 'AbortError');
  }

  // 4. analyzeWorker cancellation inside processSchematicPdf must terminate worker & destroy doc without main-thread fallback
  {
    const { proc, workers, MockWorker } = createHarness();
    let docDestroyed = false;
    globalThis.__mockPdfGetDocument = () => ({
      promise: Promise.resolve({
        numPages: 1,
        async getPage() {
          return {
            getViewport() { return { width: 100, height: 100, transform: [1, 0, 0, -1, 0, 100] }; },
            async getTextContent() { return { items: [{ str: 'U1', transform: [1, 0, 0, 1, 10, 10], width: 10, height: 5 }] }; },
            async getOperatorList() { return { fnArray: [], argsArray: [] }; },
            cleanup() {},
          };
        },
        destroy() { docDestroyed = true; },
      }),
    });

    const ac = new AbortController();
    let analyzeStarted;
    const waitAnalyze = new Promise((r) => { analyzeStarted = r; });

    MockWorker.onPostMessage = (w, msg) => {
      if (msg.cmd === 'parseFab') {
        w.onmessage({
          data: {
            id: msg.id,
            ok: true,
            result: {
              pcb: {
                source: 'b.cad',
                bbox: [0, 0, 10, 10],
                profile: [],
                nets: ['$NONE$', 'VCC_SECRET_BOARD'],
                layers: [],
                components: [{ refdes: 'U1', x: 5, y: 5, bbox: [4, 4, 6, 6], side: 'top', pins: [{ pin: '1', net: 'VCC_SECRET_BOARD' }] }],
              },
              odbBom: {},
            },
          },
        });
      } else if (msg.cmd === 'initSchContext') {
        w.onmessage({ data: { id: msg.id, ok: true, result: { ok: true } } });
      } else if (msg.cmd === 'analyzePage') {
        analyzeStarted();
      }
    };

    const p = proc.processDesignFilesOffline(
      {
        sch: makeFile('confidential_sch.pdf', '%PDF-1.4\n'),
        odb: makeFile('confidential_board.cad', VALID_GENCAD),
      },
      null,
      { signal: ac.signal }
    );

    await waitAnalyze;
    const analyzeWorkers = workers.filter((w) => w.messages.some((m) => m.cmd === 'analyzePage'));
    assert.equal(analyzeWorkers.length, 1);
    assert.equal(analyzeWorkers[0].terminated, false);

    ac.abort();
    assert.equal(analyzeWorkers[0].terminated, true, 'analyzeWorker must be terminated on abort');
    await assert.rejects(p, (err) => err && err.name === 'AbortError');
    assert.equal(docDestroyed, true, 'PDF document must be destroyed on abort');
  }

  // 5. Genuine worker onerror (uncancelled) must still fall back to main-thread parsing
  {
    const { proc, workers, MockWorker } = createHarness();
    MockWorker.onPostMessage = (w) => {
      setTimeout(() => {
        if (!w.terminated && w.onerror) {
          w.onerror(new Error('Simulated CSP/worker crash'));
        }
      }, 0);
    };

    const dataset = await proc.processDesignFilesOffline({
      odb: makeFile('fallback_board.cad', VALID_GENCAD),
      model3d: makeFile('fallback_board.stl', VALID_ASCII_STL),
    });
    assert.equal(workers.length, 2);
    assert.ok(dataset && dataset.pcb, 'Dataset should load via main-thread fallback');
    assert.equal(dataset.pcb.components.length, 1);
    assert.equal(dataset.pcb.components[0].refdes, 'U1');
    assert.ok(dataset.model3d && dataset.model3d.stats.triangles === 1);
  }

  // 6. saveProcessedToDerived with { persistOpfs: true, signal } aborts before and during OPFS writes
  {
    const { proc, opfsLog, setOpfsHook } = createHarness();
    const dummyDataset = { design_id: 'SECRET_BOARD', schematic: { pages: [] } };

    // 6a. Pre-aborted signal must not touch OPFS at all
    const preAborted = new AbortController();
    preAborted.abort();
    await assert.rejects(
      proc.saveProcessedToDerived(dummyDataset, [], { persistOpfs: true, signal: preAborted.signal }),
      (err) => err && err.name === 'AbortError'
    );
    assert.equal(opfsLog.getDirectoryCalls, 0);
    assert.equal(opfsLog.writes.length, 0);

    // 6b. Signal aborted mid-write must abort writable stream and stop further page blob writes
    const midAbort = new AbortController();
    setOpfsHook(async (step) => {
      if (step.startsWith('writable:')) {
        midAbort.abort();
      }
    });
    await assert.rejects(
      proc.saveProcessedToDerived(
        dummyDataset,
        [{ filename: 'page-01.png', blob: new Uint8Array([1, 2, 3]) }],
        { persistOpfs: true, signal: midAbort.signal }
      ),
      (err) => err && err.name === 'AbortError'
    );
    assert.equal(opfsLog.writes.length, 0, 'No OPFS write should commit after mid-flight abort');
    assert.equal(opfsLog.closes.length, 0, 'No OPFS file should close after mid-flight abort');
    assert.equal(opfsLog.aborts.length, 1, 'Open writable stream should be aborted');
  }

  console.log('ALL_PROCESSOR_CANCELLATION_TESTS_PASSED');
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""
        res = subprocess.run(
            ["node", "--experimental-vm-modules", "-e", node_script, str(processor_path)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            res.returncode,
            0,
            f"Node worker cancellation runtime test failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
        )
        self.assertIn("ALL_PROCESSOR_CANCELLATION_TESTS_PASSED", res.stdout)


if __name__ == "__main__":
    unittest.main()
