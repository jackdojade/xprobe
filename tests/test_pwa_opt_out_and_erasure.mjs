import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const repoRoot = path.resolve(import.meta.dirname, '..');
const viewerUiPath = path.resolve(repoRoot, 'source/viewer_ui.py');
const viewerBuilderPath = path.resolve(repoRoot, 'source/viewer_builder.py');
const readmePath = path.resolve(repoRoot, 'README.md');

const viewerUiSource = fs.readFileSync(viewerUiPath, 'utf8');
const viewerBuilderSource = fs.readFileSync(viewerBuilderPath, 'utf8');
const readmeSource = fs.readFileSync(readmePath, 'utf8');

function extractSlice(src, startMarker, endMarker) {
  const start = src.indexOf(startMarker);
  assert.notEqual(start, -1, `Start marker not found: ${startMarker}`);
  const end = src.indexOf(endMarker, start);
  assert.notEqual(end, -1, `End marker not found: ${endMarker}`);
  return src.slice(start, end);
}

function makeClassList(initial = []) {
  const set = new Set(initial);
  return {
    add(...names) { names.forEach((n) => set.add(n)); },
    remove(...names) { names.forEach((n) => set.delete(n)); },
    toggle(name, force) {
      if (force === undefined) {
        if (set.has(name)) { set.delete(name); return false; }
        set.add(name); return true;
      }
      if (force) set.add(name);
      else set.delete(name);
      return !!force;
    },
    contains(name) { return set.has(name); },
  };
}

function makeElement(id, initialHidden = false) {
  const listeners = new Map();
  const attrs = new Map();
  return {
    id,
    hidden: initialHidden,
    disabled: false,
    textContent: '',
    innerHTML: '',
    value: '',
    classList: makeClassList(),
    setAttribute(k, v) { attrs.set(k, String(v)); },
    getAttribute(k) { return attrs.get(k) ?? null; },
    addEventListener(type, fn) {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push(fn);
    },
    async click() {
      const fns = listeners.get('click') || [];
      for (const fn of fns) {
        await fn({ preventDefault() {}, stopPropagation() {} });
      }
    },
  };
}

function makeStorage(initial = {}) {
  const store = new Map(Object.entries(initial));
  return {
    get length() { return store.size; },
    getItem(k) { return store.has(k) ? store.get(k) : null; },
    setItem(k, v) { store.set(String(k), String(v)); },
    removeItem(k) { store.delete(String(k)); },
    clear() { store.clear(); },
    key(i) { return Array.from(store.keys())[i] ?? null; },
    keysSnapshot() { return Array.from(store.keys()); },
  };
}

