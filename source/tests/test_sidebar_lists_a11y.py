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
        # Pages and PCB/3D layers use selectOnFocus: true
        self.assertIn('bindSidebarListKeyboardNav(schHierarchy, { selectOnFocus: true })', self.html)
        self.assertIn('bindSidebarListKeyboardNav(kcLayersList, { selectOnFocus: true })', self.html)
        self.assertIn('bindSidebarListKeyboardNav(view3dLayersList, { selectOnFocus: true })', self.html)
        # Nets and components use selectOnFocus: false
        self.assertIn('bindSidebarListKeyboardNav(listEl, { selectOnFocus: false })', self.html)
        self.assertIn('bindSidebarListKeyboardNav(view3dNetsList, { selectOnFocus: false })', self.html)

        # Shared row factory is called across all 6 builders
        self.assertGreaterEqual(
            self.html.count('createSidebarListRow({'),
            6,
            "All six sidebar list builders should create rows via createSidebarListRow",
        )

    def test_aria_states_and_focus_visible_rules_present(self):
        self.assertIn("ariaState: 'current-page'", self.html)
        self.assertIn("ariaState: 'current-true'", self.html)
        self.assertIn("ariaState: 'pressed'", self.html)
        self.assertIn(".cp-sb-row-btn:focus-visible", self.html)
        self.assertIn(".cp-kc-eye:focus-visible", self.html)
        self.assertIn(".cp-kc-swatch-pick:has(input:focus-visible)", self.html)
        self.assertIn("outline: 2px solid var(--focus-ring);", self.html)

    def test_document_keydown_guards_sidebar_lists(self):
        self.assertIn("const inSidebarList = Boolean(", self.html)
        self.assertIn(
            "if (inSidebarList && [' ', 'Enter', 'Home', 'End', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key))",
            self.html,
        )


if __name__ == '__main__':
    unittest.main()
