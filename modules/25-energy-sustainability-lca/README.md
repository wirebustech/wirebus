# Energy Sustainability, Matrix LCA & Carbon-Aware Grid Module

This module brings together cradle-to-grave Life Cycle Assessment (LCA) matrix modeling, prospective IAM-coupled sustainability scenarios, and real-time carbon-aware grid scheduling.

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **Brightway2** | [`brightway-lca/brightway2`](https://github.com/brightway-lca/brightway2) | Open-source Python Life Cycle Assessment matrix framework ($\mathbf{A}\mathbf{s}=\mathbf{f}, \mathbf{g}=\mathbf{B}\mathbf{s}$) |
| **premise** | [`polca/premise`](https://github.com/polca/premise) | Prospective LCA coupling Integrated Assessment Models (REMIND/IMAGE) with ecoinvent |
| **Electricity Maps** | [`electricitymaps/electricitymaps-contrib`](https://github.com/electricitymaps/electricitymaps-contrib) | Global real-time grid carbon intensity parsers and cross-border power flow emissions |
| **OpenLCA** | [`GreenDelta/openlca`](https://github.com/GreenDelta/openlca) | Open-source sustainability and environmental impact assessment software |

## Running the Energy Sustainability & Matrix LCA Suite

```bash
python3 modules/25-energy-sustainability-lca/energy_sustainability_lca_carbon.py
python3 modules/25-energy-sustainability-lca/energy_sustainability_lca_carbon.py --json
```
