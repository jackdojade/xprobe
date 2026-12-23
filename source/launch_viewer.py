#!/usr/bin/env python3
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.7.0
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
"""Optional developer HTTP server for the standalone xprobe PWA.

For end users, no console or local server is needed:
- Hosted over HTTPS (e.g. GitHub Pages): open the URL on Desktop or Mobile and click Install App.
- Local offline Desktop install: double-click Install xprobe.app (macOS),
  Install_xprobe.vbs (Windows), or Install_xprobe.sh (Linux).

Usage (developers / optional derived/ disk sync):
    python3 source/launch_viewer.py --open
"""

from __future__ import annotations

import argparse
import functools
import mimetypes
import shutil
import socket
import subprocess
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
ROOT_DIR = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from viewer_builder import STANDALONE_PWA_DIRNAME, write_standalone_pwa  # noqa: E402


class PWARequestHandler(SimpleHTTPRequestHandler):
    """Static PWA handler with strict MIME types, security headers, and Service-Worker headers."""

    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".mjs": "application/javascript; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".webmanifest": "application/manifest+json; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
    }

    def end_headers(self) -> None:
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' blob: data:; media-src 'self' blob:; worker-src 'self' blob:; connect-src 'self' data: blob:; "
            "font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; "
            "frame-ancestors 'none'",
        )
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Permissions-Policy",
            "camera=(self), microphone=(), geolocation=(), payment=(), usb=(), bluetooth=()",
        )
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        req_path = self.path.split("?", 1)[0]
        if req_path.endswith("sw.js"):
            self.send_header("Service-Worker-Allowed", "/")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        elif req_path.endswith("version.json"):
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        super().end_headers()

    def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
        if code == 404:
            not_found_path = Path(self.directory) / "404.html"
            if not_found_path.is_file():
                body = not_found_path.read_bytes()
                self.send_response(404, "Not Found")
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                return
        super().send_error(code, message, explain)

    def do_POST(self) -> None:  # noqa: N802
        self.send_error(405, "Method Not Allowed")

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write(f"[xprobe-pwa] {self.address_string()} - {format % args}\n")


def _find_available_port(host: str, preferred: int, max_tries: int = 25) -> int:
    for port in range(preferred, preferred + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    return preferred


def _detect_lan_ip() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return None


def _open_in_pwa_browser(url: str) -> None:
    """Open URL preferring Google Chrome or Microsoft Edge across macOS, Windows, and Linux."""
    if sys.platform == "darwin":
        for app_name in ("Google Chrome", "Microsoft Edge", "Brave Browser"):
            if Path(f"/Applications/{app_name}.app").exists():
                try:
                    subprocess.Popen(["open", "-a", app_name, url])
                    return
                except OSError:
                    pass
    elif sys.platform.startswith("win"):
        candidates = [
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        ]
        for exe in candidates:
            if exe.is_file():
                try:
                    subprocess.Popen([str(exe), url])
                    return
                except OSError:
                    pass
    else:
        for cmd in ("google-chrome", "google-chrome-stable", "microsoft-edge", "chromium", "chromium-browser"):
            found = shutil.which(cmd)
            if found:
                try:
                    subprocess.Popen([found, url])
                    return
                except OSError:
                    pass
    webbrowser.open(url)


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve the standalone installable xprobe PWA.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--lan", action="store_true", help="Bind 0.0.0.0 to allow iPhone/iPad/Android devices on LAN")
    parser.add_argument("--port", type=int, default=8765, help="Preferred port (auto-picks next free port if busy)")
    parser.add_argument("--root", type=Path, default=ROOT_DIR, help="Workspace root directory")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild viewer/ PWA assets before serving")
    parser.add_argument("--open", action="store_true", help="Open the viewer URL in Chrome/Edge (or default browser)")
    args = parser.parse_args()

    mimetypes.add_type("application/javascript", ".mjs")
    mimetypes.add_type("application/manifest+json", ".webmanifest")
    mimetypes.add_type("image/webp", ".webp")

    root = args.root.resolve()
    pwa_dir = root / STANDALONE_PWA_DIRNAME
    if args.rebuild or not (pwa_dir / "index.html").is_file():
        write_standalone_pwa(pwa_dir, build_installers=False)
        print(f"Built standalone PWA in {pwa_dir}", flush=True)

    bind_host = "0.0.0.0" if args.lan else args.host
    port = _find_available_port(bind_host, args.port)
    handler = functools.partial(PWARequestHandler, directory=str(pwa_dir))
    server = ThreadingHTTPServer((bind_host, port), handler)

    local_url = f"http://localhost:{port}/"
    print(f"xprobe running at {local_url}", flush=True)
    if args.lan:
        lan_ip = _detect_lan_ip()
        if lan_ip:
            print(f"Mobile / Tablet LAN URL : http://{lan_ip}:{port}/", flush=True)
    print("Click 'Install App' inside Settings (or the Chrome/Edge address-bar Install icon) to install for offline use.", flush=True)

    if args.open:
        _open_in_pwa_browser(local_url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down xprobe server.")
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
