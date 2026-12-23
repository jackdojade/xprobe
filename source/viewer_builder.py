#!/usr/bin/env python3
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.7.0
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
"""Standalone xprobe PWA & All-in-One OS Installer Builder.

Generates:
  1. Static offline-capable PWA in ../viewer/ (ready for local preview or any HTTPS static host)
  2. Self-contained single-file installers & web deployment package in ../release/<version>/:
     - Install_xprobe.dmg          (macOS disk image with native WKWebView app installer)
     - Install_xprobe.vbs          (Windows silent installer)
     - Install_xprobe.sh           (Linux desktop installer)
     - Install_xprobe.mobileconfig (iOS / iPadOS WebClip installer)
     - Install_xprobe.apk          (Android native WebView APK, requires local Android SDK)
     - xprobe_Web_v<version>.zip   (Static PWA web deployment archive)

All paths are resolved relative to this script's directory (source/).
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid
import zipfile
from html import escape as html_escape
from pathlib import Path
from typing import Any

SOURCE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SOURCE_DIR.parent
VENDOR_DIR = SOURCE_DIR / "vendor"
MACOS_TEMPLATE_DIR = SOURCE_DIR / "macos_template"
LICENSE_PATH = REPO_ROOT / "LICENSE"
THIRD_PARTY_LICENSES_PATH = REPO_ROOT / "THIRD_PARTY_LICENSES.txt"

if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from seo_pages import (  # noqa: E402
    SEO_PAGES,
    SEO_PAGE_SLUGS,
    render_404_page_html,
    render_howto_faq_panel_html,
    render_howto_faq_tab_html,
    render_howto_panels_after_hotkeys_html,
    render_howto_tabs_after_hotkeys_html,
    render_llms_full_txt,
    render_root_markdown,
    render_seo_page_html,
    render_seo_page_markdown,
)
from viewer_ui import (  # noqa: E402
    CROSSPROBE_CSS,
    CROSSPROBE_JS,
    CROSSPROBE_PANEL_HTML,
    GEMINI_SHELL_JS,
    STANDALONE_VIEWER_TEMPLATE,
)

APP_VERSION = "1.16.0"
STANDALONE_VIEWER_TITLE = "xprobe — Offline Schematic, PCB, 3D & Live AR Cross-Probe Viewer"
PUBLIC_SITE_URL = "https://xprobe.jackdojade.top"
PUBLIC_REPO_URL = "https://github.com/jackdojade/xprobe"
STANDALONE_PWA_DIRNAME = "viewer"
DEFAULT_VIEWER_DIR = REPO_ROOT / STANDALONE_PWA_DIRNAME


def _version_code(version: str) -> int:
    """Convert semantic version like '1.0.2' into Android integer versionCode (e.g. 102)."""
    parts = [int(p) for p in re.findall(r"\d+", version)[:3]]
    while len(parts) < 3:
        parts.append(0)
    return parts[0] * 100 + parts[1] * 10 + parts[2]


def _attribution_lines(version: str = APP_VERSION) -> tuple[str, str]:
    return (
        f"Engineered by Viktar Hryhoryeu (with Google Gemini) | v{version}",
        "© 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top",
    )


def _html_header_comment(version: str = APP_VERSION) -> str:
    return "<!--\n" + "\n".join(f"  {line}" for line in _attribution_lines(version)) + "\n-->\n"


def _js_header_comment(version: str = APP_VERSION) -> str:
    return "/*\n" + "\n".join(f" * {line}" for line in _attribution_lines(version)) + "\n */\n\n"


def _md_header_comment(version: str = APP_VERSION) -> str:
    return "<!--\n" + "\n".join(_attribution_lines(version)) + "\n-->\n\n"


def _load_local_env() -> dict[str, str]:
    """Load optional untracked key=value overrides from source/.env (or repo root .env)."""
    env_vals: dict[str, str] = {}
    for env_file in (REPO_ROOT / ".env", SOURCE_DIR / ".env"):
        if not env_file.is_file():
            continue
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env_vals[k.strip()] = v.strip().strip('"').strip("'")
    return env_vals


_PWA_META_DESCRIPTION = (
    "Free offline Schematic, PCB, 3D, and Live AR cross-probe viewer for KiCad, EAGLE, "
    "EasyEDA, OrCAD, Allegro, ODB++, IPC-2581, and Gerber. 100% local PWA."
)

_PWA_HOWTO_IMAGES: tuple[tuple[str, str, str], ...] = (
    (
        "howto/mode-cross-probe.webp",
        "xprobe Cross-Probe Mode",
        "Synchronized Schematic and PCB cross-probing in xprobe",
    ),
    (
        "howto/mode-schematic.webp",
        "xprobe Schematic Mode",
        "Multi-sheet schematic viewer with full-text search and net highlighting",
    ),
    (
        "howto/mode-pcb.webp",
        "xprobe PCB Mode",
        "2D PCB layout viewer supporting ODB++, IPC-2581, GenCAD, Gerber, and native CAD files",
    ),
    (
        "howto/mode-3d.webp",
        "xprobe 3D Model Mode",
        "WebGL2 3D PCB and mechanical model viewer supporting STEP, GLB, glTF, STL, and VRML",
    ),
    (
        "howto/mode-ar.webp",
        "xprobe Live AR Mode",
        "Offline OpenCV.js Live AR camera overlay for probing physical circuit boards",
    ),
)


def _pwa_json_ld(version: str = APP_VERSION, site_url: str = PUBLIC_SITE_URL) -> str:
    base = site_url.rstrip("/")
    payload = {
        "@context": "https://schema.org",
        "@type": ["SoftwareApplication", "WebApplication"],
        "name": "xprobe",
        "alternateName": "xprobe Schematic & PCB Cross-Probe Viewer",
        "url": f"{base}/",
        "description": _PWA_META_DESCRIPTION,
        "applicationCategory": "DeveloperApplication",
        "applicationSubCategory": "Electronic Design Automation (EDA)",
        "operatingSystem": "Web, macOS, Windows, Linux, Android, iOS, iPadOS",
        "browserRequirements": "Requires a modern browser with WebGL2 and WebAssembly support",
        "softwareVersion": version,
        "license": "https://www.apache.org/licenses/LICENSE-2.0",
        "isAccessibleForFree": True,
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
        },
        "author": {
            "@type": "Person",
            "name": "Viktar Hryhoryeu",
            "email": "contact@jackdojade.top",
            "url": "https://github.com/jackdojade",
        },
        "codeRepository": PUBLIC_REPO_URL,
        "downloadUrl": f"{PUBLIC_REPO_URL}/releases",
        "image": f"{base}/icons/icon-512.png",
        "screenshot": [f"{base}/{rel}" for rel, _, _ in _PWA_HOWTO_IMAGES],
        "featureList": [
            "Offline Schematic and PCB bidirectional cross-probing",
            "Native CAD support: KiCad 4-10, EAGLE/Fusion XML, EasyEDA, OrCAD Capture, Cadence Allegro v16, Specctra, Siemens VisECAD",
            "Standard CAD export support: Schematic PDF, ODB++, IPC-2581, GenCAD, Gerber/Excellon, BOM, and netlists",
            "WebGL2 3D PCB and CAD model viewer (STEP, GLB, glTF, STL, PLY, VRML, U3D, 3D PDF)",
            "Offline Live AR camera tracking overlay with OpenCV.js",
            "100% local in-memory processing with zero cloud uploads or telemetry",
        ],
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _pwa_faq_json_ld() -> str:
    payload = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "What schematic and PCB file formats does xprobe support?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "xprobe opens native CAD files from KiCad 4-10, EAGLE and Fusion XML, EasyEDA, "
                        "Cadence OrCAD Capture (.DSN), Cadence Allegro v16 (.brd, .mcm, .dra), Specctra (.dsn), "
                        "and Siemens VisECAD (*_SCH.ccz, *_PCB.ccz). It also opens standard CAD exports "
                        "(Schematic PDF, ODB++, IPC-2581, GenCAD, Gerber/Excellon, BOM spreadsheets, and netlists) "
                        "and 3D models (STEP, GLB, glTF, STL, PLY, VRML, U3D, 3D PDF, BREP, XAO, and IDF EMN/EMP)."
                    ),
                },
            },
            {
                "@type": "Question",
                "name": "Does xprobe upload my PCB or schematic files to a cloud server?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "No. xprobe parses, renders, tracks camera frames, and cross-probes all design files "
                        "locally in your device memory (RAM). No design file, BOM, netlist, or camera frame "
                        "is uploaded to a remote server."
                    ),
                },
            },
            {
                "@type": "Question",
                "name": "Can I install and use xprobe completely offline?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "Yes. You can install xprobe as an offline Progressive Web App (PWA) from your browser, "
                        "or download standalone single-file offline installers for macOS (.dmg), Windows (.vbs), "
                        "Linux (.sh), Android (.apk), and iOS/iPadOS (.mobileconfig) from GitHub Releases."
                    ),
                },
            },
            {
                "@type": "Question",
                "name": "Is xprobe free and open source?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": (
                        "Yes. xprobe is free and open-source software licensed under the Apache License, Version 2.0, "
                        "with full source code available on GitHub at https://github.com/jackdojade/xprobe."
                    ),
                },
            },
        ],
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def _pwa_noscript_fallback(version: str = APP_VERSION, site_url: str = PUBLIC_SITE_URL) -> str:
    base = site_url.rstrip("/")
    ver_escaped = html_escape(version)
    return f"""<noscript>
  <article style="max-width:860px;margin:24px auto;padding:24px;font-family:system-ui,sans-serif;line-height:1.6;color:#E3E3E3;background:#1E1F20;border:1px solid #444746;border-radius:12px;">
    <h2>xprobe (v{ver_escaped}) — Offline Schematic, PCB, 3D &amp; Live AR Cross-Probe Viewer</h2>
    <p>xprobe is a free, open-source (Apache-2.0) offline Schematic, PCB, 3D model, and Live AR cross-probing application for hardware engineers. Enable JavaScript to launch the interactive viewer. All file parsing, rendering, camera tracking, and cross-probing run locally in device memory with zero cloud uploads.</p>
    <h3>Supported File Formats</h3>
    <ul>
      <li><strong>Native CAD:</strong> KiCad 6–10 (.kicad_sch, .kicad_pcb), legacy KiCad 4/5 (.sch, .lib, -cache.lib, .kicad_pcb), EAGLE / Fusion XML (.sch, .brd), EasyEDA (.esch, .epcb), Cadence OrCAD Capture (.DSN), Cadence Allegro v16 (.brd, .mcm, .dra), Specctra (.dsn), and Siemens VisECAD (*_SCH.ccz, *_PCB.ccz).</li>
      <li><strong>Standard CAD Exports:</strong> Schematic PDF, ODB++, IPC-2581, GenCAD, Gerber / Excellon, Pick-and-Place, BOM (.xlsx, .csv, .tsv), and netlists.</li>
      <li><strong>3D Models:</strong> STEP (.step, .stpz), GLB, glTF, STL, PLY, VRML (.wrl), U3D, 3D PDF, BREP, XAO, and IDF (.emn/.emp).</li>
    </ul>
    <h3>Core Features</h3>
    <ul>
      <li><strong>Schematic &lt;-&gt; PCB Cross-Probing:</strong> Select any component, pin, or net to highlight and jump between schematic sheets and PCB layout.</li>
      <li><strong>WebGL2 3D Viewer &amp; Offline Live AR:</strong> Inspect 3D PCB assemblies and align live camera overlays on physical boards with offline OpenCV.js.</li>
      <li><strong>Offline Desktop &amp; Mobile Installers:</strong> Install as a browser PWA or download standalone installers for macOS, Windows, Linux, Android, and iOS/iPadOS.</li>
    </ul>
    <h3>Resources</h3>
    <ul>
      <li><a href="{base}/faq/" style="color:#A8C7FA;">FAQ, App Modes, Privacy &amp; Offline Installers</a></li>
      <li><a href="{base}/formats/" style="color:#A8C7FA;">Supported PCB &amp; Schematic Formats</a></li>
      <li><a href="{base}/3d-live-ar/" style="color:#A8C7FA;">WebGL2 3D PCB Viewer &amp; Offline Live AR</a></li>
      <li><a href="{base}/kicad-viewer/" style="color:#A8C7FA;">Offline KiCad 4–10 Viewer</a></li>
      <li><a href="{base}/odb-ipc2581-viewer/" style="color:#A8C7FA;">Free Offline ODB++ &amp; IPC-2581 Viewer</a></li>
      <li><a href="{base}/gerber-viewer/" style="color:#A8C7FA;">Private Offline Gerber &amp; Excellon Viewer</a></li>
      <li><a href="{PUBLIC_REPO_URL}" style="color:#A8C7FA;">GitHub Repository</a></li>
      <li><a href="{PUBLIC_REPO_URL}/releases" style="color:#A8C7FA;">Offline Installers (GitHub Releases)</a></li>
      <li><a href="{base}/llms.txt" style="color:#A8C7FA;">LLM Summary (llms.txt)</a></li>
      <li><a href="{base}/llms-full.txt" style="color:#A8C7FA;">Full LLM Reference (llms-full.txt)</a></li>
      <li><a href="{base}/LICENSE" style="color:#A8C7FA;">Apache-2.0 License</a></li>
    </ul>
  </article>
