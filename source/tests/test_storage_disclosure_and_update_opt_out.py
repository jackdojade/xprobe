"""Regression tests for localStorage disclosure, PWA update polling disclosure, and update opt-out."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402
import viewer_ui  # noqa: E402


def _extract_terms_section_2(html: str) -> str:
    match = re.search(
        r"<h3>2\. Local Processing, Storage, and Privacy</h3>(.*?)<h3>3\. Cookies</h3>",
        html,
        flags=re.DOTALL,
    )
    if not match:
        raise AssertionError("Could not locate Terms of Use Section 2 in rendered HTML")
    return match.group(1)


def _extract_js_string_constants(source_text: str) -> dict[str, str]:
    constants: dict[str, str] = {}
    # Match `const FOO = 'bar'` or `const FOO = ... || 'bar'`
    for m in re.finditer(
        r"""(?:const|let|var)\s+([A-Z][A-Z0-9_]*)\s*=\s*(?:[^;\n]*?\|\|\s*)?['"]([^'"]+)['"]""",
        source_text,
    ):
        constants[m.group(1)] = m.group(2)
    return constants


def _extract_written_localstorage_keys(viewer_ui_source: str) -> set[str]:
    """Extract every persistent localStorage key or key-prefix written in source/viewer_ui.py."""
    constants = _extract_js_string_constants(viewer_ui_source)
    written: set[str] = set()

    for m in re.finditer(r"localStorage\.setItem\(\s*([^,\n]+?)\s*,", viewer_ui_source):
        expr = m.group(1).strip()
        if (expr.startswith("'") and expr.endswith("'")) or (expr.startswith('"') and expr.endswith('"')):
            written.add(expr[1:-1])
        elif expr in constants:
            written.add(constants[expr])
        elif expr == "key":
            # Trace callers of arTtlSet(key, ...) and arSafeJsonSet(key, ...)
            for helper_call in re.finditer(
                r"\b(?:arTtlSet|arSafeJsonSet)\(\s*([^,\n]+?)\s*,",
                viewer_ui_source,
            ):
                arg = helper_call.group(1).strip()
                if arg == "key":
                    # Check `const key = AR_LS_CALIB_PREFIX + ...` helper pattern
                    for prefix_m in re.finditer(
                        r"const\s+key\s*=\s*([A-Z][A-Z0-9_]*)\s*\+",
                        viewer_ui_source,
                    ):
                        pname = prefix_m.group(1)
                        if pname in constants:
                            written.add(constants[pname])
                elif arg in constants:
                    written.add(constants[arg])
                elif (arg.startswith("'") and arg.endswith("'")) or (
                    arg.startswith('"') and arg.endswith('"')
                ):
                    written.add(arg[1:-1])
        else:
            raise AssertionError(
                f"Unrecognized localStorage.setItem key expression in viewer_ui.py: {expr!r}"
            )
    return written


class StorageDisclosureAndUpdateOptOutTests(unittest.TestCase):
    def test_every_written_localstorage_key_is_disclosed_and_cleared(self) -> None:
        viewer_ui_path = SOURCE_DIR / "viewer_ui.py"
        viewer_ui_text = viewer_ui_path.read_text(encoding="utf-8")

        written_keys = _extract_written_localstorage_keys(viewer_ui_text)
        expected_minimum = {
            "sch_odb_viewer_theme_v1",
            "sch_odb_viewer_shortcut_mode_v1",
            "sch_odb_viewer_auto_update_v1",
            "xprobe_ar_camera_id_v1",
            "xprobe_ar_cfg_aruco_v1",
            "xprobe_ar_cfg_charuco_v1",
            "xprobe_ar_calib_v1_",
        }
        self.assertTrue(
            expected_minimum.issubset(written_keys),
            f"Expected keys {expected_minimum - written_keys} missing from extracted keys {written_keys}",
        )

        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        for label, html in (("inline", html_inline), ("pwa", html_pwa)):
            section2 = _extract_terms_section_2(html)
            for key in sorted(written_keys):
                self.assertIn(
                    key,
                    section2,
                    f"localStorage key/prefix {key!r} is written in viewer_ui.py but not disclosed in Terms Section 2 ({label})",
                )

        # Verify every written key/prefix is explicitly cleared by clearAllAppLocalData()
        clear_fn_match = re.search(
            r"async function clearAllAppLocalData\(\)\s*\{(.*?)\n  \}",
            viewer_ui_text,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(clear_fn_match, "clearAllAppLocalData() not found in viewer_ui.py")
        clear_fn_body = clear_fn_match.group(1)
        constants = _extract_js_string_constants(viewer_ui_text)

        # Collect keys explicitly removed in clearAllAppLocalData (direct removeItem + AR_SETTINGS_LS_KEYS/PREFIXES)
        cleared_keys: set[str] = set()
        for m in re.finditer(r"localStorage\.removeItem\(\s*([A-Z][A-Z0-9_]*)\s*\)", clear_fn_body):
            cname = m.group(1)
            if cname in constants:
                cleared_keys.add(constants[cname])
        if "AR_SETTINGS_LS_KEYS" in clear_fn_body:
            arr_m = re.search(r"const AR_SETTINGS_LS_KEYS\s*=\s*\[(.*?)\];", viewer_ui_text, flags=re.DOTALL)
            if arr_m:
                cleared_keys.update(re.findall(r"['\"]([^'\"]+)['\"]", arr_m.group(1)))
        if "AR_SETTINGS_LS_PREFIXES" in clear_fn_body:
            arr_m = re.search(r"const AR_SETTINGS_LS_PREFIXES\s*=\s*\[(.*?)\];", viewer_ui_text, flags=re.DOTALL)
            if arr_m:
                cleared_keys.update(re.findall(r"['\"]([^'\"]+)['\"]", arr_m.group(1)))

        for key in sorted(written_keys):
            self.assertIn(
                key,
                cleared_keys,
                f"localStorage key/prefix {key!r} is not explicitly cleared in clearAllAppLocalData()",
            )

    def test_terms_section_2_discloses_polling_triggers_and_controls(self) -> None:
        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        for label, html in (("inline", html_inline), ("pwa", html_pwa)):
            section2 = _extract_terms_section_2(html)
            for phrase in (
                "keyboard shortcut mode preference",
                "sch_odb_viewer_shortcut_mode_v1",
                "automatic update check preference",
                "sch_odb_viewer_auto_update_v1",
                "./version.json",
                "./sw.js",
                "startup",
                "tab focus",
                "network reconnect",
                "15 minutes",
                "HTTP connection metadata",
                "Settings &rarr; Automatic update checks",
                "manual update check",
            ):
                self.assertIn(
                    phrase,
                    section2,
                    f"Terms Section 2 ({label}) missing required disclosure phrase: {phrase!r}",
                )

    def test_settings_modal_update_controls_accessibility_and_sw_bypass_preserved(self) -> None:
        html_inline = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        html_pwa = viewer_builder.render_standalone_viewer_html(None, pwa=True)

        for html in (html_inline, html_pwa):
            self.assertIn('<div class="gem-updates-group" id="gem-updates-group" hidden>', html)
            self.assertIn('<span class="gem-field-lbl" id="gem-auto-update-lbl">Automatic update checks</span>', html)
            self.assertIn('<div class="gem-seg" id="gem-auto-update-seg" role="group" aria-labelledby="gem-auto-update-lbl">', html)
            self.assertIn('id="gem-auto-update-on" data-gem-auto-update="on" aria-pressed="true"', html)
            self.assertIn('id="gem-auto-update-off" data-gem-auto-update="off" aria-pressed="false" tabindex="-1"', html)
            self.assertIn('id="gem-check-update-btn" aria-label="Check now for app updates"', html)
            self.assertIn('id="gem-update-check-status" role="status" aria-live="polite"', html)
            self.assertIn(".gem-btn:focus-visible", html)

        self.assertIn("initAccessibleSegGroup(autoUpdateSegEl);", viewer_ui.GEMINI_SHELL_JS)
        self.assertIn("syncSegGroupRovingTabindex(autoUpdateSegEl);", viewer_ui.GEMINI_SHELL_JS)

        # Verify service worker cache-bypass behavior for /version.json is untouched
        builder_text = (SOURCE_DIR / "viewer_builder.py").read_text(encoding="utf-8")
        self.assertIn("if (url.pathname.endsWith('/version.json')) return;", builder_text)

    @unittest.skipUnless(shutil.which("node"), "Node.js is required for runtime JS verification")
    def test_runtime_auto_update_opt_out_manual_check_and_clear_data(self) -> None:
        """Execute GEMINI_SHELL_JS in Node.js with a minimal browser mock to verify runtime behavior."""
        shell_js = viewer_ui.GEMINI_SHELL_JS
        harness = r"""
