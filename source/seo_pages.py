#!/usr/bin/env python3
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.16.0
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
"""Static SEO/AEO documentation pages, Markdown mirrors, and llms-full.txt generator for xprobe."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from html import escape as html_escape
from typing import Sequence

XPROBE_WORDMARK_HTML = (
    '<span class="xprobe-wordmark">'
    '<span class="xprobe-x">x</span><span class="xprobe-probe">probe</span>'
    "</span>"
)


@dataclass(frozen=True)
class SeoSection:
    heading: str
    paragraphs: tuple[str, ...] = ()
    bullets: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class SeoFaqItem:
    question: str
    answer: str


@dataclass(frozen=True)
class SeoPageSpec:
    slug: str
    nav_label: str
    title: str
    h1: str
    description: str
    lead: str
    screenshot: str
    screenshot_alt: str
    sections: tuple[SeoSection, ...]
    faqs: tuple[SeoFaqItem, ...] = ()


SEO_PAGES: tuple[SeoPageSpec, ...] = (
    SeoPageSpec(
        slug="formats",
        nav_label="Supported formats",
        title="Supported PCB & Schematic Formats — xprobe",
        h1="Supported PCB and Schematic Formats",
        description=(
            "See all native CAD, standard fabrication, BOM, netlist, and 3D model "
            "formats that xprobe opens locally in your browser without cloud uploads."
        ),
        lead=(
            "xprobe opens native CAD files, standard fabrication exports, BOM tables, "
            "netlists, and 3D models directly in local device memory."
        ),
        screenshot="howto/mode-cross-probe.webp",
        screenshot_alt="Synchronized schematic and PCB cross-probing in xprobe",
        sections=(
            SeoSection(
                heading="Native CAD Schematics and Boards",
                paragraphs=(
                    "Load native project files together or one after the other. "
                    "xprobe finds file pairs automatically and links schematic symbols, pins, and nets to the board layout.",
                ),
                bullets=(
                    ("KiCad 6 to 10", "Opens .kicad_sch and .kicad_pcb files directly with full sheet hierarchy and net links."),
                    ("Legacy KiCad 4 and 5", "Opens .sch, .kicad_pcb, and optional .lib or -cache.lib symbol libraries."),
                    ("EAGLE and Fusion XML", "Opens XML .sch and .brd pairs with copper layers, pads, and component attributes."),
                    ("EasyEDA", "Opens .esch schematic files and .epcb board files."),
                    ("Cadence OrCAD and Allegro", "Opens OrCAD Capture OLE2 .DSN schematics and Allegro v16 .brd, .mcm, and .dra boards."),
                    ("Specctra and Siemens VisECAD", "Opens Specctra .dsn boards and VisECAD *_SCH.ccz and *_PCB.ccz archives."),
                ),
            ),
            SeoSection(
                heading="Standard CAD and Fabrication Exports",
                paragraphs=(
                    "When you use encrypted or unsupported binary CAD revisions, export standard packages and open them locally in xprobe.",
                ),
                bullets=(
                    ("ODB++", "Opens .tgz, .tar.gz, .zip, and .odb packages with panel step selection, drills, components, and nets."),
                    ("IPC-2581", "Opens single-file .xml and .cvg board archives with layer stackup and netlist data."),
                    ("GenCAD and Gerber", "Opens GenCAD .cad/.gcd, Gerber RS-274X/X2, Excellon drills, and Pick-and-Place files."),
                    ("Schematic PDF", "Opens multi-page vector PDF schematics with text search and component cross-probing."),
                    ("BOM and Netlists", "Adds part data and connectivity from .xlsx, .csv, .tsv BOMs and EDIF, IPC-D-356, or SPICE netlists."),
                ),
            ),
            SeoSection(
                heading="3D PCB and Mechanical Models",
                paragraphs=(
                    "Examine 3D assemblies alone or pair a 3D file with a schematic and PCB layout for synchronized cross-probing.",
                ),
                bullets=(
                    ("CAD Solids", "Opens STEP (.step, .stp, .stpz), BREP (.brep, .brp), XAO (.xao), and IDF (.emn, .emp)."),
                    ("Mesh and Assembly Formats", "Opens GLB, glTF, STL, PLY, VRML (.wrl, .vrml), U3D, and 3D PDF files."),
                ),
            ),
        ),
    ),
    SeoPageSpec(
        slug="kicad-viewer",
        nav_label="KiCad viewer",
        title="Offline KiCad 4–10 Schematic & PCB Viewer — xprobe",
        h1="Offline KiCad Schematic and PCB Viewer",
        description=(
            "Open KiCad 4 to 10 schematic (.kicad_sch, .sch) and PCB (.kicad_pcb) files "
            "offline in your browser with live cross-probing, 3D view, and AR."
        ),
        lead=(
            "Examine KiCad 4 through 10 projects in a modern browser without installing "
            "large desktop suites or uploading board files to external servers."
        ),
        screenshot="howto/mode-schematic.webp",
        screenshot_alt="Multi-sheet schematic view with net highlighting in xprobe",
        sections=(
            SeoSection(
                heading="Direct KiCad 4 to 10 Support",
                paragraphs=(
                    "Drag and drop your KiCad project folder or individual files into xprobe. "
                    "All S-expression parsing and vector text drawing run locally in RAM.",
                ),
                bullets=(
                    ("KiCad 6, 7, 8, 9, and 10", "Reads .kicad_sch multi-sheet hierarchies and .kicad_pcb copper, mask, silkscreen, and drill layers."),
                    ("Legacy KiCad 4 and 5", "Reads legacy .sch schematics, .kicad_pcb boards, and optional .lib or -cache.lib symbol files."),
                    ("Local Vector Fonts", "Makes schematic and PCB text locally with the bundled CC0-1.0 Newstroke font."),
                ),
            ),
            SeoSection(
                heading="Bidirectional Cross-Probing",
                paragraphs=(
                    "Select a component, pin, or net in the schematic pane to highlight and center the related footprint or pad on the PCB layout.",
                ),
                bullets=(
                    ("Multi-Sheet Navigation", "Move between hierarchical schematic sheets with the sheet tree or the Shift+Left and Shift+Right keys."),
                    ("Layer Controls", "Step through copper layers with Shift+Up and Shift+Down, flip the board with V, or dim not-active layers with H."),
                    ("Fast Search", "Press Ctrl+F to find RefDes labels, part values, MPNs, or net names across the full project."),
                ),
            ),
            SeoSection(
                heading="Add 3D Models and Live AR",
                paragraphs=(
                    "Pair your KiCad files with an exported STEP or GLB model to examine mechanical fit in WebGL2. "
                    "You can also switch to Live AR to find parts on a physical bench board.",
                ),
            ),
        ),
    ),
    SeoPageSpec(
        slug="odb-ipc2581-viewer",
        nav_label="ODB++ & IPC-2581",
        title="Free Offline ODB++ & IPC-2581 Viewer — xprobe",
        h1="Free Offline ODB++ and IPC-2581 Viewer",
        description=(
            "Examine ODB++ (.tgz, .zip) and IPC-2581 (.xml, .cvg) PCB packages locally "
            "in your browser with layer controls, net search, and schematic links."
        ),
        lead=(
            "Examine manufacturing-ready ODB++ and IPC-2581 board packages locally in your "
            "browser with full layer, component, and net inspection."
        ),
        screenshot="howto/mode-pcb.webp",
        screenshot_alt="2D PCB layout inspection with copper layers and net highlight in xprobe",
        sections=(
            SeoSection(
                heading="ODB++ Package Inspection",
                paragraphs=(
                    "Drop compressed .tgz, .tar.gz, .zip, or .odb archives straight into xprobe. "
                    "The local parser reads steps, layers, components, and nets in browser memory.",
                ),
                bullets=(
                    ("Panel and Step Switching", "Select individual board steps or panelized arrays directly from the toolbar."),
                    ("Full Stackup View", "Toggle copper, soldermask, silkscreen, paste, drill, and contour cutouts."),
                    ("Net and Pin Tracing", "Click a pad, copper track, or via to highlight the full connected net across layers."),
                ),
            ),
            SeoSection(
                heading="IPC-2581 Single-File Inspection",
                paragraphs=(
                    "Open standard IPC-2581 .xml and .cvg files without vendor lock-in. "
                    "xprobe reads board contours, component packages, pin locations, and logical nets locally.",
                ),
            ),
            SeoSection(
                heading="Cross-Probe with Schematic PDF and BOM",
                paragraphs=(
                    "Add a Schematic PDF and an optional .xlsx or .csv BOM alongside your ODB++ or IPC-2581 archive. "
                    "xprobe links designators automatically so you can jump between schematic pages and PCB footprints.",
                ),
            ),
        ),
    ),
    SeoPageSpec(
        slug="gerber-viewer",
        nav_label="Gerber viewer",
        title="Private Offline Gerber & Excellon Viewer — xprobe",
        h1="Private Offline Gerber and Excellon Viewer",
        description=(
            "View Gerber RS-274X/X2, Excellon drill, Pick-and-Place, and GenCAD files "
            "locally in RAM with zero server uploads and full layer controls."
        ),
        lead=(
            "Check Gerber fabrication outputs, Excellon drill hits, Pick-and-Place tables, "
            "and GenCAD boards locally with strict zero-upload privacy."
        ),
        screenshot="howto/mode-pcb.webp",
        screenshot_alt="PCB Gerber and drill layer inspection in xprobe",
        sections=(
            SeoSection(
                heading="Supported Fabrication Files",
                paragraphs=(
                    "Select a zip archive or drop individual manufacturing files into the Add files dialog. "
                    "xprobe classifies each layer automatically.",
                ),
                bullets=(
                    ("Gerber RS-274X and X2", "Opens .gbr, .ger, .gtl, .gbl, .gts, .gbs, .gto, .gbo, .gtp, .gbp, .gko, .gml, and inner copper layers."),
                    ("Excellon Drill Files", "Opens .drl, .xln, and .exc drill files with plated and non-plated hole alignment."),
                    ("Pick-and-Place and GenCAD", "Opens .pos, .cpl, .csv placement tables and GenCAD .cad/.gcd board exports."),
                ),
            ),
            SeoSection(
                heading="Inspection and Measurement Tools",
                paragraphs=(
                    "Do an inspection of clearances, registration, and assembly markers before you send files to fabrication.",
                ),
                bullets=(
                    ("Ruler Measurement", "Press Ctrl+Shift+M to measure point-to-point distances on the board."),
                    ("Board Flip and Layer Views", "Press V to mirror the bottom side and use Appearance sets to isolate top, bottom, or drill layers."),
                    ("Optional Schematic Link", "Pair Pick-and-Place or GenCAD files with a Schematic PDF to cross-probe components."),
                ),
            ),
        ),
    ),
    SeoPageSpec(
        slug="3d-live-ar",
        nav_label="3D & Live AR",
        title="WebGL2 3D PCB Viewer & Offline Live AR — xprobe",
        h1="WebGL2 3D PCB Viewer and Offline Live AR",
        description=(
            "Examine 3D STEP, GLB, STL, and VRML PCB models with WebGL2 and project pads "
            "and nets onto physical boards with offline OpenCV.js Live AR."
        ),
        lead=(
            "Explore hardware-accelerated 3D assemblies in WebGL2 and overlay live PCB pads, "
            "footprints, and nets onto physical circuit boards with offline OpenCV.js."
        ),
        screenshot="howto/mode-ar.webp",
        screenshot_alt="Offline OpenCV.js Live AR overlay projecting PCB pads on a physical board",
        sections=(
            SeoSection(
                heading="WebGL2 3D PCB and CAD Model Viewer",
                paragraphs=(
                    "Switch to 3D mode (key 4) to view a 3D PCB stackup or an imported mechanical assembly.",
                ),
                bullets=(
                    ("Broad 3D Format Support", "Opens STEP (.step, .stp, .stpz), GLB, glTF, STL, PLY, VRML (.wrl), U3D, 3D PDF, BREP, XAO, and IDF."),
                    ("Camera and View Controls", "Use the ViewCube, Orbit (O), Pan (H), Isometric/Perspective toggle (I/P), and X-Ray mode (X)."),
                    ("Cross-Probe Selection", "Click components or nets in 3D to highlight them at the same time in Schematic and 2D PCB panes."),
                ),
            ),
            SeoSection(
                heading="Offline Live AR Bench Probing",
                paragraphs=(
                    "Live AR (key 5) uses your device camera and a bundled offline copy of OpenCV.js. "
                    "Camera frames stay on your device and do not go to external servers.",
                ),
                bullets=(
                    ("ArUco and ChArUco Targets", "Make printable calibration sheets and alignment mats directly in xprobe."),
                    ("Flexible Board Alignment", "Align a physical PCB with 2-corner, 4-corner, or PCB-contour matching."),
                    ("Hands-Free Bench Debugging", "Click a net on the schematic to illuminate all related test points and pins on the live camera feed."),
                ),
            ),
        ),
    ),
    SeoPageSpec(
        slug="faq",
        nav_label="FAQ & privacy",
        title="FAQ, Privacy & Offline Installers — xprobe",
        h1="Frequently Asked Questions, Privacy, and Offline Installers",
        description=(
            "Answers on xprobe offline privacy, zero-upload RAM execution, Apache-2.0 "
            "open-source license, and standalone desktop and mobile installers."
        ),
        lead=(
            "Learn how xprobe protects proprietary hardware designs, runs fully offline, "
            "and installs on desktop and mobile platforms."
        ),
        screenshot="howto/mode-3d.webp",
        screenshot_alt="WebGL2 3D PCB model view in xprobe",
        sections=(
            SeoSection(
                heading="Privacy and Zero-Upload Architecture",
                paragraphs=(
                    "xprobe parses and renders each schematic, PCB layout, BOM, netlist, 3D model, and camera frame "
                    "fully in local device RAM. There is no cloud parser, no user account, and no analytics tracker.",
                    "The web host uses a strict Content Security Policy and Referrer-Policy: no-referrer.",
                ),
            ),
            SeoSection(
                heading="Offline Desktop and Mobile Installers",
                paragraphs=(
                    "Use xprobe directly in a browser as an installable Progressive Web App (PWA), "
                    "or download single-file offline installers from GitHub Releases.",
                ),
                bullets=(
                    ("macOS", "Install_xprobe.dmg disk image with a native WKWebView app."),
                    ("Windows", "Install_xprobe.vbs silent desktop installer."),
                    ("Linux", "Install_xprobe.sh desktop installer."),
                    ("Android and iOS", "Install_xprobe.apk for Android and Install_xprobe.mobileconfig for iOS and iPadOS."),
                ),
            ),
            SeoSection(
                heading="Open-Source License",
                paragraphs=(
                    "xprobe is free and open-source software licensed with the Apache License, Version 2.0. "
                    "You can examine the full source code, report issues, or assemble your own offline bundle from GitHub.",
                ),
            ),
        ),
        faqs=(
            SeoFaqItem(
                question="Does xprobe upload my PCB or schematic files to a remote server?",
                answer=(
                    "No. xprobe parses, displays, tracks camera frames, and cross-probes all design files "
                    "locally in your device memory (RAM). Design files, BOMs, netlists, and camera frames "
                    "stay on your device."
                ),
            ),
            SeoFaqItem(
                question="Can I use xprobe on an air-gapped or offline workstation?",
                answer=(
                    "Yes. Install the browser PWA one time or use the standalone macOS, Windows, Linux, "
                    "Android, or iOS offline installers from GitHub Releases. After installation, "
                    "xprobe operates without an internet connection."
                ),
            ),
            SeoFaqItem(
                question="Which native CAD tools does xprobe open directly?",
                answer=(
                    "xprobe opens native files from KiCad 4 to 10, EAGLE and Fusion XML, EasyEDA, "
                    "OrCAD Capture (.DSN), Allegro v16 (.brd, .mcm, .dra), Specctra (.dsn), and VisECAD (.ccz). "
                    "For other tools, for example Altium or Allegro v17+, export ODB++, IPC-2581, GenCAD, or Gerber with Schematic PDF."
                ),
            ),
            SeoFaqItem(
                question="Is xprobe free for commercial hardware engineering use?",
                answer=(
                    "Yes. xprobe uses the Apache License, Version 2.0, which lets you use it "
                    "for personal, academic, and commercial projects at no cost."
                ),
            ),
        ),
    ),
)

SEO_PAGE_SLUGS: tuple[str, ...] = tuple(page.slug for page in SEO_PAGES)

_XPROBE_WORD_RE = re.compile(r"\bxprobe\b")


def _render_copy_html(text: str) -> str:
    """HTML-escape prose and style visible xprobe mentions with the wordmark span."""
    escaped = html_escape(text)
    return _XPROBE_WORD_RE.sub(XPROBE_WORDMARK_HTML, escaped)


def render_pwa_docs_nav_html(prefix: str = "./", active_slug: str | None = None) -> str:
    """Render a compact internal navigation bar linking to all 6 static documentation pages."""
    links: list[str] = []
    for page in SEO_PAGES:
        href = f"{prefix}{page.slug}/"
        current = ' aria-current="page"' if active_slug == page.slug else ""
        links.append(f'<a href="{href}"{current}>{html_escape(page.nav_label)}</a>')
    return (
        '<nav class="gem-docs-nav" aria-label="Documentation guides">'
        '<span class="gem-docs-nav-lbl">Guides:</span>'
        + '<span class="gem-docs-nav-sep" aria-hidden="true">&middot;</span>'.join(links)
        + "</nav>"
    )


def render_root_markdown(
    *,
    version: str,
    site_url: str,
    repo_url: str,
    meta_description: str,
) -> str:
    """Render /index.md — clean Markdown mirror of the xprobe homepage for AI agents."""
    base = site_url.rstrip("/")
    page_lines = "\n".join(
        f"- [{page.h1}]({base}/{page.slug}/) ([Markdown]({base}/{page.slug}/index.md)): {page.description}"
        for page in SEO_PAGES
    )
    return f"""# xprobe (v{version}) — Offline Schematic, PCB, 3D & Live AR Cross-Probe Viewer

