# Energy Security — Supply Diversity & ICS Threat Mapping Module

This module addresses both geopolitical fuel supply security (concentration indices, diversity, import dependency, and IEA 90-day strategic reserves) and cyber-physical power grid telecontrol security (IEC 60870-5-104 & DNP3 detection mapped to MITRE ATT&CK for ICS).

## Included Open Source GitHub Repositories

| Tool / Project | Upstream Repository | Description |
|---|---|---|
| **CISA ICSNPP-DNP3** | [`cisagov/icsnpp-dnp3`](https://github.com/cisagov/icsnpp-dnp3) | CISA Zeek DNP3 SCADA protocol analyzer for substation control monitoring |
| **ICSNPP-IEC60870-5-104** | [`DINA-community/icsnpp-iec60870-5-104`](https://github.com/DINA-community/icsnpp-iec60870-5-104) | Spicy/Zeek IEC-104 grid telecontrol protocol parser |
| **MITRE ATT&CK ICS 9-Bus** | [`hm-seclab/MITRE-ATTCK-ICS-IEEE-9-Bus-Mapping`](https://github.com/hm-seclab/MITRE-ATTCK-ICS-IEEE-9-Bus-Mapping) | Mapping of power grid DNP3/IEC-104 attacks to MITRE ATT&CK for ICS |
| **IEC-104 Threat Generator** | [`heinrihs-s/IEC-60870-5-104-Threat-Scenario-Generator`](https://github.com/heinrihs-s/IEC-60870-5-104-Threat-Scenario-Generator) | Synthetic IEC-104 threat scenario generator for SCADA IDS evaluation |
| **Industrial Scanner** | [`frangelbarrera/industrial-scanner`](https://github.com/frangelbarrera/industrial-scanner) | Passive ICS/OT asset discovery for Modbus, S7comm, and DNP3 |

## Running the Energy Security Suite

```bash
python3 modules/26-energy-security-supply-ics/energy_security_supply_and_ics.py
python3 modules/26-energy-security-supply-ics/energy_security_supply_and_ics.py --json
```
