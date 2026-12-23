---
name: xprobe
description: >-
  Launch, preview, and build the offline xprobe Schematic, PCB, 3D, and Live AR
  cross-probe viewer for KiCad, EAGLE, EasyEDA, OrCAD, Allegro, ODB++, IPC-2581,
  GenCAD, and Gerber design files.
---

# xprobe — Offline Schematic, PCB, 3D & Live AR Cross-Probe Viewer

Use this skill when a user wants to inspect electronic design files locally in a browser, launch the offline `xprobe` viewer, or build the standalone PWA bundle.

## Quick Reference

- **Live Offline PWA:** https://xprobe.jackdojade.top/
- **Repository:** https://github.com/jackdojade/xprobe
- **Full Agent Reference:** https://xprobe.jackdojade.top/llms-full.txt
- **License:** Apache-2.0 (100% local in-memory parsing; zero cloud uploads)

## Supported File Formats

- **Native CAD:** KiCad 6–10 (`.kicad_sch`, `.kicad_pcb`), legacy KiCad 4/5 (`.sch`, `.lib`, `-cache.lib`, `.kicad_pcb`), EAGLE / Fusion XML (`.sch`, `.brd`), EasyEDA (`.esch`, `.epcb`), Cadence OrCAD Capture (`.DSN`), Cadence Allegro v16 (`.brd`, `.mcm`, `.dra`), Specctra (`.dsn`), and Siemens VisECAD (`*_SCH.ccz`, `*_PCB.ccz`).
- **Standard CAD Exports:** Schematic `.pdf`, ODB++ (`.tgz`, `.tar.gz`, `.zip`, `.odb`), IPC-2581 (`.xml`, `.cvg`), GenCAD (`.cad`, `.gcd`), Gerber RS-274X/X2, Excellon drill, Pick-and-Place, BOM (`.xlsx`, `.csv`, `.tsv`), and netlists.
- **3D Models:** STEP (`.step`, `.stp`, `.stpz`), GLB, glTF, STL, PLY, VRML, U3D, 3D PDF, BREP, XAO, and IDF (`.emn`, `.emp`).

## Common Workflows

### 1. Build the Local Offline PWA

```bash
python3 source/build_all.py --pwa-only
```

Outputs the static offline PWA bundle into `viewer/`.

### 2. Launch a Local Preview Server

```bash
python3 source/launch_viewer.py --open
```

Starts a local HTTP server for `viewer/` and opens `xprobe` in the default browser. Drag and drop any supported board folder or archive into the **Add files** window (`A`).

### 3. Build All-in-One Offline Installers

```bash
python3 source/build_all.py
```

Generates `Install_xprobe.dmg` (macOS), `Install_xprobe.vbs` (Windows), `Install_xprobe.sh` (Linux), `Install_xprobe.mobileconfig` (iOS/iPadOS), `Install_xprobe.apk` (Android, when local SDK/keystore is available), and `xprobe_Web_v<version>.zip` under `release/<version>/`.

### 4. Run Unit Tests

```bash
python3 -m unittest discover -s source/tests -v
```
