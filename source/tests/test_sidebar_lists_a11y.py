import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parents[1]
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from viewer_builder import render_standalone_viewer_html


class SidebarListsAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = render_standalone_viewer_html(None, pwa=False)

    def test_all_eight_sidebar_list_containers_have_semantic_list_role_and_name(self):
        expected_containers = [
            ('cp-sch-hierarchy', 'aria-labelledby="cp-sch-hier-toggle"'),
            ('cp-kc-layers-list', 'aria-label="PCB layers"'),
            ('cp-kc-nets-list', 'aria-label="PCB nets"'),
            ('cp-3d-layers-list', 'aria-label="3D PCB layers"'),
            ('cp-3d-comp-list', 'aria-label="3D components"'),
            ('cp-3d-nets-list', 'aria-label="3D nets"'),
            ('cp-ar-comp-list', 'aria-label="Live AR components"'),
            ('cp-ar-nets-list', 'aria-label="Live AR nets"'),
        ]
        for list_id, name_attr in expected_containers:
            pattern = rf'<div[^>]*id="{re.escape(list_id)}"[^>]*>'
            m = re.search(pattern, self.html)
            self.assertIsNotNone(m, f"Container #{list_id} not found")
            tag = m.group(0)
            self.assertIn('role="list"', tag, f"Container #{list_id} missing role='list'")
            self.assertIn(name_attr, tag, f"Container #{list_id} missing {name_attr}")

    def test_sidebar_empty_states_have_listitem_role(self):
        for expected in (
            'kcLayersList.innerHTML = \'<div class="cp-empty-state" role="listitem" style="padding:10px;font-size:11.5px;">No PCB file loaded.</div>\';',
            'view3dLayersList.innerHTML = \'<div class="cp-empty-state" role="listitem" style="padding:10px;font-size:11.5px;">No PCB file loaded.</div>\';',
            'view3dNetsList.innerHTML = \'<div class="cp-empty-state" role="listitem" style="padding:8px;font-size:11px;">No PCB nets loaded.</div>\';',
            'listEl.innerHTML = \'<div class="cp-empty-state" role="listitem" style="padding:8px;font-size:11px;">No named or mapped components loaded.</div>\';',
        ):
            self.assertIn(expected, self.html)

    def test_shared_sidebar_list_helper_functions_exist(self):
        for fn in (
            'function captureSidebarListFocus(',
            'function syncSidebarListRovingTabindex(',
            'function restoreSidebarListFocus(',
            'function createSidebarListRow(',
            'function bindSidebarListKeyboardNav(',
        ):
            self.assertIn(fn, self.html, f"Missing shared helper {fn}")

    def test_all_six_builders_use_shared_helper_and_select_on_focus_policy(self):
        # Pages and PCB/3D layers require Shift+Arrow (or Enter/click) to switch
        self.assertIn('bindSidebarListKeyboardNav(schHierarchy, { selectOnFocus: false })', self.html)
        self.assertIn('bindSidebarListKeyboardNav(kcLayersList, { selectOnFocus: false })', self.html)
        self.assertIn('bindSidebarListKeyboardNav(view3dLayersList, { selectOnFocus: false })', self.html)
        # Parts and nets switch directly on plain ArrowUp/ArrowDown (no Shift)
        self.assertIn('bindSidebarListKeyboardNav(listEl, { selectOnFocus: true })', self.html)
        self.assertIn('bindSidebarListKeyboardNav(view3dNetsList, { selectOnFocus: true })', self.html)

        # Shared row factory is called across all 6 builders
        self.assertGreaterEqual(
            self.html.count('createSidebarListRow({'),
            6,
            "All six sidebar list builders should create rows via createSidebarListRow",
        )

    def test_swatch_and_eye_keep_original_leading_placement(self):
        self.assertIn('leadingControls: [arrow, swLab, eye],', self.html)
        self.assertIn('const leadingControls = [sw];', self.html)
        self.assertNotIn('trailingControls: [swLab, eye]', self.html)
        self.assertNotIn('trailingControls.push(eye)', self.html)

    def test_aria_states_and_focus_visible_rules_present(self):
        self.assertIn("ariaState: 'current-page'", self.html)
        self.assertIn("ariaState: 'current-true'", self.html)
        self.assertIn("ariaState: 'pressed'", self.html)
        self.assertIn(".cp-sb-row-btn:focus-visible", self.html)
        self.assertIn(".cp-kc-eye:focus-visible", self.html)
        self.assertIn(".cp-kc-swatch-pick:has(input:focus-visible)", self.html)
        self.assertIn("outline: 2px solid var(--focus-ring);", self.html)

    def test_document_keydown_guards_sidebar_lists_and_preserves_shift_arrow_and_space(self):
        self.assertIn("const inSidebarList = Boolean(", self.html)
        self.assertIn(
            "if (inSidebarList && !e.shiftKey && [' ', 'Enter', 'Home', 'End', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key))",
            self.html,
        )
        self.assertIn(
            "if (e.shiftKey && ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key))",
            self.html,
        )
        self.assertIn("if (!e.shiftKey && eye)", self.html)


if __name__ == '__main__':
    unittest.main()
