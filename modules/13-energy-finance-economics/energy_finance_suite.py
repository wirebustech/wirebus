#!/usr/bin/env python3
"""
WireBus Energy Finance, Techno-Economics & PPA Suite (Module 13)
Covering: pyPPA, NREL PySAM Financials, levelisedcost, PyThermoNomics, lazard_lcoe, and OpenPyTEA

Calculates LCOE ($/MWh), 25-year DCF NPV, IRR (via bisection), simple payback, and
project debt service coverage ratio (DSCR) for utility-scale renewable PPAs.
"""

import argparse
import json
from typing import Dict, List


def calculate_lcoe(capex: float, opex_annual: float, annual_gen_mwh: float, discount_rate: float, lifetime_years: int = 25, degradation: float = 0.005) -> float:
    """Calculates Levelized Cost of Energy ($/MWh)."""
    total_discounted_costs = capex
    total_discounted_energy = 0.0
    for year in range(1, lifetime_years + 1):
        gen_year = annual_gen_mwh * ((1.0 - degradation) ** (year - 1))
        df = (1.0 + discount_rate) ** year
        total_discounted_costs += opex_annual / df
        total_discounted_energy += gen_year / df
    return total_discounted_costs / total_discounted_energy if total_discounted_energy > 0 else 0.0


def compute_irr(cashflows: List[float]) -> float:
    """Computes Internal Rate of Return (IRR) via deterministic bisection."""
    def npv_at(r: float) -> float:
        return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cashflows))

    lo, hi = -0.20, 1.00
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if npv_at(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def evaluate_ppa_project(
    capex: float = 18_000_000.0,
    opex_annual: float = 250_000.0,
    annual_gen_mwh: float = 35_000.0,
    discount_rate: float = 0.065,
    ppa_price_mwh: float = 56.0,
    lifetime_years: int = 25,
    degradation: float = 0.005,
) -> Dict[str, object]:
    """Runs full 25-year DCF financial evaluation (LCOE, NPV, IRR, Payback, DSCR)."""
    lcoe = calculate_lcoe(capex, opex_annual, annual_gen_mwh, discount_rate, lifetime_years, degradation)
    cashflows = [-capex]
    npv = -capex
    cum_cf = -capex
    payback_yr = None

    for y in range(1, lifetime_years + 1):
        gen = annual_gen_mwh * ((1.0 - degradation) ** (y - 1))
        cf = gen * ppa_price_mwh - opex_annual
        cashflows.append(cf)
        npv += cf / ((1.0 + discount_rate) ** y)
        cum_cf += cf
        if payback_yr is None and cum_cf >= 0:
            payback_yr = y

    irr_pct = compute_irr(cashflows) * 100.0
    # 70% debt financing at 5.5% over 15 years for Year-1 DSCR check
    debt = 0.70 * capex
    r_d = 0.055
    annual_debt_service = debt * (r_d * (1.0 + r_d) ** 15) / (((1.0 + r_d) ** 15) - 1.0)
    dscr_yr1 = cashflows[1] / annual_debt_service if annual_debt_service > 0 else 0.0

    return {
        "capex_usd": capex,
        "ppa_price_usd_mwh": ppa_price_mwh,
        "wacc_pct": round(discount_rate * 100.0, 2),
        "lcoe_usd_mwh": round(lcoe, 2),
        "ppa_margin_usd_mwh": round(ppa_price_mwh - lcoe, 2),
        "npv_usd": round(npv, 2),
        "irr_pct": round(irr_pct, 2),
        "simple_payback_years": payback_yr,
        "year1_dscr": round(dscr_yr1, 2),
        "bankable": npv > 0 and dscr_yr1 >= 1.20,
    }


def run_energy_finance_suite(capex: float = 18_000_000.0, ppa: float = 56.0, wacc: float = 0.065, json_out: bool = False):
    res = evaluate_ppa_project(capex=capex, ppa_price_mwh=ppa, discount_rate=wacc)
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("💰 [WireBus Energy Finance Module] DCF, LCOE, IRR & DSCR Bankability Engine")
    print("Repos: pyPPA | NREL PySAM Financials | levelisedcost | PyThermoNomics | OpenPyTEA")
    print(f"   ├─ LCOE / PPA Tariff: ${res['lcoe_usd_mwh']:.2f}/MWh vs ${res['ppa_price_usd_mwh']:.2f}/MWh (Margin {res['ppa_margin_usd_mwh']:+.2f}/MWh)")
    print(f"   ├─ 25-Yr NPV / IRR:   NPV = ${res['npv_usd']:,.2f} | IRR = {res['irr_pct']:.2f}% (WACC {res['wacc_pct']:.1f}%)")
    print(f"   └─ Debt & Payback:    Year-1 DSCR = {res['year1_dscr']:.2f}x | Payback = {res['simple_payback_years']} yrs | Bankable: {'YES ✅' if res['bankable'] else 'NO ⚠️'}")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus Energy Finance & PPA Bankability Suite")
    parser.add_argument("--capex", type=float, default=18_000_000.0, help="Project CAPEX in USD")
    parser.add_argument("--ppa", type=float, default=56.0, help="PPA tariff in USD/MWh")
    parser.add_argument("--wacc", type=float, default=0.065, help="Discount rate / WACC (decimal)")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_energy_finance_suite(capex=max(1000.0, args.capex), ppa=max(1.0, args.ppa), wacc=max(0.01, args.wacc), json_out=args.json)


if __name__ == "__main__":
    main()
