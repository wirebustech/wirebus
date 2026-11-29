# Energy Efficiency, NILM Disaggregation & Building MPC Module

This module focuses on operational building and facility energy efficiency through Non-Intrusive Load Monitoring (NILM) appliance disaggregation and Model Predictive Control (MPC) / RL building thermal optimization.

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **NILMTK** | [`nilmtk/nilmtk`](https://github.com/nilmtk/nilmtk) | Non-Intrusive Load Monitoring toolkit for smart-meter energy disaggregation |
| **CityLearn** | [`citylearn-project/CityLearn`](https://github.com/citylearn-project/CityLearn) | Multi-building energy coordination, demand response, and RL benchmarking environment |
| **IBPSA BOPTEST** | [`ibpsa/project1-boptest`](https://github.com/ibpsa/project1-boptest) | Building Optimization Testing Framework for standardized HVAC control benchmarking |
| **Sinergym** | [`ugr-sail/sinergym`](https://github.com/ugr-sail/sinergym) | EnergyPlus Gymnasium environment for building thermal comfort & efficiency control |
| **OpenBuildingControl** | [`lbl-srg/obc`](https://github.com/lbl-srg/obc) | LBNL Control Description Language (CDL) and standardized building control sequences |

## Running the Energy Efficiency, NILM & Building MPC Suite

```bash
python3 modules/23-energy-efficiency-nilm-mpc/energy_efficiency_nilm_hvac.py
python3 modules/23-energy-efficiency-nilm-mpc/energy_efficiency_nilm_hvac.py --json
```
