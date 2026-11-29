# Macro Energy System Modeling & Capacity Expansion Module

This module brings together open-source whole-energy system model generators and multi-period capacity expansion frameworks, anchored by **TIMES-OS** (GAMS-free open-source TIMES) and modern Python/Julia LP/MILP modeling ecosystems.

## Included Open Source Frameworks

| Tool / Framework | Upstream Repository | Language / Solver | Description |
|---|---|---|---|
| **TIMES-OS** | [`kanors-emr/TIMES-OS`](https://github.com/kanors-emr/TIMES-OS) | Python / HiGHS, CPLEX | Open-source implementation of the IEA-ETSAP TIMES energy model generator reading `.DD` files without requiring a GAMS license |
| **TIMES-OS Models** | [`kanors-emr/TIMES-OS-models`](https://github.com/kanors-emr/TIMES-OS-models) | TIMES `.DD` / JSON | Public benchmark TIMES models and solver verification suite comparing TIMES-OS against legacy GAMS-TIMES |
| **PyPSA-Eur** | [`PyPSA/pypsa-eur`](https://github.com/PyPSA/pypsa-eur) | Python / Linopy, HiGHS | Open sector-coupled European transmission, power, heat, transport, and hydrogen optimization workflow |
| **GenX** | [`GenXProject/GenX`](https://github.com/GenXProject/GenX) | Julia / HiGHS, Gurobi | High-resolution electricity resource capacity expansion model with unit commitment and storage |
| **Temoa** | [`temoaproject/temoa`](https://github.com/temoaproject/temoa) | Python / Pyomo | Tools for Energy Model Optimization and Analysis — open-source bottom-up energy economy model |
| **MESSAGEix** | [`iiasa/message_ix`](https://github.com/iiasa/message_ix) | Python / ixmp | IIASA integrated assessment and multi-sectoral national/global energy transition modeling framework |
| **EnergyScope** | [`energyscope/EnergyScope`](https://github.com/energyscope/EnergyScope) | Python / AMPL, HiGHS | Strategic whole-energy system MILP optimization across electricity, heating, mobility, and industry |
| **SpineOpt.jl** | [`spine-tools/SpineOpt.jl`](https://github.com/spine-tools/SpineOpt.jl) | Julia / JuMP | Flexible multi-energy and stochastic investment/operational modeling framework |
| **Switch 2.0** | [`switch-model/switch`](https://github.com/switch-model/switch) | Python / Pyomo | Multi-period, multi-node power system decarbonization & transmission expansion model |

## Core Modeling Capabilities

- **TIMES-OS `.DD` Reference Energy System (RES)** parsing (commodities, processes, CAPEX, FOM, VOM, efficiency, emission factors)
- **Multi-Period Least-Cost Capacity Expansion (2025–2050)** under carbon-cap or carbon-price trajectories
- **Open-Source Linear Programming (HiGHS / SciPy)** with zero proprietary GAMS dependency
- **Marginal Abatement & Shadow Carbon Price Analysis**

## Running the Energy Modeling Suite

```bash
python3 modules/16-energy-system-modeling/energy_modeling_suite.py
```
