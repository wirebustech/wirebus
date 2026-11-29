<p align="center">
  <img src="assets/wirebus_horizontal_logo.svg" alt="WireBus — Energy Systems Platform Logo" width="650">
</p>

<p align="center">
  <b>A specialized open-source Linux distribution engineered for power systems analysis, renewable microgrids, battery electrochemistry, energy finance, carbon accounting, and SCADA automation.</b>
</p>

---

```
                  +-------------------------------------------------------------+
                  |                 WIREBUS SYSTEM ARCHITECTURE                 |
                  +-------------------------------------------------------------+
                                                 |
         +------------------------+--------------+--------------+------------------------+
         |                        |                             |                        |
+------------------+    +-------------------+         +-------------------+    +------------------+
| SOLAR PV ENGINE  |    | WIND AERO-ELASTIC |         | MICROGRID OPF     |    | ELECTROCHEMISTRY |
| pvlib / PySAM    |    | OpenFAST / QBlade |         | PyPSA / pandapower|    | PyBaMM / OpenEMS |
+------------------+    +-------------------+         +-------------------+    +------------------+
         |                        |                             |                        |
         +------------------------+--------------+--------------+------------------------+
                                                 |
         +---------------------------------------+---------------------------------------+
         |                                                                               |
+------------------------------------+                         +-----------------------------------+
| INDUSTRIAL SCADA & MODBUS CORE     |                         | COMMERCIAL VENDOR SUITE           |
| Grafana / InfluxDB / Home Assistant|                         | Victron, Pylontech, Siemens, SMA, |
| MQTT / DNP3 Gateways               |                         | Tesla, Vestas, GE, BYD, CATL, etc.|
+------------------------------------+                         +-----------------------------------+
```

---

## 🏭 Commercial Renewable Energy Vendor Integrations

WireBus provides pre-mapped registers, protocol drivers, and SDK tools for commercial vendors in solar, wind, hydro, battery storage, and EV infrastructure:

| Category | Commercial Vendor & Ecosystem | Supported Hardware & Protocols | Driver Module |
|---|---|---|---|
| ☀️ **Solar** | **Victron Energy** | MultiPlus-II, Quattro, SmartSolar MPPT, Cerbo GX (VE.Direct / VE.Bus / VRM) | `vendor-drivers/victron_vrm_bridge.py` |
| ☀️ **Solar** | **LuxpowerTek** | LXP Hybrid 12k, SNA 5000, LXP-LB 5k (Lux Cloud / Modbus RTU) | `vendor-drivers/luxpower_cloud_client.py` |
| ☀️ **Solar** | **SMA Solar Technology** | Sunny Boy, Sunny Tripower CORE1, Sunny Island (Speedwire UDP) | `vendor-drivers/sma_fronius_drivers.py` |
| ☀️ **Solar** | **Fronius International** | Fronius Symo, Primo, Eco (Fronius Solar.API REST) | `vendor-drivers/sma_fronius_drivers.py` |
| ☀️ **Solar** | **SolarEdge** | SE10000H, SE33.3K, Energy Bank (SunSpec Modbus TCP) | Integrated via SunSpec Engine |
| ☀️ **Solar** | **Enphase Energy** | IQ7+, IQ8M, IQ Battery 5P (Envoy Local API) | Integrated via Envoy Bridge |
| ☀️ **Solar** | **Growatt** | MIN 5000TL-XH, SPH 10000, MAX 125KTL3 (ShineServer API) | Integrated via Modbus RTU |
| ☀️ **Solar** | **Deye / Sol-Ark** | Deye SUN-12K, Sol-Ark 15K Hybrid Inverters (CANbus / Modbus) | Integrated via Hybrid Gateway |
| ☀️ **Solar** | **Solis (Ginlong)** | S5-GC60K, RHI-5K-Plus (SolisCloud API) | Integrated via Solis Adapter |
| ☀️ **Solar** | **ABB / Fimer** | PVS-100/120, REACT 2 Inverters (SunSpec Modbus TCP) | Integrated via Modbus Engine |
| 🔋 **Storage** | **Pylontech** | US2000C, US3000C, US5000, Force L1/L2 (CANbus 250kbps / RS485) | `vendor-drivers/pylontech_bms_reader.py` |
| 🔋 **Storage** | **Tesla Energy** | Powerwall 2, Powerwall 3, Megapack 2XL (Local Gateway API) | Integrated via Tesla Fleet API |
| 🔋 **Storage** | **BYD Energy** | Battery-Box Premium HVS/HVM/LVS (CANbus Protocol) | Integrated via CAN Adapter |
| 🔋 **Storage** | **CATL** | EnerOne LFP BESS, EnerC Grid Storage Containers (Modbus TCP) | Integrated via Storage Core |
| ⚙️ **Hydro** | **Siemens Energy** | S7-1200 / S7-1500 PLC, Spectrum Power SCADA (S7comm TCP 102) | `vendor-drivers/siemens_s7_scada.py` |
| ⚙️ **Hydro** | **Andritz Hydro** | Francis & Pelton Turbines, Metris DiOMera SCADA (Modbus TCP) | Integrated via Hydro Engine |
| 💨 **Wind** | **Vestas Wind Systems** | V150-4.2 MW, V162-6.2 MW EnVentus (VMP SCADA Gateway) | Integrated via Wind Gateway |
| 💨 **Wind** | **GE Vernova** | Haliade-X 12MW, GE 3.4MW, Mark VIe SCADA System | Integrated via Mark VIe Client |
| ⚡ **Grid** | **Schneider Electric** | Conext XW Pro, EcoStruxure Microgrid Advisor (Modbus TCP) | Integrated via EcoStruxure |
| 🔌 **EV** | **LF Energy EVerest / OpenEVSE** | EVerest Core Station, OpenEVSE (OCPP 1.6J / 2.0.1 Engine) | Integrated via EV Gateway |

