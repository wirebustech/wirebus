# OT/ICS Grid Cybersecurity, IEC 61850 & Protection Module

This module equips WireBus workstations with open-source operational technology (OT) security monitors, industrial protocol parsers (Modbus TCP, DNP3, IEC 61850), IEEE 1547-2018 DER ride-through protection verification, and IEC 62443 zone/conduit auditing.

## Included Open Source Tools

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **Zeek Network Security Monitor** | [`zeek/zeek`](https://github.com/zeek/zeek) | Passive OT/IT network traffic analysis framework for substation and microgrid telemetry monitoring |
| **CISA ICSNPP-Modbus** | [`cisagov/icsnpp-modbus`](https://github.com/cisagov/icsnpp-modbus) | Zeek Modbus TCP protocol parser for detecting unauthorized register writes and function-code anomalies |
| **CISA ICSNPP-DNP3** | [`cisagov/icsnpp-dnp3`](https://github.com/cisagov/icsnpp-dnp3) | Zeek DNP3 SCADA protocol analyzer for substation RTU/IED command inspection |
| **libiec61850** | [`mz-automation/libiec61850`](https://github.com/mz-automation/libiec61850) | Open-source IEC 61850 (MMS, GOOSE, Sampled Values) substation automation server/client library |
| **OpenPLC Runtime** | [`thiagoralves/OpenPLC_v3`](https://github.com/thiagoralves/OpenPLC_v3) | Open-source IEC 61131-3 programmable logic controller runtime for SCADA & microgrid testbeds |
| **INL Malcolm** | [`idaholab/Malcolm`](https://github.com/idaholab/Malcolm) | Idaho National Laboratory open-source ICS/OT network traffic visualization & threat-hunting suite |
| **NSA GRASSMARLIN** | [`nsacyber/GRASSMARLIN`](https://github.com/nsacyber/GRASSMARLIN) | Passive IP-level ICS/SCADA asset discovery and topological network mapping |

## Capabilities Covered

- **Modbus TCP / DNP3 Policy Verification**: Allow-list auditing of function codes (FC03/FC04 read-only vs FC06/FC16 write commands) and safe setpoint range bounds
- **IEEE 1547-2018 DER Ride-Through Compliance**: Automated verification of over/under-frequency and over/under-voltage relay trip thresholds
- **IEC 62443 Security Posture Scoring**: Zone/conduit segmentation, TLS/mTLS enforcement, and credential hygiene checks

## Running the Grid Cybersecurity & OT Protection Suite

```bash
python3 modules/20-grid-cybersecurity-ot-ops/grid_cybersecurity_suite.py
```