function createHarness(options = {}) {
  const {
    initialLocalStorage = {},
    initialSessionStorage = {},
    initialCaches = ['xprobe-v1.16.0-shell', 'xprobe-vendor-abc123'],
    staleRegistrations = [],
    remoteVersionResponse = { ok: true, version: '1.16.0', build: 'build-1' },
    currentVersion = '1.16.0',
    currentBuild = 'build-1',
    indexHtmlOk = true,
  } = options;

  const localStorage = makeStorage(initialLocalStorage);
  const sessionStorage = makeStorage(initialSessionStorage);
  const cacheSet = new Set(initialCaches);

  const elements = {
    settingsBtn: makeElement('gem-settings-btn', false),
    updatesGroup: makeElement('gem-updates-group', true),
    autoUpdateSegEl: makeElement('gem-auto-update-seg', false),
    autoUpdateOnBtn: makeElement('gem-auto-update-on', false),
    autoUpdateOffBtn: makeElement('gem-auto-update-off', false),
    checkUpdateBtn: makeElement('gem-check-update-btn', false),
    updateCheckStatus: makeElement('gem-update-check-status', false),
    updateCard: makeElement('gem-update-card', true),
    modalUpdateTitle: makeElement('gem-modal-update-title', false),
    modalUpdateSub: makeElement('gem-modal-update-sub', false),
    modalUpdateBtn: makeElement('gem-modal-update-btn', false),
    updateToast: makeElement('gem-update-toast', true),
    updateToastTitle: makeElement('gem-update-toast-title', false),
    updateToastSub: makeElement('gem-update-toast-sub', false),
    updateInstallBtn: makeElement('gem-update-install-btn', false),
    updateLaterBtn: makeElement('gem-update-later-btn', false),
    clearDataBtn: makeElement('gem-clear-data-btn', false),
    clearDataStatus: makeElement('gem-clear-data-status', false),
    folderStatus: makeElement('gem-folder-status', false),
    directFilesInput: makeElement('gem-files-input', false),
    searchInput: makeElement('gem-search-input', false),
  };

  const events = {
    swRegisterCalls: [],
    swUpdateCalls: 0,
    swUnregisterCalls: [],
    fetchCalls: [],
    reloadCalls: 0,
    deletedCaches: [],
  };

  const activeRegistrations = new Set();
  function createMockReg(overrides = {}) {
    const regListeners = new Map();
    const reg = {
      scope: overrides.scope || 'https://xprobe.example/',
      waiting: overrides.waiting || null,
      installing: overrides.installing || null,
      addEventListener(type, fn) {
        if (!regListeners.has(type)) regListeners.set(type, []);
        regListeners.get(type).push(fn);
      },
      async update() {
        events.swUpdateCalls += 1;
        return reg;
      },
      async unregister() {
        events.swUnregisterCalls.push(reg.scope);
        activeRegistrations.delete(reg);
        return true;
      },
    };
    activeRegistrations.add(reg);
    return reg;
  }

  for (const stale of staleRegistrations) {
    createMockReg(stale);
  }

  const swListeners = new Map();
  const navigatorMock = {
    serviceWorker: {
      controller: {},
      addEventListener(type, fn) {
        if (!swListeners.has(type)) swListeners.set(type, []);
        swListeners.get(type).push(fn);
      },
      async register(scriptUrl, opts) {
        events.swRegisterCalls.push({ scriptUrl, opts });
        return createMockReg({ scope: 'https://xprobe.example/' });
      },
      async getRegistration() {
        return Array.from(activeRegistrations)[0] || undefined;
      },
      async getRegistrations() {
        return Array.from(activeRegistrations);
      },
    },
  };

  const docListeners = new Map();
  const documentMock = {
    visibilityState: 'visible',
    addEventListener(type, fn) {
      if (!docListeners.has(type)) docListeners.set(type, []);
      docListeners.get(type).push(fn);
    },
    dispatchEvent(type) {
      for (const fn of docListeners.get(type) || []) fn();
    },
  };

  const winListeners = new Map();
  const intervalCallbacks = [];
  const locationMock = {
    href: 'https://xprobe.example/',
    protocol: 'https:',
    hostname: 'xprobe.example',
    search: '',
    reload() {
      events.reloadCalls += 1;
    },
  };

  const cachesMock = {
    async keys() { return Array.from(cacheSet); },
    async delete(k) {
      events.deletedCaches.push(k);
      return cacheSet.delete(k);
    },
  };

  const windowMock = {
    __STANDALONE_PWA__: true,
    __SCH_PCB_DESKTOP_APP__: false,
    __APP_VERSION__: currentVersion,
    __APP_BUILD__: currentBuild,
    caches: cachesMock,
    navigator: navigatorMock,
    matchMedia: () => ({ matches: false }),
    addEventListener(type, fn) {
      if (!winListeners.has(type)) winListeners.set(type, []);
      winListeners.get(type).push(fn);
    },
    dispatchEvent(type) {
      for (const fn of winListeners.get(type) || []) fn();
    },
  };

  let currentNow = 1_700_000_000_000;
  const DateMock = class extends Date {
    static now() { return currentNow; }
  };

  const fetchMock = async (url, init = {}) => {
    const urlStr = String(url);
    events.fetchCalls.push({ url: urlStr, init });
    if (urlStr.includes('version.json')) {
      if (!remoteVersionResponse || !remoteVersionResponse.ok) {
        return { ok: false, status: 500, async json() { return {}; } };
      }
      return {
        ok: true,
        status: 200,
        async json() {
          return {
            version: remoteVersionResponse.version,
            build: remoteVersionResponse.build,
          };
        },
      };
    }
    if (urlStr.includes('index.html')) {
      return { ok: indexHtmlOk, status: indexHtmlOk ? 200 : 500 };
    }
    return { ok: true, status: 200 };
  };

  const pwaUpdateCode = extractSlice(
    viewerUiSource,
    "  const AUTO_UPDATE_KEY = 'sch_odb_viewer_auto_update_v1';",
    "  window.addEventListener('beforeinstallprompt',"
  );
  const clearDataCode = extractSlice(
    viewerUiSource,
    '  if (clearDataBtn) {',
    '  // One-time legacy cleanup for removed FOLDER_KEY'
  );

  const script = `
    const isHostedPwa = true;
    function syncSegGroupRovingTabindex() {}
    function initAccessibleSegGroup() {}
    function applyTheme() {}
    function applyShortcutMode() {}
    function updateSchDatasetNotice() {}
    function setDropzoneReady() {}
    function syncViewModeAvailability() {}
    function renderSearchResults() {}
    let stagedFiles = null;
    let stagedCompanionLibs = [];
    async function clearAllAppLocalData() {
      localStorage.clear();
      sessionStorage.clear();
    }
    ${pwaUpdateCode}
    ${clearDataCode}
    globalThis.__TEST_EXPORTS__ = {
      getState: () => ({
        autoUpdateChecksEnabled,
        swRegistration,
        waitingWorker,
        detectedRemoteVersion,
        dismissedVersionKey,
      }),
      seedPendingUpdate: (waiting) => {
        waitingWorker = waiting || { postMessage() {} };
        detectedRemoteVersion = { version: '99.0.0', build: 'remote-build' };
        presentUpdateProposition();
      },
      setRemoteVersionResponse: (resp) => { globalThis.__SET_REMOTE__(resp); },
    };
  `;

  let dynamicRemote = remoteVersionResponse;
  const sandbox = {
    globalThis: null,
    window: windowMock,
    document: documentMock,
    navigator: navigatorMock,
    location: locationMock,
    localStorage,
    sessionStorage,
    caches: cachesMock,
    URL,
    Date: DateMock,
    Set,
    Array,
    Promise,
    String,
    Math,
    parseInt,
    console,
    setTimeout: (fn) => {
      // Do not auto-fire reload fallback timers during synchronous unit tests
      return { fn };
    },
    clearTimeout: () => {},
    setInterval: (fn, ms) => {
      intervalCallbacks.push({ fn, ms });
      return intervalCallbacks.length;
    },
    fetch: async (url, init) => {
      const urlStr = String(url);
      events.fetchCalls.push({ url: urlStr, init });
      if (urlStr.includes('version.json')) {
        if (!dynamicRemote || !dynamicRemote.ok) {
          return { ok: false, status: 500, async json() { return {}; } };
        }
        return {
          ok: true,
          status: 200,
          async json() {
            return { version: dynamicRemote.version, build: dynamicRemote.build };
          },
        };
      }
      if (urlStr.includes('index.html')) {
        return { ok: indexHtmlOk, status: indexHtmlOk ? 200 : 500 };
      }
      return { ok: true, status: 200 };
    },
    __SET_REMOTE__: (resp) => { dynamicRemote = resp; },
    ...elements,
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(script, sandbox, { filename: 'viewer_ui_pwa_harness.js' });

  async function flushMicrotasks(rounds = 8) {
    for (let i = 0; i < rounds; i++) {
      await Promise.resolve();
    }
  }

  return {
    elements,
    events,
    localStorage,
    sessionStorage,
    cacheSet,
    activeRegistrations,
    documentMock,
    windowMock,
    intervalCallbacks,
    advanceTime(ms) { currentNow += ms; },
    exports: sandbox.__TEST_EXPORTS__,
    flushMicrotasks,
  };
}

test('Opting out via autoUpdateOffBtn unregisters Service Workers, hides update UI, and stops background polling', async () => {
  const h = createHarness();
  await h.flushMicrotasks();

  assert.equal(h.events.swRegisterCalls.length, 1, 'Expected initial SW registration when auto-update is On');
  assert.equal(h.activeRegistrations.size, 1);

  // Seed an active update banner and toast
  h.exports.seedPendingUpdate({ postMessage() {} });
  assert.equal(h.elements.updateCard.hidden, false);
  assert.equal(h.elements.updateToast.hidden, false);
  assert.equal(h.elements.settingsBtn.classList.contains('has-update'), true);

  // Click Off
  const fetchesBeforeOff = h.events.fetchCalls.length;
  const swUpdatesBeforeOff = h.events.swUpdateCalls;
  await h.elements.autoUpdateOffBtn.click();
  await h.flushMicrotasks();

  assert.equal(h.localStorage.getItem('sch_odb_viewer_auto_update_v1'), 'off');
  assert.equal(h.activeRegistrations.size, 0, 'Expected active Service Worker to be unregistered');
  assert.ok(h.events.swUnregisterCalls.length >= 1, 'Expected unregister() to be called');

  const state = h.exports.getState();
  assert.equal(state.autoUpdateChecksEnabled, false);
  assert.equal(state.swRegistration, null);
  assert.equal(state.waitingWorker, null);
  assert.equal(state.detectedRemoteVersion, null);
  assert.equal(state.dismissedVersionKey, '');

  assert.equal(h.elements.updateCard.hidden, true);
  assert.equal(h.elements.updateToast.hidden, true);
  assert.equal(h.elements.settingsBtn.classList.contains('has-update'), false);

  // Simulate tab focus, reconnect, and 15-minute interval ticks
  h.advanceTime(20 * 60 * 1000);
  h.documentMock.dispatchEvent('visibilitychange');
  h.windowMock.dispatchEvent('online');
  for (const iv of h.intervalCallbacks) iv.fn();
  await h.flushMicrotasks();

  assert.equal(h.events.fetchCalls.length, fetchesBeforeOff, 'Expected zero ./version.json fetches after opt-out');
  assert.equal(h.events.swUpdateCalls, swUpdatesBeforeOff, 'Expected zero swRegistration.update() calls after opt-out');
  assert.equal(h.events.swRegisterCalls.length, 1, 'Expected no new SW registration after opt-out');
});

test('Opted-out startup never registers or attaches Service Workers and unregisters stale registrations silently', async () => {
  const h = createHarness({
    initialLocalStorage: { sch_odb_viewer_auto_update_v1: 'off' },
    staleRegistrations: [{ scope: 'https://xprobe.example/', waiting: { postMessage() {} } }],
  });
  await h.flushMicrotasks();

  assert.equal(h.events.swRegisterCalls.length, 0, 'Expected zero SW registrations on opted-out startup');
  assert.equal(h.events.fetchCalls.length, 0, 'Expected zero ./version.json fetches on opted-out startup');
  assert.equal(h.events.swUpdateCalls, 0, 'Expected zero swRegistration.update() calls on opted-out startup');
  assert.equal(h.activeRegistrations.size, 0, 'Expected stale SW registration to be unregistered');
  assert.equal(h.elements.updateCard.hidden, true);
  assert.equal(h.elements.updateToast.hidden, true);
  assert.equal(h.elements.settingsBtn.classList.contains('has-update'), false);

  // Trigger focus, reconnect, and 15-minute interval
  h.advanceTime(20 * 60 * 1000);
  h.documentMock.dispatchEvent('visibilitychange');
  h.windowMock.dispatchEvent('online');
  for (const iv of h.intervalCallbacks) iv.fn();
  await h.flushMicrotasks();

  assert.equal(h.events.fetchCalls.length, 0, 'Expected zero fetches across lifecycle events while opted out');
  assert.equal(h.events.swRegisterCalls.length, 0, 'Expected zero SW registrations across lifecycle events while opted out');
});

test('Manual Check now and Install while opted out fetch ./version.json and ./index.html without registering a Service Worker', async () => {
  const h = createHarness({
    initialLocalStorage: { sch_odb_viewer_auto_update_v1: 'off' },
    remoteVersionResponse: { ok: true, version: '2.0.0', build: 'build-new' },
  });
  await h.flushMicrotasks();

  await h.elements.checkUpdateBtn.click();
  await h.flushMicrotasks();

  assert.equal(h.events.swRegisterCalls.length, 0, 'Manual check while opted out must not register SW');
  assert.equal(h.activeRegistrations.size, 0, 'Zero Service Workers should be registered');
  assert.equal(h.events.fetchCalls.length, 1);
  assert.match(h.events.fetchCalls[0].url, /version\.json/);
  assert.equal(h.elements.updateCard.hidden, false);
  assert.equal(h.elements.updateCheckStatus.textContent, 'Update available. Install it above.');

  // Install discovered update while opted out
  await h.elements.modalUpdateBtn.click();
  await h.flushMicrotasks();

  const indexFetch = h.events.fetchCalls.find((c) => c.url.includes('index.html'));
  assert.ok(indexFetch, 'Expected applyAppUpdate() to fetch ./index.html');
  assert.equal(indexFetch.init?.cache, 'no-store');
  assert.equal(h.cacheSet.size, 0, 'Expected app caches to be cleared');
  assert.equal(h.events.reloadCalls, 1, 'Expected location.reload() to be called');
  assert.equal(h.events.swRegisterCalls.length, 0, 'Must not register SW during opted-out update install');
  assert.equal(h.localStorage.getItem('sch_odb_viewer_auto_update_v1'), 'off');
});

test('Re-enabling Automatic update checks via autoUpdateOnBtn re-registers ./sw.js', async () => {
  const h = createHarness({
    initialLocalStorage: { sch_odb_viewer_auto_update_v1: 'off' },
  });
  await h.flushMicrotasks();
  assert.equal(h.events.swRegisterCalls.length, 0);

  await h.elements.autoUpdateOnBtn.click();
  await h.flushMicrotasks();

  assert.equal(h.localStorage.getItem('sch_odb_viewer_auto_update_v1'), 'on');
  assert.equal(h.events.swRegisterCalls.length, 1);
  assert.equal(h.events.swRegisterCalls[0].scriptUrl, './sw.js');
  assert.equal(h.activeRegistrations.size, 1);
});

test('clearDataBtn clears storage, caches, SWs, and update UI without writing localStorage or resuming polling', async () => {
  const h = createHarness({
    initialLocalStorage: {
      sch_odb_viewer_theme_v1: 'dark',
      sch_odb_viewer_auto_update_v1: 'on',
    },
    initialSessionStorage: { temp_viewport: '1' },
    initialCaches: ['xprobe-v1.16.0-shell', 'xprobe-vendor-123'],
  });
  await h.flushMicrotasks();

  // Seed active update UI
  h.exports.seedPendingUpdate({ postMessage() {} });
  assert.equal(h.elements.updateCard.hidden, false);
  assert.equal(h.elements.updateToast.hidden, false);
  assert.equal(h.elements.settingsBtn.classList.contains('has-update'), true);

  const fetchesBeforeClear = h.events.fetchCalls.length;
  const swUpdatesBeforeClear = h.events.swUpdateCalls;

  await h.elements.clearDataBtn.click();
  await h.flushMicrotasks();

  assert.equal(h.localStorage.length, 0, 'localStorage must remain completely empty after Clear Local Data');
  assert.equal(h.sessionStorage.length, 0, 'sessionStorage must be empty after Clear Local Data');
  assert.equal(h.cacheSet.size, 0, 'Cache Storage must be empty after Clear Local Data');
  assert.equal(h.activeRegistrations.size, 0, 'Service Workers must be unregistered after Clear Local Data');

  const state = h.exports.getState();
  assert.equal(state.autoUpdateChecksEnabled, false, 'Automatic polling must remain paused in memory');
  assert.equal(state.swRegistration, null);
  assert.equal(state.waitingWorker, null);
  assert.equal(state.detectedRemoteVersion, null);
  assert.equal(state.dismissedVersionKey, '');

  assert.equal(h.elements.updateCard.hidden, true);
  assert.equal(h.elements.updateToast.hidden, true);
  assert.equal(h.elements.settingsBtn.classList.contains('has-update'), false);

  // Stay on tab and trigger focus, reconnect, and 15-minute interval
  h.advanceTime(20 * 60 * 1000);
  h.documentMock.dispatchEvent('visibilitychange');
  h.windowMock.dispatchEvent('online');
  for (const iv of h.intervalCallbacks) iv.fn();
  await h.flushMicrotasks();

  assert.equal(h.events.fetchCalls.length, fetchesBeforeClear, 'Expected zero ./version.json fetches after Clear Local Data');
  assert.equal(h.events.swUpdateCalls, swUpdatesBeforeClear, 'Expected zero swRegistration.update() calls after Clear Local Data');
  assert.equal(h.localStorage.length, 0, 'localStorage must still be empty after lifecycle events');
});

test('README.md, Terms of Use Section 2, Settings copy, and viewer_builder.py align with APP_SHELL_ASSETS and VENDOR_CACHE_NAME', () => {
  // 1. Verify APP_SHELL_ASSETS in source/viewer_builder.py omits lazy vendor/howto files
  const shellMatch = viewerBuilderSource.match(/const APP_SHELL_ASSETS = \[([\s\S]*?)\];/);
  assert.ok(shellMatch, 'Expected APP_SHELL_ASSETS in source/viewer_builder.py');
  const shellList = shellMatch[1];
  for (const lazyAsset of ['pdf.min.mjs', 'pdf.worker.min.mjs', 'opencv.js', 'ar_engine.js', 'native_cad.js', 'howto/']) {
    assert.equal(shellList.includes(lazyAsset), false, `APP_SHELL_ASSETS must not precache lazy asset ${lazyAsset}`);
  }
  assert.match(viewerBuilderSource, /const VENDOR_CACHE_NAME = 'xprobe-vendor-__VENDOR_CACHE_VERSION__';/);

  // 2. Verify _headers preserves no-cache/no-store on /sw.js and /version.json
  assert.match(
    viewerBuilderSource,
    /\/sw\.js\s+Cache-Control:\s*no-cache, no-store, must-revalidate/
  );
  assert.match(
    viewerBuilderSource,
    /\/version\.json\s+Cache-Control:\s*no-cache, no-store, must-revalidate/
  );

  // 3. Verify README.md accurately distinguishes core app shell vs lazy vendor/howto caching and opt-out tradeoff
  assert.equal(
    readmeSource.includes('The Service Worker caches all runtime files'),
    false,
    'README.md must not claim all runtime files are cached on first load'
  );
  for (const phrase of ['precaches the core app shell', 'pdf.js', 'opencv.js', 'ar_engine.js', 'vendor/native_cad.js', './howto/mode-*.webp', 'cached lazily', 'pauses PWA offline caching']) {
    assert.ok(readmeSource.includes(phrase), `README.md should include disclosure phrase: ${phrase}`);
  }

  // 4. Verify Settings copy under Automatic update checks discloses SW unregistration and offline caching pause
  const settingsNoteMatch = viewerUiSource.match(/id="gem-auto-update-note">([\s\S]*?)<\/div>/);
  assert.ok(settingsNoteMatch, 'Expected #gem-auto-update-note in Settings');
  const settingsNote = settingsNoteMatch[1];
  assert.match(settingsNote, /unregisters the Service Worker/i);
  assert.match(settingsNote, /\.\/sw\.js/);
  assert.match(settingsNote, /\.\/version\.json/);
  assert.match(settingsNote, /pauses PWA offline caching/i);

  // 5. Verify Terms of Use Section 2 discloses precached core shell, lazy vendor/howto caching, and opt-out SW unregistration
  const termsSection2 = extractSlice(
    viewerUiSource,
    '<h3>2. Local Processing, Storage, and Privacy</h3>',
    '<h3>3. Cookies</h3>'
  );
  for (const phrase of [
    'precaches the core app shell',
    'lazily caches',
    'pdf.js',
    'opencv.js',
    'ar_engine.js',
    'vendor/native_cad.js',
    './howto/mode-*.webp',
    'unregisters the Service Worker',
    'pauses PWA offline caching',
  ]) {
    assert.ok(termsSection2.includes(phrase), `Terms of Use Section 2 should include: ${phrase}`);
  }
});
