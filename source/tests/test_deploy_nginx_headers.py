"""Regression tests for Nginx security headers in DEPLOY.md."""

from __future__ import annotations

import dataclasses
import re
import sys
import unittest
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

import viewer_builder  # noqa: E402

# Status codes where Nginx ngx_http_headers_module emits add_header without `always`.
_NGINX_DEFAULT_ADD_HEADER_STATUSES = frozenset({200, 201, 204, 206, 301, 302, 303, 304, 307, 308})

_NGINX_FENCE_RE = re.compile(r"```nginx\s*\n(.*?)```", re.DOTALL)
_ADD_HEADER_RE = re.compile(
    r"""^\s*add_header\s+([A-Za-z0-9-]+)\s+(?:"([^"]*)"|'([^']*)'|(\S+))(?:\s+(always))?\s*;\s*$"""
)
_LOCATION_HEADER_RE = re.compile(r"^\s*location\s+(?:(=|\^~|~\*|~)\s+)?(\S+)\s*\{\s*$")


@dataclasses.dataclass(frozen=True)
class AddHeaderDirective:
    name: str
    value: str
    always: bool


@dataclasses.dataclass(frozen=True)
class NginxLocationBlock:
    modifier: str
    pattern: str
    headers: tuple[AddHeaderDirective, ...]

    def matches(self, path: str) -> bool:
        if self.modifier == "=":
            return path == self.pattern
        if self.modifier == "~":
            return re.search(self.pattern, path) is not None
        if self.modifier == "~*":
            return re.search(self.pattern, path, re.IGNORECASE) is not None
        # Prefix match ("" or "^~")
        return path.startswith(self.pattern)


@dataclasses.dataclass(frozen=True)
class NginxServerBlock:
    listen_lines: tuple[str, ...]
    headers: tuple[AddHeaderDirective, ...]
    locations: tuple[NginxLocationBlock, ...]

    def match_location(self, path: str) -> NginxLocationBlock | None:
        """Select a location using Nginx's exact -> prefix -> regex precedence rules."""
        # 1. Exact match (`=`) wins immediately.
        for loc in self.locations:
            if loc.modifier == "=" and loc.matches(path):
                return loc

        # 2. Longest prefix match (`""` or `"^~"`).
        best_prefix: NginxLocationBlock | None = None
        for loc in self.locations:
            if loc.modifier in ("", "^~") and loc.matches(path):
                if best_prefix is None or len(loc.pattern) > len(best_prefix.pattern):
                    best_prefix = loc
        if best_prefix is not None and best_prefix.modifier == "^~":
            return best_prefix

        # 3. First matching regex location (`~` or `~*`) overrides standard prefix match.
        for loc in self.locations:
            if loc.modifier in ("~", "~*") and loc.matches(path):
                return loc

        return best_prefix

    def effective_headers(self, path: str, status_code: int) -> dict[str, str]:
        """Return headers emitted by Nginx for (path, status_code)."""
        loc = self.match_location(path)
        # Per ngx_http_headers_module: server-level add_header directives are inherited
        # if and only if the matched location defines NO add_header directives.
        if loc is not None and loc.headers:
            active = loc.headers
        else:
            active = self.headers

        emitted: dict[str, str] = {}
        for directive in active:
            if directive.always or status_code in _NGINX_DEFAULT_ADD_HEADER_STATUSES:
                emitted[directive.name] = directive.value
        return emitted


def _strip_nginx_comment(line: str) -> str:
    """Strip `# ...` comments outside single or double quotes."""
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def _parse_add_header(line: str) -> AddHeaderDirective | None:
    match = _ADD_HEADER_RE.match(line)
    if not match:
        return None
    name = match.group(1)
    value = next(v for v in match.group(2, 3, 4) if v is not None)
    always = match.group(5) == "always"
    return AddHeaderDirective(name=name, value=value, always=always)


def _extract_nginx_blocks_from_deploy_md() -> list[NginxServerBlock]:
    deploy_md = (REPO_ROOT / "DEPLOY.md").read_text(encoding="utf-8")
    fence_match = _NGINX_FENCE_RE.search(deploy_md)
    if fence_match is None:
        raise AssertionError("No ```nginx code block found in DEPLOY.md")
    nginx_cfg = fence_match.group(1)

    servers: list[NginxServerBlock] = []
    lines = nginx_cfg.splitlines()
    i = 0
    while i < len(lines):
        cleaned = _strip_nginx_comment(lines[i]).strip()
        if cleaned == "server {":
            listen_lines: list[str] = []
            server_headers: list[AddHeaderDirective] = []
            locations: list[NginxLocationBlock] = []
            depth = 1
            i += 1
            while i < len(lines) and depth > 0:
                raw_line = _strip_nginx_comment(lines[i])
                stripped = raw_line.strip()
                if not stripped:
                    i += 1
                    continue

                if depth == 1:
                    loc_match = _LOCATION_HEADER_RE.match(stripped)
                    if loc_match:
                        modifier = loc_match.group(1) or ""
                        pattern = loc_match.group(2)
                        loc_headers: list[AddHeaderDirective] = []
                        loc_depth = 1
                        i += 1
                        while i < len(lines) and loc_depth > 0:
                            loc_line = _strip_nginx_comment(lines[i]).strip()
                            if loc_depth == 1:
                                directive = _parse_add_header(loc_line)
                                if directive is not None:
                                    loc_headers.append(directive)
                            loc_depth += loc_line.count("{") - loc_line.count("}")
                            i += 1
                        locations.append(
                            NginxLocationBlock(
                                modifier=modifier,
                                pattern=pattern,
                                headers=tuple(loc_headers),
                            )
                        )
                        continue

                    if stripped.startswith("listen "):
                        listen_lines.append(stripped)
                    else:
                        directive = _parse_add_header(stripped)
                        if directive is not None:
                            server_headers.append(directive)

                depth += stripped.count("{") - stripped.count("}")
                i += 1

            servers.append(
                NginxServerBlock(
                    listen_lines=tuple(listen_lines),
                    headers=tuple(server_headers),
                    locations=tuple(locations),
                )
            )
            continue
        i += 1

    return servers


