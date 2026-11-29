#!/usr/bin/env bash
# WireBus v1.1 Workstation Installer Script
# Supported modes: --core (default), --full, --desktop

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "${SCRIPT_DIR}")"

INSTALL_CORE=1
INSTALL_FULL=0
INSTALL_DESKTOP=0

show_help() {
    cat << EOF
WireBus v1.1 Workstation Installer Script

Options:
  --core       Install core energy Python libraries & essential APT dependencies (default)
  --full       Install full CAD tools (FreeCAD, KiCad, QGIS) + preconfigured container stacks
  --desktop    Install extra GUI shortcuts and desktop wallpaper
  --help       Show this help message
EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --core)
                INSTALL_CORE=1
                shift
                ;;
            --full)
                INSTALL_CORE=1
                INSTALL_FULL=1
                shift
                ;;
            --desktop)
                INSTALL_DESKTOP=1
                shift
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                echo "Unknown option: $1"
                show_help
                exit 1
                ;;
        esac
    done
}

log() {
    echo -e "\033[1;32m[WireBus]\033[0m $1"
}

warn() {
    echo -e "\033[1;33m[WARNING]\033[0m $1"
}

setup_os_branding() {
    log "Applying WireBus distribution branding and system identity..."
    
    # 1. /etc/os-release
    cat << 'EOF' > /etc/os-release
NAME="WireBus"
VERSION="1.1 (Noble Numbat Base)"
ID=wirebus
ID_LIKE=ubuntu
PRETTY_NAME="WireBus 1.1 LTS (Energy & Microgrid Engineering OS)"
VERSION_ID="1.1"
VERSION_CODENAME=noble
UBUNTU_CODENAME=noble
HOME_URL="https://github.com/wirebustech/wirebus"
SUPPORT_URL="https://github.com/wirebustech/wirebus/issues"
BUG_REPORT_URL="https://github.com/wirebustech/wirebus/issues"
PRIVACY_POLICY_URL="https://github.com/wirebustech/wirebus"
LOGO=wirebus-logo
EOF

    # 2. /etc/lsb-release
    cat << 'EOF' > /etc/lsb-release
DISTRIB_ID="WireBus"
DISTRIB_RELEASE=1.1
DISTRIB_CODENAME=noble
DISTRIB_DESCRIPTION="WireBus 1.1 LTS (Energy Engineering Platform)"
EOF

    # 3. /etc/issue and /etc/issue.net
    echo -e "WireBus 1.1 LTS \\n \\l" > /etc/issue
    echo "WireBus 1.1 LTS" > /etc/issue.net

    # 4. Hostname
    echo "wirebus" > /etc/hostname
    if [[ -f "/etc/hosts" ]]; then
        if ! grep -q "wirebus" /etc/hosts; then
            echo "127.0.1.1 wirebus" >> /etc/hosts
        fi
    fi

    # 5. MOTD Banner
    mkdir -p /etc/update-motd.d
    cat << 'EOF' > /etc/update-motd.d/00-wirebus-header
#!/bin/sh
echo "============================================================"
echo "  ⚡ WireBus v1.1 LTS - Microgrid & Energy Engineering OS"
echo "  🌱 Open-Source Energy Simulation & SCADA Control Platform"
echo "============================================================"
EOF
    chmod +x /etc/update-motd.d/00-wirebus-header 2>/dev/null || true
    cat << 'EOF' > /etc/motd
============================================================
  ⚡ WireBus v1.1 LTS - Microgrid & Energy Engineering OS
  🌱 Open-Source Energy Simulation & SCADA Control Platform
============================================================
EOF

    # 6. Desktop launchers & skeleton configuration
    mkdir -p /usr/share/applications /etc/skel/Desktop
    cat << 'EOF' > /usr/share/applications/wirebus-telemetry.desktop
[Desktop Entry]
Name=WireBus Telemetry Dashboard
Comment=Grafana & SCADA Monitoring Stack
Exec=xdg-open http://localhost:3000
Icon=utilities-system-monitor
Terminal=false
Type=Application
Categories=Development;Engineering;Science;
EOF
    cp /usr/share/applications/wirebus-telemetry.desktop /etc/skel/Desktop/ 2>/dev/null || true

    # Default bash environment aliases
    if [[ -f "/etc/skel/.bashrc" ]]; then
        if ! grep -q "WIREBUS_HOME" /etc/skel/.bashrc; then
            cat << 'EOF' >> /etc/skel/.bashrc

# WireBus Environment Settings
export WIREBUS_HOME="/opt/wirebus"
alias python3-wirebus="/opt/wirebus/venv/bin/python3"
EOF
        fi
    fi
}

