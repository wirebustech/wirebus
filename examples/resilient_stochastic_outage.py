#!/usr/bin/env python3
"""
WireBus Energy Engineering Reference Script
Module 15: RESILIENT-Style Two-Stage Stochastic Microgrid Resilience Optimization

Evaluates candidate battery storage capacities (400 kWh .. 2,400 kWh) across stochastic
weather & grid outage scenarios, balancing annualized CAPEX against expected outage cost
and Conditional Value-at-Risk (CVaR) — inspired by resilient-project.github.io & NREL REopt.
"""

from typing import List, Tuple


SCENARIOS = [
    # (label, probability, outage_hours, renewable_availability)
    ("Short Feeder Fault (6h)", 0.50, 6, 0.80),
    ("Severe Storm Outage (24h)", 0.30, 24, 0.45),
    ("Extended Dunkelflaute (72h)", 0.14, 72, 0.15),
    ("Extreme Multi-Day Grid Collapse (120h)", 0.06, 120, 0.12),
]


def evaluate_bess_sizing(
    bess_kwh: float,
    critical_load_kw: float = 150.0,
    pv_kw: float = 220.0,
    genset_kw: float = 100.0,
    fuel_kwh: float = 2_400.0,
    voll_usd_kwh: float = 15.0,
    bess_capex_kwh: float = 340.0,
    crf: float = 0.096,  # ~7% over 15 years
    risk_aversion_lambda: float = 0.35,
) -> dict:
    """Computes expected cost, CVaR(90%), and risk-adjusted objective for a BESS size."""
    annual_bess_capex = bess_kwh * bess_capex_kwh * crf
    scenario_losses: List[Tuple[float, float]] = []
    expected_eens_kwh = 0.0

    for _, prob, hours, ren_avail in SCENARIOS:
        soc = bess_kwh * 0.80
        min_soc = bess_kwh * 0.10
        fuel = fuel_kwh
        unserved = 0.0
        gen_used = 0.0

        for h in range(hours):
            hod = h % 24
            solar_shape = max(0.0, 1.0 - abs(hod - 12) / 6.0) if 6 <= hod <= 18 else 0.0
            gen_ren = pv_kw * solar_shape * ren_avail
            net = gen_ren - critical_load_kw

            if net >= 0:
                soc = min(bess_kwh, soc + net * 0.92)
            else:
                need = -net
                from_bess = min(max(0.0, soc - min_soc), need)
                soc -= from_bess
                need -= from_bess

                if need > 0 and fuel > 0:
                    from_gen = min(genset_kw, need, fuel)
                    fuel -= from_gen
                    gen_used += from_gen
                    need -= from_gen

                if need > 0:
                    unserved += need

        loss = unserved * voll_usd_kwh + gen_used * 0.35
        scenario_losses.append((prob, loss))
        expected_eens_kwh += prob * unserved

    expected_loss = sum(p * l for p, l in scenario_losses)

    # CVaR at alpha = 0.90 (worst 10% tail)
    ordered = sorted(scenario_losses, key=lambda x: x[1], reverse=True)
    rem = 0.10
    tail_sum = 0.0
    for prob, loss in ordered:
        if rem <= 0:
            break
        take = min(prob, rem)
        tail_sum += take * loss
        rem -= take
    cvar_90 = tail_sum / 0.10

    risk_adjusted_total = annual_bess_capex + (1.0 - risk_aversion_lambda) * expected_loss + risk_aversion_lambda * cvar_90
    return {
        "bess_kwh": bess_kwh,
        "annual_capex": annual_bess_capex,
        "expected_loss": expected_loss,
        "cvar_90": cvar_90,
        "eens_kwh": expected_eens_kwh,
        "objective": risk_adjusted_total,
    }


def main():
    print("🛡️  [WireBus Resilience Example] RESILIENT Two-Stage Stochastic BESS Sizing (CVaR lambda=0.35)")
    candidates = [400.0, 800.0, 1_200.0, 1_600.0, 2_000.0, 2_400.0]
    results = [evaluate_bess_sizing(size) for size in candidates]
    best = min(results, key=lambda r: r["objective"])

    print(f"\n{'BESS (kWh)':>10} | {'Ann. CAPEX':>11} | {'Exp. Loss':>11} | {'CVaR(90%)':>11} | {'EENS (kWh)':>10} | {'Risk-Adj Obj':>12}")
    print("-" * 80)
    for r in results:
        marker = "  <-- OPTIMAL" if r["bess_kwh"] == best["bess_kwh"] else ""
        print(
            f"{r['bess_kwh']:>10,.0f} | ${r['annual_capex']:>10,.0f} | ${r['expected_loss']:>10,.0f} | "
            f"${r['cvar_90']:>10,.0f} | {r['eens_kwh']:>10,.1f} | ${r['objective']:>11,.0f}{marker}"
        )


if __name__ == "__main__":
    main()
