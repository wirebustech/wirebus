# Module 31: Modern Protocols, Device & Framework Connectivity Hub

Unifies WireBus communication with modern energy hardware, utility grid controls, industrial OT brokers, cloud event streams, robotics middleware, and AI agent frameworks.

## Supported Communication Layers

| Layer | Protocols & Standards | Use Cases |
| :--- | :--- | :--- |
| **Smart Home & HEM** | Matter 1.3/1.4 (`0x0090`–`0x0099`), Thread/6LoWPAN, Zigbee 3.0, BLE GATT | Heat pumps, smart panels, home batteries, EVSEs, Home Assistant |
| **Utility DER & VPP** | IEEE 2030.5 (SEP 2.0 / CA Rule 21, LFDI/SFDI), OpenADR 3.0 REST/JSON | Utility export limits, dynamic tariffs, automated VPP dispatch |
| **EV & Bidirectional V2G** | OCPP 2.0.1 / 2.1 WebSocket JSON-RPC, ISO 15118-20 (Plug & Charge / BPT) | Commercial chargers, fleet depots, vehicle-to-grid discharge |
| **Substation & Industrial OT** | DNP3 (IEEE 1815 + CRC-16), IEC 61850 (MMS/GOOSE), OPC UA, MQTT v5.0 Sparkplug B, BACnet/SC | Microgrid relays, PLCs, Ignition SCADA, BMS/HVAC gateways |
| **Wireless Field IoT & Buses** | LoRaWAN (CayenneLPP), SocketCAN / CAN-FD, RS-485 Modbus RTU, DSMR P1, VE.Direct, USBTMC | Remote weather stations, LiFePO4 BMS packs, lab power analyzers |
| **Modern Software & AI Frameworks** | gRPC / Protobuf v3, CloudEvents v1.0, OpenTelemetry (OTLP), Apache Kafka, NATS JetStream, ROS 2 / Zenoh, **MCP (Model Context Protocol)** | Cloud pipelines, observability, autonomous robotics, AI agents |

## Quick Usage

```bash
python3 modules/31-modern-protocols-connectivity/modern_connectivity_suite.py
python3 modules/31-modern-protocols-connectivity/modern_connectivity_suite.py --json
python3 scripts/wirebus_connect.py discover
python3 scripts/wirebus_connect.py bridge-demo
```
