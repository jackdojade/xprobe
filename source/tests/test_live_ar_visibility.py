"""Tests for Live AR camera teardown when the browser tab becomes hidden."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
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

    def test_abort_helper_checks_mounted_hidden_and_stream(self) -> None:
        helper_pattern = re.compile(
            r"function arAbortIfHiddenOrUnmounted\(\)\s*\{.*?"
            r"const hidden = document\.visibilityState === 'hidden';.*?"
            r"if\s*\(!arState\.mounted \|\| hidden \|\| !arState\.stream\).*?"
            r"if\s*\(arState\.stream \|\| arState\.running\)\s*stopLiveAr\(\);.*?"
            r"if\s*\(hidden && arFooterStatus\).*?"
            r"arFooterStatus\.textContent = AR_PAUSED_HIDDEN_STATUS;.*?"
            r"return true;.*?\}\s*return false;\s*\}",
            re.DOTALL,
        )
        self.assertRegex(self.html, helper_pattern)

    def test_start_live_ar_guards_post_await_status_cb_and_cv_catch(self) -> None:
        start_idx = self.html.index("async function startLiveAr()")
        end_idx = self.html.index("function arProcessFrame()", start_idx)
        body = self.html[start_idx:end_idx]

        guard_calls = body.count("if (arAbortIfHiddenOrUnmounted()) return;")
        self.assertEqual(
            guard_calls,
            4,
            f"Expected 4 arAbortIfHiddenOrUnmounted() guards (post-getUserMedia, CV catch, post-CV, post-play), found {guard_calls}",
        )
        self.assertRegex(
            body,
            re.compile(
                r"catch\s*\(err\)\s*\{\s*if\s*\(arAbortIfHiddenOrUnmounted\(\)\)\s*return;.*?'Engine Error'",
                re.DOTALL,
            ),
            "Expected arEnsureCv catch block to bail out before setting Engine Error when hidden/stopped/unmounted",
        )
        self.assertRegex(
            body,
            re.compile(
                r"await arEnsureCv\(\(msg\)\s*=>\s*\{\s*"
                r"if\s*\(arFooterStatus\s*&&\s*arState\.stream\s*&&\s*document\.visibilityState\s*!==\s*'hidden'\)",
                re.DOTALL,
            ),
            "Expected arEnsureCv progress callback to guard on active stream and non-hidden visibility",
        )

    def test_no_visibilitychange_listener_auto_restarts_live_ar(self) -> None:
        listeners = re.findall(
            r"document\.addEventListener\('visibilitychange',\s*\(\)\s*=>\s*\{.*?\}\);",
            self.html,
            re.DOTALL,
        )
        self.assertGreaterEqual(len(listeners), 1, "Expected at least one visibilitychange listener")
        for listener in listeners:
            self.assertNotIn(
                "startLiveAr(",
                listener,
                "visibilitychange listener must not auto-restart Live AR when tab becomes visible",
            )


if __name__ == "__main__":
    unittest.main()