const fs = require('fs');
const vm = require('vm');
const SHELL_JS = fs.readFileSync(0, 'utf8');

function makeElement(id, opts = {}) {
  const attrs = Object.assign({}, opts.attrs || {});
  const listeners = new Map();
  const classes = new Set(opts.classes || []);
  const el = {
    id,
    hidden: !!opts.hidden,
    disabled: false,
    value: '',
    textContent: opts.textContent || '',
    innerHTML: '',
    style: {},
    dataset: {},
    parentElement: null,
    appendChild: (child) => {
      if (child && typeof child === 'object') child.parentElement = el;
      return child;
    },
    classList: {
      add: (...c) => c.forEach((x) => classes.add(x)),
      remove: (...c) => c.forEach((x) => classes.delete(x)),
      toggle: (c, force) => {
        if (force === undefined) {
          if (classes.has(c)) { classes.delete(c); return false; }
          classes.add(c); return true;
        }
        if (force) classes.add(c); else classes.delete(c);
        return !!force;
      },
      contains: (c) => classes.has(c),
    },
    setAttribute: (k, v) => { attrs[k] = String(v); },
    getAttribute: (k) => (k in attrs ? attrs[k] : null),
    removeAttribute: (k) => { delete attrs[k]; },
    addEventListener: (type, fn) => {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push(fn);
    },
    removeEventListener: () => {},
    dispatch: (type, ev = {}) => {
      const fns = listeners.get(type) || [];
      for (const fn of fns) fn(ev);
    },
    querySelectorAll: () => [],
    querySelector: () => null,
    contains: () => false,
    focus: () => {},
    getBoundingClientRect: () => ({ left: 0, right: 100, top: 0, bottom: 20 }),
  };
  return el;
}

