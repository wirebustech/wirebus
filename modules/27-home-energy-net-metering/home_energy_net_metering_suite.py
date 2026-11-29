#!/usr/bin/env python3
"""
WireBus Homeowner Energy Monitoring, Billing & Net Metering Suite (Module 27)
Covering: Home Assistant Energy, IoTaWatt, OpenEnergyMonitor (Emoncms),
DSMR-Reader (P1 Smart Meter), evcc, EMHASS, ESPHome, and Tasmota.

Simulates a 30-day homeowner bi-directional smart meter (consumption, rooftop solar PV,
home battery self-consumption, OBIS 1.8.0 import & 2.8.0 export registers) and calculates
utility electricity bills across Flat, Tiered, 1:1 Net Metering (NEM 2.0), and
TOU + Net Billing / Feed-In Tariff (NEM 3.0).
"""

import argparse
import csv
import json
import math
import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import termios
except ImportError:
    termios = None  # type: ignore[assignment]


@dataclass(frozen=True)
class TariffPlan:
    fixed_monthly_usd: float = 16.50
    flat_rate_kwh: float = 0.24
    tier1_limit_kwh: float = 400.0
    tier1_rate_kwh: float = 0.19
    tier2_limit_kwh: float = 800.0
    tier2_rate_kwh: float = 0.27
    tier3_rate_kwh: float = 0.36
    tou_off_peak_kwh: float = 0.16     # 00:00-07:00, 22:00-24:00
    tou_mid_peak_kwh: float = 0.28     # 07:00-16:00
    tou_on_peak_kwh: float = 0.48      # 16:00-22:00
    nem3_export_credit_kwh: float = 0.08
    tax_rate: float = 0.065


def tou_band(hour: int) -> str:
    if 16 <= hour < 22:
        return "on_peak"
    if 7 <= hour < 16:
        return "mid_peak"
    return "off_peak"


def load_interval_csv(csv_path: Path) -> List[Tuple[int, float, float]]:
    """Loads hourly (hour_of_day, consumption_kwh, generation_kwh) rows from a smart-meter CSV."""
    resolved = csv_path.resolve()
    if not resolved.is_file() or resolved.suffix.lower() != ".csv":
        raise ValueError(f"Invalid CSV file path: {csv_path}")
    if resolved.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("CSV file exceeds 10 MB safety limit")

    intervals: List[Tuple[int, float, float]] = []
    with resolved.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for idx, row in enumerate(reader):
            ts_raw = (row.get("timestamp") or "").strip()
            if ts_raw:
                try:
                    hour = datetime.fromisoformat(ts_raw).hour
                except ValueError:
                    hour = idx % 24
            else:
                hour = int(row.get("hour", idx % 24)) % 24
            cons = max(0.0, float(row.get("consumption_kwh") or row.get("import_kwh") or 0.0))
            gen = max(0.0, float(row.get("generation_kwh") or row.get("export_kwh") or 0.0))
            intervals.append((hour, cons, gen))

    if not intervals:
        raise ValueError("No valid interval rows found in CSV")
    return intervals


def load_green_button_xml(xml_path: Path) -> List[Tuple[int, float, float]]:
    """
    Parses a NAESB Green Button ESPI XML utility export into hourly (hour, consumption_kwh, generation_kwh) tuples.
    Rejects DOCTYPE/ENTITY declarations defensively and caps file size at 10 MB.
    """
    resolved = xml_path.resolve()
    if not resolved.is_file() or resolved.suffix.lower() != ".xml":
        raise ValueError(f"Invalid Green Button XML file path: {xml_path}")
    if resolved.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("XML file exceeds 10 MB safety limit")

    raw_xml = resolved.read_text(encoding="utf-8")
    if "<!DOCTYPE" in raw_xml.upper() or "<!ENTITY" in raw_xml.upper():
        raise ValueError("Blocked XML containing DOCTYPE/ENTITY declarations")

    root = ET.fromstring(raw_xml)
    intervals: List[Tuple[int, float, float]] = []
    for elem in root.iter():
        if elem.tag.endswith("IntervalReading"):
            start_ts: Optional[int] = None
            val_wh: float = 0.0
            gen_wh: float = 0.0
            for child in elem:
                if child.tag.endswith("timePeriod"):
                    for sub in child:
                        if sub.tag.endswith("start") and sub.text:
                            start_ts = int(sub.text.strip())
                elif child.tag.endswith("value") and child.text:
                    val_wh = float(child.text.strip())
                elif child.tag.endswith("generationValue") and child.text:
                    gen_wh = float(child.text.strip())
            hour = datetime.fromtimestamp(start_ts, tz=timezone.utc).hour if start_ts is not None else (len(intervals) % 24)
            # Negative value in net-metered ESPI represents export (generation surplus)
            cons_kwh = max(0.0, val_wh / 1000.0)
            gen_kwh = max(0.0, gen_wh / 1000.0) if gen_wh > 0 else (abs(val_wh) / 1000.0 if val_wh < 0 else 0.0)
            intervals.append((hour, round(cons_kwh, 4), round(gen_kwh, 4)))

    if not intervals:
        raise ValueError("No IntervalReading elements found in Green Button XML")
    return intervals


