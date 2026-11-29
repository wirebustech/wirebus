# ⚡ WireBus v1.1.0 LTS — Documentation Wiki

Welcome to the official **WireBus** Wiki—an open-source Linux distribution and engineering workstation platform engineered for **power systems analysis, renewable energy, microgrid resilience, energy modeling, industrial SCADA, and homeowner electricity & net-metering monitoring**.

## Quick Start

```bash
git clone https://github.com/wirebustech/wirebus.git
cd wirebus

# List all 31 functional modules, 11 examples, and 6 vendor drivers
python3 scripts/wirebus_cli.py list

# Run all 31 functional modules
python3 scripts/wirebus_cli.py benchmark

# Launch the modern localhost-only (127.0.0.1:8765) WireBus Engineering Studio GUI
python3 scripts/wirebus_cli.py gui --open
```

## Container Package (GitHub Packages / GHCR)

```bash
docker pull ghcr.io/wirebustech/wirebus:latest
docker run --rm ghcr.io/wirebustech/wirebus:latest benchmark
```

## Wiki Navigation

- **[Functional Modules Catalog (01–31)](Functional-Modules-Catalog)** — All 31 active physics, LP optimization, LCA, AI, security, and modern connectivity modules
- **[Homeowner Energy & Net Metering](Homeowner-Energy-and-Net-Metering)** — Smart-meter OBIS monitoring, CSV billing, and NEM 2.0 / 3.0 analysis
- **[SCADA, Docker & Field Hardware Setup](SCADA-and-Hardware-Setup)** — Mosquitto MQTT, InfluxDB, Grafana dashboards, `udev` rules, and `can0` SocketCAN
- **[Developer Workflow & Final Verification Gate](Developer-Workflow-and-Verification-Gate)** — Team branching, `.githooks`, `verify_before_push.py`, and release governance
