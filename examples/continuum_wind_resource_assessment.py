#!/usr/bin/env python3
"""
WireBus Reference Example — Continuum Wind Resource Assessment & ERA5 Grid Prep
Upstream Repository: https://github.com/One-Source-Energy-Solutions/Continuum (GPL-3.0)

Demonstrates:
  1. ERA5 ARCO 0.25-degree reanalysis node snapping (matching Continuum ERA5_ARCO_Downloader.py)
  2. 16-sector Terrain Exposure, Surface Roughness (z0) & Displacement Height (SRDH)
  3. Variance Ratio & Orthogonal MCP long-term wind speed adjustment
  4. Multi-turbine Jensen (k=0.075) RSS wake loss & IEC 1/10/20-yr P50/P75/P90/P95/P99 exceedance
"""

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any, Dict, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
MOD02_PATH = REPO_ROOT / "modules" / "02-wind-energy" / "wind_energy_suite.py"


def snap_to_era5_arco_grid(lat: float, lon: float, grid_res: float = 0.25) -> Tuple[float, float]:
    """Snaps coordinates to Continuum's 0.25-degree ERA5 ARCO reanalysis grid (0..360 lon)."""
    snapped_lat = round(lat / grid_res) * grid_res
    snapped_lon = round(lon / grid_res) * grid_res
    if snapped_lon < 0.0:
        snapped_lon += 360.0
    return round(snapped_lat, 4), round(snapped_lon, 4)


def run_continuum_example(
    lat: float = 41.25,
    lon: float = -104.82,
    turbines: int = 8,
    rated_mw: float = 5.0,
    ref_wind_ms: float = 7.8,
    hub_height_m: float = 95.0,
    json_out: bool = False,
) -> Dict[str, Any]:
    spec = importlib.util.spec_from_file_location("wirebus_mod02_cont", str(MOD02_PATH))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load Module 02 at {MOD02_PATH}")
    mod02 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod02)

    era5_lat, era5_lon = snap_to_era5_arco_grid(lat, lon)
    base = mod02.simulate_wind_turbine_aep(
        rated_mw=rated_mw,
        hub_height_m=hub_height_m,
        ref_wind_ms=ref_wind_ms,
    )
    assessment = mod02.run_continuum_wind_assessment(
        ref_mean_ws_ms=ref_wind_ms,
        hub_height_m=hub_height_m,
        rated_mw=rated_mw,
        num_turbines=turbines,
        gross_single_turbine_mwh=float(base["gross_aep_mwh"]),
    )

    result: Dict[str, Any] = {
        "tool": "Continuum (One-Source-Energy-Solutions/Continuum)",
        "era5_arco_node": {
            "dataset": "gs://gcp-public-data-arco-era5/co/single-level-reanalysis.zarr-v2",
            "input_lat": lat,
            "input_lon": lon,
            "snapped_lat": era5_lat,
            "snapped_lon_360": era5_lon,
            "variables": ["u100", "v100", "t2m", "sp"],
        },
        "site_capacity_mw": round(turbines * rated_mw, 2),
        "assessment": assessment,
    }

    if json_out:
        print(json.dumps(result, indent=2))
        return result

    mcp = assessment["mcp_long_term_analysis"]
    exc1 = assessment["iec_exceedance_monte_carlo"]["horizon_1yr"]
    exc20 = assessment["iec_exceedance_monte_carlo"]["horizon_20yr"]
    print("🌬️  [Continuum Wind Resource Assessment — OSES Integration]")
    print(f"   ├─ ERA5 ARCO Node:   lat={era5_lat}, lon={era5_lon} (0.25° grid, u100/v100/t2m/sp)")
    print(f"   ├─ Terrain SRDH:     Expo={assessment['terrain_exposure_srdh']['overall_upwind_exposure_m']} m | z0={assessment['terrain_exposure_srdh']['overall_surface_roughness_z0_m']} m | Speedup={assessment['terrain_exposure_srdh']['terrain_speedup_factor']}x")
    print(f"   ├─ MCP Regression:   R²={mcp['r_squared']} | VarRat LT={mcp['lt_site_ws_varrat_ms']} m/s | Ortho LT={mcp['lt_site_ws_ortho_ms']} m/s")
    print(f"   ├─ Farm Wake Loss:   {turbines}x {rated_mw:.1f} MW ({turbines * rated_mw:.1f} MW) | Jensen RSS Wake={assessment['wake_model']['farm_wake_loss_pct']}%")
    print(f"   ├─ IEC 1-yr Yield:   P50={exc1['P50_mwh']:,.1f} | P75={exc1['P75_mwh']:,.1f} | P90={exc1['P90_mwh']:,.1f} MWh/yr")
    print(f"   └─ IEC 20-yr Yield:  P50={exc20['P50_mwh']:,.1f} | P75={exc20['P75_mwh']:,.1f} | P90={exc20['P90_mwh']:,.1f} | P99={exc20['P99_mwh']:,.1f} MWh/yr ✅")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="WireBus Continuum Wind Resource Assessment Example")
    parser.add_argument("--lat", type=float, default=41.25, help="Site latitude (degrees)")
    parser.add_argument("--lon", type=float, default=-104.82, help="Site longitude (degrees)")
    parser.add_argument("--turbines", type=int, default=8, help="Number of turbines in array")
    parser.add_argument("--rated-mw", type=float, default=5.0, help="Turbine rated capacity (MW)")
    parser.add_argument("--mean-wind", type=float, default=7.8, help="Reference 50m wind speed (m/s)")
    parser.add_argument("--hub-height", type=float, default=95.0, help="Hub height (m)")
    parser.add_argument("--json", action="store_true", help="Output JSON result")
    args = parser.parse_args()
    run_continuum_example(
        lat=args.lat,
        lon=args.lon,
        turbines=max(1, args.turbines),
        rated_mw=max(0.1, args.rated_mw),
        ref_wind_ms=max(1.0, args.mean_wind),
        hub_height_m=max(20.0, args.hub_height),
        json_out=args.json,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
