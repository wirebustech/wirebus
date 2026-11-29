#!/usr/bin/env python3
"""
WireBus Domain Script — Renewable Energy (Wind Wake Steering & PV Degradation Analysis)
GitHub Upstream Ecosystem:
  - NREL/floris                     (Wind farm wake modeling & yaw wake steering control)
  - NatLabRockies/rdtools           (Reproducible PV Year-on-Year degradation & soiling rates)
  - NatLabRockies/solar-data-tools  (Statistical PV telemetry quality & clear-sky filtering)
  - NatLabRockies/PVDegradationTools (Physical PV degradation & uncertainty modeling)

Runs (1) a Jensen/Gaussian wind-farm wake & yaw wake-steering simulation across an
inline turbine row, and (2) an RdTools-style Year-on-Year (YoY) median PV degradation
estimator over 5 years of monthly performance-ratio telemetry.
"""

import argparse
import json
import math
import statistics
from typing import Dict, List


def simulate_wind_wake_steering(
    n_turbines: int = 5,
    rotor_diameter_m: float = 126.0,
    spacing_d: float = 7.0,
    freestream_ms: float = 9.5,
    ct_base: float = 0.78,
    wake_expansion_k: float = 0.04,
    yaw_angles_deg: List[float] | None = None,
) -> Dict[str, object]:
    """Computes FLORIS-inspired Jensen wake velocity deficits and yaw wake-steering AEP gain."""
    rho = 1.225
    area = math.pi * (rotor_diameter_m / 2.0) ** 2
    cp_base = 0.45

    def eval_row(yaws: List[float]) -> List[float]:
        powers_kw: List[float] = []
        velocities: List[float] = []
        for i in range(n_turbines):
            # Sum-of-squares wake deficit superposition from all upstream turbines
            sq_deficit = 0.0
            for j in range(i):
                dx = (i - j) * spacing_d * rotor_diameter_m
                yaw_rad = math.radians(yaws[j])
                ct_eff = ct_base * (math.cos(yaw_rad) ** 2)
                # Lateral wake deflection from upstream yaw steering reduces rotor overlap
                deflection_factor = max(0.25, math.cos(2.2 * yaw_rad))
                wake_radius = (rotor_diameter_m / 2.0) + wake_expansion_k * dx
                deficit = (1.0 - math.sqrt(max(0.0, 1.0 - ct_eff))) * ((rotor_diameter_m / (2.0 * wake_radius)) ** 2) * deflection_factor
                sq_deficit += deficit ** 2
            u_eff = freestream_ms * max(0.2, 1.0 - math.sqrt(sq_deficit))
            velocities.append(u_eff)
            # Power scales with cos^1.88(yaw) per empirical wind-tunnel / FLORIS curve
            p_kw = 0.5 * rho * area * cp_base * (u_eff ** 3) * (math.cos(math.radians(yaws[i])) ** 1.88) / 1000.0
            powers_kw.append(round(min(5_000.0, p_kw), 1))
        return powers_kw

    baseline_yaws = [0.0] * n_turbines
    steered_yaws = yaw_angles_deg if yaw_angles_deg else [18.0, 14.0, 10.0, 6.0, 0.0][:n_turbines]
    if len(steered_yaws) < n_turbines:
        steered_yaws.extend([0.0] * (n_turbines - len(steered_yaws)))

    base_powers = eval_row(baseline_yaws)
    steered_powers = eval_row(steered_yaws)
    base_total = sum(base_powers)
    steered_total = sum(steered_powers)
    gain_pct = ((steered_total - base_total) / base_total) * 100.0 if base_total > 0 else 0.0

    return {
        "turbines": n_turbines,
        "freestream_ms": freestream_ms,
        "baseline_powers_kw": base_powers,
        "steered_powers_kw": steered_powers,
        "baseline_total_kw": round(base_total, 1),
        "steered_total_kw": round(steered_total, 1),
        "wake_steering_gain_pct": round(gain_pct, 2),
    }


def estimate_pv_yoy_degradation(years: int = 5, true_deg_pct_yr: float = -0.68) -> Dict[str, object]:
    """Implements RdTools Year-on-Year (YoY) median slope PV degradation estimation."""
    # Deterministic 5-year monthly performance ratio series with seasonal oscillation + mild soiling
    pr_series: List[float] = []
    for y in range(years):
        for m in range(12):
            t_years = y + m / 12.0
            seasonal = 0.018 * math.cos(2.0 * math.pi * (m - 5) / 12.0)
            soiling = -0.012 if m in (6, 7, 8) else 0.0
            pr = 0.845 * (1.0 + (true_deg_pct_yr / 100.0) * t_years) + seasonal + soiling
            pr_series.append(pr)

    # YoY pairwise relative slopes between identical calendar months (t and t + 12)
    yoy_rates_pct: List[float] = []
    for idx in range(len(pr_series) - 12):
        pr_now = pr_series[idx]
        pr_next = pr_series[idx + 12]
        if pr_now > 0:
            yoy_rates_pct.append(((pr_next - pr_now) / pr_now) * 100.0)

    median_rd = statistics.median(yoy_rates_pct)
    iqr = statistics.quantiles(yoy_rates_pct, n=4)
    return {
        "years_analyzed": years,
        "months_samples": len(pr_series),
        "yoy_pairs": len(yoy_rates_pct),
        "estimated_degradation_pct_yr": round(median_rd, 3),
        "iqr_band_pct_yr": [round(iqr[0], 3), round(iqr[2], 3)],
        "projected_25yr_retention_pct": round(((1.0 + median_rd / 100.0) ** 25) * 100.0, 1),
    }


def main():
    parser = argparse.ArgumentParser(description="WireBus Renewable Energy Wake & PV Degradation Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()

    wake = simulate_wind_wake_steering()
    pv_deg = estimate_pv_yoy_degradation()
    payload = {"wind_wake_floris": wake, "pv_degradation_rdtools": pv_deg}

    if args.json:
        print(json.dumps(payload, indent=2))
        return

    print("☀️💨 [WireBus Renewable Energy] FLORIS Wind Wake Steering & RdTools PV Degradation")
    print("GitHub Ecosystem: NREL/floris | NatLabRockies/rdtools | solar-data-tools | PVDegradationTools")
    print("\n💨 [FLORIS-Style 5-Turbine Wake Steering (v=9.5 m/s, 7D spacing)]:")
    print(f"   ├─ Baseline Row Output (0° yaw):   {wake['baseline_total_kw']:,.1f} kW {wake['baseline_powers_kw']}")
    print(f"   ├─ Yaw-Steered Output:             {wake['steered_total_kw']:,.1f} kW {wake['steered_powers_kw']}")
    print(f"   └─ Net Wake-Steering Farm Gain:    +{wake['wake_steering_gain_pct']:.2f}% ✅")

    print("\n☀️  [RdTools Year-on-Year (YoY) PV Degradation Analysis (5-Year Telemetry)]:")
    print(f"   ├─ Median Degradation Rate (Rd):   {pv_deg['estimated_degradation_pct_yr']:+.3f} %/yr (IQR {pv_deg['iqr_band_pct_yr'][0]:+.3f}%..{pv_deg['iqr_band_pct_yr'][1]:+.3f}%)")
    print(f"   └─ 25-Year Projected Capacity:     {pv_deg['projected_25yr_retention_pct']:.1f}% of nameplate ✅")


if __name__ == "__main__":
    main()