def dsmr_crc16(data: bytes) -> int:
    """Computes authentic DSMR 5.0 P1 CRC-16/IBM (poly 0xA001, init 0x0000)."""
    crc = 0x0000
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc >> 1) ^ 0xA001) if (crc & 0x0001) else (crc >> 1)
    return crc & 0xFFFF


def build_sample_dsmr_p1_telegram() -> str:
    """Builds a valid DSMR 5.0 P1 smart-meter telegram with authentic CRC-16 checksum."""
    body = (
        "/XMX5LGBBFG1012345678\r\n"
        "\r\n"
        "1-3:0.2.8(50)\r\n"
        "0-0:1.0.0(261129120000W)\r\n"
        "1-0:1.8.1(004120.450*kWh)\r\n"
        "1-0:1.8.2(003285.120*kWh)\r\n"
        "1-0:2.8.1(002190.800*kWh)\r\n"
        "1-0:2.8.2(003840.250*kWh)\r\n"
        "1-0:1.7.0(00.420*kW)\r\n"
        "1-0:2.7.0(03.650*kW)\r\n"
        "!"
    )
    crc = dsmr_crc16(body.encode("ascii"))
    return f"{body}{crc:04X}\r\n"


def parse_dsmr_p1_telegram(telegram: str) -> Dict[str, Any]:
    """Verifies DSMR 5.0 P1 CRC-16 checksum and parses OBIS import/export registers."""
    start_idx = telegram.find("/")
    bang_idx = telegram.find("!", start_idx if start_idx >= 0 else 0)
    if start_idx < 0 or bang_idx < 0 or len(telegram) < bang_idx + 5:
        return {"valid": False, "error": "Malformed DSMR P1 telegram framing"}

    crc_segment = telegram[start_idx : bang_idx + 1].encode("ascii", errors="ignore")
    recv_hex = telegram[bang_idx + 1 : bang_idx + 5].strip().upper()
    calc_hex = f"{dsmr_crc16(crc_segment):04X}"
    crc_valid = recv_hex == calc_hex

    def _obis(code: str) -> float:
        m = re.search(rf"{re.escape(code)}\(([0-9.]+)\*", telegram)
        return float(m.group(1)) if m else 0.0

    t1_imp = _obis("1-0:1.8.1")
    t2_imp = _obis("1-0:1.8.2")
    t1_exp = _obis("1-0:2.8.1")
    t2_exp = _obis("1-0:2.8.2")
    return {
        "valid": crc_valid,
        "crc16_valid": crc_valid,
        "received_crc": recv_hex,
        "computed_crc": calc_hex,
        "obis_1_8_1_import_t1_kwh": t1_imp,
        "obis_1_8_2_import_t2_kwh": t2_imp,
        "obis_1_8_0_total_import_kwh": round(t1_imp + t2_imp, 3),
        "obis_2_8_1_export_t1_kwh": t1_exp,
        "obis_2_8_2_export_t2_kwh": t2_exp,
        "obis_2_8_0_total_export_kwh": round(t1_exp + t2_exp, 3),
        "obis_1_7_0_actual_import_kw": _obis("1-0:1.7.0"),
        "obis_2_7_0_actual_export_kw": _obis("1-0:2.7.0"),
    }


def read_dsmr_p1_serial(device: str, baudrate: int = 115200, max_bytes: int = 2048) -> Dict[str, Any]:
    """Reads and parses a live DSMR 5.0 P1 telegram from a Linux serial port (e.g. /dev/wirebus-p1meter)."""
    if not device.startswith("/dev/"):
        raise ValueError(f"Blocked unsafe P1 serial device path (must start with /dev/): {device}")
    fd = os.open(device, os.O_RDONLY | os.O_NOCTTY)
    try:
        if termios is not None:
            attrs = termios.tcgetattr(fd)
            bconst = getattr(termios, f"B{baudrate}", termios.B115200)
            attrs[4] = bconst
            attrs[5] = bconst
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
        raw = os.read(fd, max_bytes).decode("ascii", errors="ignore")
    finally:
        os.close(fd)
    parsed = parse_dsmr_p1_telegram(raw)
    parsed["serial_device"] = device
    return parsed


