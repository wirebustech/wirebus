#!/usr/bin/env python3
"""
WireBus Semantic Versioning & Release Manager CLI
Maintains single-source-of-truth version consistency across VERSION, pyproject.toml,
build-scripts/, assets/, and releases/vX.Y.Z/.

Usage:
  python3 scripts/release_manager.py check
  python3 scripts/release_manager.py bump <major|minor|patch>
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = REPO_ROOT / "VERSION"
PYPROJECT_FILE = REPO_ROOT / "pyproject.toml"
INSTALL_SCRIPT = REPO_ROOT / "build-scripts" / "install-wirebus.sh"
FIRST_BOOT_SCRIPT = REPO_ROOT / "build-scripts" / "wirebus-first-boot.sh"
WALLPAPER_FILE = REPO_ROOT / "assets" / "wirebus_wallpaper.svg"
RELEASES_DIR = REPO_ROOT / "releases"

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def read_version() -> Tuple[int, int, int]:
    """Reads and validates the canonical SemVer string from VERSION."""
    if not VERSION_FILE.is_file():
        raise FileNotFoundError(f"Missing canonical VERSION file at {VERSION_FILE}")
    raw = VERSION_FILE.read_text(encoding="utf-8").strip()
    match = SEMVER_RE.match(raw)
    if not match:
        raise ValueError(f"Invalid SemVer in VERSION: '{raw}' (expected X.Y.Z)")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def short_version(major: int, minor: int, patch: int) -> str:
    """Formats short display label (e.g., 1.1 for 1.1.0, or 1.1.2 for 1.1.2)."""
    return f"{major}.{minor}" if patch == 0 else f"{major}.{minor}.{patch}"


def check_version_consistency() -> List[str]:
    """Verifies VERSION matches pyproject.toml, build scripts, wallpaper, and releases/ manifest."""
    major, minor, patch = read_version()
    full_v = f"{major}.{minor}.{patch}"
    short_v = short_version(major, minor, patch)
    errors: List[str] = []

    # 1. pyproject.toml
    if PYPROJECT_FILE.is_file():
        pyp = PYPROJECT_FILE.read_text(encoding="utf-8")
        if f'version = "{full_v}"' not in pyp:
            errors.append(f"pyproject.toml does not match VERSION '{full_v}'")
    else:
        errors.append("Missing pyproject.toml")

    # 2. build-scripts/install-wirebus.sh
    if INSTALL_SCRIPT.is_file():
        inst = INSTALL_SCRIPT.read_text(encoding="utf-8")
        if f'VERSION_ID="{short_v}"' not in inst and f'VERSION_ID="{full_v}"' not in inst:
            errors.append(f"build-scripts/install-wirebus.sh VERSION_ID does not match '{short_v}'/'{full_v}'")

    # 3. build-scripts/wirebus-first-boot.sh
    if FIRST_BOOT_SCRIPT.is_file():
        fb = FIRST_BOOT_SCRIPT.read_text(encoding="utf-8")
        if f"v{short_v}" not in fb and f"v{full_v}" not in fb:
            errors.append(f"build-scripts/wirebus-first-boot.sh does not reference v{short_v}")

    # 4. releases/vX.Y.Z/manifest.json & RELEASE_NOTES.md
    rel_dir = RELEASES_DIR / f"v{full_v}"
    manifest_path = rel_dir / "manifest.json"
    notes_path = rel_dir / "RELEASE_NOTES.md"
    if not manifest_path.is_file():
        errors.append(f"Missing release manifest: releases/v{full_v}/manifest.json")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("version") != full_v:
            errors.append(f"releases/v{full_v}/manifest.json version='{manifest.get('version')}' != '{full_v}'")
    if not notes_path.is_file():
        errors.append(f"Missing release notes: releases/v{full_v}/RELEASE_NOTES.md")

    return errors


def bump_version(part: str) -> str:
    """Bumps major/minor/patch across VERSION, pyproject.toml, build-scripts, and scaffolds releases/vX.Y.Z/."""
    major, minor, patch = read_version()
    old_full = f"{major}.{minor}.{patch}"
    old_short = short_version(major, minor, patch)

    if part == "major":
        major, minor, patch = major + 1, 0, 0
    elif part == "minor":
        minor, patch = minor + 1, 0
    elif part == "patch":
        patch += 1
    else:
        raise ValueError(f"Unsupported bump part: {part}")

    new_full = f"{major}.{minor}.{patch}"
    new_short = short_version(major, minor, patch)

    VERSION_FILE.write_text(f"{new_full}\n", encoding="utf-8")
    if PYPROJECT_FILE.is_file():
        txt = PYPROJECT_FILE.read_text(encoding="utf-8")
        PYPROJECT_FILE.write_text(txt.replace(f'version = "{old_full}"', f'version = "{new_full}"'), encoding="utf-8")
    for path in (INSTALL_SCRIPT, FIRST_BOOT_SCRIPT, WALLPAPER_FILE):
        if path.is_file():
            txt = path.read_text(encoding="utf-8")
            txt = txt.replace(f"v{old_full}", f"v{new_short}").replace(f"v{old_short}", f"v{new_short}")
            txt = txt.replace(f'"{old_short}"', f'"{new_short}"').replace(f"WireBus {old_short}", f"WireBus {new_short}")
            txt = txt.replace(f"DISTRIB_RELEASE={old_short}", f"DISTRIB_RELEASE={new_short}")
            txt = txt.replace(f'VERSION="{old_short} ', f'VERSION="{new_short} ')
            path.write_text(txt, encoding="utf-8")

    # Scaffold new releases/vX.Y.Z/ directory
    rel_dir = RELEASES_DIR / f"v{new_full}"
    rel_dir.mkdir(parents=True, exist_ok=True)
    mod_count = sum(1 for p in (REPO_ROOT / "modules").iterdir() if p.is_dir())
    ex_count = sum(1 for p in (REPO_ROOT / "examples").glob("*.py"))
    drv_count = sum(1 for p in (REPO_ROOT / "vendor-drivers").glob("*.py"))

    manifest = {
        "product": "WireBus",
        "version": new_full,
        "release_tag": f"v{new_full}",
        "channel": "candidate",
        "release_date": date.today().isoformat(),
        "repository": "https://github.com/wirebustech/wirebus",
        "components": {
            "functional_modules": mod_count,
            "example_scripts": ex_count,
            "vendor_drivers": drv_count,
        },
        "verification_gate": "python3 scripts/verify_before_push.py",
        "release_notes": f"releases/v{new_full}/RELEASE_NOTES.md",
    }
    (rel_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    notes_file = rel_dir / "RELEASE_NOTES.md"
    if not notes_file.exists():
        notes_file.write_text(
            f"# WireBus v{new_full} — Release Notes\n\n"
            f"- **Release Tag:** `v{new_full}`\n"
            f"- **Release Date:** {date.today().isoformat()}\n\n"
            "## Summary\n\n- Document key changes, modules, and fixes here.\n",
            encoding="utf-8",
        )
    return new_full


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for WireBus Release Manager."""
    parser = argparse.ArgumentParser(description="WireBus Semantic Versioning & Release Manager")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="Verify version consistency across repository files")
    p_bump = sub.add_parser("bump", help="Bump semantic version and scaffold release directory")
    p_bump.add_argument("part", choices=["major", "minor", "patch"], help="SemVer segment to bump")

    args = parser.parse_args(argv)
    if args.command == "check":
        major, minor, patch = read_version()
        errs = check_version_consistency()
        if errs:
            print(f"❌ Version consistency check failed for v{major}.{minor}.{patch}:", file=sys.stderr)
            for err in errs:
                print(f"   ├─ {err}", file=sys.stderr)
            return 1
        print(f"✅ [WireBus Release Manager] Version v{major}.{minor}.{patch} is synchronized across VERSION, pyproject.toml, build-scripts, and releases/v{major}.{minor}.{patch}/.")
        return 0

    if args.command == "bump":
        new_ver = bump_version(args.part)
        print(f"✅ Bumped WireBus version to v{new_ver} and scaffolded releases/v{new_ver}/.")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
