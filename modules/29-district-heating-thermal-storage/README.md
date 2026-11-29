# District Heating, Thermal Storage & Industrial Electrification Module

This module covers 4th-generation district heating networks (DHN), insulated pipe thermal/hydraulic losses, stratified hot-water Thermal Energy Storage (TES), and high-temperature industrial heat pump electrification.

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **pandapipes** | [`e2nIEE/pandapipes`](https://github.com/e2nIEE/pandapipes) | Open-source pipeflow and district heating thermal-hydraulic network simulator in Python |
| **TESPy** | [`oemof/tespy`](https://github.com/oemof/tespy) | Thermal Engineering Systems in Python for heat pumps, CHP plants, and thermal cycles |
| **THERMOS** | [`thermos-project/thermos`](https://github.com/thermos-project/thermos) | Thermal Energy Resource Modelling and Optimisation System for urban district heat planning |
| **Modelica IBPSA** | [`ibpsa/modelica-ibpsa`](https://github.com/ibpsa/modelica-ibpsa) | Modelica library for building and district thermal energy systems |

## Running the District Heating & Thermal Storage Suite

```bash
python3 modules/29-district-heating-thermal-storage/district_heating_suite.py
python3 modules/29-district-heating-thermal-storage/district_heating_suite.py --demand-mwth 12.0 --json
```