def simulate_home_month(
    pv_kw: float = 7.2,
    battery_kwh: float = 13.5,
    daily_load_kwh: float = 28.0,
    days: int = 30,
    tariff: TariffPlan = TariffPlan(),
    interval_rows: Optional[List[Tuple[int, float, float]]] = None,
) -> Dict[str, Any]:
    """Simulates or ingests hourly home consumption, solar PV, battery dispatch, and smart-meter billing."""
    # Normalized 24-hour residential load shape (morning bump + evening peak)
    raw_load_shape = [
        0.55, 0.50, 0.48, 0.48, 0.52, 0.65,
        0.95, 1.25, 1.15, 0.90, 0.80, 0.78,
        0.82, 0.85, 0.92, 1.10, 1.45, 1.85,
        2.05, 1.95, 1.65, 1.30, 0.95, 0.70,
    ]
    shape_sum = sum(raw_load_shape)
    hourly_load_kwh = [daily_load_kwh * (w / shape_sum) for w in raw_load_shape]

    # Circuit breakdown percentages (IoTaWatt / Emoncms circuit monitoring)
    circuit_shares = {
        "HVAC_HeatPump": 0.36,
        "EV_Home_Charger": 0.20,
        "Water_Heater": 0.14,
        "Kitchen_Laundry": 0.15,
        "Lighting_Plug_Baseload": 0.15,
    }

    bess_max_kw = min(5.0, battery_kwh * 0.5) if battery_kwh > 0 else 0.0
    soc_kwh = battery_kwh * 0.50
    min_soc_kwh = battery_kwh * 0.12
    eta = 0.93

    import_by_band = {"off_peak": 0.0, "mid_peak": 0.0, "on_peak": 0.0}
    export_by_band = {"off_peak": 0.0, "mid_peak": 0.0, "on_peak": 0.0}
    total_load = 0.0
    total_pv = 0.0
    direct_solar_used = 0.0
    battery_discharged = 0.0

    if interval_rows is not None:
        stream: List[Tuple[int, float, float]] = interval_rows
        effective_days = max(1.0, len(interval_rows) / 24.0)
        source_mode = f"csv_import ({len(interval_rows)} hourly intervals)"
    else:
        stream = []
        for day in range(days):
            weather_factor = 0.82 + 0.18 * math.sin(2.0 * math.pi * day / 7.0)
            for hour in range(24):
                load = hourly_load_kwh[hour]
                pv = (
                    pv_kw * (max(0.0, math.sin(math.pi * (hour - 6) / 12.0)) ** 1.35) * 0.84 * weather_factor
                    if 6 <= hour <= 18 else 0.0
                )
                stream.append((hour, load, pv))
        effective_days = float(days)
        source_mode = "synthetic_30d_simulation"

    for hour, load, pv in stream:
        band = tou_band(hour)
        total_load += load
        total_pv += pv

        # 1. Direct solar self-consumption
        direct = min(load, pv)
        direct_solar_used += direct
        rem_load = load - direct
        surplus_pv = pv - direct

        # 2. Home battery charging from solar surplus & discharging during evening/deficit
        if surplus_pv > 0 and battery_kwh > 0:
            charge = min(bess_max_kw, surplus_pv, (battery_kwh * 0.95 - soc_kwh) / eta)
            if charge > 0:
                soc_kwh += charge * eta
                surplus_pv -= charge
        elif rem_load > 0 and battery_kwh > 0 and (band == "on_peak" or soc_kwh > battery_kwh * 0.35):
            discharge = min(bess_max_kw, rem_load, (soc_kwh - min_soc_kwh) * eta)
            if discharge > 0:
                soc_kwh -= discharge / eta
                rem_load -= discharge
                battery_discharged += discharge

        # 3. Bi-directional smart meter registers (OBIS 1.8.0 Import / 2.8.0 Export)
        import_by_band[band] += rem_load
        export_by_band[band] += surplus_pv

    # Scale fixed monthly charge proportionally for sub-month CSV windows
    fixed_charge_scaled = tariff.fixed_monthly_usd * (effective_days / 30.0)
    total_import = sum(import_by_band.values())
    total_export = sum(export_by_band.values())
    net_meter_kwh = total_import - total_export
    self_consumed_pv = direct_solar_used + battery_discharged
    self_consumption_pct = (self_consumed_pv / total_pv * 100.0) if total_pv > 0 else 0.0
    self_sufficiency_pct = (self_consumed_pv / total_load * 100.0) if total_load > 0 else 0.0

    # --- Billing Models ---
    baseline_no_solar = (fixed_charge_scaled + total_load * tariff.flat_rate_kwh) * (1.0 + tariff.tax_rate)

    t1 = min(total_load, tariff.tier1_limit_kwh)
    t2 = min(max(0.0, total_load - tariff.tier1_limit_kwh), tariff.tier2_limit_kwh - tariff.tier1_limit_kwh)
    t3 = max(0.0, total_load - tariff.tier2_limit_kwh)
    tiered_no_solar = (
        fixed_charge_scaled
        + t1 * tariff.tier1_rate_kwh
        + t2 * tariff.tier2_rate_kwh
        + t3 * tariff.tier3_rate_kwh
    ) * (1.0 + tariff.tax_rate)

    nem2_billable_kwh = max(0.0, net_meter_kwh)
    nem2_rollover_credit_kwh = max(0.0, -net_meter_kwh)
    nem2_bill = (fixed_charge_scaled + nem2_billable_kwh * tariff.flat_rate_kwh) * (1.0 + tariff.tax_rate)

    tou_import_cost = (
        import_by_band["off_peak"] * tariff.tou_off_peak_kwh
        + import_by_band["mid_peak"] * tariff.tou_mid_peak_kwh
        + import_by_band["on_peak"] * tariff.tou_on_peak_kwh
    )
    nem3_export_credit_usd = total_export * tariff.nem3_export_credit_kwh
    nem3_net_energy_usd = max(0.0, tou_import_cost - nem3_export_credit_usd)
    nem3_credit_carryover_usd = max(0.0, nem3_export_credit_usd - tou_import_cost)
    nem3_bill = (fixed_charge_scaled + nem3_net_energy_usd) * (1.0 + tariff.tax_rate)

    return {
        "system_config": {
            "source_mode": source_mode,
            "pv_kw": pv_kw,
            "battery_kwh": battery_kwh,
            "daily_load_kwh": round(total_load / effective_days, 2),
            "billing_days": round(effective_days, 2),
        },
        "smart_meter_obis": {
            "total_home_consumption_kwh": round(total_load, 1),
            "total_solar_generation_kwh": round(total_pv, 1),
            "obis_1_8_0_grid_import_kwh": round(total_import, 1),
            "obis_2_8_0_grid_export_kwh": round(total_export, 1),
            "net_grid_balance_kwh": round(net_meter_kwh, 1),
            "import_by_tou_kwh": {k: round(v, 1) for k, v in import_by_band.items()},
            "export_by_tou_kwh": {k: round(v, 1) for k, v in export_by_band.items()},
        },
        "circuit_monitoring_kwh": {k: round(total_load * s, 1) for k, s in circuit_shares.items()},
        "self_consumption_pct": round(self_consumption_pct, 1),
        "self_sufficiency_pct": round(self_sufficiency_pct, 1),
        "monthly_bills_usd": {
            "baseline_flat_no_solar": round(baseline_no_solar, 2),
            "baseline_tiered_no_solar": round(tiered_no_solar, 2),
            "nem_2_0_retail_1to1": round(nem2_bill, 2),
            "nem_2_0_rollover_kwh": round(nem2_rollover_credit_kwh, 1),
            "nem_3_0_tou_net_billing": round(nem3_bill, 2),
            "nem_3_0_export_credit_usd": round(nem3_export_credit_usd, 2),
            "nem_3_0_carryover_usd": round(nem3_credit_carryover_usd, 2),
            "monthly_savings_vs_flat_nem2": round(baseline_no_solar - nem2_bill, 2),
            "monthly_savings_vs_flat_nem3": round(baseline_no_solar - nem3_bill, 2),
        },
    }


