# WireBus System Control & Automation Scripts

This directory contains operational system scripts for orchestrating WireBus's 20 functional modules, running engineering benchmarks, validating SCADA register maps, and auditing workstation provisioning.

## Available Scripts

| Script | Purpose | Usage |
|---|---|---|
| `wirebus_cli.py` | Unified CLI to list, run, benchmark, and diagnose all 20 modules and reference examples | `python3 scripts/wirebus_cli.py run all` |
| `scada_health_check.py` | Validates Modbus SunSpec maps, commercial vendor registers, and Docker telemetry configs | `python3 scripts/scada_health_check.py` |
| `system_provisioning_check.sh` | Checks OS kernel, engineering binaries (QGIS, KiCad, OpenModelica, Docker), and repo integrity | `bash scripts/system_provisioning_check.sh` |

## Curated GitHub Energy Domain Scripts (`scripts/energy-domains/`)

Each functional script implements core algorithms from leading open-source GitHub ecosystems across 6 energy engineering pillars (all support `--json` output):

| Pillar | Script | Upstream GitHub Projects | Core Computation |
|---|---|---|---|
| **Energy Systems** | `energy_systems_dispatch.py` | `oemof/oemof-solph`, `FZJ-IEK3-VSA/FINE`, `tum-ens/urbs`, `pypsa/atlite`, `Sienna-Platform/PowerSystems.jl`, `Breakthrough-Energy/PowerSimData` | 24h sector-coupled Power + District Heat + BESS HiGHS LP |
| **Renewable Energy** | `renewable_wake_and_pv_degradation.py` | `NREL/floris`, `NatLabRockies/rdtools`, `solar-data-tools`, `PVDegradationTools` | 5-turbine Jensen wake steering + RdTools 5-yr YoY PV degradation |
| **Energy Efficiency** | `energy_efficiency_nilm_hvac.py` | `nilmtk/nilmtk`, `citylearn-project/CityLearn`, `ibpsa/project1-boptest`, `ugr-sail/sinergym`, `lbl-srg/obc` | NILM combinatorial load disaggregation + 1R1C building pre-cooling MPC |
| **Energy Resilience** | `energy_resilience_mld_restoration.py` | `lanl-ansi/PowerModelsRestoration.jl`, `PowerModelsONM.jl`, `grid2op/grid2op`, `NatLabRockies/REopt.jl`, `Total-RD/pymgrid` | Priority-weighted Maximum Load Delivery (MLD) under $N-2$ damage + recovery integral |
| **Energy Sustainability** | `energy_sustainability_lca_carbon.py` | `brightway-lca/brightway2`, `polca/premise`, `electricitymaps-contrib`, `GreenDelta/openlca` | Leontief matrix LCA ($\mathbf{A}\mathbf{s}=\mathbf{f}, \mathbf{g}=\mathbf{B}\mathbf{s}$), 2035 prospective LCA & carbon-aware load shifting |
| **Energy Security** | `energy_security_supply_and_ics.py` | `cisagov/icsnpp-dnp3`, `DINA-community/icsnpp-iec60870-5-104`, `hm-seclab/MITRE-ATTCK-ICS-IEEE-9-Bus-Mapping`, `frangelbarrera/industrial-scanner` | HHI & Shannon-Wiener supply diversity, IEA 90-day reserves, and IEC-104/DNP3 MITRE ATT&CK ICS alerts |

Full repository metadata is indexed in `scripts/energy-domains/github_catalog.json`.

## Quick Examples

```bash
# List all 20 functional modules, 6 domain scripts, reference examples, and vendor drivers
python3 scripts/wirebus_cli.py list

# Run all 6 curated GitHub energy domain scripts (or any single script with --json)
python3 scripts/wirebus_cli.py domains
python3 scripts/energy-domains/energy_sustainability_lca_carbon.py --json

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
