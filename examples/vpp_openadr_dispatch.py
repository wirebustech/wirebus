#!/usr/bin/env python3
"""
WireBus Energy Engineering Reference Script
Module 18: Virtual Power Plant (VPP) Price-Responsive BESS & OpenADR 3.0 Scheduling

Simulates 24-hour dynamic Time-of-Use (TOU) / Real-Time Price (RTP) arbitrage and
automated peak shaving for an aggregated VPP fleet (FlexMeasures / OpenLEADR workflow).
"""


def main():
    print("🔀 [WireBus VPP Example] 24-Hour Dynamic Tariff Arbitrage & OpenADR Peak Shaving")

    # 24-hour LMP price curve ($/kWh) and baseline commercial load (kW)
    prices = [
        0.07, 0.06, 0.06, 0.06, 0.07, 0.09,
        0.13, 0.16, 0.14, 0.11, 0.09, 0.08,
        0.08, 0.10, 0.14, 0.22, 0.34, 0.46,
        0.52, 0.44, 0.28, 0.18, 0.12, 0.09,
    ]
    base_load = [
        140, 130, 125, 125, 135, 160,
        210, 260, 290, 300, 310, 320,
        315, 325, 340, 370, 420, 460,
        480, 440, 360, 280, 210, 165,
    ]

    bess_kwh = 800.0
    bess_kw_max = 250.0
    soc_kwh = 320.0
    eta = 0.94

    baseline_cost = sum(p * l for p, l in zip(prices, base_load))
    opt_cost = 0.0
    peak_before = max(base_load)
    peak_after = 0.0

    for hour, (price, load) in enumerate(zip(prices, base_load)):
        bess_kw = 0.0
        # Charge during low-price hours (<= $0.09/kWh)
        if price <= 0.09 and soc_kwh < bess_kwh * 0.95:
            charge_kw = min(bess_kw_max, (bess_kwh * 0.95 - soc_kwh) / eta)
            soc_kwh += charge_kw * eta
            bess_kw = charge_kw
        # Discharge during OpenADR peak window (>= $0.30/kWh)
        elif price >= 0.30 and soc_kwh > bess_kwh * 0.15:
            discharge_kw = min(bess_kw_max, (soc_kwh - bess_kwh * 0.15) * eta, load)
            soc_kwh -= discharge_kw / eta
            bess_kw = -discharge_kw

        net_grid_kw = load + bess_kw
        opt_cost += net_grid_kw * price
        peak_after = max(peak_after, net_grid_kw)

    savings = baseline_cost - opt_cost
    peak_drop = peak_before - peak_after
    print(f"   ├─ Baseline Daily Energy Cost:  ${baseline_cost:,.2f} (Peak Demand: {peak_before:.0f} kW)")
    print(f"   ├─ VPP Optimized Energy Cost:   ${opt_cost:,.2f} (Peak Demand: {peak_after:.0f} kW)")
    print(f"   ├─ Daily Arbitrage Savings:     ${savings:,.2f} ({(savings / baseline_cost) * 100.0:.1f}%)")
    print(f"   └─ Peak Demand Reduction:       -{peak_drop:.1f} kW (Final BESS SOC: {(soc_kwh / bess_kwh) * 100.0:.1f}%) ✅")


if __name__ == "__main__":
    main()
