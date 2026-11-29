#!/usr/bin/env python3
"""
WireBus Demand Response, Virtual Power Plant (VPP) & Transactive Energy Suite (Module 18)
Covering: FlexMeasures (LF Energy), OpenLEADR / OpenADR, OpenFMB, Eclipse VOLTTRON,
GridWorks, and BEMServer.
"""

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class FlexibleAsset:
    name: str
    asset_type: str
    max_curtail_kw: float
    max_duration_h: float
    response_sec: float
    dispatch_cost_per_kwh: float


def run_vpp_demand_response_suite():
    print("🔀 [WireBus VPP & Demand Response Module] Initializing FlexMeasures & OpenADR Dispatch Engine...")
    print("Tools: FlexMeasures | OpenLEADR (OpenADR) | OpenFMB | Eclipse VOLTTRON | GridWorks | BEMServer")

    fleet: List[FlexibleAsset] = [
        FlexibleAsset("Commercial BESS Fleet (12 sites)", "BESS", 650.0, 4.0, 0.4, 0.06),
        FlexibleAsset("Managed EV Depot Chargers (OCPP)", "EVSE", 320.0, 3.0, 2.0, 0.04),
        FlexibleAsset("Campus HVAC Thermal Pre-Cooling", "HVAC", 240.0, 2.5, 30.0, 0.02),
        FlexibleAsset("Cold-Storage Warehouse Compressors", "Industrial", 400.0, 2.0, 15.0, 0.05),
    ]

    # Simulated 4-hour evening peak OpenADR 3.0 event (17:00 - 21:00)
    event_hours = 3.0
    target_shed_kw = 1_100.0
    wholesale_peak_price = 0.48  # $/kWh locational marginal price during peak event

    # Merit-order dispatch of VPP resources by marginal activation cost
    ordered = sorted(fleet, key=lambda a: a.dispatch_cost_per_kwh)
    remaining_kw = target_shed_kw
    total_shed_kw = 0.0
    total_energy_kwh = 0.0
    total_dispatch_cost = 0.0
    fast_ffr_kw = 0.0

    print(f"\n📡 [OpenADR 3.0 Peak Event Signal]: Target Reduction = {target_shed_kw:,.0f} kW for {event_hours:.1f} h (LMP ${wholesale_peak_price:.2f}/kWh)")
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

        print(
            f"   ├─ {asset.name:<36} | Dispatched: {dispatched_kw:6.1f} kW x {active_h:.1f}h "
            f"= {energy_kwh:7.1f} kWh | Cost: ${cost_usd:6.2f}"
        )

    gross_revenue = total_energy_kwh * wholesale_peak_price
    net_vpp_margin = gross_revenue - total_dispatch_cost
    compliance_pct = min(100.0, (total_shed_kw / target_shed_kw) * 100.0)

    print("\n📊 [FlexMeasures VPP Settlement Summary]:")
    print(f"   ├─ Aggregate Peak Reduction:   {total_shed_kw:,.1f} kW ({compliance_pct:.1f}% target compliance ✅)")
    print(f"   ├─ Total Shifted / Shed Energy:{total_energy_kwh:,.1f} kWh")
    print(f"   ├─ Fast Frequency Response (<2s): {fast_ffr_kw:,.1f} kW qualified capacity")
    print(f"   └─ Event Net VPP Margin:       ${net_vpp_margin:,.2f} (Gross ${gross_revenue:,.2f} - Cost ${total_dispatch_cost:,.2f})")


if __name__ == "__main__":
    run_vpp_demand_response_suite()
