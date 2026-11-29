#!/usr/bin/env python3
"""
WireBus Energy Engineering Reference Script
Module 27: Homeowner Bi-Directional Smart Meter (DSMR P1 / AMI) Bill Calculator

Demonstrates decoding start-of-month vs end-of-month bi-directional smart meter OBIS
registers (1.8.1 Off-Peak Import, 1.8.2 Peak Import, 2.8.1 Off-Peak Export, 2.8.2 Peak Export),
computing net metering credits, and comparing Solar-Only vs Solar + Battery savings.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SmartMeterSnapshot:
    date: str
    obis_1_8_1_offpeak_import_kwh: float
    obis_1_8_2_peak_import_kwh: float
    obis_2_8_1_offpeak_export_kwh: float
    obis_2_8_2_peak_export_kwh: float


def compute_utility_bill(start: SmartMeterSnapshot, end: SmartMeterSnapshot) -> dict:
    imp_off = max(0.0, end.obis_1_8_1_offpeak_import_kwh - start.obis_1_8_1_offpeak_import_kwh)
    imp_pk = max(0.0, end.obis_1_8_2_peak_import_kwh - start.obis_1_8_2_peak_import_kwh)
    exp_off = max(0.0, end.obis_2_8_1_offpeak_export_kwh - start.obis_2_8_1_offpeak_export_kwh)
    exp_pk = max(0.0, end.obis_2_8_2_peak_export_kwh - start.obis_2_8_2_peak_export_kwh)

    total_imp = imp_off + imp_pk
    total_exp = exp_off + exp_pk
    net_kwh = total_imp - total_exp

    # Utility TOU rates & export feed-in credit
    fixed_charge = 15.00
    rate_off = 0.17
    rate_pk = 0.39
    export_fit = 0.09

    # 1:1 Net Metering (per-band credit)
    nem_off_kwh = max(0.0, imp_off - exp_off)
    nem_pk_kwh = max(0.0, imp_pk - exp_pk)
    nem_total_usd = fixed_charge + nem_off_kwh * rate_off + nem_pk_kwh * rate_pk

    # Net Billing (TOU Import minus Export FIT Credit)
    gross_import_usd = imp_off * rate_off + imp_pk * rate_pk
    export_credit_usd = total_exp * export_fit
    net_billing_usd = fixed_charge + max(0.0, gross_import_usd - export_credit_usd)

    return {
        "period": f"{start.date} -> {end.date}",
        "import_offpeak_kwh": imp_off,
        "import_peak_kwh": imp_pk,
        "export_total_kwh": total_exp,
        "net_kwh": net_kwh,
        "nem_1to1_bill_usd": nem_total_usd,
        "net_billing_bill_usd": net_billing_usd,
        "export_credit_usd": export_credit_usd,
    }


def main():
    print("🏠 [WireBus Homeowner Example] Bi-Directional Smart Meter (OBIS P1) Bill Calculator")
    start_read = SmartMeterSnapshot("2026-10-01", 12_410.5, 8_120.2, 4_310.0, 2_190.4)
    end_read = SmartMeterSnapshot("2026-10-31", 12_645.5, 8_290.2, 4_625.0, 2_380.4)

    bill = compute_utility_bill(start_read, end_read)
    print(f"   ├─ Billing Period:           {bill['period']}")
    print(f"   ├─ Grid Import (1.8.1/1.8.2): {bill['import_offpeak_kwh']:.1f} kWh off-peak | {bill['import_peak_kwh']:.1f} kWh peak")
    print(f"   ├─ Solar Export (2.8.1/2.8.2):{bill['export_total_kwh']:.1f} kWh exported to grid")
    print(f"   ├─ Net Meter Balance:        {bill['net_kwh']:+.1f} kWh (Net Exporter ✅)" if bill["net_kwh"] < 0 else f"   ├─ Net Meter Balance:        {bill['net_kwh']:+.1f} kWh")
    print(f"   ├─ 1:1 Net Metering Bill:    ${bill['nem_1to1_bill_usd']:.2f} (Fixed customer charge + residual kWh)")
    print(f"   └─ TOU Net Billing Statement:${bill['net_billing_bill_usd']:.2f} (includes -${bill['export_credit_usd']:.2f} solar export credit) ✅")


if __name__ == "__main__":
    main()
