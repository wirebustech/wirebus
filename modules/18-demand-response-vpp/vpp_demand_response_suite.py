#!/usr/bin/env python3
"""
WireBus Demand Response, Virtual Power Plant (VPP) & Transactive Energy Suite (Module 18)
Covering: FlexMeasures (LF Energy), OpenLEADR / OpenADR, OpenFMB, Eclipse VOLTTRON,
GridWorks, and BEMServer.
"""

import argparse
import json
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class FlexibleAsset:
    name: str
    asset_type: str
    max_curtail_kw: float
    max_duration_h: float
    response_sec: float
    dispatch_cost_per_kwh: float


def run_vpp_demand_response_suite(json_out: bool = False) -> Dict[str, Any]:
    fleet: List[FlexibleAsset] = [
        FlexibleAsset("Commercial BESS Fleet (12 sites)", "BESS", 650.0, 4.0, 0.4, 0.06),
        FlexibleAsset("Managed EV Depot Chargers (OCPP)", "EVSE", 320.0, 3.0, 2.0, 0.04),
        FlexibleAsset("Campus HVAC Thermal Pre-Cooling", "HVAC", 240.0, 2.5, 30.0, 0.02),
        FlexibleAsset("Cold-Storage Warehouse Compressors", "Industrial", 400.0, 2.0, 15.0, 0.05),
    ]

    event_hours = 3.0
    target_shed_kw = 1_100.0
    wholesale_peak_price = 0.48

    ordered = sorted(fleet, key=lambda a: a.dispatch_cost_per_kwh)
    remaining_kw = target_shed_kw
    total_shed_kw = 0.0
    total_energy_kwh = 0.0
    total_dispatch_cost = 0.0
    fast_ffr_kw = 0.0
    dispatches: List[Dict[str, Any]] = []

    for asset in ordered:
        if asset.response_sec <= 2.0:
            fast_ffr_kw += asset.max_curtail_kw
        if remaining_kw <= 0:
            continue
        dispatched_kw = min(asset.max_curtail_kw, remaining_kw)
        active_h = min(event_hours, asset.max_duration_h)
        energy_kwh = dispatched_kw * active_h
        cost_usd = energy_kwh * asset.dispatch_cost_per_kwh

        total_shed_kw += dispatched_kw
        total_energy_kwh += energy_kwh
        total_dispatch_cost += cost_usd
        remaining_kw -= dispatched_kw
        dispatches.append({
            "asset": asset.name,
            "dispatched_kw": round(dispatched_kw, 1),
            "duration_h": active_h,
            "energy_kwh": round(energy_kwh, 1),
            "cost_usd": round(cost_usd, 2),
        })

    gross_revenue = total_energy_kwh * wholesale_peak_price
    net_vpp_margin = gross_revenue - total_dispatch_cost
    compliance_pct = min(100.0, (total_shed_kw / target_shed_kw) * 100.0)

    payload: Dict[str, Any] = {
        "target_shed_kw": target_shed_kw,
        "aggregate_shed_kw": round(total_shed_kw, 1),
        "compliance_pct": round(compliance_pct, 1),
        "total_energy_kwh": round(total_energy_kwh, 1),
        "fast_ffr_qualified_kw": round(fast_ffr_kw, 1),
        "gross_revenue_usd": round(gross_revenue, 2),
        "dispatch_cost_usd": round(total_dispatch_cost, 2),
        "net_vpp_margin_usd": round(net_vpp_margin, 2),
        "dispatches": dispatches,
    }
    if json_out:
        print(json.dumps(payload, indent=2))
        return payload

    print("🔀 [WireBus VPP & Demand Response Module] Initializing FlexMeasures & OpenADR Dispatch Engine...")
    print("Tools: FlexMeasures | OpenLEADR (OpenADR) | OpenFMB | Eclipse VOLTTRON | GridWorks | BEMServer")
    print(f"\n📡 [OpenADR 3.0 Peak Event Signal]: Target Reduction = {target_shed_kw:,.0f} kW for {event_hours:.1f} h (LMP ${wholesale_peak_price:.2f}/kWh)")
    for d in dispatches:
        print(
            f"   ├─ {d['asset']:<36} | Dispatched: {d['dispatched_kw']:6.1f} kW x {d['duration_h']:.1f}h "
            f"= {d['energy_kwh']:7.1f} kWh | Cost: ${d['cost_usd']:6.2f}"
        )
    print("\n📊 [FlexMeasures VPP Settlement Summary]:")
    print(f"   ├─ Aggregate Peak Reduction:   {total_shed_kw:,.1f} kW ({compliance_pct:.1f}% target compliance ✅)")
    print(f"   ├─ Total Shifted / Shed Energy:{total_energy_kwh:,.1f} kWh")
    print(f"   ├─ Fast Frequency Response (<2s): {fast_ffr_kw:,.1f} kW qualified capacity")
    print(f"   └─ Event Net VPP Margin:       ${net_vpp_margin:,.2f} (Gross ${gross_revenue:,.2f} - Cost ${total_dispatch_cost:,.2f})")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="WireBus VPP & OpenADR Demand Response Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_vpp_demand_response_suite(json_out=args.json)


if __name__ == "__main__":
    main()
