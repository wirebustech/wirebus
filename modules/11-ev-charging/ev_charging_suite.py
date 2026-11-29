#!/usr/bin/env python3
"""
WireBus EV Charging Infrastructure & Protocol Suite (Module 11)
Covering: EVerest Core and OpenEVSE (OCPP 1.6J / 2.0.1 / ISO 15118)

Schedules a 12-vehicle EV depot fleet under a hard site transformer power limit using
Earliest-Deadline-First (EDF) smart charging allocation and verifies departure SOC targets.
"""

import argparse
import json
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class EvSession:
    ev_id: str
    arrival_h: int
    depart_h: int
    energy_needed_kwh: float
    max_charger_kw: float
    delivered_kwh: float = 0.0


def simulate_ocpp_smart_charging(transformer_limit_kw: float = 95.0) -> Dict[str, object]:
    """Runs hourly EDF smart charging across 12 EV sessions constrained by transformer capacity."""
    fleet: List[EvSession] = [
        EvSession(f"EV-{i+1:02d}", arrival_h=17 + (i % 4), depart_h=24 + 5 + (i % 4), energy_needed_kwh=32.0 + (i % 5) * 8.0, max_charger_kw=11.0 if i % 2 == 0 else 22.0)
        for i in range(12)
    ]

    unmanaged_peak_kw = 0.0
    managed_peak_kw = 0.0
    # Evaluate unmanaged peak if every plugged-in EV drew full charger power simultaneously
    for h in range(17, 33):
        unmanaged = sum(ev.max_charger_kw for ev in fleet if ev.arrival_h <= h < ev.depart_h and ev.energy_needed_kwh > 0)
        unmanaged_peak_kw = max(unmanaged_peak_kw, unmanaged)

    # Managed OCPP 2.0.1 EDF smart charging schedule
    for h in range(17, 33):
        active = [ev for ev in fleet if ev.arrival_h <= h < ev.depart_h and ev.delivered_kwh < ev.energy_needed_kwh - 1e-6]
        active.sort(key=lambda ev: (ev.depart_h, -(ev.energy_needed_kwh - ev.delivered_kwh)))
        avail_kw = transformer_limit_kw
        used_kw = 0.0
        for ev in active:
            if avail_kw <= 1e-6:
                break
            rem = ev.energy_needed_kwh - ev.delivered_kwh
            alloc = min(ev.max_charger_kw, rem, avail_kw)
            ev.delivered_kwh += alloc
            avail_kw -= alloc
            used_kw += alloc
        managed_peak_kw = max(managed_peak_kw, used_kw)

    total_req = sum(ev.energy_needed_kwh for ev in fleet)
    total_deliv = sum(ev.delivered_kwh for ev in fleet)
    fully_charged = sum(1 for ev in fleet if ev.delivered_kwh >= ev.energy_needed_kwh - 0.05)

    return {
        "protocol": "OCPP 2.0.1 / ISO 15118 Smart Charging",
        "vehicles": len(fleet),
        "transformer_limit_kw": transformer_limit_kw,
        "unmanaged_peak_kw": round(unmanaged_peak_kw, 1),
        "managed_peak_kw": round(managed_peak_kw, 1),
        "peak_shaving_pct": round(((unmanaged_peak_kw - managed_peak_kw) / unmanaged_peak_kw) * 100.0, 1) if unmanaged_peak_kw > 0 else 0.0,
        "total_energy_requested_kwh": round(total_req, 1),
        "total_energy_delivered_kwh": round(total_deliv, 1),
        "vehicles_meeting_target": fully_charged,
    }


def run_ev_charging_suite(limit_kw: float = 95.0, json_out: bool = False):
    res = simulate_ocpp_smart_charging(transformer_limit_kw=limit_kw)
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("🔌 [WireBus EV Charging Module] OCPP 2.0.1 Depot Smart-Charging Scheduler")
    print("Tools: EVerest Core | OpenEVSE (OCPP 1.6J / 2.0.1 / ISO 15118)")
    print(f"   ├─ Fleet & Limit:    {res['vehicles']} EVs | Depot Transformer Cap = {res['transformer_limit_kw']:.1f} kW")
    print(f"   ├─ Peak Demand:      Unmanaged={res['unmanaged_peak_kw']:.1f} kW -> OCPP Managed={res['managed_peak_kw']:.1f} kW (-{res['peak_shaving_pct']:.1f}%)")
    print(f"   └─ Fulfillment:      {res['total_energy_delivered_kwh']:.1f}/{res['total_energy_requested_kwh']:.1f} kWh delivered | {res['vehicles_meeting_target']}/{res['vehicles']} EVs at 100% departure target ✅")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus OCPP EV Fleet Smart Charging Suite")
    parser.add_argument("--limit-kw", type=float, default=95.0, help="Site transformer limit in kW")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_ev_charging_suite(limit_kw=max(11.0, args.limit_kw), json_out=args.json)


if __name__ == "__main__":
    main()
