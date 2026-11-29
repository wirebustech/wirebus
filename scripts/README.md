# WireBus System Control & Automation Scripts

This directory contains operational system scripts for orchestrating WireBus's **30 functional modules**, running the localhost interactive workbench, running engineering benchmarks, validating SCADA register maps, and auditing workstation provisioning.

## Available Scripts

| Script | Purpose | Usage |
|---|---|---|
| `wirebus_cli.py` | Unified CLI to list, run, benchmark, and diagnose all 30 modules and reference examples | `python3 scripts/wirebus_cli.py run all` |
| `wirebus_workbench.py` | Secure localhost-only (`127.0.0.1`) interactive browser UI & JSON runner across all 30 modules | `python3 scripts/wirebus_workbench.py --port 8765` |
| `scada_health_check.py` | Validates Modbus SunSpec maps, commercial vendor registers, Mosquitto, Grafana & Docker configs | `python3 scripts/scada_health_check.py` |
| `system_provisioning_check.sh` | Checks OS kernel, engineering binaries (QGIS, KiCad, OpenModelica, Docker), and repo integrity | `bash scripts/system_provisioning_check.sh` |

## Quick Examples

```bash
# List all 30 functional modules, reference examples, and vendor drivers
python3 scripts/wirebus_cli.py list

# Run specific modules by number (e.g. 15 Resilience, 16 TIMES-OS, 27 Home Net Metering, 28-30 Markets/DHN/AI)
python3 scripts/wirebus_cli.py run 15
python3 scripts/wirebus_cli.py run 27
python3 scripts/wirebus_cli.py run 28
python3 scripts/wirebus_cli.py run 30

# Launch the localhost-only WireBus Workbench UI
python3 scripts/wirebus_workbench.py --port 8765

# Run all 30 modules with machine-readable JSON output
python3 scripts/wirebus_cli.py run all --json

# Run all reference examples and timing benchmarks
python3 scripts/wirebus_cli.py examples
python3 scripts/wirebus_cli.py benchmark

# Run environment & dependency diagnostics
python3 scripts/wirebus_cli.py doctor
```

Curated GitHub upstream repository metadata for Modules 21–30 is stored in `config/github_module_catalog.json`.
