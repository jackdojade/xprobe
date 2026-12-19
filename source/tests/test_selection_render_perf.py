"""Automated browser tests for selection render deduplication and unmounted panel guards."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


def _build_synthetic_dataset(num_nets: int = 500, num_comps: int = 500) -> dict:
    """Build a synthetic schematic + PCB dataset with 500 nets and 500 components."""
    nets = ["$NONE$"] + [f"NET_{i:03d}" for i in range(num_nets)]
    components = []
    bom = {}
    edif_nets = {}
    hotspots = []
    comp_pages = {}
    net_pages = {}
    pads_top = []
    lines_top = []

    for i in range(num_comps):
        ref = f"U{i + 1}"
        col = i % 25
        row = i // 25
        x = 5.0 + col * 4.5
        y = 5.0 + row * 3.5
        net_idx = (i % num_nets) + 1
        net_name = nets[net_idx]
        side = "top" if (i % 2 == 0) else "bottom"
        pkg = "0402" if (i % 3 == 0) else "QFN-16"

        components.append(
            {
                "refdes": ref,
                "side": side,
                "pkg": pkg,
                "x": x,
                "y": y,
                "rot": 0,
                "bbox": [x - 1.0, y - 0.8, x + 1.0, y + 0.8],
                "nets": [net_name, "NET_000"],
                "pins": [
                    {"pin": "1", "net": net_name, "x": x - 0.5, "y": y},
                    {"pin": "2", "net": "NET_000", "x": x + 0.5, "y": y},
                ],
            }
        )
        bom[ref] = {
            "refdes": ref,
            "value": f"VAL_{i}",
            "pkg": pkg,
            "desc": f"Synthetic component {ref}",
            "edif_pins": [
                {"pin": "1", "port": "P1", "net": net_name},
                {"pin": "2", "port": "GND", "net": "NET_000"},
            ],
        }
        edif_nets.setdefault(net_name, []).append({"ref": ref, "pin": "1"})
        comp_pages[ref] = [1]
        net_pages[net_name] = [1]
        hotspots.append({"k": "c", "id": ref, "x": x * 2, "y": y * 2, "w": 20, "h": 14})
        pads_top.append([x - 0.5, y, 0, 0.8, 0.8, 0, net_idx, 0])
        if i > 0:
            lines_top.append([x - 0.5, y, x + 0.5, y, 0.2, net_idx])

    return {
        "design_id": "synthetic_500x500",
        "schematic": {
            "source": "synthetic.pdf",
            "pages": [
                {
                    "page": 1,
                    "title": "Main Sheet",
                    "w": 800,
                    "h": 600,
                    "hotspots": hotspots,
                    "wires": [],
                    "pins": [],
                }
            ],
            "comp_pages": comp_pages,
            "net_pages": net_pages,
            "pin_pages": {},
        },
        "pcb": {
            "bbox": [0, 0, 125, 80],
            "top_copper": "F.Cu",
            "bot_copper": "B.Cu",
            "nets": nets,
            "components": components,
            "layers": [
                {
                    "name": "F.Cu",
                    "group": "copper",
                    "side": "top",
                    "color": "#e05555",
                    "pads": pads_top,
                    "lines": lines_top,
                    "arcs": [],
                    "polys": [],
                },
                {
                    "name": "B.Cu",
                    "group": "copper",
                    "side": "bot",
                    "color": "#4c8be6",
                    "pads": [],
                    "lines": [],
                    "arcs": [],
                    "polys": [],
                },
                {
                    "name": "Edge.Cuts",
                    "group": "outline",
                    "side": "both",
                    "color": "#d8c456",
                    "pads": [],
                    "lines": [
                        [0, 0, 125, 0, 0.15, 0],
                        [125, 0, 125, 80, 0.15, 0],
                        [125, 80, 0, 80, 0.15, 0],
                        [0, 80, 0, 0, 0.15, 0],
                    ],
                    "arcs": [],
                    "polys": [],
                },
            ],
        },
        "bom": bom,
        "edif_nets": edif_nets,
    }


@unittest.skipIf(sync_playwright is None, "playwright is not installed")
class SelectionRenderPerfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._dataset = _build_synthetic_dataset(500, 500)
        cls._tmpdir = tempfile.TemporaryDirectory(prefix="xprobe_sel_test_")
        cls._html_path = Path(cls._tmpdir.name) / "index.html"
        cls._html_path.write_text(
            viewer_builder.render_standalone_viewer_html(cls._dataset, pwa=False),
            encoding="utf-8",
        )

        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-gpu-sandbox"],
        )

    @classmethod
    def tearDownClass(cls) -> None:
        if hasattr(cls, "_browser") and cls._browser:
            cls._browser.close()
        if hasattr(cls, "_pw") and cls._pw:
            cls._pw.stop()
        if hasattr(cls, "_tmpdir") and cls._tmpdir:
            cls._tmpdir.cleanup()

    def test_deduplicated_selection_renders_and_unmounted_panel_guards(self) -> None:
        page = self._browser.new_page(viewport={"width": 1440, "height": 900})
        page_errors: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        try:
            page.goto(self._html_path.as_uri(), wait_until="domcontentloaded")
            page.wait_for_function("() => Boolean(window.__CP_API__ && window.__CP_API__.loadDataset)")
            page.evaluate(
                """() => {
                    window.__CP_API__.loadDataset(window.__CROSSPROBE_DATA__);
                    for (const id of ['gem-view-split', 'gem-view-sch', 'gem-view-pcb', 'gem-view-3d', 'gem-view-ar']) {
                        const btn = document.getElementById(id);
                        if (btn) btn.disabled = false;
                    }
                }"""
            )
            page.wait_for_function(
                "() => document.querySelectorAll('#cp-kc-nets-list [data-net-name]').length === 500"
            )

            # Confirm 3D and AR are unmounted in the pool initially
            pool_state = page.evaluate(
                """() => ({
                    v3dInPool: Boolean(document.querySelector('#cp-view-pool #cp-view-3d')),
                    arInPool: Boolean(document.querySelector('#cp-view-pool #cp-view-ar')),
                    kcNetRows: document.querySelectorAll('#cp-kc-nets-list [data-net-name]').length,
                    arNetRows: document.querySelectorAll('#cp-ar-nets-list [data-net-name]').length,
                    v3dCompRows: document.querySelectorAll('#cp-3d-comp-list [data-3d-ref]').length,
                    v3dNetRows: document.querySelectorAll('#cp-3d-nets-list [data-3d-net]').length,
                    arCompRows: document.querySelectorAll('#cp-ar-comp-list [data-ar-ref]').length,
                })"""
            )
            self.assertTrue(pool_state["v3dInPool"], "3D view should start unmounted in #cp-view-pool")
            self.assertTrue(pool_state["arInPool"], "AR view should start unmounted in #cp-view-pool")
            self.assertEqual(pool_state["kcNetRows"], 500)
            self.assertEqual(pool_state["arNetRows"], 0, "Hidden AR nets list must not be built while unmounted")
            self.assertEqual(pool_state["v3dCompRows"], 0, "Hidden 3D comp list must not be built while unmounted")
            self.assertEqual(pool_state["v3dNetRows"], 0, "Hidden 3D nets list must not be built while unmounted")
            self.assertEqual(pool_state["arCompRows"], 0, "Hidden AR comp list must not be built while unmounted")

            # Install MutationObserver counters across all relevant panels
            page.evaluate(
                """() => {
                    const targets = {
                        schProps: document.getElementById('cp-sch-props'),
                        pcbProps: document.getElementById('cp-pcb-props'),
                        arProps: document.getElementById('cp-ar-props'),
                        kcNets: document.getElementById('cp-kc-nets-list'),
                        arNets: document.getElementById('cp-ar-nets-list'),
                        v3dProps: document.getElementById('cp-3d-props'),
                        v3dComp: document.getElementById('cp-3d-comp-list'),
                        v3dNets: document.getElementById('cp-3d-nets-list'),
                        arComp: document.getElementById('cp-ar-comp-list'),
                    };
                    window.__MUT_COUNTS__ = {};
                    window.__MUT_OBS__ = {};
                    const drain = () => {
                        for (const [key, obs] of Object.entries(window.__MUT_OBS__)) {
                            const recs = obs.takeRecords();
                            for (const rec of recs) {
                                if (rec.type === 'childList') {
                                    window.__MUT_COUNTS__[key] += 1;
                                }
                            }
                        }
                    };
                    window.__RESET_MUT__ = () => {
                        drain();
                        for (const k of Object.keys(targets)) window.__MUT_COUNTS__[k] = 0;
                    };
                    window.__GET_MUT__ = () => {
                        drain();
                        return Object.assign({}, window.__MUT_COUNTS__);
                    };
                    for (const [key, el] of Object.entries(targets)) {
                        if (!el) continue;
                        window.__MUT_COUNTS__[key] = 0;
                        const obs = new MutationObserver((records) => {
                            for (const rec of records) {
                                if (rec.type === 'childList') {
                                    window.__MUT_COUNTS__[key] += 1;
                                }
                            }
                        });
                        obs.observe(el, { childList: true, subtree: false });
                        window.__MUT_OBS__[key] = obs;
                    }
                }"""
            )

            # 1. Time selectEntity('comp', 'U10') and verify single property render + zero hidden rebuilds
            comp_res = page.evaluate(
                """() => {
                    window.__RESET_MUT__();
                    const t0 = performance.now();
                    window.__CP_API__.selectEntity('comp', 'U10');
                    const dtMs = performance.now() - t0;
                    return { dtMs, counts: window.__GET_MUT__() };
                }"""
            )
            self.assertEqual(
                comp_res["counts"]["schProps"],
                1,
                f"Expected renderSchProperties to rewrite #cp-sch-props once, got {comp_res['counts']}",
            )
            self.assertEqual(comp_res["counts"]["pcbProps"], 1)
            self.assertEqual(comp_res["counts"]["arProps"], 0, "Unmounted AR props must not be rewritten")
            self.assertEqual(comp_res["counts"]["kcNets"], 0, "kcNetsList must toggle .active instead of rebuilding")
            self.assertEqual(comp_res["counts"]["arNets"], 0)
            self.assertEqual(comp_res["counts"]["v3dProps"], 0)
            self.assertEqual(comp_res["counts"]["v3dComp"], 0)
            self.assertEqual(comp_res["counts"]["v3dNets"], 0)
            self.assertEqual(comp_res["counts"]["arComp"], 0)

            # 2. Time selectEntity('net', 'NET_042') and verify active-class toggle on kcNetsList
            net_res = page.evaluate(
                """() => {
                    window.__RESET_MUT__();
                    const t0 = performance.now();
                    window.__CP_API__.selectEntity('net', 'NET_042');
                    const dtMs = performance.now() - t0;
                    const activeRow = document.querySelector('#cp-kc-nets-list [data-net-name="NET_042"]');
                    return {
                        dtMs,
                        counts: window.__GET_MUT__(),
                        rowActive: Boolean(activeRow && activeRow.classList.contains('active')),
                        activeCount: document.querySelectorAll('#cp-kc-nets-list .cp-kc-layer-row.active').length,
                    };
                }"""
            )
            self.assertEqual(net_res["counts"]["schProps"], 1)
            self.assertEqual(net_res["counts"]["pcbProps"], 1)
            self.assertEqual(net_res["counts"]["kcNets"], 0)
            self.assertEqual(net_res["counts"]["arProps"], 0)
            self.assertEqual(net_res["counts"]["v3dProps"], 0)
            self.assertEqual(net_res["counts"]["v3dComp"], 0)
            self.assertEqual(net_res["counts"]["v3dNets"], 0)
            self.assertEqual(net_res["counts"]["arComp"], 0)
            self.assertTrue(net_res["rowActive"])
            self.assertEqual(net_res["activeCount"], 1)

            # 3. Time clearSelection() via selectEntity(null, null)
            clear_res = page.evaluate(
                """() => {
                    window.__RESET_MUT__();
                    const t0 = performance.now();
                    window.__CP_API__.selectEntity(null, null);
                    const dtMs = performance.now() - t0;
                    return {
                        dtMs,
                        counts: window.__GET_MUT__(),
                        activeCount: document.querySelectorAll('#cp-kc-nets-list .cp-kc-layer-row.active').length,
                    };
                }"""
            )
            self.assertEqual(clear_res["counts"]["schProps"], 1)
            self.assertEqual(clear_res["counts"]["pcbProps"], 1)
            self.assertEqual(clear_res["counts"]["kcNets"], 0)
            self.assertEqual(clear_res["counts"]["arProps"], 0)
            self.assertEqual(clear_res["counts"]["v3dProps"], 0)
            self.assertEqual(clear_res["counts"]["v3dComp"], 0)
            self.assertEqual(clear_res["counts"]["v3dNets"], 0)
            self.assertEqual(clear_res["counts"]["arComp"], 0)
            self.assertEqual(clear_res["activeCount"], 0)

            # 4. Verify delegated click, Shift+click multi-select, and eye toggle on kcNetsList
            page.evaluate("() => window.__CP_API__.setPcbTab('nets')")
            page.evaluate("() => window.__RESET_MUT__()")
            page.locator('#cp-kc-nets-list [data-net-name="NET_010"]').click()
            page.locator('#cp-kc-nets-list [data-net-name="NET_011"]').click(modifiers=["Shift"])
            multi_res = page.evaluate(
                """() => ({
                    sel: window.__CP_API__.getSelection().map(s => s.id),
                    kcNetsMuts: window.__GET_MUT__().kcNets,
                    activeCount: document.querySelectorAll('#cp-kc-nets-list .cp-kc-layer-row.active').length,
                })"""
            )
            self.assertEqual(multi_res["sel"], ["NET_010", "NET_011"])
            self.assertEqual(multi_res["kcNetsMuts"], 0)
            self.assertEqual(multi_res["activeCount"], 2)

            # Eye toggle must still perform a full rebuild and mark the eye off
            page.locator('#cp-kc-nets-list [data-net-name="NET_010"] .cp-kc-eye').click()
            eye_off = page.evaluate(
                """() => Boolean(document.querySelector('#cp-kc-nets-list [data-net-name="NET_010"] .cp-kc-eye.off'))"""
            )
            self.assertTrue(eye_off, "Eye button click via delegated listener should hide net and add .off")

            # 5. Select U25 while 3D is unmounted, then mount 3D and verify flush + subsequent .active toggling
            page.evaluate("() => window.__CP_API__.selectEntity('comp', 'U25')")
            page.locator("#gem-view-3d").click()
            page.wait_for_function(
                "() => document.querySelectorAll('#cp-3d-comp-list [data-3d-ref]').length === 500"
            )
            v3d_flush = page.evaluate(
                """() => ({
                    compActive: Boolean(document.querySelector('#cp-3d-comp-list [data-3d-ref="U25"].active')),
                    propsText: document.getElementById('cp-3d-props')?.textContent || '',
                    netRows: document.querySelectorAll('#cp-3d-nets-list [data-3d-net]').length,
                })"""
            )
            self.assertTrue(v3d_flush["compActive"], "Mounting 3D must flush active component highlight")
            self.assertIn("U25", v3d_flush["propsText"], "Mounting 3D must flush 3D properties")
            self.assertEqual(v3d_flush["netRows"], 500)

            # While 3D is mounted, selecting a net must toggle .active without rebuilding 3D lists
            v3d_mounted_sel = page.evaluate(
                """() => {
                    window.__RESET_MUT__();
                    window.__CP_API__.selectEntity('net', 'NET_050');
                    return {
                        counts: window.__GET_MUT__(),
                        netActive: Boolean(document.querySelector('#cp-3d-nets-list [data-3d-net="NET_050"].active')),
                    };
                }"""
            )
            self.assertEqual(v3d_mounted_sel["counts"]["v3dComp"], 0)
            self.assertEqual(v3d_mounted_sel["counts"]["v3dNets"], 0)
            self.assertTrue(v3d_mounted_sel["netActive"])

            # 6. Switch back to split view, select U77 while AR is unmounted, then mount AR and verify flush
            page.locator("#gem-view-split").click()
            page.evaluate("() => window.__RESET_MUT__()")
            page.evaluate("() => window.__CP_API__.selectEntity('comp', 'U77')")
            ar_unmounted_muts = page.evaluate("() => window.__GET_MUT__().arProps")
            self.assertEqual(ar_unmounted_muts, 0)

            page.locator("#gem-view-ar").click()
            page.wait_for_function(
                "() => document.querySelectorAll('#cp-ar-comp-list [data-ar-ref]').length === 500"
            )
            ar_flush = page.evaluate(
                """() => ({
                    propsText: document.getElementById('cp-ar-props')?.textContent || '',
                    compActive: Boolean(document.querySelector('#cp-ar-comp-list [data-ar-ref="U77"].active')),
                    netRows: document.querySelectorAll('#cp-ar-nets-list [data-net-name]').length,
                })"""
            )
            self.assertIn("U77", ar_flush["propsText"], "Mounting AR must flush arProps")
            self.assertTrue(ar_flush["compActive"], "Mounting AR must flush arCompList")
            self.assertEqual(ar_flush["netRows"], 500, "Mounting AR must flush arNetsList")

            # While AR is mounted, selecting a net must still run renderSchProperties ONCE and not rebuild AR lists
            ar_mounted_sel = page.evaluate(
                """() => {
                    window.__RESET_MUT__();
                    window.__CP_API__.selectEntity('net', 'NET_099');
                    return {
                        counts: window.__GET_MUT__(),
                        netActive: Boolean(document.querySelector('#cp-ar-nets-list [data-net-name="NET_099"].active')),
                    };
                }"""
            )
            self.assertEqual(
                ar_mounted_sel["counts"]["schProps"],
                1,
                "renderSchProperties must run only once even when AR is mounted",
            )
            self.assertEqual(ar_mounted_sel["counts"]["arProps"], 1)
            self.assertEqual(ar_mounted_sel["counts"]["arComp"], 0)
            self.assertEqual(ar_mounted_sel["counts"]["arNets"], 0)
            self.assertTrue(ar_mounted_sel["netActive"])

            # 7. Verify 3D re-mount flushes selectionUiDirty even after pendingInit is already false
            page.evaluate("() => window.__CP_API__.selectEntity('comp', 'U88')")
            page.locator("#gem-view-3d").click()
            remount_3d = page.evaluate(
                """() => ({
                    compActive: Boolean(document.querySelector('#cp-3d-comp-list [data-3d-ref="U88"].active')),
                    propsText: document.getElementById('cp-3d-props')?.textContent || '',
                })"""
            )
            self.assertTrue(remount_3d["compActive"], "Re-mounting 3D must flush v3d.selectionUiDirty")
            self.assertIn("U88", remount_3d["propsText"], "Re-mounting 3D must flush 3D properties")

            # 8. Switch back to split view, verify chip removal toggles .active without rebuilding kcNetsList,
            #    and verify net filter input still performs a full list rebuild.
            page.locator("#gem-view-split").click()
            page.evaluate("() => window.__CP_API__.selectEntity('net', 'NET_020')")
            page.evaluate("() => window.__CP_API__.selectEntity('net', 'NET_021', { multi: true })")
            page.evaluate("() => window.__RESET_MUT__()")
            page.locator('#cp-sch-props [data-rm-id="NET_021"]').click()
            chip_rm_res = page.evaluate(
                """() => ({
                    kcNetsMuts: window.__GET_MUT__().kcNets,
                    sel: window.__CP_API__.getSelection().map(s => s.id),
                    n20Active: Boolean(document.querySelector('#cp-kc-nets-list [data-net-name="NET_020"].active')),
                    n21Active: Boolean(document.querySelector('#cp-kc-nets-list [data-net-name="NET_021"].active')),
                })"""
            )
            self.assertEqual(chip_rm_res["kcNetsMuts"], 0, "Chip removal must toggle .active instead of rebuilding")
            self.assertEqual(chip_rm_res["sel"], ["NET_020"])
            self.assertTrue(chip_rm_res["n20Active"])
            self.assertFalse(chip_rm_res["n21Active"])

            page.evaluate("() => window.__CP_API__.setPcbTab('nets')")
            page.locator("#cp-net-filter").fill("NET_020")
            filtered_count = page.evaluate(
                "() => document.querySelectorAll('#cp-kc-nets-list [data-net-name]').length"
            )
            self.assertEqual(filtered_count, 1, "Filtering nets must still perform a full list rebuild")

            self.assertEqual(page_errors, [], f"Unexpected browser page errors: {page_errors}")
            print(
                f"\n[perf 500x500] selectEntity(comp): {comp_res['dtMs']:.2f}ms, "
                f"selectEntity(net): {net_res['dtMs']:.2f}ms, "
                f"clearSelection: {clear_res['dtMs']:.2f}ms"
            )
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
