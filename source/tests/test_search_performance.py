"""Regression tests for global search index caching, input debouncing, and bounded ArrowUp navigation."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


def _extract_search_js(html: str) -> str:
    start_marker = "// ── GLOBAL SEARCH ACROSS NETS, REFDES, MPN, VALUES"
    start_idx = html.index(start_marker)
    end_idx = html.index("})();", start_idx)
    return html[start_idx:end_idx]


class GlobalSearchPerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)
        cls.search_js = _extract_search_js(cls.html)

    def _run_node_harness(self, test_body_js: str) -> dict:
        if not shutil.which("node"):
            self.skipTest("node is not installed in PATH")
        driver = f"""
const vm = require('node:vm');
const searchCode = {json.dumps(self.search_js)};

function createSearchEnv(initialData) {{
  let currentData = initialData;
  let selection = [];
  let selectedCalls = [];
  let closeCalls = 0;
  let querySelectorAllCalls = 0;
  let nextTimerId = 1;
  const timers = new Map();

  const listeners = {{
    input: [],
    keydown: [],
    clearClick: [],
    resultsClick: [],
    resultsScroll: [],
  }};

  const inputAttrs = new Map();
  const clearClasses = new Set();
  const modalClasses = new Set(['open']);
  const elementsById = new Map();
  const renderedRows = [];

  function parseRenderedRows(htmlChunk) {{
    const re = /id="(gem-search-opt-(\\d+))" class="gem-search-item([^"]*)" data-sr-idx="(\\d+)" role="option" aria-selected="(true|false)"/g;
    let m;
    while ((m = re.exec(htmlChunk)) !== null) {{
      const id = m[1];
      const idx = Number(m[2]);
      const clsSet = new Set(('gem-search-item' + m[3]).trim().split(/\\s+/));
      const elAttrs = new Map([['aria-selected', m[5]]]);
      const el = {{
        id,
        dataset: {{ srIdx: String(idx) }},
        scrolledIntoView: 0,
        classList: {{
          add(c) {{ clsSet.add(c); }},
          remove(c) {{ clsSet.delete(c); }},
          contains(c) {{ return clsSet.has(c); }},
          toggle(c, force) {{
            if (force === undefined) {{
              if (clsSet.has(c)) {{ clsSet.delete(c); return false; }}
              clsSet.add(c); return true;
            }}
            if (force) clsSet.add(c); else clsSet.delete(c);
            return !!force;
          }},
        }},
        setAttribute(k, v) {{ elAttrs.set(k, String(v)); }},
        getAttribute(k) {{ return elAttrs.get(k) ?? null; }},
        scrollIntoView() {{ this.scrolledIntoView++; }},
      }};
      elementsById.set(id, el);
      renderedRows.push(el);
    }}
  }}

  const searchInput = {{
    value: '',
    focused: 0,
    addEventListener(ev, fn) {{
      if (listeners[ev]) listeners[ev].push(fn);
    }},
    setAttribute(k, v) {{ inputAttrs.set(k, String(v)); }},
    getAttribute(k) {{ return inputAttrs.get(k) ?? null; }},
    removeAttribute(k) {{ inputAttrs.delete(k); }},
    focus() {{ this.focused++; }},
  }};

  const searchClear = {{
    classList: {{
      toggle(c, force) {{
        if (force) clearClasses.add(c); else clearClasses.delete(c);
        return !!force;
      }},
      contains(c) {{ return clearClasses.has(c); }},
    }},
    addEventListener(ev, fn) {{
      if (ev === 'click') listeners.clearClick.push(fn);
    }},
  }};

  const searchResults = {{
    hidden: false,
    scrollTop: 0,
    clientHeight: 400,
    scrollHeight: 1000,
    _innerHTML: '',
    get innerHTML() {{ return this._innerHTML; }},
    set innerHTML(v) {{
      this._innerHTML = String(v);
      elementsById.clear();
      renderedRows.length = 0;
      if (this._innerHTML) parseRenderedRows(this._innerHTML);
    }},
    insertAdjacentHTML(_pos, html) {{
      this._innerHTML += html;
      parseRenderedRows(html);
    }},
    querySelectorAll(sel) {{
      querySelectorAllCalls++;
      return renderedRows.slice();
    }},
    addEventListener(ev, fn) {{
      if (ev === 'click') listeners.resultsClick.push(fn);
      if (ev === 'scroll') listeners.resultsScroll.push(fn);
    }},
  }};

  const searchModal = {{
    classList: {{
      contains(c) {{ return modalClasses.has(c); }},
      add(c) {{ modalClasses.add(c); }},
      remove(c) {{ modalClasses.delete(c); }},
    }},
  }};
  const searchSectionLbl = {{ textContent: '', hidden: false }};
  const searchStatus = {{ textContent: '' }};

  const sandbox = {{
    window: {{
      __CP_API__: {{
        getData: () => currentData,
        getSelection: () => selection,
        selectEntity: (type, id, opts) => selectedCalls.push({{ type, id, opts }}),
        getCapabilities: () => ({{ hasSch: true, hasPcb: true }}),
        focusSelectionOnPcb: () => {{}},
        focusSelectionOnSch: () => {{}},
      }},
    }},
    document: {{
      getElementById: (id) => elementsById.get(id) || null,
    }},
    searchInput,
    searchClear,
    searchResults,
    searchModal,
    searchSectionLbl,
    searchStatus,
    esc: (s) => String(s ?? ''),
    closeSearch: () => {{ closeCalls++; }},
    setTimeout: (fn, ms) => {{
      const id = nextTimerId++;
      timers.set(id, {{ fn, ms }});
      return id;
    }},
    clearTimeout: (id) => {{
      timers.delete(id);
    }},
    console,
  }};

  vm.createContext(sandbox);
  vm.runInContext(
    searchCode + `
;this.__test = {{
  getSearchIndex,
  buildSearchItems,
  scoreMatch,
  renderSearchResults,
  cancelPendingSearchRender,
  flushPendingSearchRender,
  getState: () => ({{
    activeResultIdx,
    currentMatches,
    renderedMatchCount,
    searchDebounceTimer,
    cachedSearchDataRef,
    cachedSearchIndex,
    SEARCH_INPUT_DEBOUNCE_MS,
    SEARCH_RENDER_CHUNK,
  }}),
}};`,
    sandbox
  );

  return {{
    api: sandbox.__test,
    searchInput,
    searchClear,
    searchResults,
    searchSectionLbl,
    searchStatus,
    elementsById,
    renderedRows,
    timers,
    selectedCalls,
    getCloseCalls: () => closeCalls,
    getQuerySelectorAllCalls: () => querySelectorAllCalls,
    resetQuerySelectorAllCalls: () => {{ querySelectorAllCalls = 0; }},
    setData: (d) => {{ currentData = d; }},
    setSelection: (s) => {{ selection = s; }},
    fireInput: (val) => {{
      searchInput.value = val;
      for (const fn of listeners.input) fn({{ target: searchInput }});
    }},
    fireClear: () => {{
      for (const fn of listeners.clearClick) fn({{}});
    }},
    fireKeydown: (key) => {{
      let prevented = false;
      const ev = {{ key, preventDefault() {{ prevented = true; }} }};
      for (const fn of listeners.keydown) fn(ev);
      return prevented;
    }},
    runTimers: () => {{
      const entries = Array.from(timers.entries());
      timers.clear();
      for (const [, t] of entries) t.fn();
    }},
  }};
}}

