# Homeowner Energy Monitoring, Billing & Net Metering

WireBus **Module 27** (`modules/27-home-energy-net-metering/`) empowers homeowners to monitor electricity consumption, circuit-level breaker loads, rooftop solar generation, home battery self-consumption, and utility billing under Flat, Tiered, TOU, 1:1 Net Metering (NEM 2.0), and Net Billing (NEM 3.0) plans.

## Supported Homeowner Open-Source Stack

- **Home Assistant Energy** (`home-assistant/core`) — Whole-home energy dashboard
- **IoTaWatt** (`boblemaire/IoTaWatt`) & **OpenEnergyMonitor / Emoncms** — CT clamp circuit monitoring
- **DSMR-Reader** (`dsmrreader/dsmr-reader`) & **ESPHome** — Bi-directional P1 smart-meter (`1.8.0` import / `2.8.0` export) reading
- **evcc** (`evcc-io/evcc`) & **EMHASS** (`davidusb-geek/emhass`) — Solar-surplus EV charging & home battery LP scheduling

## Running on Your Own Smart-Meter CSV Export

Export hourly consumption & solar generation as `timestamp,consumption_kwh,generation_kwh` and run:

```bash
python3 modules/27-home-energy-net-metering/home_energy_net_metering_suite.py \
  --input-csv examples/sample_home_smart_meter.csv \
  --battery-kwh 13.5
```

Or simulate a custom rooftop PV + battery system over 30 days:

```bash
python3 modules/27-home-energy-net-metering/home_energy_net_metering_suite.py \
  --pv-kw 10.0 --battery-kwh 13.5 --daily-kwh 32.0 --json
```
