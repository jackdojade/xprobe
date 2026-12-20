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

    def test_start_live_ar_uses_session_token_and_stops_stale_stream_tracks(self) -> None:
        self.assertRegex(
            self.html,
            re.compile(r"const arState = \{[^}]*sessionToken:\s*0,", re.DOTALL),
            "Expected arState to initialize sessionToken: 0",
        )

        start_idx = self.html.index("async function startLiveAr()")
        end_idx = self.html.index("function arProcessFrame()", start_idx)
        body = self.html[start_idx:end_idx]

        self.assertIn("const sessionToken = ++arState.sessionToken;", body)
        self.assertRegex(
            body,
            re.compile(
                r"stream\s*=\s*await streamPromise;.*?"
                r"if\s*\(sessionToken !== arState\.sessionToken\)\s*\{\s*"
                r"if\s*\(stream\)\s*\{\s*"
                r"try\s*\{\s*stream\.getTracks\(\)\.forEach\(t => t\.stop\(\)\);\s*\}\s*catch\s*\(_\)\s*\{\}\s*"
                r"\}\s*return;\s*\}\s*"
                r"arState\.stream = stream;",
                re.DOTALL,
            ),
            "Expected startLiveAr to stop stale MediaStream tracks and return before assigning arState.stream",
        )
        # Ensure token is checked in streamPromise catch, after permissions.query, in arEnsureCv callback/catch/post-await, and after arVideo.play
        self.assertGreaterEqual(
            body.count("if (sessionToken !== arState.sessionToken) return;"),
            6,
            "Expected sessionToken checks after every await in startLiveAr",
        )
        # Stale stream check must occur before arSetSavedCameraId
        self.assertLess(
            body.index("stream.getTracks().forEach(t => t.stop())"),
            body.index("arSetSavedCameraId(activeId)"),
        )

    def test_refresh_camera_list_checks_session_token_and_skips_implicit_fallback_save(self) -> None:
        start_idx = self.html.index("async function refreshCameraList()")
        end_idx = self.html.index("function updateCalibSampleUI()", start_idx)
        body = self.html[start_idx:end_idx]

        self.assertRegex(
            body,
            re.compile(
                r"const sessionToken = arState\.sessionToken;.*?"
                r"await navigator\.mediaDevices\.enumerateDevices\(\);\s*"
                r"if\s*\(sessionToken !== arState\.sessionToken\)\s*return;",
                re.DOTALL,
            ),
            "Expected refreshCameraList to capture sessionToken before enumerateDevices and return early if changed",
        )

        # Automatic rear-camera fallback must not call arSetSavedCameraId
        fallback_match = re.search(
            r"if\s*\(!arState\.selectedDeviceId\)\s*\{.*?\n\s*\}",
            body,
            re.DOTALL,
        )
        self.assertIsNotNone(fallback_match, "Expected rear-camera fallback block in refreshCameraList")
        self.assertNotIn(
            "arSetSavedCameraId",
            fallback_match.group(0),
            "Automatic rear-camera fallback in refreshCameraList must not persist to localStorage",
        )

    def test_calib_capture_preserves_frame_size_after_stop_live_ar_zeroes_proc_canvas(self) -> None:
        cap_start = self.html.index("if (arCalibCaptureBtn) {")
        cap_end = self.html.index("if (arCalibClearBtn) {", cap_start)
        cap_body = self.html[cap_start:cap_end]
        self.assertIn("width: arState.procCanvas?.width || 0,", cap_body)
        self.assertIn("height: arState.procCanvas?.height || 0,", cap_body)

        comp_start = self.html.index("if (arCalibComputeBtn) {")
        comp_end = self.html.index("if (arGenType) {", comp_start)
        comp_body = self.html[comp_start:comp_end]
        self.assertIn("const w = sizedSample?.width || arState.procCanvas.width || 640;", comp_body)
        self.assertIn("const h = sizedSample?.height || arState.procCanvas.height || 480;", comp_body)
        self.assertIn("calibrateCameraFromCharuco(cv, arState.calibSamples, w, h, arState.charucoCfg)", comp_body)


if __name__ == "__main__":
    unittest.main()
