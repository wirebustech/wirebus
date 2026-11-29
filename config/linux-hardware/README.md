# WireBus Linux Field Hardware & Modern Communications Profiles

These Linux system configuration profiles provide deterministic device symlinks, kernel protocol auto-loading, SocketCAN BMS initialization, and Zero-Trust WireGuard VPN templates on WireBus workstations and edge microgrid controllers:

- `99-wirebus-energy-devices.rules` — `udev` rules mapping Victron VE.Direct (`/dev/wirebus-vedirect`), RS-485 Modbus RTU (`/dev/wirebus-rs485`), DSMR P1 Smart Meters (`/dev/wirebus-p1meter`), ESP32 CT UARTs (`/dev/wirebus-uart`), Thread/Matter OpenThread RCP (`/dev/wirebus-thread-rcp`), Zigbee 3.0 SkyConnect (`/dev/wirebus-thread-zigbee`), USB-to-CAN adapters (`gs_usb`, PCAN), RTL-SDR utility meter receivers, and USBTMC power analyzers (`0660`).
- `wirebus-protocols.conf` — `/etc/modules-load.d/` list loading SocketCAN/CAN-FD, USB-serial, WireGuard, 6LoWPAN/IEEE 802.15.4, I2C, and SPI kernel modules at boot.
- `wirebus-can0.service` — `systemd` unit bringing up `can0` at 250 kbps (standard bitrate for Pylontech US2000C/US3000C/US5000 and BYD Battery-Box CANbus BMS stacks).
- `wirebus-wg0.conf.example` — Zero-Trust WireGuard OT/IT VPN client template (placeholder keys).

## Installation on a WireBus Linux Host

```bash
sudo cp config/linux-hardware/99-wirebus-energy-devices.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger

sudo cp config/linux-hardware/wirebus-protocols.conf /etc/modules-load.d/
sudo cp config/linux-hardware/wirebus-can0.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now wirebus-can0.service

# Inspect discovered buses and protocols:
python3 scripts/wirebus_connect.py ports
python3 scripts/wirebus_connect.py protocols
python3 scripts/wirebus_connect.py send 27 --protocol mqtt --endpoint mqtt://127.0.0.1:1883/wirebus/home
python3 scripts/wirebus_connect.py send driver:victron --protocol hart-ip --endpoint hart-ip://127.0.0.1:5094
```

## Quick Port & Connector Reference

| Physical Port | Linux Device / Interface | Typical Energy & OT Protocols |
| :--- | :--- | :--- |
| **RJ45 Ethernet / PoE / SFP** | `eth0`, `enp*` | MQTT/Mosquitto, Modbus TCP (502), HART-IP (5094), OPC UA (4840), IEC-104 (2404), DNP3, IEC 61850, PROFINET, OCPP, IEEE 2030.5, gRPC |
| **RS-485 (2W/4W & RJ45)** | `/dev/wirebus-rs485`, `/dev/ttyUSB*` | Modbus RTU, SunSpec, BACnet MS/TP, PROFIBUS, Inverter/BMS RJ45 ports |
| **RS-422 / RS-232** | `/dev/wirebus-rs422-*`, `/dev/ttyS0` | Full-duplex weather stations, UPS, legacy meters, IEC 62056 optical probes |
| **HART 4–20 mA FSK** | `/dev/wirebus-hart` | HART 5/6/7 process transmitters (hydro, thermal, hydrogen, pressure/flow) |
| **RJ11 / RJ12** | `/dev/wirebus-p1meter` | DSMR 5.0 P1 smart meters, M-Bus (EN 13757), DLMS/COSEM |
| **SocketCAN / CAN-FD** | `can0`, `vcan0` | Pylontech/BYD BMS (250/500 kbps), J1939, CANopen, EV chargers |
| **I2C / SPI / 1-Wire / GPIO** | `/dev/i2c-*`, `/dev/spidev*`, `/dev/gpiochip*` | INA226 power sensors, DS18B20 thermal probes, S0 kWh pulse counters |
| **BLE / Thread / Zigbee / LoRa / 5G** | `hci0`, `/dev/wirebus-thread-rcp`, `wwan0`, `wg0` | Matter 1.4, Zigbee 3.0, WirelessHART, LoRaWAN, Cellular + WireGuard VPN |
