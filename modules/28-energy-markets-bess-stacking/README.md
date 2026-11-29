# Wholesale Power Markets, LMP & BESS Revenue Stacking Module

This module models wholesale electricity market participation and multi-service battery energy storage (BESS) value stacking across Day-Ahead / Real-Time Locational Marginal Pricing (LMP) arbitrage, frequency regulation ancillary services, and peak capacity payments.

## Included Open Source GitHub Repositories

| Tool / Framework | Upstream Repository | Description |
|---|---|---|
| **EPRI DER-VET / StorageVET** | [`epri-dev/DER-VET`](https://github.com/epri-dev/DER-VET) | Open-source DER & energy storage valuation and multi-service revenue-stacking optimizer |
| **GridStatus** | [`gridstatus/gridstatus`](https://github.com/gridstatus/gridstatus) | Unified Python API for live ISO/RTO LMPs, fuel mix, and load across CAISO, ERCOT, PJM, NYISO, MISO, SPP, ISONE |
| **Sienna PowerSimulations.jl** | [`NREL-Sienna/PowerSimulations.jl`](https://github.com/NREL-Sienna/PowerSimulations.jl) | Production cost modeling, security-constrained economic dispatch (SCED), and market clearing |
| **PyPSA** | [`PyPSA/PyPSA`](https://github.com/PyPSA/PyPSA) | Nodal LMP shadow-price extraction from linearized optimal power flow |

## Running the Energy Markets & BESS Stacking Suite

```bash
python3 modules/28-energy-markets-bess-stacking/energy_markets_suite.py
python3 modules/28-energy-markets-bess-stacking/energy_markets_suite.py --power-mw 20 --hours 4 --json
```
