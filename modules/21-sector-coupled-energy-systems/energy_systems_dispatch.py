#!/usr/bin/env python3
"""
WireBus Domain Script — Energy Systems (Sector-Coupled Multi-Period Dispatch LP)
GitHub Upstream Ecosystem:
  - oemof/oemof-solph              (Modular energy system LP/MILP generator)
  - FZJ-IEK3-VSA/FINE              (Framework for Integrated Energy Systems Modeling)
  - tum-ens/urbs                   (Multi-commodity regional energy optimization)
  - pypsa/atlite                   (Weather-to-renewable-potential conversion)
  - Sienna-Platform/PowerSystems.jl (High-performance power system data & dispatch)
  - Breakthrough-Energy/PowerSimData (Large-scale transmission system simulation)

Solves a 24-hour sector-coupled electricity + district heat + BESS linear program
using SciPy HiGHS (with deterministic pure-Python fallback).
"""

import argparse
import json
import math
from typing import Dict, List


def build_weather_profiles(hours: int = 24) -> Dict[str, List[float]]:
    """Generates normalized atlite-style hourly solar, wind, electrical & heat demand profiles."""
    solar_cf = [
        round(max(0.0, math.sin(math.pi * (h - 6) / 12.0)) ** 1.3, 4) if 6 <= h <= 18 else 0.0
        for h in range(hours)
    ]
    wind_cf = [
        round(0.32 + 0.18 * math.cos(2.0 * math.pi * (h - 2) / 24.0), 4)
        for h in range(hours)
    ]
    elec_load_mw = [
        round(85.0 + 35.0 * math.sin(math.pi * (h - 7) / 14.0) + (18.0 if 17 <= h <= 21 else 0.0), 2)
        if 7 <= h <= 21 else round(70.0 + 5.0 * math.sin(h), 2)
        for h in range(hours)
    ]
    heat_load_mwth = [
        round(45.0 + 20.0 * math.cos(2.0 * math.pi * (h - 6) / 24.0), 2)
        for h in range(hours)
    ]
    return {
        "solar_cf": solar_cf,
        "wind_cf": wind_cf,
        "elec_load_mw": elec_load_mw,
        "heat_load_mwth": heat_load_mwth,
    }


