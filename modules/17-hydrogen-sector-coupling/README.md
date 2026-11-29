# Green Hydrogen, E-Fuels & Sector Coupling Module

This module covers Power-to-X (P2X) engineering, PEM/Alkaline electrolysis, green hydrogen & ammonia production, synthetic e-fuels, and multi-vector sector coupling (electricity + heat + hydrogen + industry).

## Included Open Source Tools

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **H2Integrate (GreenHEART)** | [`NatLabRockies/H2Integrate`](https://github.com/NatLabRockies/H2Integrate) | NREL OpenMDAO-based hybrid energy & green hydrogen / ammonia / steel systems engineering framework |
| **NREL HOPP** | [`NREL/HOPP`](https://github.com/NREL/HOPP) | Hybrid Optimization and Performance Platform for wind + solar + storage plants feeding electrolyzers |
| **NREL ProFAST** | [`NatLabRockies/ProFAST`](https://github.com/NatLabRockies/ProFAST) | Production Financial Analysis Scenario Tool for GAAP Levelized Cost of Hydrogen (LCOH) modeling |
| **Multi-Vector Simulator (MVS)** | [`rl-institut/multi-vector-simulator`](https://github.com/rl-institut/multi-vector-simulator) | Open-source local sector-coupled electricity, heat, and gas/H₂ optimization engine |
| **PyPSA-Earth** | [`pypsa-meets-earth/pypsa-earth`](https://github.com/pypsa-meets-earth/pypsa-earth) | Global open-source power & sector-coupled hydrogen/e-fuel network model |
| **RESILIENT E-Fuels** | [`resilient-project/resilient-project.github.io`](https://github.com/resilient-project/resilient-project.github.io) | Resilient industry transformation, carbon capture, biomass, and e-fuels network layout workflows |

## Engineering Metrics Covered

- **Specific Electrolyzer Energy Consumption**: $\text{kWh}_{e} / \text{kg H}_2$ (LHV = 33.33 kWh/kg, HHV = 39.41 kWh/kg)
- **Levelized Cost of Hydrogen (LCOH)**: $\$/\text{kg H}_2$ including CAPEX, stack replacement, renewable electricity, and water consumption
- **Power-to-X Conversion Chain**: Electrolytic $\text{H}_2$ → Green Ammonia ($\text{NH}_3$) / e-Methanol ($\text{CH}_3\text{OH}$) synthesis yield
- **Sector-Coupled Waste Heat Recovery**: District heating utilization from electrolyzer cooling loops

## Running the Hydrogen & Sector Coupling Suite

```bash
python3 modules/17-hydrogen-sector-coupling/hydrogen_sector_suite.py
```
