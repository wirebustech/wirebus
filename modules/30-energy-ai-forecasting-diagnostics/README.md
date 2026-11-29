# Probabilistic Energy AI/ML Forecasting & Fault Diagnostics Module

This module provides probabilistic renewable & load forecasting (P10 / P50 / P90 quantile regression via Linear Programming, pinball loss, and empirical prediction-interval coverage) alongside automated inverter string-fault & clipping anomaly detection.

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **OpenClimateFix PVNet** | [`openclimatefix/PVNet`](https://github.com/openclimatefix/PVNet) | Multimodal probabilistic solar PV forecasting using satellite & NWP weather inputs |
| **Solar Forecast Arbiter** | [`SolarArbiter/solarforecastarbiter-core`](https://github.com/SolarArbiter/solarforecastarbiter-core) | Standardized probabilistic & deterministic solar/wind forecast verification metrics |
| **LF Energy OpenSTEF** | [`OpenSTEF/openstef`](https://github.com/OpenSTEF/openstef) | Automated ML short-term electricity load & renewable forecasting pipelines |
| **skforecast** | [`skforecast/skforecast`](https://github.com/skforecast/skforecast) | Time-series forecasting with conformal prediction intervals in Python |

## Running the Energy AI Forecasting & Diagnostics Suite

```bash
python3 modules/30-energy-ai-forecasting-diagnostics/energy_ai_forecasting_suite.py
python3 modules/30-energy-ai-forecasting-diagnostics/energy_ai_forecasting_suite.py --json
```
