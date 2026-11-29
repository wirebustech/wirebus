# Energy Resilience & Outage Planning Module

This module aggregates open-source tools and workflows for **multi-vector energy infrastructure resilience**, stochastic outage planning, extreme-weather stress testing, critical-load islanding survivability, and microgrid recovery.

## Included Open Source Projects

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **RESILIENT Project** | [`resilient-project/resilient-project.github.io`](https://github.com/resilient-project/resilient-project.github.io) | Multi-vector energy infrastructure planning under uncertainty (TU Berlin / CETPartnership); extends PyPSA-Eur with two-stage stochastic optimization & CVaR for industry, e-fuels, and grid transitions |
| **PyPSA-Eur RESILIENT** | [`resilient-project`](https://github.com/resilient-project) | Resilient European & regional decarbonization case studies (grid expansion delays, fuel shocks, Dunkelflaute / extreme weather) |
| **NREL REopt API** | [`NatLabRockies/REopt_API`](https://github.com/NatLabRockies/REopt_API) | Techno-economic microgrid sizing & critical-load outage survivability optimization |
| **Sandia PyMDT (MDT)** | [`sandialabs/pymdt`](https://github.com/sandialabs/pymdt) | Microgrid Design Toolkit for multi-objective reliability, cost, and resilience trade-off search |
| **PNNL MCOR** | [`pnnl/MCOR`](https://github.com/pnnl/MCOR) | Microgrid Component Optimization for Resiliency during sustained grid blackouts |
| **NRECA MicrogridUP** | [`nreca-bts/microgridup`](https://github.com/nreca-bts/microgridup) | Distribution microgrid siting and multi-day islanding resilience planner |
| **Eclipse VOLTTRON** | [`eclipse-volttron`](https://github.com/eclipse-volttron) | Distributed agent-based control & resilient edge orchestration for DERs and buildings |

## Key Resilience Metrics Covered

- **EENS (Expected Energy Not Served)**: Probability-weighted unserved critical demand (MWh) across stochastic outage and weather scenarios
- **VoLL (Value of Lost Load)**: Economic impact of unserved energy ($/MWh)
- **$\text{CVaR}_{\alpha}$ (Conditional Value-at-Risk)**: Tail-risk expected cost across the worst $(1-\alpha)$ extreme disruption scenarios (RESILIENT two-stage stochastic framework)
- **Outage Survivability ($P_{\text{surv}}$)**: Probability of sustaining critical loads across 24h, 72h, and 168h islanding events
- **$N-1$ Reserve Margin**: Post-contingency firm capacity adequacy after losing the largest single generation or tie-line asset

## Running the Energy Resilience Suite

```bash
python3 modules/15-energy-resilience/energy_resilience_suite.py
```
