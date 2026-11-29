# WireBus System Control, Studio GUI, Bus & Automation Scripts

This directory contains operational system scripts for orchestrating WireBus's **31 functional modules**, launching the **WireBus Engineering Studio** localhost GUI, transmitting telemetry over **24 protocols and 15 physical port classes**, managing module/script logos, running the Final Verification Gate, and auditing SCADA configurations.

## Available Scripts

| Script | Purpose | Usage |
|---|---|---|
| `wirebus_cli.py` | Unified CLI to list, run, publish, benchmark, diagnose, or launch the GUI across all 31 modules & drivers | `python3 scripts/wirebus_cli.py run all` |
| `wirebus_workbench.py` | **WireBus Engineering Studio** — secure localhost (`127.0.0.1`) GUI & API for all 31 modules, 11 examples, 5 drivers & protocol bus | `python3 scripts/wirebus_workbench.py --port 8765 --open` |
| `wirebus_bus.py` | Universal Communication Bus & Physical Port HAL (live MQTT 3.1.1, HART 7/HART-IP, Modbus, IEC-104, M-Bus, RS-485/RJ45/CAN) | Imported by CLI, Connect & Studio |
| `wirebus_connect.py` | Hardware port scanner (`ports`), protocol tester (`test-frame`), bridge (`bridge-demo`), sender (`send`) & listener (`listen`) | `python3 scripts/wirebus_connect.py ports` |
| `wirebus_logos.py` | Generates 31 module SVG logos, inherits upstream repo logos for scripts, and audits `assets/logos/logo_registry.json` | `python3 scripts/wirebus_logos.py audit` |
| `verify_before_push.py` | Mandatory 7-check Final Verification Gate (secrets, SemVer, bash, SCADA, JS, `mypy`, and full test suite) | `python3 scripts/verify_before_push.py` |
| `release_manager.py` | SemVer single-source-of-truth checker & release scaffolder (`VERSION`, `pyproject.toml`, `releases/`) | `python3 scripts/release_manager.py check` |
| `scada_health_check.py` | Validates Modbus SunSpec maps, vendor registers, Mosquitto, Grafana, gRPC/MCP & Docker configs | `python3 scripts/scada_health_check.py` |
| `system_provisioning_check.sh` | Checks OS kernel, engineering binaries (QGIS, KiCad, OpenModelica, Docker), and repo integrity | `bash scripts/system_provisioning_check.sh` |

## Quick Examples

```bash
# List all 31 functional modules, reference examples, and vendor drivers
python3 scripts/wirebus_cli.py list

# Launch the modern localhost GUI (WireBus Engineering Studio)
python3 scripts/wirebus_cli.py gui --open

# Run specific modules or publish live over MQTT / HART-IP / RS-485
python3 scripts/wirebus_cli.py run 27
python3 scripts/wirebus_cli.py run 31
python3 scripts/wirebus_cli.py run 27 --protocol mqtt --publish mqtt://127.0.0.1:1883/wirebus/home
python3 scripts/wirebus_connect.py send driver:victron --protocol hart-ip --endpoint hart-ip://127.0.0.1:5094

# Run all 31 modules with machine-readable JSON output or benchmark timing
python3 scripts/wirebus_cli.py run all --json
python3 scripts/wirebus_cli.py benchmark

# Run environment diagnostics & Full Final Verification Gate
python3 scripts/wirebus_cli.py doctor
python3 scripts/verify_before_push.py
```

Curated GitHub upstream repository metadata is stored in `config/github_module_catalog.json`.