</noscript>"""


def _pwa_head_tags(version: str = APP_VERSION, site_url: str = PUBLIC_SITE_URL) -> str:
    base = site_url.rstrip("/")
    canonical_url = f"{base}/"
    og_image_url = f"{base}/icons/og-preview.png"
    og_image_alt = "xprobe offline Schematic, PCB, 3D model, and Live AR cross-probe viewer"
    desc_escaped = html_escape(_PWA_META_DESCRIPTION, quote=True)
    title_escaped = html_escape(STANDALONE_VIEWER_TITLE, quote=True)
    json_ld = _pwa_json_ld(version=version, site_url=site_url)
    faq_json_ld = _pwa_faq_json_ld()
    return f"""  <meta name="description" content="{desc_escaped}" />
  <meta name="keywords" content="xprobe, PCB viewer, schematic viewer, cross-probe, KiCad viewer, ODB++ viewer, IPC-2581 viewer, Gerber viewer, GenCAD, EAGLE, EasyEDA, OrCAD, Allegro, VisECAD, 3D PCB, Live AR PCB, offline EDA, PWA" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{canonical_url}" />
  <link rel="alternate" type="text/markdown" href="./index.md" title="Markdown version" />
  <link rel="alternate" type="text/plain" href="./llms.txt" title="LLM summary" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="xprobe" />
  <meta property="og:title" content="{title_escaped}" />
  <meta property="og:description" content="{desc_escaped}" />
  <meta property="og:url" content="{canonical_url}" />
  <meta property="og:image" content="{og_image_url}" />
  <meta property="og:image:type" content="image/png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="{og_image_alt}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title_escaped}" />
  <meta name="twitter:description" content="{desc_escaped}" />
  <meta name="twitter:image" content="{og_image_url}" />
  <meta name="twitter:image:alt" content="{og_image_alt}" />
  <meta name="theme-color" content="#131314" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-title" content="xprobe" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <link rel="manifest" href="./manifest.webmanifest" />
  <link rel="icon" type="image/svg+xml" href="./icons/icon.svg" />
  <link rel="icon" type="image/png" sizes="192x192" href="./icons/icon-192.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="./icons/apple-touch-icon.png" />
  <script type="application/ld+json">{json_ld}</script>
  <script type="application/ld+json">{faq_json_ld}</script>"""


_PWA_HEAD_TAGS = _pwa_head_tags()


def _pwa_robots_txt(site_url: str = PUBLIC_SITE_URL) -> str:
    base = site_url.rstrip("/")
    return f"""# xprobe robots.txt — allow search engines and AI answer-engine crawlers
User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Applebot-Extended
Allow: /

Sitemap: {base}/sitemap.xml
"""


def _pwa_sitemap_xml(site_url: str = PUBLIC_SITE_URL) -> str:
    base = site_url.rstrip("/")
    image_nodes = "\n".join(
        f"""    <image:image>
      <image:loc>{base}/{rel}</image:loc>
      <image:title>{html_escape(img_title)}</image:title>
      <image:caption>{html_escape(img_caption)}</image:caption>
    </image:image>"""
        for rel, img_title, img_caption in _PWA_HOWTO_IMAGES
    )
    subpage_nodes = "\n".join(
        f"""  <url>
    <loc>{base}/{page.slug}/</loc>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>"""
        for page in SEO_PAGES
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
  <url>
    <loc>{base}/</loc>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
{image_nodes}
  </url>
{subpage_nodes}
</urlset>
"""


def _pwa_llms_txt(version: str = APP_VERSION, site_url: str = PUBLIC_SITE_URL) -> str:
    base = site_url.rstrip("/")
    guide_lines = "\n".join(
        f"- [{page.h1}]({base}/{page.slug}/) ([Markdown]({base}/{page.slug}/index.md)): {page.description}"
        for page in SEO_PAGES
    )
    return f"""# xprobe

> xprobe (v{version}) is a free, open-source (Apache-2.0), offline-first Schematic, PCB, 3D model, and Live AR cross-probe viewer for hardware engineers. All parsing, rendering, camera tracking, and cross-probing run locally in device memory with zero cloud uploads or telemetry.

## Core Capabilities

- **Schematic <-> PCB Cross-Probing:** Click any component, pin, or net on the schematic or PCB layout to highlight and jump to the matching element across views.
- **2D PCB & Multi-Sheet Schematic Inspection:** Layer visibility controls, copper/silkscreen/drill rendering, full-text component and net search, BOM integration, and panel step selection.
- **3D Model & PCB Viewer:** Hardware-accelerated WebGL2 rendering for 3D PCB assemblies and mechanical models.
- **Live AR Overlay:** Real-time camera alignment over physical circuit boards using bundled offline OpenCV.js to locate parts and nets on the bench.
- **Privacy & Offline Architecture:** 100% local in-memory (RAM) processing, strict Content Security Policy, no remote backend, and full offline PWA Service Worker support.

## Supported File Formats

- **Native CAD:** KiCad 6-10 (`.kicad_sch`, `.kicad_pcb`), legacy KiCad 4/5 (`.sch`, `.lib`, `-cache.lib`, `.kicad_pcb`), EAGLE / Fusion XML (`.sch`, `.brd`), EasyEDA (`.esch`, `.epcb`), Cadence OrCAD Capture OLE2 (`.DSN`), Cadence Allegro v16 (`.brd`, `.mcm`, `.dra`), Specctra (`.dsn`), and Siemens VisECAD (`*_SCH.ccz`, `*_PCB.ccz`).
- **Standard CAD Exports:** Schematic `.pdf`, ODB++, IPC-2581, GenCAD, Gerber / Excellon, Pick-and-Place, BOM (`.xlsx`, `.csv`, `.tsv`), and netlists.
- **3D Models:** `.glb`, `.gltf`, `.step`, `.stpz`, `.u3d`, 3D `.pdf`, `.wrl`, `.ply`, `.stl`, `.brep`, `.xao`, `.emn`/`.emp`.

## Documentation Guides

{guide_lines}

## Platforms & Installation

- **Web App (PWA):** Open {base}/ in any modern browser and install for offline use.
- **Standalone Offline Installers (GitHub Releases):** macOS (`.dmg`), Windows (`.vbs`), Linux (`.sh`), Android (`.apk`), iOS / iPadOS (`.mobileconfig`), and static web package (`xprobe_Web_v{version}.zip`).

## Links & Agent Mirrors

- [Live Web App]({base}/) ([Markdown]({base}/index.md)): Launch xprobe directly in the browser (no account or upload required)
- [Full LLM Reference (llms-full.txt)]({base}/llms-full.txt): Single-fetch reference covering all formats, guides, shortcuts, and FAQs
- [GitHub Repository]({PUBLIC_REPO_URL}): Source code, documentation, and issue tracker
- [GitHub Releases]({PUBLIC_REPO_URL}/releases): Download standalone offline installers for desktop and mobile
- [Apache-2.0 License]({base}/LICENSE): Open-source license terms
- [Third-Party Notices]({base}/THIRD_PARTY_LICENSES.txt): Bundled library and font attributions
- [Contact](mailto:contact@jackdojade.top): Viktar Hryhoryeu
"""

_PWA_META_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' blob: data:; "
    "media-src 'self' blob:; "
    "worker-src 'self' blob:; "
    "connect-src 'self' data: blob:; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none'"
)

_PWA_META_CSP_TAG = f'  <meta http-equiv="Content-Security-Policy" content="{_PWA_META_CSP_POLICY}" />\n'

_PWA_HEADERS_FILE = f"""/*
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: {_PWA_META_CSP_POLICY}; frame-ancestors 'none'; upgrade-insecure-requests
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Permissions-Policy: camera=(self), microphone=(), geolocation=(), payment=(), usb=(), bluetooth=()
  Cross-Origin-Opener-Policy: same-origin
  Cross-Origin-Resource-Policy: same-origin

/sw.js
  Cache-Control: no-cache, no-store, must-revalidate

/version.json
  Cache-Control: no-cache, no-store, must-revalidate

/404.html
  X-Robots-Tag: noindex
"""

_PWA_MANIFEST_JSON = """{
  "id": "./",
  "name": "xprobe",
  "short_name": "xprobe",
  "description": "Standalone offline Schematic <-> PCB Cross-Probe Viewer (SCH PDF, ODB++, BOM, Netlist).",
  "start_url": "./",
  "scope": "./",
  "display": "standalone",
  "display_override": ["standalone", "minimal-ui"],
  "orientation": "any",
  "background_color": "#131314",
  "theme_color": "#131314",
  "prefer_related_applications": false,
  "related_applications": [
    {
      "platform": "webapp",
      "url": "./manifest.webmanifest"
    }
  ],
  "icons": [
    {
      "src": "./icons/icon-192.png",
      "sizes": "192x192",
      "type": "image/png",
      "purpose": "any"
    },
    {
      "src": "./icons/icon-512.png",
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "any"
    },
    {
      "src": "./icons/icon-512.png",
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "maskable"
    }
  ]
}
"""

_PWA_SERVICE_WORKER_BODY = """const APP_VERSION = '__APP_VERSION__';
const SHELL_CACHE_NAME = 'xprobe-v__APP_VERSION__-__SHELL_CACHE_VERSION__';
const VENDOR_CACHE_NAME = 'xprobe-vendor-__VENDOR_CACHE_VERSION__';
const APP_SHELL_ASSETS = [
  './',
  './index.html',
  './app.js',
  './manifest.webmanifest',
  './processor.js',
  './icons/icon.svg',
  './icons/apple-touch-icon.png',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/buycoffee-primary--en.png',
  './icons/buycoffee-white--en.png',
  './fonts/roboto-400.woff2',
  './fonts/roboto-600.woff2',
  './fonts/roboto-mono-400.woff2',
  './fonts/roboto-mono-600.woff2',
  './fonts/roboto-mono-700.woff2',
  './fonts/space-grotesk-500.woff2',
  './fonts/space-grotesk-700.woff2',
  './LICENSE',
  './THIRD_PARTY_LICENSES.txt',
];

async function toNonRedirectedResponse(resp) {
  if (!resp || !resp.redirected) return resp;
  const headers = new Headers(resp.headers);
  headers.delete('content-encoding');
  headers.delete('content-length');
  const body = await resp.arrayBuffer();
  return new Response(body, {
    status: resp.status,
    statusText: resp.statusText,
    headers,
  });
}

async function fetchPrecacheResponse(asset) {
  const resp = await fetch(new Request(asset, { cache: 'no-cache' }));
  if (!resp || !resp.ok) {
    throw new Error(`Precache failed for ${asset}: ${resp ? resp.status : 'network error'}`);
  }
  return toNonRedirectedResponse(resp);
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    // Inspect existing caches before opening SHELL_CACHE_NAME so we can detect
    // legacy v1.0.x installs (which lacked SKIP_WAITING messaging) or broken v1.1.0-e2a1c94e10 caches.
    const keysBefore = await caches.keys();
    const hasVersionedCache = keysBefore.some((k) => k.startsWith('xprobe-v') || k.startsWith('sch-pcb-viewer-v'));
    const hasLegacyCache = keysBefore.some((k) => /^sch-pcb-viewer-[0-9a-f]+$/i.test(k));
    const hasBrokenRedirectCache = keysBefore.includes('sch-pcb-viewer-v1.1.0-e2a1c94e10');

    const cache = await caches.open(SHELL_CACHE_NAME);
    await Promise.all(
      APP_SHELL_ASSETS.map(async (asset) => {
        const resp = await fetchPrecacheResponse(asset);
        await cache.put(asset, resp);
      })
    );
    if (!self.registration.active || (hasLegacyCache && !hasVersionedCache) || hasBrokenRedirectCache) {
      await self.skipWaiting();
    }
  })());
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keepCaches = new Set([SHELL_CACHE_NAME, VENDOR_CACHE_NAME]);
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => !keepCaches.has(k)).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/cdn-cgi/')) return;
  if (url.pathname.endsWith('/version.json')) return;
  if (url.pathname.endsWith('/sw.js')) return;
  if (url.pathname.endsWith('/robots.txt') || url.pathname.endsWith('/sitemap.xml') || url.pathname.endsWith('/llms.txt') || url.pathname.endsWith('/llms-full.txt') || url.pathname.endsWith('.md')) return;
  if (/\\/(?:[0-9a-f]{32}\\.txt|google[0-9a-f]+\\.html|BingSiteAuth\\.xml)$/i.test(url.pathname)) return;
  if (/\\/(?:formats|kicad-viewer|odb-ipc2581-viewer|gerber-viewer|3d-live-ar|faq)(?:\\/(?:index\\.(?:html|md))?)?$/i.test(url.pathname)) return;

  const scopePath = new URL('./', self.location.href).pathname;
  const isAppRoot =
    url.pathname === scopePath ||
    url.pathname === `${scopePath}index.html`;
  const isShellAsset =
    url.pathname === `${scopePath}app.js` ||
    url.pathname === `${scopePath}processor.js`;
  const isNavigate = req.mode === 'navigate';

  // Atomic cache-first for precached app shell: consistent offline version until user installs update
  if (isAppRoot || isShellAsset) {
    event.respondWith(
      caches.open(SHELL_CACHE_NAME).then(async (cache) => {
        const cached =
          (await cache.match(req, { ignoreSearch: true })) ||
          (isAppRoot
            ? (await cache.match('./')) || (await cache.match('./index.html'))
            : null);
        if (cached) {
          return cached.redirected ? toNonRedirectedResponse(cached) : cached;
        }
        try {
          const resp = await fetch(req);
          if (resp && resp.ok && resp.type === 'basic' && !resp.redirected) {
            await cache.put(req, resp.clone()).catch(() => {});
          }
          return resp;
        } catch (_) {
          const fallback = isAppRoot ? (await cache.match('./')) || (await cache.match('./index.html')) : null;
          return fallback ? toNonRedirectedResponse(fallback) : Response.error();
        }
      })
    );
    return;
  }

  // Non-root navigations (including unknown paths): network-first so server 404.html is preserved
  if (isNavigate) {
    event.respondWith(
      fetch(req).catch(async () => {
        const cache = await caches.open(SHELL_CACHE_NAME);
        const fallback = (await cache.match('./')) || (await cache.match('./index.html'));
        return fallback ? toNonRedirectedResponse(fallback) : Response.error();
      })
    );
    return;
  }

  // Cache-first for allowlisted static vendor assets, how-to guides, icons, self-hosted fonts, and license texts
  const isStaticAsset = /\\.(?:js|mjs|css|svg|png|jpe?g|webp|ico|webmanifest|woff2|txt)$/i.test(url.pathname) || /(?:^|\\/)LICENSE$/i.test(url.pathname);
  if (!isStaticAsset) return;
  const relPath = url.pathname.startsWith(scopePath) ? url.pathname.slice(scopePath.length) : url.pathname.replace(/^\\/+/, '');
  const isVendorAsset = relPath.startsWith('vendor/') || relPath.startsWith('howto/');
  const targetCacheName = isVendorAsset ? VENDOR_CACHE_NAME : SHELL_CACHE_NAME;
  event.respondWith(
    caches.open(targetCacheName).then(async (cache) => {
      const cached = await cache.match(req, { ignoreSearch: true });
      if (cached) {
        return cached.redirected ? toNonRedirectedResponse(cached) : cached;
      }
      try {
        const resp = await fetch(req);
        if (resp && resp.ok && resp.type === 'basic' && !resp.redirected) {
          await cache.put(req, resp.clone()).catch(() => {});
        }
        return resp;
      } catch (_) {
        return Response.error();
      }
    })
  );
});
"""


