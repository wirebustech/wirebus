# Homeowner Energy Monitoring, Billing & Net Metering Module

This module equips homeowners and residential solar/battery owners with open-source tools to monitor whole-home and circuit-level electricity consumption, track rooftop solar generation, decode bi-directional smart meters (P1/DSMR/CT clamps), and verify utility electricity bills under Flat, Tiered, Time-of-Use (TOU), 1:1 Net Energy Metering (NEM 2.0), and Net Billing / Feed-In Tariff (NEM 3.0) plans.

## Included Open Source GitHub Projects

| Category | Tool / Project | Upstream Repository | Description |
|---|---|---|---|
| **Home Energy Dashboard** | **Home Assistant Energy** | [`home-assistant/core`](https://github.com/home-assistant/core) | Local-first residential dashboard for grid import/export, solar PV, home battery, and circuit cost tracking |
| **CT Circuit Monitor** | **IoTaWatt** | [`boblemaire/IoTaWatt`](https://github.com/boblemaire/IoTaWatt) | Open-source 14-channel Wi-Fi current transformer (CT) whole-home and breaker-level power monitor |
| **Open Energy Monitor** | **Emoncms / OpenEnergyMonitor** | [`openenergymonitor/emoncms`](https://github.com/openenergymonitor/emoncms) | Local residential electricity, solar, and heat-pump monitoring platform (emonPi3 / emonTx6) |
| **Smart Meter Reader** | **DSMR-Reader** | [`dsmrreader/dsmr-reader`](https://github.com/dsmrreader/dsmr-reader) | Bi-directional P1 smart meter logger for import (`1.8.x`), solar export (`2.8.x`), and utility tariff billing |
| **Solar HEMS & EV** | **evcc** | [`evcc-io/evcc`](https://github.com/evcc-io/evcc) | Zero-cloud Home Energy Management System & solar-surplus EV charging controller |
| **Home LP Optimizer** | **EMHASS** | [`davidusb-geek/emhass`](https://github.com/davidusb-geek/emhass) | Predictive linear optimization for home PV, battery storage, TOU tariffs, and net metering |
| **Local Meter Firmware** | **ESPHome** | [`esphome/esphome`](https://github.com/esphome/esphome) | Open-source ESP32/ESP8266 firmware for P1 smart-meter readers and DIY CT clamp monitors |
| **Smart Plugs & Meters** | **Tasmota** | [`arendst/Tasmota`](https://github.com/arendst/Tasmota) | Local MQTT/HTTP energy monitoring firmware for Shelly EM, PZEM-004T, and smart plugs |

## Homeowner Capabilities Covered

- **Bi-Directional Smart Meter Tracking**: OBIS registers `1.8.0` (grid import kWh) & `2.8.0` (solar grid export kWh) across Off-Peak, Mid-Peak, and On-Peak TOU bands
- **Self-Consumption & Self-Sufficiency Metrics**: Tracks how much rooftop solar powers the home directly (and via battery) vs exporting to the grid
- **Utility Billing & Net Metering Engine**:
  - **Flat Rate** baseline vs **Tiered (Inclining Block)** tariff
  - **1:1 Retail Net Energy Metering (NEM 2.0)** with rollover credit bank
  - **TOU + Net Billing / Export Feed-In Tariff (NEM 3.0)** comparing solar-only vs solar + home battery

## Running the Homeowner Energy & Net Metering Suite

```bash
# Run with default 7.2 kW rooftop solar + 13.5 kWh home battery (30-day billing cycle)
python3 modules/27-home-energy-net-metering/home_energy_net_metering_suite.py

# Customize your home PV size, battery capacity, and daily load
python3 modules/27-home-energy-net-metering/home_energy_net_metering_suite.py --pv-kw 10.0 --battery-kwh 13.5 --daily-kwh 34.0

# Analyze a real homeowner smart-meter hourly CSV export (timestamp, consumption_kwh, generation_kwh)
python3 modules/27-home-energy-net-metering/home_energy_net_metering_suite.py --input-csv examples/sample_home_smart_meter.csv

# Export machine-readable JSON bill statement
python3 modules/27-home-energy-net-metering/home_energy_net_metering_suite.py --json
```