async function runScenario(cfg) {
  const elements = new Map();
  const getEl = (id) => {
    if (!elements.has(id)) {
      const hidden = id === 'gem-updates-group' || id === 'gem-update-card' || id === 'gem-update-toast';
      elements.set(id, makeElement(id, { hidden }));
    }
    return elements.get(id);
  };

  const docListeners = new Map();
  const winListeners = new Map();
  const intervals = [];
  const fetchCalls = [];
  const swRegisterCalls = [];
  const swUpdateCalls = [];
  const swPostMessages = [];
  let swUnregisterCalls = 0;

  const waitingWorkerMock = {
    state: 'installed',
    postMessage: (msg) => swPostMessages.push(msg),
    addEventListener: () => {},
  };
  const swRegMock = {
    waiting: null,
    installing: null,
    addEventListener: () => {},
    update: async () => {
      swUpdateCalls.push(Date.now());
      if (cfg.swUpdateProducesWaiting) {
        swRegMock.waiting = waitingWorkerMock;
      }
      return swRegMock;
    },
    unregister: async () => {
      swUnregisterCalls += 1;
      return true;
    },
  };

  const lsMap = new Map(Object.entries(cfg.initialLocalStorage || {}));
  const localStorageMock = {
    get length() { return lsMap.size; },
    key: (i) => Array.from(lsMap.keys())[i] ?? null,
    getItem: (k) => (lsMap.has(k) ? lsMap.get(k) : null),
    setItem: (k, v) => { lsMap.set(String(k), String(v)); },
    removeItem: (k) => { lsMap.delete(String(k)); },
    clear: () => { lsMap.clear(); },
  };
  const ssMap = new Map();
  const sessionStorageMock = {
    get length() { return ssMap.size; },
    key: (i) => Array.from(ssMap.keys())[i] ?? null,
    getItem: (k) => (ssMap.has(k) ? ssMap.get(k) : null),
    setItem: (k, v) => { ssMap.set(String(k), String(v)); },
    removeItem: (k) => { ssMap.delete(String(k)); },
    clear: () => { ssMap.clear(); },
  };

  const documentMock = {
    visibilityState: 'visible',
    documentElement: makeElement('html'),
    body: makeElement('body'),
    activeElement: null,
    getElementById: (id) => getEl(id),
    querySelector: () => null,
    querySelectorAll: () => [],
    addEventListener: (type, fn) => {
      if (!docListeners.has(type)) docListeners.set(type, []);
      docListeners.get(type).push(fn);
    },
    removeEventListener: () => {},
  };

  const windowMock = {
    __STANDALONE_PWA__: cfg.standalonePwa !== false,
    __SCH_PCB_DESKTOP_APP__: !!cfg.desktopApp,
    __APP_VERSION__: '2.0.0',
    __APP_BUILD__: 'build-1',
    __CROSSPROBE_DATA__: { dummy: true },
    __XPROBE_SHORTCUTS__: {
      STORAGE_KEY: 'sch_odb_viewer_shortcut_mode_v1',
      _mode: 'standard',
      getMode() { return this._mode; },
      setMode(m) { this._mode = m; },
    },
    innerWidth: 1280,
    innerHeight: 800,
    matchMedia: () => ({ matches: false, addEventListener: () => {} }),
    addEventListener: (type, fn) => {
      if (!winListeners.has(type)) winListeners.set(type, []);
      winListeners.get(type).push(fn);
    },
    removeEventListener: () => {},
    requestAnimationFrame: (fn) => { try { fn(); } catch (_) {} return 1; },
    caches: {
      keys: async () => ['xprobe-v1'],
      delete: async () => true,
    },
  };

  const navigatorMock = {
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64)',
    platform: 'Linux x86_64',
    maxTouchPoints: 0,
    serviceWorker: {
      controller: {},
      addEventListener: () => {},
      register: async (url, opts) => {
        swRegisterCalls.push({ url, opts });
        return swRegMock;
      },
      getRegistration: async () => (cfg.hasExistingRegistration ? swRegMock : undefined),
      getRegistrations: async () => [swRegMock],
    },
  };

  const locationMock = {
    protocol: cfg.protocol || 'https:',
    hostname: cfg.hostname || 'xprobe.example.org',
    search: '',
    reload: () => {},
  };

  const fetchMock = async (url, opts) => {
    fetchCalls.push({ url: String(url), opts });
    if (cfg.failFetch) {
      throw new Error('network error');
    }
    return {
      ok: true,
      json: async () => ({
        version: cfg.remoteVersion || '2.0.0',
        build: cfg.remoteBuild || 'build-1',
      }),
    };
  };

  const sandbox = {
    window: windowMock,
    document: documentMock,
    navigator: navigatorMock,
    location: locationMock,
    localStorage: localStorageMock,
    sessionStorage: sessionStorageMock,
    fetch: fetchMock,
    URLSearchParams,
    console,
    Date,
    Math,
    Promise,
    Set,
    Map,
    Array,
    Object,
    String,
    Number,
    Boolean,
    RegExp,
    JSON,
    parseInt,
    requestAnimationFrame: windowMock.requestAnimationFrame,
    setTimeout: (fn) => { return 1; },
    clearTimeout: () => {},
    setInterval: (fn, ms) => { intervals.push({ fn, ms }); return intervals.length; },
    clearInterval: () => {},
  };
  sandbox.globalThis = sandbox;
  windowMock.document = documentMock;
  windowMock.navigator = navigatorMock;
  windowMock.location = locationMock;
  windowMock.localStorage = localStorageMock;
  windowMock.sessionStorage = sessionStorageMock;

  const code = SHELL_JS;
  vm.runInNewContext(code, sandbox, { filename: 'gemini_shell.js' });

  // Flush microtasks from startup promises
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  return {
    getEl,
    docListeners,
    winListeners,
    intervals,
    fetchCalls,
    swRegisterCalls,
    swUpdateCalls,
    swPostMessages,
    getSwUnregisterCalls: () => swUnregisterCalls,
    lsMap,
    documentMock,
  };
}