const result = (() => {{
{test_body_js}
}})();
process.stdout.write(JSON.stringify(result));
"""
        proc = subprocess.run(
            ["node", "-e", driver],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            self.fail(f"Node harness failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        return json.loads(proc.stdout)

    def test_open_and_close_search_cancel_pending_debounce(self) -> None:
        open_idx = self.html.index("function openSearch(opts = {})")
        close_idx = self.html.index("function closeSearch(opts = {})", open_idx)
        end_idx = self.html.index("if (searchBtn)", close_idx)
        open_body = self.html[open_idx:close_idx]
        close_body = self.html[close_idx:end_idx]

        self.assertIn("cancelPendingSearchRender();", open_body)
        self.assertLess(open_body.index("cancelPendingSearchRender();"), open_body.index("renderSearchResults();"))
        self.assertIn("cancelPendingSearchRender();", close_body)

    def test_cache_invalidation_on_dataset_load_and_clear(self) -> None:
        res = self._run_node_harness(
            """
const ds1 = {
  pcb: { components: [{ refdes: 'R1', part: 'RES' }], nets: ['VCC', '$NONE$'] },
  bom: { R1: { mpn: 'M1', value: '10k' } },
  edif_nets: { VCC: ['R1.1'] },
  schematic: { comp_pages: {}, net_pages: {} },
};
const ds2 = {
  pcb: { components: [{ refdes: 'C1', part: 'CAP' }, { refdes: 'C2', part: 'CAP' }], nets: ['GND'] },
  bom: {},
  edif_nets: {},
  schematic: { comp_pages: {}, net_pages: {} },
};

