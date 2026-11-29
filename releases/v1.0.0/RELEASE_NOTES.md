# WireBus v1.0.0 LTS — Release Notes (Initial Release)

- **Release Tag:** `v1.0.0`
- **Status:** Archived Baseline (Superseded by [`v1.1.0`](../v1.1.0/RELEASE_NOTES.md))
- **OS Base:** Ubuntu 24.04 LTS (Noble Numbat)

## Summary

WireBus v1.0.0 established the initial modular energy engineering workstation layout:
- **14 Functional Module Directories** (`01-solar-pv` through `14-carbon-accounting-energy-efficiency`)
- **6 Reference Examples** (`pvlib_irradiance.py`, `openfast_wind_simulation.py`, `pypsa_powerflow.py`, `pybamm_battery_degradation.py`, `duckdb_energy_analytics.py`, `scada_modbus_client.py`)
- **Commercial Vendor Driver Registry & Extension SDK** (`vendor-drivers/vendor_registry.py` + 20 commercial vendor register mappings)
- **System Provisioning & Telemetry Stack** (`build-scripts/install-wirebus.sh`, `wirebus-first-boot.sh`, `config/docker-compose.yml`)
- **Static Workstation Web Portal** (`website/`)
