#!/usr/bin/env python3
"""
WireBus Domain Script — Energy Efficiency (NILM Load Disaggregation & Building MPC)
GitHub Upstream Ecosystem:
  - nilmtk/nilmtk                  (Non-Intrusive Load Monitoring energy disaggregation)
  - citylearn-project/CityLearn    (Multi-building energy coordination & demand response)
  - ibpsa/project1-boptest         (IBPSA Building Optimization Testing Framework)
  - ugr-sail/sinergym              (EnergyPlus building thermal control environment)
  - lbl-srg/obc                    (LBNL OpenBuildingControl sequences & CDL)

Runs (1) a Combinatorial Optimization NILM disaggregator over a 24h smart-meter load
curve and (2) a 1R1C building thermal envelope MPC vs reactive thermostat comparison.
"""

import argparse
import itertools
import json
import math
from typing import Dict, List, Tuple


def run_nilm_disaggregation() -> Dict[str, object]:
    """NILMTK-style Combinatorial Optimization disaggregation of aggregate meter telemetry."""
    # Appliance signatures (kW when ON)
    appliances: List[Tuple[str, float]] = [
        ("HVAC_Chiller", 18.5),
        ("EV_Fleet_Charger", 11.0),
        ("Commercial_Lighting", 6.2),
        ("Server_UPS_Rack", 4.5),
    ]
    baseload_kw = 3.0

    # Ground-truth hourly ON/OFF schedule over 24 hours
    true_states = []
    agg_meter = []
    for h in range(24):
        s_hvac = 1 if (10 <= h <= 19) else 0
        s_ev = 1 if (1 <= h <= 5 or 18 <= h <= 20) else 0
        s_light = 1 if (7 <= h <= 21) else 0
        s_rack = 1  # continuous 24/7
        state = (s_hvac, s_ev, s_light, s_rack)
        true_states.append(state)
        power = baseload_kw + sum(st * p for st, (_, p) in zip(state, appliances))
        agg_meter.append(round(power, 2))

    # Combinatorial optimization: find state vector minimizing |P_meter - P_est|
    all_combos = list(itertools.product([0, 1], repeat=len(appliances)))
    est_energy_kwh = {name: 0.0 for name, _ in appliances}
    exact_matches = 0
    sq_err = 0.0

    for h, measured in enumerate(agg_meter):
        best_combo = min(
            all_combos,
            key=lambda comb: abs(measured - (baseload_kw + sum(c * p for c, (_, p) in zip(comb, appliances)))),
        )
        est_p = baseload_kw + sum(c * p for c, (_, p) in zip(best_combo, appliances))
        sq_err += (measured - est_p) ** 2
        if best_combo == true_states[h]:
            exact_matches += 1
        for c, (name, p) in zip(best_combo, appliances):
            est_energy_kwh[name] += c * p

    rmse = math.sqrt(sq_err / len(agg_meter))
    return {
        "hours": 24,
        "total_meter_kwh": round(sum(agg_meter), 1),
        "disaggregated_kwh": {k: round(v, 1) for k, v in est_energy_kwh.items()},
        "state_accuracy_pct": round((exact_matches / 24.0) * 100.0, 1),
        "reconstruction_rmse_kw": round(rmse, 4),
    }


