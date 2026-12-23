#!/usr/bin/env python3
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.16.0
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
"""Static SEO/AEO documentation pages, Markdown mirrors, llms-full.txt, and How-to-use modal generator for xprobe."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from html import escape as html_escape

XPROBE_WORDMARK_HTML = (
    '<span class="xprobe-wordmark">'
    '<span class="xprobe-x">x</span><span class="xprobe-probe">probe</span>'
    "</span>"
)


@dataclass(frozen=True)
class AppModeSpec:
    demo_id: str
    title: str
    tag: str
    image: str
    description: str


@dataclass(frozen=True)
class FileCombinationRow:
    combination_html: str
    combination_md: str
    modes: str
    pros_html: str
    pros_md: str
    cons_html: str
    cons_md: str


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


APP_MODES_INTRO = (
    "xprobe operates fully offline in local device memory and gives five synchronized inspection modes."
)

APP_MODES: tuple[AppModeSpec, ...] = (
    AppModeSpec(
        demo_id="cross-probe",
        title="Cross-probe",
        tag="Dual pane",
        image="howto/mode-cross-probe.webp",
        description="Shows two synchronized panes side by side so a click in one pane highlights the related item in the other pane.",
    ),
    AppModeSpec(
        demo_id="schematic",
        title="Schematic",
        tag="SCH",
        image="howto/mode-schematic.webp",
        description="Shows multi-sheet schematics from native CAD, VisECAD, or PDF files with a Properties panel, sheet tree, and selection filter.",
    ),
    AppModeSpec(
        demo_id="pcb",
        title="PCB layout",
        tag="PCB",
        image="howto/mode-pcb.webp",
        description="Shows 2D copper, silkscreen, soldermask, and drill layers from native CAD, ODB++, IPC-2581, GenCAD, or Gerber files with layer controls.",
    ),
    AppModeSpec(
        demo_id="3d",
        title="3D model",
        tag="3D",
        image="howto/mode-3d.webp",
        description="Shows an interactive WebGL2 3D board and optional 3D CAD model with ViewCube, X-Ray mode, and part or net inspection.",
    ),
    AppModeSpec(
        demo_id="ar",
        title="Live AR view",
        tag="AR",
        image="howto/mode-ar.webp",
        description="Projects PCB footprints, pads, tracks, and nets onto a physical board through your camera with offline OpenCV.js and ArUco alignment.",
    ),
)

FILE_COMBINATIONS_INTRO_HTML = (
    'Open <strong>Add files</strong> (<span class="howto-kbd howto-single-key" data-single-key="A">A</span>) '
    "and add files together or one after the other. "
    f"{XPROBE_WORDMARK_HTML} automatically detects the file set."
)
FILE_COMBINATIONS_INTRO_MD = (
    "Open **Add files** (`A`) and add files together or one after the other. "
    "xprobe automatically detects the file set."
)

FILE_COMBINATIONS_ROWS: tuple[FileCombinationRow, ...] = (
    FileCombinationRow(
        combination_html="<strong>Native CAD pair</strong><br />KiCad 6&ndash;10 (<code>.kicad_sch</code> + <code>.kicad_pcb</code>), legacy KiCad 4/5 (<code>.sch</code> + <code>.kicad_pcb</code>), EAGLE XML (<code>.sch</code> + <code>.brd</code>), EasyEDA (<code>.esch</code> + <code>.epcb</code>), or OrCAD <code>.DSN</code> + Allegro v16 <code>.brd</code>",
        combination_md="**Native CAD pair** — KiCad 6–10 (`.kicad_sch` + `.kicad_pcb`), legacy KiCad 4/5 (`.sch` + `.kicad_pcb`), EAGLE XML (`.sch` + `.brd`), EasyEDA (`.esch` + `.epcb`), or OrCAD `.DSN` + Allegro v16 `.brd`",
        modes="Cross-probe, SCH, PCB, 3D, AR",
        pros_html="Opens native CAD files directly with no export. Shows clickable symbols, pins, nets, and 2D/3D/AR cross-probe links.",
        pros_md="Opens native CAD files directly with no export. Shows clickable symbols, pins, nets, and 2D/3D/AR cross-probe links.",
        cons_html=f"{XPROBE_WORDMARK_HTML} cannot cross-probe SCH and PCB if one file is missing. An export to ODB++, IPC-2581, or EDIF is necessary for encrypted or unsupported binary revisions (for example, Allegro v17 and newer, legacy binary EAGLE, or Altium).",
        cons_md="xprobe cannot cross-probe SCH and PCB if one file is missing. An export to ODB++, IPC-2581, or EDIF is necessary for encrypted or unsupported binary revisions (for example, Allegro v17 and newer, legacy binary EAGLE, or Altium).",
    ),
    FileCombinationRow(
        combination_html="<strong>Optional: Legacy KiCad symbol library</strong><br /><code>.lib</code> or <code>-cache.lib</code> with legacy KiCad <code>.sch</code>",
        combination_md="**Optional: Legacy KiCad symbol library** — `.lib` or `-cache.lib` with legacy KiCad `.sch`",
        modes="Enriches legacy SCH",
        pros_html="Shows full symbol outlines and pin links for legacy KiCad 4/5 schematics.",
        pros_md="Shows full symbol outlines and pin links for legacy KiCad 4/5 schematics.",
        cons_html=f"Without a symbol library, {XPROBE_WORDMARK_HTML} shows placeholder symbols and an information notice.",
        cons_md="Without a symbol library, xprobe shows placeholder symbols and an information notice.",
    ),
    FileCombinationRow(
        combination_html="<strong>Native PCB / Specctra</strong><br /><code>.kicad_pcb</code>, EAGLE/Allegro v16 <code>.brd</code> (<code>.mcm</code>/<code>.dra</code>), EasyEDA <code>.epcb</code>, or Specctra <code>.dsn</code>",
        combination_md="**Native PCB / Specctra** — `.kicad_pcb`, EAGLE/Allegro v16 `.brd` (`.mcm`/`.dra`), EasyEDA `.epcb`, or Specctra `.dsn`",
        modes="PCB, 3D, AR",
        pros_html="Shows board outline, copper layers, pads, tracks, components, and nets with no Gerber or ODB++ export.",
        pros_md="Shows board outline, copper layers, pads, tracks, components, and nets with no Gerber or ODB++ export.",
        cons_html="No schematic view until paired with a schematic file.",
        cons_md="No schematic view until paired with a schematic file.",
    ),
    FileCombinationRow(
        combination_html="<strong>VisECAD pair</strong><br /><code>*_SCH.ccz</code> + <code>*_PCB.ccz</code>",
        combination_md="**VisECAD pair** — `*_SCH.ccz` + `*_PCB.ccz`",
        modes="Cross-probe, SCH, PCB, 3D, AR",
        pros_html="Full native cross-probe, pin and net links, and sheet hierarchy with two files.",
        pros_md="Full native cross-probe, pin and net links, and sheet hierarchy with two files.",
        cons_html="Cannot cross-probe SCH and PCB if one file is missing.",
        cons_md="Cannot cross-probe SCH and PCB if one file is missing.",
    ),
    FileCombinationRow(
        combination_html="<strong>VisECAD single</strong><br /><code>*_SCH.ccz</code> or <code>*_PCB.ccz</code>",
        combination_md="**VisECAD single** — `*_SCH.ccz` or `*_PCB.ccz`",
        modes="SCH only, or PCB + 3D + AR",
        pros_html="Fast inspection of one view when the other file is not available.",
        pros_md="Fast inspection of one view when the other file is not available.",
        cons_html="No cross-probe between schematic and PCB.",
        cons_md="No cross-probe between schematic and PCB.",
    ),
    FileCombinationRow(
        combination_html="<strong>Generic full set</strong><br />SCH <code>.pdf</code> + PCB + BOM <code>.xlsx</code> + Netlist",
        combination_md="**Generic full set** — SCH `.pdf` + PCB + BOM `.xlsx` + Netlist",
        modes="Cross-probe, SCH, PCB, 3D, AR",
        pros_html="Full cross-probe across standard CAD exports, BOM data, and accurate pin links.",
        pros_md="Full cross-probe across standard CAD exports, BOM data, and accurate pin links.",
        cons_html="Four exported files from your CAD tool are necessary.",
        cons_md="Four exported files from your CAD tool are necessary.",
    ),
    FileCombinationRow(
        combination_html="<strong>Generic SCH + PCB</strong><br />SCH <code>.pdf</code> + ODB++ / IPC-2581 / GenCAD / Gerber",
        combination_md="**Generic SCH + PCB** — SCH `.pdf` + ODB++ / IPC-2581 / GenCAD / Gerber",
        modes="Cross-probe, SCH, PCB, 3D, AR",
        pros_html="Cross-probes RefDes and nets from PCB data with two files.",
        pros_md="Cross-probes RefDes and nets from PCB data with two files.",
        cons_html="No BOM MPN/value fields. Less accurate pin links on PDF schematics.",
        cons_md="No BOM MPN/value fields. Less accurate pin links on PDF schematics.",
    ),
    FileCombinationRow(
        combination_html="<strong>Generic SCH + Netlist</strong><br />SCH <code>.pdf</code> + <code>.edn</code>/<code>.net</code>/<code>.ipc</code>",
        combination_md="**Generic SCH + Netlist** — SCH `.pdf` + `.edn`/`.net`/`.ipc`",
        modes="SCH only",
        pros_html="Clickable components, pins, and net highlight on schematic PDFs without PCB data.",
        pros_md="Clickable components, pins, and net highlight on schematic PDFs without PCB data.",
        cons_html="No PCB, 3D, or Live AR views.",
        cons_md="No PCB, 3D, or Live AR views.",
    ),
    FileCombinationRow(
        combination_html="<strong>Generic SCH only</strong><br />SCH <code>.pdf</code>",
        combination_md="**Generic SCH only** — SCH `.pdf`",
        modes="SCH only (visual)",
        pros_html="Quick offline schematic PDF viewer with sheet navigation and zoom.",
        pros_md="Quick offline schematic PDF viewer with sheet navigation and zoom.",
        cons_html="No clickable components, nets, or cross-probing.",
        cons_md="No clickable components, nets, or cross-probing.",
    ),
    FileCombinationRow(
        combination_html="<strong>Generic PCB only</strong><br />ODB++, IPC-2581, GenCAD, or Gerber/Excellon",
        combination_md="**Generic PCB only** — ODB++, IPC-2581, GenCAD, or Gerber/Excellon",
        modes="PCB, 3D, AR",
        pros_html="Full 2D stackup, 3D board extrusion, and Live AR projection.",
        pros_md="Full 2D stackup, 3D board extrusion, and Live AR projection.",
        cons_html="No schematic view. Raw Gerber without X2 or IPC-D-356 has no nets or RefDes.",
        cons_md="No schematic view. Raw Gerber without X2 or IPC-D-356 has no nets or RefDes.",
    ),
    FileCombinationRow(
        combination_html="<strong>Optional: BOM</strong><br /><code>.xlsx</code> (added to any set)",
        combination_md="**Optional: BOM** — `.xlsx` (added to any set)",
        modes="Enriches all modes",
        pros_html="Adds MPN, manufacturer, value, description, and DNP status to Properties and Search.",
        pros_md="Adds MPN, manufacturer, value, description, and DNP status to Properties and Search.",
        cons_html="Properties and Search show only CAD-embedded fields.",
        cons_md="Properties and Search show only CAD-embedded fields.",
    ),
    FileCombinationRow(
        combination_html="<strong>Optional: Netlist</strong><br />EDIF, KiCad, IPC-D-356, and other netlist formats",
        combination_md="**Optional: Netlist** — EDIF, KiCad, IPC-D-356, and other netlist formats",
        modes="Enriches SCH, PCB, Gerber, 3D",
        pros_html="Adds net names and pad links to Gerber and PDF schematics. Lets 3D XY mapping work without PCB (IPC-D-356).",
        pros_md="Adds net names and pad links to Gerber and PDF schematics. Lets 3D XY mapping work without PCB (IPC-D-356).",
        cons_html="Raw Gerber has no net data. PDF schematics do not have pin-level links.",
        cons_md="Raw Gerber has no net data. PDF schematics do not have pin-level links.",
    ),
    FileCombinationRow(
        combination_html="<strong>Optional: 3D model</strong><br /><code>.glb</code>, <code>.step</code>, <code>.stl</code>, <code>.wrl</code>, <code>.emn</code>, and other 3D formats",
        combination_md="**Optional: 3D model** — `.glb`, `.step`, `.stl`, `.wrl`, `.emn`, and other 3D formats",
        modes="3D (alone or cross-probed)",
        pros_html="Shows mechanical 3D parts. Formats like <code>.glb</code>, <code>.step</code>, and <code>.emn</code> keep RefDes names.",
        pros_md="Shows mechanical 3D parts. Formats like `.glb`, `.step`, and `.emn` keep RefDes names.",
        cons_html="3D mode shows only the extruded PCB substrate and copper layers.",
        cons_md="3D mode shows only the extruded PCB substrate and copper layers.",
    ),
)

SEO_PAGES: tuple[SeoPageSpec, ...] = (
    SeoPageSpec(
        slug="faq",
        nav_label="FAQ & privacy",
        title="FAQ, App Modes, Privacy & Offline Installers — xprobe",
        h1="FAQ, App Modes, Privacy, and Offline Installers",
        description=(
            "Overview of xprobe inspection modes, offline privacy, zero-upload RAM "
            "execution, Apache-2.0 license, and standalone desktop and mobile installers."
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
    SeoPageSpec(
        slug="formats",
        nav_label="Supported formats",
        title="Supported PCB & Schematic Formats — xprobe",
        h1="Supported PCB and Schematic Formats",
        description=(
            "See all native CAD, standard fabrication, BOM, netlist, file combinations, "
            "and 3D model formats that xprobe opens locally without cloud uploads."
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
        nav_label="ODB++ & IPC-2581 viewer",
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
)

SEO_PAGE_SLUGS: tuple[str, ...] = tuple(page.slug for page in SEO_PAGES)

_XPROBE_WORD_RE = re.compile(r"\bxprobe\b")

_HOTKEY_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bCtrl\+Shift\+M\b"), '<span class="howto-kbd howto-mod-key" data-mod-key="⇧M">Ctrl+⇧+M</span>'),
    (re.compile(r"\bCtrl\+F\b"), '<span class="howto-kbd howto-mod-key" data-mod-key="F">Ctrl+F</span>'),
    (re.compile(r"\bShift\+Left\b"), '<span class="howto-kbd">⇧&larr;</span>'),
    (re.compile(r"\bShift\+Right\b"), '<span class="howto-kbd">⇧&rarr;</span>'),
    (re.compile(r"\bShift\+Up\b"), '<span class="howto-kbd">⇧&uarr;</span>'),
    (re.compile(r"\bShift\+Down\b"), '<span class="howto-kbd">⇧&darr;</span>'),
    (re.compile(r"\(key ([1-5])\)"), r'(<span class="howto-kbd howto-single-key" data-single-key="\1">\1</span>)'),
    (re.compile(r"\(I/P\)"), '(<span class="howto-kbd howto-single-key" data-single-key="I">I</span> / <span class="howto-kbd howto-single-key" data-single-key="P">P</span>)'),
    (re.compile(r"\(([OHX])\)"), r'(<span class="howto-kbd howto-single-key" data-single-key="\1">\1</span>)'),
    (re.compile(r"\bwith ([VH])\b"), r'with <span class="howto-kbd howto-single-key" data-single-key="\1">\1</span>'),
    (re.compile(r"\bPress ([VH])\b"), r'Press <span class="howto-kbd howto-single-key" data-single-key="\1">\1</span>'),
)


def _render_copy_html(text: str, *, format_hotkeys: bool = True) -> str:
    """HTML-escape prose, style visible xprobe mentions, and format hotkeys as .howto-kbd badges."""
    escaped = html_escape(text)
    rendered = _XPROBE_WORD_RE.sub(XPROBE_WORDMARK_HTML, escaped)
    if format_hotkeys:
        for pat, repl in _HOTKEY_REPLACEMENTS:
            rendered = pat.sub(repl, rendered)
    return rendered


def _render_modes_gallery_modal_html() -> str:
    """Render the brief 5-mode gallery used at the top of the FAQ & privacy modal tab."""
    cards: list[str] = []
    for mode in APP_MODES:
        cards.append(
            f'            <div class="howto-mode-card">\n'
            f'              <div class="howto-mode-media" data-howto-demo="{html_escape(mode.demo_id, quote=True)}">\n'
            f'                <img src="./{mode.image}" alt="{html_escape(mode.title, quote=True)}" loading="lazy" decoding="async" />\n'
            f'              </div>\n'
            f'              <div class="howto-mode-copy">\n'
            f'                <div class="howto-mode-head">\n'
            f'                  <span class="howto-mode-title">{html_escape(mode.title)}</span>\n'
            f'                </div>\n'
            f'                <p>{_render_copy_html(mode.description)}</p>\n'
            f'              </div>\n'
            f'            </div>'
        )
    return (
        f'          <p class="howto-intro">{_render_copy_html(APP_MODES_INTRO)}</p>\n'
        f'          <div class="howto-mode-list" id="howto-mode-track" role="region" aria-label="Modes gallery" tabindex="0">\n'
        + "\n".join(cards)
        + "\n          </div>"
    )


def _render_file_combinations_table_html(*, for_static_page: bool = False) -> str:
    """Render the File combinations table for Supported formats (modal and static page)."""
    rows_html: list[str] = []
    for row in FILE_COMBINATIONS_ROWS:
        rows_html.append(
            "              <tr>\n"
            f"                <td>{row.combination_html}</td>\n"
            f"                <td>{html_escape(row.modes)}</td>\n"
            f"                <td>{row.pros_html}</td>\n"
            f"                <td>{row.cons_html}</td>\n"
            "              </tr>"
        )
    if for_static_page:
        return (
            '    <section class="card">\n'
            "      <h2>File Combinations</h2>\n"
            f"      <p>{FILE_COMBINATIONS_INTRO_HTML}</p>\n"
            '      <div class="table-wrap">\n'
            '        <table class="comb-table">\n'
            "          <thead>\n"
            "            <tr>\n"
            "              <th>File combination</th>\n"
            "              <th>Available modes</th>\n"
            "              <th>Pros of adding</th>\n"
            "              <th>Cons of omitting</th>\n"
            "            </tr>\n"
            "          </thead>\n"
            "          <tbody>\n"
            + "\n".join(rows_html)
            + "\n          </tbody>\n"
            "        </table>\n"
            "      </div>\n"
            "    </section>"
        )
    return (
        '          <div class="howto-guide-card">\n'
        "            <h4>File Combinations</h4>\n"
        f'            <p class="howto-intro">{FILE_COMBINATIONS_INTRO_HTML}</p>\n'
        '            <table class="howto-table">\n'
        "              <colgroup>\n"
        '                <col class="howto-col-comb" />\n'
        '                <col class="howto-col-modes" />\n'
        '                <col class="howto-col-pros" />\n'
        '                <col class="howto-col-cons" />\n'
        "              </colgroup>\n"
        "              <thead>\n"
        "                <tr>\n"
        "                  <th>File combination</th>\n"
        "                  <th>Available modes</th>\n"
        "                  <th>Pros of adding</th>\n"
        "                  <th>Cons of omitting</th>\n"
        "                </tr>\n"
        "              </thead>\n"
        "              <tbody>\n"
        + "\n".join(rows_html)
        + "\n              </tbody>\n"
        "            </table>\n"
        "          </div>"
    )


def _render_howto_single_tab_html(page: SeoPageSpec, idx: int, *, active: bool = False) -> str:
    cls = "gem-seg-btn active" if active else "gem-seg-btn"
    sel = "true" if active else "false"
    tabindex = "0" if active else "-1"
    return (
        f'        <button type="button" class="{cls}" id="howto-tab-{idx}" role="tab" '
        f'aria-selected="{sel}" aria-controls="howto-panel-{idx}" tabindex="{tabindex}" '
        f'data-howto-tab="{idx}" data-howto-slug="{html_escape(page.slug, quote=True)}">'
        f"{html_escape(page.nav_label)}</button>"
    )


def _render_howto_single_panel_html(page: SeoPageSpec, idx: int, *, active: bool = False) -> str:
    shot_alt_esc = html_escape(page.screenshot_alt, quote=True)
    panel_cls = "howto-panel howto-guide-panel active" if active else "howto-panel howto-guide-panel"
    body_blocks: list[str] = []

    if page.slug == "faq":
        body_blocks.append(_render_modes_gallery_modal_html())
        body_blocks.append(
            f'          <div class="howto-guide-heading">\n'
            f'            <h3>{html_escape(page.h1)}</h3>\n'
            f'            <p>{_render_copy_html(page.lead)}</p>\n'
            f'          </div>'
        )
    else:
        body_blocks.append(
            f'          <div class="howto-guide-hero">\n'
            f'            <div class="howto-guide-hero-copy">\n'
            f'              <h3>{html_escape(page.h1)}</h3>\n'
            f'              <p>{_render_copy_html(page.lead)}</p>\n'
            f'            </div>\n'
            f'            <img class="howto-guide-shot" src="./{page.screenshot}" alt="{shot_alt_esc}" loading="lazy" decoding="async" />\n'
            f'          </div>'
        )

    for sec in page.sections:
        sec_lines = ['          <div class="howto-guide-card">', f"            <h4>{html_escape(sec.heading)}</h4>"]
        for para in sec.paragraphs:
            sec_lines.append(f"            <p>{_render_copy_html(para)}</p>")
        if sec.bullets:
            sec_lines.append("            <ul>")
            for label, detail in sec.bullets:
                sec_lines.append(
                    f"              <li><strong>{html_escape(label)}:</strong> {_render_copy_html(detail)}</li>"
                )
            sec_lines.append("            </ul>")
        sec_lines.append("          </div>")
        body_blocks.append("\n".join(sec_lines))

    if page.slug == "formats":
        body_blocks.append(_render_file_combinations_table_html(for_static_page=False))

    if page.faqs:
        faq_lines = ['          <div class="howto-guide-card">', "            <h4>Frequently Asked Questions</h4>"]
        for item in page.faqs:
            faq_lines.append('            <div class="howto-guide-faq">')
            faq_lines.append(f"              <h5>{_render_copy_html(item.question)}</h5>")
            faq_lines.append(f"              <p>{_render_copy_html(item.answer)}</p>")
            faq_lines.append("            </div>")
        faq_lines.append("          </div>")
        body_blocks.append("\n".join(faq_lines))

    tabindex_attr = ' tabindex="0"' if page.slug != "faq" else ""
    return (
        f'        <div class="{panel_cls}" id="howto-panel-{idx}" '
        f'data-howto-panel="{idx}" data-howto-slug="{html_escape(page.slug, quote=True)}" '
        f'role="tabpanel" aria-labelledby="howto-tab-{idx}"{tabindex_attr}>\n'
        + "\n".join(body_blocks)
        + "\n        </div>"
    )


def render_howto_faq_tab_html() -> str:
    """Render tab 0 (FAQ & privacy, default active) for #gem-howto-modal."""
    return _render_howto_single_tab_html(SEO_PAGES[0], 0, active=True)


