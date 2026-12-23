import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parents[1]
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from viewer_builder import render_standalone_viewer_html


def _srgb_to_linear(channel: float) -> float:
    c = channel / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.strip().lstrip("#")
    return tuple(float(int(h[i : i + 2], 16)) for i in (0, 2, 4))


def _relative_luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = rgb
    return (
        0.2126 * _srgb_to_linear(r)
        + 0.7152 * _srgb_to_linear(g)
        + 0.0722 * _srgb_to_linear(b)
    )


def _contrast_ratio(
    rgb1: tuple[float, float, float], rgb2: tuple[float, float, float]
) -> float:
    l1, l2 = _relative_luminance(rgb1), _relative_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _alpha_composite(
    fg: tuple[float, float, float], alpha: float, bg: tuple[float, float, float]
) -> tuple[float, float, float]:
    return tuple(fg[i] * alpha + bg[i] * (1.0 - alpha) for i in range(3))


def _extract_theme_block(html: str, theme: str) -> str:
    if theme == "dark":
        m = re.search(r':root,\s*:root\[data-theme="dark"\]\s*\{([^}]+)\}', html)
    else:
        m = re.search(rf':root\[data-theme="{re.escape(theme)}"\]\s*\{{([^}}]+)\}}', html)
    if not m:
        raise AssertionError(f"Theme block for {theme!r} not found")
    return m.group(1)


def _extract_token(block: str, token: str) -> str:
    m = re.search(rf"{re.escape(token)}\s*:\s*([^;]+);", block)
    if not m:
        raise AssertionError(f"Token {token!r} not found in theme block")
    return m.group(1).strip()


class ContrastTokensTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = render_standalone_viewer_html(None, pwa=False)
        cls.themes = {
            name: _extract_theme_block(cls.html, name)
            for name in ("dark", "light", "papal")
        }

    def test_theme_tokens_defined_and_decorative_dividers_preserved(self):
        expected = {
            "dark": {
                "--control-border": "#7E838A",
                "--status-ok-ink": "#34D399",
                "--status-warn-ink": "#F87171",
                "--gem-border": "#444746",
                "--line": "#3C4043",
            },
            "light": {
                "--control-border": "#747775",
                "--status-ok-ink": "#065F46",
                "--status-warn-ink": "#B91C1C",
                "--gem-border": "#DADCE0",
                "--line": "#DADCE0",
            },
            "papal": {
                "--control-border": "#A16207",
                "--status-ok-ink": "#065F46",
                "--status-warn-ink": "#B91C1C",
                "--gem-border": "#EAB308",
                "--line": "#EAB308",
            },
        }
        for theme, tokens in expected.items():
            block = self.themes[theme]
            for name, value in tokens.items():
                self.assertEqual(
                    _extract_token(block, name).upper(),
                    value.upper(),
                    f"{theme} {name} mismatch",
                )

    def test_control_border_wcag_sc_1_4_11_all_themes(self):
        surfaces = {
            "dark": ["#131314", "#1E1F20", "#282A2C", "#333537"],
            "light": ["#FFFFFF", "#F0F4F9", "#E9EEF6", "#E1E7F0"],
            "papal": ["#FFF8D6", "#FFFDF5", "#FDE68A", "#FCD34D"],
        }
        for theme, bg_list in surfaces.items():
            border_hex = _extract_token(self.themes[theme], "--control-border")
            border_rgb = _hex_to_rgb(border_hex)
            for bg in bg_list:
                ratio = _contrast_ratio(border_rgb, _hex_to_rgb(bg))
                self.assertGreaterEqual(
                    ratio,
                    3.0,
                    f"{theme} --control-border ({border_hex}) on {bg} is {ratio:.2f}:1 (< 3.0:1)",
                )

    def test_hidden_eye_toggle_opacity_and_contrast_all_themes(self):
        m = re.search(r"\.cp-kc-eye\.off\s*\{[^}]*opacity\s*:\s*([0-9.]+)\s*;", self.html)
        self.assertIsNotNone(m, ".cp-kc-eye.off opacity rule not found")
        opacity = float(m.group(1))
        self.assertAlmostEqual(opacity, 0.55, places=2)

        pairs = [
            ("dark sidebar", "#D1D5DB", "#1E1F20"),
            ("dark surface", "#D1D5DB", "#282A2C"),
            ("light sidebar", "#1F1F1F", "#F0F4F9"),
            ("papal sidebar", "#2B1D00", "#FDE68A"),
        ]
        for label, fg, bg in pairs:
            comp = _alpha_composite(_hex_to_rgb(fg), opacity, _hex_to_rgb(bg))
            ratio = _contrast_ratio(comp, _hex_to_rgb(bg))
            self.assertGreaterEqual(
                ratio,
                3.5,
                f".cp-kc-eye.off on {label} is {ratio:.2f}:1 (< 3.5:1)",
            )

    def test_status_ink_wcag_sc_1_4_3_all_themes(self):
        ok_cases = {
            "dark": [
                ("#131314", _hex_to_rgb("#131314")),
                ("#1E1F20", _hex_to_rgb("#1E1F20")),
                ("#282A2C", _hex_to_rgb("#282A2C")),
                (
                    "tinted dropzone badge",
                    _alpha_composite((34.0, 197.0, 94.0), 0.22, _hex_to_rgb("#282A2C")),
                ),
            ],
            "light": [
                ("#FFFFFF", _hex_to_rgb("#FFFFFF")),
                ("#F0F4F9", _hex_to_rgb("#F0F4F9")),
                (
                    "tinted dropzone badge",
                    _alpha_composite((5.0, 150.0, 105.0), 0.14, _hex_to_rgb("#FFFFFF")),
                ),
            ],
            "papal": [
                ("#FFFDF5", _hex_to_rgb("#FFFDF5")),
                ("#FFF8D6", _hex_to_rgb("#FFF8D6")),
                ("#FDE68A", _hex_to_rgb("#FDE68A")),
                (
                    "tinted dropzone badge",
                    _alpha_composite((5.0, 150.0, 105.0), 0.14, _hex_to_rgb("#FFFDF5")),
                ),
            ],
        }
        for theme, bg_cases in ok_cases.items():
            fg_hex = _extract_token(self.themes[theme], "--status-ok-ink")
            fg_rgb = _hex_to_rgb(fg_hex)
            for label, bg_rgb in bg_cases:
                ratio = _contrast_ratio(fg_rgb, bg_rgb)
                self.assertGreaterEqual(
                    ratio,
                    4.5,
                    f"{theme} --status-ok-ink ({fg_hex}) on {label} is {ratio:.2f}:1 (< 4.5:1)",
                )

        warn_cases = {
            "dark": ["#131314", "#1E1F20", "#282A2C"],
            "light": ["#FFFFFF", "#F0F4F9"],
            "papal": ["#FFFDF5", "#FFF8D6", "#FDE68A"],
        }
        for theme, bg_list in warn_cases.items():
            fg_hex = _extract_token(self.themes[theme], "--status-warn-ink")
            fg_rgb = _hex_to_rgb(fg_hex)
            for bg in bg_list:
                ratio = _contrast_ratio(fg_rgb, _hex_to_rgb(bg))
                self.assertGreaterEqual(
                    ratio,
                    4.5,
                    f"{theme} --status-warn-ink ({fg_hex}) on {bg} is {ratio:.2f}:1 (< 4.5:1)",
                )

    def test_interactive_controls_bound_to_control_border(self):
        required_rules = [
            (r"\.gem-btn\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".gem-btn"),
            (r"\.gem-seg\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".gem-seg"),
            (r"\.gem-dropzone\s*\{[^}]*border:\s*1\.5px dashed var\(--control-border\);", ".gem-dropzone"),
            (r"\.cp-mini-btn\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".cp-mini-btn"),
            (r"\.cp-seg-group\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".cp-seg-group"),
            (r"\.ar-sb-btn\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".ar-sb-btn"),
            (r"\.ar-field select\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".ar-field select"),
            (r"\.cp-3d-reset-colors\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".cp-3d-reset-colors"),
            (r"\.cp-kc-tabs\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".cp-kc-tabs"),
            (r"\.cp-splitter-controls\s*\{[^}]*border:\s*1px solid var\(--control-border,\s*#7E838A\);", ".cp-splitter-controls"),
            (r"\.cp-kc-sel-dark\s*\{[^}]*border:\s*1px solid var\(--control-border\);", ".cp-kc-sel-dark"),
            (r'id="ar-bot-start-id"[^>]*border:1px solid var\(--control-border\)', "#ar-bot-start-id"),
        ]
        for pattern, label in required_rules:
            self.assertRegex(self.html, pattern, f"{label} should bind to var(--control-border)")

    def test_status_ink_bindings_and_no_hardcoded_overrides(self):
        self.assertRegex(
            self.html,
            r"\.ar-gen-warn\s*\{\s*color:\s*var\(--status-warn-ink\);",
        )
        self.assertRegex(
            self.html,
            r"\.gem-chk-item\.ok \.gem-chk-val\s*\{\s*color:\s*var\(--status-ok-ink\);",
        )
        self.assertRegex(
            self.html,
            r"\.gem-dropzone\.is-ready \.gem-dropzone-badge\s*\{[^}]*color:\s*var\(--status-ok-ink\);",
        )
        self.assertNotIn(".ar-gen-warn { color: #f87171;", self.html)

        light_sel = re.search(
            r':root\[data-theme="light"\] \.cp-kc-sel-dark\s*\{([^}]+)\}', self.html
        )
        self.assertIsNotNone(light_sel)
        self.assertNotIn("border-color", light_sel.group(1))

        papal_sel = re.search(
            r':root\[data-theme="papal"\] \.cp-kc-sel-dark\s*\{([^}]+)\}', self.html
        )
        self.assertIsNotNone(papal_sel)
        self.assertNotIn("border-color", papal_sel.group(1))


if __name__ == "__main__":
    unittest.main()
