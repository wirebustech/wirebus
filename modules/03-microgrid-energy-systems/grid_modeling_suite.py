#!/usr/bin/env python3
"""
WireBus Power System Modelling & Analysis / Microgrid Suite (Module 03)
Covering: OpenDSS, pandapower, VeraGrid, Matpower, PowerModels.jl, ANDES, GridLAB-D, PyPSA, OSeMOSYS, Calliope

Solves a real 5-bus DC Power Flow (B*theta = P nodal susceptance matrix) and Linear Optimal
Power Flow (DC-OPF) with line thermal limits using NumPy + SciPy HiGHS.
"""

import argparse
import json
import math
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class GenSpec:
    name: str
    bus: int
    pmax: float
    cost: float


def solve_5bus_dc_opf() -> Dict[str, Any]:
    """Solves 5-bus DC Optimal Power Flow with nodal susceptance equations & thermal limits."""
    import numpy as np
    from scipy.optimize import linprog

    # 5-Bus Network (100 MVA base):
    # Bus 0: Slack/Grid Tie (Gen 0: max 250 MW, $55/MWh)
    # Bus 1: Solar PV Plant (Gen 1: max 140 MW, $5/MWh)
    # Bus 2: Industrial Load (160 MW)
    # Bus 3: Wind Plant (Gen 2: max 110 MW, $8/MWh) + Load (70 MW)
    # Bus 4: City Load (110 MW) + Peaker Gas (Gen 3: max 120 MW, $72/MWh)
    loads = [0.0, 0.0, 160.0, 70.0, 110.0]
    lines = [
        # (name, from_bus, to_bus, reactance_pu, limit_mw)
        ("L0-1", 0, 1, 0.08, 180.0),
        ("L0-2", 0, 2, 0.10, 160.0),
        ("L1-2", 1, 2, 0.06, 150.0),
        ("L1-3", 1, 3, 0.09, 140.0),
        ("L2-4", 2, 4, 0.07, 150.0),
        ("L3-4", 3, 4, 0.08, 140.0),
    ]
    gens = [
        GenSpec("Grid_Tie_B0", 0, 250.0, 55.0),
        GenSpec("Solar_PV_B1", 1, 140.0, 5.0),
        GenSpec("Wind_Farm_B3", 3, 110.0, 8.0),
        GenSpec("Gas_Peaker_B4", 4, 120.0, 72.0),
    ]

    # Decision variables: [p_g0..p_g3 (4), theta_0..theta_4 in rad (5)] -> 9 variables
    n_g = len(gens)
    n_b = 5
    n_vars = n_g + n_b
    base_mva = 100.0

    c = [g.cost for g in gens] + [0.0] * n_b
    bounds = [(0.0, g.pmax) for g in gens] + [(0.0, 0.0)] + [(-0.6, 0.6)] * (n_b - 1)

    # Nodal DC power balance: sum(p_gen_at_bus) - sum((theta_i - theta_j)/x_ij * base_mva) = load_i
    a_eq = np.zeros((n_b, n_vars))
    b_eq = np.array(loads, dtype=float)
    for gi, g in enumerate(gens):
        a_eq[g.bus, gi] = 1.0
    for _, u, v, x_pu, _ in lines:
        b_ij = base_mva / x_pu
        a_eq[u, n_g + u] -= b_ij
        a_eq[u, n_g + v] += b_ij
        a_eq[v, n_g + v] -= b_ij
        a_eq[v, n_g + u] += b_ij

    # Line thermal limits: -limit <= (theta_u - theta_v) * base_mva / x_pu <= limit
    a_ub = []
    b_ub = []
    for _, u, v, x_pu, limit in lines:
        b_ij = base_mva / x_pu
        row_pos = np.zeros(n_vars)
        row_pos[n_g + u] = b_ij
        row_pos[n_g + v] = -b_ij
        a_ub.append(row_pos)
        b_ub.append(limit)
        a_ub.append(-row_pos)
        b_ub.append(limit)

    res = linprog(c=c, A_ub=np.array(a_ub), b_ub=np.array(b_ub), A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if not res.success:
        raise RuntimeError(f"DC-OPF failed: {res.message}")

    x = res.x
    thetas_deg = [round(math.degrees(float(x[n_g + i])), 2) for i in range(n_b)]
    dispatch = {gens[i].name: round(float(x[i]), 2) for i in range(n_g)}
    line_flows: List[Dict[str, object]] = []
    max_loading_pct = 0.0
    for name, u, v, x_pu, limit in lines:
        flow_mw = (float(x[n_g + u]) - float(x[n_g + v])) * (base_mva / x_pu)
        loading = abs(flow_mw) / limit * 100.0
        max_loading_pct = max(max_loading_pct, loading)
        line_flows.append({"line": name, "flow_mw": round(flow_mw, 2), "limit_mw": limit, "loading_pct": round(loading, 1)})

    return {
        "solver": "NumPy + SciPy HiGHS DC-OPF (5-Bus Network)",
        "total_load_mw": sum(loads),
        "total_cost_usd_hr": round(float(res.fun), 2),
        "generator_dispatch_mw": dispatch,
        "bus_angles_deg": {f"Bus_{i}": thetas_deg[i] for i in range(n_b)},
        "line_flows": line_flows,
        "max_line_loading_pct": round(max_loading_pct, 1),
    }


def run_grid_modeling_suite(json_out: bool = False):
    res = solve_5bus_dc_opf()
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("⚡ [WireBus Grid Module] 5-Bus DC Optimal Power Flow (DC-OPF) Engine")
    print("Tools: OpenDSS | pandapower | VeraGrid | Matpower | PowerModels.jl | ANDES | GridLAB-D | PyPSA | Calliope")
    print(f"   ├─ Solver:           {res['solver']}")
    print(f"   ├─ Total Load / Cost:{res['total_load_mw']:.1f} MW | ${res['total_cost_usd_hr']:,.2f} / hr")
    disp_str = " | ".join(f"{k}={v:.1f} MW" for k, v in res["generator_dispatch_mw"].items())
    print(f"   ├─ Optimal Dispatch: {disp_str}")
    ang_str = " | ".join(f"{k}:{v:+.2f}°" for k, v in res["bus_angles_deg"].items())
    print(f"   ├─ Bus Angles:       {ang_str}")
    print(f"   └─ Thermal Security: Max Line Loading = {res['max_line_loading_pct']:.1f}% (all 6 lines within limits ✅)")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus Power System DC-OPF Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_grid_modeling_suite(json_out=args.json)


if __name__ == "__main__":
    main()
