#!/usr/bin/env bash
# WireBus Bootable Ubuntu 24.04 LTS (Noble Numbat) ISO Builder
# Uses Debian/Ubuntu `live-build` to produce a reproducible bootable Live + Installer ISO
# embedding all 31 functional modules, WireBus Studio GUI, universal protocol bus,
# hardware udev/SocketCAN/HART profiles, and first-boot provisioning.
#
# Prerequisites (on an Ubuntu 24.04 build host):
#   sudo apt-get update && sudo apt-get install -y live-build debootstrap squashfs-tools xorriso
#
# Usage:
#   sudo bash iso-builder/build-wirebus-iso.sh [--profile desktop|headless] [--output-dir dist]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "${SCRIPT_DIR}")"
VERSION="$(tr -d '[:space:]' < "${REPO_ROOT}/VERSION")"
PROFILE="desktop"
OUTPUT_DIR="${REPO_ROOT}/dist"
WORK_DIR="/tmp/wirebus-iso-build-${VERSION}"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --profile)
            PROFILE="${2:-desktop}"
            shift 2
            ;;
        --output-dir)
            OUTPUT_DIR="${2:-${REPO_ROOT}/dist}"
            shift 2
            ;;
        --help|-h)
            echo "Usage: sudo bash iso-builder/build-wirebus-iso.sh [--profile desktop|headless] [--output-dir dist]"
            exit 0
            ;;
        *)
            echo "Unknown argument: $1" >&2
            exit 1
            ;;
    esac
done

if [[ "${EUID}" -ne 0 ]]; then
    echo "ERROR: live-build requires root privileges. Run with: sudo bash iso-builder/build-wirebus-iso.sh" >&2
    exit 1
fi

if ! command -v lb >/dev/null 2>&1; then
    echo "ERROR: 'live-build' (lb) is not installed. Run: sudo apt-get install -y live-build squashfs-tools xorriso" >&2
    exit 1
fi

echo "================================================================="
echo "  ⚡ Building WireBus v${VERSION} LTS Bootable ISO (${PROFILE})"
echo "================================================================="

rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}" "${OUTPUT_DIR}"
cd "${WORK_DIR}"

lb config \
    --mode ubuntu \
    --distribution noble \
    --architectures amd64 \
    --archive-areas "main restricted universe multiverse" \
    --binary-images iso-hybrid \
    --iso-application "WireBus v${VERSION} LTS Energy Engineering OS" \
    --iso-publisher "WireBus Open-Source Project (https://github.com/wirebustech/wirebus)" \
    --iso-volume "WIREBUS_${VERSION}" \
    --bootappend-live "boot=casper quiet splash username=wirebus hostname=wirebus" \
    --debian-installer false

# 1. Package list from config/packages-core.txt + desktop/headless profile
mkdir -p config/package-lists
{
    echo "python3"
    echo "python3-venv"
    echo "python3-numpy"
    echo "python3-scipy"
    echo "systemd-sysv"
    echo "network-manager"
    echo "docker.io"
    grep -vE '^\s*(#|$)' "${REPO_ROOT}/config/packages-core.txt" || true
    if [[ "${PROFILE}" == "desktop" ]]; then
        echo "xfce4"
        echo "xfce4-terminal"
        echo "lightdm"
        echo "firefox"
    fi
} > config/package-lists/wirebus.list.chroot

# 2. Embed WireBus repository payload, hardware udev rules, kernel protocol modules & systemd units
mkdir -p config/includes.chroot/opt/wirebus \
         config/includes.chroot/etc/udev/rules.d \
         config/includes.chroot/etc/modules-load.d \
         config/includes.chroot/etc/systemd/system \
         config/includes.chroot/usr/share/applications

for item in VERSION pyproject.toml README.md LICENSE assets config gui modules examples releases scripts vendor-drivers build-scripts; do
    if [[ -e "${REPO_ROOT}/${item}" ]]; then
        cp -a "${REPO_ROOT}/${item}" config/includes.chroot/opt/wirebus/
    fi
done

cp "${REPO_ROOT}/config/linux-hardware/99-wirebus-energy-devices.rules" config/includes.chroot/etc/udev/rules.d/
cp "${REPO_ROOT}/config/linux-hardware/wirebus-protocols.conf" config/includes.chroot/etc/modules-load.d/
cp "${REPO_ROOT}/config/linux-hardware/wirebus-can0.service" config/includes.chroot/etc/systemd/system/
cp "${REPO_ROOT}/build-scripts/first-boot-wirebus.service" config/includes.chroot/etc/systemd/system/

# 3. Chroot hook to link CLI/GUI entrypoints and apply OS branding
mkdir -p config/hooks/live
cat << 'HOOK_EOF' > config/hooks/live/0100-wirebus-setup.hook.chroot
#!/bin/sh
set -e
chmod +x /opt/wirebus/scripts/wirebus_cli.py \
         /opt/wirebus/scripts/wirebus_connect.py \
         /opt/wirebus/scripts/wirebus_workbench.py \
         /opt/wirebus/scripts/wirebus_logos.py \
         /opt/wirebus/scripts/wirebus_open_data.py \
         /opt/wirebus/build-scripts/wirebus-first-boot.sh
ln -sf /opt/wirebus/scripts/wirebus_cli.py /usr/local/bin/wirebus-cli
ln -sf /opt/wirebus/scripts/wirebus_connect.py /usr/local/bin/wirebus-connect
ln -sf /opt/wirebus/scripts/wirebus_workbench.py /usr/local/bin/wirebus-gui
ln -sf /opt/wirebus/scripts/wirebus_open_data.py /usr/local/bin/wirebus-data
ln -sf /opt/wirebus/build-scripts/wirebus-first-boot.sh /usr/local/bin/wirebus-first-boot.sh
systemctl enable first-boot-wirebus.service || true
HOOK_EOF
chmod +x config/hooks/live/0100-wirebus-setup.hook.chroot

# 4. Build ISO & emit SHA-256 checksum
lb build

ISO_OUT="${OUTPUT_DIR}/wirebus-v${VERSION}-${PROFILE}-amd64.iso"
mv live-image-amd64.hybrid.iso "${ISO_OUT}"
sha256sum "${ISO_OUT}" > "${ISO_OUT}.sha256"

echo "✅ Built bootable WireBus ISO: ${ISO_OUT}"
echo "🔐 SHA-256: $(cat "${ISO_OUT}.sha256")"
