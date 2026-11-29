#!/usr/bin/env python3
"""
WireBus Final Verification Gate (Pre-Commit / Pre-Push / CI Administrator Gate)

Every developer commit and push is verified against these 7 mandatory checks before
administrator review & merge acceptance:
  1. Version Consistency       (scripts/release_manager.py check)
  2. Secret & Forbidden Files  (blocks .env files & hardcoded PATs/private keys)
  3. Shell Script Syntax       (bash -n on all build-scripts & scripts/*.sh)
  4. Static Type Checking      (mypy across all modules, scripts, drivers, examples, tests)
  5. Physics & Protocol Tests  (unittest / pytest covering all 30 modules --json & Workbench)
  6. SCADA & Config Integrity  (scripts/scada_health_check.py — 0 errors, 0 advisories)
  7. Frontend JS Syntax        (node --check website/app.js when node is installed)

Modes:
  python3 scripts/verify_before_push.py          # Full Final Verification Gate
  python3 scripts/verify_before_push.py --fast   # Fast pre-commit gate (skips full 30-mod run)
"""

import argparse
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_FILENAMES = {".env", "id_rsa", "id_ed25519", "credentials.json"}
SECRET_PATTERNS = [
    ("GitHub PAT", re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]


def scan_tracked_for_secrets() -> Tuple[bool, str]:
    """Scans tracked & staged repository files for forbidden files or leaked credentials."""
    proc = subprocess.run(
        ["git", "ls-files"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        shell=False,
        check=False,
    )
    files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    findings: List[str] = []

    for rel in files:
        p = REPO_ROOT / rel
        if p.name in FORBIDDEN_FILENAMES:
            findings.append(f"Forbidden file tracked in git: {rel}")
            continue
        if not p.is_file() or p.suffix.lower() in {".svg", ".png", ".jpg", ".ico", ".pyc"}:
            continue
        if p.stat().st_size > 2 * 1024 * 1024:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                findings.append(f"Potential {label} detected in {rel}")

    if findings:
        return False, "; ".join(findings)
    return True, f"Scanned {len(files)} tracked files (0 secrets, 0 forbidden files)"


def run_step(label: str, cmd: List[str], timeout: int = 120) -> Tuple[bool, float, str]:
    """Executes a single verification gate command safely."""
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            check=False,
        )
        elapsed = (time.perf_counter() - t0) * 1000.0
        detail = (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode == 0, elapsed, detail
    except (subprocess.TimeoutExpired, OSError) as exc:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return False, elapsed, str(exc)


def main(argv: Optional[List[str]] = None) -> int:
    """Runs the WireBus Final Verification Gate."""
    parser = argparse.ArgumentParser(description="WireBus Final Verification Gate before Commit/Push")
    parser.add_argument("--fast", action="store_true", help="Fast pre-commit mode (checks version, secrets, shell, SCADA, JS)")
    args = parser.parse_args(argv)

    mode = "FAST PRE-COMMIT" if args.fast else "FULL FINAL VERIFICATION"
    print("=================================================================")
    print(f"  🛡️  WireBus {mode} GATE")
    print("=================================================================")

    failures = 0

    # 1. Secret & Forbidden File Scan
    t0 = time.perf_counter()
    sec_ok, sec_msg = scan_tracked_for_secrets()
    sec_ms = (time.perf_counter() - t0) * 1000.0
    print(f"[{'PASS ✅' if sec_ok else 'FAIL ❌'}] Secret & Forbidden File Scan       ({sec_ms:7.1f} ms) -> {sec_msg}")
    if not sec_ok:
        failures += 1

    # 2. Version Consistency Check
    ok, ms, out = run_step("Version Consistency", [sys.executable, "scripts/release_manager.py", "check"])
    print(f"[{'PASS ✅' if ok else 'FAIL ❌'}] SemVer & Release Manifest Check    ({ms:7.1f} ms)")
    if not ok:
        failures += 1
        print(f"   {out}", file=sys.stderr)

    # 3. Shell Script Syntax Check
    sh_files = [
        "build-scripts/install-wirebus.sh",
        "build-scripts/wirebus-first-boot.sh",
        "scripts/system_provisioning_check.sh",
        "scripts/setup_dev_hooks.sh",
        "iso-builder/build-wirebus-iso.sh",
    ]
    existing_sh = [s for s in sh_files if (REPO_ROOT / s).is_file()]
    sh_ok = True
    sh_err = ""
    t0 = time.perf_counter()
    for sh in existing_sh:
        ok_s, _, det_s = run_step(sh, ["bash", "-n", sh])
        if not ok_s:
            sh_ok = False
            sh_err += f"{sh}: {det_s}\n"
    sh_ms = (time.perf_counter() - t0) * 1000.0
    print(f"[{'PASS ✅' if sh_ok else 'FAIL ❌'}] Shell Script Syntax ({len(existing_sh)} scripts)     ({sh_ms:7.1f} ms)")
    if not sh_ok:
        failures += 1
        print(f"   {sh_err}", file=sys.stderr)

    # 4. SCADA & Config Schema Audit
    ok, ms, out = run_step("SCADA Health Check", [sys.executable, "scripts/scada_health_check.py"])
    advisory = "SECURITY ADVISORY" in out
    scada_ok = ok and not advisory
    print(f"[{'PASS ✅' if scada_ok else 'FAIL ❌'}] SCADA, Mosquitto & Grafana Audit   ({ms:7.1f} ms)")
    if not scada_ok:
        failures += 1
        print(f"   {out}", file=sys.stderr)

    # 5. Website & Studio GUI JS Syntax Check
    node_bin = shutil.which("node")
    if node_bin:
        js_files = [f for f in ("website/app.js", "gui/studio.js") if (REPO_ROOT / f).is_file()]
        js_ok = True
        js_err = ""
        t0 = time.perf_counter()
        for js in js_files:
            ok_j, _, det_j = run_step(js, [node_bin, "--check", js])
            if not ok_j:
                js_ok = False
                js_err += f"{js}: {det_j}\n"
        js_ms = (time.perf_counter() - t0) * 1000.0
        print(f"[{'PASS ✅' if js_ok else 'FAIL ❌'}] Frontend JS Syntax ({len(js_files)} files)      ({js_ms:7.1f} ms)")
        if not js_ok:
            failures += 1
            print(f"   {js_err}", file=sys.stderr)

    if not args.fast:
        # 6. Static Type Check (mypy)
        mypy_bin = shutil.which("mypy")
        if mypy_bin:
            py_targets = (
                [str(p.relative_to(REPO_ROOT)) for p in sorted((REPO_ROOT / "modules").glob("*/*.py"))]
                + [str(p.relative_to(REPO_ROOT)) for p in sorted((REPO_ROOT / "scripts").glob("*.py"))]
                + [str(p.relative_to(REPO_ROOT)) for p in sorted((REPO_ROOT / "vendor-drivers").glob("*.py"))]
                + [str(p.relative_to(REPO_ROOT)) for p in sorted((REPO_ROOT / "examples").glob("*.py"))]
                + [str(p.relative_to(REPO_ROOT)) for p in sorted((REPO_ROOT / "tests").glob("*.py"))]
            )
            ok, ms, out = run_step("mypy", [mypy_bin, "--ignore-missing-imports", *py_targets], timeout=120)
            print(f"[{'PASS ✅' if ok else 'FAIL ❌'}] Static Type Check ({len(py_targets)} files mypy) ({ms:7.1f} ms)")
            if not ok:
                failures += 1
                print(f"   {out}", file=sys.stderr)

        # 7. Full Physics, Billing, Protocol & Workbench Test Suite
        ok, ms, out = run_step(
            "Regression Tests",
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            timeout=180,
        )
        print(f"[{'PASS ✅' if ok else 'FAIL ❌'}] Full 31-Module & Security Tests    ({ms:7.1f} ms)")
        if not ok:
            failures += 1
            print(f"   {out}", file=sys.stderr)

    print("=================================================================")
    if failures:
        print(f"❌ VERIFICATION GATE FAILED ({failures} check(s) failed). Commit/push blocked.", file=sys.stderr)
        return 1
    print("✅ FINAL VERIFICATION GATE PASSED — Ready for commit, push & admin review!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
