#!/usr/bin/env python3
"""
WireBus Open Weather, Solar Irradiance & Utility Tariff Fetchers (Issue #4)
===========================================================================
Fetches real open energy data from allow-listed public APIs with automatic
deterministic offline fallbacks for air-gapped field & CI environments:

  1. PVGIS (EU JRC):   https://re.jrc.ec.europa.eu/api/v5_3/PVcalc
  2. Open-Meteo:       https://api.open-meteo.com/v1/forecast (GHI, DNI, 100m wind, temp)
  3. OpenEI URDB:      https://api.openei.org/utility_rates (real TOU utility tariffs;
                       optional OPENEI_API_KEY env var + built-in US/EU tariff catalog)

Usage:
  python3 scripts/wirebus_open_data.py pvgis --lat 40.71 --lon -74.00 --peak-kw 7.2 [--offline] [--json]
  python3 scripts/wirebus_open_data.py open-meteo --lat 41.25 --lon -104.82 [--offline] [--json]
  python3 scripts/wirebus_open_data.py urdb --utility "PG&E" [--offline] [--json]
"""

import argparse
import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

ALLOWED_DATA_HOSTS = {
    "re.jrc.ec.europa.eu",
    "api.open-meteo.com",
    "api.openei.org",
}

BUILTIN_TARIFF_CATALOG: Dict[str, Dict[str, Any]] = {
    "pge": {
        "utility": "Pacific Gas & Electric (PG&E)",
        "tariff_name": "E-TOU-C (Residential TOU 4-9 PM)",
        "region": "California, USA",
        "fixed_monthly_usd": 15.00,
        "tou_off_peak_usd_kwh": 0.38,
        "tou_mid_peak_usd_kwh": 0.44,
        "tou_on_peak_usd_kwh": 0.56,
        "nem3_export_credit_usd_kwh": 0.08,
        "on_peak_hours": [16, 17, 18, 19, 20],
    },
    "sce": {
        "utility": "Southern California Edison (SCE)",
        "tariff_name": "TOU-D-4-9PM",
        "region": "California, USA",
        "fixed_monthly_usd": 16.50,
        "tou_off_peak_usd_kwh": 0.34,
        "tou_mid_peak_usd_kwh": 0.41,
        "tou_on_peak_usd_kwh": 0.54,
        "nem3_export_credit_usd_kwh": 0.075,
        "on_peak_hours": [16, 17, 18, 19, 20],
    },
    "coned": {
        "utility": "Consolidated Edison (ConEd)",
        "tariff_name": "EL1 Residential TOU",
        "region": "New York, USA",
        "fixed_monthly_usd": 20.50,
        "tou_off_peak_usd_kwh": 0.16,
        "tou_mid_peak_usd_kwh": 0.27,
        "tou_on_peak_usd_kwh": 0.46,
        "nem3_export_credit_usd_kwh": 0.11,
        "on_peak_hours": [14, 15, 16, 17, 18, 19],
    },
    "octopus": {
        "utility": "Octopus Energy UK",
        "tariff_name": "Agile Octopus Dynamic Half-Hourly",
        "region": "United Kingdom",
        "fixed_monthly_usd": 18.00,
        "tou_off_peak_usd_kwh": 0.14,
        "tou_mid_peak_usd_kwh": 0.25,
        "tou_on_peak_usd_kwh": 0.45,
        "nem3_export_credit_usd_kwh": 0.19,
        "on_peak_hours": [16, 17, 18],
    },
}


