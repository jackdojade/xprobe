#!/usr/bin/env bash
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.0.3
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
#
# Silent one-click macOS GUI installer for xprobe (Standalone Offline Web App).
# Installs a native universal Mach-O WKWebView ~/Applications/xprobe.app with
# its own Dock logo, Menu Bar, and Desktop icon (zero Terminal, zero server, zero browser chrome).
set -euo pipefail

INSTALLER_APP=""
RESET_PROFILE=0
for arg in "$@"; do
  case "$arg" in
    --reset-profile)
      RESET_PROFILE=1
      ;;
    *)
      if [ -z "$INSTALLER_APP" ]; then
        INSTALLER_APP="$arg"
      fi
      ;;
  esac
done

if [ -z "$INSTALLER_APP" ]; then
  RES_DIR="$(cd "$(dirname "$0")" && pwd)"
  INSTALLER_APP="$(cd "$RES_DIR/../.." && pwd)"
fi
INSTALLER_APP="${INSTALLER_APP%/}"
ROOT_DIR="$(cd "$INSTALLER_APP/.." && pwd)"
APP_BIN="$INSTALLER_APP/Contents/Resources/SCH-PCB Viewer"
RESET_SCRIPT_SRC="$INSTALLER_APP/Contents/Resources/reset-profile.sh"

# Prefer embedded viewer/ inside this all-in-one .app bundle; fall back to sibling viewer/
if [ -f "$INSTALLER_APP/Contents/Resources/viewer/index.html" ]; then
  SRC_VIEWER="$INSTALLER_APP/Contents/Resources/viewer"
else
  SRC_VIEWER="$ROOT_DIR/viewer"
fi

if [ ! -f "$SRC_VIEWER/index.html" ]; then
  /usr/bin/osascript -e "display alert \"xprobe Installer\" message \"Could not find viewer assets inside this installer bundle.\" as critical" >/dev/null 2>&1 || true
  exit 1
fi

APPS_DIR="$HOME/Applications"
APP_BUNDLE="$APPS_DIR/xprobe.app"
APP_CONTENTS="$APP_BUNDLE/Contents"
APP_MACOS="$APP_CONTENTS/MacOS"
APP_RESOURCES="$APP_CONTENTS/Resources"
APP_VIEWER="$APP_RESOURCES/viewer"

/bin/mkdir -p "$APPS_DIR"
/bin/rm -rf "$APP_BUNDLE"
/bin/mkdir -p "$APP_MACOS" "$APP_VIEWER"

# 1. Install native universal WKWebView binary + viewer assets + reset-profile.sh + macOS AppIcon.icns
/bin/cp "$APP_BIN" "$APP_MACOS/SCH-PCB Viewer"
/bin/chmod +x "$APP_MACOS/SCH-PCB Viewer"
/bin/cp -R "$SRC_VIEWER"/. "$APP_VIEWER/"

if [ -f "$RESET_SCRIPT_SRC" ]; then
  /bin/cp "$RESET_SCRIPT_SRC" "$APP_RESOURCES/reset-profile.sh"
  /bin/chmod 0755 "$APP_RESOURCES/reset-profile.sh"
fi

if [ -f "$SRC_VIEWER/icons/app.icns" ]; then
  /bin/cp "$SRC_VIEWER/icons/app.icns" "$APP_RESOURCES/AppIcon.icns"
elif [ -f "$INSTALLER_APP/Contents/Resources/AppIcon.icns" ]; then
  /bin/cp "$INSTALLER_APP/Contents/Resources/AppIcon.icns" "$APP_RESOURCES/AppIcon.icns"
fi

# 2. Write Info.plist (regular foreground macOS app so our logo appears in the Dock & Cmd+Tab)
/bin/cat > "$APP_CONTENTS/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleDisplayName</key>
  <string>xprobe</string>
  <key>CFBundleExecutable</key>
  <string>SCH-PCB Viewer</string>
  <key>CFBundleIconFile</key>
  <string>AppIcon.icns</string>
  <key>CFBundleIdentifier</key>
  <string>top.jackdojade.xprobe</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>xprobe</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>1.0.3</string>
  <key>CFBundleVersion</key>
  <string>1.0.3</string>
  <key>LSMinimumSystemVersion</key>
  <string>11.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>NSCameraUsageDescription</key>
  <string>xprobe uses the camera only when Live AR View or Camera Setup Preview is active.</string>
</dict>
</plist>
PLIST

# 3. Clear extended attributes, ad-hoc sign, and force LaunchServices to refresh the icon
/usr/bin/xattr -cr "$APP_BUNDLE" 2>/dev/null || true
/usr/bin/codesign --force --deep --sign - "$APP_BUNDLE" >/dev/null 2>&1 || true
/usr/bin/touch "$APP_BUNDLE"
LSREG="/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
if [ -x "$LSREG" ]; then
  "$LSREG" -f "$APP_BUNDLE" >/dev/null 2>&1 || true
fi

# 4. Add Desktop icon pointing to ~/Applications/xprobe.app
if [ -d "$HOME/Desktop" ]; then
  /bin/rm -f "$HOME/Desktop/xprobe.app"
  /bin/ln -s "$APP_BUNDLE" "$HOME/Desktop/xprobe.app"
fi

# 4b. Optionally reset persistent macOS WKWebView storage when --reset-profile is passed
if [ "$RESET_PROFILE" -eq 1 ]; then
  if [ -x "$APP_RESOURCES/reset-profile.sh" ]; then
    "$APP_RESOURCES/reset-profile.sh"
  elif [ -f "$RESET_SCRIPT_SRC" ]; then
    /usr/bin/env bash "$RESET_SCRIPT_SRC"
  else
    echo "Error: Could not find reset-profile.sh helper script." >&2
    exit 1
  fi
fi

# 5. Offer immediate launch via native macOS dialog (no Terminal window)
if [ "${XPROBE_NO_LAUNCH:-0}" != "1" ]; then
  CHOICE="$(/usr/bin/osascript -e 'button returned of (display dialog "xprobe v1.0.3 has been installed to Applications and added to your Desktop." with title "xprobe Installed" buttons {"Done", "Launch Now"} default button "Launch Now")' 2>/dev/null || echo "Launch Now")"
  if [ "$CHOICE" = "Launch Now" ]; then
    /usr/bin/open "$APP_BUNDLE"
  fi
fi