---

## 🛠️ Adding Custom Vendor Applications (Extension SDK & CLI)

WireBus includes a modular **Vendor Extension SDK & CLI tool** allowing engineers to add custom vendor applications with auto-generated driver boilerplates:

### Command Line Interface (CLI):
```bash
# 1. List all registered vendors
python3 vendor-drivers/vendor_registry.py list

# 2. Register a new custom equipment vendor
python3 vendor-drivers/vendor_registry.py add --name "HydroTech" --category "hydro" --protocol "ModbusTCP" --devices "HydroTurbine-V1"
```
This automatically registers the equipment in `config/vendor_registers.json` and creates a runnable driver boilerplate in `vendor-drivers/hydrotech_driver.py`.

---

## 🧰 Core Engineering Domain Modules

WireBus organizes open-source energy engineering tools into core domain suites spanning generation, resilience, macro energy modeling, sector coupling, VPP operations, and OT cybersecurity:

| Domain Category | Integrated Open-Source Tools | Key Applications |
|---|---|---|
| ⚡ **Power-System Modelling & Analysis** | **OpenDSS**, **pandapower**, **VeraGrid**, **Matpower**, **PowerModels.jl**, **ANDES**, **GridLAB-D** | Transmission & distribution power flow, AC/DC OPF, dynamic stability, short-circuit, and feeder simulation |
| ☀️🌱 **Energy Planning & Renewables** | **PyPSA**, **OSeMOSYS**, **Calliope**, **NREL SAM** (PySAM), **pvlib-python**, **OpenFAST**, **EnergyPlus** | Sector-coupled energy transition planning, aero-elastic wind simulation, solar PV irradiance, and building HVAC modeling |
| 🛡️ **Energy Resilience & Outage Planning** | **RESILIENT Project** (`resilient-project.github.io`), **NREL REopt**, **Sandia PyMDT**, **PNNL MCOR**, **MicrogridUP** | Two-stage stochastic optimization, CVaR tail-risk planning, extreme weather / Dunkelflaute stress tests, and multi-day islanding |
| 🗺️ **Macro Energy System Modeling** | **TIMES-OS** (`kanors-emr/TIMES-OS`), **PyPSA-Eur**, **GenX**, **Temoa**, **MESSAGEix**, **EnergyScope**, **SpineOpt.jl**, **Switch 2.0** | GAMS-free TIMES `.DD` matrix optimization, multi-period capacity expansion (2025–2050), and national decarbonization pathways |
| 💧🔀 **Hydrogen, VPP & Baseload Renewables** | **H2Integrate**, **HOPP**, **ProFAST**, **FlexMeasures**, **OpenLEADR**, **OpenFMB**, **GEOPHIRES-X**, **MHKiT** | Green H₂ / e-fuels LCOH, OpenADR 3.0 VPP peak shaving, run-of-river hydro, geothermal ORC, and wave/tidal physics |
| 🔐 **OT Grid Cybersecurity & Protection** | **Zeek**, **CISA ICSNPP (Modbus/DNP3)**, **libiec61850**, **OpenPLC**, **INL Malcolm**, **GRASSMARLIN** | Passive SCADA anomaly detection, IEEE 1547-2018 DER ride-through verification, and IEC 62443 OT zone auditing |
| 🏠 **Homeowner Monitoring & Net Metering** | **Home Assistant Energy**, **IoTaWatt**, **Emoncms**, **DSMR-Reader**, **evcc**, **EMHASS**, **ESPHome**, **Tasmota** | Whole-home & circuit CT monitoring, bi-directional P1 smart meters, solar self-consumption, and Flat/Tiered/TOU/NEM 2.0 & 3.0 billing |
| 🔬 **Engineering Computation & CAD** | **GNUOctave**, **Scilab/Xcos**, **OpenModelica**, **FEMM**, **QElectroTech**, **KiCad**, **ngspice**, **LibreCAD** | Physical simulation, electrical single-line schematics, power electronics PCB layout, and SPICE transient analysis |
| 📊 **Data Engineering & Visualisation** | **DuckDB**, **PostgreSQL** (PostGIS), **Grafana**, **QGIS** | Fast analytical SQL queries, spatial/time-series data infrastructure, real-time SCADA telemetry dashboards, and GIS spatial mapping |