> {meta_description}

## Overview

xprobe is a free, open-source (Apache-2.0) offline Progressive Web App (PWA) for hardware engineers. All file parsing, rendering, camera tracking, and schematic-to-PCB cross-probing run strictly in local device memory (RAM) with zero cloud uploads or telemetry.

## Launch

- **Web App (PWA):** {base}/
- **GitHub Repository:** {repo_url}
- **Offline Installers (macOS, Windows, Linux, Android, iOS):** {repo_url}/releases
- **Complete Agent Reference:** {base}/llms-full.txt

## Documentation Guides

{page_lines}

## Key Capabilities

- **Cross-Probe Mode:** Synchronized dual-pane schematic and PCB highlighting for components, pins, and nets.
- **Native CAD Parsers:** KiCad 4–10, EAGLE/Fusion XML, EasyEDA, Cadence OrCAD Capture (`.DSN`), Cadence Allegro v16 (`.brd`, `.mcm`, `.dra`), Specctra (`.dsn`), and Siemens VisECAD (`*_SCH.ccz`, `*_PCB.ccz`).
- **Standard Exports:** Schematic PDF, ODB++, IPC-2581, GenCAD, Gerber/Excellon, Pick-and-Place, BOM (`.xlsx`, `.csv`, `.tsv`), and netlists.
- **WebGL2 3D Viewer:** STEP, GLB, glTF, STL, PLY, VRML, U3D, 3D PDF, BREP, XAO, and IDF.
- **Offline Live AR:** Camera overlay powered by bundled OpenCV.js with ArUco/ChArUco calibration targets.
"""


def render_seo_page_markdown(
    page: SeoPageSpec,
    *,
    version: str,
    site_url: str,
    repo_url: str,
) -> str:
    """Render /<slug>/index.md — clean Markdown mirror of a static guide page."""
    base = site_url.rstrip("/")
    lines: list[str] = [
        f"# {page.h1}",
        "",
        f"> {page.lead}",
        "",
        f"- **Canonical URL:** {base}/{page.slug}/",
        f"- **Launch Web App:** {base}/",
        f"- **Version:** v{version}",
        "",
    ]
    for sec in page.sections:
        lines.append(f"## {sec.heading}")
        lines.append("")
        for para in sec.paragraphs:
            lines.append(para)
            lines.append("")
        for label, detail in sec.bullets:
            lines.append(f"- **{label}:** {detail}")
        if sec.bullets:
            lines.append("")

    if page.faqs:
        lines.append("## Frequently Asked Questions")
        lines.append("")
        for item in page.faqs:
            lines.append(f"### {item.question}")
            lines.append("")
            lines.append(item.answer)
            lines.append("")

    lines.append("## Related Guides")
    lines.append("")
    for other in SEO_PAGES:
        if other.slug == page.slug:
            continue
        lines.append(f"- [{other.nav_label}]({base}/{other.slug}/) ([Markdown]({base}/{other.slug}/index.md))")
    lines.append(f"- [Full LLM Reference (llms-full.txt)]({base}/llms-full.txt)")
    lines.append(f"- [GitHub Repository]({repo_url})")
    lines.append("")
    return "\n".join(lines)


def render_llms_full_txt(
    *,
    version: str,
    site_url: str,
    repo_url: str,
    meta_description: str,
) -> str:
    """Render /llms-full.txt — single-fetch comprehensive reference for AI agents."""
    base = site_url.rstrip("/")
    parts: list[str] = [
        f"# xprobe v{version} — Full Reference",
        "",
        f"> {meta_description}",
        "",
        f"Web App: {base}/",
        f"Repository: {repo_url}",
        f"Releases: {repo_url}/releases",
        f"License: Apache-2.0 ({base}/LICENSE)",
        "Author: Viktar Hryhoryeu (contact@jackdojade.top)",
        "",
        "---",
        "",
    ]
    for page in SEO_PAGES:
        parts.append(
            render_seo_page_markdown(
                page,
                version=version,
                site_url=site_url,
                repo_url=repo_url,
            ).strip()
        )
        parts.append("")
        parts.append("---")
        parts.append("")

    parts.extend(
        [
            "## Keyboard Shortcuts",
            "",
            "- `Ctrl+F`: Open Search overlay (RefDes, MPN, value, net).",
            "- `A`: Open Add files window.",
            "- `?` or `F1`: Open How to use window.",
            "- `1` to `5`: Switch view mode (1 Cross-probe, 2 Schematic, 3 PCB, 4 3D, 5 Live AR).",
            "- `Esc`: Close active window, cancel AR alignment, deactivate ruler, or clear selection.",
            "- `Ctrl+Shift+M`: Activate or deactivate the measurement ruler.",
            "- `Shift+Click`: Add or remove items in multi-selection.",
            "- `Home`: Fit active view.",
            "- `+` / `-`: Zoom in or zoom out the focused pane.",
            "- `Shift+Left` / `Shift+Right` or `PgUp` / `PgDn`: Switch schematic sheet.",
            "- `Shift+Up` / `Shift+Down`: Step through PCB layers.",
            "- `H`: Cycle inactive PCB layer visibility (Normal, Dim, Hide).",
            "- `V`: Flip PCB view (top or bottom mirror).",
            "- `T` / `B` (3D): Set 3D camera to Top or Bottom view.",
            "- `I` / `P` (3D): Toggle Isometric and Perspective projection.",
            "- `X` (3D): Toggle 3D X-Ray mode.",
            "- `F` / `T` (Live AR): Start or stop Live AR / toggle camera light.",
            "",
        ]
    )
    return "\n".join(parts)


_STATIC_PAGE_CSS = """
@font-face {
  font-family: 'Roboto';
  font-style: normal;
  font-weight: 400;
  font-display: swap;
  src: url('../fonts/roboto-400.woff2') format('woff2');
}
@font-face {
  font-family: 'Roboto';
  font-style: normal;
  font-weight: 600;
  font-display: swap;
  src: url('../fonts/roboto-600.woff2') format('woff2');
}
@font-face {
  font-family: 'Roboto Mono';
  font-style: normal;
  font-weight: 400;
  font-display: swap;
  src: url('../fonts/roboto-mono-400.woff2') format('woff2');
}
@font-face {
  font-family: 'Space Grotesk';
  font-style: normal;
  font-weight: 500;
  font-display: swap;
  src: url('../fonts/space-grotesk-500.woff2') format('woff2');
}
@font-face {
  font-family: 'Space Grotesk';
  font-style: normal;
  font-weight: 700;
  font-display: swap;
  src: url('../fonts/space-grotesk-700.woff2') format('woff2');
}
:root {
  --xp-c1: #38bdf8;
  --xp-c2: #c084fc;
  --xp-c3: #fb923c;
  --bg: #131314;
  --surface: #1E1F20;
  --surface-2: #282A2C;
  --border: #3C4043;
  --ink: #E3E3E3;
  --muted: #C4C7C5;
  --accent: #A8C7FA;
  --accent-ink: #062E6F;
}
@media (prefers-color-scheme: light) {
  :root {
    --xp-c1: #0284c7;
    --xp-c2: #9333ea;
    --xp-c3: #ea580c;
    --bg: #FFFFFF;
    --surface: #F0F4F9;
    --surface-2: #FFFFFF;
    --border: #DADCE0;
    --ink: #1F1F1F;
    --muted: #444746;
    --accent: #0B57D0;
    --accent-ink: #FFFFFF;
  }
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--ink);
  font: 400 16px/1.65 'Roboto', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
a:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 4px; }
.skip-link {
  position: absolute;
  left: -9999px;
  top: 8px;
  background: var(--surface);
  color: var(--ink);
  border: 1px solid var(--accent);
  padding: 8px 14px;
  border-radius: 8px;
  font-weight: 600;
  z-index: 100;
}
.skip-link:focus { left: 8px; }
.xprobe-wordmark {
  display: inline-flex;
  align-items: baseline;
  white-space: nowrap;
  font-family: 'Space Grotesk', sans-serif;
  letter-spacing: -0.03em;
}
.xprobe-x {
  font-weight: 700;
  background: linear-gradient(120deg, var(--xp-c1), var(--xp-c2) 55%, var(--xp-c3));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.xprobe-probe { font-weight: 500; color: var(--ink); }
.topbar {
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}
.topbar-inner {
  max-width: 960px;
  margin: 0 auto;
  padding: 14px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 22px;
  text-decoration: none;
}
.brand-link:hover { text-decoration: none; }
.brand-link img { width: 28px; height: 28px; border-radius: 6px; }
.cta-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 36px;
  padding: 0 16px;
  border-radius: 8px;
  background: var(--accent);
  color: var(--accent-ink);
  font-weight: 600;
  font-size: 14px;
  text-decoration: none;
}
.cta-btn:hover { opacity: 0.92; text-decoration: none; }
.subnav {
  max-width: 960px;
  margin: 0 auto;
  padding: 10px 20px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  font-size: 13px;
  border-bottom: 1px solid var(--border);
}
.subnav a[aria-current="page"] {
  color: var(--ink);
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 4px;
}
main {
  max-width: 960px;
  margin: 0 auto;
  padding: 28px 20px 48px;
}
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
  gap: 24px;
  align-items: center;
  margin-bottom: 32px;
}
@media (max-width: 760px) {
  .hero { grid-template-columns: 1fr; }
}
h1 {
  margin: 0 0 12px;
  font: 600 30px/1.2 'Space Grotesk', 'Roboto', sans-serif;
  letter-spacing: -0.02em;
}
.lead {
  margin: 0 0 18px;
  color: var(--muted);
  font-size: 17px;
}
.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}
.ghost-btn {
  display: inline-flex;
  align-items: center;
  min-height: 36px;
  padding: 0 14px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--ink);
  font-size: 14px;
  font-weight: 600;
}
.hero-shot {
  width: 100%;
  height: auto;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: var(--surface);
  display: block;
}
section.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px 22px;
  margin-bottom: 18px;
}
section.card h2 {
  margin: 0 0 10px;
  font: 600 20px/1.3 'Space Grotesk', 'Roboto', sans-serif;
}
section.card p { margin: 0 0 12px; color: var(--muted); }
section.card p:last-child { margin-bottom: 0; }
section.card ul { margin: 0; padding-left: 20px; }
section.card li { margin-bottom: 8px; color: var(--muted); }
section.card li:last-child { margin-bottom: 0; }
section.card li strong { color: var(--ink); }
.faq-item {
  border-top: 1px solid var(--border);
  padding-top: 14px;
  margin-top: 14px;
}
.faq-item:first-of-type { border-top: 0; padding-top: 0; margin-top: 0; }
.faq-item h3 { margin: 0 0 6px; font-size: 16px; color: var(--ink); }
footer {
  max-width: 960px;
  margin: 0 auto;
  padding: 18px 20px 36px;
  border-top: 1px solid var(--border);
  color: var(--muted);
  font-size: 13px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 10px 20px;
}
.footer-links { display: flex; flex-wrap: wrap; gap: 12px; }
""".strip()


def render_seo_page_html(
    page: SeoPageSpec,
    *,
    version: str,
    site_url: str,
    repo_url: str,
    header_comment: str = "",
) -> str:
    """Render a zero-JS static HTML guide page in viewer/<slug>/index.html."""
    base = site_url.rstrip("/")
    canonical_url = f"{base}/{page.slug}/"
    og_image_url = f"{base}/icons/og-preview.png"
    title_esc = html_escape(page.title, quote=True)
    desc_esc = html_escape(page.description, quote=True)
    shot_alt_esc = html_escape(page.screenshot_alt, quote=True)
    ver_esc = html_escape(version)

    breadcrumb_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "xprobe", "item": f"{base}/"},
                {"@type": "ListItem", "position": 2, "name": page.nav_label, "item": canonical_url},
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")

    webpage_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": page.h1,
            "url": canonical_url,
            "description": page.description,
            "isPartOf": {"@type": "WebSite", "name": "xprobe", "url": f"{base}/"},
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("</", "<\\/")

    ld_scripts = [
        f'  <script type="application/ld+json">{breadcrumb_ld}</script>',
        f'  <script type="application/ld+json">{webpage_ld}</script>',
    ]
    if page.faqs:
        faq_ld = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": item.question,
                        "acceptedAnswer": {"@type": "Answer", "text": item.answer},
                    }
                    for item in page.faqs
                ],
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).replace("</", "<\\/")
        ld_scripts.append(f'  <script type="application/ld+json">{faq_ld}</script>')

    subnav_links = ['<a href="../">Web App</a>']
    for item in SEO_PAGES:
        current = ' aria-current="page"' if item.slug == page.slug else ""
        subnav_links.append(f'<a href="../{item.slug}/"{current}>{html_escape(item.nav_label)}</a>')

    sections_html: list[str] = []
    for sec in page.sections:
        sec_parts = [f'    <section class="card">', f"      <h2>{html_escape(sec.heading)}</h2>"]
        for para in sec.paragraphs:
            sec_parts.append(f"      <p>{_render_copy_html(para)}</p>")
        if sec.bullets:
            sec_parts.append("      <ul>")
            for label, detail in sec.bullets:
                sec_parts.append(
                    f"        <li><strong>{html_escape(label)}:</strong> {_render_copy_html(detail)}</li>"
                )
            sec_parts.append("      </ul>")
        sec_parts.append("    </section>")
        sections_html.append("\n".join(sec_parts))

    if page.faqs:
        faq_parts = ['    <section class="card">', "      <h2>Frequently Asked Questions</h2>"]
        for item in page.faqs:
            faq_parts.append('      <div class="faq-item">')
            faq_parts.append(f"        <h3>{_render_copy_html(item.question)}</h3>")
            faq_parts.append(f"        <p>{_render_copy_html(item.answer)}</p>")
            faq_parts.append("      </div>")
        faq_parts.append("    </section>")
        sections_html.append("\n".join(faq_parts))

    return f"""<!DOCTYPE html>
{header_comment}<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="referrer" content="no-referrer" />
  <title>{title_esc}</title>
  <meta name="description" content="{desc_esc}" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="{canonical_url}" />
  <link rel="alternate" type="text/markdown" href="./index.md" title="Markdown version" />
  <link rel="alternate" type="text/plain" href="../llms.txt" title="LLM summary" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="xprobe" />
  <meta property="og:title" content="{title_esc}" />
  <meta property="og:description" content="{desc_esc}" />
  <meta property="og:url" content="{canonical_url}" />
  <meta property="og:image" content="{og_image_url}" />
  <meta property="og:image:type" content="image/png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="{shot_alt_esc}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title_esc}" />
  <meta name="twitter:description" content="{desc_esc}" />
  <meta name="twitter:image" content="{og_image_url}" />
  <meta name="theme-color" content="#131314" />
  <link rel="icon" type="image/svg+xml" href="../icons/icon.svg" />
  <link rel="icon" type="image/png" sizes="192x192" href="../icons/icon-192.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="../icons/apple-touch-icon.png" />
{chr(10).join(ld_scripts)}
  <style>
{_STATIC_PAGE_CSS}
  </style>
