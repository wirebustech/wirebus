# Grid Restoration & Networked Microgrid Resilience Module

This module covers severe $N-k$ power grid contingency response, priority-weighted Maximum Load Delivery (MLD) restoration, networked microgrid islanding, and real-time topological reconfiguration.

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **PowerModelsRestoration.jl** | [`lanl-ansi/PowerModelsRestoration.jl`](https://github.com/lanl-ansi/PowerModelsRestoration.jl) | LANL Maximum Load Delivery (MLD) and $N-k$ contingency power system restoration |
| **PowerModelsONM.jl** | [`lanl-ansi/PowerModelsONM.jl`](https://github.com/lanl-ansi/PowerModelsONM.jl) | LANL optimal operations and restoration of Networked Microgrids |
| **Grid2Op** | [`grid2op/grid2op`](https://github.com/grid2op/grid2op) | RTE L2RPN real-time power grid contingency and sequential topology control testbed |
| **REopt.jl** | [`NatLabRockies/REopt.jl`](https://github.com/NatLabRockies/REopt.jl) | Julia optimization core of NREL REopt for outage resilience microgrid sizing |
| **pymgrid** | [`Total-RD/pymgrid`](https://github.com/Total-RD/pymgrid) | Modular microgrid simulation and islanding control library |

## Running the Grid Restoration & Resilience Suite

```bash
python3 modules/24-grid-restoration-resilience/energy_resilience_mld_restoration.py
python3 modules/24-grid-restoration-resilience/energy_resilience_mld_restoration.py --json
```
