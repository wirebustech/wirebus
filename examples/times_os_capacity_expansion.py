#!/usr/bin/env python3
"""
WireBus Energy Engineering Reference Script
Module 16: TIMES-OS Style .DD Parameter Parser & GAMS-Free Capacity Expansion LP

Demonstrates parsing TIMES Data Definition (.DD) parameter tables and solving a
least-cost Reference Energy System (RES) LP using HiGHS via SciPy (or pure-Python fallback)
without requiring a proprietary GAMS license — aligned with kanors-emr/TIMES-OS.
"""

import re
from typing import Dict


SAMPLE_TIMES_DD = """
* Sample TIMES-OS Reference Energy System (.DD excerpt)
PARAMETER NCAP_COST 'Investment cost ($/kW)' /
  REG1.2030.ELC_PV_UTL.USD 780
  REG1.2030.ELC_WND_ON.USD 1180
  REG1.2030.ELC_BESS_4H.USD 980
  REG1.2030.ELC_CCGT.USD 1050
/;
PARAMETER ACT_COST 'Variable O&M + fuel ($/MWh)' /
  REG1.2030.ELC_PV_UTL.USD 0.5
  REG1.2030.ELC_WND_ON.USD 1.0
  REG1.2030.ELC_BESS_4H.USD 3.5
  REG1.2030.ELC_CCGT.USD 44.0
/;
PARAMETER NCAP_AF 'Annual availability / capacity factor' /
  REG1.2030.ELC_PV_UTL.ANNUAL 0.25
  REG1.2030.ELC_WND_ON.ANNUAL 0.39
  REG1.2030.ELC_BESS_4H.ANNUAL 0.22
  REG1.2030.ELC_CCGT.ANNUAL 0.80
/;
PARAMETER ENV_ACT 'CO2 intensity (tCO2/MWh)' /
  REG1.2030.ELC_PV_UTL.CO2 0.00
  REG1.2030.ELC_WND_ON.CO2 0.00
  REG1.2030.ELC_BESS_4H.CO2 0.00
  REG1.2030.ELC_CCGT.CO2 0.37
/;
"""


def parse_times_dd(dd_text: str) -> Dict[str, Dict[str, float]]:
    """Parses PARAMETER blocks from a TIMES-OS .DD file into nested dictionaries."""
    tables: Dict[str, Dict[str, float]] = {}
    block_pattern = re.compile(r"PARAMETER\s+(\w+)[^\n]*/\s*\n(.*?)\n\s*/;", re.DOTALL)
    for param_name, body in block_pattern.findall(dd_text):
        entries: Dict[str, float] = {}
        for raw_line in body.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("*"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                key_tokens = parts[0].split(".")
                tech = key_tokens[2] if len(key_tokens) >= 3 else parts[0]
                entries[tech] = float(parts[1])
        tables[param_name] = entries
    return tables


def main():
    print("🗺️  [WireBus TIMES-OS Example] Parsing TIMES .DD Tables & Solving GAMS-Free RES LP...")
    tables = parse_times_dd(SAMPLE_TIMES_DD)
    techs = sorted(tables["NCAP_COST"].keys())

    demand_mwh = 25_000_000.0  # 25 TWh regional electricity demand
    co2_cap_ton = 2_000_000.0  # 2.0 MtCO2 ceiling
    max_mw = {"ELC_PV_UTL": 7_000.0, "ELC_WND_ON": 5_500.0, "ELC_BESS_4H": 2_000.0, "ELC_CCGT": 6_000.0}
    crf = 0.078  # ~6% over 25 years

    lcoe = {}
    for t in techs:
        af = tables["NCAP_AF"][t]
        fixed_mwh = (tables["NCAP_COST"][t] * crf * 1000.0) / (af * 8760.0)
        lcoe[t] = fixed_mwh + tables["ACT_COST"][t]

    print("\n📄 [Parsed TIMES .DD Process Economics]:")
    for t in techs:
        print(
            f"   ├─ {t:<14} | CAPEX=${tables['NCAP_COST'][t]:>6.0f}/kW | AF={tables['NCAP_AF'][t]:.2f} | "
            f"CO2={tables['ENV_ACT'][t]:.2f} t/MWh | LCOE=${lcoe[t]:.2f}/MWh"
        )

    try:
        from scipy.optimize import linprog

        c = [lcoe[t] for t in techs]
        bounds = [(0.0, max_mw[t] * tables["NCAP_AF"][t] * 8760.0) for t in techs]
        a_ub = [
            [-1.0 for _ in techs],
            [tables["ENV_ACT"][t] for t in techs],
        ]
        b_ub = [-demand_mwh, co2_cap_ton]
        res = linprog(c=c, A_ub=a_ub, b_ub=b_ub, bounds=bounds, method="highs")
        if res.success:
            print(f"\n✅ [HiGHS LP Optimal Solution] Total Annualized Cost = ${res.fun / 1e6:,.2f}M")
            for i, t in enumerate(techs):
                gen_twh = res.x[i] / 1e6
                cap_mw = res.x[i] / (tables["NCAP_AF"][t] * 8760.0)
                print(f"   ├─ {t:<14} -> Built Capacity: {cap_mw:>7,.1f} MW | Generation: {gen_twh:>5.2f} TWh")
            return
    except ImportError:
        pass

    print("\nℹ️  SciPy/HiGHS unavailable; running deterministic merit-order RES dispatch fallback...")
    remaining = demand_mwh
    rem_co2 = co2_cap_ton
    for t in sorted(techs, key=lambda x: lcoe[x]):
        cap_gen = max_mw[t] * tables["NCAP_AF"][t] * 8760.0
        if tables["ENV_ACT"][t] > 0:
            cap_gen = min(cap_gen, rem_co2 / tables["ENV_ACT"][t])
        gen = min(remaining, cap_gen)
        remaining -= gen
        rem_co2 -= gen * tables["ENV_ACT"][t]
        print(f"   ├─ {t:<14} -> Generation: {gen / 1e6:>5.2f} TWh (LCOE ${lcoe[t]:.2f}/MWh)")


if __name__ == "__main__":
    main()