</head>
<body>
  <a href="#main-content" class="skip-link">Skip to main content</a>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand-link" href="../" aria-label="xprobe home">
        <img src="../icons/icon.svg" alt="" width="28" height="28" />
        {XPROBE_WORDMARK_HTML}
      </a>
      <a class="cta-btn" href="../">Launch xprobe Web App &rarr;</a>
    </div>
  </header>
  <nav class="subnav" aria-label="Documentation guides">
    {" ".join(subnav_links)}
  </nav>
  <main id="main-content">
    <div class="hero">
      <div>
        <h1>{html_escape(page.h1)}</h1>
        <p class="lead">{_render_copy_html(page.lead)}</p>
        <div class="hero-actions">
          <a class="cta-btn" href="../">Launch {XPROBE_WORDMARK_HTML} Web App &rarr;</a>
          <a class="ghost-btn" href="{repo_url}/releases">Offline Installers</a>
        </div>
      </div>
      <img class="hero-shot" src="../{page.screenshot}" alt="{shot_alt_esc}" width="640" height="400" loading="eager" decoding="async" />
    </div>
{chr(10).join(sections_html)}
  </main>
  <footer>
    <span>{XPROBE_WORDMARK_HTML} v{ver_esc} &middot; Apache-2.0 &middot; 100% local in-memory viewer</span>
    <div class="footer-links">
      <a href="../">Web App</a>
      <a href="./index.md">Markdown</a>
      <a href="../llms-full.txt">llms-full.txt</a>
      <a href="../LICENSE">License</a>
      <a href="../THIRD_PARTY_LICENSES.txt">Notices</a>
      <a href="{repo_url}">GitHub</a>
    </div>
  </footer>
</body>
</html>
"""


def extract_prose_for_ste_check() -> str:
    """Return plain descriptive prose from all SEO_PAGES for ASD-STE100 verification."""
    lines: list[str] = []
    for page in SEO_PAGES:
        lines.append(page.description)
        lines.append(page.lead)
        for sec in page.sections:
            lines.extend(sec.paragraphs)
            for _label, detail in sec.bullets:
                lines.append(detail)
        for faq in page.faqs:
            lines.append(faq.question)
            lines.append(faq.answer)
    return "\n".join(lines)
