# WireBus System Control & Automation Scripts

This directory contains operational system scripts for orchestrating WireBus's **27 functional modules**, running engineering benchmarks, validating SCADA register maps, and auditing workstation provisioning.

## Available Scripts

| Script | Purpose | Usage |
|---|---|---|
| `wirebus_cli.py` | Unified CLI to list, run, benchmark, and diagnose all 27 modules and reference examples | `python3 scripts/wirebus_cli.py run all` |
| `scada_health_check.py` | Validates Modbus SunSpec maps, commercial vendor registers, and Docker telemetry configs | `python3 scripts/scada_health_check.py` |
| `system_provisioning_check.sh` | Checks OS kernel, engineering binaries (QGIS, KiCad, OpenModelica, Docker), and repo integrity | `bash scripts/system_provisioning_check.sh` |

## Quick Examples

```bash
# List all 27 functional modules, reference examples, and vendor drivers
python3 scripts/wirebus_cli.py list

# Run specific modules by number (e.g. 15 Resilience, 16 TIMES-OS, 21-26 Pillars, 27 Home Net Metering)
python3 scripts/wirebus_cli.py run 15
python3 scripts/wirebus_cli.py run 16
python3 scripts/wirebus_cli.py run 27

# Run all 27 modules with machine-readable JSON output
python3 scripts/wirebus_cli.py run all --json

# Run all reference examples and timing benchmarks
python3 scripts/wirebus_cli.py examples
python3 scripts/wirebus_cli.py benchmark

# Run environment & dependency diagnostics
python3 scripts/wirebus_cli.py doctor
```

Curated GitHub upstream repository metadata for Modules 21–27 is stored in `config/github_module_catalog.json`.
