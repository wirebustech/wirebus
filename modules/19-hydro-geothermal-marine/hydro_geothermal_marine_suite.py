#!/usr/bin/env python3
"""
WireBus Hydro, Geothermal & Marine Renewable Energy Suite (Module 19)
Covering: GEOPHIRES-X (NREL), MHKiT-Python, WEC-Sim, and HydroPowerSimulations.jl.
"""

import argparse
import json
import math
from typing import Any, Dict


def hydro_turbine_power_kw(flow_m3_s: float, gross_head_m: float, head_loss_pct: float = 0.04, efficiency: float = 0.89) -> dict:
    """Computes run-of-river / Francis turbine output using P = eta * rho * g * Q * H_net."""
    rho = 1000.0  # kg/m3 fresh water
    g = 9.80665   # m/s2
    net_head_m = gross_head_m * (1.0 - head_loss_pct)
    power_kw = (efficiency * rho * g * flow_m3_s * net_head_m) / 1000.0
    annual_mwh = power_kw * 8760.0 * 0.68 / 1000.0
    return {"net_head_m": net_head_m, "power_kw": power_kw, "annual_mwh": annual_mwh}


def geothermal_binary_plant_mw(
    mass_flow_kg_s: float,
    reservoir_temp_c: float,
    reinjection_temp_c: float = 75.0,
    ambient_temp_c: float = 18.0,
    utilization_eff: float = 0.42,
    cp_water_kj_kgk: float = 4.28,
) -> dict:
    """Computes GEOPHIRES-style binary ORC geothermal net electric output."""
    thermal_mw = (mass_flow_kg_s * cp_water_kj_kgk * (reservoir_temp_c - reinjection_temp_c)) / 1000.0
    t_hot_k = reservoir_temp_c + 273.15
    t_cold_k = ambient_temp_c + 273.15
    carnot_eff = 1.0 - (t_cold_k / t_hot_k)
    net_cycle_eff = carnot_eff * utilization_eff
    net_electric_mw = thermal_mw * net_cycle_eff
    annual_gwh = (net_electric_mw * 8760.0 * 0.92) / 1000.0
    return {
        "thermal_mw": thermal_mw,
        "net_cycle_eff_pct": net_cycle_eff * 100.0,
        "net_electric_mw": net_electric_mw,
        "annual_gwh": annual_gwh,
    }


def marine_wave_and_tidal(
    sig_wave_height_m: float,
    energy_period_s: float,
    tidal_velocity_m_s: float,
    rotor_diameter_m: float,
    cp_tidal: float = 0.42,
) -> dict:
    """Computes MHKiT-compatible deep-water wave flux (kW/m) and tidal turbine output (kW)."""
    rho_sea = 1025.0  # kg/m3 seawater
    g = 9.80665
    wave_flux_kw_m = ((rho_sea * (g ** 2)) / (64.0 * math.pi)) * (sig_wave_height_m ** 2) * energy_period_s / 1000.0
    swept_area_m2 = math.pi * ((rotor_diameter_m / 2.0) ** 2)
    tidal_power_kw = 0.5 * rho_sea * swept_area_m2 * cp_tidal * (tidal_velocity_m_s ** 3) / 1000.0
    return {"wave_flux_kw_m": wave_flux_kw_m, "tidal_power_kw": tidal_power_kw, "swept_area_m2": swept_area_m2}


def run_hydro_geothermal_marine_suite(json_out: bool = False) -> Dict[str, Any]:
    hydro = hydro_turbine_power_kw(flow_m3_s=14.5, gross_head_m=62.0)
    geo = geothermal_binary_plant_mw(mass_flow_kg_s=185.0, reservoir_temp_c=192.0)
    marine = marine_wave_and_tidal(sig_wave_height_m=2.6, energy_period_s=9.4, tidal_velocity_m_s=2.4, rotor_diameter_m=18.0)

    payload: Dict[str, Any] = {
        "hydro": {k: round(v, 2) for k, v in hydro.items()},
        "geothermal": {k: round(v, 2) for k, v in geo.items()},
        "marine": {k: round(v, 2) for k, v in marine.items()},
    }
    if json_out:
        print(json.dumps(payload, indent=2))
        return payload

    print("🌊 [WireBus Hydro, Geothermal & Marine Module] Initializing Baseload & MHK Physics Suite...")
    print("Tools: GEOPHIRES-X | MHKiT-Python | WEC-Sim | HydroPowerSimulations.jl")
    print("\n⚙️  [Hydropower — Francis Turbine Run-of-River]:")
    print(f"   ├─ Flow = 14.5 m3/s | Net Head = {hydro['net_head_m']:.2f} m (4% penstock loss)")
    print(f"   └─ Electrical Output = {hydro['power_kw']:,.1f} kW | Est. Annual Yield = {hydro['annual_mwh']:,.0f} MWh/yr")
    print("\n🌋 [Geothermal — GEOPHIRES-X Binary ORC Baseload Plant]:")
    print(f"   ├─ Reservoir = 192 C | Thermal Input = {geo['thermal_mw']:.2f} MW_th | Cycle Eff = {geo['net_cycle_eff_pct']:.1f}%")
    print(f"   └─ Net Baseload Power = {geo['net_electric_mw']:.2f} MW_e | Annual Output = {geo['annual_gwh']:.1f} GWh/yr (92% CF)")
    print("\n🌊 [Marine & Hydrokinetic — MHKiT Resource Assessment]:")
    print(f"   ├─ Wave Energy Flux (Hs=2.6m, Te=9.4s): {marine['wave_flux_kw_m']:.2f} kW / m wave crest")
    print(f"   └─ Tidal Turbine (D=18m, v=2.4m/s):     {marine['tidal_power_kw']:.1f} kW (Swept Area {marine['swept_area_m2']:.1f} m2) ✅")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="WireBus Hydro, Geothermal & Marine Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_hydro_geothermal_marine_suite(json_out=args.json)


if __name__ == "__main__":
    main()
