#!/usr/bin/env python3
# Engineered by Viktar Hryhoryeu (with Google Gemini) | v1.7.0
# © 2026 Viktar Hryhoryeu · Licensed under Apache-2.0 · contact@jackdojade.top
"""Rebuild all xprobe outputs (static PWA + all-in-one OS installers).

Usage:
    python3 source/build_all.py
    python3 source/build_all.py --version 1.7.0
    python3 source/build_all.py --skip-apk
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SOURCE_DIR.parent
if str(SOURCE_DIR) not in sys.path:
    sys.path.insert(0, str(SOURCE_DIR))

from viewer_builder import APP_VERSION, write_standalone_pwa  # noqa: E402


def _format_size(path: Path) -> str:
    if path.is_dir():
        total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    else:
        total = path.stat().st_size
    if total >= 1024 * 1024:
        return f"{total / (1024 * 1024):.2f} MB"
    return f"{total / 1024:.1f} KB"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rebuild the standalone xprobe PWA (viewer/) and all-in-one installers (release/<version>/)."
    )
    parser.add_argument(
        "--version",
        default=APP_VERSION,
        help=f"Release version folder name and embedded version string (default: {APP_VERSION})",
    )
    parser.add_argument(
        "--viewer-dir",
        type=Path,
        default=REPO_ROOT / "viewer",
        help="Output directory for the static PWA (default: ../viewer)",
    )
    parser.add_argument(
        "--release-dir",
        type=Path,
        default=None,
        help="Output directory for all-in-one installers (default: ../release/<version>)",
    )
    parser.add_argument(
        "--pwa-only",
        action="store_true",
        help="Rebuild only viewer/ without regenerating OS installers",
    )
    parser.add_argument(
        "--skip-apk",
        action="store_true",
        help="Skip building the Android APK (useful when Android SDK is not installed)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    viewer_dir = args.viewer_dir.resolve()
    release_dir = (args.release_dir or (REPO_ROOT / "release" / args.version)).resolve()

    print(f"=== Building xprobe v{args.version} ===")
    print(f"Repository root : {REPO_ROOT}")
    print(f"PWA output      : {viewer_dir.relative_to(REPO_ROOT) if viewer_dir.is_relative_to(REPO_ROOT) else viewer_dir}")
    if not args.pwa_only:
        rel_display = release_dir.relative_to(REPO_ROOT) if release_dir.is_relative_to(REPO_ROOT) else release_dir
        print(f"Release output  : {rel_display}")

    outputs = write_standalone_pwa(
        out_dir=viewer_dir,
        release_dir=release_dir,
        version=args.version,
        build_installers=not args.pwa_only,
        skip_apk=args.skip_apk,
    )

    print("\nBuild summary:")
    for target, path in outputs.items():
        if path is None:
            print(f"  - {target:<8}: skipped (toolchain unavailable or --skip-apk)")
        else:
            disp = path.relative_to(REPO_ROOT) if path.is_relative_to(REPO_ROOT) else path
            print(f"  - {target:<8}: {disp} ({_format_size(path)})")

    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
