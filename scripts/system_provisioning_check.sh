#!/usr/bin/env bash
# WireBus System Provisioning & Engineering Toolchain Diagnostic Script

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "${SCRIPT_DIR}")"

echo "============================================================"
echo "  ⚡ WireBus System Provisioning & Toolchain Check"
echo "============================================================"
echo "Repository : ${REPO_DIR}"
echo "Hostname   : $(hostname 2>/dev/null || echo unknown)"
echo "Kernel     : $(uname -srm)"
echo ""

echo "[1/3] Checking Core Runtimes & Engineering Binaries..."
for bin in python3 git docker qgis kicad freecad openmodelica octave ngspice; do
    if command -v "${bin}" >/dev/null 2>&1; then
        printf "  ✅ %-14s -> %s\n" "${bin}" "$(command -v "${bin}")"
    else
        printf "  ℹ️  %-14s -> not installed (optional for headless CLI)\n" "${bin}"
    fi
done

echo ""
echo "[2/3] Verifying Repository Directories..."
MOD_COUNT="$(find "${REPO_DIR}/modules" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
EX_COUNT="$(find "${REPO_DIR}/examples" -maxdepth 1 -type f -name '*.py' | wc -l | tr -d ' ')"
DRV_COUNT="$(find "${REPO_DIR}/vendor-drivers" -maxdepth 1 -type f -name '*.py' | wc -l | tr -d ' ')"
echo "  ├─ Functional Modules : ${MOD_COUNT}"
echo "  ├─ Example Scripts    : ${EX_COUNT}"
echo "  └─ Vendor Drivers     : ${DRV_COUNT}"

echo ""
echo "[3/3] Running SCADA Configuration Validator..."
python3 "${REPO_DIR}/scripts/scada_health_check.py"