_JS_REGEX_KEYWORDS = frozenset({
    "return", "throw", "case", "delete", "void", "typeof", "in",
    "instanceof", "new", "else", "do", "yield", "await", "of",
})


def _minify_css(css: str) -> str:
    """Strip CSS comments and collapse unnecessary whitespace while preserving strings and calc()."""
    out: list[str] = []
    n = len(css)
    i = 0
    in_str: str | None = None
    while i < n:
        ch = css[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(css[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_str = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and css[i + 1] == "*":
            end = css.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        if ch.isspace():
            while i + 1 < n and css[i + 1].isspace():
                i += 1
            if out and out[-1] not in (" ", "{", "}", ";", ",", ":"):
                out.append(" ")
            i += 1
            continue
        if ch in ("{", "}", ";", ","):
            while out and out[-1] == " ":
                out.pop()
            out.append(ch)
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out).strip()


def _minify_js(js: str) -> str:
    """Safely strip JS comments and indentation using a lexical state machine (preserves newlines for ASI)."""
    out: list[str] = []
    n = len(js)
    i = 0
    can_regex = True
    # Stack of brace depths for template literal ${...} interpolation
    tmpl_brace_stack: list[int] = []
    brace_depth = 0
    prev_word = ""
    prev_two = ""

    def _is_ident_start(c: str) -> bool:
        return c.isalpha() or c in ("_", "$")

    def _is_ident_part(c: str) -> bool:
        return c.isalnum() or c in ("_", "$")

    def _scan_template_body(idx: int) -> tuple[int, bool]:
        """Scan template literal characters starting after ` or }. Returns (next_idx, entered_expr)."""
        while idx < n:
            c = js[idx]
            out.append(c)
            if c == "\\" and idx + 1 < n:
                out.append(js[idx + 1])
                idx += 2
                continue
            if c == "$" and idx + 1 < n and js[idx + 1] == "{":
                out.append("{")
                return idx + 2, True
            if c == "`":
                return idx + 1, False
            idx += 1
        return idx, False

    while i < n:
        ch = js[i]

        # Line / block comments
        if ch == "/" and i + 1 < n:
            nxt = js[i + 1]
            if nxt == "/":
                nl = js.find("\n", i + 2)
                if nl < 0:
                    break
                i = nl
                continue
            if nxt == "*":
                end = js.find("*/", i + 2)
                if end < 0:
                    break
                comment_body = js[i + 2:end]
                i = end + 2
                if "\n" in comment_body:
                    out.append("\n")
                    can_regex = True
                elif out and not out[-1].isspace() and i < n and _is_ident_part(js[i]):
                    out.append(" ")
                continue
            if can_regex:
                out.append(ch)
                i += 1
                in_class = False
                while i < n:
                    rc = js[i]
                    out.append(rc)
                    if rc == "\\" and i + 1 < n:
                        out.append(js[i + 1])
                        i += 2
                        continue
                    if rc == "[":
                        in_class = True
                    elif rc == "]" and in_class:
                        in_class = False
                    elif rc == "/" and not in_class:
                        i += 1
                        while i < n and js[i].isalpha():
                            out.append(js[i])
                            i += 1
                        break
                    elif rc == "\n":
                        i += 1
                        break
                    i += 1
                can_regex = False
                prev_word = ""
                prev_two = ""
                continue

        # Strings
        if ch in ("'", '"'):
            q = ch
            out.append(ch)
            i += 1
            while i < n:
                sc = js[i]
                out.append(sc)
                if sc == "\\" and i + 1 < n:
                    out.append(js[i + 1])
                    i += 2
                    continue
                i += 1
                if sc == q:
                    break
            can_regex = False
            prev_word = ""
            prev_two = ""
            continue

        # Template literal start
        if ch == "`":
            out.append("`")
            i, entered = _scan_template_body(i + 1)
            if entered:
                brace_depth += 1
                tmpl_brace_stack.append(brace_depth)
                can_regex = True
            else:
                can_regex = False
            prev_word = ""
            prev_two = ""
            continue

        # Horizontal whitespace (keep only when needed to separate adjacent tokens)
        if ch in (" ", "\t", "\r"):
            while i + 1 < n and js[i + 1] in (" ", "\t", "\r"):
                i += 1
            nxt_idx = i + 1
            if out and out[-1] not in ("\n", " ") and nxt_idx < n:
                nxt_ch = js[nxt_idx]
                if nxt_ch != "\n":
                    prev_ch = out[-1][-1]
                    need_space = (
                        (_is_ident_part(prev_ch) and _is_ident_part(nxt_ch))
                        or (prev_ch.isdigit() and nxt_ch == ".")
                        or (prev_ch == nxt_ch and prev_ch in ("+", "-"))
                        or (prev_ch == "/" and nxt_ch in ("/", "*"))
                        or (nxt_ch == "/" and (prev_ch == "/" or prev_word in _JS_REGEX_KEYWORDS))
                        or (prev_ch == "<" and nxt_ch == "!")
                        or (prev_ch == "-" and nxt_ch == ">")
                    )
                    if need_space:
                        out.append(" ")
            i += 1
            continue

        # Newline (preserve for ASI, collapse blank lines, trailing spaces, and safe ; { , breaks)
        if ch == "\n":
            while out and out[-1] == " ":
                out.pop()
            if out and out[-1] != "\n" and out[-1][-1] not in (";", "{", ","):
                out.append("\n")
            i += 1
            can_regex = True
            prev_two = ""
            continue

        # Identifiers / keywords
        if _is_ident_start(ch):
            start = i
            i += 1
            while i < n and _is_ident_part(js[i]):
                i += 1
            word = js[start:i]
            out.append(word)
            can_regex = word in _JS_REGEX_KEYWORDS
            prev_word = word
            prev_two = ""
            continue

        # Numbers
        if ch.isdigit() or (ch == "." and i + 1 < n and js[i + 1].isdigit()):
            start = i
            i += 1
            while i < n and (js[i].isalnum() or js[i] in (".", "_")):
                if js[i] in ("e", "E") and i + 1 < n and js[i + 1] in ("+", "-"):
                    i += 2
                    continue
                i += 1
            out.append(js[start:i])
            can_regex = False
            prev_word = ""
            prev_two = ""
            continue

        # Braces (including template interpolation exit)
        if ch == "{":
            brace_depth += 1
            out.append(ch)
            i += 1
            can_regex = True
            prev_word = ""
            prev_two = ""
            continue

        if ch == "}":
            if tmpl_brace_stack and brace_depth == tmpl_brace_stack[-1]:
                tmpl_brace_stack.pop()
                brace_depth -= 1
                out.append("}")
                i, entered = _scan_template_body(i + 1)
                if entered:
                    brace_depth += 1
                    tmpl_brace_stack.append(brace_depth)
                    can_regex = True
                else:
                    can_regex = False
                prev_word = ""
                prev_two = ""
                continue
            brace_depth = max(0, brace_depth - 1)
            out.append(ch)
            i += 1
            can_regex = True
            prev_word = ""
            prev_two = ""
            continue

        # Multi-char operators (++ / -- / =>)
        two = js[i:i + 2]
        if two in ("++", "--"):
            out.append(two)
            i += 2
            can_regex = False
            prev_word = ""
            prev_two = two
            continue
        if two == "=>":
            out.append(two)
            i += 2
            can_regex = True
            prev_word = ""
            prev_two = two
            continue

        out.append(ch)
        i += 1
        prev_word = ""
        prev_two = ""
        can_regex = ch not in (")", "]")

    return "".join(out).strip()


def _minify_html(html: str) -> str:
    """Minify HTML by compressing <style> CSS, stripping non-header comments, and trimming line indentation."""
    header_comment = ""
    stripped = html.lstrip()
    if stripped.startswith("<!--"):
        end = stripped.find("-->")
        if end >= 0:
            header_comment = stripped[:end + 3] + "\n"
            html = stripped[end + 3:]

    # Extract <style>...</style> and <pre>/<textarea>/<script> blocks safely
    placeholders: list[str] = []

    def _stash(val: str) -> str:
        idx = len(placeholders)
        placeholders.append(val)
        return f"__XPROBE_HTML_BLK_{idx}__"

    def _repl_style(m: re.Match[str]) -> str:
        return _stash(f"{m.group(1)}{_minify_css(m.group(2))}{m.group(3)}")

    def _repl_keep(m: re.Match[str]) -> str:
        return _stash(m.group(0))

    html = re.sub(r"(<style\b[^>]*>)([\s\S]*?)(</style>)", _repl_style, html, flags=re.IGNORECASE)
    html = re.sub(r"<(pre|textarea|script)\b[^>]*>[\s\S]*?</\1>", _repl_keep, html, flags=re.IGNORECASE)
    html = re.sub(r"<!--[\s\S]*?-->", "", html)
    lines = [ln.strip() for ln in html.splitlines()]
    compact = "\n".join(ln for ln in lines if ln)
    for idx, val in enumerate(placeholders):
        compact = compact.replace(f"__XPROBE_HTML_BLK_{idx}__", val)
    return header_comment + compact + "\n"


def _build_pdf_filemode_bytes(version: str = APP_VERSION) -> bytes:
    """Build the classic-script PDF.js bundle in memory for file:// installers only."""
    pdf_lib_src = (VENDOR_DIR / "pdf.min.mjs").read_text(encoding="utf-8")
    pdf_worker_src = (VENDOR_DIR / "pdf.worker.min.mjs").read_text(encoding="utf-8")
    return (
        _js_header_comment(version)
        + f"window.__PDFJS_LIB_SRC__ = {json.dumps(pdf_lib_src)};\n"
        + f"window.__PDFJS_WORKER_SRC__ = {json.dumps(pdf_worker_src)};\n"
    ).encode("utf-8")


def _pwa_readme_md(version: str = APP_VERSION) -> str:
    return _md_header_comment(version) + f"""# xprobe (Offline Web App)

Installable web app for offline Schematic, PCB, 3D model, and Live AR cross-probing.
All runtime files (`pdf.js`, `opencv.js`, `ar_engine.js`, `processor.js`, fonts, and icons) are bundled so xprobe operates offline with no background server and no console window.

## 1. Web Install (HTTPS)

Host the static `viewer/` folder on an HTTPS static host (Cloudflare Pages, Netlify, Vercel, or an internal HTTPS server):

- **Desktop (Chrome or Edge):** Open the URL and click **Install app**.
- **Desktop (Safari on macOS):** Open the URL and click **File → Add to Dock**.
- **Android (Chrome or Edge):** Open the URL and tap **Install app** (or **Menu → Install app**).
- **iPhone or iPad (Safari):** Open the URL and tap **Share → Add to Home Screen**.

The Service Worker caches all files on the first load.

## 2. Offline Install (Single-File Installers)

Self-contained installers are available on GitHub Releases (or built locally into `release/{version}/`):

- **macOS:** Open `Install_xprobe.dmg` and double-click `Install xprobe.app` (installs native `WKWebView` app to `~/Applications/xprobe.app`).
- **Windows:** Double-click `Install_xprobe.vbs` (installs to `%LOCALAPPDATA%\\xprobe\\` with Desktop and Start Menu shortcuts).
- **Linux:** Run `./Install_xprobe.sh` (installs to `~/.local/share/xprobe/` with Desktop and Application Menu entries).
- **Android:** Tap `Install_xprobe.apk` on your device (set **Install unknown apps** to ON if the OS asks).
- **iPhone or iPad:** Open `Install_xprobe.mobileconfig`, tap **Allow**, then open **Settings → Profile Downloaded → Install**.

## Privacy

xprobe parses all opened files (schematics, PCB outputs, BOM spreadsheets, netlists, and 3D models) in local device memory (RAM). xprobe does not upload files to a remote server. Use **Settings → Clear Local Data** to erase local session data and cache.
"""


def render_standalone_pwa_js(version: str = APP_VERSION, build: str = "__APP_BUILD__") -> str:
    """Render the externalized ./app.js script for the strict-CSP PWA."""
    body = (
        "window.__STANDALONE_PWA__ = true;\n"
        + f"window.__APP_VERSION__ = {json.dumps(version)};\n"
        + f"window.__APP_BUILD__ = {json.dumps(build)};\n"
        + "window.__CROSSPROBE_DATA__ = null;\n\n"
        + CROSSPROBE_JS.strip()
        + "\n\n"
        + GEMINI_SHELL_JS.strip()
    )
    return _js_header_comment(version) + _minify_js(body) + "\n"


def render_standalone_viewer_html(
    dataset: dict[str, Any] | None,
    title: str | None = None,
    *,
    pwa: bool = False,
    version: str = APP_VERSION,
) -> str:
    """Render a standalone full-screen SCH <-> PCB viewer HTML page."""
    doc_title = title or STANDALONE_VIEWER_TITLE
    active_panel = CROSSPROBE_PANEL_HTML.replace(
        '<section id="panel-cross-probe" class="panel" role="tabpanel">',
        '<section id="panel-cross-probe" class="panel active" role="tabpanel">',
        1,
    )
    json_str = (
        json.dumps(dataset, separators=(",", ":")).replace("</", "<\\/")
        if dataset is not None
        else "null"
    )
    if pwa and dataset is None:
        viewer_scripts = '<script src="./app.js" defer></script>'
    else:
        pwa_flag = "true" if pwa else "false"
        viewer_scripts = (
            f"<script>window.__STANDALONE_PWA__ = {pwa_flag}; window.__APP_VERSION__ = {json.dumps(version)}; window.__APP_BUILD__ = \"\"; window.__CROSSPROBE_DATA__ = {json_str};</script>\n"
            f"<script>\n{CROSSPROBE_JS.strip()}\n</script>\n"
            f"<script>\n{GEMINI_SHELL_JS.strip()}\n</script>"
        )
    if not LICENSE_PATH.is_file():
        raise FileNotFoundError(f"Missing required license file: {LICENSE_PATH}")
    if not THIRD_PARTY_LICENSES_PATH.is_file():
        raise FileNotFoundError(f"Missing required third-party license file: {THIRD_PARTY_LICENSES_PATH}")
    apache_license_text = LICENSE_PATH.read_text(encoding="utf-8").rstrip()
    third_party_licenses_text = THIRD_PARTY_LICENSES_PATH.read_text(encoding="utf-8").rstrip()
    meta_csp_tag = _PWA_META_CSP_TAG if (pwa and dataset is None) else ""
    rendered = (
        STANDALONE_VIEWER_TEMPLATE
        .replace("__HTML_HEADER_COMMENT__", _html_header_comment(version))
        .replace("__META_CSP_TAG__", meta_csp_tag)
        .replace("__TITLE__", html_escape(doc_title))
        .replace("__PWA_HEAD_TAGS__", _pwa_head_tags(version=version) if pwa else "")
        .replace("__PWA_NOSCRIPT_FALLBACK__", _pwa_noscript_fallback(version=version) if pwa else "")
        .replace("__HOWTO_TAB_FAQ__", render_howto_faq_tab_html())
        .replace("__HOWTO_TABS_AFTER_HOTKEYS__", render_howto_tabs_after_hotkeys_html())
        .replace("__HOWTO_PANEL_FAQ__", render_howto_faq_panel_html())
        .replace("__HOWTO_PANELS_AFTER_HOTKEYS__", render_howto_panels_after_hotkeys_html())
        .replace("__APP_VERSION__", html_escape(version))
        .replace("__CROSSPROBE_CSS__", CROSSPROBE_CSS.strip())
        .replace("__CROSSPROBE_PANEL_HTML__", active_panel.strip())
        .replace("__VIEWER_SCRIPTS__", viewer_scripts)
        .replace("__OFFLINE_APACHE_LICENSE_TEXT__", html_escape(apache_license_text, quote=False))
        .replace("__OFFLINE_THIRD_PARTY_LICENSES_TEXT__", html_escape(third_party_licenses_text, quote=False))
    )
    return _minify_html(rendered) if (pwa and dataset is None) else rendered


_SITE_VERIFICATION_FILE_RE = re.compile(
    r"^(?:[0-9a-f]{32}\.txt|google[0-9a-f]+\.html|BingSiteAuth\.xml)$",
    re.IGNORECASE,
)


def _is_site_verification_file(rel: str) -> bool:
    """Return True for domain-specific search-engine verification files excluded from public releases."""
    return bool(_SITE_VERIFICATION_FILE_RE.fullmatch(rel))


def _iter_viewer_files(viewer_dir: Path) -> list[tuple[Path, str]]:
    """Return deterministically sorted (absolute_path, posix_rel_path) pairs under viewer_dir."""
    items: list[tuple[Path, str]] = []
    for fp in sorted(viewer_dir.rglob("*")):
        if fp.is_file() and not fp.name.startswith("."):
            items.append((fp, fp.relative_to(viewer_dir).as_posix()))
    return items


def _compile_macos_viewer_binary(
    src_dir: Path,
    out_bin: Path,
    *,
    deployment_target: str = "11.0",
) -> Path | None:
    """Compile source/macos_template/src/*.m into a universal arm64 + x86_64 Mach-O binary on macOS."""
    if sys.platform != "darwin":
        return None
    clang_bin = shutil.which("clang")
    lipo_bin = shutil.which("lipo")
    if not clang_bin or not lipo_bin:
        return None
    sources = sorted(p for p in src_dir.glob("*.m") if p.is_file())
    if not sources:
        raise FileNotFoundError(f"No Objective-C source files found in {src_dir}")

    out_bin.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xprobe_macos_bin_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        slices: list[Path] = []
        for arch in ("arm64", "x86_64"):
            slice_bin = tmp_path / f"SCH-PCB Viewer.{arch}"
            cmd = [
                clang_bin,
                "-fobjc-arc",
                "-fmodules",
                "-O2",
                "-Wall",
                "-Wextra",
                f"-mmacosx-version-min={deployment_target}",
                "-arch",
                arch,
                "-framework",
                "Cocoa",
                "-framework",
                "WebKit",
                *[str(src) for src in sources],
                "-o",
                str(slice_bin),
            ]
            subprocess.run(cmd, check=True)
            slices.append(slice_bin)

        subprocess.run(
            [lipo_bin, "-create", *[str(s) for s in slices], "-output", str(out_bin)],
            check=True,
        )
    os.chmod(out_bin, 0o755)
    return out_bin


def _write_macos_all_in_one_installer(
    viewer_dir: Path,
    out_dmg: Path,
    version: str = APP_VERSION,
    pdf_filemode_bytes: bytes | None = None,
) -> Path | None:
    """Build the self-contained macOS .app installer bundle and pack it as a standard .dmg image."""
    template_contents = MACOS_TEMPLATE_DIR / "Contents"
    template_src = MACOS_TEMPLATE_DIR / "src"
    if not template_contents.is_dir():
        return out_dmg if out_dmg.is_file() else None

    out_dmg.parent.mkdir(parents=True, exist_ok=True)
    # Remove any legacy unpacked .app bundle in the release directory
    legacy_app = out_dmg.parent / "Install xprobe.app"
    if legacy_app.exists():
        shutil.rmtree(legacy_app)

    if sys.platform != "darwin":
        return out_dmg if out_dmg.is_file() else None

    hdiutil_bin = shutil.which("hdiutil")
    clang_bin = shutil.which("clang")
    lipo_bin = shutil.which("lipo")
    if not hdiutil_bin or not clang_bin or not lipo_bin or not template_src.is_dir():
        return out_dmg if out_dmg.is_file() else None

    with tempfile.TemporaryDirectory(prefix="xprobe_macos_dmg_") as tmp_dir:
        staging_dir = Path(tmp_dir) / "dmg_root"
        staging_dir.mkdir(parents=True, exist_ok=True)
        out_app = staging_dir / "Install xprobe.app"
        dst_contents = out_app / "Contents"
        shutil.copytree(template_contents, dst_contents)

        # Compile universal arm64 + x86_64 SCH-PCB Viewer binary from checked-in Objective-C source
        compiled_bin = _compile_macos_viewer_binary(
            template_src,
            dst_contents / "Resources" / "SCH-PCB Viewer",
        )
        if compiled_bin is None:
            return out_dmg if out_dmg.is_file() else None

        # Stamp version into Info.plist and run.sh
        plist_path = dst_contents / "Info.plist"
        if plist_path.is_file():
            with plist_path.open("rb") as f:
                plist_data = plistlib.load(f)
            plist_data["CFBundleShortVersionString"] = version
            plist_data["CFBundleVersion"] = version
            plist_path.write_bytes(plistlib.dumps(plist_data, fmt=plistlib.FMT_XML))

        run_sh = dst_contents / "Resources" / "run.sh"
        if run_sh.is_file():
            txt = run_sh.read_text(encoding="utf-8")
            txt = re.sub(r"v\d+\.\d+\.\d+", f"v{version}", txt)
            txt = re.sub(
                r"(<key>CFBundle(?:Short)?Version(?:String)?</key>\s*<string>)\d+\.\d+\.\d+(</string>)",
                rf"\g<1>{version}\g<2>",
                txt,
            )
            run_sh.write_text(txt, encoding="utf-8")
            os.chmod(run_sh, 0o755)

        reset_sh = dst_contents / "Resources" / "reset-profile.sh"
        if reset_sh.is_file():
            reset_txt = reset_sh.read_text(encoding="utf-8")
            reset_txt = re.sub(r"v\d+\.\d+\.\d+", f"v{version}", reset_txt)
            reset_sh.write_text(reset_txt, encoding="utf-8")
            os.chmod(reset_sh, 0o755)

        # Embed viewer/ (plus file://-only pdf.filemode.js) and AppIcon.icns
        embedded_viewer = dst_contents / "Resources" / "viewer"
        if embedded_viewer.exists():
            shutil.rmtree(embedded_viewer)
        def _ignore_macos_extras(src: str, names: list[str]) -> set[str]:
            if Path(src).resolve() != viewer_dir.resolve():
                return set()
            return {name for name in names if _is_site_verification_file(name)}

        shutil.copytree(viewer_dir, embedded_viewer, ignore=_ignore_macos_extras)
        fm_bytes = pdf_filemode_bytes if pdf_filemode_bytes is not None else _build_pdf_filemode_bytes(version)
        fm_dst = embedded_viewer / "vendor" / "pdf.filemode.js"
        fm_dst.parent.mkdir(parents=True, exist_ok=True)
        fm_dst.write_bytes(fm_bytes)

        icns_src = viewer_dir / "icons" / "app.icns"
        if icns_src.is_file():
            shutil.copy2(icns_src, dst_contents / "Resources" / "AppIcon.icns")

        if shutil.which("codesign"):
            subprocess.run(
                ["codesign", "--force", "--deep", "--sign", "-", str(out_app)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        if out_dmg.exists():
            out_dmg.unlink()

        subprocess.run(
            [
                hdiutil_bin,
                "create",
                "-volname",
                f"Install xprobe v{version}",
                "-srcfolder",
                str(staging_dir),
                "-ov",
                "-format",
                "UDZO",
                str(out_dmg),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return out_dmg


def _write_windows_all_in_one_installer(
    viewer_dir: Path,
    out_path: Path,
    version: str = APP_VERSION,
    pdf_filemode_bytes: bytes | None = None,
) -> Path:
    """Write a self-contained single-file Windows .vbs installer (zero console, zero sibling files)."""
    fm_bytes = pdf_filemode_bytes if pdf_filemode_bytes is not None else _build_pdf_filemode_bytes(version)
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fp, rel in _iter_viewer_files(viewer_dir):
            if rel != "vendor/pdf.filemode.js" and not _is_site_verification_file(rel):
                zf.write(fp, arcname=rel)
        zf.writestr("vendor/pdf.filemode.js", fm_bytes)
    b64 = base64.b64encode(zip_buf.getvalue()).decode("ascii")
    payload_lines = [f"'{b64[i:i + 120]}" for i in range(0, len(b64), 120)]

    vbs_script = f"""' Engineered by Viktar Hryhoryeu (with Google Gemini) | v{version}
' (c) 2026 Viktar Hryhoryeu - Licensed under Apache-2.0 - contact@jackdojade.top
'
' All-in-one silent Windows installer for xprobe (Standalone Offline Web App).
' Self-contained single file: extracts all viewer assets into %LOCALAPPDATA%\\xprobe\\,
' creates Desktop & Start Menu shortcuts with custom icon, and launches with zero console window.

Option Explicit

Dim fso, shell, localAppData, installDir, profileDir
Dim iconPath, indexPath, pdfFilemodePath, resetScriptPath, indexUrl, browserExe, launchArgs
Dim desktopDir, startMenuDir, answer, resetProfileRequested, argIdx, argVal

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

resetProfileRequested = False
For argIdx = 0 To WScript.Arguments.Count - 1
    argVal = LCase(Trim(WScript.Arguments(argIdx)))
    If argVal = "--reset-profile" Or argVal = "/reset-profile" Then
        resetProfileRequested = True
    End If
Next

localAppData = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%")
If localAppData = "" Or localAppData = "%LOCALAPPDATA%" Then
    MsgBox "Cannot find %LOCALAPPDATA%.", vbCritical, "xprobe Installer"
    WScript.Quit 1
End If
installDir = fso.BuildPath(localAppData, "xprobe")
profileDir = fso.BuildPath(installDir, "profile")

If Not fso.FolderExists(installDir) Then
    fso.CreateFolder installDir
End If

' Clean previous app assets while preserving user profile folder by default
SafeDeleteSubfolder fso.BuildPath(installDir, "vendor")
SafeDeleteSubfolder fso.BuildPath(installDir, "icons")
SafeDeleteSubfolder fso.BuildPath(installDir, "howto")

' Only delete the dedicated xprobe\\profile folder when explicitly requested
If resetProfileRequested Then
    SafeResetProfileFolder installDir, profileDir
End If

' Extract embedded all-in-one ZIP payload into %LOCALAPPDATA%\\xprobe\\
If Not ExtractEmbeddedPayload(installDir) Then
    MsgBox "Cannot unpack the embedded xprobe files.", vbCritical, "xprobe Installer"
    WScript.Quit 1
End If

indexPath = fso.BuildPath(installDir, "index.html")
iconPath = fso.BuildPath(installDir, "icons\\app.ico")
pdfFilemodePath = fso.BuildPath(installDir, "vendor\\pdf.filemode.js")

' Wait briefly for Shell.Application asynchronous ZIP extraction to finish flushing files
Dim waitMs
waitMs = 0
Do While (Not (fso.FileExists(indexPath) And fso.FileExists(iconPath) And fso.FileExists(pdfFilemodePath))) And waitMs < 15000
    WScript.Sleep 100
    waitMs = waitMs + 100
Loop

If Not fso.FileExists(indexPath) Then
    MsgBox "The installation stopped before all files unpacked to:" & vbCrLf & installDir, vbCritical, "xprobe Installer"
    WScript.Quit 1
End If

indexUrl = "file:///" & Replace(Replace(indexPath, "\\", "/"), " ", "%20") & "?installed=1"

browserExe = FindChromiumBrowser()
If browserExe <> "" Then
    launchArgs = "--app=" & Chr(34) & indexUrl & Chr(34) & " --user-data-dir=" & Chr(34) & profileDir & Chr(34) & " --no-first-run --no-default-browser-check"
Else
    browserExe = indexPath
    launchArgs = ""
End If

' Write explicit profile-reset helper script into %LOCALAPPDATA%\\xprobe\\reset_profile.vbs
resetScriptPath = fso.BuildPath(installDir, "reset_profile.vbs")
WriteResetProfileHelper resetScriptPath

' Create Desktop and Start Menu shortcuts
desktopDir = shell.SpecialFolders("Desktop")
CreateAppShortcut fso.BuildPath(desktopDir, "xprobe.lnk"), browserExe, launchArgs, installDir, iconPath

startMenuDir = shell.SpecialFolders("Programs")
CreateAppShortcut fso.BuildPath(startMenuDir, "xprobe.lnk"), browserExe, launchArgs, installDir, iconPath
CreateAppShortcut fso.BuildPath(startMenuDir, "xprobe (Reset Profile).lnk"), _
                  shell.ExpandEnvironmentStrings("%SystemRoot%\\System32\\wscript.exe"), _
                  "//nologo " & Chr(34) & resetScriptPath & Chr(34), _
                  installDir, iconPath

answer = MsgBox("xprobe v{version} is installed in:" & vbCrLf & _
                installDir & vbCrLf & vbCrLf & _
                "Shortcuts are in your Desktop and Start Menu." & vbCrLf & _
                "Do you want to start xprobe?", vbYesNo + vbInformation, "xprobe Installed")

If answer = vbYes Then
    If launchArgs <> "" Then
        shell.Run Chr(34) & browserExe & Chr(34) & " " & launchArgs, 1, False
    Else
        shell.Run Chr(34) & indexPath & Chr(34), 1, False
    End If
End If

WScript.Quit 0

Sub SafeDeleteSubfolder(folderPath)
    On Error Resume Next
    If fso.FolderExists(folderPath) Then
        fso.DeleteFolder folderPath, True
    End If
    On Error GoTo 0
End Sub

Sub SafeResetProfileFolder(expectedInstallDir, targetProfileDir)
    If expectedInstallDir = "" Or targetProfileDir = "" Then Exit Sub
    If LCase(fso.GetParentFolderName(targetProfileDir)) <> LCase(expectedInstallDir) Then Exit Sub
    If LCase(fso.GetFileName(targetProfileDir)) <> "profile" Then Exit Sub
    SafeDeleteSubfolder targetProfileDir
    If fso.FolderExists(targetProfileDir) Then
        MsgBox "Cannot reset the xprobe profile folder because some files are open:" & vbCrLf & _
               targetProfileDir & vbCrLf & vbCrLf & _
               "Close all xprobe and Chromium windows. Then start the installer with --reset-profile again.", _
               vbExclamation, "xprobe Profile Reset"
    End If
End Sub

Sub WriteResetProfileHelper(helperPath)
    Dim ts
    Set ts = fso.CreateTextFile(helperPath, True)
    ts.WriteLine "Option Explicit"
    ts.WriteLine "Dim fso, shell, localAppData, installDir, profileDir, indexPath, indexUrl, browserExe, launchArgs"
    ts.WriteLine "Set fso = CreateObject(\"\"Scripting.FileSystemObject\"\")"
    ts.WriteLine "Set shell = CreateObject(\"\"WScript.Shell\"\")"
    ts.WriteLine "localAppData = shell.ExpandEnvironmentStrings(\"\"%LOCALAPPDATA%\"\")"
    ts.WriteLine "If localAppData = \"\"\"\" Or localAppData = \"\"%LOCALAPPDATA%\"\" Then WScript.Quit 1"
    ts.WriteLine "installDir = fso.BuildPath(localAppData, \"\"xprobe\"\")"
    ts.WriteLine "profileDir = fso.BuildPath(installDir, \"\"profile\"\")"
    ts.WriteLine "If LCase(fso.GetParentFolderName(profileDir)) = LCase(installDir) And LCase(fso.GetFileName(profileDir)) = \"\"profile\"\" Then"
    ts.WriteLine "    If fso.FolderExists(profileDir) Then"
    ts.WriteLine "        On Error Resume Next"
    ts.WriteLine "        fso.DeleteFolder profileDir, True"
    ts.WriteLine "        On Error GoTo 0"
    ts.WriteLine "        If fso.FolderExists(profileDir) Then"
    ts.WriteLine "            MsgBox \"\"Cannot reset the xprobe profile folder because some files are open.\"\" & vbCrLf & vbCrLf & \"\"Close all xprobe and Chromium windows. Then start xprobe (Reset Profile) again.\"\", vbExclamation, \"\"xprobe Reset Profile\"\""
    ts.WriteLine "            WScript.Quit 1"
    ts.WriteLine "        End If"
    ts.WriteLine "    End If"
    ts.WriteLine "End If"
    ts.WriteLine "indexPath = fso.BuildPath(installDir, \"\"index.html\"\")"
    ts.WriteLine "If Not fso.FileExists(indexPath) Then WScript.Quit 0"
    ts.WriteLine "indexUrl = \"\"file:///\"\" & Replace(Replace(indexPath, \"\"\\\"\", \"\"/\"\"), \"\" \"\", \"\"%20\"\") & \"\"?installed=1\"\""
    ts.WriteLine "Dim candidates, i, p"
    ts.WriteLine "candidates = Array( _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe\"\"), _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe\"\"), _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe\"\"), _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe\"\"), _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe\"\"), _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%ProgramFiles%\\BraveSoftware\\Brave-Browser\\Application\\brave.exe\"\"), _"
    ts.WriteLine "    shell.ExpandEnvironmentStrings(\"\"%LOCALAPPDATA%\\BraveSoftware\\Brave-Browser\\Application\\brave.exe\"\") _"
    ts.WriteLine ")"
    ts.WriteLine "browserExe = \"\"\"\""
    ts.WriteLine "For i = LBound(candidates) To UBound(candidates)"
    ts.WriteLine "    p = candidates(i)"
    ts.WriteLine "    If fso.FileExists(p) Then"
    ts.WriteLine "        browserExe = p"
    ts.WriteLine "        Exit For"
    ts.WriteLine "    End If"
    ts.WriteLine "Next"
    ts.WriteLine "If browserExe <> \"\"\"\" Then"
    ts.WriteLine "    launchArgs = \"\"--app=\"\" & Chr(34) & indexUrl & Chr(34) & \"\" --user-data-dir=\"\" & Chr(34) & profileDir & Chr(34) & \"\" --no-first-run --no-default-browser-check\"\""
    ts.WriteLine "    shell.Run Chr(34) & browserExe & Chr(34) & \"\" \"\" & launchArgs, 1, False"
    ts.WriteLine "Else"
    ts.WriteLine "    shell.Run Chr(34) & indexPath & Chr(34), 1, False"
    ts.WriteLine "End If"
    ts.Close
End Sub

Function ExtractEmbeddedPayload(targetDir)
    Dim ts, line, inPayload, chunks(), count, b64Text
    Dim xmlDoc, b64Node, binStream, tempZip, shellApp, srcNs, dstNs

    ExtractEmbeddedPayload = False
    inPayload = False
    count = 0
    ReDim chunks(1023)

    Set ts = fso.OpenTextFile(WScript.ScriptFullName, 1, False)
    Do Until ts.AtEndOfStream
        line = ts.ReadLine
        If line = "'__PAYLOAD_BEGIN__" Then
            inPayload = True
        ElseIf line = "'__PAYLOAD_END__" Then
            Exit Do
        ElseIf inPayload Then
            If count > UBound(chunks) Then
                ReDim Preserve chunks(UBound(chunks) * 2 + 1)
            End If
            If Left(line, 1) = "'" Then
                chunks(count) = Mid(line, 2)
            Else
                chunks(count) = line
            End If
            count = count + 1
        End If
    Loop
    ts.Close

    If count = 0 Then Exit Function
    ReDim Preserve chunks(count - 1)
    b64Text = Join(chunks, "")

    tempZip = fso.BuildPath(fso.GetSpecialFolder(2), "xprobe_install.zip")
    If fso.FileExists(tempZip) Then fso.DeleteFile tempZip, True

    Set xmlDoc = CreateObject("MSXML2.DOMDocument")
    Set b64Node = xmlDoc.createElement("b64")
    b64Node.dataType = "bin.base64"
    b64Node.Text = b64Text

    Set binStream = CreateObject("ADODB.Stream")
    binStream.Type = 1
    binStream.Open
    binStream.Write b64Node.nodeTypedValue
    binStream.SaveToFile tempZip, 2
    binStream.Close

    Set shellApp = CreateObject("Shell.Application")
    Set srcNs = shellApp.NameSpace(tempZip)
    Set dstNs = shellApp.NameSpace(targetDir)
    If (srcNs Is Nothing) Or (dstNs Is Nothing) Then Exit Function

    ' 4 = no progress dialog, 16 = Yes to All, 1024 = no error UI
    dstNs.CopyHere srcNs.Items, 4 + 16 + 1024
    WScript.Sleep 600
    On Error Resume Next
    fso.DeleteFile tempZip, True
    On Error GoTo 0
    ExtractEmbeddedPayload = True
End Function

Function FindChromiumBrowser()
    Dim candidates, i, p
    candidates = Array( _
        shell.ExpandEnvironmentStrings("%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe"), _
        shell.ExpandEnvironmentStrings("%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe"), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"), _
        shell.ExpandEnvironmentStrings("%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe"), _
        shell.ExpandEnvironmentStrings("%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe"), _
        shell.ExpandEnvironmentStrings("%ProgramFiles%\\BraveSoftware\\Brave-Browser\\Application\\brave.exe"), _
        shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\\BraveSoftware\\Brave-Browser\\Application\\brave.exe") _
    )
    For i = LBound(candidates) To UBound(candidates)
        p = candidates(i)
        If fso.FileExists(p) Then
            FindChromiumBrowser = p
            Exit Function
        End If
    Next
    FindChromiumBrowser = ""
End Function

Sub CreateAppShortcut(lnkPath, targetPath, args, workDir, icoPath)
    Dim sc
    Set sc = shell.CreateShortcut(lnkPath)
    sc.TargetPath = targetPath
    If args <> "" Then sc.Arguments = args
    sc.WorkingDirectory = workDir
    sc.Description = "xprobe - Standalone Offline Schematic <-> PCB Cross-Probe App"
    If fso.FileExists(icoPath) Then
        sc.IconLocation = icoPath & ",0"
    End If
    sc.Save
End Sub
'__PAYLOAD_BEGIN__
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    full_vbs = vbs_script + "\n".join(payload_lines) + "\n'__PAYLOAD_END__\n"
    out_path.write_bytes(full_vbs.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
    return out_path


def _write_linux_all_in_one_installer(
    viewer_dir: Path,
    out_path: Path,
    version: str = APP_VERSION,
    pdf_filemode_bytes: bytes | None = None,
) -> Path:
    """Write a self-contained single-file Linux .sh installer (zero sibling files, Terminal=false)."""
    fm_bytes = pdf_filemode_bytes if pdf_filemode_bytes is not None else _build_pdf_filemode_bytes(version)
    tar_buf = io.BytesIO()
    with tarfile.open(fileobj=tar_buf, mode="w:gz", compresslevel=9) as tf:
        for fp, rel in _iter_viewer_files(viewer_dir):
            if rel != "vendor/pdf.filemode.js" and not _is_site_verification_file(rel):
                tf.add(fp, arcname=rel)
        ti = tarfile.TarInfo("vendor/pdf.filemode.js")
        ti.size = len(fm_bytes)
        ti.mode = 0o644
        tf.addfile(ti, io.BytesIO(fm_bytes))
    b64 = base64.b64encode(tar_buf.getvalue()).decode("ascii")
    payload_lines = [b64[i:i + 120] for i in range(0, len(b64), 120)]

    sh_script = """#!/usr/bin/env bash
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v__APP_VERSION__
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
#
# All-in-one Linux installer for xprobe (Standalone Offline Web App).
# Self-contained single file: extracts all viewer assets into ~/.local/share/xprobe/,
# creates Desktop & Application Menu icons (Terminal=false), and launches with zero server.
set -euo pipefail

INSTALL_DIR="$HOME/.local/share/xprobe"
APPS_DIR="$HOME/.local/share/applications"
PROFILE_DIR="$INSTALL_DIR/profile"

mkdir -p "$INSTALL_DIR" "$APPS_DIR" "$PROFILE_DIR"
rm -rf "$INSTALL_DIR/vendor" "$INSTALL_DIR/icons" "$INSTALL_DIR/howto"

decode_base64() {
  if base64 -d </dev/null >/dev/null 2>&1; then
    base64 -d
  elif base64 --decode </dev/null >/dev/null 2>&1; then
    base64 --decode
  else
    base64 -D
  fi
}

extract_embedded_payload() {
  decode_base64 <<'__SCH_PCB_PAYLOAD_EOF__' | tar -xzf - -C "$1"
__PAYLOAD_DATA__
__SCH_PCB_PAYLOAD_EOF__
}

extract_embedded_payload "$INSTALL_DIR"

cat > "$INSTALL_DIR/launch.sh" <<'LAUNCHER'
#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$HOME/.local/share/xprobe"
URL="file://${APP_DIR}/index.html?installed=1"
PROFILE_DIR="${APP_DIR}/profile"

RESET_PROFILE=0
for arg in "$@"; do
  case "$arg" in
    --reset-profile)
      RESET_PROFILE=1
      ;;
  esac
done

if [ "$RESET_PROFILE" -eq 1 ]; then
  if [ -n "${HOME:-}" ] && [ "$PROFILE_DIR" = "${HOME}/.local/share/xprobe/profile" ] && [ ! -L "$APP_DIR" ] && [ ! -L "$PROFILE_DIR" ] && [ -d "$PROFILE_DIR" ]; then
    rm -rf -- "$PROFILE_DIR"
  fi
fi

mkdir -p "$PROFILE_DIR"

if [ "${XPROBE_NO_LAUNCH:-0}" = "1" ]; then
  exit 0
fi

for cmd in google-chrome google-chrome-stable microsoft-edge microsoft-edge-stable brave-browser chromium chromium-browser; do
  if command -v "$cmd" >/dev/null 2>&1; then
    nohup "$cmd" --app="$URL" --user-data-dir="$PROFILE_DIR" --no-first-run --no-default-browser-check >/dev/null 2>&1 &
    exit 0
  fi
done

nohup xdg-open "$URL" >/dev/null 2>&1 &
LAUNCHER
chmod +x "$INSTALL_DIR/launch.sh"

DESKTOP_ENTRY="[Desktop Entry]
Version=1.0
Type=Application
Name=xprobe
Comment=Standalone Offline Schematic <-> PCB Cross-Probe Viewer
Exec=\\"${INSTALL_DIR}/launch.sh\\"
Icon=${INSTALL_DIR}/icons/icon-512.png
Terminal=false
Categories=Development;Electronics;Engineering;
StartupNotify=true
Actions=reset-profile;

[Desktop Action reset-profile]
Name=Reset Profile
Exec=\\"${INSTALL_DIR}/launch.sh\\" --reset-profile
"

printf '%s' "$DESKTOP_ENTRY" > "$APPS_DIR/xprobe.desktop"
chmod +x "$APPS_DIR/xprobe.desktop"

if [ -d "$HOME/Desktop" ]; then
  printf '%s' "$DESKTOP_ENTRY" > "$HOME/Desktop/xprobe.desktop"
  chmod +x "$HOME/Desktop/xprobe.desktop"
  if command -v gio >/dev/null 2>&1; then
    gio set "$HOME/Desktop/xprobe.desktop" metadata::trusted true 2>/dev/null || true
  fi
fi

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" 2>/dev/null || true
fi

echo "xprobe v__APP_VERSION__ installed to $INSTALL_DIR and added to Desktop & Applications."
if [ "${XPROBE_NO_LAUNCH:-0}" != "1" ]; then
  "$INSTALL_DIR/launch.sh"
fi
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    full_sh = (
        sh_script
        .replace("__APP_VERSION__", version)
        .replace("__PAYLOAD_DATA__", "\n".join(payload_lines))
    )
    out_path.write_text(full_sh, encoding="utf-8")
    os.chmod(out_path, 0o755)
    return out_path


def _write_ios_all_in_one_mobileconfig(
    viewer_dir: Path,
    out_path: Path,
    version: str = APP_VERSION,
) -> Path:
    """Write a self-contained single-file iOS/iPadOS .mobileconfig WebClip installer."""
    index_html = (viewer_dir / "index.html").read_text(encoding="utf-8")
    app_js = (viewer_dir / "app.js").read_text(encoding="utf-8")
    processor_js = (viewer_dir / "processor.js").read_text(encoding="utf-8")
    pdf_lib_src = (viewer_dir / "vendor" / "pdf.min.mjs").read_text(encoding="utf-8")
    pdf_worker_src = (viewer_dir / "vendor" / "pdf.worker.min.mjs").read_text(encoding="utf-8")
    icon_bytes = (viewer_dir / "icons" / "apple-touch-icon.png").read_bytes()

    inlined_html = re.sub(
        r'<meta[^>]+http-equiv=["\']Content-Security-Policy["\'][^>]*>\s*',
        "",
        index_html,
        flags=re.IGNORECASE,
    )
    inlined_html = re.sub(
        r'<link[^>]+rel="(?:manifest|icon|apple-touch-icon)"[^>]*>\s*',
        "",
        inlined_html,
    )
    inlined_html = re.sub(
        r'<script[^>]+src=["\']\.\/app\.js["\'][^>]*></script>\s*',
        "",
        inlined_html,
    )
    inlined_html = inlined_html.replace(
        'content="width=device-width,initial-scale=1"',
        'content="width=device-width,initial-scale=1,viewport-fit=cover"',
        1,
    )

    def _safe_inline_js(code: str) -> str:
        return code.replace("</script", "<\\/script").replace("</SCRIPT", "<\\/SCRIPT")

    embedded_scripts = (
        "\n<script>\n"
        "window.__SCH_PCB_DESKTOP_APP__ = true;\n"
        f"{_safe_inline_js(app_js)}\n"
        "</script>\n"
        "<script>\n"
        f"window.__PDFJS_LIB_SRC__ = {_safe_inline_js(json.dumps(pdf_lib_src))};\n"
        f"window.__PDFJS_WORKER_SRC__ = {_safe_inline_js(json.dumps(pdf_worker_src))};\n"
        "</script>\n"
        "<script>\n"
        f"{_safe_inline_js(processor_js)}\n"
        "</script>\n"
    )
    if "</body>" in inlined_html:
        inlined_html = inlined_html.replace("</body>", embedded_scripts + "</body>", 1)
    else:
        inlined_html = inlined_html + embedded_scripts

    gz_bytes = gzip.compress(inlined_html.encode("utf-8"), compresslevel=9)
    gz_b64 = base64.b64encode(gz_bytes).decode("ascii")

    bootstrap_html = (
        '<!DOCTYPE html><html lang="en"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="apple-mobile-web-app-capable" content="yes">'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
        '<meta name="apple-mobile-web-app-title" content="xprobe">'
        "<title>xprobe</title>"
        "<style>"
        "html,body{margin:0;height:100%;background:#131314;color:#e3e3e3;"
        "font-family:-apple-system,BlinkMacSystemFont,system-ui,sans-serif;"
        "display:flex;align-items:center;justify-content:center;}"
        "#l{font-size:14px;opacity:.85;text-align:center;padding:24px;}"
        "</style></head><body>"
        '<div id="l">Loading xprobe…</div>'
        "<script>(async()=>{"
        "try{"
        f'const s="{gz_b64}";'
        "const bin=atob(s);const u8=new Uint8Array(bin.length);"
        "for(let i=0;i<bin.length;i++)u8[i]=bin.charCodeAt(i);"
        'const ds=new DecompressionStream("gzip");'
        "const html=await new Response(new Blob([u8]).stream().pipeThrough(ds)).text();"
        "document.open();document.write(html);document.close();"
        '}catch(e){document.getElementById("l").textContent="Failed to launch xprobe: "+(e&&e.message||e);}'
        "})();</script></body></html>"
    )
    data_url = "data:text/html;charset=UTF-8;base64," + base64.b64encode(
        bootstrap_html.encode("utf-8")
    ).decode("ascii")

    ns = uuid.UUID("7f3b5c1a-4b2e-4f9d-9a81-202600001002")
    profile = {
        "PayloadContent": [
            {
                "FullScreen": True,
                "Icon": icon_bytes,
                "IgnoreManifestScope": True,
                "IsRemovable": True,
                "Label": "xprobe",
                "PayloadDescription": f"Standalone Offline Schematic <-> PCB Cross-Probe Viewer (v{version})",
                "PayloadDisplayName": "xprobe",
                "PayloadIdentifier": "top.jackdojade.xprobe.webclip",
                "PayloadOrganization": "Viktar Hryhoryeu",
                "PayloadType": "com.apple.webClip.managed",
                "PayloadUUID": str(uuid.uuid5(ns, "webclip-v1")),
                "PayloadVersion": 1,
                "Precomposed": True,
                "URL": data_url,
            }
        ],
        "PayloadDescription": (
            "Installs the standalone offline xprobe web app onto your Home Screen. "
            "An internet connection or server is not necessary."
        ),
        "PayloadDisplayName": "xprobe (Offline App)",
        "PayloadIdentifier": "top.jackdojade.xprobe.profile",
        "PayloadOrganization": "Viktar Hryhoryeu",
        "PayloadRemovalDisallowed": False,
        "PayloadType": "Configuration",
        "PayloadUUID": str(uuid.uuid5(ns, "profile-v1")),
        "PayloadVersion": 1,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(plistlib.dumps(profile, fmt=plistlib.FMT_XML, sort_keys=True))
    return out_path


def _find_android_sdk() -> tuple[Path, Path, Path] | None:
    """Locate (build_tools_dir, android_jar, java_javac) if an Android SDK is available."""
    candidates: list[Path] = []
    for env_key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(Path(val))
    candidates.extend([
        Path.home() / "Library" / "Android" / "sdk",
        Path.home() / "Android" / "Sdk",
        Path("/opt/android-sdk"),
    ])
    javac = shutil.which("javac")
    keytool = shutil.which("keytool")
    if not javac or not keytool:
        return None
    for sdk in candidates:
        bt_root = sdk / "build-tools"
        pl_root = sdk / "platforms"
        if not (bt_root.is_dir() and pl_root.is_dir()):
            continue
        bt_dirs = sorted(
            [
                d for d in bt_root.iterdir()
                if d.is_dir()
                and (d / "aapt2").is_file()
                and (d / "d8").is_file()
                and (d / "zipalign").is_file()
                and (d / "apksigner").is_file()
            ],
            reverse=True,
        )
        jars = sorted(
            [p / "android.jar" for p in pl_root.iterdir() if (p / "android.jar").is_file()],
            reverse=True,
        )
        if bt_dirs and jars:
            return bt_dirs[0], jars[0], Path(javac)
    return None


def _write_android_all_in_one_apk(
    viewer_dir: Path,
    out_path: Path,
    version: str = APP_VERSION,
) -> Path | None:
    """Build a signed, self-contained native Android APK wrapping the offline viewer in WebView.

    Signing keystore credentials are read from environment variables or an untracked
    local `.env` file. `ANDROID_KEYSTORE_PASS` is required; `ANDROID_KEYSTORE_PATH`
    and `ANDROID_KEYSTORE_ALIAS` are optional overrides. Keystore files (`*.jks`)
    and `.env` are gitignored.
    """
    sdk_info = _find_android_sdk()
    if sdk_info is None:
        return out_path if out_path.is_file() else None
    build_tools, android_jar, javac_bin = sdk_info
    keytool_bin = shutil.which("keytool") or "keytool"

    local_env = _load_local_env()
    ks_path_raw = os.environ.get("ANDROID_KEYSTORE_PATH") or local_env.get("ANDROID_KEYSTORE_PATH")
    keystore_path = Path(ks_path_raw).expanduser() if ks_path_raw else (VENDOR_DIR / "android-release.jks")
    ks_pass = os.environ.get("ANDROID_KEYSTORE_PASS") or local_env.get("ANDROID_KEYSTORE_PASS")
    if not ks_pass:
        raise RuntimeError(
            "ANDROID_KEYSTORE_PASS is required to sign the Android APK. "
            "Set it in the environment or an untracked .env file, or pass --skip-apk."
        )
    ks_alias = os.environ.get("ANDROID_KEYSTORE_ALIAS") or local_env.get("ANDROID_KEYSTORE_ALIAS") or "schpcbviewer"

    if not keystore_path.is_file():
        keystore_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                keytool_bin,
                "-genkeypair",
                "-v",
                "-keystore", str(keystore_path),
                "-storepass", ks_pass,
                "-keypass", ks_pass,
                "-alias", ks_alias,
                "-keyalg", "RSA",
                "-keysize", "2048",
                "-validity", "10000",
                "-dname", "CN=xprobe, OU=Hardware Engineering, O=Viktar Hryhoryeu, C=US",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    pkg = "top.jackdojade.schpcbviewer"
    ver_code = _version_code(version)
    manifest_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{pkg}"
    android:versionCode="{ver_code}"
    android:versionName="{version}">

    <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="35" />

    <uses-permission android:name="android.permission.CAMERA" />
    <uses-feature android:name="android.hardware.camera" android:required="false" />
    <uses-feature android:name="android.hardware.camera.autofocus" android:required="false" />
    <uses-feature android:name="android.hardware.camera.flash" android:required="false" />

    <application
        android:allowBackup="false"
        android:hardwareAccelerated="true"
        android:icon="@mipmap/ic_launcher"
        android:label="xprobe"
        android:theme="@android:style/Theme.NoTitleBar">

        <activity
            android:name=".MainActivity"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|smallestScreenSize|uiMode"
            android:exported="true"
            android:launchMode="singleTask">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""

    main_activity_java = f"""package {pkg};

import android.Manifest;
import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.webkit.CookieManager;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

public class MainActivity extends Activity {{
    private static final String APP_HOST = "appassets.androidplatform.net";
    private static final String START_URL = "https://" + APP_HOST + "/index.html?installed=1";
    private static final int FILE_CHOOSER_REQUEST_CODE = 1001;
    private static final int CAMERA_PERMISSION_REQUEST_CODE = 1002;

    private WebView webView;
    private ValueCallback<Uri[]> pendingFileCallback;
    private PermissionRequest pendingWebPermissionRequest;

    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);

        Window window = getWindow();
        window.setStatusBarColor(Color.parseColor("#131314"));
        window.setNavigationBarColor(Color.parseColor("#131314"));

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#131314"));
        root.setOnApplyWindowInsetsListener((v, insets) -> {{
            if (Build.VERSION.SDK_INT >= 30) {{
                android.graphics.Insets sys = insets.getInsets(WindowInsets.Type.systemBars());
                v.setPadding(sys.left, sys.top, sys.right, sys.bottom);
            }} else {{
                v.setPadding(
                    insets.getSystemWindowInsetLeft(),
                    insets.getSystemWindowInsetTop(),
                    insets.getSystemWindowInsetRight(),
                    insets.getSystemWindowInsetBottom()
                );
            }}
            return insets;
        }});

        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#131314"));
        root.addView(webView, new FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.MATCH_PARENT
        ));
        setContentView(root);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setUseWideViewPort(true);
        settings.setLoadWithOverviewMode(true);
        settings.setSupportZoom(true);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        settings.setMediaPlaybackRequiresUserGesture(false);

        CookieManager cookieManager = CookieManager.getInstance();
        cookieManager.setAcceptCookie(false);
        cookieManager.setAcceptThirdPartyCookies(webView, false);
        cookieManager.removeAllCookies(null);

        webView.setWebViewClient(new WebViewClient() {{
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {{
                Uri uri = request != null ? request.getUrl() : null;
                if (isTrustedAppOrigin(uri)) {{
                    return serveLocalAsset(uri.getPath());
                }}
                return makeErrorResponse(403, "Blocked");
            }}

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {{
                Uri uri = request != null ? request.getUrl() : null;
                if (isTrustedAppOrigin(uri)) {{
                    return false;
                }}
                if (uri != null) {{
                    String scheme = uri.getScheme();
                    if ("http".equalsIgnoreCase(scheme)
                            || "https".equalsIgnoreCase(scheme)
                            || "mailto".equalsIgnoreCase(scheme)) {{
                        try {{
                            startActivity(new Intent(Intent.ACTION_VIEW, uri));
                        }} catch (Exception ignored) {{
                        }}
                    }}
                }}
                return true;
            }}
        }});

        webView.setWebChromeClient(new WebChromeClient() {{
            @Override
            public void onPermissionRequest(final PermissionRequest request) {{
                runOnUiThread(() -> {{
                    if (request == null) return;
                    if (!isTrustedAppOrigin(request.getOrigin())) {{
                        request.deny();
                        return;
                    }}
                    String[] res = request.getResources();
                    boolean wantsVideo = false;
                    if (res != null) {{
                        for (String r : res) {{
                            if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r)) {{
                                wantsVideo = true;
                                break;
                            }}
                        }}
                    }}
                    if (!wantsVideo) {{
                        request.deny();
                        return;
                    }}
                    if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {{
                        request.grant(new String[]{{PermissionRequest.RESOURCE_VIDEO_CAPTURE}});
                    }} else {{
                        if (pendingWebPermissionRequest != null) {{
                            try {{ pendingWebPermissionRequest.deny(); }} catch (Exception ignored) {{}}
                        }}
                        pendingWebPermissionRequest = request;
                        requestPermissions(new String[]{{Manifest.permission.CAMERA}}, CAMERA_PERMISSION_REQUEST_CODE);
                    }}
                }});
            }}

            @Override
            public boolean onShowFileChooser(
                WebView view,
                ValueCallback<Uri[]> filePathCallback,
                FileChooserParams fileChooserParams
            ) {{
                if (pendingFileCallback != null) {{
                    pendingFileCallback.onReceiveValue(null);
                    pendingFileCallback = null;
                }}
                pendingFileCallback = filePathCallback;

                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                try {{
                    startActivityForResult(
                        Intent.createChooser(intent, "Select SCH PDF, ODB++, BOM & Netlist"),
                        FILE_CHOOSER_REQUEST_CODE
                    );
                    return true;
                }} catch (Exception e) {{
                    pendingFileCallback = null;
                    return false;
                }}
            }}
        }});

        if (savedInstanceState != null) {{
            webView.restoreState(savedInstanceState);
        }} else {{
            webView.loadUrl(START_URL);
        }}
    }}

    private static boolean isTrustedAppOrigin(Uri origin) {{
        if (origin == null) {{
            return false;
        }}
        int port = origin.getPort();
        return "https".equalsIgnoreCase(origin.getScheme())
            && APP_HOST.equalsIgnoreCase(origin.getHost())
            && (port == -1 || port == 443);
    }}

    private WebResourceResponse serveLocalAsset(String rawPath) {{
        String rel = (rawPath == null || rawPath.isEmpty() || "/".equals(rawPath))
            ? "index.html"
            : rawPath.replaceAll("^/+", "");
        if (rel.contains("..") || rel.contains("\\\\")) {{
            return makeErrorResponse(403, "Forbidden");
        }}
        String assetPath = "viewer/" + rel;
        try {{
            InputStream stream = getAssets().open(assetPath);
            String mime = guessMimeType(rel);
            String encoding = isTextMime(mime) ? "UTF-8" : null;
            Map<String, String> headers = new HashMap<>();
            headers.put("Access-Control-Allow-Origin", "https://" + APP_HOST);
            headers.put("Cache-Control", "no-cache");
            headers.put("X-Content-Type-Options", "nosniff");
            headers.put("Referrer-Policy", "no-referrer");
            headers.put("Permissions-Policy", "camera=(self), microphone=(), geolocation=(), payment=(), usb=(), bluetooth=()");
            headers.put("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; media-src 'self' blob:; worker-src 'self' blob:; connect-src 'self' data: blob:; font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'");
            return new WebResourceResponse(mime, encoding, 200, "OK", headers, stream);
        }} catch (IOException e) {{
            return makeErrorResponse(404, "Not Found");
        }}
    }}

    private WebResourceResponse makeErrorResponse(int code, String reason) {{
        return new WebResourceResponse(
            "text/plain",
            "UTF-8",
            code,
            reason,
            new HashMap<>(),
            new ByteArrayInputStream(reason.getBytes(StandardCharsets.UTF_8))
        );
    }}

    private static String guessMimeType(String path) {{
        String p = path.toLowerCase();
        if (p.endsWith(".html") || p.endsWith(".htm")) return "text/html";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "application/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".webmanifest")) return "application/manifest+json";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".webp")) return "image/webp";
        if (p.endsWith(".ico")) return "image/x-icon";
        if (p.endsWith(".txt") || p.equals("license") || p.endsWith("/license")) return "text/plain";
        return "application/octet-stream";
    }}

    private static boolean isTextMime(String mime) {{
        return mime.startsWith("text/")
            || mime.equals("application/javascript")
            || mime.equals("application/json")
            || mime.equals("application/manifest+json")
            || mime.equals("image/svg+xml");
    }}

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {{
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == CAMERA_PERMISSION_REQUEST_CODE && pendingWebPermissionRequest != null) {{
            PermissionRequest req = pendingWebPermissionRequest;
            pendingWebPermissionRequest = null;
            boolean granted = grantResults != null && grantResults.length > 0
                && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            if (granted && isTrustedAppOrigin(req.getOrigin())) {{
                req.grant(new String[]{{PermissionRequest.RESOURCE_VIDEO_CAPTURE}});
            }} else {{
                req.deny();
            }}
        }}
    }}

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {{
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == FILE_CHOOSER_REQUEST_CODE && pendingFileCallback != null) {{
            Uri[] results = null;
            if (resultCode == Activity.RESULT_OK && data != null) {{
                ClipData clipData = data.getClipData();
                if (clipData != null && clipData.getItemCount() > 0) {{
                    results = new Uri[clipData.getItemCount()];
                    for (int i = 0; i < clipData.getItemCount(); i++) {{
                        results[i] = clipData.getItemAt(i).getUri();
                    }}
                }} else if (data.getData() != null) {{
                    results = new Uri[]{{data.getData()}};
                }}
            }}
            pendingFileCallback.onReceiveValue(results);
            pendingFileCallback = null;
        }}
    }}

    @Override
    protected void onSaveInstanceState(Bundle outState) {{
        super.onSaveInstanceState(outState);
        if (webView != null) {{
            webView.saveState(outState);
        }}
    }}

    @Override
    public void onBackPressed() {{
        if (webView != null && webView.canGoBack()) {{
            webView.goBack();
        }} else {{
            super.onBackPressed();
        }}
    }}
}}
"""

    with tempfile.TemporaryDirectory(prefix="sch_pcb_apk_") as tmp_str:
        tmp = Path(tmp_str)
        res_dir = tmp / "res"
        mipmap_xxhdpi = res_dir / "mipmap-xxhdpi"
        mipmap_xxxhdpi = res_dir / "mipmap-xxxhdpi"
        mipmap_xxhdpi.mkdir(parents=True)
        mipmap_xxxhdpi.mkdir(parents=True)
        shutil.copy2(viewer_dir / "icons" / "icon-192.png", mipmap_xxhdpi / "ic_launcher.png")
        shutil.copy2(viewer_dir / "icons" / "icon-512.png", mipmap_xxxhdpi / "ic_launcher.png")

        assets_viewer = tmp / "assets" / "viewer"
        assets_viewer.mkdir(parents=True)
        skip_rels = {"_headers", "version.json", "vendor/pdf.filemode.js", "icons/app.icns", "icons/app.ico", "README.md"}
        for fp, rel in _iter_viewer_files(viewer_dir):
            if rel in skip_rels or _is_site_verification_file(rel):
                continue
            dst = assets_viewer / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp, dst)

        manifest_path = tmp / "AndroidManifest.xml"
        manifest_path.write_text(manifest_xml, encoding="utf-8")

        src_dir = tmp / "src" / "top" / "jackdojade" / "schpcbviewer"
        src_dir.mkdir(parents=True)
        (src_dir / "MainActivity.java").write_text(main_activity_java, encoding="utf-8")

        gen_dir = tmp / "gen"
        obj_dir = tmp / "obj"
        dex_dir = tmp / "dex"
        res_flat = tmp / "res.zip"
        unsigned_apk = tmp / "unsigned.apk"
        aligned_apk = tmp / "aligned.apk"
        gen_dir.mkdir()
        obj_dir.mkdir()
        dex_dir.mkdir()

        aapt2 = str(build_tools / "aapt2")
        d8 = str(build_tools / "d8")
        zipalign = str(build_tools / "zipalign")
        apksigner = str(build_tools / "apksigner")

        subprocess.run([aapt2, "compile", "--dir", str(res_dir), "-o", str(res_flat)], check=True)
        subprocess.run(
            [
                aapt2,
                "link",
                "-o", str(unsigned_apk),
                "-I", str(android_jar),
                "--manifest", str(manifest_path),
                "--java", str(gen_dir),
                "-A", str(tmp / "assets"),
                str(res_flat),
            ],
            check=True,
        )

        java_files = [str(p) for p in src_dir.rglob("*.java")] + [str(p) for p in gen_dir.rglob("*.java")]
        subprocess.run(
            [
                str(javac_bin),
                "--release", "11",
                "-classpath", str(android_jar),
                "-d", str(obj_dir),
                *java_files,
            ],
            check=True,
        )

        class_files = [str(p) for p in obj_dir.rglob("*.class")]
        subprocess.run(
            [
                d8,
                "--release",
                "--min-api", "26",
                "--lib", str(android_jar),
                "--output", str(dex_dir),
                *class_files,
            ],
            check=True,
        )

        with zipfile.ZipFile(unsigned_apk, "a", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            zf.write(dex_dir / "classes.dex", arcname="classes.dex")

        subprocess.run([zipalign, "-f", "-p", "4", str(unsigned_apk), str(aligned_apk)], check=True)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                apksigner,
                "sign",
                "--ks", str(keystore_path),
                "--ks-pass", f"pass:{ks_pass}",
                "--ks-key-alias", ks_alias,
                "--key-pass", f"pass:{ks_pass}",
                "--v1-signing-enabled", "true",
                "--v2-signing-enabled", "true",
                "--v3-signing-enabled", "true",
                "--v4-signing-enabled", "false",
                "--out", str(out_path),
                str(aligned_apk),
            ],
            check=True,
        )

        idsig_path = Path(f"{out_path}.idsig")
        if idsig_path.is_file():
            idsig_path.unlink()

    return out_path


def build_native_cad_bundle() -> str:
    """Concatenate modular native CAD parsers into a single version-stable lazy-loaded bundle."""
    native_dir = VENDOR_DIR / "native_cad"
    if not native_dir.is_dir():
        raise FileNotFoundError(f"Missing native CAD parser directory: {native_dir}")
    parts = sorted(p for p in native_dir.glob("*.js") if p.is_file())
    if not parts:
        raise FileNotFoundError(f"No native CAD parser modules found in: {native_dir}")
    chunks = [
        "/* xprobe native CAD parsers bundle (generated from source/vendor/native_cad/*.js) */",
        "(function (global) {",
        "'use strict';",
    ]
    for fp in parts:
        chunks.append(f"\n/* ── module: {fp.name} ── */")
        chunks.append(fp.read_text(encoding="utf-8").rstrip("\n"))
    chunks.extend([
        "",
        "if (global && global.__XPROBE_NATIVE_CAD__) {",
        "  global.__XPROBE_NATIVE_CAD__.loaded = true;",
        "}",
        "})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : self));",
        "",
    ])
    return "\n".join(chunks)


def _write_web_deployment_package(
    viewer_dir: Path, out_path: Path, version: str = APP_VERSION
) -> Path:
    """Create a static web-deployment zip archive of the PWA without file://-only or desktop-icon extras."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    skip_rels = {"vendor/pdf.filemode.js", "icons/app.icns", "icons/app.ico", "README.md"}
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fp, rel in _iter_viewer_files(viewer_dir):
            if rel in skip_rels or _is_site_verification_file(rel):
                continue
            zf.write(fp, arcname=rel)
    return out_path


def write_standalone_pwa(
    out_dir: Path | None = None,
    title: str | None = None,
    *,
    release_dir: Path | None = None,
    version: str = APP_VERSION,
    build_installers: bool = True,
    skip_apk: bool = False,
) -> dict[str, Path | None]:
    """Write the installable offline xprobe PWA bundle and all-in-one OS installers."""
    pwa_dir = (out_dir or DEFAULT_VIEWER_DIR).resolve()
    rel_dir = (release_dir or (REPO_ROOT / "release" / version)).resolve()

    pwa_dir.mkdir(parents=True, exist_ok=True)
    vendor_out = pwa_dir / "vendor"
    icons_out = pwa_dir / "icons"
    fonts_out = pwa_dir / "fonts"
    howto_out = pwa_dir / "howto"
    vendor_out.mkdir(parents=True, exist_ok=True)
    icons_out.mkdir(parents=True, exist_ok=True)
    fonts_out.mkdir(parents=True, exist_ok=True)
    if howto_out.exists():
        shutil.rmtree(howto_out)
    howto_out.mkdir(parents=True, exist_ok=True)

    # 1. Empty-start PWA index.html + externalized app.js + security _headers
    index_html = render_standalone_viewer_html(
        None,
        title=title or STANDALONE_VIEWER_TITLE,
        pwa=True,
        version=version,
    )
    (pwa_dir / "index.html").write_text(index_html, encoding="utf-8")
    app_js_template = render_standalone_pwa_js(version=version, build="__APP_BUILD__")
    (pwa_dir / "_headers").write_text(_PWA_HEADERS_FILE, encoding="utf-8")
    (pwa_dir / "404.html").write_text(
        render_404_page_html(
            version=version,
            header_comment=_html_header_comment(version),
        ),
        encoding="utf-8",
    )
    (pwa_dir / "robots.txt").write_text(_pwa_robots_txt(), encoding="utf-8")
    (pwa_dir / "sitemap.xml").write_text(_pwa_sitemap_xml(), encoding="utf-8")
    (pwa_dir / "llms.txt").write_text(_pwa_llms_txt(version=version), encoding="utf-8")
    (pwa_dir / "llms-full.txt").write_text(
        render_llms_full_txt(
            version=version,
            site_url=PUBLIC_SITE_URL,
            repo_url=PUBLIC_REPO_URL,
            meta_description=_PWA_META_DESCRIPTION,
        ),
        encoding="utf-8",
    )
    (pwa_dir / "index.md").write_text(
        render_root_markdown(
            version=version,
            site_url=PUBLIC_SITE_URL,
            repo_url=PUBLIC_REPO_URL,
            meta_description=_PWA_META_DESCRIPTION,
        ),
        encoding="utf-8",
    )
    for seo_page in SEO_PAGES:
        page_dir = pwa_dir / seo_page.slug
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(
            render_seo_page_html(
                seo_page,
                version=version,
                site_url=PUBLIC_SITE_URL,
                repo_url=PUBLIC_REPO_URL,
                header_comment=_html_header_comment(version),
            ),
            encoding="utf-8",
        )
        (page_dir / "index.md").write_text(
            render_seo_page_markdown(
                seo_page,
                version=version,
                site_url=PUBLIC_SITE_URL,
                repo_url=PUBLIC_REPO_URL,
            ),
            encoding="utf-8",
        )

    # 2. Offline processor (minified into viewer/) & vendored pdf.js + icons
    required_assets = [
        (VENDOR_DIR / "pdf.min.mjs", vendor_out / "pdf.min.mjs"),
        (VENDOR_DIR / "pdf.worker.min.mjs", vendor_out / "pdf.worker.min.mjs"),
        (VENDOR_DIR / "ar_engine.js", vendor_out / "ar_engine.js"),
        (VENDOR_DIR / "opencv.js", vendor_out / "opencv.js"),
        (VENDOR_DIR / "icons" / "icon.svg", icons_out / "icon.svg"),
        (VENDOR_DIR / "icons" / "apple-touch-icon.png", icons_out / "apple-touch-icon.png"),
        (VENDOR_DIR / "icons" / "icon-192.png", icons_out / "icon-192.png"),
        (VENDOR_DIR / "icons" / "icon-512.png", icons_out / "icon-512.png"),
        (VENDOR_DIR / "icons" / "og-preview.png", icons_out / "og-preview.png"),
        (VENDOR_DIR / "icons" / "404-bg-landscape.webp", icons_out / "404-bg-landscape.webp"),
        (VENDOR_DIR / "icons" / "404-bg-portrait.webp", icons_out / "404-bg-portrait.webp"),
        (VENDOR_DIR / "icons" / "buycoffee-primary--en.png", icons_out / "buycoffee-primary--en.png"),
        (VENDOR_DIR / "icons" / "buycoffee-white--en.png", icons_out / "buycoffee-white--en.png"),
        (VENDOR_DIR / "fonts" / "roboto-400.woff2", fonts_out / "roboto-400.woff2"),
        (VENDOR_DIR / "fonts" / "roboto-600.woff2", fonts_out / "roboto-600.woff2"),
        (VENDOR_DIR / "fonts" / "roboto-mono-400.woff2", fonts_out / "roboto-mono-400.woff2"),
        (VENDOR_DIR / "fonts" / "roboto-mono-600.woff2", fonts_out / "roboto-mono-600.woff2"),
        (VENDOR_DIR / "fonts" / "roboto-mono-700.woff2", fonts_out / "roboto-mono-700.woff2"),
        (VENDOR_DIR / "fonts" / "space-grotesk-500.woff2", fonts_out / "space-grotesk-500.woff2"),
        (VENDOR_DIR / "fonts" / "space-grotesk-700.woff2", fonts_out / "space-grotesk-700.woff2"),
        (VENDOR_DIR / "howto" / "mode-cross-probe.webp", howto_out / "mode-cross-probe.webp"),
        (VENDOR_DIR / "howto" / "mode-schematic.webp", howto_out / "mode-schematic.webp"),
        (VENDOR_DIR / "howto" / "mode-pcb.webp", howto_out / "mode-pcb.webp"),
        (VENDOR_DIR / "howto" / "mode-3d.webp", howto_out / "mode-3d.webp"),
        (VENDOR_DIR / "howto" / "mode-ar.webp", howto_out / "mode-ar.webp"),
        (LICENSE_PATH, pwa_dir / "LICENSE"),
        (THIRD_PARTY_LICENSES_PATH, pwa_dir / "THIRD_PARTY_LICENSES.txt"),
    ]
    for src, dst in required_assets:
        if not src.is_file():
            raise FileNotFoundError(f"Missing required PWA asset: {src}")
        shutil.copy2(src, dst)

    # 2a. Concatenate modular native CAD parsers into vendor/native_cad.js (lazy-loaded & vendor-cached)
    native_cad_out = vendor_out / "native_cad.js"
    native_cad_out.write_text(build_native_cad_bundle(), encoding="utf-8")

    proc_src = VENDOR_DIR / "processor.js"
    if not proc_src.is_file():
        raise FileNotFoundError(f"Missing required PWA asset: {proc_src}")
    proc_minified = _js_header_comment(version) + _minify_js(proc_src.read_text(encoding="utf-8")) + "\n"

    for opt_icon in ("app.icns", "app.ico"):
        opt_src = VENDOR_DIR / "icons" / opt_icon
        if opt_src.is_file():
            shutil.copy2(opt_src, icons_out / opt_icon)

    # 2b. Remove any stale filemode bundle from viewer/ (generated in-memory for file:// installers only)
    stale_filemode = vendor_out / "pdf.filemode.js"
    if stale_filemode.exists():
        stale_filemode.unlink()

    # 3. Manifest + version metadata + content-hashed Service Worker + README
    vendor_hasher = hashlib.sha256()
    for vendor_asset in (
        vendor_out / "pdf.min.mjs",
        vendor_out / "pdf.worker.min.mjs",
        vendor_out / "ar_engine.js",
        vendor_out / "native_cad.js",
        vendor_out / "opencv.js",
        howto_out / "mode-cross-probe.webp",
        howto_out / "mode-schematic.webp",
        howto_out / "mode-pcb.webp",
        howto_out / "mode-3d.webp",
        howto_out / "mode-ar.webp",
    ):
        vendor_hasher.update(vendor_asset.relative_to(pwa_dir).as_posix().encode("utf-8"))
        vendor_hasher.update(b"\0")
        vendor_hasher.update(vendor_asset.read_bytes())
        vendor_hasher.update(b"\0")
    vendor_hash = vendor_hasher.hexdigest()[:10]
    (pwa_dir / "processor.js").write_text(
        proc_minified.replace("__NATIVE_CAD_CACHE_VERSION__", vendor_hash),
        encoding="utf-8",
    )
    shell_hash = hashlib.sha256(
        index_html.encode("utf-8")
        + app_js_template.encode("utf-8")
        + (pwa_dir / "processor.js").read_bytes()
        + (pwa_dir / "LICENSE").read_bytes()
        + (pwa_dir / "THIRD_PARTY_LICENSES.txt").read_bytes()
        + _PWA_MANIFEST_JSON.encode("utf-8")
        + _PWA_SERVICE_WORKER_BODY.encode("utf-8")
    ).hexdigest()[:10]
    app_js = render_standalone_pwa_js(version=version, build=shell_hash)
    (pwa_dir / "app.js").write_text(app_js, encoding="utf-8")
    (pwa_dir / "manifest.webmanifest").write_text(_PWA_MANIFEST_JSON, encoding="utf-8")
    (pwa_dir / "version.json").write_text(
        json.dumps({"version": version, "build": shell_hash}, indent=2) + "\n",
        encoding="utf-8",
    )
    sw_body = _minify_js(
        _PWA_SERVICE_WORKER_BODY
        .replace("__APP_VERSION__", version)
        .replace("__SHELL_CACHE_VERSION__", shell_hash)
        .replace("__VENDOR_CACHE_VERSION__", vendor_hash)
    )
    (pwa_dir / "sw.js").write_text(
        _js_header_comment(version) + sw_body + "\n",
        encoding="utf-8",
    )
    (pwa_dir / "README.md").write_text(_pwa_readme_md(version), encoding="utf-8")

    outputs: dict[str, Path | None] = {"viewer": pwa_dir}

    # 4. Build all-in-one offline installers into release/<version>/
    if build_installers:
        rel_dir.mkdir(parents=True, exist_ok=True)
        pdf_filemode_bytes = _build_pdf_filemode_bytes(version)
        outputs["macos"] = _write_macos_all_in_one_installer(
            pwa_dir, rel_dir / "Install_xprobe.dmg", version=version, pdf_filemode_bytes=pdf_filemode_bytes
        )
        outputs["windows"] = _write_windows_all_in_one_installer(
            pwa_dir, rel_dir / "Install_xprobe.vbs", version=version, pdf_filemode_bytes=pdf_filemode_bytes
        )
        outputs["linux"] = _write_linux_all_in_one_installer(
            pwa_dir, rel_dir / "Install_xprobe.sh", version=version, pdf_filemode_bytes=pdf_filemode_bytes
        )
        outputs["ios"] = _write_ios_all_in_one_mobileconfig(
            pwa_dir, rel_dir / "Install_xprobe.mobileconfig", version=version
        )
        outputs["android"] = (
            None
            if skip_apk
            else _write_android_all_in_one_apk(
                pwa_dir, rel_dir / "Install_xprobe.apk", version=version
            )
        )
        outputs["web"] = _write_web_deployment_package(
            pwa_dir, rel_dir / f"xprobe_Web_v{version}.zip", version=version
        )

    return outputs