const env = createSearchEnv(ds1);
const idx1a = env.api.getSearchIndex();
const idx1b = env.api.getSearchIndex();
const sameRefOnHit = idx1a === idx1b && idx1a.items === idx1b.items;

env.setData(ds2);
const idx2 = env.api.getSearchIndex();
const rebuiltOnNewDataset = idx2 !== idx1a && idx2.compCnt === 2 && idx2.netCnt === 1;

env.setData(null);
const idxNull = env.api.getSearchIndex();
const clearedOnNull = idxNull.items.length === 0 && idxNull.compCnt === 0 && idxNull.netCnt === 0 && env.api.getState().cachedSearchDataRef === null;

return { sameRefOnHit, rebuiltOnNewDataset, clearedOnNull };
"""
        )
        self.assertTrue(res["sameRefOnHit"])
        self.assertTrue(res["rebuiltOnNewDataset"])
        self.assertTrue(res["clearedOnNull"])

    def test_match_scores_field_priority_and_sort_order_identical_to_locale_compare(self) -> None:
        res = self._run_node_harness(
            """
const ds = {
  pcb: {
    components: [
      { refdes: 'U10', part: 'CLK_GEN' },
      { refdes: 'R2', part: 'RES_10K' },
      { refdes: 'R10', part: 'RES_10K' },
      { refdes: 'CLK', part: 'OSC_CLK' },
      { refdes: 'C1', part: 'CAP_100N' },
    ],
    nets: ['CLK', 'CLK_OUT', 'R10_NET', '$NONE$'],
  },
  bom: {
    U10: { mpn: 'CLK_MPN', value: '3.3V' },
    R2: { mpn: 'RES_MPN', value: '10k' },
    R10: { mpn: 'R10_MPN', value: '10k' },
    CLK: { mpn: 'OSC_MPN', value: '25MHz' },
    C1: { mpn: 'CAP_100N', value: '100nF' },
  },
  edif_nets: { CLK: ['U10.1', 'CLK.2'] },
  schematic: { comp_pages: { J1: [1] }, net_pages: { SYNC_CLK: [1] } },
};

function referenceScore(item, q) {
  if (item.type === 'net') {
    const nl = item.net.toLowerCase();
    if (nl === q) return { score: 1, field: 'Net' };
    if (nl.startsWith(q)) return { score: 4, field: 'Net' };
    if (nl.includes(q)) return { score: 8, field: 'Net' };
    return null;
  }
  const checks = [
    ['RefDes', item.refdes, 0],
    ['MPN', item.mpn, 2],
    ['Part', item.part, 2],
    ['Value', item.value, 3],
  ];
  let best = null;
  for (const [label, raw, base] of checks) {
    if (!raw) continue;
    const low = String(raw).toLowerCase();
    let s = null;
    if (low === q) s = base;
    else if (low.startsWith(q)) s = base + 4;
    else if (low.includes(q)) s = base + 8;
    if (s !== null && (!best || s < best.score)) best = { score: s, field: label };
  }
  return best;
}

const env = createSearchEnv(ds);
env.searchInput.value = '';
env.api.renderSearchResults();
const emptyHeader = env.searchSectionLbl.textContent;
const emptyOrder = env.api.getState().currentMatches.map(m => `${m.type}:${m.id}`);

const allItems = env.api.buildSearchItems();
const queries = ['clk', 'r10', '10k', 'cap_100n', 'mpn', 'j1', 'nomatch'];
const mismatches = [];

for (const rawQ of queries) {
  const q = rawQ.trim().toLowerCase();
  env.searchInput.value = rawQ;
  env.api.renderSearchResults();
  const actual = env.api.getState().currentMatches.map(m => `${m.type}:${m.id}:${m.score}:${m.field}`);

  const expectedHits = [];
  for (const it of allItems) {
    const m = referenceScore(it, q);
    if (m) expectedHits.push({ ...it, score: m.score, field: m.field });
  }
  expectedHits.sort((a, b) => (a.score - b.score) || a.id.localeCompare(b.id));
  const expected = expectedHits.map(m => `${m.type}:${m.id}:${m.score}:${m.field}`);

  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    mismatches.push({ q: rawQ, actual, expected });
  }
}