---

## ⚙️ Unified System Control & Automation CLI (`scripts/`)

WireBus ships with an operational CLI, **WireBus Engineering Studio** localhost GUI, universal 24-protocol / 15-port communication bus, logo inheritance engine, and SCADA validation suite to orchestrate all 31 modules, run benchmarks, and audit hardware/telemetry configs:

```bash
# List all 31 functional modules, reference examples, and vendor drivers
python3 scripts/wirebus_cli.py list

# Run a single module (e.g., 15 Resilience, 27 Home Net Metering, 30 Energy AI, 31 Protocols) or all 31
python3 scripts/wirebus_cli.py run 15
python3 scripts/wirebus_cli.py run 27
python3 scripts/wirebus_cli.py run 31
python3 scripts/wirebus_cli.py run all

# Publish ANY module or vendor driver live over MQTT, HART-IP, RS-485 Modbus, Sparkplug B, InfluxDB, or OTLP
python3 scripts/wirebus_cli.py run 27 --protocol mqtt --publish mqtt://127.0.0.1:1883/wirebus/home
python3 scripts/wirebus_connect.py send driver:victron --protocol hart-ip --endpoint hart-ip://127.0.0.1:5094
python3 scripts/wirebus_connect.py ports

# Launch the modern localhost-only (127.0.0.1:8765) WireBus Engineering Studio GUI
python3 scripts/wirebus_cli.py gui --open
# or: make gui

# Execute all reference engineering examples & timing benchmarks
python3 scripts/wirebus_cli.py examples
python3 scripts/wirebus_cli.py benchmark

# Run environment diagnostics, logo audit & SCADA register/Docker config health checks
python3 scripts/wirebus_cli.py doctor
python3 scripts/wirebus_logos.py audit
python3 scripts/scada_health_check.py
bash scripts/system_provisioning_check.sh
```

---

## 📂 31 Functional Module Directories

WireBus is organized into 31 functional tool directories (each with its own bespoke `logo.svg`):