setup_cad_repositories() {
    log "Enabling WireBus universe and multiverse package repositories..."
    if [[ -f "/etc/apt/sources.list.d/ubuntu.sources" ]]; then
        sed -i 's/Components: main restricted/Components: main restricted universe multiverse/g' /etc/apt/sources.list.d/ubuntu.sources 2>/dev/null || true
    fi

    apt-get update -y 2>/dev/null || true
    apt-get install -y --no-install-recommends software-properties-common ca-certificates curl gnupg 2>/dev/null || true

    log "Attempting to add FreeCAD and OpenModelica repositories..."
    add-apt-repository ppa:freecad-maintainers/freecad-stable -y 2>/dev/null || true
    add-apt-repository ppa:kicad/kicad-8.0-releases -y 2>/dev/null || true

    curl -fsSL http://build.openmodelica.org/apt/openmodelica.asc 2>/dev/null | gpg --dearmor -o /etc/apt/trusted.gpg.d/openmodelica-keyring.gpg 2>/dev/null || true
    echo "deb [signed-by=/etc/apt/trusted.gpg.d/openmodelica-keyring.gpg] http://build.openmodelica.org/apt noble stable" > /etc/apt/sources.list.d/openmodelica.list 2>/dev/null || true
}

fix_kernel_hooks() {
    log "Configuring kernel package hooks and WSL compatibility..."
    chmod -x /etc/kernel/postinst.d/kdump-tools 2>/dev/null || true
    apt-get purge -y kdump-tools 2>/dev/null || true

    # Fix missing /boot/config-$(uname -r) on WSL kernels
    local uname_r
    uname_r=$(uname -r)
    mkdir -p /boot /etc/initramfs-tools/conf.d
    if [[ ! -f "/boot/config-${uname_r}" ]]; then
        cat << 'EOF' > "/boot/config-${uname_r}"
CONFIG_RD_GZIP=y
CONFIG_RD_BZIP2=y
CONFIG_RD_LZMA=y
CONFIG_RD_XZ=y
CONFIG_RD_LZO=y
CONFIG_RD_LZ4=y
CONFIG_RD_ZSTD=y
CONFIG_BLK_DEV_INITRD=y
EOF
    fi
    echo "COMPRESS=gzip" > /etc/initramfs-tools/conf.d/wsl-compress.conf

    dpkg --configure -a 2>/dev/null || true
}

