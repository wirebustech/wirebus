# WireBus v1.1.0 LTS — Release Notes

- **Release Tag:** `v1.1.0`
- **Release Date:** 2026-11-28
- **Status:** Current Stable (LTS)
- **Manifest:** [`releases/v1.1.0/manifest.json`](manifest.json)

## Highlights

1. **31 Fully Active Functional Modules (`01`–`31`):**
   - Added 17 new modules covering **Energy Resilience (RESILIENT Project)**, **Macro Energy Modeling (TIMES-OS)**, **Green Hydrogen & Power-to-X**, **VPP & OpenADR Demand Response**, **Hydro/Geothermal/Marine**, **OT Grid Cybersecurity**, **Sector-Coupled Energy Systems**, **FLORIS Wind Wake & RdTools PV Diagnostics**, **NILM & Building MPC**, **LANL MLD Grid Restoration**, **Brightway2 Matrix LCA**, **Energy Security & MITRE ATT&CK ICS**, **Homeowner Smart-Meter Monitoring & NEM 2.0/3.0 Billing (`--input-csv`)**, **Wholesale Power Markets & BESS Revenue Stacking**, **4GDH District Heating & TES**, **Probabilistic Energy AI Forecasting & Fault Diagnostics**, and **Modern Device, Port & Framework Connectivity Hub (Module 31)**.
   - Upgraded legacy Modules `01`–`14` to live numerical physics, SciPy HiGHS LP optimization, live `ngspice` SPICE simulation, live GNU Octave eigenvalue checks, and live SQL telemetry.
   - Uniform `--json` CLI contract verified across **31 / 31** modules, plus a bespoke domain SVG logo for every module and upstream repo logo inheritance for scripts.
2. **Universal Communication Bus, Physical Port HAL & Vendor Drivers:**
   - Added `scripts/wirebus_bus.py` & `scripts/wirebus_connect.py` enabling all 31 modules, 5 vendor drivers, and 11 examples to transmit across **24 protocols** (live MQTT 3.1.1/Mosquitto, Sparkplug B, HART 7/HART-IP, Modbus TCP/RTU, IEC 60870-5-104, M-Bus, DNP3, IEC 61850, OPC UA, BACnet/SC, Matter 1.4, IEEE 2030.5, OpenADR 3.0, OCPP 2.0.1, LoRaWAN, InfluxDB, CloudEvents, OTLP, MCP) and **15 physical port classes** (RS-485/422/232, RJ45/PoE/SFP, HART 4–20 mA, SocketCAN, BLE, Thread/Zigbee, I2C/SPI/1-Wire/GPIO).
   - Upgraded Victron VE.Direct (mod-256 checksum), Pylontech CANbus (`0x351/355/356/359`), Siemens S7 DB10 big-endian struct, LuxpowerTek Modbus RTU (CRC-16), and SMA Speedwire / Fronius Solar.API JSON decoders.
3. **Hardened Distro Infrastructure & WireBus Engineering Studio GUI:**
   - Added `pyproject.toml`, non-root `Dockerfile`, `config/linux-hardware/` (`udev` rules, kernel modules, WireGuard template & SocketCAN `can0` systemd unit), hardened `docker-compose.yml` (Mosquitto MQTT + InfluxDB + Grafana + Home Assistant + optional `--profile comms` NATS/Node-RED/OTel), and **WireBus Engineering Studio** (`gui/` + `scripts/wirebus_workbench.py`, `127.0.0.1`-only authenticated GUI).
4. **Team Governance, Release Control & Final Verification Gate:**
   - Added `scripts/verify_before_push.py`, `scripts/release_manager.py`, `.githooks/` pre-commit & pre-push hooks, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `SECURITY.md`, `Makefile`, `tests/test_wirebus_suite.py`, and upgraded GitHub Actions CI + Packages + Release pipelines.

## Verification Metrics

- `mypy` static type check: **0 errors** across all 60 Python files
- `tests/test_wirebus_suite.py`: **100% passing** (31/31 `--json` module checks + live MQTT/HART-IP/protocol/logo/Studio GUI security tests)
- `scripts/scada_health_check.py`: **0 schema errors, 0 security advisories**
