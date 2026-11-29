#!/usr/bin/env python3
"""
WireBus District Heating, Thermal Storage & Industrial Electrification Suite (Module 29)
Covering: e2nIEE/pandapipes, oemof/tespy, THERMOS, and Modelica IBPSA

Computes (1) Darcy-Weisbach hydraulic pressure drop & insulated pipe heat loss for a
4th-generation district heating loop, (2) stratified water TES tank storage capacity,
and (3) industrial heat pump (Carnot-scaled COP) vs natural gas boiler CO2 abatement.
"""

import argparse
import json
import math
from typing import Any, Dict


def simulate_district_heating_network(
    demand_mwth: float = 8.5,
    t_supply_c: float = 75.0,
    t_return_c: float = 45.0,
    t_ground_c: float = 10.0,
    pipe_length_m: float = 3_200.0,
    pipe_diameter_m: float = 0.25,
    tes_volume_m3: float = 850.0,
) -> Dict[str, Any]:
    """Models 4GDH hydraulic/thermal losses, stratified TES tank, and heat-pump abatement."""
    rho = 980.0      # kg/m3 hot water
    cp = 4.186       # kJ/(kg*K)
    delta_t = max(5.0, t_supply_c - t_return_c)

    # Required mass & volumetric flow rate
    mass_flow_kg_s = (demand_mwth * 1000.0) / (cp * delta_t)
    vol_flow_m3_s = mass_flow_kg_s / rho
    area_m2 = math.pi * (pipe_diameter_m / 2.0) ** 2
    velocity_m_s = vol_flow_m3_s / area_m2

    # Darcy-Weisbach pressure drop across supply + return loop (f = 0.019)
    friction_f = 0.019
    dp_pa = friction_f * ((2.0 * pipe_length_m) / pipe_diameter_m) * (0.5 * rho * (velocity_m_s ** 2))
    dp_bar = dp_pa / 1e5
    pump_power_kw = (vol_flow_m3_s * dp_pa) / (0.78 * 1000.0)  # 78% pump efficiency

    # Pre-insulated buried pipe thermal loss (U_linear = 0.32 W/(m*K) per pipe)
    u_linear = 0.32
    t_avg_c = 0.5 * (t_supply_c + t_return_c)
    heat_loss_mwth = (2.0 * pipe_length_m * u_linear * (t_avg_c - t_ground_c)) / 1e6
    network_eff_pct = (demand_mwth / (demand_mwth + heat_loss_mwth)) * 100.0

    # Stratified water TES tank thermal capacity (MWh_th)
    tes_capacity_mwhth = (tes_volume_m3 * rho * cp * delta_t) / 3_600_000.0
    tes_autonomy_h = tes_capacity_mwhth / demand_mwth

    # Industrial Heat Pump (source 22°C waste heat -> 75°C supply, Lorentz/Carnot eff 0.52)
    t_sink_k = t_supply_c + 273.15
    t_src_k = 22.0 + 273.15
    cop_hp = 0.52 * (t_sink_k / (t_sink_k - t_src_k))
    hp_elec_mw = (demand_mwth + heat_loss_mwth) / cop_hp

    # Annual CO2 abatement vs 90%-efficient gas boiler (202 gCO2/kWh_fuel) at 140 gCO2/kWh clean grid
    annual_th_mwh = (demand_mwth + heat_loss_mwth) * 4_500.0
    gas_co2_t = (annual_th_mwh / 0.90) * 0.202
    hp_co2_t = (annual_th_mwh / cop_hp) * 0.140
    co2_abated_t = gas_co2_t - hp_co2_t

    return {
        "demand_mwth": demand_mwth,
        "supply_return_c": [t_supply_c, t_return_c],
        "mass_flow_kg_s": round(mass_flow_kg_s, 2),
        "pipe_velocity_m_s": round(velocity_m_s, 2),
        "loop_pressure_drop_bar": round(dp_bar, 2),
        "pumping_power_kw": round(pump_power_kw, 1),
        "pipe_heat_loss_mwth": round(heat_loss_mwth, 3),
        "thermal_network_eff_pct": round(network_eff_pct, 2),
        "tes_capacity_mwhth": round(tes_capacity_mwhth, 2),
        "tes_autonomy_hours": round(tes_autonomy_h, 2),
        "industrial_hp_cop": round(cop_hp, 2),
        "hp_electrical_input_mw": round(hp_elec_mw, 2),
        "annual_co2_abated_tonnes": round(co2_abated_t, 1),
    }


def run_district_heating_suite(demand_mwth: float = 8.5, json_out: bool = False) -> Dict[str, Any]:
    """Runs the Module 29 District Heating & Thermal Storage suite."""
    res = simulate_district_heating_network(demand_mwth=demand_mwth)
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("🔥 [WireBus District Heating & TES Module] 4GDH Pipeflow, TES Tank & Industrial Heat Pump")
    print("Tools: e2nIEE/pandapipes | oemof/tespy | THERMOS | Modelica IBPSA")
    print(f"   ├─ 4GDH Loop ({res['supply_return_c'][0]:.0f}/{res['supply_return_c'][1]:.0f}°C): Flow={res['mass_flow_kg_s']:.1f} kg/s | v={res['pipe_velocity_m_s']:.2f} m/s | dP={res['loop_pressure_drop_bar']:.2f} bar | Pump={res['pumping_power_kw']:.1f} kW")
    print(f"   ├─ Thermal Efficiency:  Pipe Loss={res['pipe_heat_loss_mwth']:.3f} MW_th | Network Eff={res['thermal_network_eff_pct']:.2f}%")
    print(f"   ├─ Stratified TES Tank: Capacity={res['tes_capacity_mwhth']:.2f} MWh_th ({res['tes_autonomy_hours']:.2f} h peak autonomy)")
    print(f"   └─ Heat Pump Electrify: COP={res['industrial_hp_cop']:.2f} | Power={res['hp_electrical_input_mw']:.2f} MW_e | CO2 Abated=-{res['annual_co2_abated_tonnes']:,.1f} tCO2/yr ✅")
    return res


def main() -> None:
    """CLI entry point for Module 29."""
    parser = argparse.ArgumentParser(description="WireBus District Heating & TES Suite")
    parser.add_argument("--demand-mwth", type=float, default=8.5, help="District thermal demand (MW_th)")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_district_heating_suite(demand_mwth=max(0.5, args.demand_mwth), json_out=args.json)


if __name__ == "__main__":
    main()
