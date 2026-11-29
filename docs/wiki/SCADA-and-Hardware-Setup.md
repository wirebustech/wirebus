# SCADA, Telemetry Stack & Field Hardware Setup

## 1. Hardened Telemetry Container Stack (`config/docker-compose.yml`)

WireBus includes a turnkey local-first telemetry stack:
- **Eclipse Mosquitto** (`127.0.0.1:1883`) — MQTT broker for IoT/P1/inverter telemetry
- **InfluxDB 2.7** (`127.0.0.1:8086`) — Time-series storage
- **Grafana 11.2** (`127.0.0.1:3000`) — Pre-provisioned Flux datasource & WireBus Energy Overview dashboard
- **Home Assistant** (`127.0.0.1:8123`) — Residential & microgrid automation

### Launch Instructions
```bash
cp config/.env.example config/.env
# Edit config/.env with strong random passwords/tokens (never commit .env!)
docker compose -f config/docker-compose.yml --env-file config/.env up -d
```

## 2. Linux Field Hardware Profiles (`config/linux-hardware/`)

Install deterministic `udev` symlinks (`/dev/wirebus-vedirect`, `/dev/wirebus-rs485`, `/dev/wirebus-p1meter`) and 250 kbps SocketCAN (`can0`) for Pylontech/BYD BMS stacks:

```bash
sudo cp config/linux-hardware/99-wirebus-energy-devices.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger

sudo cp config/linux-hardware/wirebus-can0.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now wirebus-can0.service
```

## 3. SCADA Audit

```bash
make scada-check
```