```
wirebus/
├── assets/                                  # Official Logo, Module SVGs & Inherited Script Logos
│   ├── wirebus_icon.svg                     # 512x512 Icon Badge
│   ├── wirebus_horizontal_logo.svg          # 900x220 Horizontal Logo
│   └── logos/                               # 31 module SVGs, 12 upstream-inherited logos & 15 custom script SVGs
├── gui/                                     # WireBus Engineering Studio modern localhost GUI (HTML/CSS/DOM-safe JS)
├── modules/                                 # 31 Functional Tool Directories
│   ├── 01-solar-pv/                         # pvlib-python, NREL SAM, PySAM, PVGIS, r.sun
│   ├── 02-wind-energy/                      # OpenFAST, FAST.Farm, QBlade, windpowerlib, Continuum (OSES Terrain Exposure/MCP/IEC Exceedance)
│   ├── 03-microgrid-energy-systems/         # OpenDSS, pandapower, VeraGrid, Matpower, PowerModels.jl, ANDES, GridLAB-D, PyPSA, Calliope
│   ├── 04-battery-storage/                  # PyBaMM, OpenEMS
│   ├── 05-building-energy/                  # EnergyPlus, OpenStudio
│   ├── 06-monitoring-scada-iot/             # DuckDB, PostgreSQL, Grafana, Home Assistant, emoncms
│   ├── 07-cad-electronics-design/           # QElectroTech, KiCad, ngspice, draw.io, LibreCAD, FreeCAD
│   ├── 08-simulation-framework/             # GNUOctave, Scilab/Xcos, OpenModelica, FEMM, openEMS
│   ├── 09-gis-spatial/                      # QGIS, GRASS GIS
│   ├── 10-lf-energy-projects/               # GridAPPS-D, OpenSTEF, PowerGridModel, OperatorFabric, openEEmeter
│   ├── 11-ev-charging/                      # EVerest Core, OpenEVSE
│   ├── 12-data-science-base/                # DuckDB, NumPy, pandas, SciPy, matplotlib, JupyterLab
│   ├── 13-energy-finance-economics/         # pyPPA, NREL PySAM Financials, levelisedcost, PyThermoNomics, OpenPyTEA
│   ├── 14-carbon-accounting-energy-efficiency/ # CodeCarbon, openEEmeter, Green Metrics Tool, ghg-calculator, OWID CO2, Kepler
│   ├── 15-energy-resilience/                # RESILIENT Project (PyPSA-Eur Stochastic/CVaR), NREL REopt, Sandia PyMDT, PNNL MCOR, MicrogridUP, VOLTTRON
│   ├── 16-energy-system-modeling/           # TIMES-OS (GAMS-free .DD LP), PyPSA-Eur, GenX, Temoa, MESSAGEix, EnergyScope, SpineOpt.jl, Switch 2.0
│   ├── 17-hydrogen-sector-coupling/         # NREL H2Integrate, HOPP, ProFAST (LCOH), Multi-Vector Simulator, PyPSA-Earth, RESILIENT E-Fuels
│   ├── 18-demand-response-vpp/              # FlexMeasures, OpenLEADR (OpenADR), OpenFMB, Eclipse VOLTTRON, GridWorks, BEMServer
│   ├── 19-hydro-geothermal-marine/          # GEOPHIRES-X, MHKiT-Python, WEC-Sim, HydroPowerSimulations.jl
│   ├── 20-grid-cybersecurity-ot-ops/        # Zeek, CISA ICSNPP (Modbus/DNP3), libiec61850, OpenPLC, INL Malcolm, GRASSMARLIN
│   ├── 21-sector-coupled-energy-systems/    # oemof-solph, FZJ FINE, tum-ens urbs, PyPSA atlite, Sienna PowerSystems.jl, PowerSimData
│   ├── 22-renewable-wake-pv-diagnostics/    # NREL FLORIS wind wake steering, RdTools YoY PV degradation, solar-data-tools, PVDeg
│   ├── 23-energy-efficiency-nilm-mpc/       # NILMTK load disaggregation, CityLearn, IBPSA BOPTEST, Sinergym, LBNL OpenBuildingControl
│   ├── 24-grid-restoration-resilience/      # PowerModelsRestoration.jl (MLD), PowerModelsONM.jl, Grid2Op, REopt.jl, pymgrid
│   ├── 25-energy-sustainability-lca/        # Brightway2 matrix LCA, premise 2035 IAM scenarios, Electricity Maps carbon shift, OpenLCA
│   ├── 26-energy-security-supply-ics/       # HHI & Shannon-Wiener supply security, IEA reserves, CISA ICSNPP-DNP3, IEC-104 & MITRE ATT&CK ICS
│   ├── 27-home-energy-net-metering/         # Home Assistant Energy, IoTaWatt, Emoncms, DSMR-Reader, evcc, EMHASS, ESPHome, Tasmota (Billing & NEM 2.0/3.0 + CSV)
│   ├── 28-energy-markets-bess-stacking/     # EPRI DER-VET, GridStatus, Sienna PowerSimulations.jl — Co-optimized LMP arbitrage & frequency regulation LP
│   ├── 29-district-heating-thermal-storage/ # pandapipes, TESPy, THERMOS, Modelica IBPSA — 4GDH pipeflow, stratified TES & industrial heat pumps
│   ├── 30-energy-ai-forecasting-diagnostics/# OpenClimateFix PVNet, Solar Forecast Arbiter, OpenSTEF, skforecast — P10/P50/P90 quantile LP & fault AI
│   └── 31-modern-protocols-connectivity/    # Matter 1.4/Thread, IEEE 2030.5, OpenADR 3.0, OCPP 2.0.1/ISO 15118-20, HART 7/HART-IP, DNP3, IEC-104, M-Bus, OPC UA, MQTT/Sparkplug B, gRPC, OTLP & MCP
├── examples/                                # Runnable Reference Engineering Scripts & Sample Smart-Meter CSV
│   ├── pvlib_irradiance.py                  # Solar PV POA irradiance & yield
│   ├── openfast_wind_simulation.py          # Wind aero-elastic power simulation
│   ├── continuum_wind_resource_assessment.py# Continuum (OSES) ERA5 grid, Terrain SRDH, MCP & IEC P50/P90 Monte Carlo WRA
│   ├── pypsa_powerflow.py                   # 5-Bus Microgrid OPF via PyPSA
│   ├── pybamm_battery_degradation.py        # Lithium-ion SPM electrochemical degradation
│   ├── duckdb_energy_analytics.py           # In-process DuckDB telemetry SQL analytics
│   ├── scada_modbus_client.py               # SunSpec Modbus TCP telemetry client
│   ├── resilient_stochastic_outage.py       # RESILIENT two-stage stochastic & CVaR BESS sizing
│   ├── times_os_capacity_expansion.py       # TIMES-OS .DD parser & GAMS-free HiGHS LP
│   ├── hydrogen_lcoh_electrolyzer.py        # 25 MW PEM electrolyzer LCOH sensitivity
│   ├── vpp_openadr_dispatch.py              # 24h VPP tariff arbitrage & OpenADR peak shaving
│   ├── home_smart_meter_bill_simulator.py   # Bi-directional OBIS P1 smart meter & net metering bill calculator
│   └── sample_home_smart_meter.csv          # Sample hourly homeowner smart-meter export for Module 27 --input-csv
├── scripts/                                 # Unified System Control, Studio GUI, Universal Bus & QA Suite
│   ├── wirebus_cli.py                       # Module/driver orchestrator, publisher, GUI launcher & benchmark CLI
│   ├── wirebus_workbench.py                 # WireBus Engineering Studio localhost (127.0.0.1) GUI & API server
│   ├── wirebus_bus.py                       # Universal 24-protocol & 15-physical-port communication HAL
│   ├── wirebus_connect.py                   # Live port discovery, frame tester, bridge & protocol transmitter CLI
│   ├── wirebus_logos.py                     # 31-module SVG generator & upstream repo logo inheritance engine
│   ├── verify_before_push.py                # Mandatory 7-check Final Verification Gate before commit/push
│   ├── scada_health_check.py                # SCADA register, Mosquitto, Grafana, gRPC/MCP & Docker auditor
│   └── system_provisioning_check.sh         # OS & engineering toolchain diagnostic check
├── config/                                  # Package manifests, SCADA maps, Docker stack, hardware udev/CAN & GitHub catalog
│   ├── github_module_catalog.json           # Machine-readable catalog of 49 verified GitHub repos (Modules 21-30)
│   ├── linux-hardware/                      # udev rules (VE.Direct/RS485/P1) & SocketCAN can0 systemd unit
│   ├── grafana/provisioning/                # Pre-provisioned Flux datasource & WireBus energy overview dashboard
│   ├── mosquitto/mosquitto.conf             # Eclipse Mosquitto MQTT telemetry broker config
│   ├── .env.example                         # Secret template for hardened Docker Compose deployment
│   ├── modbus_scada_map.json                # SunSpec Modbus TCP register map
│   ├── vendor_registers.json                # Commercial vendor SCADA signal registry
│   ├── requirements-energy.txt              # Python energy modeling & optimization packages
│   └── docker-compose.yml                   # Hardened Mosquitto, InfluxDB, Grafana & Home Assistant stack
├── tests/                                   # Physics, billing, protocol & security regression tests (pytest / unittest)
├── Dockerfile                               # Non-root WireBus container appliance (Python 3.12 + ngspice + octave)
├── pyproject.toml                           # Installable wirebus CLI package & QA configuration
├── vendor-drivers/                          # Vendor Driver Suite & Extension SDK
│   ├── vendor_registry.py                   # CLI Manager & Extension SDK
│   ├── victron_vrm_bridge.py                # Victron VE.Direct / VE.Bus / VRM API driver
│   ├── pylontech_bms_reader.py              # Pylontech CANbus & RS485 BMS decoder
│   ├── siemens_s7_scada.py                  # Siemens S7-1200/1500 PLC S7comm driver
│   ├── luxpower_cloud_client.py             # LuxpowerTek inverter & Lux Cloud client
│   ├── sma_fronius_drivers.py               # SMA Speedwire & Fronius Solar.API drivers
│   └── templates/
│       └── custom_vendor_template.py        # Boilerplate template for new custom vendors
├── build-scripts/                           # Installer & Systemd provisioning hooks
│   ├── install-wirebus.sh                   # System dependency & engineering suite installer
│   └── wirebus-first-boot.sh                # First-boot telemetry & module sync service
├── docs/                                    # Package catalog & reference documentation
├── website/                                 # Technical Workstation Portal & Microgrid Visualizer
├── LICENSE
└── README.md
```

