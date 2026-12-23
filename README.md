<!--
Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.16.0
© 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
-->

# xprobe

**xprobe** is an offline Schematic, PCB, 3D model, and Live AR cross-probing app for hardware engineers. You can open **native CAD** files directly — **KiCad 6–10** (`.kicad_sch`, `.kicad_pcb`), **legacy KiCad 4/5** (`.sch` with optional `.lib` or `-cache.lib`, `.kicad_pcb`), **EAGLE / Fusion XML** (`.sch`, `.brd`), **EasyEDA** (`.esch`, `.epcb`), **Cadence OrCAD Capture OLE2** (`.DSN`), **Cadence Allegro v16** (`.brd`, `.mcm`, `.dra`), and **Specctra** (`.dsn`) — as well as **Siemens VisECAD** files (`*_SCH.ccz`, `*_PCB.ccz`), standard CAD exports (Schematic `.pdf`, ODB++, IPC-2581, GenCAD, Gerber/Excellon, BOM `.xlsx`, and netlists), and optional 3D models (`.glb`, `.gltf`, `.step`, `.stpz`, `.u3d`, 3D `.pdf`, `.wrl`, `.ply`, `.stl`, `.brep`, `.xao`, `.emn/.emp`). The app does all parsing, rendering, camera tracking, and cross-probing locally on your device. No remote server, cloud upload, or terminal window is necessary.

## Repository Structure

```text
xprobe/
├── LICENSE                         # Apache-2.0 license and third-party notices
├── README.md                       # Project overview and install instructions
├── DEPLOY.md                       # Web deployment instructions for the static PWA
├── viewer/                         # Static offline PWA (for local preview or HTTPS hosting)
└── source/                         # Builder scripts, UI source, vendored libraries, and templates
    ├── build_all.py                # Rebuilds viewer/ and installers into local release/<version>/
    ├── launch_viewer.py            # Optional local HTTP server for developer tests
    ├── viewer_builder.py           # PWA and single-file installer generator
    ├── viewer_ui.py                # Viewer HTML, CSS, 3D WebGL2 renderer, Live AR UI, and shell JS
    ├── macos_template/             # Native universal WKWebView macOS app template & Objective-C source (src/)
    └── vendor/                     # Vendored offline libraries, parsers, fonts, and icons
```

---

## Option 1: Offline Install (Single-File Installers)

For air-gapped environments or file supply without a web server, download the installer for your operating system from **GitHub Releases** (or build locally into `release/1.16.0/` with `python3 source/build_all.py`). Each installer is self-contained. No internet connection, other file, or background server is necessary.

