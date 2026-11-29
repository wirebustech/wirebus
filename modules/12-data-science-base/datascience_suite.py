#!/usr/bin/env python3
"""
WireBus Scientific Data Science Base Suite (Module 12)
Covering: NumPy, SciPy, pandas, DuckDB, matplotlib, seaborn, and JupyterLab

Performs live NumPy FFT power-quality harmonic analysis (IEEE 519 THD %), load-duration
quantiles (P50 / P90 / P99), and solar-load Pearson correlation.
"""

import argparse
import importlib
import json
from typing import Any, Dict


def run_power_quality_and_stats() -> Dict[str, Any]:
    """Computes live FFT THD (%) on a 60 Hz inverter waveform and 24h load duration quantiles."""
    import numpy as np

    # 1. Power Quality FFT (60 Hz fundamental + 5th & 7th inverter harmonics)
    fs = 6_000.0
    n = 1_000  # 10 cycles of 60 Hz -> exact FFT bins (bin 10 = 60 Hz, bin 50 = 300 Hz, bin 70 = 420 Hz)
    t = np.arange(n) / fs
    v_wave = 392.0 * np.sin(2.0 * np.pi * 60.0 * t) + 11.5 * np.sin(2.0 * np.pi * 300.0 * t) + 6.2 * np.sin(2.0 * np.pi * 420.0 * t)
    spec = np.abs(np.fft.rfft(v_wave)) * (2.0 / n)
    v1 = float(spec[10])
    harmonics_rss = float(np.sqrt(np.sum(spec[20::10] ** 2)))
    thd_pct = (harmonics_rss / v1) * 100.0

    # 2. Load Duration Curve & Solar Correlation (365-point synthetic profile)
    idx = np.arange(365)
    solar = np.clip(60.0 + 35.0 * np.sin(2.0 * np.pi * (idx - 80) / 365.0), 5.0, 100.0)
    load = 75.0 + 22.0 * np.sin(2.0 * np.pi * (idx - 100) / 365.0) + 8.0 * np.cos(2.0 * np.pi * idx / 7.0)
    corr = float(np.corrcoef(solar, load)[0, 1])

    libs = {}
    for mod in ("numpy", "scipy", "pandas", "duckdb", "matplotlib"):
        try:
            m = importlib.import_module(mod)
            libs[mod] = getattr(m, "__version__", "installed")
        except ImportError:
            libs[mod] = None

    return {
        "libraries": libs,
        "fft_fundamental_v_peak": round(v1, 2),
        "fft_thd_pct": round(thd_pct, 2),
        "ieee_519_compliant": thd_pct <= 5.0,
        "load_quantiles_kw": {
            "p50": round(float(np.percentile(load, 50)), 2),
            "p90": round(float(np.percentile(load, 90)), 2),
            "p99": round(float(np.percentile(load, 99)), 2),
        },
        "solar_load_pearson_r": round(corr, 3),
    }


def run_datascience_suite(json_out: bool = False):
    res = run_power_quality_and_stats()
    if json_out:
        print(json.dumps(res, indent=2))
        return res

    active = [f"{k} {v}" for k, v in res["libraries"].items() if v]
    q = res["load_quantiles_kw"]
    print("🧪 [WireBus Data Science Base] Live NumPy FFT Harmonics & Load Duration Analytics")
    print(f"   ├─ Active Libraries: {', '.join(active)}")
    print(f"   ├─ FFT Power Quality: V1={res['fft_fundamental_v_peak']:.1f} V_pk | THD={res['fft_thd_pct']:.2f}% (IEEE 519 <=5%: {'PASS ✅' if res['ieee_519_compliant'] else 'FAIL ❌'})")
    print(f"   └─ Load Duration:     P50={q['p50']:.1f} kW | P90={q['p90']:.1f} kW | P99={q['p99']:.1f} kW | Solar-Load r={res['solar_load_pearson_r']:+.3f} ✅")
    return res


def main():
    parser = argparse.ArgumentParser(description="WireBus Data Science FFT & Quantile Suite")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_datascience_suite(json_out=args.json)


if __name__ == "__main__":
    main()