def _safe_https_get_json(url: str, timeout: float = 10.0) -> Dict[str, Any]:
    """Performs an SSRF-safe HTTPS GET strictly against ALLOWED_DATA_HOSTS."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in ALLOWED_DATA_HOSTS:
        raise ValueError(f"Blocked non-allowlisted external data host: {url}")
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "WireBus-OpenData/1.2.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return dict(json.loads(resp.read(2 * 1024 * 1024).decode("utf-8")))


def fetch_pvgis_solar(
    lat: float = 40.71,
    lon: float = -74.00,
    peak_kw: float = 7.2,
    loss_pct: float = 14.0,
    offline: bool = False,
) -> Dict[str, Any]:
    """Fetches PVGIS annual & monthly PV generation or computes clear-sky latitude fallback."""
    if not offline:
        qs = urllib.parse.urlencode({
            "lat": f"{lat:.4f}",
            "lon": f"{lon:.4f}",
            "peakpower": f"{peak_kw:.2f}",
            "loss": f"{loss_pct:.1f}",
            "outputformat": "json",
        })
        url = f"https://re.jrc.ec.europa.eu/api/v5_3/PVcalc?{qs}"
        try:
            doc = _safe_https_get_json(url)
            totals = doc.get("outputs", {}).get("totals", {}).get("fixed", {})
            return {
                "provider": "PVGIS v5.3 (EU JRC)",
                "mode": "live_api",
                "lat": lat,
                "lon": lon,
                "peak_kw": peak_kw,
                "annual_energy_kwh": round(float(totals.get("E_y", 0.0)), 1),
                "daily_avg_kwh": round(float(totals.get("E_d", 0.0)), 2),
                "annual_poa_kwh_m2": round(float(totals.get("H(i)_y", 0.0)), 1),
            }
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError):
            pass

    # Deterministic latitude-calibrated clear-sky model fallback
    cos_lat = max(0.35, math.cos(math.radians(abs(lat))))
    annual_poa = round(1050.0 + 1150.0 * cos_lat, 1)
    pr = 1.0 - (loss_pct / 100.0)
    annual_kwh = round(peak_kw * annual_poa * pr * 0.94, 1)
    return {
        "provider": "PVGIS v5.3 (offline latitude model)",
        "mode": "offline_fallback",
        "lat": lat,
        "lon": lon,
        "peak_kw": peak_kw,
        "annual_energy_kwh": annual_kwh,
        "daily_avg_kwh": round(annual_kwh / 365.0, 2),
        "annual_poa_kwh_m2": annual_poa,
    }


def fetch_open_meteo_forecast(
    lat: float = 41.25,
    lon: float = -104.82,
    hours: int = 24,
    offline: bool = False,
) -> Dict[str, Any]:
    """Fetches Open-Meteo hourly solar irradiance, 100m wind speed, and ambient temperature."""
    h_count = max(1, min(168, hours))
    if not offline:
        qs = urllib.parse.urlencode({
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "hourly": "temperature_2m,shortwave_radiation,wind_speed_100m",
            "wind_speed_unit": "ms",
            "forecast_days": str(max(1, math.ceil(h_count / 24.0))),
        })
        url = f"https://api.open-meteo.com/v1/forecast?{qs}"
        try:
            doc = _safe_https_get_json(url)
            hourly = doc.get("hourly", {})
            ghi = [float(x) for x in hourly.get("shortwave_radiation", [])[:h_count]]
            w100 = [float(x) for x in hourly.get("wind_speed_100m", [])[:h_count]]
            temp = [float(x) for x in hourly.get("temperature_2m", [])[:h_count]]
            if ghi and w100:
                return {
                    "provider": "Open-Meteo Forecast API",
                    "mode": "live_api",
                    "lat": lat,
                    "lon": lon,
                    "hours": len(ghi),
                    "peak_ghi_w_m2": round(max(ghi), 1),
                    "mean_wind_100m_ms": round(sum(w100) / len(w100), 2),
                    "mean_temp_c": round(sum(temp) / max(1, len(temp)), 1),
                    "hourly_ghi_w_m2": ghi[:24],
                    "hourly_wind_100m_ms": w100[:24],
                }
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError):
            pass

    # Deterministic synthetic diurnal solar + 100m wind forecast fallback
    ghi_fb = [round(max(0.0, 860.0 * math.sin(math.pi * ((h % 24) - 6.0) / 12.0)), 1) if 6 <= (h % 24) <= 18 else 0.0 for h in range(h_count)]
    wind_fb = [round(7.4 + 1.8 * math.sin(2.0 * math.pi * (h % 24) / 24.0 - 0.8), 2) for h in range(h_count)]
    temp_fb = [round(18.0 + 6.5 * math.sin(2.0 * math.pi * ((h % 24) - 9.0) / 24.0), 1) for h in range(h_count)]
    return {
        "provider": "Open-Meteo (offline diurnal model)",
        "mode": "offline_fallback",
        "lat": lat,
        "lon": lon,
        "hours": h_count,
        "peak_ghi_w_m2": round(max(ghi_fb), 1),
        "mean_wind_100m_ms": round(sum(wind_fb) / len(wind_fb), 2),
        "mean_temp_c": round(sum(temp_fb) / len(temp_fb), 1),
        "hourly_ghi_w_m2": ghi_fb[:24],
        "hourly_wind_100m_ms": wind_fb[:24],
    }


def fetch_openei_urdb_tariff(
    utility: str = "PG&E",
    offline: bool = False,
) -> Dict[str, Any]:
    """Fetches utility TOU tariff via OpenEI URDB API (if OPENEI_API_KEY is set) or built-in tariff catalog."""
    api_key = os.environ.get("OPENEI_API_KEY", "").strip()
    if not offline and api_key:
        qs = urllib.parse.urlencode({
            "version": "7",
            "format": "json",
            "api_key": api_key,
            "sector": "Residential",
            "ratesforutility": utility,
            "limit": "1",
        })
        url = f"https://api.openei.org/utility_rates?{qs}"
        try:
            doc = _safe_https_get_json(url)
            items = doc.get("items", [])
            if items:
                item = items[0]
                return {
                    "provider": "OpenEI URDB v7 API",
                    "mode": "live_api",
                    "utility": item.get("utility", utility),
                    "tariff_name": item.get("name", "URDB Tariff"),
                    "fixed_monthly_usd": float(item.get("fixedmonthlycharge", 15.0) or 15.0),
                    "uri": item.get("uri", ""),
                }
        except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError):
            pass

    key = "".join(ch for ch in utility.lower() if ch.isalnum())
    matched = BUILTIN_TARIFF_CATALOG.get("pge")
    for k, entry in BUILTIN_TARIFF_CATALOG.items():
        if k in key or key in entry["utility"].lower():
            matched = entry
            break
    assert matched is not None
    return {
        "provider": "OpenEI URDB (WireBus built-in tariff catalog)",
        "mode": "offline_catalog",
        **matched,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="WireBus Open Weather, Solar & Tariff Fetchers (PVGIS / Open-Meteo / OpenEI URDB)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pv = sub.add_parser("pvgis", help="Fetch PVGIS solar irradiance & annual PV yield")
    p_pv.add_argument("--lat", type=float, default=40.71)
    p_pv.add_argument("--lon", type=float, default=-74.00)
    p_pv.add_argument("--peak-kw", type=float, default=7.2)
    p_pv.add_argument("--offline", action="store_true")
    p_pv.add_argument("--json", action="store_true")

    p_om = sub.add_parser("open-meteo", help="Fetch Open-Meteo hourly solar GHI & 100m wind forecast")
    p_om.add_argument("--lat", type=float, default=41.25)
    p_om.add_argument("--lon", type=float, default=-104.82)
    p_om.add_argument("--hours", type=int, default=24)
    p_om.add_argument("--offline", action="store_true")
    p_om.add_argument("--json", action="store_true")

    p_urdb = sub.add_parser("urdb", help="Lookup OpenEI URDB utility TOU tariff plan")
    p_urdb.add_argument("--utility", type=str, default="PG&E")
    p_urdb.add_argument("--offline", action="store_true")
    p_urdb.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "pvgis":
        res = fetch_pvgis_solar(lat=args.lat, lon=args.lon, peak_kw=args.peak_kw, offline=args.offline)
    elif args.command == "open-meteo":
        res = fetch_open_meteo_forecast(lat=args.lat, lon=args.lon, hours=args.hours, offline=args.offline)
    else:
        res = fetch_openei_urdb_tariff(utility=args.utility, offline=args.offline)

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"🌍 [{res['provider']}] ({res['mode']})")
        for k, v in res.items():
            if k not in ("provider", "mode") and not isinstance(v, list):
                print(f"   ├─ {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