return { emptyHeader, emptyOrder, mismatches };
"""
        )
        self.assertEqual(res["emptyHeader"], "All items (6 components, 4 nets)")
        self.assertEqual(
            res["emptyOrder"],
            ["comp:U10", "comp:R2", "comp:R10", "comp:CLK", "comp:C1", "comp:J1", "net:CLK", "net:CLK_OUT", "net:R10_NET", "net:SYNC_CLK"],
        )
        self.assertEqual(res["mismatches"], [])

    def test_debounce_clear_cancel_and_enter_flush(self) -> None:
        res = self._run_node_harness(
            """
const ds = {
  pcb: {
    components: [
      { refdes: 'R1', part: 'RES' },
      { refdes: 'C1', part: 'CAP' },
    ],
    nets: ['VCC'],
  },
  bom: {},
  edif_nets: {},
  schematic: { comp_pages: {}, net_pages: {} },
};

const env = createSearchEnv(ds);
env.api.renderSearchResults();
const debounceMs = env.api.getState().SEARCH_INPUT_DEBOUNCE_MS;

// Typing updates clear button immediately, does not render synchronously
env.fireInput('C1');
const clearVisibleImmediately = env.searchClear.classList.contains('visible');
const timerPendingAfterInput = env.timers.size === 1;
const matchesBeforeDebounce = env.api.getState().currentMatches.length;

// Clicking clear cancels pending timer and renders all items immediately
env.fireClear();
const timerCancelledOnClear = env.timers.size === 0;
const clearHiddenAfterClear = !env.searchClear.classList.contains('visible');
const matchesAfterClear = env.api.getState().currentMatches.length;

// Transition to 0-match query via timer
env.fireInput('ZZZZZ');
env.runTimers();
const zeroMatches = env.api.getState().currentMatches.length === 0;

// Type matching query and press Enter immediately (before debounce fires)
env.fireInput('C1');
const enterPrevented = env.fireKeydown('Enter');
const timerClearedAfterEnter = env.timers.size === 0;
const selectedOnEnter = env.selectedCalls.slice();
const closedOnEnter = env.getCloseCalls();

// Type non-matching query after a match and press Enter immediately (must NOT select stale match)
env.fireInput('R1');
env.runTimers();
env.fireInput('NO_SUCH_ITEM');
env.fireKeydown('Enter');
const selectedAfterNoMatchEnter = env.selectedCalls.length;

return {
  debounceMs,
  clearVisibleImmediately,
  timerPendingAfterInput,
  matchesBeforeDebounce,
  timerCancelledOnClear,
  clearHiddenAfterClear,
  matchesAfterClear,
  zeroMatches,
  enterPrevented,
  timerClearedAfterEnter,
  selectedOnEnter,
  closedOnEnter,
  selectedAfterNoMatchEnter,
};
"""
        )
        self.assertGreaterEqual(res["debounceMs"], 100)
        self.assertLessEqual(res["debounceMs"], 150)
        self.assertTrue(res["clearVisibleImmediately"])
        self.assertTrue(res["timerPendingAfterInput"])
        self.assertEqual(res["matchesBeforeDebounce"], 3)
        self.assertTrue(res["timerCancelledOnClear"])
        self.assertTrue(res["clearHiddenAfterClear"])
        self.assertEqual(res["matchesAfterClear"], 3)
        self.assertTrue(res["zeroMatches"])
        self.assertTrue(res["enterPrevented"])
        self.assertTrue(res["timerClearedAfterEnter"])
        self.assertEqual(len(res["selectedOnEnter"]), 1)
        self.assertEqual(res["selectedOnEnter"][0]["id"], "C1")
        self.assertEqual(res["closedOnEnter"], 1)
        self.assertEqual(res["selectedAfterNoMatchEnter"], 1)

    def test_arrow_up_bounded_dom_and_o1_active_row_updates(self) -> None:
        res = self._run_node_harness(
            """
// 1. Large dataset (> 150 items) -> ArrowUp from top clamps at 0 without rendering extra chunks
const largeComps = [];
for (let i = 1; i <= 400; i++) largeComps.push({ refdes: `R${i}`, part: 'RES' });
const largeDs = { pcb: { components: largeComps, nets: [] }, bom: {}, edif_nets: {}, schematic: { comp_pages: {}, net_pages: {} } };

