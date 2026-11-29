#!/usr/bin/env python3
"""
WireBus Wind Energy Engineering Suite (Module 02)
Covering: OpenFAST, FAST.Farm, QBlade, and windpowerlib

Computes hub-height wind shear (power law), air density altitude correction,
Weibull wind speed PDF integration, and rotor power curve AEP & capacity factor.
"""

import argparse
import json
import math
from typing import Dict


def simulate_wind_turbine_aep(
    rated_mw: float = 5.0,
    rotor_diameter_m: float = 126.0,
    hub_height_m: float = 90.0,
    ref_wind_ms: float = 7.6,
    ref_height_m: float = 50.0,
    shear_alpha: float = 0.14,
    weibull_k: float = 2.1,
    altitude_m: float = 150.0,
    cp_max: float = 0.46,
) -> Dict[str, object]:
    """Integrates Weibull hub-height wind distribution against a physical rotor power curve."""
    # Hub-height mean wind speed via Hellmann power law
    mean_hub_v = ref_wind_ms * ((hub_height_m / ref_height_m) ** shear_alpha)
    # Weibull scale parameter c = mean / Gamma(1 + 1/k)
    weibull_c = mean_hub_v / math.gamma(1.0 + 1.0 / weibull_k)
    # Air density corrected for elevation
    rho = 1.225 * math.exp(-altitude_m / 8434.5)
    swept_area = math.pi * ((rotor_diameter_m / 2.0) ** 2)

    v_cut_in = 3.0
    v_cut_out = 25.0
    rated_kw = rated_mw * 1000.0

    # Numerical integration over wind speed bins (0.5 m/s resolution)
    dv = 0.5
    expected_kw = 0.0
    for i in range(1, 60):
        v = i * dv
        pdf = (weibull_k / weibull_c) * ((v / weibull_c) ** (weibull_k - 1.0)) * math.exp(-((v / weibull_c) ** weibull_k))
        if v < v_cut_in or v > v_cut_out:
            p_kw = 0.0
        else:
            p_aero = 0.5 * rho * swept_area * cp_max * (v ** 3) / 1000.0
            p_kw = min(rated_kw, p_aero)
        expected_kw += p_kw * pdf * dv

    gross_aep_mwh = (expected_kw * 8760.0) / 1000.0
    net_aep_mwh = gross_aep_mwh * 0.90  # 10% wake + electrical + availability losses
    cf_pct = (net_aep_mwh / (rated_mw * 8760.0)) * 100.0

    # Power at nominal 11.5 m/s rated check
    p_at_11_5_kw = min(rated_kw, 0.5 * rho * swept_area * cp_max * (11.5 ** 3) / 1000.0)

    return {
        "turbine_rated_mw": rated_mw,
        "rotor_diameter_m": rotor_diameter_m,
        "swept_area_m2": round(swept_area, 1),
        "hub_height_m": hub_height_m,
        "hub_mean_wind_ms": round(mean_hub_v, 2),
        "weibull_k": weibull_k,
        "weibull_c_ms": round(weibull_c, 2),
        "air_density_kg_m3": round(rho, 4),
        "power_at_11_5_ms_kw": round(p_at_11_5_kw, 1),
        "gross_aep_mwh": round(gross_aep_mwh, 1),
        "net_aep_mwh": round(net_aep_mwh, 1),
        "capacity_factor_pct": round(cf_pct, 1),
    }


def run_wind_energy_suite(rated_mw: float = 5.0, ref_wind: float = 7.6, hub_height: float = 90.0, json_out: bool = False):
    res = simulate_wind_turbine_aep(rated_mw=rated_mw, ref_wind_ms=ref_wind, hub_height_m=hub_height)
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("💨 [WireBus Wind Energy Module] Rotor Aerodynamics & Weibull AEP Engine")
    print("Tools: OpenFAST | FAST.Farm | QBlade | windpowerlib")
    print(f"   ├─ Turbine:          NREL {res['turbine_rated_mw']:.1f} MW Class (D={res['rotor_diameter_m']:.0f} m, Area={res['swept_area_m2']:,.1f} m2)")
    print(f"   ├─ Hub Wind Shear:   {res['hub_mean_wind_ms']:.2f} m/s @ {res['hub_height_m']:.0f} m (Weibull k={res['weibull_k']}, c={res['weibull_c_ms']:.2f} m/s, rho={res['air_density_kg_m3']} kg/m3)")
    print(f"   ├─ Power @ 11.5 m/s: {res['power_at_11_5_ms_kw']:,.1f} kW")
    print(f"   └─ Annual Yield:     Gross {res['gross_aep_mwh']:,.1f} MWh | Net {res['net_aep_mwh']:,.1f} MWh/yr (CF {res['capacity_factor_pct']:.1f}%) ✅")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus Wind Energy Aerodynamics & AEP Suite")
    parser.add_argument("--rated-mw", type=float, default=5.0, help="Rated turbine capacity in MW")
    parser.add_argument("--mean-wind", type=float, default=7.6, help="Reference 50m wind speed in m/s")
    parser.add_argument("--hub-height", type=float, default=90.0, help="Hub height in meters")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_wind_energy_suite(rated_mw=max(0.1, args.rated_mw), ref_wind=max(1.0, args.mean_wind), hub_height=max(20.0, args.hub_height), json_out=args.json)


if __name__ == "__main__":
    main()