def _parse_pwa_headers_file() -> dict[str, dict[str, str]]:
    """Parse viewer_builder._PWA_HEADERS_FILE into {path_rule: {header: value}}."""
    sections: dict[str, dict[str, str]] = {}
    current_rule: str | None = None
    for raw_line in viewer_builder._PWA_HEADERS_FILE.splitlines():
        if not raw_line.strip():
            continue
        if not raw_line.startswith((" ", "\t")):
            current_rule = raw_line.strip()
            sections[current_rule] = {}
        elif current_rule is not None:
            name, sep, value = raw_line.strip().partition(":")
            if not sep:
                raise AssertionError(f"Malformed header line in _PWA_HEADERS_FILE: {raw_line!r}")
            sections[current_rule][name.strip()] = value.strip()
    return sections


class DeployNginxHeadersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        servers = _extract_nginx_blocks_from_deploy_md()
        https_servers = [s for s in servers if any("443" in ln for ln in s.listen_lines)]
        if len(https_servers) != 1:
            raise AssertionError(f"Expected 1 HTTPS server block in DEPLOY.md, found {len(https_servers)}")
        cls.https_server = https_servers[0]
        cls.pwa_sections = _parse_pwa_headers_file()
        cls.expected_security_headers = cls.pwa_sections["/*"]
        cls.expected_cache_control = cls.pwa_sections["/sw.js"]["Cache-Control"]

    def test_https_server_defines_all_eight_pwa_security_headers_with_always(self) -> None:
        self.assertEqual(len(self.expected_security_headers), 8)
        self.assertEqual(
            self.pwa_sections["/version.json"]["Cache-Control"],
            self.expected_cache_control,
        )

        server_by_name = {d.name: d for d in self.https_server.headers}
        self.assertEqual(len(server_by_name), len(self.https_server.headers), "Duplicate server add_header directives")
        self.assertEqual(set(server_by_name), set(self.expected_security_headers))

        for name, expected_value in self.expected_security_headers.items():
            directive = server_by_name[name]
            self.assertEqual(directive.value, expected_value, f"Header mismatch for {name}")
            self.assertTrue(directive.always, f"Server-level {name} must specify 'always'")

    def test_sw_and_version_root_and_subpath_emit_all_headers_on_200_and_404(self) -> None:
        expected_headers = {
            **self.expected_security_headers,
            "Cache-Control": self.expected_cache_control,
        }
        matching_paths = (
            "/sw.js",
            "/version.json",
            "/xprobe/sw.js",
            "/xprobe/version.json",
            "/nested/app/sw.js",
            "/nested/app/version.json",
        )

        for path in matching_paths:
            loc = self.https_server.match_location(path)
            self.assertIsNotNone(loc, f"Expected a matching location for {path}")
            self.assertEqual(loc.modifier, "~", f"Expected regex location for {path}")
            self.assertIn("sw\\.js", loc.pattern)
            self.assertIn("version\\.json", loc.pattern)
            for directive in loc.headers:
                self.assertTrue(
                    directive.always,
                    f"Location {loc.pattern!r} header {directive.name} must specify 'always'",
                )

            for status_code in (200, 404):
                with self.subTest(path=path, status=status_code):
                    emitted = self.https_server.effective_headers(path, status_code)
                    self.assertEqual(emitted, expected_headers)

    def test_non_matching_paths_do_not_match_sw_version_location_and_inherit_server_headers(self) -> None:
        sw_version_locations = [
            loc
            for loc in self.https_server.locations
            if loc.modifier in ("~", "~*") and ("sw" in loc.pattern or "version" in loc.pattern)
        ]
        self.assertEqual(len(sw_version_locations), 1, "Expected one regex location for sw.js and version.json")
        sw_version_loc = sw_version_locations[0]

        non_matching_paths = (
            "/mysw.js",
            "/xprobe/mysw.js",
            "/old-version.json",
            "/xprobe/old-version.json",
            "/sw.js.bak",
            "/version.json.bak",
            "/sw.js/extra",
            "/version.json/extra",
            "/index.html",
            "/xprobe/index.html",
            "/app.js",
        )

        for path in non_matching_paths:
            with self.subTest(path=path):
                self.assertFalse(
                    sw_version_loc.matches(path),
                    f"Path {path!r} must not match location regex {sw_version_loc.pattern!r}",
                )
                for status_code in (200, 404):
                    emitted = self.https_server.effective_headers(path, status_code)
                    self.assertEqual(emitted, self.expected_security_headers)
                    self.assertNotIn("Cache-Control", emitted)

    def test_404_and_headers_locations_inherit_server_security_headers(self) -> None:
        for exact_path in ("/404.html", "/_headers"):
            loc = self.https_server.match_location(exact_path)
            self.assertIsNotNone(loc, f"Expected exact location for {exact_path}")
            self.assertEqual(loc.modifier, "=")
            self.assertEqual(loc.pattern, exact_path)
            self.assertEqual(
                loc.headers,
                (),
                f"location = {exact_path} must not define add_header so it inherits server headers",
            )
            for status_code in (200, 404):
                with self.subTest(path=exact_path, status=status_code):
                    emitted = self.https_server.effective_headers(exact_path, status_code)
                    self.assertEqual(emitted, self.expected_security_headers)


if __name__ == "__main__":
    unittest.main()
