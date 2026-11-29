# Changelog

All notable changes to **WireBus** are documented in this file.
This project adheres to [Semantic Versioning 2.0.0](https://semver.org/) and [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

See [`releases/`](releases/README.md) for per-release directories, manifests, and detailed release notes.

---

## [1.1.0] - 2026-11-28

### Added
- **16 New Functional Modules (Modules 15–30)** expanding WireBus from 14 to **30 fully active modules**:
  - `15-energy-resilience` (RESILIENT Project PyPSA-Eur stochastic CVaR, NREL REopt, Sandia PyMDT, PNNL MCOR, MicrogridUP)
  - `16-energy-system-modeling` (TIMES-OS GAMS-free `.DD` LP, PyPSA-Eur, GenX, Temoa, MESSAGEix, EnergyScope, SpineOpt.jl, Switch 2.0)
  - `17-hydrogen-sector-coupling` (NREL H2Integrate, HOPP, ProFAST LCOH, MVS, PyPSA-Earth)
  - `18-demand-response-vpp` (LF Energy FlexMeasures, OpenLEADR / OpenADR 3.0, OpenFMB, VOLTTRON, GridWorks, BEMServer)
  - `19-hydro-geothermal-marine` (NREL GEOPHIRES-X, U.S. DOE MHKiT, WEC-Sim, HydroPowerSimulations.jl)
  - `20-grid-cybersecurity-ot-ops` (Zeek, CISA ICSNPP-Modbus/DNP3, libiec61850, OpenPLC, INL Malcolm, GRASSMARLIN)
  - `21-sector-coupled-energy-systems` (oemof-solph, FZJ FINE, tum-ens urbs, PyPSA atlite, Sienna, PowerSimData)
  - `22-renewable-wake-pv-diagnostics` (NREL FLORIS wake steering, RdTools YoY PV degradation, solar-data-tools, PVDeg)
  - `23-energy-efficiency-nilm-mpc` (NILMTK load disaggregation, CityLearn, IBPSA BOPTEST, Sinergym, LBNL OpenBuildingControl)
  - `24-grid-restoration-resilience` (LANL PowerModelsRestoration.jl & PowerModelsONM.jl MLD, Grid2Op, REopt.jl, pymgrid)
  - `25-energy-sustainability-lca` (Brightway2 Leontief matrix LCA, premise 2035 IAM scenarios, Electricity Maps, OpenLCA)
  - `26-energy-security-supply-ics` (HHI & Shannon-Wiener supply security, IEA 90-day reserves, CISA ICSNPP-DNP3, IEC-104 & MITRE ATT&CK ICS)
  - `27-home-energy-net-metering` (Home Assistant Energy, IoTaWatt, Emoncms, DSMR-Reader, evcc, EMHASS, ESPHome, Tasmota — OBIS smart meter & Flat/Tiered/TOU/NEM 2.0/3.0 billing + `--input-csv`)
  - `28-energy-markets-bess-stacking` (EPRI DER-VET, GridStatus, Sienna PowerSimulations.jl — co-optimized LMP arbitrage & regulation LP)
  - `29-district-heating-thermal-storage` (pandapipes, TESPy, THERMOS, Modelica IBPSA — 4GDH pipeflow, TES & industrial heat pump)
  - `30-energy-ai-forecasting-diagnostics` (OpenClimateFix PVNet, Solar Forecast Arbiter, OpenSTEF, skforecast — exact P10/P50/P90 quantile LP & fault AI)
- **Operational Systems & Local Workbench (`scripts/`):**
  - `wirebus_cli.py`, `wirebus_workbench.py` (localhost-only `127.0.0.1` secure UI & JSON API), `scada_health_check.py`, `system_provisioning_check.sh`, `verify_before_push.py`, `release_manager.py`, and `setup_dev_hooks.sh`.
- **Distro Packaging, Hardware Profiles & Governance:**
  - `pyproject.toml`, non-root `Dockerfile`, `Makefile`, `.editorconfig`, `config/linux-hardware/` (`udev` rules & `wirebus-can0.service`), `config/mosquitto/mosquitto.conf`, pre-provisioned Grafana Flux datasource & dashboard, `tests/test_wirebus_suite.py`, `releases/` directory, `.githooks/`, `CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `SECURITY.md`, and upgraded GitHub Actions CI + automated Release workflow.

### Changed
- Upgraded legacy Modules `01`–`14` and all 5 hardware vendor drivers (`vendor-drivers/`) to live physics, optimization, SQL, `ngspice`, GNU Octave, and binary/checksum protocol decoders with uniform `--json` CLI output across all 30 modules.
- Hardened `config/docker-compose.yml` to require `.env` secrets (`config/.env.example`), bind ports to `127.0.0.1` by default, and remove `network_mode: host`.
- Resolved all `mypy` static type errors across the entire codebase (`0` errors).
- Renamed repository from `wirebustech/WireBusOS` to `wirebustech/wirebus`.

---

## [1.0.0] - 2026-10-07

### Added
- Initial **WireBus v1.0.0 LTS** release featuring 14 core functional modules (`01-solar-pv` through `14-carbon-accounting-energy-efficiency`), 6 reference examples, commercial vendor registry CLI & 5 driver blueprints, Ubuntu Noble workstation installer (`build-scripts/`), Docker Compose telemetry stack, and workstation portal website.