install_apt_packages() {
    fix_kernel_hooks
    setup_cad_repositories

    log "Installing core development dependencies..."
    if [[ -f "${REPO_DIR}/config/packages-core.txt" ]]; then
        while IFS= read -r pkg || [[ -n "$pkg" ]]; do
            [[ -z "$pkg" || "$pkg" =~ ^# ]] && continue
            apt-get install -y --no-install-recommends "${pkg}" 2>/dev/null || warn "Core dependency '${pkg}' skipped."
        done < "${REPO_DIR}/config/packages-core.txt"
    fi

    log "Installing CAD, GIS, Engineering Computation, and Simulation tools (ignoring missing packages)..."
    for pkg in qgis grass kicad freecad qelectrotech ngspice openmodelica octave scilab femm librecad drawio postgresql postgis docker.io; do
        if apt-get install -y --no-install-recommends --ignore-missing "${pkg}" 2>/dev/null; then
            log "Successfully installed ${pkg}."
        else
            warn "Package '${pkg}' not available in mirror, ignoring."
        fi
    done
}

setup_python_env() {
    log "Configuring system-wide Python environment for WireBus energy modeling..."
    local venv_dir="/opt/wirebus/venv"
    mkdir -p /opt/wirebus
    python3 -m venv "${venv_dir}"

    log "Upgrading pip and wheel inside virtualenv..."
    "${venv_dir}/bin/pip" install --upgrade pip setuptools wheel

    log "Installing WireBus scientific energy libraries across all 31 modules..."
    if [[ -f "${REPO_DIR}/config/requirements-energy.txt" ]]; then
        mkdir -p /opt/wirebus/config
        cp "${REPO_DIR}/config/requirements-energy.txt" /opt/wirebus/config/requirements-energy.txt 2>/dev/null || true
        "${venv_dir}/bin/pip" install -r "${REPO_DIR}/config/requirements-energy.txt" || warn "Some PIP dependencies failed to install."
    fi
    for subdir in modules examples vendor-drivers releases; do
        if [[ -d "${REPO_DIR}/${subdir}" ]]; then
            mkdir -p "/opt/wirebus/${subdir}"
            cp -r "${REPO_DIR}/${subdir}/"* "/opt/wirebus/${subdir}/" 2>/dev/null || true
        fi
    done
    cp "${REPO_DIR}/VERSION" /opt/wirebus/VERSION 2>/dev/null || true

    # Install system CLI & GUI helpers into /opt/wirebus and /usr/local/bin
    if [[ -d "${REPO_DIR}/scripts" ]]; then
        mkdir -p /opt/wirebus/scripts
        cp -r "${REPO_DIR}/scripts/"* /opt/wirebus/scripts/ 2>/dev/null || true
        chmod +x /opt/wirebus/scripts/wirebus_cli.py /opt/wirebus/scripts/wirebus_connect.py /opt/wirebus/scripts/wirebus_workbench.py /opt/wirebus/scripts/wirebus_logos.py /opt/wirebus/scripts/scada_health_check.py /opt/wirebus/scripts/system_provisioning_check.sh 2>/dev/null || true
        ln -sf /opt/wirebus/scripts/wirebus_cli.py /usr/local/bin/wirebus-cli 2>/dev/null || true
        ln -sf /opt/wirebus/scripts/wirebus_connect.py /usr/local/bin/wirebus-connect 2>/dev/null || true
        ln -sf /opt/wirebus/scripts/wirebus_workbench.py /usr/local/bin/wirebus-gui 2>/dev/null || true
    fi
    if [[ -d "${REPO_DIR}/gui" ]]; then
        mkdir -p /opt/wirebus/gui
        cp -r "${REPO_DIR}/gui/"* /opt/wirebus/gui/ 2>/dev/null || true
    fi
    if [[ -d "${REPO_DIR}/assets" ]]; then
        mkdir -p /opt/wirebus/assets
        cp -r "${REPO_DIR}/assets/"* /opt/wirebus/assets/ 2>/dev/null || true
    fi
    cat << 'EOF' > /usr/share/applications/wirebus-studio.desktop 2>/dev/null || true
[Desktop Entry]
Name=WireBus Engineering Studio
Comment=Modern Localhost GUI for all 31 Energy Modules, Scripts, Drivers & Protocols
Exec=/usr/local/bin/wirebus-gui --open
Icon=/opt/wirebus/assets/wirebus_icon.svg
Terminal=false
Type=Application
Categories=Development;Engineering;Science;
EOF
    cp /usr/share/applications/wirebus-studio.desktop /etc/skel/Desktop/ 2>/dev/null || true

    # Create system-wide symlink for python3-wirebus
    ln -sf "${venv_dir}/bin/python3" /usr/local/bin/python3-wirebus
}

setup_telemetry_stack() {
    log "Deploying pre-configured telemetry container manifests..."
    mkdir -p /opt/wirebus/telemetry
    if [[ -f "${REPO_DIR}/config/docker-compose.yml" ]]; then
        cp "${REPO_DIR}/config/docker-compose.yml" /opt/wirebus/telemetry/docker-compose.yml
    fi
    if [[ -f "${REPO_DIR}/config/.env.example" ]]; then
        cp "${REPO_DIR}/config/.env.example" /opt/wirebus/telemetry/.env.example
    fi
    for tdir in mosquitto grafana protocols; do
        if [[ -d "${REPO_DIR}/config/${tdir}" ]]; then
            mkdir -p "/opt/wirebus/telemetry/${tdir}"
            cp -r "${REPO_DIR}/config/${tdir}/"* "/opt/wirebus/telemetry/${tdir}/" 2>/dev/null || true
        fi
    done

    log "Deploying SunSpec Modbus register map..."
    mkdir -p /opt/wirebus/scada
    if [[ -f "${REPO_DIR}/config/modbus_scada_map.json" ]]; then
        cp "${REPO_DIR}/config/modbus_scada_map.json" /opt/wirebus/scada/modbus_scada_map.json
    fi
    if [[ -f "${REPO_DIR}/config/vendor_registers.json" ]]; then
        cp "${REPO_DIR}/config/vendor_registers.json" /opt/wirebus/scada/vendor_registers.json
    fi

    log "Deploying Linux hardware udev rules, kernel protocol modules, and gRPC/MCP contracts..."
    if [[ -f "${REPO_DIR}/config/linux-hardware/99-wirebus-energy-devices.rules" ]]; then
        mkdir -p /etc/udev/rules.d
        cp "${REPO_DIR}/config/linux-hardware/99-wirebus-energy-devices.rules" /etc/udev/rules.d/99-wirebus-energy-devices.rules 2>/dev/null || true
    fi
    if [[ -f "${REPO_DIR}/config/linux-hardware/wirebus-protocols.conf" ]]; then
        mkdir -p /etc/modules-load.d
        cp "${REPO_DIR}/config/linux-hardware/wirebus-protocols.conf" /etc/modules-load.d/wirebus-protocols.conf 2>/dev/null || true
    fi
    if [[ -f "${REPO_DIR}/config/linux-hardware/wirebus-can0.service" ]]; then
        mkdir -p /etc/systemd/system
        cp "${REPO_DIR}/config/linux-hardware/wirebus-can0.service" /etc/systemd/system/wirebus-can0.service 2>/dev/null || true
    fi
    if [[ -d "${REPO_DIR}/config/protocols" ]]; then
        mkdir -p /opt/wirebus/protocols
        cp -r "${REPO_DIR}/config/protocols/"* /opt/wirebus/protocols/ 2>/dev/null || true
    fi
}

setup_first_boot_service() {
    log "Configuring WireBus first-boot systemd engine..."
    mkdir -p /opt/wirebus
    cp "${REPO_DIR}/build-scripts/wirebus-first-boot.sh" /opt/wirebus/wirebus-first-boot.sh
    chmod +x /opt/wirebus/wirebus-first-boot.sh
    ln -sf /opt/wirebus/wirebus-first-boot.sh /usr/local/bin/wirebus-first-boot.sh

    cp "${REPO_DIR}/build-scripts/first-boot-wirebus.service" /etc/systemd/system/first-boot-wirebus.service
    chmod 644 /etc/systemd/system/first-boot-wirebus.service

    # Enable service for systemd
    if command -v systemctl >/dev/null 2>&1; then
        systemctl enable first-boot-wirebus.service || true
    else
        mkdir -p /etc/systemd/system/multi-user.target.wants
        ln -sf /etc/systemd/system/first-boot-wirebus.service /etc/systemd/system/multi-user.target.wants/first-boot-wirebus.service
    fi
}

start_live_services() {
    log "Starting live background services..."
    if command -v systemctl >/dev/null 2>&1 && systemctl is-active --quiet docker; then
        if [[ -f "/opt/wirebus/telemetry/docker-compose.yml" ]]; then
            log "Pulling and launching telemetry stack (Grafana, InfluxDB, Home Assistant)..."
            (cd /opt/wirebus/telemetry && docker compose up -d) || warn "Docker stack launch deferred to startup."
        fi
    else
        warn "Docker daemon not running. Telemetry containers deferred to first boot."
    fi
}

main() {
    parse_args "$@"

    log "Starting WireBus Setup (Core=${INSTALL_CORE}, Full=${INSTALL_FULL})..."

    setup_os_branding
    install_apt_packages
    setup_python_env
    setup_telemetry_stack
    setup_first_boot_service
    start_live_services

    log "WireBus Installation Setup Complete! ⚡🌱"
}

main "$@"