def main():
    parser = argparse.ArgumentParser(description="WireBus Homeowner Electricity Monitoring & Net Metering Billing Suite")
    parser.add_argument("--pv-kw", type=float, default=7.2, help="Rooftop Solar PV nameplate capacity in kW (default: 7.2)")
    parser.add_argument("--battery-kwh", type=float, default=13.5, help="Home battery usable capacity in kWh (default: 13.5)")
    parser.add_argument("--daily-kwh", type=float, default=28.0, help="Average daily household load in kWh (default: 28.0)")
    parser.add_argument("--days", type=int, default=30, help="Billing cycle length in days (default: 30)")
    parser.add_argument("--input-csv", type=str, default=None, help="Path to hourly smart-meter CSV (timestamp, consumption_kwh, generation_kwh)")
    parser.add_argument("--green-button-xml", type=str, default=None, help="Path to NAESB Green Button ESPI XML utility interval export")
    parser.add_argument("--p1-serial", type=str, default=None, help="Live DSMR 5.0 P1 serial device (e.g. /dev/wirebus-p1meter)")
    parser.add_argument("--p1-baud", type=int, default=115200, help="DSMR P1 serial baud rate (default 115200)")
    parser.add_argument("--json", action="store_true", help="Output JSON billing & telemetry statement")
    args = parser.parse_args()

    if args.p1_serial:
        p1_res = read_dsmr_p1_serial(args.p1_serial, baudrate=args.p1_baud)
        print(json.dumps(p1_res, indent=2))
        return

    intervals = None
    if args.green_button_xml:
        intervals = load_green_button_xml(Path(args.green_button_xml))
    elif args.input_csv:
        intervals = load_interval_csv(Path(args.input_csv))
    res = simulate_home_month(
        pv_kw=max(0.0, args.pv_kw),
        battery_kwh=max(0.0, args.battery_kwh),
        daily_load_kwh=max(1.0, args.daily_kwh),
        days=max(1, min(365, args.days)),
        interval_rows=intervals,
    )
    if args.green_button_xml:
        res["system_config"]["source_mode"] = f"green_button_xml ({len(intervals or [])} intervals)"
    res["dsmr_p1_sample"] = parse_dsmr_p1_telegram(build_sample_dsmr_p1_telegram())
    if args.json:
        print(json.dumps(res, indent=2))
        return

    sm = res["smart_meter_obis"]
    bills = res["monthly_bills_usd"]
    cfg = res["system_config"]

    print("🏠 [WireBus Homeowner Energy & Net Metering Module] 30-Day Smart Meter & Utility Bill Engine")
    print("Tools: Home Assistant Energy | IoTaWatt | Emoncms | DSMR-Reader | evcc | EMHASS | ESPHome | Tasmota")
    print(f"System: {cfg['pv_kw']:.1f} kW Rooftop PV | {cfg['battery_kwh']:.1f} kWh Home Battery | {cfg['daily_load_kwh']:.1f} kWh/day Household Load")

    print("\n📟 [Bi-Directional Smart Meter Readings (OBIS P1/AMI Registers)]:")
    print(f"   ├─ Household Consumption:       {sm['total_home_consumption_kwh']:7.1f} kWh")
    print(f"   ├─ Rooftop Solar Generation:    {sm['total_solar_generation_kwh']:7.1f} kWh")
    print(f"   ├─ OBIS 1.8.0 (Grid Import):    {sm['obis_1_8_0_grid_import_kwh']:7.1f} kWh (Off={sm['import_by_tou_kwh']['off_peak']:.1f}, Mid={sm['import_by_tou_kwh']['mid_peak']:.1f}, Peak={sm['import_by_tou_kwh']['on_peak']:.1f})")
    print(f"   ├─ OBIS 2.8.0 (Grid Export):    {sm['obis_2_8_0_grid_export_kwh']:7.1f} kWh")
    print(f"   ├─ Net Meter Balance:           {sm['net_grid_balance_kwh']:+7.1f} kWh")
    print(f"   └─ Self-Consumption / Autonomy: {res['self_consumption_pct']:.1f}% solar used on-site | {res['self_sufficiency_pct']:.1f}% home energy autonomy")

    print("\n🔌 [IoTaWatt / Emoncms Circuit-Level Breakdown]:")
    for circuit, kwh in res["circuit_monitoring_kwh"].items():
        print(f"   ├─ {circuit:<24}: {kwh:6.1f} kWh")

    print("\n🧾 [Homeowner Monthly Electricity Bill & Net Metering Comparison]:")
    print(f"   ├─ Baseline Flat Rate (No Solar):    ${bills['baseline_flat_no_solar']:7.2f} / mo")
    print(f"   ├─ Baseline Tiered Block (No Solar): ${bills['baseline_tiered_no_solar']:7.2f} / mo")
    print(f"   ├─ 1:1 Net Metering (NEM 2.0):       ${bills['nem_2_0_retail_1to1']:7.2f} / mo (Saves ${bills['monthly_savings_vs_flat_nem2']:,.2f}/mo | Rollover Bank: {bills['nem_2_0_rollover_kwh']:.1f} kWh)")
    print(f"   └─ TOU + Net Billing (NEM 3.0):      ${bills['nem_3_0_tou_net_billing']:7.2f} / mo (Saves ${bills['monthly_savings_vs_flat_nem3']:,.2f}/mo | Export Credit: ${bills['nem_3_0_export_credit_usd']:.2f}) ✅")


if __name__ == "__main__":
    main()
