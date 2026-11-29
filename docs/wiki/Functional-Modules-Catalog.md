# Functional Modules Catalog (Modules 01–31)

All **31 functional modules** run live numerical physics, optimization, SQL telemetry, SPICE/Octave simulations, or protocol verification, and support uniform `--json` CLI output.

| # | Module Directory | Core Capabilities & Upstream Projects |
|---|---|---|
| 01 | `01-solar-pv` | Clear-sky solar geometry, POA tilted irradiance, NOCT derating (`pvlib`, PySAM, PVGIS) |
| 02 | `02-wind-energy` | Hub-height wind shear, Weibull AEP + **Continuum** Terrain Exposure/SRDH, MCP, Jensen RSS wakes & IEC P50–P99 Monte Carlo (`Continuum`, `OpenFAST`, `windpowerlib`, QBlade) |
| 03 | `03-microgrid-energy-systems` | 5-bus DC-OPF via SciPy HiGHS (`OpenDSS`, `pandapower`, `PyPSA`, `PowerModels.jl`, `ANDES`) |
| 04 | `04-battery-storage` | 1-RC Thevenin ECM discharge + Arrhenius SEI aging (`PyBaMM`, `OpenEMS`) |
| 05 | `05-building-energy` | Envelope UA + HDD/CDD + SHGC thermal model & ASHRAE 90.1 EUI (`EnergyPlus`, `OpenStudio`) |
| 06 | `06-monitoring-scada-iot` | Live DuckDB/SQLite3 1,440-row telemetry SQL & SunSpec validation (`DuckDB`, `Grafana`, `Home Assistant`) |
| 07 | `07-cad-electronics-design` | Buck converter L/C/MOSFET loss sizing, 3-phase feeder drop + live `ngspice` RC transient (`KiCad`, `ngspice`, `FreeCAD`) |
| 08 | `08-simulation-framework` | Generator swing ODE (SciPy RK45) + live GNU Octave eigenvalue stability (`GNUOctave`, `OpenModelica`) |
| 09 | `09-gis-spatial` | NumPy 40×40 DEM slope/aspect solar siting exclusion (`QGIS`, `GRASS GIS`) |
| 10 | `10-lf-energy-projects` | 10-node radial feeder voltage sweep + OpenSTEF OLS load forecaster (`PowerGridModel`, `OpenSTEF`) |
| 11 | `11-ev-charging` | 12-EV OCPP 2.0.1 EDF depot smart-charging scheduler (`EVerest`, `OpenEVSE`) |
| 12 | `12-data-science-base` | Live FFT IEEE 519 THD harmonics & load-duration quantiles (`NumPy`, `SciPy`, `DuckDB`) |
| 13 | `13-energy-finance-economics` | LCOE, 25-yr NPV, bisection IRR, Year-1 DSCR bankability (`pyPPA`, PySAM Financials) |
| 14 | `14-carbon-accounting-energy-efficiency` | Scope 1–3 GHG inventory + CalTRACK OLS weather-normalized M&V (`CodeCarbon`, `openEEmeter`) |
| 15 | `15-energy-resilience` | Two-stage stochastic outage survivability, EENS, VoLL, CVaR(90%), N-1 (`RESILIENT Project`, `REopt`, `PyMDT`, `MCOR`) |
| 16 | `16-energy-system-modeling` | GAMS-free TIMES-OS multi-period capacity expansion LP (`TIMES-OS`, `PyPSA-Eur`, `GenX`, `Temoa`, `MESSAGEix`) |
| 17 | `17-hydrogen-sector-coupling` | PEM electrolyzer LHV, ProFAST LCOH, green NH3 & e-methanol (`H2Integrate`, `HOPP`, `ProFAST`, `MVS`) |
| 18 | `18-demand-response-vpp` | Merit-order VPP dispatch, OpenADR 3.0 peak shaving & FFR (`FlexMeasures`, `OpenLEADR`, `OpenFMB`, `VOLTTRON`) |
| 19 | `19-hydro-geothermal-marine` | Francis hydro, GEOPHIRES-X binary ORC geothermal, MHKiT wave & tidal physics |
| 20 | `20-grid-cybersecurity-ot-ops` | ICSNPP-Modbus policy audit, IEEE 1547-2018 ride-through, IEC 62443 (`Zeek`, `libiec61850`, `OpenPLC`) |
| 21 | `21-sector-coupled-energy-systems` | 24h sector-coupled Power + District Heat + BESS HiGHS LP (`oemof-solph`, `FINE`, `urbs`, `atlite`, `Sienna`) |
| 22 | `22-renewable-wake-pv-diagnostics` | 5-turbine Jensen wake steering + RdTools 5-yr YoY PV degradation (`NREL FLORIS`, `RdTools`) |
| 23 | `23-energy-efficiency-nilm-mpc` | NILMTK combinatorial load disaggregation + 1R1C building pre-cooling MPC (`NILMTK`, `CityLearn`, `BOPTEST`) |
| 24 | `24-grid-restoration-resilience` | Priority-weighted Maximum Load Delivery LP under N-2 outage (`PowerModelsRestoration.jl`, `PowerModelsONM.jl`, `Grid2Op`) |
| 25 | `25-energy-sustainability-lca` | Brightway2 Leontief matrix LCA, premise 2035 & Electricity Maps carbon shift (`Brightway2`, `premise`, `OpenLCA`) |
| 26 | `26-energy-security-supply-ics` | HHI & Shannon-Wiener supply security, IEA 90d reserves, IEC-104/DNP3 MITRE ATT&CK ICS mapping |
| 27 | `27-home-energy-net-metering` | Bi-directional OBIS smart meter, CSV ingestion, Flat/Tiered/TOU/NEM 2.0 & 3.0 billing (`Home Assistant`, `IoTaWatt`, `evcc`, `EMHASS`) |
| 28 | `28-energy-markets-bess-stacking` | Co-optimized LMP arbitrage + frequency regulation stacking LP (`EPRI DER-VET`, `GridStatus`) |
| 29 | `29-district-heating-thermal-storage` | 4GDH Darcy-Weisbach pipeflow, stratified TES & industrial heat pump (`pandapipes`, `TESPy`, `THERMOS`) |
| 30 | `30-energy-ai-forecasting-diagnostics` | Exact P10/P50/P90 Quantile Regression LP + inverter string-fault AI (`PVNet`, `OpenSTEF`, `skforecast`) |
| 31 | `31-modern-protocols-connectivity` | Matter 1.4/Thread, IEEE 2030.5, OpenADR 3.0, OCPP 2.0.1/ISO 15118-20, DNP3 CRC-16, IEC 61850, OPC UA, Sparkplug B, LoRaWAN CayenneLPP, BACnet/SC, gRPC, CloudEvents, OTLP, ROS 2/Zenoh & MCP AI RPC |

Run any module via:
```bash
python3 scripts/wirebus_cli.py run 27
python3 scripts/wirebus_cli.py run all --json
```