const envLarge = createSearchEnv(largeDs);
envLarge.searchInput.value = 'R';
envLarge.api.renderSearchResults();
const initialRendered = envLarge.api.getState().renderedMatchCount;
const initialDomRows = envLarge.renderedRows.length;

envLarge.resetQuerySelectorAllCalls();
envLarge.fireKeydown('ArrowUp');
const afterUpIdxLarge = envLarge.api.getState().activeResultIdx;
const afterUpRendered = envLarge.api.getState().renderedMatchCount;
const afterUpDomRows = envLarge.renderedRows.length;

// ArrowDown -> 0 to 1, then ArrowUp -> 1 to 0, zero querySelectorAll calls
envLarge.fireKeydown('ArrowDown');
const afterDownIdx = envLarge.api.getState().activeResultIdx;
const opt0AfterDown = envLarge.elementsById.get('gem-search-opt-0').classList.contains('active');
const opt1AfterDown = envLarge.elementsById.get('gem-search-opt-1').classList.contains('active');
const activeDescAfterDown = envLarge.searchInput.getAttribute('aria-activedescendant');

envLarge.fireKeydown('ArrowUp');
const afterBackUpIdx = envLarge.api.getState().activeResultIdx;
const opt0AfterBackUp = envLarge.elementsById.get('gem-search-opt-0').classList.contains('active');
const opt1AfterBackUp = envLarge.elementsById.get('gem-search-opt-1').classList.contains('active');
const qsaCallsDuringArrows = envLarge.getQuerySelectorAllCalls();

// 2. Small dataset (<= 150 items, all rendered) -> ArrowUp from 0 wraps to last item
const smallComps = [];
for (let i = 1; i <= 40; i++) smallComps.push({ refdes: `C${i}`, part: 'CAP' });
const smallDs = { pcb: { components: smallComps, nets: [] }, bom: {}, edif_nets: {}, schematic: { comp_pages: {}, net_pages: {} } };

const envSmall = createSearchEnv(smallDs);
envSmall.searchInput.value = 'C';
envSmall.api.renderSearchResults();
envSmall.resetQuerySelectorAllCalls();
envSmall.fireKeydown('ArrowUp');
const smallWrapIdx = envSmall.api.getState().activeResultIdx;
const smallOpt0Active = envSmall.elementsById.get('gem-search-opt-0').classList.contains('active');
const smallLastActive = envSmall.elementsById.get('gem-search-opt-39').classList.contains('active');
const smallActiveDesc = envSmall.searchInput.getAttribute('aria-activedescendant');
const smallQsaCalls = envSmall.getQuerySelectorAllCalls();

return {
  initialRendered,
  initialDomRows,
  afterUpIdxLarge,
  afterUpRendered,
  afterUpDomRows,
  afterDownIdx,
  opt0AfterDown,
  opt1AfterDown,
  activeDescAfterDown,
  afterBackUpIdx,
  opt0AfterBackUp,
  opt1AfterBackUp,
  qsaCallsDuringArrows,
  smallWrapIdx,
  smallOpt0Active,
  smallLastActive,
  smallActiveDesc,
  smallQsaCalls,
};
"""
        )
        self.assertEqual(res["initialRendered"], 150)
        self.assertEqual(res["initialDomRows"], 150)
        self.assertEqual(res["afterUpIdxLarge"], 0)
        self.assertEqual(res["afterUpRendered"], 150)
        self.assertEqual(res["afterUpDomRows"], 150)
        self.assertEqual(res["afterDownIdx"], 1)
        self.assertFalse(res["opt0AfterDown"])
        self.assertTrue(res["opt1AfterDown"])
        self.assertEqual(res["activeDescAfterDown"], "gem-search-opt-1")
        self.assertEqual(res["afterBackUpIdx"], 0)
        self.assertTrue(res["opt0AfterBackUp"])
        self.assertFalse(res["opt1AfterBackUp"])
        self.assertEqual(res["qsaCallsDuringArrows"], 0)
        self.assertEqual(res["smallWrapIdx"], 39)
        self.assertFalse(res["smallOpt0Active"])
        self.assertTrue(res["smallLastActive"])
        self.assertEqual(res["smallActiveDesc"], "gem-search-opt-39")
        self.assertEqual(res["smallQsaCalls"], 0)

    def test_arrow_nav_clears_preselected_active_rows_without_qsa(self) -> None:
        res = self._run_node_harness(
            """
