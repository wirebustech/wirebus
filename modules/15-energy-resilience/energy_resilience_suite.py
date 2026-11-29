#!/usr/bin/env python3
"""
WireBus Energy Resilience & Outage Planning Suite (Module 15)
Covering: RESILIENT Project (PyPSA-Eur Stochastic/CVaR), NREL REopt, Sandia PyMDT,
PNNL MCOR, NRECA MicrogridUP, and Eclipse VOLTTRON.
"""

import argparse
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class DisruptionScenario:
    name: str
    probability: float
    outage_hours: int
    pv_derate_factor: float
    wind_derate_factor: float
    fuel_price_multiplier: float


def compute_cvar(scenario_losses: List[Tuple[float, float]], alpha: float = 0.90) -> Tuple[float, float]:
    """Computes Value-at-Risk (VaR) and Conditional Value-at-Risk (CVaR) for discrete scenarios.

    Args:
        scenario_losses: List of (probability, loss_usd) tuples summing to probability 1.0.
        alpha: Confidence level (e.g., 0.90 means average of worst 10% tail).
    """
    ordered = sorted(scenario_losses, key=lambda item: item[1])
    cumulative = 0.0
    var_value = ordered[-1][1]
    for prob, loss in ordered:
        cumulative += prob
        if cumulative >= alpha:
            var_value = loss
            break

    tail_prob = 1.0 - alpha
    if tail_prob <= 0:
        return var_value, var_value

    # Weighted tail expectation above VaR
    tail_mass = 0.0
    tail_weighted_loss = 0.0
    remaining = tail_prob
    for prob, loss in reversed(ordered):
        if remaining <= 0:
            break
        take = min(prob, remaining)
        tail_weighted_loss += take * loss
        tail_mass += take
        remaining -= take

    cvar_value = tail_weighted_loss / tail_mass if tail_mass > 0 else var_value
    return var_value, cvar_value


def simulate_islanding_survivability(
    critical_load_kw: float,
    pv_nom_kw: float,
    wind_nom_kw: float,
    bess_kwh: float,
    bess_init_soc: float,
    bess_min_soc: float,
    genset_kw: float,
    fuel_kwh_equiv: float,
    scenario: DisruptionScenario,
    voll_per_kwh: float = 12.50,
) -> dict:
    """Simulates hourly critical-load dispatch during an islanding disruption."""
    usable_bess_kwh = bess_kwh * max(0.0, bess_init_soc - bess_min_soc)
    soc_kwh = usable_bess_kwh
    fuel_remaining_kwh = fuel_kwh_equiv
    unserved_kwh = 0.0
    genset_kwh_used = 0.0

    # Representative normalized 24h solar bell curve
    solar_profile = [
        0.00, 0.00, 0.00, 0.00, 0.00, 0.02,
        0.12, 0.30, 0.52, 0.72, 0.86, 0.95,
        1.00, 0.94, 0.82, 0.65, 0.42, 0.20,
        0.05, 0.00, 0.00, 0.00, 0.00, 0.00,
    ]

    for hour in range(scenario.outage_hours):
        h_of_day = hour % 24
        pv_kw = pv_nom_kw * solar_profile[h_of_day] * scenario.pv_derate_factor
        wind_kw = wind_nom_kw * 0.38 * scenario.wind_derate_factor
        net_kw = (pv_kw + wind_kw) - critical_load_kw

        if net_kw >= 0:
            soc_kwh = min(bess_kwh * (1.0 - bess_min_soc), soc_kwh + net_kw * 0.92)
        else:
            deficit_kw = -net_kw
            from_bess = min(soc_kwh, deficit_kw)
            soc_kwh -= from_bess
            deficit_kw -= from_bess

            if deficit_kw > 0 and fuel_remaining_kwh > 0:
                from_gen = min(genset_kw, deficit_kw, fuel_remaining_kwh)
                fuel_remaining_kwh -= from_gen
                genset_kwh_used += from_gen
                deficit_kw -= from_gen

            if deficit_kw > 0:
                unserved_kwh += deficit_kw

    fuel_cost = genset_kwh_used * 0.32 * scenario.fuel_price_multiplier
    outage_damage = unserved_kwh * voll_per_kwh
    total_loss = fuel_cost + outage_damage
    survived = unserved_kwh <= 1e-6

    return {
        "scenario": scenario.name,
        "probability": scenario.probability,
        "outage_hours": scenario.outage_hours,
        "unserved_kwh": unserved_kwh,
        "genset_kwh": genset_kwh_used,
        "total_loss_usd": total_loss,
        "survived": survived,
    }


