# Demand Response, Virtual Power Plants (VPP) & Transactive Energy Module

This module integrates open-source platforms for real-time distributed energy resource (DER) orchestration, Automated Demand Response (OpenADR 2.0b / 3.0), Virtual Power Plant aggregation, and price-responsive flexibility scheduling.

## Included Open Source Projects

| Tool / Platform | Upstream Repository | Description |
|---|---|---|
| **FlexMeasures (LF Energy)** | [`FlexMeasures/flexmeasures`](https://github.com/FlexMeasures/flexmeasures) | Enterprise open-source energy flexibility forecasting, scheduling, and VPP dispatch optimization platform |
| **OpenLEADR / OpenADR** | [`OpenLEADR/openleadr-python`](https://github.com/OpenLEADR/openleadr-python) | Open-source Virtual Top Node (VTN) & Virtual End Node (VEN) implementation for Automated Demand Response |
| **OpenFMB (LF Energy)** | [`openfmb`](https://github.com/openfmb) | Field message bus interoperability standard (MQTT/NATS/DDS + IEC profiles) for distributed microgrid edge control |
| **Eclipse VOLTTRON** | [`VOLTTRON/volttron`](https://github.com/VOLTTRON/volttron) | Distributed sensing, building HVAC transactive control, and DER agent execution platform |
| **GridWorks** | [`thegridelectric/gridworks`](https://github.com/thegridelectric/gridworks) | Actor-based transactive energy and grid-interactive thermal storage framework |
| **BEMServer** | [`BEMServer/bemserver-core`](https://github.com/BEMServer/bemserver-core) | Open-source building energy management and demand flexibility telemetry backend |

## Capabilities Covered

- **Multi-Asset VPP Fleet Aggregation**: BESS fleets, smart EV chargers (OCPP), commercial HVAC pre-cooling, and industrial interruptible loads
- **OpenADR 3.0 Event Dispatch**: Automated peak-shaving & dynamic RTP/TOU tariff arbitrage scheduling
- **Ancillary Service Valuation**: Spinning reserve & fast frequency response (FFR) revenue estimation

## Running the VPP & Demand Response Suite

```bash
python3 modules/18-demand-response-vpp/vpp_demand_response_suite.py
```
