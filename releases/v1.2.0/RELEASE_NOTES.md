# WireBus v1.2.0 LTS — Release Notes

- **Release Tag:** `v1.2.0`
- **Release Date:** 2026-11-29
- **Status:** Current Stable (LTS)
- **Live Website:** [https://wirebustech.github.io/wirebus/](https://wirebustech.github.io/wirebus/)
- **Manifest:** [`releases/v1.2.0/manifest.json`](manifest.json)

## Highlights (Closes Roadmap Issues #2, #3, #4 & #5)

1. **Universal Communication Bus, Physical Port HAL, Module 31 & Inter-Module Router:**
   - Added **Module 31 (`31-modern-protocols-connectivity`)**, `scripts/wirebus_bus.py`, `scripts/wirebus_connect.py`, and persistent `config/connections.json` enabling every module, vendor driver, and example script to communicate across **24 protocols** (live MQTT 3.1.1/Mosquitto, Sparkplug B, HART 7 & HART-IP, Modbus TCP/RTU, IEC 60870-5-104, M-Bus, DNP3, IEC 61850, OPC UA, BACnet/SC, Matter 1.4/Thread, IEEE 2030.5, OpenADR 3.0, OCPP 2.0.1/ISO 15118-20, LoRaWAN CayenneLPP, InfluxDB, CloudEvents, OTLP, gRPC/Proto3, ROS 2/Zenoh, MCP AI RPC) and **15 physical port classes** (RJ45, RS-485/422/232, HART 4–20 mA, RJ12, SocketCAN/CAN-FD, I2C/SPI/1-Wire/GPIO, BLE, Thread/Zigbee, LoRaWAN, Cellular/WireGuard).
2. **WireBus Engineering Studio (Modern Localhost GUI + CLI Choice):**
   - Built `gui/` (`index.html`, `studio.css`, DOM-safe `studio.js`) backed by hardened `scripts/wirebus_workbench.py` (`127.0.0.1:8765`) with KPI cards, live SVG charts, `Ctrl+K` search, dark/light themes, 1-click CLI command mirror, batch 31-module benchmarking, and a live Module-to-Module Connection Router panel.
3. **31 Bespoke Module Logos & Upstream Repository Logo Inheritance (`scripts/wirebus_logos.py`):**
   - Created custom 512×512 domain SVGs for all 31 modules (`modules/*/logo.svg`) and inherited 13 official upstream repository logos (including **Continuum**, `pvlib`, `PyPSA`, `PyBaMM`, `DuckDB`, `OpenFAST`, `Home Assistant`, `Victron`).
4. **OSES Continuum Wind Resource Assessment in Module 02:**
   - Integrated **One-Source-Energy-Solutions/Continuum** Terrain Exposure/SRDH, Variance Ratio & Orthogonal MCP vs ERA5 ARCO, Jensen RSS array wakes, and 1/10/20-yr IEC Monte Carlo P50–P99 exceedance in `modules/02-wind-energy/` and `examples/continuum_wind_resource_assessment.py`.
5. **Live Hardware I/O in All 5 Vendor Drivers (Issue #2):**
   - Added `--serial`, `--can`, `--modbus-host`, `--host`, `--sma-port`, and `--fronius-url` across Victron, Pylontech, LuxpowerTek, Siemens S7, and SMA/Fronius drivers.
6. **Green Button ESPI XML & Live DSMR 5.0 P1 Smart Meter Reader (Issue #3):**
   - Upgraded Module 27 with NAESB Green Button ESPI XML parsing (`--green-button-xml` + `examples/sample_green_button_espi.xml`) and live DSMR 5.0 P1 serial telegram decoding (`--p1-serial`) with authentic CRC-16/IBM validation.
7. **Live Open Weather, Irradiance & Utility Tariff Fetchers (Issue #4):**
   - Added `scripts/wirebus_open_data.py` (`wirebus-data` CLI) for SSRF-safe **PVGIS**, **Open-Meteo**, and **OpenEI URDB** fetching with deterministic offline fallbacks.
8. **Reproducible Ubuntu 24.04 Bootable ISO & Packer Appliance Builder (Issue #5):**
   - Added `iso-builder/` (`build-wirebus-iso.sh`, `wirebus.pkr.hcl`, `autoinstall/user-data.example`, and `README.md`) plus live GitHub Pages deployment (`.github/workflows/pages.yml`).