def render_howto_faq_panel_html() -> str:
    """Render panel 0 (FAQ & privacy + 5 app modes) for #gem-howto-modal."""
    return _render_howto_single_panel_html(SEO_PAGES[0], 0, active=True)


def render_howto_tabs_after_hotkeys_html() -> str:
    """Render tabs 2..6 (Supported formats, 3D & Live AR, KiCad, ODB++ & IPC-2581, Gerber)."""
    return "\n".join(
        _render_howto_single_tab_html(page, idx, active=False)
        for idx, page in enumerate(SEO_PAGES[1:], start=2)
    )


def render_howto_panels_after_hotkeys_html() -> str:
    """Render panels 2..6 (Supported formats + File combinations, 3D & Live AR, KiCad, ODB++ & IPC-2581, Gerber)."""
    return "\n".join(
        _render_howto_single_panel_html(page, idx, active=False)
        for idx, page in enumerate(SEO_PAGES[1:], start=2)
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
    mode_lines = "\n".join(f"- **{m.title} ({m.tag}):** {m.description}" for m in APP_MODES)
    return f"""# xprobe (v{version}) — Offline Schematic, PCB, 3D & Live AR Cross-Probe Viewer

> {meta_description}

## Overview

{APP_MODES_INTRO}

{mode_lines}

## Launch

- **Web App (PWA):** {base}/
- **GitHub Repository:** {repo_url}
- **Offline Installers (macOS, Windows, Linux, Android, iOS):** {repo_url}/releases
- **Complete Agent Reference:** {base}/llms-full.txt

## Documentation Guides

{page_lines}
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
    if page.slug == "faq":
        lines.append("## App Modes")
        lines.append("")
        lines.append(APP_MODES_INTRO)
        lines.append("")
        for mode in APP_MODES:
            lines.append(f"- **{mode.title} ({mode.tag}):** {mode.description}")
        lines.append("")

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

    if page.slug == "formats":
        lines.append("## File Combinations")
        lines.append("")
        lines.append(FILE_COMBINATIONS_INTRO_MD)
        lines.append("")
        lines.append("| File combination | Available modes | Pros of adding | Cons of omitting |")
        lines.append("| --- | --- | --- | --- |")
        for row in FILE_COMBINATIONS_ROWS:
            lines.append(
                f"| {row.combination_md} | {row.modes} | {row.pros_md} | {row.cons_md} |"
            )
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
code {
  font-family: 'Roboto Mono', ui-monospace, monospace;
  font-size: 0.88em;
  background: var(--bg);
  padding: 1px 5px;
  border-radius: 4px;
  color: var(--ink);
}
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
.howto-kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 1px 6px;
  border-radius: 5px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--ink);
  font: 600 12px/1.35 'Roboto Mono', ui-monospace, monospace;
  white-space: nowrap;
}
.mode-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 14px;
  margin-top: 12px;
}
.mode-card {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.mode-card img {
  width: 100%;
  height: auto;
  display: block;
  border-bottom: 1px solid var(--border);
}
.mode-card-body { padding: 12px 14px; }
.mode-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.mode-card-title { font-weight: 600; font-size: 15px; color: var(--ink); }
.mode-card-tag {
  font: 600 11px/1 'Roboto Mono', monospace;
  padding: 3px 7px;
  border-radius: 999px;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--muted);
}
.mode-card-body p { margin: 0; font-size: 13.5px; line-height: 1.5; color: var(--muted); }
.table-wrap { overflow-x: auto; margin-top: 12px; }
.comb-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13.5px;
}
.comb-table th, .comb-table td {
  text-align: left;
  vertical-align: top;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
}
.comb-table th {
  color: var(--ink);
  background: var(--surface-2);
  font-weight: 600;
}
.comb-table td { color: var(--muted); }
.comb-table td strong { color: var(--ink); }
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

    if page.slug == "faq":
        mode_cards = "\n".join(
            f'        <article class="mode-card">\n'
            f'          <img src="../{mode.image}" alt="{html_escape(mode.title, quote=True)}" loading="lazy" decoding="async" />\n'
            f'          <div class="mode-card-body">\n'
            f'            <div class="mode-card-head">\n'
            f'              <span class="mode-card-title">{html_escape(mode.title)}</span>\n'
            f'            </div>\n'
            f'            <p>{_render_copy_html(mode.description)}</p>\n'
            f'          </div>\n'
            f'        </article>'
            for mode in APP_MODES
        )
        sections_html.append(
            '    <section class="card">\n'
            "      <h2>App Modes</h2>\n"
            f"      <p>{_render_copy_html(APP_MODES_INTRO)}</p>\n"
            '      <div class="mode-grid">\n'
            f"{mode_cards}\n"
            "      </div>\n"
            "    </section>"
        )

    for sec in page.sections:
        sec_parts = ['    <section class="card">', f"      <h2>{html_escape(sec.heading)}</h2>"]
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

    if page.slug == "formats":
        sections_html.append(_render_file_combinations_table_html(for_static_page=True))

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


def render_404_page_html(
    *,
    version: str,
    header_comment: str = "",
) -> str:
    """Render standalone /404.html with responsive PCB background and bottom-centered copy."""
    ver_esc = html_escape(version, quote=True)
    return f"""<!DOCTYPE html>
{header_comment}<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="referrer" content="no-referrer" />
  <title>404 - Not Found | xprobe</title>
  <meta name="robots" content="noindex" />
  <meta name="theme-color" content="#0b0d10" />
  <link rel="icon" type="image/svg+xml" href="/icons/icon.svg" />
  <link rel="icon" type="image/png" sizes="192x192" href="/icons/icon-192.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png" />
  <style>
@font-face {{
  font-family: 'Roboto';
  font-style: normal;
  font-weight: 400;
  font-display: swap;
  src: url('/fonts/roboto-400.woff2') format('woff2');
}}
@font-face {{
  font-family: 'Roboto';
  font-style: normal;
  font-weight: 600;
  font-display: swap;
  src: url('/fonts/roboto-600.woff2') format('woff2');
}}
@font-face {{
  font-family: 'Space Grotesk';
  font-style: normal;
  font-weight: 500;
  font-display: swap;
  src: url('/fonts/space-grotesk-500.woff2') format('woff2');
}}
@font-face {{
  font-family: 'Space Grotesk';
  font-style: normal;
  font-weight: 700;
  font-display: swap;
  src: url('/fonts/space-grotesk-700.woff2') format('woff2');
}}
:root {{
  --xp-c1: #38bdf8;
  --xp-c2: #c084fc;
  --xp-c3: #fb923c;
  --gem-ink: #f1f5f9;
}}
*, *::before, *::after {{ box-sizing: border-box; }}
html, body {{
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  background: #0b0d10;
  color: var(--gem-ink);
  font-family: 'Roboto', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  overflow: hidden;
}}
.bg-picture {{
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
  pointer-events: none;
}}
.bg-picture img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 46%;
  display: block;
}}
@media (orientation: portrait) {{
  .bg-picture img {{
    object-position: center 42%;
  }}
}}
.scrim {{
  position: fixed;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(
    to bottom,
    rgba(6, 10, 14, 0.08) 0%,
    rgba(6, 10, 14, 0.14) 42%,
    rgba(6, 10, 14, 0.72) 68%,
    rgba(6, 10, 14, 0.94) 100%
  );
}}
.content {{
  position: relative;
  z-index: 1;
  width: 100%;
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
  text-align: center;
  padding: 24px 20px calc(36px + env(safe-area-inset-bottom, 0px));
}}
h1 {{
  margin: 0 0 10px;
  font-family: 'Space Grotesk', 'Roboto', sans-serif;
  font-size: clamp(1.9rem, 5vw, 3.1rem);
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.12;
  color: #f8fafc;
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.75);
}}
.copy {{
  margin: 0 0 22px;
  max-width: 540px;
  font-size: clamp(0.98rem, 2.2vw, 1.12rem);
  line-height: 1.55;
  color: #e2e8f0;
  text-shadow: 0 1px 12px rgba(0, 0, 0, 0.85);
}}
.copy span {{
  display: block;
}}
.cta-btn {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.36em;
  padding: 12px 24px;
  border-radius: 999px;
  background: rgba(19, 19, 20, 0.86);
  border: 1px solid rgba(168, 199, 250, 0.45);
  color: #f1f5f9;
  font-size: 0.98rem;
  font-weight: 600;
  text-decoration: none;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);
  transition: background-color 140ms ease, border-color 140ms ease, transform 140ms ease;
}}
.cta-btn:hover {{
  background: rgba(30, 31, 32, 0.96);
  border-color: rgba(168, 199, 250, 0.85);
  transform: translateY(-1px);
  text-decoration: none;
}}
.cta-btn:focus-visible {{
  outline: 2px solid #a8c7fa;
  outline-offset: 3px;
}}
.xprobe-wordmark {{
  display: inline-flex;
  align-items: baseline;
  white-space: nowrap;
  font-family: 'Space Grotesk', sans-serif;
  letter-spacing: -0.03em;
}}
.xprobe-x {{
  font-weight: 700;
  background: linear-gradient(120deg, var(--xp-c1), var(--xp-c2) 55%, var(--xp-c3));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}}
.xprobe-probe {{
  font-weight: 500;
  color: var(--gem-ink);
}}
  </style>
</head>
<body>
  <picture class="bg-picture" aria-hidden="true">
    <source media="(orientation: portrait)" srcset="/icons/404-bg-portrait.webp" width="1080" height="1440" />
    <img src="/icons/404-bg-landscape.webp" alt="" width="1440" height="900" decoding="async" fetchpriority="high" />
  </picture>
  <div class="scrim" aria-hidden="true"></div>
  <main class="content" data-version="{ver_esc}">
    <h1>404 - not found</h1>
    <p class="copy">
      <span>Electronic circuits are powered by a magic smoke</span>
      <span>If it came out, it is not working anymore</span>
    </p>
    <a class="cta-btn" href="/" aria-label="Back to xprobe">Back to {XPROBE_WORDMARK_HTML}</a>
  </main>
</body>
</html>
"""


def extract_prose_for_ste_check() -> str:
    """Return plain descriptive prose from all SEO_PAGES and APP_MODES for ASD-STE100 verification."""
    lines: list[str] = [APP_MODES_INTRO]
    lines.extend(mode.description for mode in APP_MODES)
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