| Platform | Release File (`v1.16.0`) | Install Procedure |
| :--- | :--- | :--- |
| **macOS** | `Install_xprobe.dmg` | Open the `.dmg` disk image and double-click `Install xprobe.app`. The installer puts a native `WKWebView` app in `~/Applications/xprobe.app` with a Dock icon and a Desktop shortcut. |
| **Windows** | `Install_xprobe.vbs` | Double-click the `.vbs` file. The installer extracts the files to `%LOCALAPPDATA%\xprobe\` and creates Desktop and Start Menu shortcuts with no console window. |
| **Linux** | `Install_xprobe.sh` | Run `chmod +x Install_xprobe.sh && ./Install_xprobe.sh`. The installer puts the files in `~/.local/share/xprobe/` and creates Desktop and Application Menu entries. |
| **Android** | `Install_xprobe.apk` | Copy the file to your phone or tablet and tap it to install. Enable **Install unknown apps** if the operating system asks. The installer adds a native offline WebView app with camera permission and a multi-file picker. |
| **iPhone / iPad** | `Install_xprobe.mobileconfig` | Open the file on iOS (through AirDrop, Files, or Mail), tap **Allow**, then open **Settings → Profile Downloaded → Install**. This adds a full-screen offline **xprobe** icon to the Home Screen. |
| **Web Server (PWA)** | `xprobe_Web_v1.16.0.zip` | Unpack the archive onto an HTTPS static host (Nginx, Apache, Netlify, Cloudflare Pages, or Vercel). Refer to [DEPLOY.md](DEPLOY.md) for instructions. |

---

## Option 2: Install from a Self-Hosted Web App (HTTPS)

You can host the static PWA on Cloudflare Pages, Netlify, Vercel, or an internal HTTPS server. Refer to [DEPLOY.md](DEPLOY.md) for deployment procedures and use `xprobe_Web_v1.16.0.zip` from **GitHub Releases** (or the local `viewer/` folder).

1. Open the deployed HTTPS URL on your device.
2. Install xprobe for offline use:
   - **Desktop (Chrome or Edge):** Click **Install app** (or the install icon in the address bar).
   - **Desktop (Safari on macOS):** Click **File → Add to Dock**.
   - **Android (Chrome or Edge):** Tap **Install app** (or **Menu → Install app**).
   - **iPhone or iPad (Safari):** Tap **Share → Add to Home Screen**.

The Service Worker caches all runtime files (`pdf.js`, `opencv.js`, `ar_engine.js`, `processor.js`, lazy-loaded `vendor/native_cad.js`, fonts, and icons) on the first load. After that, xprobe operates fully offline.

---

## Security and Privacy Architecture

- **Local memory processing:** xprobe parses all selected design files (schematics, PCB outputs, BOM spreadsheets, netlists, and 3D models) in local device memory (RAM). xprobe does not upload files to a remote server. Live AR camera frames stay in local memory. xprobe does not record or transmit camera frames. Use **Settings → Clear Local Data** to erase session data and browser cache.
- **Strict CSP and HTTP headers:** The `viewer/_headers` file sets these security headers (and `viewer/index.html` embeds a matching `<meta http-equiv="Content-Security-Policy">` tag for offline `file://` and desktop shells, omitting directives ignored in `<meta>`):
  - `script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval'`
  - `connect-src 'self' data: blob:`
  - `frame-ancestors 'none'` and `form-action 'none'`
  - `Permissions-Policy: camera=(self)`
  - HSTS, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: no-referrer`
- **Hardened macOS `WKWebView` shell:** `Install_xprobe.dmg` builds its universal (`arm64` + `x86_64`) `SCH-PCB Viewer` binary from auditable Objective-C source in `source/macos_template/src/main.m`. It loads bundled viewer assets with directory-scoped `file://` access (without `allowFileAccessFromFileURLs`), installs a compiled `WKContentRuleList` blocking outbound `http`/`https`/`ws`/`wss`/`ftp` requests, restricts in-app navigation to the bundled `viewer/` directory via `WKNavigationDelegate`, and routes external `http`/`https`/`mailto` links (including `target="_blank"`) to the default system browser or mail client via `NSWorkspace`. Use `reset-profile.sh` (`top.jackdojade.xprobe`) to clear local WebKit storage.
- **Parser and PDF.js safeguards:** Embedded PDF.js operates with `isEvalSupported: false` and `enableScripting: false`. The TAR, ZIP, GZIP, EDIF, and BOM parsers apply decompression limits, recursion-depth limits, and range limits.

---

## Rebuild from Source

Python 3.9 or newer (standard library only) is necessary to rebuild xprobe. macOS `.dmg` packaging compiles `source/macos_template/src/main.m` into a universal (`arm64` + `x86_64`, macOS 11.0+) binary using `clang` and `lipo`, then packs the disk image with `hdiutil` on macOS (skipped cleanly on Linux and Windows). Optional Android APK generation uses a local Android SDK (`aapt2`, `d8`, `zipalign`, `apksigner`) and JDK (`javac`, `keytool`).

```bash
# Rebuild viewer/ PWA and all installers into local release/1.16.0/
python3 source/build_all.py

# Build a specified version into local release/<version>/
python3 source/build_all.py --version 1.16.0

# Rebuild only the local viewer/ PWA
python3 source/build_all.py --pwa-only

# Skip the Android APK if the Android SDK is not installed
python3 source/build_all.py --skip-apk
```

### Android Signing Keystore (Local Only)

By default, `source/viewer_builder.py` looks for `source/vendor/android-release.jks` (not included in Git). You can set a different keystore path, alias, and password with environment variables or a local `.env` file:

```bash
ANDROID_KEYSTORE_PATH=/path/to/release.jks
ANDROID_KEYSTORE_ALIAS=schpcbviewer
ANDROID_KEYSTORE_PASS=your-keystore-password
```

### Local Developer Preview

```bash
python3 source/launch_viewer.py --open
```

---

## License and Third-Party Components

Copyright 2026 Viktar Hryhoryeu. Licensed with the **Apache License, Version 2.0**. Refer to [LICENSE](LICENSE) for full license terms and third-party notices (Mozilla PDF.js, OpenCV.js, Roboto, Roboto Mono, Space Grotesk, Google Material Icons and Material Symbols, and buycoffee.to brand assets).

xprobe includes a new internal vector font (`source/vendor/native_cad/00_common.js` and `viewer/vendor/native_cad.js`) for native CAD silkscreen and assembly text. It contains printable ASCII characters, lowercase letters with descenders, and symbols (`°`, `µ`, `Ω`). Copyright 2026 Viktar Hryhoryeu. The **Apache License, Version 2.0** applies to this vector font. xprobe does not include third-party vector font files or GPL font data.

External sources (no code or files included): `arucogrid.com` (Sebastian Bitsch, all rights reserved), `ARDW` (`ubicomplab/ar-debug-workbench`, GPL-3.0), and `KiCad` (`kicad.org`, GPL-3.0-or-later).
