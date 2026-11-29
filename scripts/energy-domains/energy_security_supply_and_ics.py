#!/usr/bin/env python3
"""
WireBus Domain Script — Energy Security (Supply Diversity Indices & ICS/SCADA Threat Mapping)
GitHub Upstream Ecosystem:
  - cisagov/icsnpp-dnp3                             (CISA Zeek DNP3 SCADA protocol parser)
  - DINA-community/icsnpp-iec60870-5-104            (Spicy/Zeek IEC-104 grid telecontrol parser)
  - hm-seclab/MITRE-ATTCK-ICS-IEEE-9-Bus-Mapping    (Power grid attacks mapped to MITRE ATT&CK ICS)
  - heinrihs-s/IEC-60870-5-104-Threat-Scenario-Generator (IEC-104 IDS threat evaluation)
  - frangelbarrera/industrial-scanner               (Passive ICS/OT protocol asset discovery)

Evaluates both dimensions of Energy Security:
  1. Geopolitical / Fuel Supply Security: Herfindahl-Hirschman Index (HHI), Shannon-Wiener
     Diversity Index (H'), Net Import Dependency, and IEA 90-day Strategic Reserve coverage.
  2. Cyber-Physical Grid Security: Inspects IEC 60870-5-104 & DNP3 telecontrol frames and
     maps anomalies to MITRE ATT&CK for ICS technique IDs.
"""

import argparse
import json
import math
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class TelecontrolEvent:
    protocol: str
    src_ip: str
    substation: str
    command: str
    cause_of_tx: str
    packets_per_sec: int


def evaluate_supply_security() -> Dict[str, object]:
    """Computes HHI concentration, Shannon-Wiener diversity, import dependency, and reserve days."""
    # Regional primary energy supply shares (fractions summing to 1.0)
    energy_mix = {
        "Domestic_Solar_Wind": 0.34,
        "Domestic_Hydro_Geo": 0.14,
        "Domestic_Nuclear": 0.12,
        "Imported_LNG_SupplierA": 0.18,
        "Imported_PipelineGas_SupplierB": 0.10,
        "Imported_Petroleum_SupplierC": 0.12,
    }
    imported_keys = {"Imported_LNG_SupplierA", "Imported_PipelineGas_SupplierB", "Imported_Petroleum_SupplierC"}

    # HHI on 0..10,000 scale (<1500 unconcentrated, 1500..2500 moderate, >2500 high concentration)
    hhi = sum((share * 100.0) ** 2 for share in energy_mix.values())
    # Shannon-Wiener Diversity Index H' = -sum(p * ln(p)), normalized to [0, 1] via ln(N)
    shannon_h = -sum(p * math.log(p) for p in energy_mix.values() if p > 0)
    shannon_norm = shannon_h / math.log(len(energy_mix))
    import_dep_pct = sum(energy_mix[k] for k in imported_keys) * 100.0

    # IEA 90-day strategic stock check
    strategic_reserve_days = 104
    iea_compliant = strategic_reserve_days >= 90

    risk_tier = "LOW" if hhi < 1500 and import_dep_pct <= 40.0 and iea_compliant else ("MODERATE" if hhi < 2500 else "HIGH")
    return {
        "hhi_concentration": round(hhi, 1),
        "shannon_diversity_index": round(shannon_h, 3),
        "shannon_evenness_0_to_1": round(shannon_norm, 3),
        "net_import_dependency_pct": round(import_dep_pct, 1),
        "strategic_reserve_days": strategic_reserve_days,
        "iea_90_day_compliant": iea_compliant,
        "supply_security_rating": risk_tier,
    }


