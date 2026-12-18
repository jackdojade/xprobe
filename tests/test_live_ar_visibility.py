"""Tests for Live AR camera teardown when the browser tab becomes hidden."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / "source"
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402


class LiveArVisibilityLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = viewer_builder.render_standalone_viewer_html(None, pwa=False)

    def test_hidden_visibilitychange_listener_stops_live_ar_and_updates_footer(self) -> None:
        pattern = re.compile(
            r"window\.addEventListener\('pagehide',\s*\(\)\s*=>\s*\{\s*stopLiveAr\(\);\s*\}\);\s*"
            r"document\.addEventListener\('visibilitychange',\s*\(\)\s*=>\s*\{\s*"
            r"if\s*\(document\.visibilityState\s*===\s*'hidden'\s*&&\s*\(arState\.running\s*\|\|\s*arState\.stream\)\)\s*\{\s*"
            r"stopLiveAr\(\);\s*"
            r"if\s*\(arFooterStatus\)\s*\{\s*"
            r"arFooterStatus\.textContent\s*=\s*AR_PAUSED_HIDDEN_STATUS;\s*"
            r"\}\s*\}\s*\}\);",
            re.DOTALL,
        )
        self.assertRegex(
            self.html,
            pattern,
            "Expected hidden-state visibilitychange listener beside pagehide to stop Live AR and update footer status",
        )

    def test_start_live_ar_guards_post_await_hidden_visibility(self) -> None:
        start_idx = self.html.index("async function startLiveAr()")
        end_idx = self.html.index("function arProcessFrame()", start_idx)
        start_live_ar_body = self.html[start_idx:end_idx]

        hidden_guard_matches = re.findall(
            r"if\s*\(!arState\.mounted\s*\|\|\s*document\.visibilityState\s*===\s*'hidden'",
            start_live_ar_body,
        )
        self.assertGreaterEqual(
            len(hidden_guard_matches),
            2,
            f"Expected post-await hidden-state guards after getUserMedia and arEnsureCv, found {len(hidden_guard_matches)}",
        )
        self.assertIn("AR_PAUSED_HIDDEN_STATUS", start_live_ar_body)

    def test_no_auto_restart_on_visible(self) -> None:
        # Ensure no visibilitychange listener calls startLiveAr().
        listeners = re.findall(
            r"document\.addEventListener\('visibilitychange',\s*\(\)\s*=>\s*\{.*?\}\);",
            self.html,
            re.DOTALL,
        )
        self.assertGreaterEqual(len(listeners), 3)
        for listener in listeners:
            self.assertNotIn(
                "startLiveAr(",
                listener,
                "visibilitychange listener must not auto-restart Live AR when tab becomes visible",
            )


if __name__ == "__main__":
    unittest.main()
