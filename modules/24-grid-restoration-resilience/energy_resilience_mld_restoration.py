#!/usr/bin/env python3
"""
WireBus Domain Script — Energy Resilience (Maximum Load Delivery & N-k Restoration)
GitHub Upstream Ecosystem:
  - lanl-ansi/PowerModelsRestoration.jl (Maximum Load Delivery under N-k grid damage)
  - lanl-ansi/PowerModelsONM.jl         (Networked Microgrid optimal restoration)
  - grid2op/grid2op                     (RTE L2RPN real-time contingency management)
  - NatLabRockies/REopt.jl              (Julia microgrid outage resilience optimization)
  - Total-RD/pymgrid                    (Modular microgrid control & islanding)
  - resilient-project/resilient-project.github.io (Multi-vector stochastic resilience)

Solves a priority-weighted Maximum Load Delivery (MLD) restoration LP for a 4-bus
networked microgrid experiencing an N-2 transmission tie + line outage, and computes
the trapezoid resilience recovery integral across a 12-hour restoration timeline.
"""

import argparse
import json
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class LoadSpec:
    name: str
    demand_kw: float
    weight: float


def solve_mld_restoration() -> Dict[str, Any]:
    """Solves priority-weighted Maximum Load Delivery under an N-2 line outage."""
    # Buses: Bus1 (Substation - LOST), Bus2 (Hospital Microgrid), Bus3 (Water Plant), Bus4 (Commercial Park)
    # Loads (kW) & criticality weights (PowerModelsRestoration MLD formulation)
    loads: List[LoadSpec] = [
        LoadSpec("Bus2_Hospital_Tier1", 320.0, 100.0),
        LoadSpec("Bus3_Water_Tier1", 180.0, 90.0),
        LoadSpec("Bus4_Commercial_Tier3", 350.0, 15.0),
    ]
    # Post-damage surviving networked DER capacity (kW) & intact tie-line limit (Bus2 <-> Bus3: 240 kW, Bus3 <-> Bus4: 150 kW)
    der_bus2_cap = 420.0  # Solar + BESS + Hospital Genset
    der_bus3_cap = 110.0  # Water Plant Biogas CHP
    der_bus4_cap = 140.0  # Commercial PV + BESS
    tie_2_3_limit = 240.0
    tie_3_4_limit = 150.0

    # Variables: [g2, g3, g4, s2, s3, s4, f23, f34]
    # Maximize sum(weight_i * served_i) - 0.01 * sum(g_i) -> minimize negative
    try:
        from scipy.optimize import linprog

        c = [0.01, 0.01, 0.01, -100.0, -90.0, -15.0, 0.0, 0.0]
        bounds = [
            (0.0, der_bus2_cap),
            (0.0, der_bus3_cap),
            (0.0, der_bus4_cap),
            (0.0, loads[0].demand_kw),
            (0.0, loads[1].demand_kw),
            (0.0, loads[2].demand_kw),
            (-tie_2_3_limit, tie_2_3_limit),
            (-tie_3_4_limit, tie_3_4_limit),
        ]
        # Nodal power balance equations:
        # Bus2: g2 - s2 - f23 = 0
        # Bus3: g3 - s3 + f23 - f34 = 0
        # Bus4: g4 - s4 + f34 = 0
        a_eq = [
            [1.0, 0.0, 0.0, -1.0, 0.0, 0.0, -1.0, 0.0],
            [0.0, 1.0, 0.0, 0.0, -1.0, 0.0, 1.0, -1.0],
            [0.0, 0.0, 1.0, 0.0, 0.0, -1.0, 0.0, 1.0],
        ]
        b_eq = [0.0, 0.0, 0.0]

        res = linprog(c=c, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
        if res.success:
            x = res.x
            served = [round(float(x[3]), 1), round(float(x[4]), 1), round(float(x[5]), 1)]
            gen = [round(float(x[0]), 1), round(float(x[1]), 1), round(float(x[2]), 1)]
            flows = {"f_bus2_to_bus3_kw": round(float(x[6]), 1), "f_bus3_to_bus4_kw": round(float(x[7]), 1)}
            solver = "SciPy HiGHS LP (PowerModelsRestoration MLD)"
        else:
            raise RuntimeError("LP infeasible")
    except Exception:
        # Deterministic fallback prioritizing Tier-1 loads
        s2 = min(loads[0].demand_kw, der_bus2_cap)
        export_2_3 = min(tie_2_3_limit, der_bus2_cap - s2)
        s3 = min(loads[1].demand_kw, der_bus3_cap + export_2_3)
        export_3_4 = min(tie_3_4_limit, max(0.0, der_bus3_cap + export_2_3 - s3))
        s4 = min(loads[2].demand_kw, der_bus4_cap + export_3_4)
        served = [round(s2, 1), round(s3, 1), round(s4, 1)]
        gen = [round(s2 + export_2_3, 1), round(min(der_bus3_cap, s3 - export_2_3 + export_3_4), 1), round(min(der_bus4_cap, s4), 1)]
        flows = {"f_bus2_to_bus3_kw": round(export_2_3, 1), "f_bus3_to_bus4_kw": round(export_3_4, 1)}
        solver = "Pure-Python Priority MLD Fallback"

    total_demand = sum(l.demand_kw for l in loads)
    total_served = sum(served)
    crit_demand = loads[0].demand_kw + loads[1].demand_kw
    crit_served = served[0] + served[1]

    # 12-hour trapezoid resilience recovery index (0h fault -> 2h networked islanding -> 8h partial repair -> 12h full)
    timeline_service_ratio = [1.0, 0.35, total_served / total_demand, total_served / total_demand, 0.88, 0.94, 1.0]
    resilience_index_pct = (sum(timeline_service_ratio) / len(timeline_service_ratio)) * 100.0

    return {
        "solver": solver,
        "contingency": "N-2 (Substation Incomer + Feeder Tie 1-4 Lost)",
        "load_results": [
            {
                "load": loads[i].name,
                "demand_kw": loads[i].demand_kw,
                "served_kw": served[i],
                "served_pct": round((served[i] / loads[i].demand_kw) * 100.0, 1),
            }
            for i in range(len(loads))
        ],
        "der_dispatch_kw": {"Bus2_DER": gen[0], "Bus3_CHP": gen[1], "Bus4_DER": gen[2]},
        "networked_tie_flows": flows,
        "critical_tier1_served_pct": round((crit_served / crit_demand) * 100.0, 1),
        "total_load_served_pct": round((total_served / total_demand) * 100.0, 1),
        "trapezoid_resilience_index_pct": round(resilience_index_pct, 1),
    }


def main():
    parser = argparse.ArgumentParser(description="WireBus Energy Resilience — MLD & Networked Microgrid Restoration")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()

    res = solve_mld_restoration()
    if args.json:
        print(json.dumps(res, indent=2))
        return

    print("🛡️  [WireBus Energy Resilience] Maximum Load Delivery (MLD) & Networked Microgrid Restoration")
    print("GitHub Ecosystem: PowerModelsRestoration.jl | PowerModelsONM.jl | Grid2Op | REopt.jl | RESILIENT")
    print(f"   ├─ Contingency: {res['contingency']} | Solver: {res['solver']}")
    for lr in res["load_results"]:
        print(f"   ├─ {lr['load']:<24}: Served {lr['served_kw']:5.1f} / {lr['demand_kw']:5.1f} kW ({lr['served_pct']:5.1f}%)")
    print(f"   ├─ Networked Tie Flows:    Bus2->Bus3 = {res['networked_tie_flows']['f_bus2_to_bus3_kw']:.1f} kW | Bus3->Bus4 = {res['networked_tie_flows']['f_bus3_to_bus4_kw']:.1f} kW")
    print(f"   └─ Resilience KPIs:        Tier-1 Critical={res['critical_tier1_served_pct']:.1f}% | Total={res['total_load_served_pct']:.1f}% | Recovery Index={res['trapezoid_resilience_index_pct']:.1f}% ✅")


if __name__ == "__main__":
    main()
