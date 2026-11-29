# WireBus v1.1.0 LTS — Release Notes

- **Release Tag:** `v1.1.0`
- **Release Date:** 2026-11-28
- **Status:** Current Stable (LTS)
- **Manifest:** [`releases/v1.1.0/manifest.json`](manifest.json)

## Highlights

1. **30 Fully Active Functional Modules (`01`–`30`):**
   - Added 16 new modules covering **Energy Resilience (RESILIENT Project)**, **Macro Energy Modeling (TIMES-OS)**, **Green Hydrogen & Power-to-X**, **VPP & OpenADR Demand Response**, **Hydro/Geothermal/Marine**, **OT Grid Cybersecurity**, **Sector-Coupled Energy Systems**, **FLORIS Wind Wake & RdTools PV Diagnostics**, **NILM & Building MPC**, **LANL MLD Grid Restoration**, **Brightway2 Matrix LCA**, **Energy Security & MITRE ATT&CK ICS**, **Homeowner Smart-Meter Monitoring & NEM 2.0/3.0 Billing (`--input-csv`)**, **Wholesale Power Markets & BESS Revenue Stacking**, **4GDH District Heating & TES**, and **Probabilistic Energy AI Forecasting & Fault Diagnostics**.
   - Upgraded legacy Modules `01`–`14` to live numerical physics, SciPy HiGHS LP optimization, live `ngspice` SPICE simulation, live GNU Octave eigenvalue checks, and live SQL telemetry.
   - Uniform `--json` CLI contract verified across **30 / 30** modules.
2. **Real Protocol-Decoding Hardware Vendor Drivers:**
   - Upgraded Victron VE.Direct (mod-256 checksum), Pylontech CANbus (`0x351/355/356/359`), Siemens S7 DB10 big-endian struct, LuxpowerTek Modbus RTU (CRC-16), and SMA Speedwire / Fronius Solar.API JSON decoders.
3. **Hardened Distro Infrastructure & Localhost Workbench:**
   - Added `pyproject.toml`, non-root `Dockerfile`, `config/linux-hardware/` (`udev` rules & SocketCAN `can0` systemd unit), hardened `docker-compose.yml` (Mosquitto MQTT + pre-provisioned Grafana Flux datasource & dashboard + `.env.example`), and `scripts/wirebus_workbench.py` (`127.0.0.1`-only authenticated UI).
4. **Team Governance, Release Control & Final Verification Gate:**
   - Added `scripts/verify_before_push.py`, `scripts/release_manager.py`, `.githooks/` pre-commit & pre-push hooks, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `SECURITY.md`, `Makefile`, `tests/test_wirebus_suite.py`, and upgraded GitHub Actions CI + Release pipelines.

## Verification Metrics

- `mypy` static type check: **0 errors** across all Python files
- `tests/test_wirebus_suite.py`: **100% passing** (30/30 `--json` module checks + physics/billing/protocol/workbench tests)
- `scripts/scada_health_check.py`: **0 schema errors, 0 security advisories**