const ds = {
  pcb: {
    components: [
      { refdes: 'R1', part: 'RES' },
      { refdes: 'R2', part: 'RES' },
      { refdes: 'R3', part: 'RES' },
    ],
    nets: [],
  },
  bom: {},
  edif_nets: {},
  schematic: { comp_pages: {}, net_pages: {} },
};

const env = createSearchEnv(ds);
env.setSelection([{ type: 'comp', id: 'R3' }]);
env.api.renderSearchResults();
const beforeEmpty = env.renderedRows.filter(r => r.getAttribute('aria-selected') === 'true').map(r => r.id);
env.resetQuerySelectorAllCalls();
env.fireKeydown('ArrowDown');
const afterEmptyDown = env.renderedRows.filter(r => r.getAttribute('aria-selected') === 'true').map(r => r.id);
const afterEmptyDownClasses = env.renderedRows.filter(r => r.classList.contains('active')).map(r => r.id);
const qsaEmpty = env.getQuerySelectorAllCalls();

// Also verify non-empty query where pre-selected R3 is not at index 0
env.searchInput.value = 'R';
env.api.renderSearchResults();
env.resetQuerySelectorAllCalls();
env.fireKeydown('ArrowDown');
const afterQueryDown = env.renderedRows.filter(r => r.getAttribute('aria-selected') === 'true').map(r => r.id);
const afterQueryDownClasses = env.renderedRows.filter(r => r.classList.contains('active')).map(r => r.id);
const qsaQuery = env.getQuerySelectorAllCalls();

return {
  beforeEmpty,
  afterEmptyDown,
  afterEmptyDownClasses,
  qsaEmpty,
  afterQueryDown,
  afterQueryDownClasses,
  qsaQuery,
};
"""
        )
        self.assertEqual(res["beforeEmpty"], ["gem-search-opt-2"])
        self.assertEqual(res["afterEmptyDown"], ["gem-search-opt-0"])
        self.assertEqual(res["afterEmptyDownClasses"], ["gem-search-opt-0"])
        self.assertEqual(res["qsaEmpty"], 0)
        self.assertEqual(res["afterQueryDown"], ["gem-search-opt-1"])
        self.assertEqual(res["afterQueryDownClasses"], ["gem-search-opt-1"])
        self.assertEqual(res["qsaQuery"], 0)

    def test_arrow_keys_flush_pending_debounce_before_navigation(self) -> None:
        res = self._run_node_harness(
            """
const ds = {
  pcb: {
    components: [
      { refdes: 'R1', part: 'RES' },
      { refdes: 'R2', part: 'RES' },
      { refdes: 'R3', part: 'RES' },
    ],
    nets: [],
  },
  bom: {},
  edif_nets: {},
  schematic: { comp_pages: {}, net_pages: {} },
};

const env = createSearchEnv(ds);
env.api.renderSearchResults();

// Single-match query + immediate ArrowDown stays on R2 and clears debounce timer
env.fireInput('R2');
env.fireKeydown('ArrowDown');
const r2Timers = env.timers.size;
const r2Matches = env.api.getState().currentMatches.map(m => m.id);
const r2Active = env.api.getState().activeResultIdx;

// Multi-match query + immediate ArrowDown moves to index 1 (R2) immediately
env.fireInput('R');
env.fireKeydown('ArrowDown');
const rTimers = env.timers.size;
const rMatches = env.api.getState().currentMatches.map(m => m.id);
const rActive = env.api.getState().activeResultIdx;

// No-match query + immediate ArrowUp flushes to empty without stale navigation
env.fireInput('ZZZ');
env.fireKeydown('ArrowUp');
const zTimers = env.timers.size;
const zMatches = env.api.getState().currentMatches.length;
const zActive = env.api.getState().activeResultIdx;

return { r2Timers, r2Matches, r2Active, rTimers, rMatches, rActive, zTimers, zMatches, zActive };
"""
        )
        self.assertEqual(res["r2Timers"], 0)
        self.assertEqual(res["r2Matches"], ["R2"])
        self.assertEqual(res["r2Active"], 0)
        self.assertEqual(res["rTimers"], 0)
        self.assertEqual(res["rMatches"], ["R1", "R2", "R3"])
        self.assertEqual(res["rActive"], 1)
        self.assertEqual(res["zTimers"], 0)
        self.assertEqual(res["zMatches"], 0)
        self.assertEqual(res["zActive"], -1)


if __name__ == "__main__":
    unittest.main()
