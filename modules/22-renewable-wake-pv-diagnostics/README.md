# Renewable Wake Modeling & PV Diagnostics Module

This module integrates specialized open-source renewable plant performance analytics: wind farm wake steering control and multi-year photovoltaic degradation & telemetry quality diagnostics.

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **NREL FLORIS** | [`NREL/floris`](https://github.com/NREL/floris) | Controls-focused wind farm wake modeling and yaw wake-steering optimization |
| **RdTools** | [`NatLabRockies/rdtools`](https://github.com/NatLabRockies/rdtools) | Reproducible PV Year-on-Year (YoY) degradation rate & soiling loss analytics |
| **Solar Data Tools** | [`NatLabRockies/solar-data-tools`](https://github.com/NatLabRockies/solar-data-tools) | Statistical signal processing for cleaning and evaluating unlabeled PV telemetry |
| **PVDeg** | [`NatLabRockies/PVDegradationTools`](https://github.com/NatLabRockies/PVDegradationTools) | Physical PV degradation mechanisms (LeTID, moisture, UV, thermal) with Monte Carlo uncertainty |

## Running the Renewable Wake & PV Diagnostics Suite

```bash
python3 modules/22-renewable-wake-pv-diagnostics/renewable_wake_and_pv_degradation.py
python3 modules/22-renewable-wake-pv-diagnostics/renewable_wake_and_pv_degradation.py --json
```
