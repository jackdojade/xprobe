#!/usr/bin/env bash
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.0.3
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
#
# Guarded macOS WKWebView profile reset helper for xprobe (top.jackdojade.xprobe).
# Deletes ONLY the three exact per-bundle WebKit storage directories under ~/Library:
#   - ~/Library/WebKit/top.jackdojade.xprobe
#   - ~/Library/Caches/top.jackdojade.xprobe
#   - ~/Library/HTTPStorages/top.jackdojade.xprobe
set -euo pipefail

BUNDLE_ID="top.jackdojade.xprobe"
SUBDIRS=("WebKit" "Caches" "HTTPStorages")

# 1. Verify HOME is set, non-empty, not root, and an existing directory.
if [ -z "${HOME:-}" ]; then
  echo "Error: HOME is unset or empty. Refusing to delete any files." >&2
  exit 1
fi

HOME_DIR="$HOME"
while [ "$HOME_DIR" != "/" ] && [ "${HOME_DIR%/}" != "$HOME_DIR" ]; do
  HOME_DIR="${HOME_DIR%/}"
done

if [ -z "$HOME_DIR" ] || [ "$HOME_DIR" = "/" ] || [ ! -d "$HOME_DIR" ]; then
  echo "Error: HOME does not resolve to a valid user directory: $HOME" >&2
  exit 1
fi

# 2. Refuse to reset while SCH-PCB Viewer is running so WebKit files are not locked.
if command -v pgrep >/dev/null 2>&1; then
  if pgrep -x "SCH-PCB Viewer" >/dev/null 2>&1; then
    echo "Error: xprobe (SCH-PCB Viewer) is currently running. Quit xprobe completely and run reset-profile.sh again." >&2
    exit 1
  fi
fi

LIB_DIR="${HOME_DIR}/Library"

# 3. Pre-flight symlink and exact-path verification across all parents and targets
#    before deleting anything.
if [ -L "$LIB_DIR" ]; then
  echo "Error: Refusing to delete because $LIB_DIR is a symlink." >&2
  exit 1
fi

if [ ! -e "$LIB_DIR" ]; then
  echo "xprobe macOS WKWebView storage directories are already absent (nothing to remove)."
  exit 0
fi

if [ ! -d "$LIB_DIR" ]; then
  echo "Error: $LIB_DIR exists but is not a directory. Refusing to continue." >&2
  exit 1
fi

RESOLVED_HOME="$(cd -P -- "$HOME_DIR" && pwd -P)"
RESOLVED_LIB="$(cd -P -- "$LIB_DIR" && pwd -P)"
if [ "$RESOLVED_LIB" != "${RESOLVED_HOME}/Library" ]; then
  echo "Error: Resolved Library path does not match expected target: $RESOLVED_LIB" >&2
  exit 1
fi

TARGETS=()
for subdir in "${SUBDIRS[@]}"; do
  parent_dir="${LIB_DIR}/${subdir}"
  target_dir="${parent_dir}/${BUNDLE_ID}"

  if [ -L "$parent_dir" ]; then
    echo "Error: Refusing to delete because parent directory is a symlink: $parent_dir" >&2
    exit 1
  fi

  if [ -L "$target_dir" ]; then
    echo "Error: Refusing to delete because target path is a symlink: $target_dir" >&2
    exit 1
  fi

  if [ -e "$parent_dir" ]; then
    if [ ! -d "$parent_dir" ]; then
      echo "Error: Parent path is not a directory: $parent_dir" >&2
      exit 1
    fi
    resolved_parent="$(cd -P -- "$parent_dir" && pwd -P)"
    if [ "$resolved_parent" != "${RESOLVED_LIB}/${subdir}" ]; then
      echo "Error: Resolved parent path does not match expected target: $resolved_parent" >&2
      exit 1
    fi
  fi

  if [ -e "$target_dir" ]; then
    if [ -d "$target_dir" ]; then
      resolved_target="$(cd -P -- "$target_dir" && pwd -P)"
      if [ "$resolved_target" != "${RESOLVED_LIB}/${subdir}/${BUNDLE_ID}" ] || [ "$(basename -- "$resolved_target")" != "$BUNDLE_ID" ]; then
        echo "Error: Resolved target path does not match exact $BUNDLE_ID directory: $resolved_target" >&2
        exit 1
      fi
    elif [ "$(basename -- "$target_dir")" != "$BUNDLE_ID" ]; then
      echo "Error: Target basename does not match $BUNDLE_ID: $target_dir" >&2
      exit 1
    fi
    TARGETS+=("$target_dir")
  fi
done

# 4. Delete only the verified target directories.
REMOVED_COUNT=0
FAILED=0
for target_dir in "${TARGETS[@]}"; do
  parent_dir="$(dirname -- "$target_dir")"
  if [ -L "$LIB_DIR" ] || [ -L "$parent_dir" ] || [ -L "$target_dir" ]; then
    echo "Error: Symlink detected during removal check for $target_dir. Aborting." >&2
    exit 1
  fi
  if /bin/rm -rf -- "$target_dir"; then
    REMOVED_COUNT=$((REMOVED_COUNT + 1))
  else
    echo "Warning: Could not remove $target_dir. Ensure SCH-PCB Viewer is closed and try again." >&2
    FAILED=1
  fi
done

if [ "$FAILED" -ne 0 ]; then
  echo "Error: One or more xprobe WKWebView storage directories could not be removed. Quit SCH-PCB Viewer and retry." >&2
  exit 1
fi

if [ "$REMOVED_COUNT" -eq 0 ]; then
  echo "xprobe macOS WKWebView storage directories are already clean (nothing to remove)."
else
  echo "Reset xprobe macOS WKWebView profile storage ($REMOVED_COUNT director$([ "$REMOVED_COUNT" -eq 1 ] && echo "y" || echo "ies") removed for $BUNDLE_ID)."
fi