def analyze_ics_telecontrol() -> Dict[str, object]:
    """Maps IEC-104 & DNP3 substation telecontrol anomalies to MITRE ATT&CK for ICS techniques."""
    authorized_scada = {"10.20.1.5", "10.20.1.6"}
    events: List[TelecontrolEvent] = [
        TelecontrolEvent("IEC-104", "10.20.1.5", "Substation-North-138kV", "C_IC_NA_1 (General Interrogation)", "ACT", 2),
        TelecontrolEvent("IEC-104", "172.16.88.42", "Substation-North-138kV", "C_DC_NA_1 (Double Breaker Open)", "ACT", 1),
        TelecontrolEvent("DNP3", "10.20.1.6", "Substation-East-69kV", "FC05 Direct Operate (Tap Changer)", "UNSOLICITED", 1),
        TelecontrolEvent("IEC-104", "172.16.88.42", "Substation-East-69kV", "U-Frame TESTFR Flood", "SPONT", 950),
    ]

    detections = []
    for ev in events:
        if ev.packets_per_sec > 200:
            detections.append({
                "protocol": ev.protocol,
                "src_ip": ev.src_ip,
                "target": ev.substation,
                "mitre_ics_id": "T0814",
                "mitre_technique": "Denial of Service (Telecontrol Flood)",
                "severity": "CRITICAL",
            })
        elif ev.src_ip not in authorized_scada and ("Breaker" in ev.command or "Direct Operate" in ev.command):
            detections.append({
                "protocol": ev.protocol,
                "src_ip": ev.src_ip,
                "target": ev.substation,
                "mitre_ics_id": "T0855",
                "mitre_technique": "Unauthorized Command Message (Breaker Trip)",
                "severity": "CRITICAL",
            })
        elif ev.protocol == "DNP3" and ev.cause_of_tx == "UNSOLICITED" and "Direct Operate" in ev.command:
            detections.append({
                "protocol": ev.protocol,
                "src_ip": ev.src_ip,
                "target": ev.substation,
                "mitre_ics_id": "T0836",
                "mitre_technique": "Modify Parameter (Bypassed Select-Before-Operate)",
                "severity": "HIGH",
            })

    return {
        "events_inspected": len(events),
        "detections_count": len(detections),
        "detections": detections,
    }


def main():
    parser = argparse.ArgumentParser(description="WireBus Energy Security — Supply Diversity & ICS MITRE ATT&CK Analyzer")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()

    supply = evaluate_supply_security()
    ics = analyze_ics_telecontrol()
    payload = {"supply_security": supply, "ics_threat_detection": ics}

    if args.json:
        print(json.dumps(payload, indent=2))
        return

    print("🔐 [WireBus Energy Security] Fuel Supply Diversity Indices & IEC-104 / DNP3 MITRE ATT&CK ICS Audit")
    print("GitHub Ecosystem: cisagov/icsnpp-dnp3 | DINA-community/icsnpp-iec60870-5-104 | MITRE ATT&CK ICS")
    print("\n🌐 [Geopolitical & Fuel Supply Security Posture]:")
    print(f"   ├─ Herfindahl-Hirschman Index (HHI): {supply['hhi_concentration']:.1f} (<2,500 moderate/diversified)")
    print(f"   ├─ Shannon-Wiener Diversity (H'):    {supply['shannon_diversity_index']:.3f} (Evenness {supply['shannon_evenness_0_to_1']:.2f}/1.00)")
    print(f"   ├─ Net Import Dependency:            {supply['net_import_dependency_pct']:.1f}% | Strategic Reserves: {supply['strategic_reserve_days']} days (IEA 90d: {'PASS ✅' if supply['iea_90_day_compliant'] else 'FAIL ❌'})")
    print(f"   └─ Overall Supply Risk Rating:       {supply['supply_security_rating']}")

    print(f"\n🚨 [Cyber-Physical Grid ICS Detection ({ics['events_inspected']} IEC-104/DNP3 frames analyzed)]:")
    for d in ics["detections"]:
        print(f"   ├─ [{d['severity']}] {d['protocol']} {d['src_ip']} -> {d['target']} | MITRE ICS {d['mitre_ics_id']}: {d['mitre_technique']}")
    print(f"   └─ Summary: {ics['events_inspected'] - ics['detections_count']} normal | {ics['detections_count']} MITRE ATT&CK ICS alerts raised ✅")


if __name__ == "__main__":
    main()
