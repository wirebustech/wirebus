#!/usr/bin/env python3
"""
WireBus Linux Foundation Energy (LF Energy) Suite (Module 10)
Covering: GridAPPS-D, OpenSTEF, PowerGridModel, OperatorFabric, Assume, and openEEmeter

Runs (1) a PowerGridModel-style 10-node radial distribution backward/forward voltage sweep
and (2) an OpenSTEF-style linear regression 24h day-ahead load forecaster (NumPy OLS)
evaluating live MAPE (%) and RMSE (kW).
"""

import argparse
import json
import math
from typing import Any, Dict, List


def run_radial_feeder_sweep() -> Dict[str, Any]:
    """Backward/Forward Sweep power flow on a 10-node 12.47 kV radial feeder."""
    v_nom = 12_470.0 / math.sqrt(3.0)  # phase voltage (V)
    r_seg = 0.28  # ohm per segment
    x_seg = 0.36  # ohm per segment
    # Per-phase loads (kW, kVAR) at nodes 1..10
    p_loads = [120.0 + 18.0 * (i % 3) for i in range(10)]
    q_loads = [p * 0.32 for p in p_loads]

    voltages: List[complex] = [complex(v_nom)] * 11
    total_loss_kw = 0.0
    for _ in range(8):
        # Backward sweep: accumulate branch currents
        i_branch = [0.0j] * 10
        for n in range(9, -1, -1):
            s_node = complex(p_loads[n] * 1000.0, q_loads[n] * 1000.0)
            i_load = (s_node / voltages[n + 1]).conjugate()
            i_branch[n] = i_load + (i_branch[n + 1] if n < 9 else 0.0j)
        # Forward sweep: update node voltages
        total_loss_kw = 0.0
        for n in range(10):
            z = complex(r_seg, x_seg)
            voltages[n + 1] = voltages[n] - i_branch[n] * z
            total_loss_kw += (abs(i_branch[n]) ** 2) * r_seg * 3.0 / 1000.0

    min_v_pu = min(abs(v) for v in voltages) / v_nom
    return {
        "nodes": 10,
        "substation_v_pu": 1.0,
        "min_feeder_v_pu": round(min_v_pu, 4),
        "ansi_c84_1_compliant": min_v_pu >= 0.95,
        "three_phase_losses_kw": round(total_loss_kw, 2),
    }


def run_openstef_load_forecast() -> Dict[str, object]:
    """Fits a harmonic + temperature OLS forecaster on 7 days and tests on a 24h day-ahead window."""
    import numpy as np

    def synth_series(total_hours: int):
        x_rows = []
        y_vals = []
        for t in range(total_hours):
            hod = t % 24
            temp = 20.0 + 7.0 * math.sin(2.0 * math.pi * (hod - 9) / 24.0) + 1.8 * math.cos(t / 30.0)
            s1, c1 = math.sin(2.0 * math.pi * hod / 24.0), math.cos(2.0 * math.pi * hod / 24.0)
            s2, c2 = math.sin(4.0 * math.pi * hod / 24.0), math.cos(4.0 * math.pi * hod / 24.0)
            x_rows.append([1.0, s1, c1, s2, c2, temp])
            # Deterministic physical load + small high-frequency residual
            load = 420.0 - 95.0 * c1 - 45.0 * s1 + 32.0 * c2 + 8.5 * temp + 6.5 * math.sin(t * 0.7)
            y_vals.append(load)
        return np.array(x_rows), np.array(y_vals)

    x_all, y_all = synth_series(192)  # 7 days train + 1 day test
    x_tr, y_tr = x_all[:168], y_all[:168]
    x_te, y_te = x_all[168:], y_all[168:]

    beta, _, _, _ = np.linalg.lstsq(x_tr, y_tr, rcond=None)
    preds = x_te @ beta
    mape = float(np.mean(np.abs((y_te - preds) / y_te)) * 100.0)
    rmse = float(np.sqrt(np.mean((y_te - preds) ** 2)))
    return {
        "train_hours": 168,
        "forecast_horizon_hours": 24,
        "mape_pct": round(mape, 2),
        "rmse_kw": round(rmse, 2),
        "peak_forecast_kw": round(float(np.max(preds)), 1),
    }


def run_lf_energy_suite(json_out: bool = False):
    feeder = run_radial_feeder_sweep()
    forecast = run_openstef_load_forecast()
    res = {"power_grid_model_feeder": feeder, "openstef_forecast": forecast}
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    print("🌐 [WireBus LF Energy Module] Radial Feeder Sweep & OpenSTEF Load Forecaster")
    print("Projects: GridAPPS-D | OpenSTEF | PowerGridModel | OperatorFabric | openEEmeter")
    print(f"   ├─ PowerGridModel 10-Node Sweep: Min Voltage={feeder['min_feeder_v_pu']:.4f} pu (ANSI >=0.95: {'PASS ✅' if feeder['ansi_c84_1_compliant'] else 'FAIL ❌'}) | Losses={feeder['three_phase_losses_kw']:.2f} kW")
    print(f"   └─ OpenSTEF 24h Load Forecast:   MAPE={forecast['mape_pct']:.2f}% | RMSE={forecast['rmse_kw']:.2f} kW | Forecast Peak={forecast['peak_forecast_kw']:.1f} kW ✅")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus LF Energy Feeder & Load Forecast Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_lf_energy_suite(json_out=args.json)


if __name__ == "__main__":
    main()
