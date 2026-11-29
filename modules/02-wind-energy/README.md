# Wind Energy Engineering Module (Module 02)

This module contains aero-elastic wind turbine solvers, rotor aerodynamic blade element momentum theory (BEMT) tools, farm-level wake flow models, wind power curve calculators, and **Continuum** terrain-based wind resource assessment (WRA) & IEC exceedance uncertainty modeling.

## Included Open Source Tools

| Tool | Upstream Repository | License | Description |
|---|---|---|---|
| **Continuum** | [`One-Source-Energy-Solutions/Continuum`](https://github.com/One-Source-Energy-Solutions/Continuum) | GPL-3.0 | Open-source wind resource assessment & energy yield software (16-sector Terrain Exposure/SRDH flow modeling, MCP Orthogonal & Variance Ratio vs ERA5/MERRA-2, Jensen/Eddy-Viscosity/DAWM wakes, and IEC Monte Carlo P50–P99 exceedance curves) |
| **OpenFAST** | [`OpenFAST/openfast`](https://github.com/OpenFAST/openfast) | Apache-2.0 | NREL's aero-hydro-servo-elastic wind turbine simulation engine |
| **FAST.Farm** | Bundled with OpenFAST | Apache-2.0 | Wind farm-level wake and atmospheric dynamic simulation |
| **QBlade** | [`qblade/qblade`](https://github.com/qblade/qblade) | Academic/GPL | Wind turbine blade design and aero-elastic simulation |
| **windpowerlib** | [`wind-python/windpowerlib`](https://github.com/wind-python/windpowerlib) | MIT | Python wind power output modeling based on weather data |

## Running the Wind Energy & Continuum WRA Suite

```bash
# Run Module 02 (Weibull AEP + Continuum Terrain Exposure, MCP, Wake & IEC P50/P75/P90/P95/P99)
python3 modules/02-wind-energy/wind_energy_suite.py
python3 modules/02-wind-energy/wind_energy_suite.py --json

# Run the standalone Continuum Wind Resource Assessment & ERA5 grid reference script
python3 examples/continuum_wind_resource_assessment.py --lat 41.25 --lon -104.82 --turbines 10

# Route live Continuum wind yield telemetry into Energy Markets (Module 28) via MQTT
python3 scripts/wirebus_connect.py route-run continuum-wind-to-markets-mqtt
```
