# Hydro, Geothermal & Marine Renewable Energy Module

This module provides open-source physics models and techno-economic tools for **dispatchable and marine renewables**: run-of-river & pumped-storage hydropower, geothermal / Enhanced Geothermal Systems (EGS), wave energy converters (WEC), and tidal stream turbines.

## Included Open Source Tools

| Domain | Tool / Project | Upstream Repository | Description |
|---|---|---|---|
| **Geothermal** | **GEOPHIRES-X (NREL)** | [`NatLabRockies/GEOPHIRES-X`](https://github.com/NatLabRockies/GEOPHIRES-X) | Geothermal & EGS subsurface thermal drawdown, binary/flash plant performance, and LCOE simulator |
| **Marine / Tidal** | **MHKiT-Python** | [`MHKiT-Software/MHKiT-Python`](https://github.com/MHKiT-Software/MHKiT-Python) | U.S. DOE Marine and Hydrokinetic Toolkit for wave, tidal, and river resource assessment & IEC compliance |
| **Wave Energy** | **WEC-Sim** | [`WEC-Sim/WEC-Sim`](https://github.com/WEC-Sim/WEC-Sim) | NREL/Sandia Wave Energy Converter multi-body hydrodynamic time-domain simulator |
| **Hydropower** | **HydroPowerSimulations.jl** | [`NREL-Sienna/HydroPowerSimulations.jl`](https://github.com/NREL-Sienna/HydroPowerSimulations.jl) | Reservoir, cascaded hydro, and pumped-storage dispatch modeling in the Sienna ecosystem |

## Core Physics Models Covered

- **Hydropower Turbine Equation**: $P_{\text{hydro}} = \eta \rho g Q H_{\text{net}}$ (with Darcy-Weisbach penstock head loss)
- **Geothermal Binary Plant Thermal Cycle**: Reservoir thermal drawdown, Carnot/utilization efficiency, and net baseload MWe output
- **Deep-Water Wave Power Density**: $P_w = \frac{\rho g^2}{64\pi} H_s^2 T_e$ (kW/m wave crest)
- **Tidal Hydrokinetic Power**: $P_t = \frac{1}{2} \rho A C_p v^3$

## Running the Hydro, Geothermal & Marine Suite

```bash
python3 modules/19-hydro-geothermal-marine/hydro_geothermal_marine_suite.py
```