---

## 📄 License

Licensed under the [MIT License](LICENSE).

---

## 🏷️ Releases, Versioning & Team Development Governance

WireBus uses **Semantic Versioning 2.0.0** (`VERSION` + `CHANGELOG.md`), dedicated per-release sections under [`releases/`](releases/README.md) (`v1.0.0`, `v1.1.0`), and a mandatory **Final Verification Gate** before commits and pushes are accepted by administrators:

```bash
# 1. Onboard as a developer (activates .githooks/pre-commit, commit-msg, pre-push)
make setup

# 2. Run the mandatory Final Verification Gate before pushing / opening a PR
make verify

# 3. Check SemVer & release manifest synchronization
make release-check
```

- **Release Directory:** [`releases/README.md`](releases/README.md) | [`releases/v1.1.0/RELEASE_NOTES.md`](releases/v1.1.0/RELEASE_NOTES.md) | [`CHANGELOG.md`](CHANGELOG.md)
- **Developer Guide & Branching Policy:** [`CONTRIBUTING.md`](CONTRIBUTING.md) | [`SECURITY.md`](SECURITY.md)
- **Administrator Governance:** `.github/CODEOWNERS`, `.github/workflows/ci.yml` (`Final Verification Gate`), `.github/workflows/pr-governance.yml`, `.github/workflows/release.yml`, and `scripts/configure_github_governance.py`.

