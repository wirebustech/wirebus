# WireBus Linux Field Hardware Profiles

These Linux system configuration profiles provide deterministic device symlinks and hardened SocketCAN BMS initialization on WireBus workstations and edge microgrid controllers:

- `99-wirebus-energy-devices.rules` — `udev` rules mapping Victron VE.Direct (`/dev/wirebus-vedirect`), RS485 Modbus RTU (`/dev/wirebus-rs485`), DSMR P1 Smart Meters (`/dev/wirebus-p1meter`), and ESP32 CT clamp UARTs (`/dev/wirebus-uart`) with least-privilege `dialout` group (`0660`).
- `wirebus-can0.service` — `systemd` unit bringing up `can0` at 250 kbps (standard bitrate for Pylontech US2000C/US3000C/US5000 and BYD Battery-Box CANbus BMS stacks).

## Installation on a WireBus Linux Host

```bash
sudo cp config/linux-hardware/99-wirebus-energy-devices.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger

sudo cp config/linux-hardware/wirebus-can0.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now wirebus-can0.service
```
