# SCADA, Telemetry Stack & Field Hardware Setup

## 1. Hardened Telemetry Container Stack (`config/docker-compose.yml`)

WireBus includes a turnkey local-first telemetry stack:
- **Eclipse Mosquitto** (`127.0.0.1:1883`) — MQTT broker for IoT/P1/inverter telemetry
- **InfluxDB 2.7** (`127.0.0.1:8086`) — Time-series storage
- **Grafana 11.2** (`127.0.0.1:3000`) — Pre-provisioned Flux datasource & WireBus Energy Overview dashboard
- **Home Assistant** (`127.0.0.1:8123`) — Residential & microgrid automation
- **Optional Modern Comms Profile (`--profile comms`):** **NATS JetStream** (`127.0.0.1:4222`), **Node-RED 4.0** (`127.0.0.1:1880`), and **OpenTelemetry Collector** (`127.0.0.1:4317/4318`)

### Launch Instructions
```bash
cp config/.env.example config/.env
# Edit config/.env with strong random passwords/tokens (never commit .env!)
docker compose -f config/docker-compose.yml --env-file config/.env up -d
# Or include NATS, Node-RED, and OpenTelemetry Collector:
docker compose -f config/docker-compose.yml --env-file config/.env --profile comms up -d
```

## 2. Linux Field Hardware, Wireless & Protocol Discovery (`config/linux-hardware/`)

Install deterministic `udev` symlinks (VE.Direct, RS-485, DSMR P1, Thread/Matter RCP, Zigbee 3.0, SocketCAN/CAN-FD, RTL-SDR, USBTMC), kernel modules (`wirebus-protocols.conf`), and 250 kbps SocketCAN (`can0`):

```bash
sudo cp config/linux-hardware/99-wirebus-energy-devices.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger

sudo cp config/linux-hardware/wirebus-protocols.conf /etc/modules-load.d/
sudo cp config/linux-hardware/wirebus-can0.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now wirebus-can0.service

# Discover live interfaces and run protocol bridge diagnostics:
python3 scripts/wirebus_connect.py discover
python3 scripts/wirebus_connect.py bridge-demo
python3 scripts/wirebus_connect.py frameworks
```

## 3. SCADA Audit

```bash
make scada-check
```