def run_boptest_thermal_mpc() -> Dict[str, object]:
    """Compares reactive HVAC thermostat vs predictive pre-cooling on a 1R1C building model."""
    # Thermal parameters: C = 12.0 kWh/degC, UA = 0.85 kW/degC, COP = 3.4
    c_th = 12.0
    ua = 0.85
    cop = 3.4
    max_cool_kwth = 22.0

    t_out = [22.0 + 10.0 * math.sin(math.pi * (h - 8) / 16.0) if 8 <= h <= 24 else 21.0 for h in range(24)]
    tou_price = [0.42 if 15 <= h <= 20 else 0.14 for h in range(24)]
    int_gains = [6.5 if 8 <= h <= 18 else 1.5 for h in range(24)]

    def simulate(precool: bool) -> Dict[str, float]:
        t_in = 22.5
        kwh = 0.0
        cost = 0.0
        on_peak_kw = 0.0
        comfort_hours = 0
        precool_ramp = {11: 21.9, 12: 21.3, 13: 20.8, 14: 20.4}
        for h in range(24):
            q_env = ua * (t_out[h] - t_in) + int_gains[h]
            if precool:
                # Gradual off-peak pre-cooling (11:00-14:00), coast up to 24.0°C during peak (15:00-20:00)
                setpoint = precool_ramp.get(h, 24.0 if 15 <= h <= 20 else 23.0)
            else:
                setpoint = 22.5
            q_need = max(0.0, q_env + c_th * (t_in - setpoint))
            q_cool = min(max_cool_kwth, q_need)
            t_in = t_in + (q_env - q_cool) / c_th
            p_elec = q_cool / cop
            kwh += p_elec
            cost += p_elec * tou_price[h]
            if 15 <= h <= 20:
                on_peak_kw = max(on_peak_kw, p_elec)
            if 20.0 <= t_in <= 24.2:
                comfort_hours += 1
        return {
            "kwh": round(kwh, 2),
            "cost_usd": round(cost, 2),
            "on_peak_kw": round(on_peak_kw, 2),
            "comfort_pct": round((comfort_hours / 24.0) * 100.0, 1),
        }

    baseline = simulate(precool=False)
    mpc = simulate(precool=True)
    cost_savings_pct = ((baseline["cost_usd"] - mpc["cost_usd"]) / baseline["cost_usd"]) * 100.0
    return {
        "baseline_thermostat": baseline,
        "mpc_precooling": mpc,
        "daily_cost_savings_pct": round(cost_savings_pct, 1),
        "on_peak_kw_reduction": round(baseline["on_peak_kw"] - mpc["on_peak_kw"], 2),
    }


def main():
    parser = argparse.ArgumentParser(description="WireBus Energy Efficiency — NILM & Building MPC")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()

    nilm = run_nilm_disaggregation()
    hvac = run_boptest_thermal_mpc()
    payload = {"nilm_disaggregation": nilm, "building_mpc_boptest": hvac}

    if args.json:
        print(json.dumps(payload, indent=2))
        return

    print("🏢 [WireBus Energy Efficiency] NILMTK Load Disaggregation & BOPTEST/CityLearn Building MPC")
    print("GitHub Ecosystem: nilmtk/nilmtk | citylearn-project/CityLearn | ibpsa/project1-boptest | ugr-sail/sinergym | lbl-srg/obc")
    print(f"\n🔌 [NILMTK Combinatorial Disaggregation] (24h Meter Total: {nilm['total_meter_kwh']:.1f} kWh):")
    for app, kwh in nilm["disaggregated_kwh"].items():
        print(f"   ├─ {app:<22}: {kwh:6.1f} kWh")
    print(f"   └─ Disaggregation Accuracy: {nilm['state_accuracy_pct']:.1f}% | RMSE: {nilm['reconstruction_rmse_kw']:.4f} kW ✅")

    b = hvac["baseline_thermostat"]
    m = hvac["mpc_precooling"]
    print("\n❄️  [BOPTEST / CityLearn Building Pre-Cooling MPC vs Reactive Thermostat]:")
    print(f"   ├─ Baseline Thermostat: {b['kwh']:.1f} kWh | ${b['cost_usd']:.2f}/day | On-Peak {b['on_peak_kw']:.2f} kW | Comfort {b['comfort_pct']:.0f}%")
    print(f"   ├─ Predictive MPC:      {m['kwh']:.1f} kWh | ${m['cost_usd']:.2f}/day | On-Peak {m['on_peak_kw']:.2f} kW | Comfort {m['comfort_pct']:.0f}%")
    print(f"   └─ Efficiency Impact:   -{hvac['daily_cost_savings_pct']:.1f}% HVAC cost | -{hvac['on_peak_kw_reduction']:.2f} kW on-peak demand ✅")


if __name__ == "__main__":
    main()