(async () => {
  // Scenario 1: Hosted PWA with automatic update checks DISABLED
  const s1 = await runScenario({
    standalonePwa: true,
    protocol: 'https:',
    hostname: 'xprobe.example.org',
    hasExistingRegistration: true,
    swUpdateProducesWaiting: true,
    remoteVersion: '9.9.9',
    remoteBuild: 'build-9',
    initialLocalStorage: {
      sch_odb_viewer_auto_update_v1: 'off',
      sch_odb_viewer_shortcut_mode_v1: 'alt-shift',
    },
  });

  // Trigger visibilitychange, online, and 15-minute timer
  s1.documentMock.visibilityState = 'visible';
  for (const fn of (s1.docListeners.get('visibilitychange') || [])) fn();
  for (const fn of (s1.winListeners.get('online') || [])) fn();
  for (const it of s1.intervals) {
    if (it.ms === 15 * 60 * 1000) it.fn();
  }
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  const suppressedSnapshot = {
    updatesGroupHidden: s1.getEl('gem-updates-group').hidden,
    onPressed: s1.getEl('gem-auto-update-on').getAttribute('aria-pressed'),
    offPressed: s1.getEl('gem-auto-update-off').getAttribute('aria-pressed'),
    fetchCount: s1.fetchCalls.length,
    swRegisterCount: s1.swRegisterCalls.length,
    swUpdateCount: s1.swUpdateCalls.length,
  };

  // Now click manual Check now button while automatic checks remain disabled
  const checkBtn = s1.getEl('gem-check-update-btn');
  checkBtn.textContent = 'Check now';
  checkBtn.setAttribute('aria-label', 'Check now for app updates');
  checkBtn.dispatch('click');
  const duringManualCheck = {
    disabled: checkBtn.disabled,
    textContent: checkBtn.textContent,
    ariaLabel: checkBtn.getAttribute('aria-label'),
  };
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  const afterManualCheck = {
    fetchCount: s1.fetchCalls.length,
    fetchUrl: s1.fetchCalls[0]?.url || '',
    swUpdateCount: s1.swUpdateCalls.length,
    updateCardHidden: s1.getEl('gem-update-card').hidden,
    statusText: s1.getEl('gem-update-check-status').textContent,
    btnDisabled: checkBtn.disabled,
    btnTextContent: checkBtn.textContent,
    btnAriaLabel: checkBtn.getAttribute('aria-label'),
  };

  // Click Install update to confirm manual install still works
  s1.getEl('gem-modal-update-btn').dispatch('click');
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  const afterManualInstall = {
    postMessages: s1.swPostMessages,
  };

  // Click Clear Local Data and verify both keys removed and toggle reset to On
  s1.getEl('gem-clear-data-btn').dispatch('click');
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  const afterClear = {
    hasAutoUpdateKey: s1.lsMap.has('sch_odb_viewer_auto_update_v1'),
    hasShortcutKey: s1.lsMap.has('sch_odb_viewer_shortcut_mode_v1'),
    onPressed: s1.getEl('gem-auto-update-on').getAttribute('aria-pressed'),
    offPressed: s1.getEl('gem-auto-update-off').getAttribute('aria-pressed'),
    swUnregisterCalls: s1.getSwUnregisterCalls(),
  };

  // Scenario 2: Hosted PWA default (enabled)
  const s2 = await runScenario({
    standalonePwa: true,
    protocol: 'https:',
    hostname: 'xprobe.example.org',
    remoteVersion: '2.0.0',
    remoteBuild: 'build-1',
  });
  // Toggle off via UI button
  s2.getEl('gem-auto-update-off').dispatch('click');
  const defaultSnapshot = {
    updatesGroupHidden: s2.getEl('gem-updates-group').hidden,
    startupFetchCount: s2.fetchCalls.length,
    startupSwRegisterCount: s2.swRegisterCalls.length,
    persistedAfterOffClick: s2.lsMap.get('sch_odb_viewer_auto_update_v1'),
  };

  // Scenario 3: Non-hosted file:// build keeps update controls hidden
  const s3 = await runScenario({
    standalonePwa: true,
    protocol: 'file:',
    hostname: '',
  });
  const fileModeSnapshot = {
    updatesGroupHidden: s3.getEl('gem-updates-group').hidden,
    fetchCount: s3.fetchCalls.length,
    swRegisterCount: s3.swRegisterCalls.length,
  };

  // Scenario 4: Failed manual check still restores button label and aria-label in finally
  const s4 = await runScenario({
    standalonePwa: true,
    protocol: 'https:',
    hostname: 'xprobe.example.org',
    failFetch: true,
    initialLocalStorage: {
      sch_odb_viewer_auto_update_v1: 'off',
    },
  });
  const failBtn = s4.getEl('gem-check-update-btn');
  failBtn.textContent = 'Check now';
  failBtn.setAttribute('aria-label', 'Check now for app updates');
  failBtn.dispatch('click');
  const duringFailedManualCheck = {
    disabled: failBtn.disabled,
    textContent: failBtn.textContent,
    ariaLabel: failBtn.getAttribute('aria-label'),
  };
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));
  const afterFailedManualCheck = {
    disabled: failBtn.disabled,
    textContent: failBtn.textContent,
    ariaLabel: failBtn.getAttribute('aria-label'),
  };

  console.log(JSON.stringify({
    suppressedSnapshot,
    duringManualCheck,
    afterManualCheck,
    afterManualInstall,
    afterClear,
    defaultSnapshot,
    fileModeSnapshot,
    duringFailedManualCheck,
    afterFailedManualCheck,
  }));
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
"""
        proc = subprocess.run(
            ["node", "-e", harness],
            input=shell_js,
            capture_output=True,
            text=True,
            check=True,
        )
        result = json.loads(proc.stdout.strip())

        # Disabled auto-update checks suppress startup, visibilitychange, online, and 15-min polling
        sup = result["suppressedSnapshot"]
        self.assertFalse(sup["updatesGroupHidden"])
        self.assertEqual(sup["onPressed"], "false")
        self.assertEqual(sup["offPressed"], "true")
        self.assertEqual(sup["fetchCount"], 0)
        self.assertEqual(sup["swRegisterCount"], 0)
        self.assertEqual(sup["swUpdateCount"], 0)

        # Manual check works even when automatic checks are disabled and keeps aria-label aligned
        during_man = result["duringManualCheck"]
        self.assertTrue(during_man["disabled"])
        self.assertEqual(during_man["textContent"], "Update check…")
        self.assertEqual(during_man["ariaLabel"], "Update check…")
        self.assertTrue(during_man["ariaLabel"].startswith(during_man["textContent"]))

        man = result["afterManualCheck"]
        self.assertEqual(man["fetchCount"], 1)
        self.assertTrue(man["fetchUrl"].startswith("./version.json?ts="))
        self.assertEqual(man["swUpdateCount"], 1)
        self.assertFalse(man["updateCardHidden"])
        self.assertIn("Update available", man["statusText"])
        self.assertFalse(man["btnDisabled"])
        self.assertEqual(man["btnTextContent"], "Check now")
        self.assertEqual(man["btnAriaLabel"], "Check now for app updates")
        self.assertTrue(man["btnAriaLabel"].startswith(man["btnTextContent"]))

        # Failed manual check restores textContent and aria-label via finally
        during_fail = result["duringFailedManualCheck"]
        self.assertTrue(during_fail["disabled"])
        self.assertEqual(during_fail["textContent"], "Update check…")
        self.assertEqual(during_fail["ariaLabel"], "Update check…")
        after_fail = result["afterFailedManualCheck"]
        self.assertFalse(after_fail["disabled"])
        self.assertEqual(after_fail["textContent"], "Check now")
        self.assertEqual(after_fail["ariaLabel"], "Check now for app updates")

        # Manual install posts SKIP_WAITING
        self.assertIn({"type": "SKIP_WAITING"}, result["afterManualInstall"]["postMessages"])

        # Clear Local Data removes both keys and resets toggle to On
        clr = result["afterClear"]
        self.assertFalse(clr["hasAutoUpdateKey"])
        self.assertFalse(clr["hasShortcutKey"])
        self.assertEqual(clr["onPressed"], "true")
        self.assertEqual(clr["offPressed"], "false")
        self.assertGreaterEqual(clr["swUnregisterCalls"], 1)

        # Default hosted PWA enables automatic checks and persists 'off' when toggled
        dflt = result["defaultSnapshot"]
        self.assertFalse(dflt["updatesGroupHidden"])
        self.assertEqual(dflt["startupFetchCount"], 1)
        self.assertEqual(dflt["startupSwRegisterCount"], 1)
        self.assertEqual(dflt["persistedAfterOffClick"], "off")

        # file:// build hides the hosted-PWA update controls
        fm = result["fileModeSnapshot"]
        self.assertTrue(fm["updatesGroupHidden"])
        self.assertEqual(fm["fetchCount"], 0)
        self.assertEqual(fm["swRegisterCount"], 0)


if __name__ == "__main__":
    unittest.main()
