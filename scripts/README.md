# WireBus System Control & Automation Scripts

This directory contains operational system scripts for orchestrating WireBus's 20 functional modules, running engineering benchmarks, validating SCADA register maps, and auditing workstation provisioning.

## Available Scripts

| Script | Purpose | Usage |
|---|---|---|
| `wirebus_cli.py` | Unified CLI to list, run, benchmark, and diagnose all 20 modules and reference examples | `python3 scripts/wirebus_cli.py run all` |
| `scada_health_check.py` | Validates Modbus SunSpec maps, commercial vendor registers, and Docker telemetry configs | `python3 scripts/scada_health_check.py` |
| `system_provisioning_check.sh` | Checks OS kernel, engineering binaries (QGIS, KiCad, OpenModelica, Docker), and repo integrity | `bash scripts/system_provisioning_check.sh` |

## Quick Examples

```bash
# List all 20 functional modules, example scripts, and vendor drivers
python3 scripts/wirebus_cli.py list

# Run a single module by number (e.g. Module 15 Energy Resilience or Module 16 TIMES-OS)
python3 scripts/wirebus_cli.py run 15
python3 scripts/wirebus_cli.py run 16

# Run all 20 modules with machine-readable JSON output
python3 scripts/wirebus_cli.py run all --json

# Run all reference examples and timing benchmarks
python3 scripts/wirebus_cli.py examples
python3 scripts/wirebus_cli.py benchmark

# Run environment & dependency diagnostics
python3 scripts/wirebus_cli.py doctor
```