def run_energy_resilience_suite(json_out: bool = False) -> Dict[str, Any]:
    # Site resilience assets: 450 kW critical facility microgrid
    critical_load_kw = 220.0
    pv_nom_kw = 350.0
    wind_nom_kw = 150.0
    bess_kwh = 1_200.0
    genset_kw = 180.0
    fuel_kwh_equiv = 3_600.0

    scenarios = [
        DisruptionScenario("Nominal Grid / Short 4h Feeder Fault", 0.55, 4, 0.90, 0.85, 1.0),
        DisruptionScenario("Regional Storm (24h Islanding)", 0.25, 24, 0.45, 0.70, 1.15),
        DisruptionScenario("Dunkelflaute + Transmission Delay (72h)", 0.12, 72, 0.18, 0.15, 1.40),
        DisruptionScenario("Extreme Multi-Vector Freeze / Fuel Shock (120h)", 0.08, 120, 0.22, 0.20, 2.10),
    ]

    results = [
        simulate_islanding_survivability(
            critical_load_kw=critical_load_kw,
            pv_nom_kw=pv_nom_kw,
            wind_nom_kw=wind_nom_kw,
            bess_kwh=bess_kwh,
            bess_init_soc=0.85,
            bess_min_soc=0.15,
            genset_kw=genset_kw,
            fuel_kwh_equiv=fuel_kwh_equiv,
            scenario=sc,
        )
        for sc in scenarios
    ]

    eens_kwh = sum(r["probability"] * r["unserved_kwh"] for r in results)
    expected_cost = sum(r["probability"] * r["total_loss_usd"] for r in results)
    survival_prob = sum(r["probability"] for r in results if r["survived"]) * 100.0
    var_90, cvar_90 = compute_cvar([(r["probability"], r["total_loss_usd"]) for r in results], alpha=0.90)
    firm_n_minus_1_kw = genset_kw + (bess_kwh * 0.70 / 4.0)
    n_minus_1_margin_pct = ((firm_n_minus_1_kw - critical_load_kw) / critical_load_kw) * 100.0

    payload: Dict[str, Any] = {
        "scenarios": results,
        "survival_probability_pct": round(survival_prob, 1),
        "eens_kwh": round(eens_kwh, 2),
        "expected_disruption_cost_usd": round(expected_cost, 2),
        "var_90_usd": round(var_90, 2),
        "cvar_90_usd": round(cvar_90, 2),
        "n_minus_1_firm_kw": round(firm_n_minus_1_kw, 1),
        "n_minus_1_margin_pct": round(n_minus_1_margin_pct, 1),
    }
    if json_out:
        print(json.dumps(payload, indent=2))
        return payload

    print("🛡️  [WireBus Energy Resilience Module] Initializing Stochastic Resilience & Outage Suite...")
    print("Projects: RESILIENT (PyPSA-Eur CVaR) | NREL REopt | Sandia PyMDT | PNNL MCOR | MicrogridUP | VOLTTRON")
    print("\n📊 [RESILIENT Two-Stage Stochastic Scenario Matrix]:")
    for r in results:
        status = "SURVIVED ✅" if r["survived"] else f"EENS {r['unserved_kwh']:.1f} kWh ⚠️"
        print(
            f"   ├─ {r['scenario']:<48} | p={r['probability']:.2f} | "
            f"Cost=${r['total_loss_usd']:>9,.2f} | {status}"
        )

    print("\n📈 [Resilience KPIs]:")
    print(f"   ├─ Outage Survival Probability:      {survival_prob:.1f}%")
    print(f"   ├─ Expected Energy Not Served (EENS): {eens_kwh:.2f} kWh/event")
    print(f"   ├─ Expected Disruption Cost:         ${expected_cost:,.2f}")
    print(f"   ├─ Tail Risk VaR(90%) / CVaR(90%):   ${var_90:,.2f} / ${cvar_90:,.2f}")
    print(f"   └─ N-1 Firm Capacity Reserve Margin: {n_minus_1_margin_pct:+.1f}% ({firm_n_minus_1_kw:.0f} kW vs {critical_load_kw:.0f} kW critical load)")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="WireBus Energy Resilience & Outage Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_energy_resilience_suite(json_out=args.json)


if __name__ == "__main__":
    main()
