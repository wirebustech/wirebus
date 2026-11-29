# Sector-Coupled Energy Systems Module

This module provides multi-commodity, sector-coupled energy systems optimization linking electricity, district heating, and battery storage using open-source weather-to-generation and LP/MILP modeling frameworks.

## Included Open Source GitHub Repositories

| Tool / Framework | Upstream Repository | Description |
|---|---|---|
| **oemof-solph** | [`oemof/oemof-solph`](https://github.com/oemof/oemof-solph) | Modular Python LP/MILP model generator for multi-sector energy systems |
| **FINE** | [`FZJ-IEK3-VSA/FINE`](https://github.com/FZJ-IEK3-VSA/FINE) | Framework for Integrated Energy Systems Modeling (Forschungszentrum Jülich) |
| **urbs** | [`tum-ens/urbs`](https://github.com/tum-ens/urbs) | Multi-commodity regional linear energy optimization model (TU Munich) |
| **atlite** | [`pypsa/atlite`](https://github.com/pypsa/atlite) | Weather-to-renewable-potential conversion engine (solar & wind profiles) |
| **Sienna (PowerSystems.jl)** | [`Sienna-Platform/PowerSystems.jl`](https://github.com/Sienna-Platform/PowerSystems.jl) | High-performance power system data & production cost modeling in Julia |
| **PowerSimData** | [`Breakthrough-Energy/PowerSimData`](https://github.com/Breakthrough-Energy/PowerSimData) | Large-scale transmission power system scenario simulation |

## Running the Sector-Coupled Energy Systems Suite

```bash
python3 modules/21-sector-coupled-energy-systems/energy_systems_dispatch.py
python3 modules/21-sector-coupled-energy-systems/energy_systems_dispatch.py --hours 48 --json
```