def solve_sector_coupled_dispatch(hours: int = 24) -> Dict[str, object]:
    """Optimizes hourly PV, Wind, Gas Peaker, Heat Pump (COP=3.2), Gas Boiler, and BESS dispatch."""
    prof = build_weather_profiles(hours)
    pv_cap_mw = 95.0
    wind_cap_mw = 80.0
    gas_cap_mw = 120.0
    hp_cap_mwth = 60.0
    hp_cop = 3.2
    boiler_cap_mwth = 70.0
    bess_power_mw = 35.0
    bess_energy_mwh = 140.0
    eta = 0.94

    # Marginal costs ($/MWh)
    c_pv, c_wind, c_gas, c_boiler, c_bess = 1.0, 2.0, 78.0, 52.0, 3.0

    try:
        from scipy.optimize import linprog

        # Variables per hour t (7*H total):
        # 0: pv, 1: wind, 2: gas, 3: hp_th, 4: boiler_th, 5: bess_ch, 6: bess_dis, plus SOC (H)
        n_vars = 8 * hours
        c = [0.0] * n_vars
        bounds = []
        for t in range(hours):
            base = 8 * t
            c[base + 0] = c_pv
            c[base + 1] = c_wind
            c[base + 2] = c_gas
            c[base + 3] = 0.5  # heat pump VOM
            c[base + 4] = c_boiler
            c[base + 5] = c_bess
            c[base + 6] = c_bess
            c[base + 7] = 0.0  # SOC

            bounds.extend([
                (0.0, pv_cap_mw * prof["solar_cf"][t]),
                (0.0, wind_cap_mw * prof["wind_cf"][t]),
                (0.0, gas_cap_mw),
                (0.0, hp_cap_mwth),
                (0.0, boiler_cap_mwth),
                (0.0, bess_power_mw),
                (0.0, bess_power_mw),
                (0.15 * bess_energy_mwh, 0.95 * bess_energy_mwh),
            ])

        a_eq = []
        b_eq = []
        soc_init = 0.50 * bess_energy_mwh

        for t in range(hours):
            base = 8 * t
            # 1. Electrical balance: pv + wind + gas + bess_dis - bess_ch - hp_th/COP = elec_load
            row_e = [0.0] * n_vars
            row_e[base + 0] = 1.0
            row_e[base + 1] = 1.0
            row_e[base + 2] = 1.0
            row_e[base + 3] = -1.0 / hp_cop
            row_e[base + 5] = -1.0
            row_e[base + 6] = 1.0
            a_eq.append(row_e)
            b_eq.append(prof["elec_load_mw"][t])

            # 2. Thermal balance: hp_th + boiler_th = heat_load
            row_h = [0.0] * n_vars
            row_h[base + 3] = 1.0
            row_h[base + 4] = 1.0
            a_eq.append(row_h)
            b_eq.append(prof["heat_load_mwth"][t])

            # 3. BESS SOC dynamics: soc[t] - soc[t-1] - eta*ch + dis/eta = 0
            row_s = [0.0] * n_vars
            row_s[base + 7] = 1.0
            row_s[base + 5] = -eta
            row_s[base + 6] = 1.0 / eta
            if t == 0:
                a_eq.append(row_s)
                b_eq.append(soc_init)
            else:
                row_s[8 * (t - 1) + 7] = -1.0
                a_eq.append(row_s)
                b_eq.append(0.0)

        res = linprog(c=c, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
        if res.success:
            x = res.x
            pv_mwh = sum(x[8 * t + 0] for t in range(hours))
            wind_mwh = sum(x[8 * t + 1] for t in range(hours))
            gas_mwh = sum(x[8 * t + 2] for t in range(hours))
            hp_mwhth = sum(x[8 * t + 3] for t in range(hours))
            boiler_mwhth = sum(x[8 * t + 4] for t in range(hours))
            bess_dis_mwh = sum(x[8 * t + 6] for t in range(hours))
            total_elec_mwh = pv_mwh + wind_mwh + gas_mwh
            ren_share_pct = ((pv_mwh + wind_mwh) / total_elec_mwh * 100.0) if total_elec_mwh > 0 else 0.0
            hp_share_pct = (hp_mwhth / (hp_mwhth + boiler_mwhth) * 100.0) if (hp_mwhth + boiler_mwhth) > 0 else 0.0
            return {
                "solver": "SciPy HiGHS LP (oemof-solph / FINE / urbs equivalent)",
                "hours": hours,
                "total_cost_usd": round(float(res.fun), 2),
                "pv_mwh": round(pv_mwh, 2),
                "wind_mwh": round(wind_mwh, 2),
                "gas_mwh": round(gas_mwh, 2),
                "bess_discharge_mwh": round(bess_dis_mwh, 2),
                "heat_pump_mwhth": round(hp_mwhth, 2),
                "boiler_mwhth": round(boiler_mwhth, 2),
                "renewable_elec_share_pct": round(ren_share_pct, 1),
                "electrified_heat_share_pct": round(hp_share_pct, 1),
            }
    except ImportError:
        pass

    # Pure-Python deterministic heuristic fallback
    pv_mwh = wind_mwh = gas_mwh = hp_mwhth = boiler_mwhth = bess_dis_mwh = 0.0
    soc = 0.50 * bess_energy_mwh
    cost = 0.0
    for t in range(hours):
        hp_th = min(hp_cap_mwth, prof["heat_load_mwth"][t])
        boil_th = prof["heat_load_mwth"][t] - hp_th
        elec_need = prof["elec_load_mw"][t] + hp_th / hp_cop
        avail_pv = pv_cap_mw * prof["solar_cf"][t]
        avail_wind = wind_cap_mw * prof["wind_cf"][t]
        used_ren = min(elec_need, avail_pv + avail_wind)
        pv_used = min(avail_pv, used_ren)
        wind_used = max(0.0, used_ren - pv_used)
        surplus = max(0.0, (avail_pv + avail_wind) - elec_need)
        deficit = max(0.0, elec_need - (avail_pv + avail_wind))

        if surplus > 0:
            ch = min(bess_power_mw, surplus, (0.95 * bess_energy_mwh - soc) / eta)
            soc += ch * eta
        dis = 0.0
        if deficit > 0:
            dis = min(bess_power_mw, deficit, (soc - 0.15 * bess_energy_mwh) * eta)
            soc -= dis / eta
            deficit -= dis
        pv_mwh += pv_used
        wind_mwh += wind_used
        gas_mwh += deficit
        hp_mwhth += hp_th
        boiler_mwhth += boil_th
        bess_dis_mwh += dis
        cost += pv_used * c_pv + wind_used * c_wind + deficit * c_gas + boil_th * c_boiler + dis * c_bess

    total_e = pv_mwh + wind_mwh + gas_mwh
    return {
        "solver": "Pure-Python Merit-Order Fallback",
        "hours": hours,
        "total_cost_usd": round(cost, 2),
        "pv_mwh": round(pv_mwh, 2),
        "wind_mwh": round(wind_mwh, 2),
        "gas_mwh": round(gas_mwh, 2),
        "bess_discharge_mwh": round(bess_dis_mwh, 2),
        "heat_pump_mwhth": round(hp_mwhth, 2),
        "boiler_mwhth": round(boiler_mwhth, 2),
        "renewable_elec_share_pct": round((pv_mwh + wind_mwh) / total_e * 100.0, 1) if total_e > 0 else 0.0,
        "electrified_heat_share_pct": round(hp_mwhth / (hp_mwhth + boiler_mwhth) * 100.0, 1),
    }


def main():
    parser = argparse.ArgumentParser(description="WireBus Sector-Coupled Energy Systems Dispatch LP")
    parser.add_argument("--hours", type=int, default=24, help="Simulation horizon in hours (default: 24)")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()

    hours = max(1, min(168, args.hours))
    result = solve_sector_coupled_dispatch(hours=hours)
    if args.json:
        print(json.dumps(result, indent=2))
        return

    print("⚡ [WireBus Energy Systems] Sector-Coupled Power + District Heat + BESS Dispatch")
    print("GitHub Ecosystem: oemof/oemof-solph | FZJ-IEK3-VSA/FINE | tum-ens/urbs | pypsa/atlite | Sienna-Platform")
    print(f"   ├─ Solver:                 {result['solver']}")
    print(f"   ├─ Horizon / Total Cost:   {result['hours']}h | ${result['total_cost_usd']:,.2f}")
    print(f"   ├─ Power Dispatch (MWh):   PV={result['pv_mwh']:.1f} | Wind={result['wind_mwh']:.1f} | Gas={result['gas_mwh']:.1f} | BESS={result['bess_discharge_mwh']:.1f}")
    print(f"   ├─ Heat Supply (MWh_th):   Heat Pump={result['heat_pump_mwhth']:.1f} | Gas Boiler={result['boiler_mwhth']:.1f}")
    print(f"   └─ Coupling KPIs:          Renewable Power={result['renewable_elec_share_pct']:.1f}% | Electrified Heat={result['electrified_heat_share_pct']:.1f}% ✅")


if __name__ == "__main__":
    main()
