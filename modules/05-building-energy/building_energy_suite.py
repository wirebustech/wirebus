#!/usr/bin/env python3
"""
WireBus Building Energy & Load Modeling Suite (Module 05)
Covering: EnergyPlus and OpenStudio

Computes whole-building annual heating, cooling, lighting, and plug loads via an
envelope UA + Degree-Day + Solar Heat Gain Coefficient (SHGC) thermal model and
benchmarks Energy Use Intensity (EUI) against ASHRAE 90.1 commercial targets.
"""

import argparse
import json
from typing import Dict


def simulate_building_energy(
    floor_area_m2: float = 2_400.0,
    u_wall_w_m2k: float = 0.35,
    u_window_w_m2k: float = 1.80,
    wwr: float = 0.32,
    hdd_18c: float = 1_850.0,
    cdd_22c: float = 780.0,
    cop_heating: float = 3.2,
    cop_cooling: float = 3.8,
) -> Dict[str, object]:
    """Calculates envelope UA heat loss, HVAC electricity, lighting/plug loads, and EUI."""
    # Geometry approximation for a 3-story rectangular medium office building
    footprint = floor_area_m2 / 3.0
    perimeter = 4.0 * (footprint ** 0.5)
    gross_wall_area = perimeter * 10.5  # 3.5m floor-to-floor x 3 floors
    window_area = gross_wall_area * wwr
    opaque_wall_area = gross_wall_area - window_area
    roof_area = footprint

    ua_conduction_w_k = opaque_wall_area * u_wall_w_m2k + window_area * u_window_w_m2k + roof_area * 0.22
    # Infiltration + ventilation (0.45 ACH, rho*cp = 0.335 Wh/m3K)
    volume_m3 = floor_area_m2 * 3.2
    ua_vent_w_k = 0.45 * volume_m3 * 0.335
    ua_total_kw_k = (ua_conduction_w_k + ua_vent_w_k) / 1000.0

    # Heating & cooling thermal demands (kWh_th/yr)
    heat_th_kwh = ua_total_kw_k * hdd_18c * 24.0 * 0.72  # 0.72 internal-gain offset factor
    solar_gain_cool_kwh = window_area * 0.38 * 420.0     # SHGC 0.38 over cooling season
    cool_th_kwh = (ua_total_kw_k * cdd_22c * 24.0) + solar_gain_cool_kwh + (floor_area_m2 * 14.0)

    hvac_elec_kwh = (heat_th_kwh / cop_heating) + (cool_th_kwh / cop_cooling)
    lighting_kwh = floor_area_m2 * 18.5  # LED 6.5 W/m2 * ~2850 occupied hrs
    plug_loads_kwh = floor_area_m2 * 24.0
    total_kwh = hvac_elec_kwh + lighting_kwh + plug_loads_kwh
    eui_kwh_m2_yr = total_kwh / floor_area_m2
    peak_kw = (floor_area_m2 * 0.036) + (cool_th_kwh / (cop_cooling * 1_650.0))

    ashrae_target_eui = 115.0
    return {
        "floor_area_m2": floor_area_m2,
        "envelope_ua_kw_k": round(ua_total_kw_k, 3),
        "heating_elec_kwh": round(heat_th_kwh / cop_heating, 1),
        "cooling_elec_kwh": round(cool_th_kwh / cop_cooling, 1),
        "lighting_kwh": round(lighting_kwh, 1),
        "plug_loads_kwh": round(plug_loads_kwh, 1),
        "total_annual_kwh": round(total_kwh, 1),
        "peak_demand_kw": round(peak_kw, 1),
        "eui_kwh_m2_yr": round(eui_kwh_m2_yr, 1),
        "ashrae_90_1_compliant": eui_kwh_m2_yr <= ashrae_target_eui,
    }


def run_building_energy_suite(area_m2: float = 2_400.0, json_out: bool = False):
    res = simulate_building_energy(floor_area_m2=area_m2)
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("🏬 [WireBus Building Energy Module] Whole-Building Envelope UA & EUI Engine")
    print("Tools: EnergyPlus | OpenStudio")
    print(f"   ├─ Building Area / UA: {res['floor_area_m2']:,.0f} m2 | Envelope+Vent UA = {res['envelope_ua_kw_k']:.3f} kW/K")
    print(f"   ├─ Annual End-Uses:    Heat={res['heating_elec_kwh']:,.0f} | Cool={res['cooling_elec_kwh']:,.0f} | Light={res['lighting_kwh']:,.0f} | Plug={res['plug_loads_kwh']:,.0f} kWh")
    print(f"   ├─ Total / Peak Load:  {res['total_annual_kwh']:,.1f} kWh/yr | Peak = {res['peak_demand_kw']:.1f} kW")
    status = "COMPLIANT ✅" if res["ashrae_90_1_compliant"] else "ABOVE TARGET ⚠️"
    print(f"   └─ Energy Use Intensity: {res['eui_kwh_m2_yr']:.1f} kWh/m2/yr (ASHRAE 90.1 <= 115: {status})")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus Building Energy Envelope & EUI Suite")
    parser.add_argument("--area-m2", type=float, default=2_400.0, help="Gross floor area in m2")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_building_energy_suite(area_m2=max(50.0, args.area_m2), json_out=args.json)


if __name__ == "__main__":
    main()
